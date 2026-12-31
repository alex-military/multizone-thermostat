"""Master HVAC operation and whole-house coordination for Multizone Thermostat."""
from __future__ import annotations
import asyncio
import inspect

import logging
from typing import Any

from homeassistant.components.climate import (
    DOMAIN as CLIMATE_DOMAIN,
    HVACMode,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_TEMPERATURE,
    ATTR_HVAC_MODE,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE

from .const import (
    CONF_ZONE_NAME,
    CONF_MASTER_HVAC_MODE,
    HVAC_MODE_HEAT,
    HVAC_MODE_COOL,
    HVAC_MODE_OFF,
    ZONE_MODE_BYPASS,
    from_celsius,
    is_diagnostic_zone,
    make_zone_entity_id,
)

_LOGGER = logging.getLogger(__name__)


class MasterController:
    """Coordinates master whole-house HVAC operation (heat, cool, master on, master off)."""

    def __init__(self, coordinator: Any) -> None:
        """Initialize the MasterController."""
        self.coordinator = coordinator
        self.hass = coordinator.hass
        self._fallback_op_lock: asyncio.Lock | None = None
        self._fallback_op_seq: int = 0
        self._fallback_mode_seq: int = 0

    def _get_op_lock(self) -> asyncio.Lock:
        """Return the per-coordinator asyncio.Lock serializing master commands."""
        lock = getattr(self.coordinator, "_master_op_lock", None)
        if not isinstance(lock, asyncio.Lock):
            if self._fallback_op_lock is None:
                self._fallback_op_lock = asyncio.Lock()
            lock = self._fallback_op_lock
            try:
                setattr(self.coordinator, "_master_op_lock", lock)
            except AttributeError:
                pass
        return lock

    def _current_op_seq(self) -> int:
        """Return the current monotonic master operation sequence token."""
        raw = getattr(self.coordinator, "_master_op_seq", None)
        if isinstance(raw, int) and not isinstance(raw, bool):
            return raw
        return self._fallback_op_seq

    def _next_op_token(self) -> int:
        """Advance and return a new monotonic master operation sequence token."""
        seq = self._current_op_seq() + 1
        self._fallback_op_seq = seq
        try:
            setattr(self.coordinator, "_master_op_seq", seq)
        except AttributeError:
            pass
        return seq

    def _is_superseded(self, token: int) -> bool:
        """Return True if a newer master operation has superseded token."""
        return self._current_op_seq() != token

    def _current_mode_seq(self) -> int:
        """Return the current monotonic master HVAC mode sequence token."""
        raw = getattr(self.coordinator, "_master_mode_seq", None)
        if isinstance(raw, int) and not isinstance(raw, bool):
            return raw
        return self._fallback_mode_seq

    def _next_mode_token(self) -> int:
        """Advance and return a new monotonic master HVAC mode sequence token."""
        seq = self._current_mode_seq() + 1
        self._fallback_mode_seq = seq
        try:
            setattr(self.coordinator, "_master_mode_seq", seq)
        except AttributeError:
            pass
        return seq

    def _is_mode_superseded(self, token: int) -> bool:
        """Return True if a newer master HVAC mode change has superseded token."""
        return self._current_mode_seq() != token

    async def async_set_master_hvac_mode(self, mode: str) -> None:
        """Set master operation mode ('heat' or 'cool') and coordinate whole-house operation."""
        if mode not in (HVAC_MODE_HEAT, HVAC_MODE_COOL):
            _LOGGER.warning("Invalid master HVAC mode: %s", mode)
            return

        self.coordinator.master_hvac_mode = mode
        mode_token = self._next_mode_token()
        master_on_now = bool(self.coordinator.get_master_state())
        op_token = self._next_op_token() if master_on_now else self._current_op_seq()

        async with self._get_op_lock():
            if self._is_mode_superseded(mode_token):
                return

            await self.coordinator.async_set_persistent_data(CONF_MASTER_HVAC_MODE, mode)
            if self._is_mode_superseded(mode_token):
                return

            _LOGGER.info("Master HVAC mode set to '%s'", mode)

            if "master_operation_mode" in self.coordinator._select_entities:
                self.coordinator._select_entities["master_operation_mode"].async_write_ha_state()

            if "global_preset" in self.coordinator._select_entities:
                self.coordinator._select_entities["global_preset"].async_write_ha_state()

            sched_mgr_pre = getattr(self.coordinator, "schedule_manager", None)
            if sched_mgr_pre is not None and isinstance(getattr(sched_mgr_pre, "_active_smart_starts", None), dict):
                sched_mgr_pre._active_smart_starts.clear()

            recorded_manual = False
            for zone in self.coordinator.zones:
                if is_diagnostic_zone(zone):
                    continue
                name = zone.get(CONF_ZONE_NAME)
                if not name:
                    continue
                cid = make_zone_entity_id(name)
                z_mode = self.coordinator.zone_manager.get_zone_mode(cid)
                if z_mode == ZONE_MODE_BYPASS:
                    continue
                t = self.coordinator.zone_manager.get_preset_temperature(
                    self.coordinator.zone_manager.current_global_preset, cid, mode
                )
                if t is not None and (mode != HVAC_MODE_COOL or self.coordinator.can_zone_cool(cid)):
                    t_val = float(t)
                    climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(cid)
                    if climate_ent is not None and hasattr(climate_ent, "_target_temperature"):
                        climate_ent._target_temperature = t_val
                    sched_mgr = getattr(self.coordinator, "schedule_manager", None)
                    if sched_mgr and getattr(sched_mgr, "scheduler_enabled", False) is True:
                        if self.coordinator.zone_manager.current_global_preset == "manual":
                            sched_mgr.record_manual_override(cid, t_val)
                            recorded_manual = True
            if recorded_manual and sched_mgr_pre is not None and hasattr(sched_mgr_pre, "async_save_to_storage"):
                res_save = sched_mgr_pre.async_save_to_storage()
                if inspect.isawaitable(res_save):
                    await res_save

            if self._is_superseded(op_token):
                return

            if self.coordinator.get_master_state():
                if mode == HVAC_MODE_COOL:
                    for zone in self.coordinator.zones:
                        if self._is_superseded(op_token):
                            return
                        if is_diagnostic_zone(zone):
                            continue
                        name = zone.get(CONF_ZONE_NAME)
                        if not name:
                            continue
                        cid = make_zone_entity_id(name)
                        z_mode = self.coordinator.zone_manager.get_zone_mode(cid)
                        if self.coordinator.can_zone_cool(cid) and z_mode != ZONE_MODE_BYPASS:
                            await self.async_set_hvac_mode(cid, HVAC_MODE_COOL)
                            if self._is_superseded(op_token):
                                return
                            t = self.coordinator.zone_manager.get_preset_temperature(
                                self.coordinator.zone_manager.current_global_preset, cid, HVAC_MODE_COOL
                            )
                            if t is not None:
                                await self._async_apply_zone_target(cid, float(t))
                        else:
                            await self.async_set_hvac_mode(cid, HVAC_MODE_OFF)
                else:
                    for zone in self.coordinator.zones:
                        if self._is_superseded(op_token):
                            return
                        if is_diagnostic_zone(zone):
                            continue
                        name = zone.get(CONF_ZONE_NAME)
                        if not name:
                            continue
                        cid = make_zone_entity_id(name)
                        z_mode = self.coordinator.zone_manager.get_zone_mode(cid)
                        if z_mode != ZONE_MODE_BYPASS:
                            await self.async_set_hvac_mode(cid, HVAC_MODE_HEAT)
                            if self._is_superseded(op_token):
                                return
                            t = self.coordinator.zone_manager.get_preset_temperature(
                                self.coordinator.zone_manager.current_global_preset, cid, HVAC_MODE_HEAT
                            )
                            if t is not None:
                                await self._async_apply_zone_target(cid, float(t))
                        else:
                            await self.async_set_hvac_mode(cid, HVAC_MODE_OFF)

            if self._is_superseded(op_token):
                return

            if hasattr(self.coordinator, "_master_switch") and self.coordinator._master_switch:
                self.coordinator._master_switch.async_write_ha_state()

            await self.coordinator.async_update_all_climates()
            if callable(getattr(self.coordinator, "async_notify_pid_entities", None)):
                self.coordinator.async_notify_pid_entities()

    async def async_apply_master_on(self) -> None:
        """Master turned ON: set current master HVAC mode (heat or cool) for capable enabled zones."""
        token = self._next_op_token()
        async with self._get_op_lock():
            if self._is_superseded(token):
                _LOGGER.debug("Master ON superseded before starting")
                return
            _LOGGER.debug("Master ON (mode: %s) → applying to all zones", self.coordinator.master_hvac_mode)
            if self.coordinator.master_hvac_mode == HVAC_MODE_COOL:
                for zone in self.coordinator.zones:
                    if self._is_superseded(token):
                        _LOGGER.debug("Master ON superseded during COOL loop")
                        return
                    if is_diagnostic_zone(zone):
                        continue
                    zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name")
                    if not zname:
                        continue
                    cid = zone.get("climate_id") or make_zone_entity_id(zname)
                    mode = self.coordinator.zone_manager.get_zone_mode(cid)
                    if self.coordinator.can_zone_cool(cid) and mode != ZONE_MODE_BYPASS:
                        await self.async_set_hvac_mode(cid, HVAC_MODE_COOL)
                        if self._is_superseded(token):
                            _LOGGER.debug("Master ON superseded before target apply on %s", cid)
                            return
                        t = self.coordinator.zone_manager.get_preset_temperature(
                            self.coordinator.zone_manager.current_global_preset, cid, HVAC_MODE_COOL
                        )
                        if t is not None:
                            await self._async_apply_zone_target(cid, float(t))
                    else:
                        await self.async_set_hvac_mode(cid, HVAC_MODE_OFF)
            else:
                for zone in self.coordinator.zones:
                    if self._is_superseded(token):
                        _LOGGER.debug("Master ON superseded during HEAT loop")
                        return
                    if is_diagnostic_zone(zone):
                        continue
                    zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name")
                    if not zname:
                        continue
                    cid = zone.get("climate_id") or make_zone_entity_id(zname)
                    mode = self.coordinator.zone_manager.get_zone_mode(cid)
                    if mode != ZONE_MODE_BYPASS:
                        await self.async_set_hvac_mode(cid, HVAC_MODE_HEAT)
                        if self._is_superseded(token):
                            _LOGGER.debug("Master ON superseded before target apply on %s", cid)
                            return
                        t = self.coordinator.zone_manager.get_preset_temperature(
                            self.coordinator.zone_manager.current_global_preset, cid, HVAC_MODE_HEAT
                        )
                        if t is not None:
                            await self._async_apply_zone_target(cid, float(t))
                    else:
                        await self.async_set_hvac_mode(cid, HVAC_MODE_OFF)

    async def async_apply_master_off(self) -> None:
        """Master turned OFF: turn off all non-frost zones and stop idle generators."""
        token = self._next_op_token()
        async with self._get_op_lock():
            if self._is_superseded(token):
                _LOGGER.debug("Master OFF superseded before starting")
                return
            _LOGGER.debug("Master OFF → turning off all zones")
            frost_mgr = getattr(self.coordinator, "frost_manager", None)
            any_frost_active = False
            for zone in self.coordinator.zones:
                if self._is_superseded(token):
                    _LOGGER.debug("Master OFF superseded during zone loop")
                    return
                if is_diagnostic_zone(zone):
                    continue
                zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name")
                if not zname:
                    continue
                climate_id = zone.get("climate_id") or make_zone_entity_id(zname)
                if (
                    frost_mgr is not None
                    and callable(getattr(frost_mgr, "is_zone_in_frost_emergency", None))
                    and frost_mgr.is_zone_in_frost_emergency(climate_id) is True
                ):
                    any_frost_active = True
                    _LOGGER.warning("Master OFF skipped for zone %s due to active frost emergency", climate_id)
                    continue
                await self.async_set_hvac_mode(climate_id, HVAC_MODE_OFF)

            if self._is_superseded(token):
                _LOGGER.debug("Master OFF superseded before generator emergency off")
                return

            if any_frost_active:
                _LOGGER.warning("Master OFF: keeping central generators available for active frost emergency")
                return

            # Boiler will auto-turn off via state change listener,
            # but we also force it off here for safety ignoring locks
            boiler_backend = getattr(
                getattr(self.coordinator, "plant_orchestrator", None), "boiler_backend", None
            ) or getattr(self.coordinator, "boiler_backend", None)
            if boiler_backend is not None and hasattr(boiler_backend, "async_emergency_off"):
                res_b = boiler_backend.async_emergency_off()
                if inspect.isawaitable(res_b):
                    await res_b
            if self._is_superseded(token):
                _LOGGER.debug("Master OFF superseded before heat pump emergency off")
                return
            hp_backend = getattr(self.coordinator, "heat_pump_backend", None) or getattr(
                getattr(self.coordinator, "plant_orchestrator", None), "heat_pump_backend", None
            )
            if hp_backend is not None and hasattr(hp_backend, "async_emergency_off"):
                res = hp_backend.async_emergency_off()
                if inspect.isawaitable(res):
                    await res

    async def _async_apply_zone_target(self, cid: str, t_val: float) -> None:
        """Apply internal Celsius target setpoint without triggering manual schedule overrides."""
        climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(cid)
        apply_fn = getattr(climate_ent, "async_apply_internal_target", None) if climate_ent is not None else None
        if inspect.iscoroutinefunction(apply_fn):
            await apply_fn(t_val)
            return
        get_real = getattr(self.coordinator, "get_real_entity_id", None)
        resolved_real = get_real(cid) if callable(get_real) else None
        real_eid = (
            resolved_real
            if isinstance(resolved_real, str) and resolved_real
            else (getattr(climate_ent, "entity_id", None) if climate_ent is not None else None) or cid
        )
        await self.hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_TEMPERATURE,
            {ATTR_ENTITY_ID: real_eid, ATTR_TEMPERATURE: round(from_celsius(t_val, self.hass), 1)},
            blocking=True,
        )

    async def async_set_hvac_mode(self, climate_entity: str, mode: str) -> None:
        """Set HVAC mode on a climate entity."""
        canon = self.coordinator.resolve_zone_id(climate_entity) if hasattr(self.coordinator, "resolve_zone_id") else climate_entity
        climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(canon)
        real_eid = (
            self.coordinator.get_real_entity_id(canon)
            if hasattr(self.coordinator, "get_real_entity_id")
            else (getattr(climate_ent, "entity_id", None) if climate_ent is not None else None) or canon
        )
        state = self.hass.states.get(real_eid) if hasattr(self.hass, "states") and self.hass.states else None
        if state is None:
            _LOGGER.warning("Climate entity %s not found, skipping", real_eid)
            return

        if climate_ent is not None:
            supported_modes = getattr(climate_ent, "hvac_modes", None)
            if isinstance(supported_modes, (list, tuple, set)):
                supported_strs = {getattr(m, "value", m) for m in supported_modes}
                if mode not in supported_strs:
                    _LOGGER.debug("Skipping unsupported mode %s for %s (supported: %s)", mode, canon, supported_strs)
                    return
            if hasattr(HVACMode, mode.upper()):
                climate_ent._hvac_mode = HVACMode(mode)
            else:
                climate_ent._hvac_mode = mode

        current_mode = state.state
        if current_mode == mode:
            return
        _LOGGER.debug("Setting %s → hvac_mode: %s", real_eid, mode)
        await self.hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: real_eid, ATTR_HVAC_MODE: mode},
            blocking=True,
        )
