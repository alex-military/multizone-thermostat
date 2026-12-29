"""Zone and Boiler Anomaly Evaluation rules."""
from __future__ import annotations

import logging
import math
import time
from typing import Any
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import (
    ANOMALY_NONE,
    ANOMALY_VALVE_STUCK_CLOSED,
    ANOMALY_GHOST_HEATING,
    ANOMALY_STALE_SENSOR,
    ANOMALY_OVERSHOOT,
    ANOMALY_LOW_BATTERY,
    ANOMALY_SENSOR_FAULT,
    ANOMALY_SENSOR_TIMEOUT,
    ANOMALY_TRV_NOT_OPENING,
    ANOMALY_LABELS,
)
from ..boiler.valve_readiness import is_trv_reported_closed
from ..const import (
    CONF_ZONE_CLIMATES,
    get_state_temp_unit,
    is_diagnostic_zone,
    to_celsius,
    zone_calls_central_plant,
)

_LOGGER = logging.getLogger(__name__)

_OPENTHERM_NON_FAULT_STATES = frozenset({
    "",
    "off",
    "none",
    "0",
    "0.0",
    "ok",
    "false",
    "unavailable",
    "unknown",
    "no error",
    "no_error",
    "no fault",
    "no_fault",
    "normal",
    "clear",
    "healthy",
})

_BOILER_ENTITY_HINTS = (
    "boiler",
    "opentherm",
    "otgw",
    "ems",
    "heater",
    "heating",
    "ch_",
    "_ch_",
    "burner",
    "caldaia",
    "ketel",
)


def _normalize_pressure_to_bar(value: float, unit: str | None) -> float | None:
    """Normalize a finite pressure measurement to bar."""
    if not math.isfinite(value):
        return None
    u = str(unit).strip().lower() if unit is not None else "bar"
    if u in ("", "bar", "bars"):
        return value
    if u in ("kpa", "kilopascal"):
        return value / 100.0
    if u in ("psi", "lb/in2", "lb/in²"):
        return value * 0.0689476
    if u in ("pa", "pascal"):
        return value / 100000.0
    if u in ("mbar", "hpa", "hectopascal"):
        return value / 1000.0
    return value

def get_battery_level(hass: HomeAssistant, entity_id: str) -> int | None:
    """Find battery level for an entity (attributes, device registry, or related sensor)."""
    if not entity_id:
        return None
        
    st = hass.states.get(entity_id)
    if not st:
        return None
        
    # 1. Check direct attributes on the entity
    if isinstance(getattr(st, "attributes", None), dict):
        for attr in ("battery", "battery_level", "battery_percent"):
            val = st.attributes.get(attr)
            if val is not None and not isinstance(val, bool) and isinstance(val, (int, float, str)):
                try:
                    parsed_bat = float(val)
                    if math.isfinite(parsed_bat):
                        return int(round(parsed_bat))
                except (ValueError, TypeError):
                    pass
                
    # 2. Lookup related battery sensor by device_id in entity registry
    ent_reg = None
    try:
        ent_reg = er.async_get(hass)
    except Exception:
        ent_reg = hass.data.get("entity_registry")
        
    if ent_reg:
        entry = ent_reg.async_get(entity_id)
        if entry and entry.device_id:
            for ent in er.async_entries_for_device(ent_reg, entry.device_id):
                if ent.domain == "sensor":
                    # Check original_device_class, device_class or entity_id naming
                    is_battery = (
                        getattr(ent, "device_class", None) == "battery"
                        or getattr(ent, "original_device_class", None) == "battery"
                        or "battery" in ent.entity_id
                        or getattr(ent, "translation_key", None) == "battery"
                    )
                    if is_battery:
                        bat_st = hass.states.get(ent.entity_id)
                        if bat_st and bat_st.state not in ("unavailable", "unknown"):
                            try:
                                if not isinstance(bat_st.state, bool):
                                    parsed_bat = float(bat_st.state)
                                    if math.isfinite(parsed_bat):
                                        return int(round(parsed_bat))
                            except (ValueError, TypeError):
                                pass

    # 3. Name-based matching heuristic (common in Zigbee2MQTT / ZHA)
    # E.g. sensor.camera_matrimoniale_temperature -> sensor.camera_matrimoniale_battery
    clean_id = entity_id.split(".", 1)[-1] if "." in entity_id else entity_id
    for suffix in ("_temperature", "_temp", "_current_temperature"):
        if clean_id.endswith(suffix):
            clean_id = clean_id[:-len(suffix)]
            break
            
    candidate_prefixes = [f"sensor.{clean_id}_battery", f"sensor.{clean_id}_battery_level"]
    for cand in candidate_prefixes:
        cand_st = hass.states.get(cand)
        if cand_st and cand_st.state not in ("unavailable", "unknown"):
            try:
                return int(round(float(cand_st.state)))
            except (ValueError, TypeError):
                pass

    return None

