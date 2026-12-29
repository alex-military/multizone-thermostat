"""Mixing valve controller & Level-2 safety engine (Phase 12).

Supports mechanical mixing valves (declaration of max_flow_temp and primary_offset_c)
and electronic mixing valves with a local controller (ESPHome / PLC) receiving
a °C setpoint with 45s keepalive and step quantization.

Implements Level-2 software protections:
  - UFH max flow cap (40°C default; >45°C gated behind hardware_safety_ack)
  - Two-stage overtemperature trip (pre-alarm +2°C, emergency trip +4°C / 48°C abs for 30s)
  - Safe rearm hysteresis (< max - 3°C) & anti-bounce manual lockout (3 trips / 60 min)
  - Supply sensor watchdog (unavailable, stale, implausible, frozen sensor guard)
  - Actuator availability guard stopping linked circulators immediately
  - Soft-start ramp limit for cold UFH starts
  - Overrun recirculation & automatic Pump <-> Mixer linkage
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import logging
import math
import time
from typing import Any

from ..const import (
    CONF_MIXER_CONDENSATION_SENSOR,
    CONF_MIXER_DEHUMIDIFIER_ENTITY,
    CONF_MIXER_EMERGENCY_HOLD_S,
    CONF_MIXER_EMERGENCY_OFFSET,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_ID,
    CONF_MIXER_INVERT_OUTPUT,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_PI_KI,
    CONF_MIXER_PI_KP,
    CONF_MIXER_PRIMARY_OFFSET,
    CONF_MIXER_RETURN_SENSOR,
    CONF_MIXER_SETPOINT_ENTITY,
    CONF_MIXER_SOFT_START_RATE,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_MIXER_UFH_ABS_TRIP_TEMP,
    CONF_MIXER_VALVE_ENTITY,
    CONF_MIXER_VALVE_SCALE,
    CONF_MIXER_WEATHER_CURVE,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    DEFAULT_MIXER_EMERGENCY_HOLD_S,
    DEFAULT_MIXER_EMERGENCY_OFFSET_C,
    DEFAULT_MIXER_INVERT_OUTPUT,
    DEFAULT_MIXER_MIN_FLOW_C,
    DEFAULT_MIXER_PI_KI,
    DEFAULT_MIXER_PI_KP,
    DEFAULT_MIXER_PRIMARY_OFFSET_C,
    DEFAULT_MIXER_SENSOR_STALE_S,
    DEFAULT_MIXER_SOFT_START_RATE_C,
    DEFAULT_MIXER_UFH_ABS_TRIP_C,
    DEFAULT_MIXER_UFH_MAX_FLOW_C,
    DEFAULT_MIXER_UFH_WARN_MAX_FLOW_C,
    DEFAULT_MIXER_VALVE_SCALE,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
    ZONE_MODE_BYPASS,
    make_zone_entity_id,
    zone_calls_central_plant,
)
from ..utils import float_or, now_utc, opt_float, quantize_number_value, read_temp_sensor_c
from .flow_curve import create_flow_curve_for_emitter
from .mixer_actuators import (
    async_emergency_close_all,
    async_exercise_anti_seize,
    async_notify_critical,
    async_send_direct_valve_position,
    async_send_local_setpoint,
    step_direct_pi,
)
from .mixer_safety import (
    BLOCKING_SAFETY_STATES,
    SafetyAction,
    apply_soft_start_ramp,
    evaluate_actuator_guard,
    evaluate_condensation_guard,
    evaluate_frozen_sensor_guard,
    evaluate_inversion_guard,
    evaluate_lockout_guard,
    evaluate_overtemp_guard,
    evaluate_sensor_watchdog,
    reset_safety_state,
)

_LOGGER = logging.getLogger(__name__)


def _opt_float(val: Any) -> float | None:
    return opt_float(val)


def _float_or(val: Any, default: float) -> float:
    return float_or(val, default)


def _now_utc():
    return now_utc()


def _quantize_value(value: float, st: Any) -> float:
    return quantize_number_value(value, st, clamp_bounds=True)


@dataclass
class MixingValveConfig:
    """Typed configuration for a mixing valve circuit."""

    id: str
    name: str
    mixer_type: str = MIXER_TYPE_MECHANICAL
    setpoint_entity: str | None = None
    valve_entity: str | None = None
    supply_temp_sensor: str | None = None
    return_temp_sensor: str | None = None
    max_flow_temp: float = DEFAULT_MIXER_UFH_MAX_FLOW_C
    min_flow_temp: float = DEFAULT_MIXER_MIN_FLOW_C
    primary_offset_c: float = DEFAULT_MIXER_PRIMARY_OFFSET_C
    emitter_type: str = EMITTER_TYPE_UNDERFLOOR
    weather_curve: float | None = None
    soft_start_rate_c_per_15m: float = DEFAULT_MIXER_SOFT_START_RATE_C
    emergency_trip_offset_c: float = DEFAULT_MIXER_EMERGENCY_OFFSET_C
    ufh_abs_trip_temp: float = DEFAULT_MIXER_UFH_ABS_TRIP_C
    emergency_trip_hold_s: float = DEFAULT_MIXER_EMERGENCY_HOLD_S
    hardware_safety_ack: bool = False
    dehumidifier_entity: str | None = None
    condensation_sensor: str | None = None
    valve_scale: str = DEFAULT_MIXER_VALVE_SCALE
    invert_output: bool = DEFAULT_MIXER_INVERT_OUTPUT
    pi_kp: float = DEFAULT_MIXER_PI_KP
    pi_ki: float = DEFAULT_MIXER_PI_KI

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> MixingValveConfig:
        """Create MixingValveConfig safely from a configuration dict."""
        mid = str(data.get(CONF_MIXER_ID) or data.get(CONF_MIXER_NAME) or "")
        name = str(data.get(CONF_MIXER_NAME) or mid)
        raw_type = str(data.get(CONF_MIXER_TYPE) or MIXER_TYPE_MECHANICAL).lower()
        if raw_type not in (
            MIXER_TYPE_MECHANICAL,
            MIXER_TYPE_LOCAL_CONTROLLER,
            MIXER_TYPE_DIRECT_0_10V,
        ):
            raw_type = MIXER_TYPE_MECHANICAL
        return cls(
            id=mid,
            name=name,
            mixer_type=raw_type,
            setpoint_entity=data.get(CONF_MIXER_SETPOINT_ENTITY) or None,
            valve_entity=data.get(CONF_MIXER_VALVE_ENTITY) or None,
            supply_temp_sensor=data.get(CONF_MIXER_SUPPLY_SENSOR) or None,
            return_temp_sensor=data.get(CONF_MIXER_RETURN_SENSOR) or None,
            max_flow_temp=_float_or(data.get(CONF_MIXER_MAX_FLOW_TEMP), DEFAULT_MIXER_UFH_MAX_FLOW_C),
            min_flow_temp=_float_or(data.get(CONF_MIXER_MIN_FLOW_TEMP), DEFAULT_MIXER_MIN_FLOW_C),
            primary_offset_c=max(0.0, _float_or(data.get(CONF_MIXER_PRIMARY_OFFSET), DEFAULT_MIXER_PRIMARY_OFFSET_C)),
            emitter_type=str(data.get(CONF_MIXER_EMITTER_TYPE) or EMITTER_TYPE_UNDERFLOOR).lower(),
            weather_curve=_opt_float(data.get(CONF_MIXER_WEATHER_CURVE)),
            soft_start_rate_c_per_15m=max(
                0.0, _float_or(data.get(CONF_MIXER_SOFT_START_RATE), DEFAULT_MIXER_SOFT_START_RATE_C)
            ),
            emergency_trip_offset_c=max(
                0.5, _float_or(data.get(CONF_MIXER_EMERGENCY_OFFSET), DEFAULT_MIXER_EMERGENCY_OFFSET_C)
            ),
            ufh_abs_trip_temp=_float_or(data.get(CONF_MIXER_UFH_ABS_TRIP_TEMP), DEFAULT_MIXER_UFH_ABS_TRIP_C),
            emergency_trip_hold_s=max(
                0.0, _float_or(data.get(CONF_MIXER_EMERGENCY_HOLD_S), DEFAULT_MIXER_EMERGENCY_HOLD_S)
            ),
            hardware_safety_ack=bool(data.get(CONF_MIXER_HARDWARE_SAFETY_ACK, False)),
            dehumidifier_entity=data.get(CONF_MIXER_DEHUMIDIFIER_ENTITY) or None,
            condensation_sensor=data.get(CONF_MIXER_CONDENSATION_SENSOR) or None,
            valve_scale=str(data.get(CONF_MIXER_VALVE_SCALE) or DEFAULT_MIXER_VALVE_SCALE),
            invert_output=bool(data.get(CONF_MIXER_INVERT_OUTPUT, DEFAULT_MIXER_INVERT_OUTPUT)),
            pi_kp=max(0.1, _float_or(data.get(CONF_MIXER_PI_KP), DEFAULT_MIXER_PI_KP)),
            pi_ki=max(0.0, _float_or(data.get(CONF_MIXER_PI_KI), DEFAULT_MIXER_PI_KI)),
        )


@dataclass
class MixingValveRuntimeState:
    """Live runtime state and safety telemetry for a mixing valve."""

    target_flow_temp: float | None = None
    required_primary_flow_temp: float | None = None
    actual_supply_temp: float | None = None
    safety_state: str = "normal"
    is_anomaly: bool = False
    status_reason: str = "INIT"
    has_valid_supply: bool = False
    trip_timestamps: list[float] = field(default_factory=list)
    soft_start_cap: float | None = None
    last_setpoint_sent_mono: float | None = None
    last_sent_setpoint: float | None = None
    valve_position_pct: float | None = None
    _pi_integral: float = 0.0
    _last_sent_valve_pct: float | None = None
    _inversion_ref_temp: float | None = None
    _inversion_start_mono: float | None = None
    _overtemp_start_mono: float | None = None
    _frozen_ref_temp: float | None = None
    _frozen_start_mono: float | None = None
    _frozen_tripped: bool = False
    _last_tick_mono: float | None = None
    _last_notified_state: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Serialize public state for sensors and diagnostics."""
        return {
            "target_flow_temp": self.target_flow_temp,
            "required_primary_flow_temp": self.required_primary_flow_temp,
            "actual_supply_temp": self.actual_supply_temp,
            "valve_position_pct": self.valve_position_pct,
            "safety_state": self.safety_state,
            "is_anomaly": self.is_anomaly,
            "status_reason": self.status_reason,
            "trips_last_hour": len(self.trip_timestamps),
        }


