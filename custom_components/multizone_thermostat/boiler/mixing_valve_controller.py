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
from datetime import datetime, timezone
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
    DEFAULT_MIXER_DEADBAND_C,
    DEFAULT_MIXER_EMERGENCY_HOLD_S,
    DEFAULT_MIXER_EMERGENCY_OFFSET_C,
    DEFAULT_MIXER_FROZEN_CHECK_S,
    DEFAULT_MIXER_FROZEN_MIN_DELTA_C,
    DEFAULT_MIXER_INVERSION_RISE_C,
    DEFAULT_MIXER_INVERSION_WINDOW_S,
    DEFAULT_MIXER_INVERT_OUTPUT,
    DEFAULT_MIXER_KEEPALIVE_S,
    DEFAULT_MIXER_MAX_STEP_PCT,
    DEFAULT_MIXER_MAX_TRIPS_PER_HOUR,
    DEFAULT_MIXER_MIN_CHANGE_PCT,
    DEFAULT_MIXER_MIN_FLOW_C,
    DEFAULT_MIXER_PI_KI,
    DEFAULT_MIXER_PI_KP,
    DEFAULT_MIXER_PRE_ALARM_OFFSET_C,
    DEFAULT_MIXER_PRIMARY_OFFSET_C,
    DEFAULT_MIXER_REARM_OFFSET_C,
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
    VALVE_SCALE_VOLT,
    ZONE_MODE_BYPASS,
    from_celsius,
    get_state_temp_unit,
    make_zone_entity_id,
    to_celsius,
    zone_calls_central_plant,
)
from .flow_curve import create_flow_curve_for_emitter

_LOGGER = logging.getLogger(__name__)

BLOCKING_SAFETY_STATES = frozenset(
    {
        "emergency_trip",
        "manual_lockout",
        "actuator_fault",
        "sensor_fault",
        "condensation_lockout",
        "inversion_fault",
    }
)


def _opt_float(val: Any) -> float | None:
    if val is None or val == "" or isinstance(val, bool):
        return None
    try:
        parsed = float(val)
    except (ValueError, TypeError):
        return None
    return parsed if math.isfinite(parsed) else None


def _float_or(val: Any, default: float) -> float:
    parsed = _opt_float(val)
    return parsed if parsed is not None else float(default)


def _now_utc() -> datetime:
    try:
        import homeassistant.util.dt as dt_util

        return dt_util.utcnow()
    except Exception:
        return datetime.now(timezone.utc)


