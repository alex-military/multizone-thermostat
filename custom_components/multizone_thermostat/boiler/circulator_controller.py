"""External circulator / booster pump controller (Phase 12).

Supports ON/OFF switch pumps and variable-speed 0-10V / PWM pumps with
invertible brand profiles (e.g. Grundfos Profile A, Wilo iPWM1), ΔT feedback
with automatic demand fallback, valve-opening anti-deadheading delay, overrun,
emergency stop, and summer anti-seize exercise.
"""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
import logging
import math
import time
from typing import Any

from ..const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
    CONF_CIRCULATOR_ALLOW_COOLING,
    CONF_CIRCULATOR_ANTI_SEIZE,
    CONF_CIRCULATOR_CUSTOM_MAX_DUTY,
    CONF_CIRCULATOR_CUSTOM_MIN_DUTY,
    CONF_CIRCULATOR_CUSTOM_OFF_DUTY,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_MIN_SPEED,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_OUTPUT_SCALE,
    CONF_CIRCULATOR_OVERRUN,
    CONF_CIRCULATOR_PROFILE,
    CONF_CIRCULATOR_RETURN_SENSOR,
    CONF_CIRCULATOR_SUPPLY_SENSOR,
    CONF_CIRCULATOR_TARGET_DELTA_T,
    CONF_CIRCULATOR_TYPE,
    CONF_CIRCULATOR_VALVE_DELAY,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_NAME,
    DEFAULT_CIRCULATOR_ALLOW_COOLING,
    DEFAULT_CIRCULATOR_ANTI_SEIZE,
    DEFAULT_CIRCULATOR_MIN_SPEED,
    DEFAULT_CIRCULATOR_OUTPUT_SCALE,
    DEFAULT_CIRCULATOR_OVERRUN_S,
    DEFAULT_CIRCULATOR_PROFILE,
    DEFAULT_CIRCULATOR_TARGET_DELTA_T,
    DEFAULT_CIRCULATOR_VALVE_DELAY,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    VALVE_SCALE_VOLT,
    ZONE_MODE_BYPASS,
    get_state_temp_unit,
    make_zone_entity_id,
    to_celsius,
    zone_calls_central_plant,
)
from .pump_profiles import (
    PumpProfile,
    compute_delta_t_target_speed,
    duty_to_entity_value,
    map_speed_to_duty,
    resolve_pump_profile,
)
from .valve_readiness import evaluate_trvs_ready

_LOGGER = logging.getLogger(__name__)

SENSOR_STALE_SECONDS = 300.0
DELTA_T_DIAG_MIN_RUN_S = 600.0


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


def _read_temp_sensor_c(hass: Any, entity_id: str | None, stale_s: float = SENSOR_STALE_SECONDS) -> tuple[float | None, bool]:
    """Read a temperature sensor in Celsius. Returns ``(temp_c, is_stale_or_invalid)``."""
    if not entity_id or not isinstance(entity_id, str):
        return None, False
    states = getattr(hass, "states", None)
    if states is None:
        return None, True
    st = states.get(entity_id)
    if st is None:
        return None, True
    raw_state = getattr(st, "state", None)
    if raw_state is None or str(raw_state).strip().lower() in ("unavailable", "unknown", "none", ""):
        return None, True
    try:
        val = float(raw_state)
    except (ValueError, TypeError):
        return None, True
    if not math.isfinite(val):
        return None, True

    last_updated = getattr(st, "last_updated", None)
    if isinstance(last_updated, datetime):
        ts = last_updated if last_updated.tzinfo is not None else last_updated.replace(tzinfo=timezone.utc)
        age = (_now_utc() - ts).total_seconds()
        if age > stale_s:
            return None, True

    unit = get_state_temp_unit(st)
    return to_celsius(val, unit, hass), False


def _read_entity_bounds(st: Any) -> tuple[float | None, float | None, float | None]:
    attrs = getattr(st, "attributes", None)
    if not isinstance(attrs, Mapping):
        return None, None, None
    return (
        _opt_float(attrs.get("min")),
        _opt_float(attrs.get("max")),
        _opt_float(attrs.get("step")),
    )


