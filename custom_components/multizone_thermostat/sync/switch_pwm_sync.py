"""Local zone switch PWM & central-plant hold coordination mixin."""
from __future__ import annotations

import time
from typing import Any

from homeassistant.components.climate import HVACMode
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    STATE_UNAVAILABLE,
)

from ..const import (
    DEFAULT_MIN_CYCLE_OFF,
    DEFAULT_MIN_CYCLE_ON,
    EMITTER_TYPE_RADIATOR,
    ZONE_ROLE_HYDRONIC,
)
from ..pwm_engine import PWMEngine


class SwitchPwmSyncMixin:
    """Handles phase-locked local PWM ticks and relay switch actuation."""

    def _get_relay_boiler_pwm(
        self, is_cooling: bool = False
    ) -> tuple[PWMEngine | None, float, bool, float]:
        """Return active relay boiler PWM engine, peak demand, state, and last change time."""
        if is_cooling:
            return None, 0.0, False, 0.0

        da = getattr(self._coordinator, "demand_aggregator", None)
        zone_roles = getattr(da, "_zone_roles", None) if da is not None else None
        if isinstance(zone_roles, dict):
            role = zone_roles.get(self._entity_id)
            if isinstance(role, str) and role != ZONE_ROLE_HYDRONIC:
                return None, 0.0, False, 0.0

        bb = getattr(self._coordinator, "boiler_backend", None)
        if bb is None or getattr(bb, "is_modulating", False) is True:
            return None, 0.0, False, 0.0

        boiler_pwm = getattr(bb, "_boiler_pwm", None)
        if not isinstance(boiler_pwm, PWMEngine):
            return None, 0.0, False, 0.0

        raw_demand = getattr(bb, "_last_demand", 0.0)
        boiler_demand = (
            float(raw_demand)
            if isinstance(raw_demand, (int, float)) and not isinstance(raw_demand, bool)
            else 0.0
        )
        boiler_on = bool(boiler_pwm.current_state)
        raw_change = getattr(bb, "_last_boiler_change", 0.0)
        last_boiler_change = (
            float(raw_change)
            if isinstance(raw_change, (int, float)) and not isinstance(raw_change, bool)
            else 0.0
        )
        return boiler_pwm, boiler_demand, boiler_on, last_boiler_change

    def _get_central_plant_hold_state(
        self, is_cooling: bool = False
    ) -> tuple[bool, bool]:
        """Return (is_in_hold_on, is_in_hold_off) across active gas/relay/OpenTherm/HP backends."""
        coord = self._coordinator
        if coord is None:
            return False, False

        da = getattr(coord, "demand_aggregator", None)
        zone_roles = getattr(da, "_zone_roles", None) if da is not None else None
        if isinstance(zone_roles, dict):
            role = zone_roles.get(self._entity_id)
            if isinstance(role, str) and role != ZONE_ROLE_HYDRONIC:
                return False, False

        gas_active = False
        gas_hold_on = False
        gas_hold_off = False
        if not is_cooling and getattr(coord, "enable_gas_heater", True) is not False:
            bb = getattr(coord, "boiler_backend", None)
            if bb is not None:
                gas_active = True
                gas_hold_on = getattr(bb, "is_in_hold_on", False) is True
                gas_hold_off = getattr(bb, "is_in_hold_off", False) is True

        hp_active = False
        hp_hold_on = False
        hp_hold_off = False
        hp_enabled = getattr(coord, "enable_heat_pump", False) is True
        hp_cool_ok = (not is_cooling) or (getattr(coord, "heat_pump_cooling", True) is True)
        if hp_enabled and hp_cool_ok:
            hp = getattr(coord, "heat_pump_backend", None)
            if hp is not None:
                hp_active = True
                hp_hold_on = getattr(hp, "is_in_hold_on", False) is True
                hp_hold_off = getattr(hp, "is_in_hold_off", False) is True

        hold_on = gas_hold_on or hp_hold_on
        # Phase 12 — Anti-deadheading: hold zone valve open while linked external pump is in overrun
        circ_mgr = getattr(coord, "circulator_manager", None)
        if (
            circ_mgr is not None
            and getattr(circ_mgr, "has_circulators", False) is True
            and circ_mgr.is_zone_in_pump_overrun(self._entity_id) is True
        ):
            hold_on = True
        if gas_active and hp_active:
            hold_off = gas_hold_off and hp_hold_off
        elif gas_active:
            hold_off = gas_hold_off
        elif hp_active:
            hold_off = hp_hold_off
        else:
            hold_off = False
        return hold_on, hold_off

    def _get_modulating_boiler_hold_state(
        self, is_cooling: bool = False
    ) -> tuple[bool, bool]:
        """Return (is_in_hold_on, is_in_hold_off) when coupled to a modulating central boiler."""
        if is_cooling or self._coordinator is None:
            return False, False

        da = getattr(self._coordinator, "demand_aggregator", None)
        zone_roles = getattr(da, "_zone_roles", None) if da is not None else None
        if isinstance(zone_roles, dict):
            role = zone_roles.get(self._entity_id)
            if isinstance(role, str) and role != ZONE_ROLE_HYDRONIC:
                return False, False

        bb = getattr(self._coordinator, "boiler_backend", None)
        if bb is None or getattr(bb, "is_modulating", False) is not True:
            return False, False

        return (
            getattr(bb, "is_in_hold_on", False) is True,
            getattr(bb, "is_in_hold_off", False) is True,
        )

    async def async_pwm_tick(
        self,
        master_hvac_mode: HVACMode,
        current_temp: float | None = None,
        target_temp: float | None = None,
    ) -> bool:
        """Evaluate local PWM for switches. Returns True if state changed."""
        if not self._switches:
            return False

        min_on_s = float(getattr(self._coordinator, "_min_cycle_on", DEFAULT_MIN_CYCLE_ON)) * 60.0
        min_off_s = float(getattr(self._coordinator, "_min_cycle_off", DEFAULT_MIN_CYCLE_OFF)) * 60.0

        now = time.monotonic()
        master_on = self._coordinator.get_master_state() if hasattr(self._coordinator, "get_master_state") else True
        zone_mode = self._coordinator.get_zone_mode(self._entity_id) if hasattr(self._coordinator, "get_zone_mode") else None
        is_cooling = master_hvac_mode in (HVACMode.COOL, "cool")
        hp_cooling_allowed = bool(getattr(self._coordinator, "enable_heat_pump", False) and getattr(self._coordinator, "heat_pump_cooling", True))

        boiler_pwm, boiler_demand, boiler_on, last_boiler_change = self._get_relay_boiler_pwm(
            is_cooling=is_cooling
        )
        plant_hold_on, plant_hold_off = self._get_central_plant_hold_state(is_cooling=is_cooling)
        target_interval = (
            max(self._base_pwm_interval, float(boiler_pwm.pwm_interval))
            if boiler_pwm is not None
            else self._base_pwm_interval
        )
        self._local_pwm.set_params(pwm_interval=target_interval, min_on=min_on_s, min_off=min_off_s)

        frost_fn = getattr(self, "_is_frost_emergency_override", None)
        frost_override = bool(frost_fn()) if callable(frost_fn) else False
        safety_override = self._is_safety_open_override()
        if frost_override or (safety_override and not (is_cooling and master_on)):
            new_pwm_state = True
        elif (
            not master_on
            or master_hvac_mode in (HVACMode.OFF, "off")
            or zone_mode == "bypass"
            or (is_cooling and (not hp_cooling_allowed or self._emitter_type == EMITTER_TYPE_RADIATOR))
        ):
            new_pwm_state = False
            self._local_pwm.current_state = False
            self._local_pwm._in_off_phase = False
        elif plant_hold_off:
            new_pwm_state = False
            self._local_pwm.current_state = False
            self._local_pwm._in_off_phase = False
            self._local_pwm._prev_demand = 0.0
        elif plant_hold_on and self._local_pwm_state:
            new_pwm_state = True
            self._local_pwm.current_state = True
            self._local_pwm._in_off_phase = False
        else:
            demand = float(self._coordinator.get_zone_demand(self._entity_id))
            trickle_floor = self._local_pwm.min_effective_demand()
            elapsed = now - self._last_pwm_change

            is_overshooting = False
            if (
                isinstance(current_temp, (int, float))
                and not isinstance(current_temp, bool)
                and isinstance(target_temp, (int, float))
                and not isinstance(target_temp, bool)
            ):
                is_overshooting = (
                    current_temp <= target_temp - 0.05
                    if is_cooling
                    else current_temp >= target_temp + 0.05
                )

            boiler_in_min_on = (
                boiler_pwm is not None
                and boiler_on
                and min_on_s > 0.0
                and last_boiler_change > 0.0
                and (now - last_boiler_change) < min_on_s
            )
            sole_peak_on_locked_boiler = (
                boiler_in_min_on
                and boiler_demand > 0.0
                and demand >= boiler_demand - 2.0
            )

            if is_overshooting and demand < 25.0:
                if self._local_pwm_state is False:
                    new_pwm_state = False
                    self._local_pwm.current_state = False
                    self._local_pwm._prev_demand = 0.0
                    self._local_pwm._in_off_phase = False
                elif not sole_peak_on_locked_boiler and (
                    demand <= 0.0 or elapsed >= min(60.0, min_on_s)
                ):
                    new_pwm_state = False
                    self._local_pwm.current_state = False
                    self._local_pwm._in_off_phase = True
                else:
                    new_pwm_state = True
            elif (
                boiler_pwm is not None
                and boiler_demand > 0.0
                and demand > 0.0
                and demand >= max(trickle_floor, boiler_demand - (5.0 if self._local_pwm_state else 2.0))
                and (
                    self._local_pwm_state
                    or boiler_on
                    or boiler_demand >= PWMEngine.CONTINUOUS_ON_THRESHOLD
                )
            ):
                # Relay boiler already modulates at peak demand; keep peak zone valve open
                new_pwm_state = True
                self._local_pwm.current_state = True
                self._local_pwm._in_off_phase = False
                self._local_pwm._prev_demand = demand
                self._local_pwm.cycle_start_time = boiler_pwm.cycle_start_time
            else:
                wanted_state = self._local_pwm.calculate(demand)
                if (
                    boiler_pwm is not None
                    and boiler_demand > 0.0
                    and boiler_demand < PWMEngine.CONTINUOUS_ON_THRESHOLD
                    and not boiler_on
                    and self._local_pwm_state is False
                    and wanted_state is True
                ):
                    new_pwm_state = False
                    self._local_pwm.current_state = False
                    self._local_pwm._in_off_phase = False
                    self._local_pwm._prev_demand = 0.0
                else:
                    new_pwm_state = wanted_state
                    if (
                        boiler_pwm is not None
                        and boiler_on
                        and self._local_pwm_state is False
                        and wanted_state is True
                    ):
                        rem_on = self._local_pwm.time_on - (now - boiler_pwm.cycle_start_time)
                        min_required = min(min_on_s, self._local_pwm.time_on)
                        if (
                            0.0 <= (now - boiler_pwm.cycle_start_time) < self._local_pwm.time_on
                            and rem_on >= min_required - 1e-6
                        ):
                            self._local_pwm.cycle_start_time = boiler_pwm.cycle_start_time

                    # Protect direct valve switches against short cycling across fluctuating demand
                    if wanted_state != self._local_pwm_state:
                        if self._local_pwm_state is True and not wanted_state:
                            if demand > 0.0 and min_on_s > 0.0 and elapsed < min_on_s:
                                new_pwm_state = True
                        elif self._local_pwm_state is False and wanted_state:
                            if demand < 99.0 and min_off_s > 0.0 and elapsed < min_off_s:
                                new_pwm_state = False

        changed = new_pwm_state != self._local_pwm_state
        if changed:
            self._local_pwm_state = new_pwm_state
            self._last_pwm_change = now
        await self.async_sync_switches()
        return changed

    async def async_sync_switches(self) -> None:
        """Turn local switches ON or OFF based on PWM state."""
        if not self._switches:
            return

        is_active = not self._local_pwm_state if self._invert_switch else self._local_pwm_state
        service = SERVICE_TURN_ON if is_active else SERVICE_TURN_OFF
        expected_state = STATE_ON if is_active else "off"

        for switch in self._switches:
            st = self.hass.states.get(switch)
            if not st or st.state == STATE_UNAVAILABLE:
                continue
            if st.state != expected_state:
                await self.hass.services.async_call(
                    "switch",
                    service,
                    {ATTR_ENTITY_ID: switch},
                    context=self._internal_context,
                )

    @property
    def local_pwm_state(self) -> bool:
        """Return the current local PWM state."""
        return self._local_pwm_state