def _quantize_value(value: float, st: Any) -> float:
    attrs = getattr(st, "attributes", None) if st is not None else None
    if not isinstance(attrs, Mapping):
        return round(value, 1)

    e_min = _opt_float(attrs.get("min"))
    e_max = _opt_float(attrs.get("max"))
    e_step = _opt_float(attrs.get("step"))

    val = value
    if e_min is not None:
        val = max(e_min, val)
    if e_max is not None:
        val = min(e_max, val)
    if e_step is not None and e_step > 0.0:
        if e_min is not None:
            val = e_min + round((val - e_min) / e_step) * e_step
        else:
            val = round(val / e_step) * e_step
        if e_min is not None:
            val = max(e_min, val)
        if e_max is not None:
            val = min(e_max, val)

    val = round(val, 4)
    if e_step is not None and e_step >= 1.0 and float(e_step).is_integer() and (
        e_min is None or float(e_min).is_integer()
    ):
        val = float(int(round(val)))
    return val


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
        state.safety_state = "normal"
        state.is_anomaly = False
        state.trip_timestamps.clear()
        state._overtemp_start_mono = None
        state._frozen_start_mono = None
        state._frozen_ref_temp = None
        state._frozen_tripped = False
        state._last_notified_state = None
        state._pi_integral = 0.0
        state._inversion_ref_temp = None
        state._inversion_start_mono = None
        state.valve_position_pct = 0.0
        state.status_reason = "NORMAL - Safety lockout reset"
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
        if not cfg.supply_temp_sensor:
            return None, None
        states = getattr(self.hass, "states", None)
        if states is None:
            return None, "supply sensor unavailable"
        st = states.get(cfg.supply_temp_sensor)
        if st is None:
            return None, "supply sensor unavailable"
        raw_state = getattr(st, "state", None)
        if raw_state is None or str(raw_state).strip().lower() in ("unavailable", "unknown", "none", ""):
            return None, f"supply sensor {raw_state or 'unavailable'}"
        try:
            val = float(raw_state)
        except (ValueError, TypeError):
            return None, "supply sensor non-numeric"
        if not math.isfinite(val):
            return None, "supply sensor non-finite"

        last_updated = getattr(st, "last_updated", None)
        if isinstance(last_updated, datetime):
            ts = last_updated if last_updated.tzinfo is not None else last_updated.replace(tzinfo=timezone.utc)
            if (_now_utc() - ts).total_seconds() > DEFAULT_MIXER_SENSOR_STALE_S:
                return None, "supply sensor stale"

        temp_c = to_celsius(val, get_state_temp_unit(st), self.hass)
        if hvac_mode == HVAC_MODE_HEAT and (temp_c < 5.0 or temp_c > 95.0):
            return None, f"supply sensor implausible ({temp_c:.1f}°C)"
        return round(temp_c, 2), None

    async def _notify_critical(self, cfg: MixingValveConfig, state: MixingValveRuntimeState, tag: str, message: str) -> None:
        if state._last_notified_state == tag:
            return
        state._last_notified_state = tag
        services = getattr(self.hass, "services", None)
        if services is None:
            return
        try:
            await services.async_call(
                "persistent_notification",
                "create",
                {
                    "notification_id": f"multizone_mixer_{cfg.id}_{tag}",
                    "title": f"Multizone Thermostat — Mixing Valve Safety ({cfg.name})",
                    "message": message,
                },
                blocking=False,
            )
        except Exception as err:
            _LOGGER.debug("Failed creating notification for mixer %s: %s", cfg.id, err)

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
        if cfg.mixer_type != MIXER_TYPE_LOCAL_CONTROLLER or not cfg.setpoint_entity:
            return
        states = getattr(self.hass, "states", None)
        st = states.get(cfg.setpoint_entity) if states is not None else None
        if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
            return

        domain = cfg.setpoint_entity.split(".", 1)[0] if "." in cfg.setpoint_entity else "number"
        out_val = float(target_c)
        if domain in ("number", "input_number"):
            unit = get_state_temp_unit(st)
            if unit and str(unit).strip().lower() in ("°f", "f", "fahrenheit"):
                out_val = round(from_celsius(target_c, unit=unit), 1)
            out_val = _quantize_value(out_val, st)
        else:
            out_val = round(from_celsius(target_c, self.hass), 1)

        value_changed = state.last_sent_setpoint is None or abs(out_val - state.last_sent_setpoint) >= 0.2
        keepalive_due = (
            state.last_setpoint_sent_mono is not None
            and (now - state.last_setpoint_sent_mono) >= DEFAULT_MIXER_KEEPALIVE_S
        )
        if not (force or value_changed or keepalive_due):
            return

        try:
            if domain in ("number", "input_number"):
                await self.hass.services.async_call(
                    domain,
                    "set_value",
                    {"entity_id": cfg.setpoint_entity, "value": out_val},
                    blocking=False,
                )
            elif domain == "climate":
                await self.hass.services.async_call(
                    "climate",
                    "set_temperature",
                    {"entity_id": cfg.setpoint_entity, "temperature": out_val},
                    blocking=False,
                )
            state.last_sent_setpoint = out_val
            state.last_setpoint_sent_mono = now
        except Exception as err:
            _LOGGER.error("Failed sending setpoint to mixer %s (%s): %s", cfg.id, cfg.setpoint_entity, err)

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
        err = (target_c - supply_c) if hvac_mode != HVAC_MODE_COOL else (supply_c - target_c)
        prev = float(state.valve_position_pct or 0.0)
        if abs(err) <= DEFAULT_MIXER_DEADBAND_C:
            return round(prev, 1)

        eff_dt = min(max(dt_s, 1.0), 60.0) if dt_s > 0.0 else 15.0
        if not ((prev >= 100.0 and err > 0.0) or (prev <= 0.0 and err < 0.0)):
            state._pi_integral = max(0.0, min(100.0, state._pi_integral + err * cfg.pi_ki * eff_dt))

        raw_pos = max(0.0, min(100.0, err * cfg.pi_kp + state._pi_integral))
        delta = max(-DEFAULT_MIXER_MAX_STEP_PCT, min(DEFAULT_MIXER_MAX_STEP_PCT, raw_pos - prev))
        return round(max(0.0, min(100.0, prev + delta)), 1)

    async def _send_direct_valve_position(
        self,
        cfg: MixingValveConfig,
        state: MixingValveRuntimeState,
        position_pct: float,
        force: bool = False,
    ) -> None:
        """Actuate a direct 0-10V / 0-100% mixing valve with inversion, scale, and anti-wear deadband."""
        if cfg.mixer_type != MIXER_TYPE_DIRECT_0_10V or not cfg.valve_entity:
            return
        pos = round(max(0.0, min(100.0, float(position_pct))), 1)
        state.valve_position_pct = pos

        if (
            not force
            and state._last_sent_valve_pct is not None
            and abs(pos - state._last_sent_valve_pct) < DEFAULT_MIXER_MIN_CHANGE_PCT
            and pos not in (0.0, 100.0)
        ):
            return

        states = getattr(self.hass, "states", None)
        st = states.get(cfg.valve_entity) if states is not None else None
        if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
            return

        effective_pct = (100.0 - pos) if cfg.invert_output else pos
        domain = cfg.valve_entity.split(".", 1)[0] if "." in cfg.valve_entity else "number"
        try:
            if domain == "valve":
                await self.hass.services.async_call(
                    "valve",
                    "set_valve_position",
                    {"entity_id": cfg.valve_entity, "position": int(round(effective_pct))},
                    blocking=False,
                )
            else:
                target_domain = domain if domain in ("number", "input_number") else "number"
                out_val = (effective_pct / 10.0) if cfg.valve_scale == VALVE_SCALE_VOLT else effective_pct
                out_val = _quantize_value(out_val, st)
                await self.hass.services.async_call(
                    target_domain,
                    "set_value",
                    {"entity_id": cfg.valve_entity, "value": out_val},
                    blocking=False,
                )
            state._last_sent_valve_pct = pos
        except Exception as err:
            _LOGGER.error("Failed setting direct mixing valve %s (%s): %s", cfg.id, cfg.valve_entity, err)

    async def async_emergency_close_all(self) -> None:
        """Command all electronic mixing valves to their safe closed/minimum position."""
        now = time.monotonic()
        for mid, cfg in self._configs.items():
            state = self._states[mid]
            state.required_primary_flow_temp = None
            state.target_flow_temp = cfg.min_flow_temp
            state.soft_start_cap = None
            state._frozen_start_mono = None
            state._frozen_ref_temp = None
            state._pi_integral = 0.0
            if cfg.mixer_type == MIXER_TYPE_LOCAL_CONTROLLER:
                await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
            elif cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V:
                await self._send_direct_valve_position(cfg, state, 0.0, force=True)

    async def async_exercise_anti_seize(self, duration_s: float = 60.0) -> None:
        """Exercise direct 0-10V mixing valves 0% -> 100% -> 0% (ONLY when generator is OFF)."""
        import asyncio

        if not self._configs:
            return
        states = getattr(self.hass, "states", None)
        activated: list[tuple[MixingValveConfig, MixingValveRuntimeState]] = []
        try:
            for mid, cfg in self._configs.items():
                if cfg.mixer_type != MIXER_TYPE_DIRECT_0_10V or not cfg.valve_entity:
                    continue
                state = self._states[mid]
                if state.safety_state in ("manual_lockout", "inversion_fault", "emergency_trip"):
                    continue
                st = states.get(cfg.valve_entity) if states is not None else None
                if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
                    continue
                await self._send_direct_valve_position(cfg, state, 100.0, force=True)
                state.status_reason = "ANTI_SEIZE - Exercising mixing valve"
                activated.append((cfg, state))
            if activated and duration_s > 0.0:
                await asyncio.sleep(float(duration_s))
        finally:
            for cfg, state in activated:
                try:
                    state._pi_integral = 0.0
                    await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                    state.status_reason = "IDLE - Anti-seize complete"
                except Exception as err:
                    _LOGGER.error("Failed closing mixing valve %s after anti-seize: %s", cfg.id, err)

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
            state = self._states[mid]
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

            # 1. Manual / inversion lockout guard (requires explicit reset_safety_lockout)
            if state.safety_state in ("manual_lockout", "inversion_fault"):
                state.is_anomaly = True
                state.required_primary_flow_temp = None
                state.target_flow_temp = cfg.min_flow_temp
                state._pi_integral = 0.0
                await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=False)
                await self._send_direct_valve_position(cfg, state, 0.0, force=False)
                continue

            # 2. Actuator availability guard (local_controller & direct_0_10v)
            actuator_ent = (
                cfg.setpoint_entity
                if cfg.mixer_type == MIXER_TYPE_LOCAL_CONTROLLER
                else (cfg.valve_entity if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V else None)
            )
            if cfg.mixer_type in (MIXER_TYPE_LOCAL_CONTROLLER, MIXER_TYPE_DIRECT_0_10V) and actuator_ent:
                act_st = states.get(actuator_ent) if states is not None else None
                act_raw = getattr(act_st, "state", None) if act_st is not None else None
                if act_st is None or str(act_raw).lower() in ("unavailable", "unknown", "none", ""):
                    if eff_demand > 0.0 or linked_pump_running:
                        state.safety_state = "actuator_fault"
                        state.is_anomaly = True
                        state.required_primary_flow_temp = None
                        state._pi_integral = 0.0
                        state.status_reason = f"FAULT - Actuator {actuator_ent} unavailable"
                        await self._stop_linked_pumps(mid, circulator_manager, "Mixer actuator unavailable")
                        await self._notify_critical(
                            cfg,
                            state,
                            "actuator_fault",
                            f"Mixing valve actuator `{actuator_ent}` is unavailable. Linked circulators halted.",
                        )
                        continue
                elif state.safety_state == "actuator_fault":
                    state.safety_state = "normal"
                    state.is_anomaly = False
                    state._last_notified_state = None

            # 3. Supply temperature sensor watchdog (mandatory for direct_0_10v)
            supply_c, sensor_err = self._read_supply_temp_c(cfg, hvac_mode)
            if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V and not cfg.supply_temp_sensor:
                sensor_err = "supply sensor required for direct 0-10V"
            state.actual_supply_temp = supply_c
            if sensor_err is not None:
                if (
                    eff_demand > 0.0
                    or linked_pump_running
                    or cfg.mixer_type in (MIXER_TYPE_LOCAL_CONTROLLER, MIXER_TYPE_DIRECT_0_10V)
                ):
                    state.safety_state = "sensor_fault"
                    state.is_anomaly = True
                    state.required_primary_flow_temp = None
                    state.target_flow_temp = cfg.min_flow_temp
                    state._pi_integral = 0.0
                    state.status_reason = f"FAULT - {sensor_err}"
                    if is_ufh or cfg.mixer_type != MIXER_TYPE_MECHANICAL:
                        await self._stop_linked_pumps(mid, circulator_manager, sensor_err)
                    await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
                    await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                    await self._notify_critical(
                        cfg,
                        state,
                        "sensor_fault",
                        f"Supply sensor error on mixer `{cfg.name}`: {sensor_err}. Circuit moved to safe state.",
                    )
                    continue
            else:
                if cfg.supply_temp_sensor and supply_c is not None:
                    state.has_valid_supply = True
                if state.safety_state == "sensor_fault" and not state._frozen_tripped:
                    state.safety_state = "normal"
                    state.is_anomaly = False
                    state._last_notified_state = None

            # 4. Condensation lockout (COOL)
            if hvac_mode == HVAC_MODE_COOL and mid in cond_blocked:
                state.safety_state = "condensation_lockout"
                state.is_anomaly = True
                state.required_primary_flow_temp = None
                state._pi_integral = 0.0
                state.status_reason = "LOCKOUT - Condensation / dew-point risk"
                await self._stop_linked_pumps(mid, circulator_manager, "Condensation risk lockout")
                cool_safe = max(17.0 if is_ufh else 12.0, dp_floors.get(mid, 17.0))
                state.target_flow_temp = cool_safe
                await self._send_local_setpoint(cfg, state, cool_safe, now, force=True)
                await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                continue
            elif state.safety_state == "condensation_lockout" and (hvac_mode != HVAC_MODE_COOL or mid not in cond_blocked):
                state.safety_state = "normal"
                state.is_anomaly = False
                state._last_notified_state = None

            # 4b. Anti-inversion / stuck-open guard (direct_0_10v, HEAT)
            if (
                cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V
                and hvac_mode == HVAC_MODE_HEAT
                and supply_c is not None
            ):
                if (state.valve_position_pct is not None and state.valve_position_pct <= 5.0) and supply_c > eff_max:
                    if state._inversion_ref_temp is None or state._inversion_start_mono is None:
                        state._inversion_ref_temp = supply_c
                        state._inversion_start_mono = now
                    elif supply_c < state._inversion_ref_temp:
                        state._inversion_ref_temp = supply_c
                    elif (now - state._inversion_start_mono) > DEFAULT_MIXER_INVERSION_WINDOW_S:
                        state._inversion_ref_temp = supply_c
                        state._inversion_start_mono = now
                    elif (supply_c - state._inversion_ref_temp) >= DEFAULT_MIXER_INVERSION_RISE_C:
                        state.safety_state = "inversion_fault"
                        state.is_anomaly = True
                        state.required_primary_flow_temp = None
                        state._pi_integral = 0.0
                        state.status_reason = (
                            "LOCKOUT - Suspected inverted or stuck mixing valve "
                            f"(supply rose {state._inversion_ref_temp:.1f}°C -> {supply_c:.1f}°C while closed)"
                        )
                        await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                        await self._stop_linked_pumps(mid, circulator_manager, state.status_reason)
                        await self._notify_critical(
                            cfg,
                            state,
                            "inversion_fault",
                            f"Mixer `{cfg.name}` supply temperature rose while commanded closed (0%). "
                            "Check actuator direction/invert_output or stuck valve stem. Manual reset required.",
                        )
                        continue
                else:
                    state._inversion_ref_temp = None
                    state._inversion_start_mono = None

            # 5. Two-stage overtemperature protection (HEAT)
            if hvac_mode == HVAC_MODE_HEAT and supply_c is not None:
                emergency_thresh = (
                    min(eff_max + cfg.emergency_trip_offset_c, cfg.ufh_abs_trip_temp)
                    if is_ufh
                    else (eff_max + cfg.emergency_trip_offset_c)
                )
                pre_alarm_thresh = eff_max + DEFAULT_MIXER_PRE_ALARM_OFFSET_C

                if state.safety_state == "emergency_trip":
                    if supply_c < (eff_max - DEFAULT_MIXER_REARM_OFFSET_C):
                        state.safety_state = "normal"
                        state.is_anomaly = False
                        state._overtemp_start_mono = None
                        state._last_notified_state = None
                        state.status_reason = "NORMAL - Rearmed after cooling below safe margin"
                    else:
                        state.is_anomaly = True
                        state.required_primary_flow_temp = None
                        state.target_flow_temp = cfg.min_flow_temp
                        state.status_reason = (
                            f"EMERGENCY_TRIP - Supply {supply_c:.1f}°C waiting to cool below "
                            f"{eff_max - DEFAULT_MIXER_REARM_OFFSET_C:.1f}°C"
                        )
                        await self._stop_linked_pumps(mid, circulator_manager, "Overtemperature emergency trip")
                        await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=False)
                        await self._send_direct_valve_position(cfg, state, 0.0, force=False)
                        continue
                elif supply_c >= emergency_thresh:
                    if state._overtemp_start_mono is None:
                        state._overtemp_start_mono = now
                    held_s = now - state._overtemp_start_mono
                    state.required_primary_flow_temp = None
                    state.target_flow_temp = cfg.min_flow_temp
                    state._pi_integral = 0.0
                    state.is_anomaly = True
                    if held_s >= cfg.emergency_trip_hold_s:
                        state.trip_timestamps = [t for t in state.trip_timestamps if (now - t) <= 3600.0]
                        state.trip_timestamps.append(now)
                        state._overtemp_start_mono = None
                        if len(state.trip_timestamps) >= DEFAULT_MIXER_MAX_TRIPS_PER_HOUR:
                            state.safety_state = "manual_lockout"
                            state.status_reason = (
                                f"MANUAL_LOCKOUT - {len(state.trip_timestamps)} overtemp trips in 60 min"
                            )
                            tag = "manual_lockout"
                            msg = (
                                f"Mixer `{cfg.name}` exceeded {emergency_thresh:.1f}°C "
                                f"({len(state.trip_timestamps)} trips/hour). Manual reset required!"
                            )
                        else:
                            state.safety_state = "emergency_trip"
                            state.status_reason = f"EMERGENCY_TRIP - Supply {supply_c:.1f}°C >= {emergency_thresh:.1f}°C"
                            tag = "emergency_trip"
                            msg = (
                                f"Mixer `{cfg.name}` supply temperature reached {supply_c:.1f}°C "
                                f"(limit {emergency_thresh:.1f}°C). Linked circulators halted."
                            )
                        await self._stop_linked_pumps(mid, circulator_manager, state.status_reason)
                        await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
                        await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                        await self._notify_critical(cfg, state, tag, msg)
                    else:
                        state.safety_state = "pre_alarm"
                        state.status_reason = (
                            f"PRE_ALARM - Overtemp hold ({round(held_s)}s/{round(cfg.emergency_trip_hold_s)}s)"
                        )
                        await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
                        await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                    continue
                elif supply_c >= pre_alarm_thresh:
                    state._overtemp_start_mono = None
                    state.safety_state = "pre_alarm"
                    state.is_anomaly = True
                    state.required_primary_flow_temp = None
                    state.target_flow_temp = cfg.min_flow_temp
                    state._pi_integral = 0.0
                    state.status_reason = f"PRE_ALARM - Supply {supply_c:.1f}°C >= {pre_alarm_thresh:.1f}°C"
                    await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
                    await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                    continue
                else:
                    state._overtemp_start_mono = None
                    if state.safety_state == "pre_alarm":
                        state.safety_state = "normal"
                        state.is_anomaly = False
                        state._last_notified_state = None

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
                await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                continue

            # 7. Safe startup guard when supply sensor is configured but not yet validated
            if (cfg.supply_temp_sensor or cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V) and not state.has_valid_supply:
                state.target_flow_temp = cfg.min_flow_temp
                state.required_primary_flow_temp = None
                state._pi_integral = 0.0
                state.status_reason = "SAFE_START - Waiting for valid supply reading"
                await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=False)
                await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                continue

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
                continue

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

            target_flow = raw_target
            if is_ufh and cfg.soft_start_rate_c_per_15m > 0.0:
                if state.soft_start_cap is None and supply_c is not None and supply_c < 26.0:
                    state.soft_start_cap = max(cfg.min_flow_temp, supply_c + cfg.soft_start_rate_c_per_15m)
                elif state.soft_start_cap is not None and dt_s > 0.0:
                    state.soft_start_cap += cfg.soft_start_rate_c_per_15m * (dt_s / 900.0)
                if state.soft_start_cap is not None:
                    if state.soft_start_cap >= raw_target:
                        state.soft_start_cap = None
                    else:
                        target_flow = round(min(raw_target, state.soft_start_cap), 1)

            # 9. Frozen/detached supply sensor guard (HEAT)
            valve_calling_high = (
                (state.valve_position_pct or 0.0) > 50.0
                if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V
                else eff_demand > 20.0
            )
            if supply_c is not None and valve_calling_high and (linked_pump_running or not linked_cids):
                if state._frozen_tripped:
                    if state._frozen_ref_temp is not None and abs(supply_c - state._frozen_ref_temp) >= DEFAULT_MIXER_FROZEN_MIN_DELTA_C:
                        state._frozen_tripped = False
                        state._frozen_ref_temp = supply_c
                        state._frozen_start_mono = now
                        state.safety_state = "normal"
                        state.is_anomaly = False
                        state._last_notified_state = None
                    else:
                        state.required_primary_flow_temp = None
                        state.target_flow_temp = cfg.min_flow_temp
                        state._pi_integral = 0.0
                        await self._send_direct_valve_position(cfg, state, 0.0, force=False)
                        continue
                elif supply_c < (target_flow - 2.0):
                    if (
                        state._frozen_ref_temp is None
                        or abs(supply_c - state._frozen_ref_temp) >= DEFAULT_MIXER_FROZEN_MIN_DELTA_C
                    ):
                        state._frozen_ref_temp = supply_c
                        state._frozen_start_mono = now
                    elif state._frozen_start_mono is not None and (now - state._frozen_start_mono) >= DEFAULT_MIXER_FROZEN_CHECK_S:
                        state._frozen_tripped = True
                        state.safety_state = "sensor_fault"
                        state.is_anomaly = True
                        state.required_primary_flow_temp = None
                        state.target_flow_temp = cfg.min_flow_temp
                        state._pi_integral = 0.0
                        state.status_reason = "FAULT - Frozen/detached supply sensor suspected"
                        await self._stop_linked_pumps(mid, circulator_manager, state.status_reason)
                        await self._send_local_setpoint(cfg, state, cfg.min_flow_temp, now, force=True)
                        await self._send_direct_valve_position(cfg, state, 0.0, force=True)
                        await self._notify_critical(
                            cfg,
                            state,
                            "frozen_sensor",
                            f"Supply sensor on mixer `{cfg.name}` did not vary >= {DEFAULT_MIXER_FROZEN_MIN_DELTA_C}°C "
                            f"for {int(DEFAULT_MIXER_FROZEN_CHECK_S // 60)} min under load. Circuit halted.",
                        )
                        continue
                else:
                    state._frozen_ref_temp = None
                    state._frozen_start_mono = None
            else:
                state._frozen_ref_temp = None
                state._frozen_start_mono = None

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
