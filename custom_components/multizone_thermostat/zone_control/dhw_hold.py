"""DHW bumpless hold, Smart Stop PID target, and relay weather feed-forward helpers."""
from __future__ import annotations

import logging
from typing import Any

from ..const import KEY_WEATHER_CURVE
from .sensor_reader import get_outdoor_temp_c

_LOGGER = logging.getLogger(__name__)

DHW_INTEGRAL_HOLD_MAX_SECONDS = 900.0  # 15 min: hold integral across short DHW draws, reset on prolonged cycles


def update_dhw_hold_transition(
    was_dhw_active: bool,
    is_dhw: bool,
    dhw_started_mono: float | None,
    now_mono: float,
    pids_heat: dict[str, Any],
    post_dhw_target_check: set[str],
    max_hold_s: float = DHW_INTEGRAL_HOLD_MAX_SECONDS,
) -> tuple[bool, float | None]:
    """Handle DHW active/inactive transitions and return ``(new_was_dhw, new_dhw_started_mono)``."""
    if was_dhw_active and not is_dhw:
        dhw_duration = (now_mono - dhw_started_mono) if dhw_started_mono is not None else float("inf")
        dhw_started_mono = None
        preserve_integral = dhw_duration <= max_hold_s
        if preserve_integral:
            _LOGGER.info(
                "Domestic Hot Water (DHW) production ended after %.0fs: preserving PID integrals (bumpless hold) while resetting dt and derivative history.",
                dhw_duration,
            )
            post_dhw_target_check.update(pids_heat.keys())
        else:
            _LOGGER.info(
                "Domestic Hot Water (DHW) production ended after prolonged cycle: resetting PID integrals, dt and timestamps for all zones."
            )
            post_dhw_target_check.clear()
        for p in pids_heat.values():
            p.clear_samples(preserve_integral=preserve_integral)
    elif is_dhw and not was_dhw_active:
        dhw_started_mono = now_mono
        post_dhw_target_check.clear()
    return is_dhw, dhw_started_mono


def compute_heat_pid_target(
    entity_id: str,
    target: float,
    effective_target: float,
    current_temp: float,
    thermal_model: Any,
    pid_ctrl: Any,
    post_dhw_target_check: set[str],
    smart_stop_bypass: set[str],
) -> tuple[float, float]:
    """Compute dynamic ramp-scaled Smart Stop PID target and offset.

    Returns ``(pid_target, smart_stop_offset)``.
    """
    if entity_id in post_dhw_target_check:
        post_dhw_target_check.discard(entity_id)
        if current_temp >= target:
            pid_ctrl._pid.integral = 0.0
    if current_temp >= target or effective_target > current_temp:
        smart_stop_bypass.discard(entity_id)
    elif pid_ctrl._pid.integral <= 0.0:
        # Latch Smart Stop bypass when starting/resuming (e.g. post-DHW) with zero integral
        # while still below target, preventing 10s chattering as integral turns positive.
        smart_stop_bypass.add(entity_id)

    if entity_id in smart_stop_bypass:
        pid_target = target
    elif thermal_model.thermal_inertia > 0.05:
        live_slope = getattr(pid_ctrl._pid, "last_slope", None)
        if isinstance(live_slope, (int, float)) and not isinstance(live_slope, bool) and live_slope > 0.0:
            ramp_ref = (
                max(thermal_model.heating_rate / 3600.0, 0.5 / 3600.0)
                if thermal_model.heating_rate > 0.1
                else (0.5 / 3600.0)
            )
            ramp_ratio = min(1.0, max(0.0, live_slope / ramp_ref))
            dynamic_offset = min(1.0, thermal_model.thermal_inertia) * ramp_ratio
            pid_target = target - dynamic_offset
        else:
            pid_target = target
    else:
        pid_target = target

    return pid_target, round(target - pid_target, 3)


def compute_relay_weather_ff(
    hass: Any,
    coordinator: Any,
    thermal_model: Any,
    current_temp: float,
    effective_target: float,
) -> float:
    """Compute weather-compensation feed-forward demand (%) for non-modulating relay plants."""
    if getattr(coordinator, "is_modulating_plant", False) is True:
        return 0.0
    try:
        curve_val = float(coordinator.get_persistent_data(KEY_WEATHER_CURVE, 0.0) or 0.0)
    except (ValueError, TypeError):
        curve_val = 0.0
    if curve_val <= 0.0:
        return 0.0

    outdoor_temp = get_outdoor_temp_c(hass, coordinator)
    if outdoor_temp is None:
        return 0.0

    curve_val = thermal_model.get_weather_multiplier(manual_base_curve=curve_val)
    delta_t = effective_target - outdoor_temp
    if delta_t <= 0.0 or curve_val <= 0.0:
        return 0.0

    ff_demand = min(40.0, delta_t * curve_val)
    overheat = current_temp - effective_target
    if overheat >= 0:
        return 0.0
    if overheat > -0.5:
        ff_demand *= max(0.0, -overheat / 0.5)
    return ff_demand