class MixingValveManager:
    """Manages mixing valve circuits and enforces Level-2 safety protections."""

    def __init__(
        self,
        hass: Any,
        coordinator: Any,
        mixing_valves: list[dict[str, Any]] | None = None,
    ) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._configs: dict[str, MixingValveConfig] = {}
        self._states: dict[str, MixingValveRuntimeState] = {}
        for raw in mixing_valves or []:
            if not isinstance(raw, Mapping):
                continue
            cfg = MixingValveConfig.from_dict(raw)
            if not cfg.id:
                continue
            self._configs[cfg.id] = cfg
            self._states[cfg.id] = MixingValveRuntimeState()

    @property
    def has_mixing_valves(self) -> bool:
        """Return True if at least one mixing valve is configured."""
        return bool(self._configs)

    @property
    def configs(self) -> dict[str, MixingValveConfig]:
        """Return mapping of mixer IDs to configs."""
        return self._configs

    def get_zones_for_mixer(self, mixer_id: str) -> list[dict[str, Any]]:
        """Return all zone configuration dicts assigned to the given mixer."""
        zones = getattr(self.coordinator, "zones", None)
        if not isinstance(zones, list):
            return []
        return [
            z
            for z in zones
            if isinstance(z, dict) and z.get(CONF_ZONE_MIXING_VALVE_ID) == mixer_id
        ]

    def _resolve_zone_id(self, zone_id: str) -> str:
        resolve_fn = getattr(self.coordinator, "resolve_zone_id", None)
        if callable(resolve_fn):
            res = resolve_fn(zone_id)
            if isinstance(res, str) and res:
                return res
        return zone_id

    def get_zone_mixer_id(self, zone_id: str) -> str | None:
        """Return the mixing valve ID assigned to a zone, or None."""
        if not self._configs:
            return None
        canon = self._resolve_zone_id(zone_id)
        zones = getattr(self.coordinator, "zones", None)
        if not isinstance(zones, list):
            return None
        for z in zones:
            if not isinstance(z, dict):
                continue
            zname = z.get(CONF_ZONE_NAME) or z.get("zone_name") or ""
            zcid = z.get("climate_id") or (make_zone_entity_id(zname) if zname else "")
            if zcid == canon or zcid == zone_id:
                mid = z.get(CONF_ZONE_MIXING_VALVE_ID)
                return str(mid) if mid in self._configs else None
        return None

    def get_linked_circulator_ids(self, mixer_id: str) -> set[str]:
        """Return circulator IDs sharing at least one zone with the given mixer."""
        linked: set[str] = set()
        for z in self.get_zones_for_mixer(mixer_id):
            cid = z.get(CONF_ZONE_CIRCULATOR_ID)
            if isinstance(cid, str) and cid:
                linked.add(cid)
        return linked

    def is_mixer_underfloor(self, mixer_id: str) -> bool:
        """Return True if the mixer serves an underfloor heating (UFH) circuit."""
        cfg = self._configs.get(mixer_id)
        if cfg is None:
            return False
        if cfg.emitter_type == EMITTER_TYPE_UNDERFLOOR:
            return True
        for z in self.get_zones_for_mixer(mixer_id):
            if str(z.get(CONF_ZONE_EMITTER_TYPE) or "").lower() == EMITTER_TYPE_UNDERFLOOR:
                return True
        return False

    def effective_max_flow_temp(self, mixer_id: str) -> float:
        """Return enforced maximum flow temperature (UFH clamped to 45°C without hw ack)."""
        cfg = self._configs[mixer_id]
        eff_max = cfg.max_flow_temp
        if self.is_mixer_underfloor(mixer_id) and not cfg.hardware_safety_ack:
            eff_max = min(eff_max, DEFAULT_MIXER_UFH_WARN_MAX_FLOW_C)
        return max(cfg.min_flow_temp + 1.0, eff_max)

    def get_state(self, mixer_id: str) -> MixingValveRuntimeState | None:
        """Return runtime state for a mixer."""
        return self._states.get(mixer_id)

    def get_all_states(self) -> dict[str, dict[str, Any]]:
        """Return serialized runtime states for all configured mixers."""
        return {mid: st.to_dict() for mid, st in self._states.items()}

    def get_blocked_circulator_ids(self) -> set[str]:
        """Return circulator IDs that must be halted due to mixer trip/lockout/fault."""
        blocked: set[str] = set()
        for mid, st in self._states.items():
            if st.safety_state in BLOCKING_SAFETY_STATES:
                blocked.update(self.get_linked_circulator_ids(mid))
        return blocked

    def is_zone_circuit_blocked(self, zone_id: str) -> bool:
        """Return True if the zone's assigned mixer is in a blocking fault/trip state."""
        mid = self.get_zone_mixer_id(zone_id)
        if mid is None:
            return False
        st = self._states.get(mid)
        return st is not None and st.safety_state in BLOCKING_SAFETY_STATES

    def reset_safety_lockout(self, mixer_id: str) -> bool:
        """Manually reset lockout/emergency trip state and clear trip history."""
        state = self._states.get(mixer_id)
        if state is None:
            return False
        reset_safety_state(state)
        return True

    def get_required_primary_flow_temp(self) -> float | None:
        """Return highest primary flow temperature required across active non-blocked mixers."""
        reqs = [
            st.required_primary_flow_temp
            for st in self._states.values()
            if st.safety_state not in BLOCKING_SAFETY_STATES
            and st.safety_state != "pre_alarm"
            and st.required_primary_flow_temp is not None
        ]
        return max(reqs) if reqs else None

    def _compute_circuit_demand(self, cfg: MixingValveConfig, zone_demands: Mapping[str, float]) -> float:
        mode_fn = getattr(self.coordinator, "get_zone_mode", None)
        max_dem = 0.0
        for z in self.get_zones_for_mixer(cfg.id):
            if not zone_calls_central_plant(z):
                continue
            zname = z.get(CONF_ZONE_NAME) or z.get("zone_name") or ""
            zcid = z.get("climate_id") or (make_zone_entity_id(zname) if zname else "")
            if not zcid:
                continue
            if callable(mode_fn) and mode_fn(zcid) == ZONE_MODE_BYPASS:
                continue
            raw_d = zone_demands.get(zcid, 0.0)
            try:
                dem = float(raw_d) if raw_d is not None and not isinstance(raw_d, bool) else 0.0
            except (ValueError, TypeError):
                dem = 0.0
            if math.isfinite(dem) and dem > max_dem:
                max_dem = dem
        return max(0.0, min(100.0, max_dem))

    def _read_supply_temp_c(self, cfg: MixingValveConfig, hvac_mode: str) -> tuple[float | None, str | None]:
        """Read and validate mixer supply sensor. Returns ``(temp_c, error_reason)``."""
        temp_c, err = read_temp_sensor_c(
            self.hass, cfg.supply_temp_sensor, stale_s=DEFAULT_MIXER_SENSOR_STALE_S
        )
        if err is not None:
            return None, f"supply sensor {err}"
        if temp_c is None:
            return None, None
        if hvac_mode == HVAC_MODE_HEAT and (temp_c < 5.0 or temp_c > 95.0):
            return None, f"supply sensor implausible ({temp_c:.1f}°C)"
        return round(temp_c, 2), None

    async def _notify_critical(self, cfg: MixingValveConfig, state: MixingValveRuntimeState, tag: str, message: str) -> None:
        await async_notify_critical(self.hass, cfg, state, tag, message)

    async def _stop_linked_pumps(self, mixer_id: str, circulator_manager: Any, reason: str) -> None:
        if circulator_manager is None:
            return
        for cid in self.get_linked_circulator_ids(mixer_id):
            try:
                await circulator_manager.async_emergency_stop(cid, reason)
            except Exception as err:
                _LOGGER.error("Failed stopping linked circulator %s for mixer %s: %s", cid, mixer_id, err)

    async def _send_local_setpoint(
        self,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        target_c: float,
        now: float,
        force: bool = False,
    ) -> None:
        await async_send_local_setpoint(self.hass, cfg, state, target_c, now, force=force)

    def _step_direct_pi(
        self,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        target_c: float,
        supply_c: float,
        dt_s: float,
        hvac_mode: str,
    ) -> float:
        """Compute next direct 0-10V / 0-100% valve position (%) with deadband, anti-windup, and rate limit."""
        return step_direct_pi(cfg, state, target_c, supply_c, dt_s, hvac_mode)

    async def _send_direct_valve_position(
        self,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        position_pct: float,
        force: bool = False,
    ) -> None:
        """Actuate a direct 0-10V / 0-100% mixing valve with inversion, scale, and anti-wear deadband."""
        await async_send_direct_valve_position(self.hass, cfg, state, position_pct, force=force)

    async def _apply_safety_action(
        self,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        action: SafetyAction,
        now: float,
        circulator_manager: Any,
    ) -> None:
        if action.stop_pumps_reason is not None:
            await self._stop_linked_pumps(cfg.id, circulator_manager, action.stop_pumps_reason)
        if action.local_setpoint_c is not None:
            await self._send_local_setpoint(
                cfg, state, action.local_setpoint_c, now, force=action.force_local
            )
        if action.direct_valve_pct is not None:
            await self._send_direct_valve_position(
                cfg, state, action.direct_valve_pct, force=action.force_direct
            )
        if action.notify_tag and action.notify_message:
            await self._notify_critical(cfg, state, action.notify_tag, action.notify_message)

    async def async_emergency_close_all(self) -> None:
        """Command all electronic mixing valves to their safe closed/minimum position."""
        await async_emergency_close_all(self.hass, self._configs, self._states)

    async def async_exercise_anti_seize(self, duration_s: float = 60.0) -> None:
        """Exercise direct 0-10V mixing valves 0% -> 100% -> 0% (ONLY when generator is OFF)."""
        await async_exercise_anti_seize(self.hass, self._configs, self._states, duration_s=duration_s)

    async def _update_single_mixer(
        self,
        mid: str,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        zone_demands: Mapping[str, float],
        hvac_mode: str,
        outdoor_temp_c: float | None,
        weather_curve: float,
        frost_emergency: bool,
        circulator_manager: Any,
        dp_floors: Mapping[str, float],
        cond_blocked: set[str],
        now: float,
        states: Any,
    ) -> None:
        dt_s = max(0.0, now - state._last_tick_mono) if state._last_tick_mono is not None else 0.0
        state._last_tick_mono = now

        circuit_demand = self._compute_circuit_demand(cfg, zone_demands)
        eff_demand = max(circuit_demand, 100.0) if (frost_emergency and circuit_demand <= 0.0) else circuit_demand
        linked_cids = self.get_linked_circulator_ids(mid)
        linked_pump_running = False
        linked_pump_overrun = False
        if circulator_manager is not None:
            for cid in linked_cids:
                pst = circulator_manager.get_state(cid)
                if pst is not None:
                    if pst.is_running:
                        linked_pump_running = True
                    if pst.in_overrun:
                        linked_pump_overrun = True

        is_ufh = self.is_mixer_underfloor(mid)
        eff_max = self.effective_max_flow_temp(mid)

        # 1. Manual / inversion lockout guard
        action = evaluate_lockout_guard(cfg, state)
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 2. Actuator availability guard (local_controller & direct_0_10v)
        actuator_ent = (
            cfg.setpoint_entity
            if cfg.mixer_type == MIXER_TYPE_LOCAL_CONTROLLER
            else (cfg.valve_entity if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V else None)
        )
        act_available = True
        if cfg.mixer_type in (MIXER_TYPE_LOCAL_CONTROLLER, MIXER_TYPE_DIRECT_0_10V) and actuator_ent:
            act_st = states.get(actuator_ent) if states is not None else None
            act_raw = getattr(act_st, "state", None) if act_st is not None else None
            act_available = not (act_st is None or str(act_raw).lower() in ("unavailable", "unknown", "none", ""))
        action = evaluate_actuator_guard(
            cfg, state, actuator_ent, act_available, eff_demand, linked_pump_running
        )
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 3. Supply temperature sensor watchdog (mandatory for direct_0_10v)
        supply_c, sensor_err = self._read_supply_temp_c(cfg, hvac_mode)
        if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V and not cfg.supply_temp_sensor:
            sensor_err = "supply sensor required for direct 0-10V"
        state.actual_supply_temp = supply_c
        action = evaluate_sensor_watchdog(
            cfg, state, supply_c, sensor_err, is_ufh, eff_demand, linked_pump_running
        )
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 4. Condensation lockout (COOL)
        action = evaluate_condensation_guard(cfg, state, mid, hvac_mode, cond_blocked, dp_floors, is_ufh)
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 4b. Anti-inversion / stuck-open guard (direct_0_10v, HEAT)
        action = evaluate_inversion_guard(cfg, state, hvac_mode, supply_c, eff_max, now)
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 5. Two-stage overtemperature protection (HEAT)
        action = evaluate_overtemp_guard(cfg, state, hvac_mode, supply_c, eff_max, is_ufh, now)
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 5b. Preserve latched frozen-sensor fault before idle cleanup can clear _frozen_ref_temp
        if state._frozen_tripped:
            action = evaluate_frozen_sensor_guard(
                cfg, state, supply_c, cfg.min_flow_temp, eff_demand, linked_pump_running, bool(linked_cids), now
            )
            if action.halted:
                await self._apply_safety_action(cfg, state, action, now, circulator_manager)
                return

        # 6. Idle / overrun recirculation
        if eff_demand <= 0.0:
            state.required_primary_flow_temp = None
            state.soft_start_cap = None
            state._frozen_start_mono = None
            state._frozen_ref_temp = None
            state._pi_integral = 0.0
            state.target_flow_temp = cfg.min_flow_temp
            state.status_reason = (
                "OVERRUN_RECIRC - Safe minimum setpoint"
                if linked_pump_overrun
                else "IDLE - No circuit demand"
            )
            await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=linked_pump_overrun)
            await self._send_direct_valve_position(
                cfg, state, 0.0, force=(state._last_sent_valve_pct != 0.0)
            )
            return

        # 7. Safe startup guard when supply sensor is configured but not yet validated
        if (cfg.supply_temp_sensor or cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V) and not state.has_valid_supply:
            state.target_flow_temp = cfg.min_flow_temp
            state.required_primary_flow_temp = None
            state._pi_integral = 0.0
            state.status_reason = "SAFE_START - Waiting for valid supply reading"
            await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=False)
            await self._send_direct_valve_position(
                cfg, state, 0.0, force=(state._last_sent_valve_pct != 0.0)
            )
            return

        # 8. Target flow calculation (FlowCurve + soft-start ramp / dew-point floor)
        if hvac_mode == HVAC_MODE_COOL:
            floor_c = max(17.0 if is_ufh else 12.0, dp_floors.get(mid, 17.0 if is_ufh else 12.0))
            cool_max = max(floor_c + 2.0, 22.0)
            target_flow = round(max(floor_c, cool_max - (eff_demand / 100.0) * (cool_max - floor_c)), 1)
            state.target_flow_temp = target_flow
            state.required_primary_flow_temp = None
            state.status_reason = f"COOL - Target supply: {target_flow}°C (floor: {floor_c}°C)"
            await self._send_local_setpoint(cfg, state, target_flow, now, force=False)
            if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V and supply_c is not None:
                pos = self._step_direct_pi(cfg, state, target_flow, supply_c, dt_s, HVAC_MODE_COOL)
                await self._send_direct_valve_position(cfg, state, pos, force=False)
            return

        eff_curve = weather_curve if cfg.weather_curve is None else cfg.weather_curve
        curve = create_flow_curve_for_emitter(
            emitter_type=cfg.emitter_type,
            t_min=cfg.min_flow_temp,
            t_max=eff_max,
            curve_multiplier=max(0.0, float(eff_curve)),
            has_mixing_valve=False,
        )
        if outdoor_temp_c is not None and eff_curve > 0.0:
            raw_target = curve.flow_for_demand(eff_demand, outdoor_temp_c)
        else:
            raw_target = round(
                cfg.min_flow_temp + (eff_demand / 100.0) * (eff_max - cfg.min_flow_temp), 1
            )

        target_flow = apply_soft_start_ramp(cfg, state, raw_target, supply_c, dt_s, is_ufh)

        # 9. Frozen/detached supply sensor guard (HEAT)
        action = evaluate_frozen_sensor_guard(
            cfg, state, supply_c, target_flow, eff_demand, linked_pump_running, bool(linked_cids), now
        )
        if action.halted:
            await self._apply_safety_action(cfg, state, action, now, circulator_manager)
            return

        # 10. Publish target & required primary flow temperature, actuate local controller or direct 0-10V PI
        state.target_flow_temp = round(target_flow, 1)
        state.required_primary_flow_temp = round(target_flow + cfg.primary_offset_c, 1)
        state.status_reason = (
            f"ACTIVE - Target: {state.target_flow_temp}°C, Primary req: {state.required_primary_flow_temp}°C"
        )
        await self._send_local_setpoint(cfg, state, state.target_flow_temp, now, force=False)
        if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V and supply_c is not None:
            pos = self._step_direct_pi(cfg, state, state.target_flow_temp, supply_c, dt_s, HVAC_MODE_HEAT)
            await self._send_direct_valve_position(cfg, state, pos, force=False)

    async def async_update_all(
        self,
        zone_demands: Mapping[str, float],
        hvac_mode: str = HVAC_MODE_HEAT,
        outdoor_temp_c: float | None = None,
        weather_curve: float = 1.0,
        frost_emergency: bool = False,
        circulator_manager: Any = None,
        dew_point_floor_by_mixer: Mapping[str, float] | None = None,
        condensation_blocked_mixers: set[str] | None = None,
        now_mono: float | None = None,
    ) -> None:
        """Evaluate safety rules and update setpoints/primary requests for all mixing valves."""
        if not self._configs:
            return
        now = time.monotonic() if now_mono is None else float(now_mono)
        states = getattr(self.hass, "states", None)
        cond_blocked = condensation_blocked_mixers or set()
        dp_floors = dew_point_floor_by_mixer or {}

        for mid, cfg in self._configs.items():
            await self._update_single_mixer(
                mid=mid,
                cfg=cfg,
                state=self._states[mid],
                zone_demands=zone_demands,
                hvac_mode=hvac_mode,
                outdoor_temp_c=outdoor_temp_c,
                weather_curve=weather_curve,
                frost_emergency=frost_emergency,
                circulator_manager=circulator_manager,
                dp_floors=dp_floors,
                cond_blocked=cond_blocked,
                now=now,
                states=states,
            )
