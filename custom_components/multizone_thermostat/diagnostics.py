"""Diagnostics support for Multizone Thermostat."""
from __future__ import annotations

from typing import Any
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.components.diagnostics import async_redact_data
import homeassistant.util.dt as dt_util

from .const import (
    CONF_ZONE_TEMP_STEP,
    DEFAULT_ZONE_TEMP_STEP,
    DOMAIN,
    get_climate_current_temperature,
    get_climate_target_temperature,
    make_zone_entity_id,
    normalize_zone_temp_step,
)
from .coordinator import MultizoneCoordinator
from .boiler.circulator_controller import CirculatorManager
from .boiler.mixing_valve_controller import MixingValveManager
from .safety.dew_point_watchdog import DewPointWatchdog

TO_REDACT = {
    "unique_id",
    "token",
    "password",
    "api_key",
    "latitude",
    "longitude",
    "global_calendar",
    "presence_sensor",
    "weather_sensor",
}


def _pid_params(pid_wrapper: Any) -> dict[str, float] | None:
    """Extract Kp/Ki/Kd gains from a MultizonePID wrapper safely."""
    if not pid_wrapper:
        return None
    inner = getattr(pid_wrapper, "_pid", None)
    return {
        "kp": inner._Kp if inner is not None else 0.0,
        "ki": inner._Ki if inner is not None else 0.0,
        "kd": inner._Kd if inner is not None else 0.0,
    }


