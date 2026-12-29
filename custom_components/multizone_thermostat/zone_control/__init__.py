"""Pure & sensor helpers extracted from ZoneController (Batch 4b)."""
from __future__ import annotations

from .dhw_hold import (
    DHW_INTEGRAL_HOLD_MAX_SECONDS,
    compute_heat_pid_target,
    compute_relay_weather_ff,
    update_dhw_hold_transition,
)
from .sensor_reader import (
    check_sensor_freshness,
    detect_zone_actuator_type,
    find_zone_config,
    get_outdoor_temp_c,
    is_zone_window_open,
)

__all__ = [
    "DHW_INTEGRAL_HOLD_MAX_SECONDS",
    "check_sensor_freshness",
    "compute_heat_pid_target",
    "compute_relay_weather_ff",
    "detect_zone_actuator_type",
    "find_zone_config",
    "get_outdoor_temp_c",
    "is_zone_window_open",
    "update_dhw_hold_transition",
]