def get_zone_battery_level(coordinator: Any, hass: HomeAssistant, climate_id: str) -> int | None:
    """Find lowest battery level for a zone (checking external temp sensor, then TRVs)."""
    zone = coordinator.zone_manager.get_zone(climate_id)
    if not zone:
        return None
        
    batteries = []
    
    # Check external sensor
    sensor_id = zone.get("temp_sensor")
    if sensor_id:
        bat = get_battery_level(hass, sensor_id)
        if bat is not None:
            batteries.append(bat)
            
    # Check TRVs in the zone
    for trv in (zone.get("climates") or zone.get("climate_entities") or []):
        bat = get_battery_level(hass, trv)
        if bat is not None:
            batteries.append(bat)
            
    if batteries:
        return min(batteries)
    return None

def find_suggested_dhw_sensor(hass: HomeAssistant, ot_entity: str | None = None) -> str | None:
    """Auto-detect candidate DHW active sensor entity in Home Assistant."""
    if not hass:
        return None

    # 1. Check known standard EMS-ESP / OpenTherm entity IDs directly
    for candidate_id in (
        "binary_sensor.boiler_dhw_charging",
        "binary_sensor.dhw_charging",
        "binary_sensor.ems_esp_boiler_dhw_charging",
        "binary_sensor.ems_esp_dhw_charging",
        "binary_sensor.boiler_dhw_active",
        "binary_sensor.dhw_active",
    ):
        st = hass.states.get(candidate_id)
        if st is not None:
            return candidate_id

    # 2. If ot_entity is provided, search entity registry devices / config_entry
    if ot_entity:
        try:
            ent_reg = er.async_get(hass)
        except Exception:
            ent_reg = hass.data.get("entity_registry")

        if ent_reg:
            entry = ent_reg.async_get(ot_entity)
            if entry:
                candidates: list[Any] = []
                if entry.device_id:
                    candidates.extend(er.async_entries_for_device(ent_reg, entry.device_id))
                if getattr(entry, "config_entry_id", None):
                    try:
                        for c_ent in er.async_entries_for_config_entry(ent_reg, entry.config_entry_id):
                            if c_ent not in candidates:
                                candidates.append(c_ent)
                    except (ValueError, TypeError, KeyError, AttributeError):
                        pass

                for ent in candidates:
                    eid = ent.entity_id.lower()
                    if any(ign in eid for ign in ("_temp", "_setpoint", "_activated", "_presence", "_comfort", "_eco", "_hysteresis")):
                        continue
                    if any(p in eid for p in ("dhw_charging", "dhw_active", "hot_water_charging")):
                        return ent.entity_id

    return None

def _get_configured_entity(coordinator: Any, attr: str) -> str | None:
    """Return stripped entity_id string if explicitly configured, avoiding MagicMock truthiness."""
    val = getattr(coordinator, attr, None)
    if isinstance(val, str):
        val = val.strip()
        return val or None
    return None


def _parse_flame_state(raw_val: Any) -> bool | None:
    """Parse boolean/numeric OpenTherm flame state."""
    val = str(raw_val).strip().lower()
    if val in ("on", "true", "1", "heating", "burning", "active"):
        return True
    if val in ("off", "false", "0", "idle", "standby", "inactive"):
        return False
    try:
        return float(val) > 0
    except (ValueError, TypeError):
        return None