def _pid_state(pid_wrapper: Any) -> dict[str, Any] | None:
    """Extract live internal PID breakdown safely."""
    if not pid_wrapper:
        return None
    getter = getattr(pid_wrapper, "get_diagnostics", None)
    if callable(getter):
        res = getter()
        if isinstance(res, dict):
            return res
    return None


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator: MultizoneCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    plant_diag = getattr(coordinator, "plant_diagnostics", None)
    hp_backend = getattr(coordinator, "heat_pump_backend", None)
    boiler_reason = getattr(coordinator, "boiler_status_reason", "N/A")
    anti_seize_mgr = getattr(coordinator, "anti_seize_manager", None)

    # 1. Config Entry Data & Options (redacted for privacy)
    entry_dict = {
        "entry_id": entry.entry_id,
        "version": entry.version,
        "domain": entry.domain,
        "title": entry.title,
        "data": async_redact_data(dict(entry.data), TO_REDACT),
        "options": async_redact_data(dict(entry.options), TO_REDACT),
    }

    # 2. Coordinator Overview
    coordinator_info = {
        "boiler_mode": coordinator.boiler_mode,
        "boiler_switch": coordinator.boiler_switch,
        "opentherm_entity": coordinator.opentherm_entity,
        "opentherm_diagnostics": plant_diag.get_opentherm_diagnostics() if plant_diag is not None else None,
        "dhw_active_sensor": getattr(coordinator, "dhw_active_sensor", None),
        "is_dhw_active": coordinator.is_dhw_active,
        "master_state": coordinator.get_master_state(),
        "boiler_status_reason": boiler_reason,
        "current_global_preset": coordinator.zone_manager.current_global_preset,
        "geofencing_configured": bool(entry.data.get("geofencing_enabled", False)),
        "geofencing_enabled": coordinator.get_persistent_data("geofencing_toggle", True),
        "weather_sensor_id": coordinator.weather_sensor_id,
        "calendar_entity_id": getattr(coordinator, "global_calendar_id", None),
        "min_cycle_on_minutes": coordinator._min_cycle_on,
        "min_cycle_off_minutes": coordinator._min_cycle_off,
        "valve_delay_seconds": coordinator._valve_delay,
        "pre_window_state": coordinator._pre_window_state,
        "anti_seize_running": bool(anti_seize_mgr and anti_seize_mgr.is_running),
        "last_active_time_uptime": round(coordinator._last_active_time, 1),
        # Heat Pump parameters & state
        "enable_heat_pump": getattr(coordinator, "enable_heat_pump", False),
        "heat_pump_cooling": getattr(coordinator, "heat_pump_cooling", False),
        "hp_cool_min_temp": getattr(coordinator, "hp_cool_min_temp", hp_backend.cool_min_temp if hp_backend else 7.0),
        "hp_cool_max_temp": getattr(coordinator, "hp_cool_max_temp", hp_backend.cool_max_temp if hp_backend else 18.0),
        "heat_pump_status_reason": getattr(hp_backend, "status_reason", boiler_reason) if hp_backend else "N/A",
        # Energy Management
        "energy_management_enabled": getattr(coordinator, "energy_management_enabled", False),
    }
    coordinator_info = async_redact_data(
        coordinator_info, {"calendar_entity_id", "weather_sensor_id"}
    )

    # 3. Zones Diagnostic Details
    zones_diag: dict[str, Any] = {}
    pids_cool = getattr(coordinator, "_pids_cool", None)
    if not pids_cool:
        try:
            raw_pids_cool = coordinator.zone_controller.pids_cool
            pids_cool = raw_pids_cool() if callable(raw_pids_cool) else raw_pids_cool
        except AttributeError:
            pids_cool = {}
    if not isinstance(pids_cool, dict):
        pids_cool = {}
    for zone in coordinator.zones:
        z_name = zone.get("name", "Unknown")
        climate_id = zone.get("climate_id") or make_zone_entity_id(z_name)

        # Get climate entity instance if registered
        climate_entity = coordinator._climate_entities.get(climate_id)

        tuner = coordinator.zone_controller.get_autotuner(climate_id)
        tuner_cool = coordinator.zone_controller.get_autotuner(climate_id, mode="cool")
        thermal = coordinator.zone_controller.get_thermal_model(climate_id)
        pid = coordinator._pids.get(climate_id)
        pid_cool = pids_cool.get(climate_id) if isinstance(pids_cool, dict) else None

        if plant_diag is not None:
            try:
                battery_level = plant_diag.get_zone_battery_level(climate_id)
            except AttributeError:
                battery_level = plant_diag.get_battery_level(zone.get("temp_sensor")) if zone.get("temp_sensor") else None
        else:
            battery_level = None

        zone_info: dict[str, Any] = {
            "name": z_name,
            "climate_id": climate_id,
            "mode": coordinator.get_zone_mode(climate_id),
            "demand_percent": coordinator.get_zone_demand(climate_id),
            "target_temp_step": normalize_zone_temp_step(
                zone.get(CONF_ZONE_TEMP_STEP, DEFAULT_ZONE_TEMP_STEP)
            ),
            "is_frost_emergency": coordinator.is_zone_in_frost_emergency(climate_id),
            "battery_level": battery_level,
            "climates_configured": zone.get("climates") or zone.get("climate_entities", []),
            "switches_configured": zone.get("switches") or zone.get("switch_entities", []),
            "invert_switch": bool(zone.get("invert_switch", False)),
            "valves_configured": zone.get("valves") or zone.get("valve_entities", []),
            "invert_valve": bool(zone.get("invert_valve", False)),
            "autotuner": {
                "state": tuner.state,
                "completed_cycles": len(tuner.completed_cycles),
                "required_cycles": tuner.required_cycles,
                "kp": tuner.kp,
                "ki": tuner.ki,
                "kd": tuner.kd,
            } if tuner else None,
            "autotuner_cool": {
                "state": tuner_cool.state,
                "completed_cycles": len(tuner_cool.completed_cycles),
                "required_cycles": tuner_cool.required_cycles,
                "kp": tuner_cool.kp,
                "ki": tuner_cool.ki,
                "kd": tuner_cool.kd,
            } if tuner_cool else None,
            "thermal_model": {
                "heating_rate": thermal.heating_rate,
                "cooling_rate": thermal.cooling_rate,
                "thermal_inertia": thermal.thermal_inertia,
            } if thermal else None,
            "pid_parameters": _pid_params(pid),
            "pid_parameters_cool": _pid_params(pid_cool),
            "pid_state": _pid_state(pid),
            "pid_state_cool": _pid_state(pid_cool),
            "split": {
                "split_climate_entity": zone.get("split_climate_entity") or zone.get("split_climate"),
                "split_role": zone.get("split_role"),
                "split_solar_priority": zone.get("split_solar_priority"),
                "split_quick_boost": zone.get("split_quick_boost"),
            },
            "circulator_id": zone.get("circulator_id"),
            "mixing_valve_id": zone.get("mixing_valve_id"),
        }

        if climate_entity:
            sync_mgr = getattr(climate_entity, "_sync_manager", None)
            if sync_mgr is not None:
                pending_targets = sync_mgr._pending_trv_targets
                last_known_targets = sync_mgr._last_known_trv_targets
            else:
                pending_targets = getattr(climate_entity, "_pending_trv_targets", {})
                last_known_targets = getattr(climate_entity, "_last_known_trv_targets", {})
            zone_info["current_temperature"] = get_climate_current_temperature(climate_entity)
            zone_info["target_temperature"] = get_climate_target_temperature(climate_entity)
            zone_info["hvac_mode"] = str(climate_entity.hvac_mode)
            zone_info["hvac_action"] = str(climate_entity.hvac_action)
            zone_info["trv_health"] = climate_entity.get_trv_health()
            zone_info["pending_trv_targets"] = dict(pending_targets)
            zone_info["last_known_trv_targets"] = dict(last_known_targets)

        zones_diag[climate_id] = zone_info

    # 4. Ring Buffer / Trace Timeline (Last 100 events)
    trace_events = getattr(coordinator, "diagnostics_history", [])

    # 5. Physical Plant Diagnostics & Building Energy Metrics
    plant_health = plant_diag.get_plant_health_summary() if plant_diag is not None else {}

    # 6. Energy Management Telemetry
    energy_mgr = getattr(coordinator, "energy_manager", None)
    energy_telemetry = energy_mgr.get_diagnostics() if energy_mgr is not None else None

    # 7. Phase 12 Hydraulics & Dew-Point Telemetry
    circ_mgr = getattr(coordinator, "circulator_manager", None)
    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    dp_wd = getattr(coordinator, "dew_point_watchdog", None)
    hydraulics = {
        "circulators": circ_mgr.get_all_states() if isinstance(circ_mgr, CirculatorManager) else {},
        "mixing_valves": mixer_mgr.get_all_states() if isinstance(mixer_mgr, MixingValveManager) else {},
        "dew_point_watchdog": dp_wd.get_status() if isinstance(dp_wd, DewPointWatchdog) else {},
        "required_primary_flow_temp": getattr(coordinator, "required_primary_flow_temp", None),
    }

    return {
        "timestamp": dt_util.now().isoformat(),
        "config_entry": entry_dict,
        "coordinator": coordinator_info,
        "energy_management": energy_telemetry,
        "plant_health": plant_health,
        "hydraulics": hydraulics,
        "zones": zones_diag,
        "trace_events": trace_events,
    }
