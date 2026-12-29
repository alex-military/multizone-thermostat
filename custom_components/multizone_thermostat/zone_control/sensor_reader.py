"""Zone config lookup, window/outdoor sensor reading, and freshness helpers."""
from __future__ import annotations

from datetime import timezone
import math
from typing import Any

from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
import homeassistant.util.dt as dt_util

from ..boiler.plant_helpers import get_outdoor_temperature
from ..const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_SENSOR_TIMEOUT,
    CONF_ZONE_SPLIT_CLIMATE,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_VALVES,
    CONF_ZONE_WINDOW_SENSOR,
    DEFAULT_SENSOR_TIMEOUT_MIN,
    make_zone_entity_id,
)


def find_zone_config(zones: list[dict[str, Any]] | None, entity_id: str) -> dict[str, Any] | None:
    """Return the zone config dict matching a canonical climate entity_id, or None."""
    if not isinstance(zones, list):
        return None
    for z in zones:
        if isinstance(z, dict) and (
            z.get("climate_id") == entity_id or make_zone_entity_id(z.get(CONF_ZONE_NAME, "")) == entity_id
        ):
            return z
    return None


def is_zone_window_open(
    hass: Any,
    coordinator: Any,
    zones: list[dict[str, Any]] | None,
    entity_id: str,
) -> bool:
    """Return True if the zone currently has an open window (bypass state or sensor)."""
    zm = getattr(coordinator, "zone_manager", None)
    pre_win = getattr(zm, "_pre_window_state", None)
    if isinstance(pre_win, dict) and entity_id in pre_win:
        return True
    zone_conf = find_zone_config(zones, entity_id)
    ws_id = zone_conf.get(CONF_ZONE_WINDOW_SENSOR) if zone_conf else None
    states_obj = getattr(hass, "states", None)
    if ws_id and ws_id != "none" and states_obj is not None:
        ws_state = states_obj.get(ws_id)
        raw_ws = getattr(ws_state, "state", None) if ws_state is not None else None
        if isinstance(raw_ws, str) and raw_ws.strip().lower() in ("on", "open"):
            return True
    return False


def get_outdoor_temp_c(hass: Any, coordinator: Any) -> float | None:
    """Safely read current outdoor temperature in Celsius if configured and finite."""
    ws_id = getattr(coordinator, "weather_sensor_id", None)
    if not isinstance(ws_id, str) or not ws_id or ws_id == "none":
        return None
    val = get_outdoor_temperature(hass, coordinator)
    if val is None or not math.isfinite(val):
        return None
    return val


def detect_zone_actuator_type(
    zones: list[dict[str, Any]] | None,
    resolved_id: str,
    active_track: str = "heat",
) -> str:
    """Infer primary actuator class for telemetry visualization."""
    zone_cfg: dict[str, Any] | None = None
    if isinstance(zones, list):
        for z in zones:
            if isinstance(z, dict) and z.get(CONF_ZONE_NAME):
                if make_zone_entity_id(z[CONF_ZONE_NAME]) == resolved_id:
                    zone_cfg = z
                    break
    if not zone_cfg:
        return "split" if active_track == "cool" else "trv"

    has_valve = bool(zone_cfg.get(CONF_ZONE_VALVES))
    has_switch = bool(zone_cfg.get(CONF_ZONE_SWITCHES))
    has_trv = bool(zone_cfg.get(CONF_ZONE_CLIMATES))
    has_split = bool(zone_cfg.get(CONF_ZONE_SPLIT_CLIMATE))

    if active_track == "cool" and has_split and not has_valve:
        return "split"

    hydronic_kinds = int(has_valve) + int(has_switch) + int(has_trv)
    if hydronic_kinds > 1:
        return "mixed"
    if has_valve:
        return "valve"
    if has_switch:
        return "pwm_relay"
    if has_trv:
        return "trv"
    if has_split:
        return "split"
    return "trv"


def check_sensor_freshness(
    hass: Any,
    coordinator: Any,
    zones: list[dict[str, Any]] | None,
    entity_id: str,
    current_temp: float,
    new_state: Any,
    last_seen_temps: dict[str, float],
    last_sensor_reports: dict[str, Any],
) -> bool:
    """Return True if the zone temperature reading is new or still within freshness window."""
    if last_seen_temps.get(entity_id) != current_temp:
        last_seen_temps[entity_id] = current_temp
        return True

    zone_conf = find_zone_config(zones, entity_id)
    sensor_id = zone_conf.get(CONF_ZONE_TEMP_SENSOR) if zone_conf else None
    climate_ent = getattr(coordinator, "_climate_entities", {}).get(entity_id)
    if climate_ent and getattr(climate_ent, "_safety_fallback_active", False):
        return True

    if sensor_id and sensor_id != "none" and hass and hass.states:
        s_state = hass.states.get(sensor_id)
        if s_state and s_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN, "unavailable", "unknown"):
            reported = getattr(s_state, "last_reported", None) or getattr(s_state, "last_updated", None)
            if reported is not None:
                if last_sensor_reports.get(entity_id) != reported:
                    last_sensor_reports[entity_id] = reported
                    return True
                try:
                    now_dt = dt_util.utcnow()
                    rep_utc = reported if reported.tzinfo else reported.replace(tzinfo=timezone.utc)
                    raw_to = (
                        zone_conf.get(CONF_ZONE_SENSOR_TIMEOUT, DEFAULT_SENSOR_TIMEOUT_MIN)
                        if zone_conf
                        else DEFAULT_SENSOR_TIMEOUT_MIN
                    )
                    fresh_limit_s = float(DEFAULT_SENSOR_TIMEOUT_MIN if raw_to is None else raw_to) * 60.0
                    if fresh_limit_s <= 0 or (now_dt - rep_utc).total_seconds() < fresh_limit_s:
                        return True
                except (ValueError, TypeError, AttributeError):
                    pass
    else:
        reported = getattr(new_state, "last_reported", None) or getattr(new_state, "last_updated", None)
        if reported is not None and last_sensor_reports.get(entity_id) != reported:
            last_sensor_reports[entity_id] = reported
            return True

    return False
