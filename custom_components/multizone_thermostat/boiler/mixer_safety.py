"""Pure Level-2 safety state machine for mixing valve circuits (zero HA I/O)."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..const import (
    DEFAULT_MIXER_FROZEN_CHECK_S,
    DEFAULT_MIXER_FROZEN_MIN_DELTA_C,
    DEFAULT_MIXER_INVERSION_RISE_C,
    DEFAULT_MIXER_INVERSION_WINDOW_S,
    DEFAULT_MIXER_MAX_TRIPS_PER_HOUR,
    DEFAULT_MIXER_PRE_ALARM_OFFSET_C,
    DEFAULT_MIXER_REARM_OFFSET_C,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
)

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


@dataclass(frozen=True)
class SafetyAction:
    """Side-effect descriptor returned by pure mixer safety evaluators."""

    halted: bool = False
    stop_pumps_reason: str | None = None
    local_setpoint_c: float | None = None
    force_local: bool = False
    direct_valve_pct: float | None = None
    force_direct: bool = False
    notify_tag: str | None = None
    notify_message: str | None = None


_NO_ACTION = SafetyAction()


def reset_safety_state(state: Any) -> None:
    """Clear lockout, emergency trip, frozen sensor, and inversion flags on state."""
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


def evaluate_lockout_guard(cfg: Any, state: Any) -> SafetyAction:
    """Hold circuit safe when in manual or inversion lockout until explicitly reset."""
    if state.safety_state not in ("manual_lockout", "inversion_fault"):
        return _NO_ACTION
    state.is_anomaly = True
    state.required_primary_flow_temp = None
    state.target_flow_temp = cfg.min_flow_temp
    state._pi_integral = 0.0
    return SafetyAction(
        halted=True,
        local_setpoint_c=cfg.min_flow_temp,
        force_local=False,
        direct_valve_pct=0.0,
        force_direct=False,
    )


def evaluate_actuator_guard(
    cfg: Any,
    state: Any,
    actuator_ent: str | None,
    actuator_available: bool,
    eff_demand: float,
    linked_pump_running: bool,
) -> SafetyAction:
    """Guard electronic mixing valve actuators against unavailability."""
    if cfg.mixer_type not in (MIXER_TYPE_LOCAL_CONTROLLER, MIXER_TYPE_DIRECT_0_10V) or not actuator_ent:
        return _NO_ACTION
    if not actuator_available:
        if eff_demand > 0.0 or linked_pump_running:
            state.safety_state = "actuator_fault"
            state.is_anomaly = True
            state.required_primary_flow_temp = None
            state._pi_integral = 0.0
            state.status_reason = f"FAULT - Actuator {actuator_ent} unavailable"
            return SafetyAction(
                halted=True,
                stop_pumps_reason="Mixer actuator unavailable",
                notify_tag="actuator_fault",
                notify_message=(
                    f"Mixing valve actuator `{actuator_ent}` is unavailable. "
                    "Linked circulators halted."
                ),
            )
    elif state.safety_state == "actuator_fault":
        state.safety_state = "normal"
        state.is_anomaly = False
        state._last_notified_state = None
    return _NO_ACTION


def evaluate_sensor_watchdog(
    cfg: Any,
    state: Any,
    supply_c: float | None,
    sensor_err: str | None,
    is_ufh: bool,
    eff_demand: float,
    linked_pump_running: bool,
) -> SafetyAction:
    """Validate supply sensor health and transition to/from sensor_fault."""
    if sensor_err is not None:
        if (
            eff_demand > 0.0
            or linked_pump_running
            or cfg.mixer_type in (MIXER_TYPE_LOCAL_CONTROLLER, MIXER_TYPE_DIRECT_0_10V)
        ):
            was_emergency = state.safety_state == "emergency_trip"
            was_fault = state.safety_state == "sensor_fault"
            state.safety_state = "emergency_trip" if was_emergency else "sensor_fault"
            state.is_anomaly = True
            state.required_primary_flow_temp = None
            state.target_flow_temp = cfg.min_flow_temp
            state._pi_integral = 0.0
            state.status_reason = (
                f"EMERGENCY_TRIP - Sensor fault ({sensor_err})"
                if was_emergency
                else f"FAULT - {sensor_err}"
            )
            stop_reason = sensor_err if (is_ufh or cfg.mixer_type != MIXER_TYPE_MECHANICAL) else None
            return SafetyAction(
                halted=True,
                stop_pumps_reason=stop_reason,
                local_setpoint_c=cfg.min_flow_temp,
                force_local=(not was_fault and not was_emergency),
                direct_valve_pct=0.0,
                force_direct=(state._last_sent_valve_pct != 0.0),
                notify_tag="sensor_fault",
                notify_message=(
                    f"Supply sensor error on mixer `{cfg.name}`: {sensor_err}. "
                    "Circuit moved to safe state."
                ),
            )
        return _NO_ACTION

    if cfg.supply_temp_sensor and supply_c is not None:
        state.has_valid_supply = True
    if state.safety_state == "sensor_fault" and not state._frozen_tripped:
        state.safety_state = "normal"
        state.is_anomaly = False
        state._last_notified_state = None
    return _NO_ACTION


def evaluate_condensation_guard(
    cfg: Any,
    state: Any,
    mid: str,
    hvac_mode: str,
    cond_blocked: set[str],
    dp_floors: Mapping[str, float],
    is_ufh: bool,
) -> SafetyAction:
    """Enforce condensation lockout during COOL mode."""
    if hvac_mode == HVAC_MODE_COOL and mid in cond_blocked:
        was_locked = state.safety_state == "condensation_lockout"
        state.safety_state = "condensation_lockout"
        state.is_anomaly = True
        state.required_primary_flow_temp = None
        state._pi_integral = 0.0
        state.status_reason = "LOCKOUT - Condensation / dew-point risk"
        cool_safe = max(17.0 if is_ufh else 12.0, dp_floors.get(mid, 17.0))
        state.target_flow_temp = cool_safe
        return SafetyAction(
            halted=True,
            stop_pumps_reason="Condensation risk lockout",
            local_setpoint_c=cool_safe,
            force_local=(not was_locked),
            direct_valve_pct=0.0,
            force_direct=(state._last_sent_valve_pct != 0.0),
        )
    if state.safety_state == "condensation_lockout" and (
        hvac_mode != HVAC_MODE_COOL or mid not in cond_blocked
    ):
        state.safety_state = "normal"
        state.is_anomaly = False
        state._last_notified_state = None
    return _NO_ACTION


def evaluate_inversion_guard(
    cfg: Any,
    state: Any,
    hvac_mode: str,
    supply_c: float | None,
    eff_max: float,
    now: float,
) -> SafetyAction:
    """Detect inverted wiring or stuck-open direct 0-10V valve during HEAT."""
    if not (
        cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V
        and hvac_mode == HVAC_MODE_HEAT
        and supply_c is not None
    ):
        return _NO_ACTION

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
            return SafetyAction(
                halted=True,
                stop_pumps_reason=state.status_reason,
                direct_valve_pct=0.0,
                force_direct=True,
                notify_tag="inversion_fault",
                notify_message=(
                    f"Mixer `{cfg.name}` supply temperature rose while commanded closed (0%). "
                    "Check actuator direction/invert_output or stuck valve stem. Manual reset required."
                ),
            )
    else:
        state._inversion_ref_temp = None
        state._inversion_start_mono = None
    return _NO_ACTION


def evaluate_overtemp_guard(
    cfg: Any,
    state: Any,
    hvac_mode: str,
    supply_c: float | None,
    eff_max: float,
    is_ufh: bool,
    now: float,
) -> SafetyAction:
    """Two-stage overtemperature protection with hold, rearm hysteresis, and hourly lockout."""
    if state.safety_state == "emergency_trip":
        if supply_c is not None and supply_c < (eff_max - DEFAULT_MIXER_REARM_OFFSET_C):
            state.safety_state = "normal"
            state.is_anomaly = False
            state._overtemp_start_mono = None
            state._last_notified_state = None
            state.status_reason = "NORMAL - Rearmed after cooling below safe margin"
            return _NO_ACTION
        state.is_anomaly = True
        state.required_primary_flow_temp = None
        state.target_flow_temp = cfg.min_flow_temp
        disp_sup = f"{supply_c:.1f}°C" if supply_c is not None else "unavailable"
        state.status_reason = (
            f"EMERGENCY_TRIP - Supply {disp_sup} waiting to cool below "
            f"{eff_max - DEFAULT_MIXER_REARM_OFFSET_C:.1f}°C"
        )
        return SafetyAction(
            halted=True,
            stop_pumps_reason="Overtemperature emergency trip",
            local_setpoint_c=cfg.min_flow_temp,
            force_local=False,
            direct_valve_pct=0.0,
            force_direct=False,
        )

    if not (hvac_mode == HVAC_MODE_HEAT and supply_c is not None):
        return _NO_ACTION

    emergency_thresh = (
        min(eff_max + cfg.emergency_trip_offset_c, cfg.ufh_abs_trip_temp)
        if is_ufh
        else (eff_max + cfg.emergency_trip_offset_c)
    )
    pre_alarm_thresh = eff_max + DEFAULT_MIXER_PRE_ALARM_OFFSET_C

    if supply_c >= emergency_thresh:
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
            return SafetyAction(
                halted=True,
                stop_pumps_reason=state.status_reason,
                local_setpoint_c=cfg.min_flow_temp,
                force_local=True,
                direct_valve_pct=0.0,
                force_direct=True,
                notify_tag=tag,
                notify_message=msg,
            )

        state.safety_state = "pre_alarm"
        state.status_reason = (
            f"PRE_ALARM - Overtemp hold ({round(held_s)}s/{round(cfg.emergency_trip_hold_s)}s)"
        )
        return SafetyAction(
            halted=True,
            local_setpoint_c=cfg.min_flow_temp,
            force_local=True,
            direct_valve_pct=0.0,
            force_direct=True,
        )

    if supply_c >= pre_alarm_thresh:
        state._overtemp_start_mono = None
        state.safety_state = "pre_alarm"
        state.is_anomaly = True
        state.required_primary_flow_temp = None
        state.target_flow_temp = cfg.min_flow_temp
        state._pi_integral = 0.0
        state.status_reason = f"PRE_ALARM - Supply {supply_c:.1f}°C >= {pre_alarm_thresh:.1f}°C"
        return SafetyAction(
            halted=True,
            local_setpoint_c=cfg.min_flow_temp,
            force_local=True,
            direct_valve_pct=0.0,
            force_direct=True,
        )

    state._overtemp_start_mono = None
    if state.safety_state == "pre_alarm":
        state.safety_state = "normal"
        state.is_anomaly = False
        state._last_notified_state = None
    return _NO_ACTION


def apply_soft_start_ramp(
    cfg: Any,
    state: Any,
    raw_target: float,
    supply_c: float | None,
    dt_s: float,
    is_ufh: bool,
) -> float:
    """Apply cold-slab UFH soft-start ramp cap to the raw target flow temperature."""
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
    return target_flow


def evaluate_frozen_sensor_guard(
    cfg: Any,
    state: Any,
    supply_c: float | None,
    target_flow: float,
    eff_demand: float,
    linked_pump_running: bool,
    has_linked_circs: bool,
    now: float,
) -> SafetyAction:
    """Detect frozen or detached supply temperature sensor while heating under load."""
    if state._frozen_tripped:
        if (
            supply_c is not None
            and state._frozen_ref_temp is not None
            and abs(supply_c - state._frozen_ref_temp) >= DEFAULT_MIXER_FROZEN_MIN_DELTA_C
        ):
            state._frozen_tripped = False
            state._frozen_ref_temp = supply_c
            state._frozen_start_mono = now
            state.safety_state = "normal"
            state.is_anomaly = False
            state._last_notified_state = None
            return _NO_ACTION
        state.required_primary_flow_temp = None
        state.target_flow_temp = cfg.min_flow_temp
        state._pi_integral = 0.0
        return SafetyAction(
            halted=True,
            stop_pumps_reason=state.status_reason,
            local_setpoint_c=cfg.min_flow_temp,
            force_local=False,
            direct_valve_pct=0.0,
            force_direct=False,
        )

    valve_calling_high = (
        (state.valve_position_pct or 0.0) > 50.0
        if cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V
        else eff_demand > 20.0
    )
    if not (supply_c is not None and valve_calling_high and (linked_pump_running or not has_linked_circs)):
        state._frozen_ref_temp = None
        state._frozen_start_mono = None
        return _NO_ACTION

    if supply_c < (target_flow - 2.0):
        if (
            state._frozen_ref_temp is None
            or abs(supply_c - state._frozen_ref_temp) >= DEFAULT_MIXER_FROZEN_MIN_DELTA_C
        ):
            state._frozen_ref_temp = supply_c
            state._frozen_start_mono = now
        elif (
            state._frozen_start_mono is not None
            and (now - state._frozen_start_mono) >= DEFAULT_MIXER_FROZEN_CHECK_S
        ):
            state._frozen_tripped = True
            state.safety_state = "sensor_fault"
            state.is_anomaly = True
            state.required_primary_flow_temp = None
            state.target_flow_temp = cfg.min_flow_temp
            state._pi_integral = 0.0
            state.status_reason = "FAULT - Frozen/detached supply sensor suspected"
            return SafetyAction(
                halted=True,
                stop_pumps_reason=state.status_reason,
                local_setpoint_c=cfg.min_flow_temp,
                force_local=True,
                direct_valve_pct=0.0,
                force_direct=True,
                notify_tag="frozen_sensor",
                notify_message=(
                    f"Supply sensor on mixer `{cfg.name}` did not vary >= {DEFAULT_MIXER_FROZEN_MIN_DELTA_C}°C "
                    f"for {int(DEFAULT_MIXER_FROZEN_CHECK_S // 60)} min under load. Circuit halted."
                ),
            )
    else:
        state._frozen_ref_temp = None
        state._frozen_start_mono = None
    return _NO_ACTION