@dataclass
class CirculatorConfig:
    """Typed configuration for an external circulator / booster pump."""

    id: str
    name: str
    pump_type: str = CIRCULATOR_TYPE_ON_OFF
    entity_id: str = ""
    valve_delay_s: float = float(DEFAULT_CIRCULATOR_VALVE_DELAY)
    overrun_s: float = float(DEFAULT_CIRCULATOR_OVERRUN_S)
    pump_profile: str = DEFAULT_CIRCULATOR_PROFILE
    output_scale: str = DEFAULT_CIRCULATOR_OUTPUT_SCALE
    min_speed_pct: float = DEFAULT_CIRCULATOR_MIN_SPEED
    supply_temp_sensor: str | None = None
    return_temp_sensor: str | None = None
    target_delta_t: float = DEFAULT_CIRCULATOR_TARGET_DELTA_T
    custom_off_duty: float | None = None
    custom_min_duty: float | None = None
    custom_max_duty: float | None = None
    allow_cooling: bool = DEFAULT_CIRCULATOR_ALLOW_COOLING
    anti_seize_enable: bool = DEFAULT_CIRCULATOR_ANTI_SEIZE

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CirculatorConfig:
        """Create CirculatorConfig safely from a configuration dict."""
        cid = str(data.get(CONF_CIRCULATOR_ID) or data.get(CONF_CIRCULATOR_NAME) or "")
        name = str(data.get(CONF_CIRCULATOR_NAME) or cid)
        raw_type = str(data.get(CONF_CIRCULATOR_TYPE) or CIRCULATOR_TYPE_ON_OFF).lower()
        pump_type = CIRCULATOR_TYPE_VARIABLE if raw_type == CIRCULATOR_TYPE_VARIABLE else CIRCULATOR_TYPE_ON_OFF
        return cls(
            id=cid,
            name=name,
            pump_type=pump_type,
            entity_id=str(data.get(CONF_CIRCULATOR_ENTITY) or ""),
            valve_delay_s=max(0.0, _float_or(data.get(CONF_CIRCULATOR_VALVE_DELAY), DEFAULT_CIRCULATOR_VALVE_DELAY)),
            overrun_s=max(0.0, _float_or(data.get(CONF_CIRCULATOR_OVERRUN), DEFAULT_CIRCULATOR_OVERRUN_S)),
            pump_profile=str(data.get(CONF_CIRCULATOR_PROFILE) or DEFAULT_CIRCULATOR_PROFILE),
            output_scale=str(data.get(CONF_CIRCULATOR_OUTPUT_SCALE) or DEFAULT_CIRCULATOR_OUTPUT_SCALE),
            min_speed_pct=max(0.0, min(99.0, _float_or(data.get(CONF_CIRCULATOR_MIN_SPEED), DEFAULT_CIRCULATOR_MIN_SPEED))),
            supply_temp_sensor=data.get(CONF_CIRCULATOR_SUPPLY_SENSOR) or None,
            return_temp_sensor=data.get(CONF_CIRCULATOR_RETURN_SENSOR) or None,
            target_delta_t=max(1.0, _float_or(data.get(CONF_CIRCULATOR_TARGET_DELTA_T), DEFAULT_CIRCULATOR_TARGET_DELTA_T)),
            custom_off_duty=_opt_float(data.get(CONF_CIRCULATOR_CUSTOM_OFF_DUTY)),
            custom_min_duty=_opt_float(data.get(CONF_CIRCULATOR_CUSTOM_MIN_DUTY)),
            custom_max_duty=_opt_float(data.get(CONF_CIRCULATOR_CUSTOM_MAX_DUTY)),
            allow_cooling=bool(data.get(CONF_CIRCULATOR_ALLOW_COOLING, DEFAULT_CIRCULATOR_ALLOW_COOLING)),
            anti_seize_enable=bool(data.get(CONF_CIRCULATOR_ANTI_SEIZE, DEFAULT_CIRCULATOR_ANTI_SEIZE)),
        )

    def get_profile(self) -> PumpProfile:
        """Return resolved PumpProfile for this circulator."""
        return resolve_pump_profile(
            self.pump_profile,
            self.custom_off_duty,
            self.custom_min_duty,
            self.custom_max_duty,
        )