def get_opentherm_diagnostics(coordinator: Any, hass: HomeAssistant) -> dict[str, Any]:
    """Auto-discover and read OpenTherm telemetry, registers and error flags."""
    ot_entity = _get_configured_entity(coordinator, "opentherm_entity")
    configured_dhw = _get_configured_entity(coordinator, "dhw_active_sensor")
    configured_flow_temp = _get_configured_entity(coordinator, "opentherm_flow_temp_sensor")
    configured_return_temp = _get_configured_entity(coordinator, "opentherm_return_temp_sensor")
    configured_pressure = _get_configured_entity(coordinator, "opentherm_pressure_sensor")
    configured_modulation = _get_configured_entity(coordinator, "opentherm_modulation_sensor")
    configured_flame = _get_configured_entity(coordinator, "opentherm_flame_sensor")
    configured_fault = _get_configured_entity(coordinator, "opentherm_fault_sensor")

    if not ot_entity and not any((
        configured_dhw,
        configured_flow_temp,
        configured_return_temp,
        configured_pressure,
        configured_modulation,
        configured_flame,
        configured_fault,
    )):
        return {"enabled": False}

    result: dict[str, Any] = {
        "enabled": bool(ot_entity),
        "entity_id": ot_entity,
        "water_pressure": None,
        "return_temperature": None,
        "flow_temperature": None,
        "flame_active": None,
        "modulation_level": None,
        "fault_code": None,
        "fault_active": False,
        "dhw_active": False,
        "condensing_optimal": None,
    }

    # 0. Check explicit user-configured OpenTherm & DHW sensors (highest priority)
    if configured_dhw:
        dhw_st = hass.states.get(configured_dhw)
        if dhw_st and dhw_st.state not in ("unavailable", "unknown"):
            dhw_val = str(dhw_st.state).lower()
            if dhw_val in ("on", "true", "1", "charging", "heat", "heating", "active"):
                result["dhw_active"] = True
            elif dhw_st.attributes:
                for ak in ("charging", "is_charging", "dhw_active", "active"):
                    av = dhw_st.attributes.get(ak)
                    if av is True or (isinstance(av, str) and av.lower() in ("true", "on", "1")):
                        result["dhw_active"] = True
                        break

    if configured_flow_temp:
        s_st = hass.states.get(configured_flow_temp)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            try:
                parsed_val = float(s_st.state)
                if math.isfinite(parsed_val):
                    result["flow_temperature"] = round(
                        to_celsius(parsed_val, get_state_temp_unit(s_st), hass),
                        1,
                    )
            except (ValueError, TypeError):
                pass

    if configured_return_temp:
        s_st = hass.states.get(configured_return_temp)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            try:
                parsed_val = float(s_st.state)
                if math.isfinite(parsed_val):
                    result["return_temperature"] = round(
                        to_celsius(parsed_val, get_state_temp_unit(s_st), hass),
                        1,
                    )
            except (ValueError, TypeError):
                pass

    if configured_pressure:
        s_st = hass.states.get(configured_pressure)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            try:
                parsed_val = float(s_st.state)
                if math.isfinite(parsed_val):
                    s_attrs = getattr(s_st, "attributes", None)
                    s_p_unit = s_attrs.get("unit_of_measurement") if hasattr(s_attrs, "get") else None
                    bar_val = _normalize_pressure_to_bar(parsed_val, s_p_unit)
                    if bar_val is not None and math.isfinite(bar_val):
                        result["water_pressure"] = round(bar_val, 2)
            except (ValueError, TypeError):
                pass

    if configured_modulation:
        s_st = hass.states.get(configured_modulation)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            try:
                parsed_val = float(s_st.state)
                if math.isfinite(parsed_val):
                    result["modulation_level"] = round(parsed_val, 1)
            except (ValueError, TypeError):
                pass

    if configured_flame:
        s_st = hass.states.get(configured_flame)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            parsed_flame = _parse_flame_state(s_st.state)
            if parsed_flame is not None:
                result["flame_active"] = parsed_flame

    if configured_fault:
        s_st = hass.states.get(configured_fault)
        if s_st and s_st.state not in ("unavailable", "unknown"):
            val_str = str(s_st.state).strip()
            if val_str.lower() not in _OPENTHERM_NON_FAULT_STATES:
                result["fault_active"] = True
                result["fault_code"] = val_str
            else:
                result["fault_active"] = False
                result["fault_code"] = None

    # 1. Inspect direct attributes of opentherm_entity
    st = hass.states.get(ot_entity) if ot_entity else None
    if st and st.attributes:
        attrs = st.attributes
        st_unit = get_state_temp_unit(st)
        # Current / Flow temp
        if not configured_flow_temp:
            for k in ("current_temperature", "flow_temperature", "boiler_temperature", "ch_flow_temperature"):
                if k in attrs and attrs[k] is not None:
                    try:
                        result["flow_temperature"] = round(to_celsius(float(attrs[k]), st_unit, hass), 1)
                        break
                    except (ValueError, TypeError):
                        pass

        # Return temp
        if not configured_return_temp:
            for k in ("return_temperature", "return_water_temperature", "ch_return_temperature", "boiler_return_temperature"):
                if k in attrs and attrs[k] is not None:
                    try:
                        result["return_temperature"] = round(to_celsius(float(attrs[k]), st_unit, hass), 1)
                        break
                    except (ValueError, TypeError):
                        pass

        # Water Pressure
        if not configured_pressure:
            p_unit = attrs.get("pressure_unit") or attrs.get("unit_of_measurement")
            for k in ("pressure", "water_pressure", "ch_water_pressure", "boiler_pressure"):
                if k in attrs and attrs[k] is not None:
                    try:
                        bar_val = _normalize_pressure_to_bar(float(attrs[k]), p_unit)
                        if bar_val is not None:
                            result["water_pressure"] = round(bar_val, 2)
                            break
                    except (ValueError, TypeError):
                        pass

        # Modulation level
        if not configured_modulation:
            for k in ("modulation", "modulation_level", "relative_modulation_level", "relative_mod_level"):
                if k in attrs and attrs[k] is not None:
                    try:
                        result["modulation_level"] = round(float(attrs[k]), 1)
                        break
                    except (ValueError, TypeError):
                        pass

        # Flame status
        if not configured_flame:
            for k in ("flame", "flame_active", "flame_on", "flame_status"):
                if k in attrs and attrs[k] is not None:
                    v = attrs[k]
                    result["flame_active"] = bool(v) if not isinstance(v, str) else v.lower() in ("true", "on", "1")
                    break
            if result["flame_active"] is None and "hvac_action" in attrs and attrs["hvac_action"] is not None:
                hvac_act = str(attrs["hvac_action"]).lower()
                if hvac_act in ("heating", "idle", "off", "cooling", "drying", "fan"):
                    result["flame_active"] = (hvac_act == "heating")

        # Fault
        if not configured_fault:
            for k in ("fault", "fault_code", "oem_fault_code", "error_code", "fault_flags"):
                if k in attrs and attrs[k] is not None and attrs[k] is not False:
                    val_str = str(attrs[k]).strip()
                    if val_str.lower() not in _OPENTHERM_NON_FAULT_STATES:
                        result["fault_code"] = val_str
                        result["fault_active"] = True
                        break

        # DHW Active (if not already set by explicit sensor)
        if not result["dhw_active"] and not configured_dhw:
            for k in ("dhw_active", "dhw_state", "dhw_mode", "hot_water_active"):
                if k in attrs and attrs[k] is not None:
                    v = attrs[k]
                    result["dhw_active"] = bool(v) if not isinstance(v, str) else v.lower() in ("true", "on", "1")
                    break

    # 2. Check Device Registry and Config Entry for companion sensor entities (OpenTherm Gateway / ESPHome / EMS-ESP)
    if ot_entity:
        try:
            ent_reg = er.async_get(hass)
        except Exception:
            ent_reg = hass.data.get("entity_registry")

        if ent_reg and ot_entity:
            entry = ent_reg.async_get(ot_entity)
            if entry:
                same_device_entries: list[Any] = []
                if entry.device_id:
                    same_device_entries = list(er.async_entries_for_device(ent_reg, entry.device_id))
                same_device_eids = {e.entity_id for e in same_device_entries}
                candidates: list[Any] = list(same_device_entries)
                # Multi-device integrations like EMS-ESP create multiple devices under the same config_entry
                if getattr(entry, "config_entry_id", None):
                    try:
                        for c_ent in er.async_entries_for_config_entry(ent_reg, entry.config_entry_id):
                            if c_ent not in candidates:
                                candidates.append(c_ent)
                    except (ValueError, TypeError, KeyError, AttributeError):
                        pass

                for ent in candidates:
                    if ent.entity_id != ot_entity:
                        s_st = hass.states.get(ent.entity_id)
                        if not s_st or s_st.state in ("unavailable", "unknown"):
                            continue

                        eid = ent.entity_id.lower()
                        dev_cls = getattr(ent, "original_device_class", None) or getattr(ent, "device_class", None)
                        ent_dev_id = getattr(ent, "device_id", None)
                        is_other_device = bool(
                            entry.device_id
                            and ent.entity_id not in same_device_eids
                            and ent_dev_id
                            and ent_dev_id != entry.device_id
                        )
                        is_boiler_named = any(h in eid for h in _BOILER_ENTITY_HINTS)
                        allow_generic_telemetry = not is_other_device or is_boiler_named

                        # Pressure sensor (exclude weather/barometric/atmospheric sensors)
                        if allow_generic_telemetry and not configured_pressure and (dev_cls == "pressure" or "pressure" in eid) and result["water_pressure"] is None:
                            is_atmospheric = (
                                dev_cls == "atmospheric_pressure"
                                or any(kw in eid for kw in ("barometric", "atmospheric", "outdoor", "weather", "sea_level"))
                            )
                            if not is_atmospheric:
                                try:
                                    s_attrs = getattr(s_st, "attributes", None)
                                    s_p_unit = s_attrs.get("unit_of_measurement") if hasattr(s_attrs, "get") else None
                                    bar_val = _normalize_pressure_to_bar(float(s_st.state), s_p_unit)
                                    if bar_val is not None:
                                        result["water_pressure"] = round(bar_val, 2)
                                except (ValueError, TypeError):
                                    pass

                        # Return temp sensor
                        if allow_generic_telemetry and not configured_return_temp and ("return" in eid and ("temp" in eid or dev_cls == "temperature")) and result["return_temperature"] is None:
                            try:
                                result["return_temperature"] = round(
                                    to_celsius(float(s_st.state), get_state_temp_unit(s_st), hass),
                                    1,
                                )
                            except (ValueError, TypeError):
                                pass

                        # Modulation
                        if allow_generic_telemetry and not configured_modulation and ("modulation" in eid or "mod_level" in eid) and result["modulation_level"] is None:
                            try:
                                result["modulation_level"] = round(float(s_st.state), 1)
                            except (ValueError, TypeError):
                                pass

                        # Flame
                        if allow_generic_telemetry and not configured_flame and ("flame" in eid) and result["flame_active"] is None:
                            result["flame_active"] = s_st.state.lower() in ("on", "true", "1")

                        # Fault / Error
                        if allow_generic_telemetry and not configured_fault and ("fault" in eid or "error" in eid):
                            val_str = str(s_st.state).strip()
                            if val_str.lower() not in _OPENTHERM_NON_FAULT_STATES:
                                result["fault_active"] = True
                                result["fault_code"] = val_str

                        # DHW Active: filter out settings / temperatures, prioritize charging/active
                        if not result["dhw_active"] and not configured_dhw:
                            if not any(ign in eid for ign in ("_temp", "_setpoint", "_activated", "_presence", "_hysteresis", "_comfort", "_eco", "_selected", "_mode")):
                                if any(act_pattern in eid for act_pattern in ("dhw_charging", "dhw_active", "hot_water_charging")):
                                    if s_st.state.lower() in ("on", "true", "1", "charging", "heat", "heating"):
                                        result["dhw_active"] = True
                                elif ("dhw" in eid or "hot_water" in eid):
                                    if (getattr(ent, "domain", None) == "binary_sensor" or dev_cls in ("heat", "running")) and s_st.state.lower() in ("on", "true", "1"):
                                        result["dhw_active"] = True

        # Fallback check for well-known EMS-ESP standard entities
        if not result["dhw_active"] and not configured_dhw:
            for std_id in ("binary_sensor.boiler_dhw_charging", "binary_sensor.dhw_charging"):
                s_st = hass.states.get(std_id)
                if s_st and s_st.state.lower() in ("on", "true", "1", "charging", "heat", "heating"):
                    result["dhw_active"] = True
                    break

    # Compute condensing optimization metric (condenses when return water < 54°C)
    if result["return_temperature"] is not None:
        result["condensing_optimal"] = result["return_temperature"] < 54.0

    return result

