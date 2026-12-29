"""Shared hydraulic & emitter helpers for boiler backends and plant orchestrator."""
from __future__ import annotations

from typing import Any

from ..const import make_zone_entity_id, to_celsius, zone_calls_central_plant
from ..utils import get_attrs, get_state
from .flow_curve import EMITTER_FANCOIL, EMITTER_RADIATOR, EMITTER_UNDERFLOOR


def get_outdoor_temperature(hass: Any, coordinator: Any) -> float | None:
    """Extract outdoor temperature in Celsius from the configured weather sensor."""
    weather_sensor_id = getattr(coordinator, "weather_sensor_id", None)
    if not isinstance(weather_sensor_id, str) or not weather_sensor_id:
        return None
    w_state = get_state(hass, weather_sensor_id)
    if not w_state or getattr(w_state, "state", None) in (None, "unavailable", "unknown"):
        return None
    attrs = get_attrs(w_state)
    if getattr(w_state, "domain", None) == "weather" or weather_sensor_id.startswith("weather."):
        raw_t = attrs.get("temperature")
    else:
        raw_t = w_state.state
    if isinstance(raw_t, (int, float, str)):
        try:
            w_unit = attrs.get("temperature_unit") or attrs.get("unit_of_measurement")
            return to_celsius(float(raw_t), w_unit, hass)
        except (ValueError, TypeError):
            return None
    return None


def get_plant_emitter_type(coordinator: Any, peak_zone: str | None = None) -> str:
    """Determine dominant emitter type across central-plant zones."""
    raw_zones = getattr(coordinator, "zones", None)
    if not isinstance(raw_zones, list):
        raw_zones = []
    zones = [z for z in raw_zones if isinstance(z, dict) and zone_calls_central_plant(z)]
    if peak_zone:
        for z in zones:
            if z.get("name") == peak_zone or z.get("zone_name") == peak_zone:
                if z.get("emitter_type"):
                    return str(z.get("emitter_type"))
                if z.get("is_fancoil"):
                    return EMITTER_FANCOIL
    for z in zones:
        if z.get("emitter_type") == EMITTER_UNDERFLOOR:
            return EMITTER_UNDERFLOOR
    for z in zones:
        if z.get("emitter_type") == EMITTER_FANCOIL or z.get("is_fancoil"):
            return EMITTER_FANCOIL
    return EMITTER_RADIATOR


def has_mixed_underfloor(coordinator: Any) -> bool:
    """Return True if central-plant zones mix underfloor and high-temperature emitters."""
    raw_zones = getattr(coordinator, "zones", None)
    if not isinstance(raw_zones, list):
        return False
    zones = [z for z in raw_zones if isinstance(z, dict) and zone_calls_central_plant(z)]
    has_underfloor = any(z.get("emitter_type") == EMITTER_UNDERFLOOR for z in zones)
    has_high_temp = any(
        z.get("emitter_type") in (EMITTER_RADIATOR, EMITTER_FANCOIL) or z.get("is_fancoil")
        for z in zones
    )
    return bool(has_underfloor and has_high_temp)


def resolve_effective_has_mixing(coordinator: Any, legacy_has_mixing: bool) -> bool:
    """Return True if legacy mixing valve is set or all central-plant UFH zones are mixed."""
    effective_has_mixing = bool(legacy_has_mixing)
    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    has_phase12_mixers = getattr(mixer_mgr, "has_mixing_valves", False) is True
    if has_phase12_mixers:
        cp_ufh_zones = [
            z
            for z in (getattr(coordinator, "zones", None) or [])
            if isinstance(z, dict)
            and zone_calls_central_plant(z)
            and z.get("emitter_type") == EMITTER_UNDERFLOOR
        ]
        if cp_ufh_zones and all(
            mixer_mgr.get_zone_mixer_id(
                z.get("climate_id") or make_zone_entity_id(z.get("name") or "")
            )
            is not None
            for z in cp_ufh_zones
        ):
            effective_has_mixing = True
    return effective_has_mixing


def resolve_direct_demand(coordinator: Any, agg_demand: float) -> float:
    """Return demand of active direct zones when Phase 12 mixers decouple UFH demand."""
    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    has_phase12_mixers = getattr(mixer_mgr, "has_mixing_valves", False) is True
    if has_phase12_mixers and getattr(coordinator, "_has_active_direct_zones", False) is True:
        direct_dem = getattr(coordinator, "_direct_zones_demand", None)
        if isinstance(direct_dem, (int, float)) and not isinstance(direct_dem, bool) and direct_dem > 0.0:
            return float(direct_dem)
    return float(agg_demand)


def apply_mixing_primary_constraint(
    coordinator: Any,
    target_temp: float,
    min_temp: float,
    max_temp: float,
    norm_demand: float,
    frost_emergency: bool,
) -> float:
    """Apply Phase 12 mixing-valve required primary flow temperature constraint."""
    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    has_phase12_mixers = getattr(mixer_mgr, "has_mixing_valves", False) is True
    if has_phase12_mixers and not frost_emergency and norm_demand > 0.0:
        req_primary = getattr(coordinator, "required_primary_flow_temp", None)
        if isinstance(req_primary, (int, float)) and not isinstance(req_primary, bool):
            has_direct = getattr(coordinator, "_has_active_direct_zones", False) is True
            if has_direct:
                target_temp = max(target_temp, float(req_primary))
            else:
                target_temp = float(req_primary)
            target_temp = max(min_temp, min(max_temp, target_temp))
    return target_temp
