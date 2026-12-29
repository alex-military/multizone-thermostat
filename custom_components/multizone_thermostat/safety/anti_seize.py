"""Anti-seize safety module for seasonal valve and boiler cycling."""
from __future__ import annotations

import asyncio
from datetime import datetime
import inspect
import logging
import time
from typing import TYPE_CHECKING

from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON
from ..const import (
    CONF_ANTI_SEIZE_BOILER,
    CONF_ZONE_ANTI_SEIZE,
    CONF_ZONE_NAME,
    CONF_ZONE_SPLIT_ROLE,
    SPLIT_ROLE_COOLING_ONLY,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    KEY_ANTI_SEIZE_DURATION,
    KEY_ANTI_SEIZE_ENABLED,
    KEY_ANTI_SEIZE_IDLE_DAYS,
    make_zone_entity_id,
)

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
from ..protocols import CoordinatorProtocol

_LOGGER = logging.getLogger(__name__)
ANTI_SEIZE_MODULATING_DEMAND = 5.0


class AntiSeizeManager:
    """Manages periodic cycling of valves and boiler to prevent mechanical seizing."""

    def __init__(self, hass: HomeAssistant, coordinator: CoordinatorProtocol) -> None:
        """Initialize anti-seize manager."""
        self.hass = hass
        self.coordinator = coordinator
        self._running: bool = False
        self._task: asyncio.Task | None = None
        self._pre_anti_seize_state: dict[str, str] = {}
        self._pre_anti_seize_demand: dict[str, float] = {}

    @property
    def is_running(self) -> bool:
        """Return True if anti-seize cycle is currently running."""
        return self._running

    def _has_active_frost_emergency(self) -> bool:
        """Return True if any zone currently reports a frost emergency."""
        frost_fn = getattr(self.coordinator, "is_zone_in_frost_emergency", None)
        frost_mgr = getattr(self.coordinator, "frost_manager", None)
        mgr_fn = getattr(frost_mgr, "is_zone_in_frost_emergency", None) if frost_mgr is not None else None
        for zone in getattr(self.coordinator, "zones", []) or []:
            if not isinstance(zone, dict):
                continue
            zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name")
            if not zname:
                continue
            cid = zone.get("climate_id") or make_zone_entity_id(zname)
            if callable(frost_fn) and frost_fn(cid) is True:
                return True
            if callable(mgr_fn) and mgr_fn(cid) is True:
                return True
        return False

    def check_anti_seize(self, now: datetime | None = None) -> None:
        """Check if we need to run the anti-seize routine."""
        if not self.coordinator.get_persistent_data(KEY_ANTI_SEIZE_ENABLED, False):
            return

        if self._running or (self._task is not None and not self._task.done()):
            return

        if getattr(self.coordinator, "is_dhw_active", False) is True:
            _LOGGER.debug("Anti-seize deferred: DHW production is active")
            return

        if self._has_active_frost_emergency():
            _LOGGER.debug("Anti-seize deferred: frost emergency is active")
            return

        master_mode = getattr(self.coordinator, "master_hvac_mode", HVAC_MODE_HEAT)
        hp_backend = getattr(self.coordinator, "heat_pump_backend", None)
        if master_mode == HVAC_MODE_COOL and (
            (callable(getattr(self.coordinator, "get_master_state", None)) and self.coordinator.get_master_state() is True)
            or getattr(hp_backend, "_current_running_state", False) is True
        ):
            _LOGGER.debug("Anti-seize deferred: plant is actively cooling")
            return

        idle_seconds = time.monotonic() - self.coordinator.last_active_time
        idle_days = idle_seconds / 86400.0
        anti_seize_idle_days = self.coordinator.get_persistent_data(KEY_ANTI_SEIZE_IDLE_DAYS, 15)

        if idle_days >= anti_seize_idle_days:
            _LOGGER.info(
                "Anti-seize triggered. System idle for %.1f days (threshold: %d days).",
                idle_days,
                anti_seize_idle_days,
            )
            self._task = self.hass.async_create_task(self.async_execute())

    def trigger_manually(self) -> asyncio.Task:
        """Manually trigger anti-seize routine safely without competing tasks."""
        if self._running or (self._task is not None and not self._task.done()):
            return self._task
        self._task = self.hass.async_create_task(self.async_execute())
        return self._task

    async def _turn_boiler_on(self) -> None:
        """Turn on central plant generator(s) for anti-seize."""
        gas_enabled = getattr(self.coordinator, "enable_gas_heater", True) is not False
        hp_enabled = getattr(self.coordinator, "enable_heat_pump", False) is True
        boiler_backend = getattr(self.coordinator, "boiler_backend", None)
        hp_backend = getattr(self.coordinator, "heat_pump_backend", None)

        if gas_enabled and boiler_backend is not None:
            if (
                hp_backend is not None
                and getattr(hp_backend, "_current_running_state", False) is True
                and hasattr(hp_backend, "async_emergency_off")
            ):
                res_hp = hp_backend.async_emergency_off()
                if inspect.isawaitable(res_hp):
                    await res_hp
            demand = ANTI_SEIZE_MODULATING_DEMAND if getattr(boiler_backend, "is_modulating", False) is True else 100.0
            await boiler_backend.async_update(demand, "Anti-Seize", False)
        elif not gas_enabled and hp_enabled and hp_backend is not None:
            demand = ANTI_SEIZE_MODULATING_DEMAND if getattr(hp_backend, "is_modulating", False) is True else 100.0
            await hp_backend.async_update(demand, "Anti-Seize", False)
        elif getattr(self.coordinator, "boiler_switch", None):
            await self.hass.services.async_call(
                "switch",
                SERVICE_TURN_ON,
                {ATTR_ENTITY_ID: self.coordinator.boiler_switch},
                blocking=False,
            )

    async def _turn_boiler_off(self) -> None:
        """Turn off central plant generator(s) after anti-seize."""
        boiler_backend = getattr(self.coordinator, "boiler_backend", None)
        hp_backend = getattr(self.coordinator, "heat_pump_backend", None)
        hp_enabled = getattr(self.coordinator, "enable_heat_pump", False) is True

        if boiler_backend is not None:
            await boiler_backend.async_update(0.0, None, False)
            status_reason = getattr(boiler_backend, "_status_reason", None) or getattr(
                boiler_backend, "status_reason", ""
            )
            if isinstance(status_reason, str) and status_reason.startswith("HOLD_ON"):
                if hasattr(boiler_backend, "async_emergency_off"):
                    await boiler_backend.async_emergency_off()
        elif getattr(self.coordinator, "boiler_switch", None):
            await self.hass.services.async_call(
                "switch",
                SERVICE_TURN_OFF,
                {ATTR_ENTITY_ID: self.coordinator.boiler_switch},
                blocking=False,
            )

        if hp_enabled and hp_backend is not None and inspect.iscoroutinefunction(getattr(hp_backend, "async_emergency_off", None)):
            await hp_backend.async_emergency_off()

    async def async_execute(self) -> None:
        """Execute the anti-seize routine."""
        if self._running:
            return
        self._running = True

        try:
            _LOGGER.info("Starting Anti-seize routine...")

            # 1. Save current state of all enabled zones and open them
            self._pre_anti_seize_state.clear()
            self._pre_anti_seize_demand.clear()
            zones_to_open = []

            for zone in self.coordinator.zones:
                if not isinstance(zone, dict):
                    continue
                zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name")
                if not zname:
                    continue
                climate_id = zone.get("climate_id") or make_zone_entity_id(zname)
                if not zone.get(CONF_ZONE_ANTI_SEIZE, True):
                    _LOGGER.debug("Skipping zone %s (anti-seize disabled)", climate_id)
                    continue

                split_role = zone.get(CONF_ZONE_SPLIT_ROLE, zone.get("split_role"))
                if split_role == SPLIT_ROLE_COOLING_ONLY:
                    _LOGGER.debug("Skipping zone %s (cooling_only split)", climate_id)
                    continue

                if hasattr(self.coordinator, "split_manager") and self.coordinator.split_manager:
                    split_info = self.coordinator.split_manager.get_split_info(climate_id)
                    if split_info and split_info.get("split_role") == SPLIT_ROLE_COOLING_ONLY:
                        _LOGGER.debug("Skipping zone %s (cooling_only split)", climate_id)
                        continue

                get_real = getattr(self.coordinator, "get_real_entity_id", None)
                resolved = get_real(climate_id) if callable(get_real) else None
                real_id = resolved if isinstance(resolved, str) and resolved else climate_id
                state = self.hass.states.get(real_id)
                if state:
                    self._pre_anti_seize_state[climate_id] = state.state
                    if hasattr(self.coordinator, "get_zone_demand"):
                        try:
                            self._pre_anti_seize_demand[climate_id] = float(
                                self.coordinator.get_zone_demand(climate_id)
                            )
                        except (ValueError, TypeError):
                            self._pre_anti_seize_demand[climate_id] = 0.0
                    zones_to_open.append(climate_id)

            if not zones_to_open:
                _LOGGER.info("No zones enabled for anti-seize. Skipping routine.")
                self.coordinator.reset_last_active_time()
                return

            _LOGGER.debug("Opening zones: %s", zones_to_open)
            for climate_id in zones_to_open:
                await self.coordinator._async_set_hvac_mode(climate_id, HVAC_MODE_HEAT)
                if hasattr(self.coordinator, "set_zone_demand"):
                    self.coordinator.set_zone_demand(climate_id, 100.0)

            # 2. Wait for valves to open
            valve_delay = getattr(self.coordinator, "_valve_delay", 0)
            if valve_delay > 0:
                _LOGGER.debug("Waiting %s seconds for valves to open...", valve_delay)
                await asyncio.sleep(valve_delay)

            # 3. Fire boiler if configured
            anti_seize_boiler = self.coordinator.get_persistent_data(CONF_ANTI_SEIZE_BOILER, False)
            if anti_seize_boiler:
                _LOGGER.debug("Activating boiler for anti-seize...")
                await self._turn_boiler_on()

            # 4. Wait for duration (and exercise external circulators / direct mixers safely when generator is OFF)
            anti_seize_duration = self.coordinator.get_persistent_data(KEY_ANTI_SEIZE_DURATION, 2)
            duration_seconds = anti_seize_duration * 60
            circ_mgr = getattr(self.coordinator, "circulator_manager", None)
            has_circs = (
                circ_mgr is not None
                and getattr(circ_mgr, "has_circulators", False) is True
                and inspect.iscoroutinefunction(getattr(circ_mgr, "async_exercise_anti_seize", None))
            )
            mixer_mgr = getattr(self.coordinator, "mixing_valve_manager", None)
            has_mixers = (
                mixer_mgr is not None
                and getattr(mixer_mgr, "has_mixing_valves", False) is True
                and inspect.iscoroutinefunction(getattr(mixer_mgr, "async_exercise_anti_seize", None))
            )

            async def _exercise_hydraulics(dur_s: float) -> None:
                tasks = []
                if has_circs:
                    blocked_cids = (
                        mixer_mgr.get_blocked_circulator_ids()
                        if has_mixers and callable(getattr(mixer_mgr, "get_blocked_circulator_ids", None))
                        else set()
                    )
                    try:
                        tasks.append(circ_mgr.async_exercise_anti_seize(dur_s, blocked_circulators=blocked_cids))
                    except TypeError:
                        tasks.append(circ_mgr.async_exercise_anti_seize(dur_s))
                if has_mixers:
                    tasks.append(mixer_mgr.async_exercise_anti_seize(dur_s))
                if tasks:
                    await asyncio.gather(*tasks)

            if (has_circs or has_mixers) and not anti_seize_boiler:
                _LOGGER.debug("Exercising external hydraulics for anti-seize (generator OFF)...")
                await _exercise_hydraulics(float(duration_seconds))
            else:
                _LOGGER.debug("Running anti-seize for %d seconds...", duration_seconds)
                await asyncio.sleep(duration_seconds)

            # 5. Turn off boiler if we turned it on
            if anti_seize_boiler:
                _LOGGER.debug("Deactivating boiler after anti-seize...")
                await self._turn_boiler_off()
                if has_circs or has_mixers:
                    _LOGGER.debug("Exercising external hydraulics after boiler shutdown...")
                    await _exercise_hydraulics(min(60.0, float(duration_seconds)))

            # 6. Restore all zones
            _LOGGER.debug("Restoring zones to pre-anti-seize state...")
            for climate_id, old_state in self._pre_anti_seize_state.items():
                if hasattr(self.coordinator, "set_zone_demand") and climate_id in self._pre_anti_seize_demand:
                    self.coordinator.set_zone_demand(climate_id, self._pre_anti_seize_demand[climate_id])
                await self.coordinator._async_set_hvac_mode(climate_id, old_state)

            _LOGGER.info("Anti-seize routine completed successfully.")
            self.coordinator.reset_last_active_time()

        except asyncio.CancelledError:
            _LOGGER.warning("Anti-seize routine was cancelled! Initiating emergency shutdown of boiler and valves.")

            async def _emergency_cleanup():
                frost_mgr = getattr(self.coordinator, "frost_manager", None)
                any_frost = self._has_active_frost_emergency()
                if not any_frost:
                    await self._turn_boiler_off()
                for climate_id, old_state in self._pre_anti_seize_state.items():
                    if (
                        frost_mgr is not None
                        and callable(getattr(frost_mgr, "is_zone_in_frost_emergency", None))
                        and frost_mgr.is_zone_in_frost_emergency(climate_id) is True
                    ):
                        continue
                    if hasattr(self.coordinator, "set_zone_demand") and climate_id in self._pre_anti_seize_demand:
                        self.coordinator.set_zone_demand(climate_id, self._pre_anti_seize_demand[climate_id])
                    await self.coordinator._async_set_hvac_mode(climate_id, old_state)

            self.hass.async_create_task(_emergency_cleanup())
            raise
        except Exception as e:
            _LOGGER.error("Error during anti-seize routine: %s", e)
            try:
                await self._turn_boiler_off()
                for climate_id, old_state in self._pre_anti_seize_state.items():
                    if hasattr(self.coordinator, "set_zone_demand") and climate_id in self._pre_anti_seize_demand:
                        self.coordinator.set_zone_demand(climate_id, self._pre_anti_seize_demand[climate_id])
                    await self.coordinator._async_set_hvac_mode(climate_id, old_state)
            except Exception as cleanup_err:
                _LOGGER.error("Error during anti-seize emergency cleanup: %s", cleanup_err)
        finally:
            self._running = False
            self._task = None

    def stop(self) -> None:
        """Cancel running anti-seize task if any."""
        if self._task and not self._task.done():
            self._task.cancel()
            self._task = None