@dataclass
class CirculatorRuntimeState:
    """Live runtime state and diagnostics for an external circulator."""

    is_running: bool = False
    speed_pct: float = 0.0
    output_value: float | None = None
    control_mode: str = "off"
    measured_delta_t: float | None = None
    delta_t_anomaly: str = "none"
    in_overrun: bool = False
    in_valve_delay: bool = False
    fault: str = "none"
    status_reason: str = "INIT"
    _overrun_start_mono: float | None = None
    _valve_delay_start_mono: float | None = None
    _trv_wait_start_mono: float | None = None
    _running_since_mono: float | None = None
    _last_sent_value: float | None = None
    _unavailable_warned: bool = False
    _return_fallback_warned: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize public state for sensors and diagnostics."""
        return {
            "is_running": self.is_running,
            "speed_pct": self.speed_pct,
            "output_value": self.output_value,
            "control_mode": self.control_mode,
            "measured_delta_t": self.measured_delta_t,
            "delta_t_anomaly": self.delta_t_anomaly,
            "in_overrun": self.in_overrun,
            "in_valve_delay": self.in_valve_delay,
            "fault": self.fault,
            "status_reason": self.status_reason,
        }


class CirculatorManager:
    """Manages external ON/OFF and variable-speed circulator pumps."""

    def __init__(
        self,
        hass: Any,
        coordinator: Any,
        circulators: list[dict[str, Any]] | None = None,
    ) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._configs: dict[str, CirculatorConfig] = {}
        self._states: dict[str, CirculatorRuntimeState] = {}
        for raw in circulators or []:
            if not isinstance(raw, Mapping):
                continue
            cfg = CirculatorConfig.from_dict(raw)
            if not cfg.id or not cfg.entity_id:
                continue
            self._configs[cfg.id] = cfg
            self._states[cfg.id] = CirculatorRuntimeState()

    @property
    def has_circulators(self) -> bool:
        """Return True if at least one external circulator is configured."""
        return bool(self._configs)

    @property
    def configs(self) -> dict[str, CirculatorConfig]:
        """Return mapping of circulator IDs to configs."""
        return self._configs

    def get_zones_for_circulator(self, circulator_id: str) -> list[dict[str, Any]]:
        """Return all zone configuration dicts assigned to the given circulator."""
        zones = getattr(self.coordinator, "zones", None)
        if not isinstance(zones, list):
            return []
        return [
            z
            for z in zones
            if isinstance(z, dict) and z.get(CONF_ZONE_CIRCULATOR_ID) == circulator_id
        ]

    def _resolve_zone_id(self, zone_id: str) -> str:
        resolve_fn = getattr(self.coordinator, "resolve_zone_id", None)
        if callable(resolve_fn):
            res = resolve_fn(zone_id)
            if isinstance(res, str) and res:
                return res
        return zone_id

    def get_zone_circulator_id(self, zone_id: str) -> str | None:
        """Return the circulator ID assigned to a zone, or None for internal boiler pump."""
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
                cid = z.get(CONF_ZONE_CIRCULATOR_ID)
                return str(cid) if cid in self._configs else None
        return None

    def get_state(self, circulator_id: str) -> CirculatorRuntimeState | None:
        """Return runtime state for a circulator."""
        return self._states.get(circulator_id)

    def get_all_states(self) -> dict[str, dict[str, Any]]:
        """Return serialized runtime states for all configured circulators."""
        return {cid: st.to_dict() for cid, st in self._states.items()}

    def is_circulator_faulted(self, circulator_id: str) -> bool:
        """Return True if the circulator entity is currently unavailable/unknown."""
        st = self._states.get(circulator_id)
        return st is not None and st.fault == "entity_unavailable"

    def is_zone_circuit_blocked(self, zone_id: str) -> bool:
        """Return True if the zone's assigned circulator is faulted/unavailable."""
        cid = self.get_zone_circulator_id(zone_id)
        return cid is not None and self.is_circulator_faulted(cid)

    def is_in_overrun(self, circulator_id: str) -> bool:
        """Return True if the circulator is currently in post-demand overrun."""
        st = self._states.get(circulator_id)
        return st is not None and st.in_overrun

    def is_zone_in_pump_overrun(self, zone_id: str) -> bool:
        """Return True if the zone's assigned circulator is currently in overrun."""
        cid = self.get_zone_circulator_id(zone_id)
        return cid is not None and self.is_in_overrun(cid)

    def _compute_circuit_demand(
        self,
        cfg: CirculatorConfig,
        zone_demands: Mapping[str, float],
        hvac_mode: str,
    ) -> float:
        if hvac_mode == HVAC_MODE_COOL and not cfg.allow_cooling:
            return 0.0
        mode_fn = getattr(self.coordinator, "get_zone_mode", None)
        max_dem = 0.0
        for z in self.get_zones_for_circulator(cfg.id):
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

    async def _send_switch_command(self, cfg: CirculatorConfig, st: Any, turn_on: bool) -> None:
        curr_on = getattr(st, "state", None) == "on" if st is not None else None
        if curr_on == turn_on:
            return
        service = "turn_on" if turn_on else "turn_off"
        await self.hass.services.async_call(
            "switch",
            service,
            {"entity_id": cfg.entity_id},
            blocking=False,
        )

    async def _send_variable_command(
        self,
        cfg: CirculatorConfig,
        st: Any,
        state: CirculatorRuntimeState,
        speed_pct: float,
        force: bool = False,
    ) -> float:
        profile = cfg.get_profile()
        duty = map_speed_to_duty(speed_pct, profile, cfg.min_speed_pct)
        e_min, e_max, e_step = _read_entity_bounds(st)
        target_val = duty_to_entity_value(duty, cfg.output_scale, e_min, e_max, e_step)

        domain = cfg.entity_id.split(".", 1)[0] if "." in cfg.entity_id else "number"
        if domain not in ("number", "input_number"):
            domain = "number"

        curr_val = _opt_float(getattr(st, "state", None)) if st is not None else None
        threshold = 0.05 if cfg.output_scale == VALVE_SCALE_VOLT else 0.5
        prev_val = state._last_sent_value

        should_send = force or curr_val is None or prev_val is None
        if not should_send:
            assert prev_val is not None
            if abs(target_val - prev_val) >= threshold:
                should_send = True
        if curr_val is not None and abs(curr_val - target_val) < 1e-6:
            should_send = False

        if should_send:
            await self.hass.services.async_call(
                domain,
                "set_value",
                {"entity_id": cfg.entity_id, "value": target_val},
                blocking=False,
            )
            state._last_sent_value = target_val
        state.output_value = target_val
        return target_val

    async def async_emergency_stop(self, circulator_id: str, reason: str = "Emergency stop") -> None:
        """Immediately stop a single circulator (sending safe off-duty for inverted PWM)."""
        cfg = self._configs.get(circulator_id)
        state = self._states.get(circulator_id)
        if cfg is None or state is None:
            return

        state.is_running = False
        state.speed_pct = 0.0
        state.control_mode = "off"
        state.in_overrun = False
        state.in_valve_delay = False
        state._overrun_start_mono = None
        state._valve_delay_start_mono = None
        state._running_since_mono = None
        if state.fault != "entity_unavailable":
            state.fault = "emergency_stopped"
        state.status_reason = f"STOPPED - {reason}"

        states = getattr(self.hass, "states", None)
        st = states.get(cfg.entity_id) if states is not None else None
        if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown"):
            return

        try:
            if cfg.pump_type == CIRCULATOR_TYPE_VARIABLE:
                await self._send_variable_command(cfg, st, state, 0.0, force=True)
            else:
                await self._send_switch_command(cfg, st, False)
        except Exception as err:
            _LOGGER.error("Failed emergency stop on circulator %s (%s): %s", cfg.id, cfg.entity_id, err)

    async def async_emergency_stop_all(self, reason: str = "Master OFF") -> None:
        """Immediately stop all configured external circulators."""
        for cid in list(self._configs.keys()):
            await self.async_emergency_stop(cid, reason)

    async def async_update_all(
        self,
        zone_demands: Mapping[str, float],
        hvac_mode: str = HVAC_MODE_HEAT,
        frost_emergency: bool = False,
        blocked_circulators: set[str] | None = None,
        now_mono: float | None = None,
    ) -> None:
        """Evaluate and actuate all configured external circulators."""
        if not self._configs:
            return
        now = time.monotonic() if now_mono is None else float(now_mono)
        blocked = blocked_circulators or set()
        states = getattr(self.hass, "states", None)

        for cid, cfg in self._configs.items():
            state = self._states[cid]

            # 1. Safety block from linked mixer trip/lockout
            if cid in blocked:
                await self.async_emergency_stop(cid, "Circuit safety trip/lockout")
                continue

            # 2. Entity availability check
            st = states.get(cfg.entity_id) if states is not None else None
            raw_st = getattr(st, "state", None) if st is not None else None
            if st is None or str(raw_st).lower() in ("unavailable", "unknown", "none", ""):
                state.fault = "entity_unavailable"
                state.is_running = False
                state.speed_pct = 0.0
                state.in_overrun = False
                state.in_valve_delay = False
                state.control_mode = "off"
                state._overrun_start_mono = None
                state._valve_delay_start_mono = None
                state._running_since_mono = None
                state.status_reason = "FAULT - Pump entity unavailable"
                if not state._unavailable_warned:
                    _LOGGER.warning("Circulator %s entity %s is unavailable", cfg.id, cfg.entity_id)
                    state._unavailable_warned = True
                continue
            state._unavailable_warned = False
            if state.fault == "entity_unavailable":
                state.fault = "none"

            # 3. Aggregate circuit demand
            circuit_demand = self._compute_circuit_demand(cfg, zone_demands, hvac_mode)
            want_heat_or_cool = circuit_demand > 0.0 or frost_emergency
            eff_demand = max(circuit_demand, 100.0) if (frost_emergency and circuit_demand <= 0.0) else circuit_demand

            # 4. Valve-opening delay on cold start & overrun on demand drop
            wanted_on = False
            if want_heat_or_cool:
                state.in_overrun = False
                state._overrun_start_mono = None
                if state.fault == "emergency_stopped":
                    state.fault = "none"
                if not state.is_running and hvac_mode == HVAC_MODE_HEAT and not frost_emergency:
                    trvs_ready, has_any_trvs = evaluate_trvs_ready(
                        self.hass,
                        self.coordinator,
                        zones_override=self.get_zones_for_circulator(cid),
                    )
                    if not trvs_ready and has_any_trvs:
                        state._valve_delay_start_mono = None
                        state.in_valve_delay = False
                        if state._trv_wait_start_mono is None:
                            state._trv_wait_start_mono = now
                        trv_elapsed = now - state._trv_wait_start_mono
                        if trv_elapsed < 120.0:
                            state.control_mode = "trv_wait"
                            state.status_reason = (
                                f"HOLD_TRV_CLOSED - Waiting for circuit TRVs ({round(120.0 - trv_elapsed)}s remaining)"
                            )
                            continue
                state._trv_wait_start_mono = None
                if not state.is_running and cfg.valve_delay_s > 0.0 and not frost_emergency:
                    if state._valve_delay_start_mono is None:
                        state._valve_delay_start_mono = now
                    elapsed_vd = now - state._valve_delay_start_mono
                    if elapsed_vd < cfg.valve_delay_s:
                        state.in_valve_delay = True
                        state.control_mode = "valve_delay"
                        state.status_reason = (
                            f"WAITING_VALVES - Delay active ({round(cfg.valve_delay_s - elapsed_vd)}s remaining)"
                        )
                        continue
                state._valve_delay_start_mono = None
                state.in_valve_delay = False
                wanted_on = True
            else:
                state._trv_wait_start_mono = None
                state._valve_delay_start_mono = None
                state.in_valve_delay = False
                if state.is_running and state.fault != "emergency_stopped" and cfg.overrun_s > 0.0:
                    if state._overrun_start_mono is None:
                        state._overrun_start_mono = now
                    elapsed_ov = now - state._overrun_start_mono
                    if elapsed_ov < cfg.overrun_s:
                        state.in_overrun = True
                        wanted_on = True
                    else:
                        state.in_overrun = False
                        state._overrun_start_mono = None
                        wanted_on = False
                elif state.in_overrun and cfg.overrun_s > 0.0:
                    if state._overrun_start_mono is None:
                        state._overrun_start_mono = now
                    if (now - state._overrun_start_mono) < cfg.overrun_s:
                        wanted_on = True
                    else:
                        state.in_overrun = False
                        state._overrun_start_mono = None
                        wanted_on = False
                else:
                    state.in_overrun = False
                    state._overrun_start_mono = None
                    wanted_on = False

            # 5. Actuate variable-speed or ON/OFF pump
            was_running = state.is_running
            try:
                if cfg.pump_type == CIRCULATOR_TYPE_VARIABLE:
                    if not wanted_on:
                        state.is_running = False
                        state.speed_pct = 0.0
                        state.control_mode = "off"
                        state.delta_t_anomaly = "none"
                        state._running_since_mono = None
                        state.status_reason = "OFF - No circuit demand"
                        await self._send_variable_command(cfg, st, state, 0.0, force=was_running)
                    elif state.in_overrun:
                        state.is_running = True
                        state.speed_pct = round(cfg.min_speed_pct, 1)
                        state.control_mode = "overrun"
                        state.status_reason = f"OVERRUN - Minimum speed {state.speed_pct}%"
                        await self._send_variable_command(cfg, st, state, state.speed_pct, force=not was_running)
                    else:
                        sup_c, sup_bad = _read_temp_sensor_c(self.hass, cfg.supply_temp_sensor)
                        ret_c, ret_bad = _read_temp_sensor_c(self.hass, cfg.return_temp_sensor)
                        if cfg.return_temp_sensor and ret_bad and cfg.supply_temp_sensor and not sup_bad:
                            state.fault = "return_sensor_fallback"
                            if not state._return_fallback_warned:
                                _LOGGER.warning(
                                    "Circulator %s return sensor %s unavailable/stale; falling back to demand control",
                                    cfg.id,
                                    cfg.return_temp_sensor,
                                )
                                state._return_fallback_warned = True
                        else:
                            state._return_fallback_warned = False
                            if state.fault == "return_sensor_fallback":
                                state.fault = "none"

                        new_speed, ctrl_mode, measured_dt = compute_delta_t_target_speed(
                            current_speed_pct=state.speed_pct,
                            supply_c=sup_c,
                            return_c=ret_c,
                            target_delta_t=cfg.target_delta_t,
                            min_speed_pct=cfg.min_speed_pct,
                            demand_pct=eff_demand,
                            hvac_mode=hvac_mode,
                        )
                        state.is_running = True
                        state.speed_pct = new_speed
                        state.control_mode = ctrl_mode
                        state.measured_delta_t = measured_dt
                        if not was_running:
                            state._running_since_mono = now
                        run_elapsed = (now - state._running_since_mono) if state._running_since_mono is not None else 0.0
                        if measured_dt is not None and run_elapsed >= DELTA_T_DIAG_MIN_RUN_S:
                            if measured_dt < 1.5:
                                state.delta_t_anomaly = "low_delta_t"
                            elif measured_dt > max(12.0, cfg.target_delta_t * 2.2):
                                state.delta_t_anomaly = "high_delta_t"
                            else:
                                state.delta_t_anomaly = "none"
                        else:
                            state.delta_t_anomaly = "none"
                        state.status_reason = (
                            f"ON ({ctrl_mode}) - Speed: {new_speed}% "
                            f"(Demand: {round(eff_demand, 1)}%)"
                        )
                        await self._send_variable_command(cfg, st, state, new_speed, force=not was_running)
                else:
                    if wanted_on:
                        state.is_running = True
                        state.speed_pct = 100.0
                        state.control_mode = "overrun" if state.in_overrun else "on_off"
                        if not was_running:
                            state._running_since_mono = now
                        state.status_reason = (
                            "OVERRUN - Holding pump ON"
                            if state.in_overrun
                            else f"ON - Demand: {round(eff_demand, 1)}%"
                        )
                        await self._send_switch_command(cfg, st, True)
                    else:
                        state.is_running = False
                        state.speed_pct = 0.0
                        state.control_mode = "off"
                        state._running_since_mono = None
                        state.status_reason = "OFF - No circuit demand"
                        await self._send_switch_command(cfg, st, False)
            except Exception as err:
                _LOGGER.error("Failed updating circulator %s (%s): %s", cfg.id, cfg.entity_id, err)

    async def async_exercise_anti_seize(self, duration_s: float = 60.0) -> None:
        """Safely exercise enabled circulators (must only be called with generator OFF)."""
        if not self._configs:
            return
        states = getattr(self.hass, "states", None)
        activated: list[tuple[CirculatorConfig, Any, CirculatorRuntimeState]] = []
        try:
            for cid, cfg in self._configs.items():
                if not cfg.anti_seize_enable:
                    continue
                st = states.get(cfg.entity_id) if states is not None else None
                if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
                    continue
                state = self._states[cid]
                if cfg.pump_type == CIRCULATOR_TYPE_VARIABLE:
                    await self._send_variable_command(cfg, st, state, max(cfg.min_speed_pct, 25.0), force=True)
                else:
                    await self._send_switch_command(cfg, st, True)
                activated.append((cfg, st, state))
                state.status_reason = "ANTI_SEIZE - Exercising pump"
            if activated and duration_s > 0.0:
                await asyncio.sleep(duration_s)
        finally:
            for cfg, st, state in activated:
                try:
                    fresh_st = states.get(cfg.entity_id) if states is not None else st
                    if cfg.pump_type == CIRCULATOR_TYPE_VARIABLE:
                        await self._send_variable_command(cfg, fresh_st, state, 0.0, force=True)
                    else:
                        await self._send_switch_command(cfg, fresh_st, False)
                    state.is_running = False
                    state.speed_pct = 0.0
                    state.control_mode = "off"
                    state.status_reason = "OFF - Anti-seize complete"
                except Exception as err:
                    _LOGGER.error("Failed stopping circulator %s after anti-seize: %s", cfg.id, err)