def evaluate_zone_anomalies(
    coordinator: Any, 
    hass: HomeAssistant, 
    climate_id: str, 
    state: dict[str, Any], 
    boiler_on: bool
) -> tuple[str, str]:
    """
    Evaluate if a zone exhibits mechanical, hydraulic or sensor anomalies.
    Updates the `state` dict in-place and returns (anomaly_type, human_readable_description).
    """
    try:
        now_wall = time.time()
        now_mono = time.monotonic()
        zone = coordinator.zone_manager.get_zone(climate_id)
        is_diag_only = is_diagnostic_zone(zone)

        if is_diag_only:
            sensor_entity = zone.get("temp_sensor") if zone else None
            s_state = hass.states.get(sensor_entity) if sensor_entity else None
            if s_state is None:
                return ANOMALY_NONE, "Waiting for temperature reading"
            raw_val = getattr(s_state, "state", None)
            if raw_val in (None, "unavailable", "unknown"):
                state["active_anomaly"] = ANOMALY_SENSOR_TIMEOUT
                state["anomaly_details"] = f"Sensor {sensor_entity} offline/unavailable ({raw_val})"
                return ANOMALY_SENSOR_TIMEOUT, state["anomaly_details"]
            st_unit = get_state_temp_unit(s_state)
            try:
                current_temp = to_celsius(float(raw_val), st_unit, hass)
            except (ValueError, TypeError):
                return ANOMALY_NONE, "Waiting for temperature reading"
            if not math.isfinite(current_temp):
                state["active_anomaly"] = ANOMALY_SENSOR_FAULT
                state["anomaly_details"] = f"Non-finite temperature reading ({raw_val})"
                return ANOMALY_SENSOR_FAULT, state["anomaly_details"]
            target_temp = None
            demand = 0.0
        else:
            get_real = getattr(coordinator, "get_real_entity_id", None)
            resolved = get_real(climate_id) if callable(get_real) else None
            real_id = resolved if isinstance(resolved, str) and resolved else climate_id
            st = hass.states.get(real_id)
            if not st:
                return ANOMALY_NONE, "Zone not ready"

            attrs = getattr(st, "attributes", None) or {}
            current_temp = attrs.get("current_temperature") if hasattr(attrs, "get") else None
            target_temp = attrs.get("temperature") if hasattr(attrs, "get") else None
            st_unit = (attrs.get("temperature_unit") or attrs.get("unit_of_measurement")) if hasattr(attrs, "get") else None
            demand = coordinator.get_zone_demand(climate_id)

            if current_temp is None:
                return ANOMALY_NONE, "Waiting for temperature reading"

            try:
                current_temp = to_celsius(float(current_temp), st_unit, hass)
            except (ValueError, TypeError):
                state["active_anomaly"] = ANOMALY_SENSOR_FAULT
                state["anomaly_details"] = "Invalid temperature reading"
                return ANOMALY_SENSOR_FAULT, state["anomaly_details"]
            if not math.isfinite(current_temp):
                state["active_anomaly"] = ANOMALY_SENSOR_FAULT
                state["anomaly_details"] = f"Non-finite temperature reading ({current_temp})"
                return ANOMALY_SENSOR_FAULT, state["anomaly_details"]
            if target_temp is not None:
                try:
                    target_temp = to_celsius(float(target_temp), st_unit, hass)
                except (ValueError, TypeError):
                    target_temp = None

        # 0.b Sanity Check (Plausibility)
        # Only physically impossible values are flagged: cold rooms (garage,
        # unheated houses) legitimately read below 4°C.
        is_insane = False
        if current_temp < -30.0 or current_temp > 60.0:
            is_insane = True
        elif state.get("last_temp_seen") is not None and state.get("last_temp_time") is not None:
            delta_seen = abs(state["last_temp_seen"] - current_temp)
            dt_seen = now_mono - state["last_temp_time"]
            if (delta_seen > 4.0 and dt_seen < 1800) or (delta_seen > 6.0 and dt_seen < 3600):
                # Spike sanity check: if the new reading is sustained across consecutive ticks (>=1s apart),
                # accept it rather than locking the zone to 0% for 10 full minutes.
                spike_cand = state.get("spike_cand")
                spike_count = state.get("spike_count", 0)
                last_spike_time = state.get("last_spike_time")
                if spike_cand is not None and abs(spike_cand - current_temp) < 0.5:
                    if last_spike_time is None or (now_mono - last_spike_time) >= 1.0:
                        spike_count += 1
                        state["last_spike_time"] = now_mono
                else:
                    spike_cand = current_temp
                    spike_count = 1
                    state["last_spike_time"] = now_mono
                state["spike_cand"] = spike_cand
                state["spike_count"] = spike_count

                if spike_count >= 3:
                    # Sustained reading: accept new reading
                    state["last_temp_seen"] = current_temp
                    state["last_temp_time"] = now_mono
                    state["spike_cand"] = None
                    state["spike_count"] = 0
                    state["last_spike_time"] = None
                else:
                    is_insane = True
            else:
                state["spike_cand"] = None
                state["spike_count"] = 0
                state["last_spike_time"] = None

        if is_insane:
            state["active_anomaly"] = ANOMALY_SENSOR_FAULT
            state["anomaly_details"] = f"Implausible temperature reading or abnormal spike ({current_temp}°C)"
            return ANOMALY_SENSOR_FAULT, state["anomaly_details"]

        # 0.c Watchdog Sensor Timeout Check
        state["fallback_ok"] = False
        timeout_min = zone.get("sensor_timeout_min", 240) if zone else 240
        sensor_entity = zone.get("temp_sensor") if zone else None
        sensor_ts: float | None = None
        sensor_elapsed_sec: float | None = None
        if sensor_entity and timeout_min > 0:
            s_state = hass.states.get(sensor_entity)
            if s_state:
                is_disconnected = s_state.state in ("unavailable", "unknown")
                s_reported = s_state.last_reported if hasattr(s_state, "last_reported") else getattr(s_state, "last_updated", None)
                ts = s_reported.timestamp() if (s_reported and hasattr(s_reported, "timestamp")) else None
                elapsed_sec = (now_wall - ts) if isinstance(ts, (int, float)) else 0.0
                if isinstance(ts, (int, float)):
                    sensor_ts = float(ts)
                    sensor_elapsed_sec = float(elapsed_sec)

                # Check for TRV fallback
                trvs = (zone.get("climates") or zone.get("climate_entities") or [])
                for trv in trvs:
                    trv_st = hass.states.get(trv)
                    if trv_st and trv_st.attributes.get("current_temperature") is not None:
                        state["fallback_ok"] = True
                        break

                valid_float = False
                if not is_disconnected:
                    try:
                        parsed_s = float(s_state.state)
                        if math.isfinite(parsed_s):
                            valid_float = True
                            if elapsed_sec <= 86400:
                                state["fallback_ok"] = True
                    except (ValueError, TypeError):
                        valid_float = False

                should_flag_timeout = is_disconnected or (
                    elapsed_sec > (timeout_min * 60)
                    and (not valid_float or elapsed_sec > 86400 or timeout_min < 240)
                )
                if should_flag_timeout:
                    state["active_anomaly"] = ANOMALY_SENSOR_TIMEOUT
                    suffix = " - active fallback" if state["fallback_ok"] else ""
                    if is_disconnected:
                        state["anomaly_details"] = f"Sensor {sensor_entity} offline/unavailable ({s_state.state}){suffix}"
                    else:
                        state["anomaly_details"] = f"Sensor {sensor_entity} quiet: no updates for {int(elapsed_sec / 60)} min (limit: {timeout_min} min){suffix}"
                    return ANOMALY_SENSOR_TIMEOUT, state["anomaly_details"]

        # Update last_temp_seen BEFORE bypass return so unbypassing does not mistake normal drift for a spike
        if state.get("last_temp_seen") is None or state.get("last_temp_seen") != current_temp:
            state["last_temp_seen"] = current_temp
            state["last_temp_time"] = now_mono

        if is_diag_only:
            if zone:
                sensor_id = zone.get("temp_sensor")
                if sensor_id:
                    bat = get_battery_level(hass, sensor_id)
                    if bat is not None and bat <= 10:
                        state["active_anomaly"] = ANOMALY_LOW_BATTERY
                        state["anomaly_details"] = f"Sensor {sensor_id} battery low ({bat}%)"
                        return ANOMALY_LOW_BATTERY, state["anomaly_details"]
            state["active_anomaly"] = ANOMALY_NONE
            state["anomaly_details"] = "Diagnostic sensor nominal"
            return ANOMALY_NONE, state["anomaly_details"]

        if (
            sensor_ts is not None
            and math.isfinite(sensor_ts)
            and sensor_elapsed_sec is not None
            and sensor_elapsed_sec < 3600
            and sensor_ts > state.get("last_sensor_report_ts", 0.0)
        ):
            state["last_sensor_report_ts"] = sensor_ts
            state["last_temp_time"] = now_mono

        # If the zone is Bypassed, it is intentionally excluded from heating
        zone_mode = coordinator.get_zone_mode(climate_id)
        if zone_mode == "bypass":
            state["trv_closed_start_time"] = None
            state["active_anomaly"] = ANOMALY_NONE
            state["anomaly_details"] = "Zone bypassed (Excluded from heating)"
            return ANOMALY_NONE, state["anomaly_details"]

        # 1. Staleness Check: Has the temperature sensor not changed in > 6 hours while heating?
        if (
            (boiler_on and demand > 0.0)
            and state.get("last_temp_time") is not None
            and (now_mono - state["last_temp_time"]) > 21600
        ):
            # Same exact float value for > 6 hours while heating is active
            state["active_anomaly"] = ANOMALY_STALE_SENSOR
            state["anomaly_details"] = ANOMALY_LABELS[ANOMALY_STALE_SENSOR]
            return ANOMALY_STALE_SENSOR, state["anomaly_details"]

        # Check master operation mode
        master_mode = str(getattr(coordinator, "master_hvac_mode", "heat")).lower()
        is_cool = (master_mode == "cool")

        # Update last heating time and peak heating setpoint
        if not is_cool and boiler_on and demand > 0.0:
            state["last_heating_time"] = now_mono
            if target_temp is not None:
                prev_ht = state.get("last_heating_target")
                state["last_heating_target"] = (
                    max(float(target_temp), float(prev_ht))
                    if isinstance(prev_ht, (int, float))
                    else float(target_temp)
                )

        # 2. Overshoot Check: Only if heating was active recently (within the last 2 hours)
        # If heating wasn't active recently, warm room temperature is natural ambient/solar heat.
        # Compare against last active heating target so intentional setpoint drops do not trigger false alarms.
        heated_recently = state.get("last_heating_time") is not None and (now_mono - state.get("last_heating_time", 0)) < 7200
        if not heated_recently:
            state["last_heating_target"] = None
        eff_overshoot_target = (
            max(float(target_temp), float(state["last_heating_target"]))
            if (target_temp is not None and isinstance(state.get("last_heating_target"), (int, float)))
            else target_temp
        )
        if not is_cool and heated_recently and eff_overshoot_target is not None and current_temp > (float(eff_overshoot_target) + 1.5):
            state["active_anomaly"] = ANOMALY_OVERSHOOT
            state["anomaly_details"] = f"Current temperature ({current_temp}°C) exceeds target ({eff_overshoot_target}°C) by >1.5°C from residual heat"
            return ANOMALY_OVERSHOOT, state["anomaly_details"]

        # Independent split-only zones do not use central hydronic valves/TRVs or boiler
        uses_central_plant = zone_calls_central_plant(zone) if isinstance(zone, dict) else True
        if not uses_central_plant:
            state["high_demand_start_time"] = None
            state["high_demand_start_temp"] = None
            state["ghost_heat_start_temp"] = None
            state["trv_closed_start_time"] = None
        else:
            # 3. Stuck Closed Valve: Demand == 100% for > 75 min, but temperature did not rise/fall >= 0.2°C
            if demand >= 99.0 and boiler_on:
                if state.get("high_demand_start_time") is None:
                    state["high_demand_start_time"] = now_mono
                    state["high_demand_start_temp"] = current_temp
                elif (now_mono - (state.get("high_demand_start_time") or 0)) > 4500:  # 75 minutes
                    start_t = state.get("high_demand_start_temp")
                    if start_t is not None:
                        if is_cool:
                            # In cool mode, temperature must fall. Do not flag if temperature is falling!
                            if (start_t - current_temp) < 0.2:
                                state["active_anomaly"] = ANOMALY_VALVE_STUCK_CLOSED
                                state["anomaly_details"] = f"Cooling active at 100% for >75 min but temperature is not falling ({start_t}°C → {current_temp}°C)"
                                return ANOMALY_VALVE_STUCK_CLOSED, state["anomaly_details"]
                        else:
                            if (current_temp - start_t) < 0.2:
                                state["active_anomaly"] = ANOMALY_VALVE_STUCK_CLOSED
                                state["anomaly_details"] = f"Heating active at 100% for >75 min but temperature is not rising ({start_t}°C → {current_temp}°C)"
                                return ANOMALY_VALVE_STUCK_CLOSED, state["anomaly_details"]
            elif demand < 80.0 or not boiler_on:
                # Reset stuck-closed tracker if demand dropped below 80% or boiler is off
                state["high_demand_start_time"] = None
                state["high_demand_start_temp"] = None

            # Check if passive heat is allowed (via dynamic switch or zone config)
            allow_passive_heat = coordinator.zone_manager.is_passive_heat_allowed(climate_id)

            # 4. Ghost Heating / Stuck Open: Zone is OFF or demand is 0, but room temp rose > 0.8°C while boiler running
            if not is_cool and demand <= 0.0 and boiler_on:
                if allow_passive_heat:
                    # Passive heat allowed (fan coil without shut-off valve, open mezzanine, etc.)
                    state["ghost_heat_start_temp"] = None
                elif state.get("ghost_heat_start_temp") is None:
                    state["ghost_heat_start_temp"] = current_temp
                elif (current_temp - (state.get("ghost_heat_start_temp") or current_temp)) > 0.8:
                    state["active_anomaly"] = ANOMALY_GHOST_HEATING
                    state["anomaly_details"] = f"Temperature rose from {state['ghost_heat_start_temp']}°C to {current_temp}°C with 0% zone demand"
                    return ANOMALY_GHOST_HEATING, state["anomaly_details"]
            else:
                state["ghost_heat_start_temp"] = None

            # 4b. Active TRV Closed Diagnostic (non-blocking):
            # Heating demand > 20% with active heat generator for > 5 min while all zone TRVs report closed/idle
            trv_list = (
                (zone.get(CONF_ZONE_CLIMATES) or zone.get("climates") or zone.get("climate_entities") or [])
                if zone
                else []
            )
            all_trvs_closed = False
            if not is_cool and boiler_on and demand > 20.0 and trv_list:
                any_telemetry = False
                all_closed = True
                for trv_eid in trv_list:
                    trv_st = hass.states.get(trv_eid)
                    closed_flag = is_trv_reported_closed(trv_st)
                    if closed_flag is None:
                        all_closed = False
                        break
                    any_telemetry = True
                    if not closed_flag:
                        all_closed = False
                        break
                all_trvs_closed = any_telemetry and all_closed

            if all_trvs_closed:
                if state.get("trv_closed_start_time") is None:
                    state["trv_closed_start_time"] = now_mono
                elif (now_mono - state["trv_closed_start_time"]) > 300:
                    state["active_anomaly"] = ANOMALY_TRV_NOT_OPENING
                    state["anomaly_details"] = (
                        f"Heating demand at {round(demand, 1)}% with central generator ON for >5 min, "
                        "but all zone TRVs still report closed/idle"
                    )
                    return ANOMALY_TRV_NOT_OPENING, state["anomaly_details"]
            else:
                state["trv_closed_start_time"] = None

        # 5. Battery Check (Non-critical warning, evaluated after critical checks)
        if zone:
            sensor_id = zone.get("temp_sensor")
            if sensor_id:
                bat = get_battery_level(hass, sensor_id)
                if bat is not None and bat <= 10:
                    state["active_anomaly"] = ANOMALY_LOW_BATTERY
                    state["anomaly_details"] = f"Sensor {sensor_id} battery low ({bat}%)"
                    return ANOMALY_LOW_BATTERY, state["anomaly_details"]

        # No active anomaly
        state["active_anomaly"] = ANOMALY_NONE
        state["anomaly_details"] = ANOMALY_LABELS[ANOMALY_NONE]
        return ANOMALY_NONE, state["anomaly_details"]

    except Exception as err:
        _LOGGER.debug("Error in evaluate_zone_anomalies for %s: %s", climate_id, err)
        return ANOMALY_NONE, "Evaluation error"
