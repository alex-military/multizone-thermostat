"""Helpers for Multizone Thermostat config flow."""
import logging
from typing import Any

from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)


def _get_entities_by_domain(hass: HomeAssistant, domain: str, include_none: bool = False) -> dict[str, str]:
    """Return entities for a specific domain efficiently."""
    entity_reg = er.async_get(hass)
    entities = {"none": "None"} if include_none else {}
    
    entries = entity_reg.entities.values() if hasattr(entity_reg, "entities") and hasattr(entity_reg.entities, "values") else []
    for entry in entries:
        if getattr(entry, "domain", None) == domain and not getattr(entry, "disabled", False):
            state = hass.states.get(entry.entity_id)
            name = state.attributes.get("friendly_name", entry.entity_id) if state else entry.entity_id
            entities[entry.entity_id] = name
            
    for state in hass.states.async_all(domain):
        if state.entity_id not in entities:
            reg_entry = entity_reg.async_get(state.entity_id) if hasattr(entity_reg, "async_get") else None
            if reg_entry and getattr(reg_entry, "disabled", False):
                continue
            entities[state.entity_id] = state.attributes.get("friendly_name", state.entity_id)
            
    if include_none:
        sorted_entities = {"none": "None"}
        sorted_entities.update(dict(sorted({k: v for k, v in entities.items() if k != "none"}.items(), key=lambda x: x[1])))
        return sorted_entities
    return dict(sorted(entities.items(), key=lambda x: x[1]))


def _get_switch_entities(hass: HomeAssistant) -> dict[str, str]:
    return _get_entities_by_domain(hass, SWITCH_DOMAIN)


def _get_climate_entities(hass: HomeAssistant) -> dict[str, str]:
    return _get_entities_by_domain(hass, CLIMATE_DOMAIN)


def _get_binary_sensor_entities(hass: HomeAssistant) -> dict[str, str]:
    return _get_entities_by_domain(hass, BINARY_SENSOR_DOMAIN, include_none=True)


def _get_temperature_sensor_entities(hass: HomeAssistant) -> dict[str, str]:
    """Return all temperature sensor and weather entities as {entity_id: friendly_name}."""
    sensors = {}
    
    for state in hass.states.async_all("weather"):
        sensors[state.entity_id] = state.attributes.get("friendly_name", state.entity_id)
        
    for state in hass.states.async_all(SENSOR_DOMAIN):
        if state.attributes.get("device_class") == "temperature":
            sensors[state.entity_id] = state.attributes.get("friendly_name", state.entity_id)
            
    return dict(sorted(sensors.items(), key=lambda x: x[1]))


def _remove_entity_from_registry(hass: HomeAssistant, entity_id: str) -> None:
    """Remove an entity from the entity registry."""
    ent_reg = er.async_get(hass)
    if ent_reg.async_get(entity_id):
        ent_reg.async_remove(entity_id)
        _LOGGER.debug("Removed %s from entity registry", entity_id)


def flatten_zone_user_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten user_input dictionary across collapsible sections."""
    flattened = dict(user_input)
    for section_key in ("trv_settings", "valve_settings", "relay_settings", "safety_settings", "split_settings"):
        sec = flattened.pop(section_key, None)
        if isinstance(sec, dict):
            flattened.update(sec)
    return flattened


def flatten_opentherm_user_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten OpenTherm form user_input across collapsible sections."""
    flattened = dict(user_input)
    sec = flattened.pop("opentherm_sensors", None)
    if isinstance(sec, dict):
        flattened.update(sec)
    return flattened


TRV_SENSOR_SELECT_SUFFIX = "__sensor_select"


def parse_trv_calibration_input(
    user_input: dict[str, Any] | None,
    climates: list[str] | None = None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Split TRV calibration form input into calibration entities and sensor select entities."""
    calibrations: dict[str, str] = {}
    sensor_selects: dict[str, str] = {}
    if not isinstance(user_input, dict):
        return calibrations, sensor_selects

    allowed = set(climates) if climates is not None else None
    for key, raw_val in user_input.items():
        if not isinstance(raw_val, str):
            continue
        val = raw_val.strip()
        if not val or val.lower() == "none":
            continue
        if key.endswith(TRV_SENSOR_SELECT_SUFFIX):
            trv_id = key[: -len(TRV_SENSOR_SELECT_SUFFIX)]
            if allowed is None or trv_id in allowed:
                sensor_selects[trv_id] = val
        elif allowed is None or key in allowed:
            calibrations[key] = val
    return calibrations, sensor_selects


def flatten_circulator_user_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten circulator form input across collapsible sections."""
    flattened = dict(user_input)
    sec = flattened.pop("variable_pump_settings", None)
    if isinstance(sec, dict):
        flattened.update(sec)
    return flattened


def flatten_mixer_user_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten mixing valve form input across collapsible sections."""
    flattened = dict(user_input)
    sec = flattened.pop("mixer_advanced_settings", None)
    if isinstance(sec, dict):
        flattened.update(sec)
    return flattened


def flatten_hydraulics_prompt_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """Flatten hydraulics prompt form input across collapsible sections."""
    flattened = dict(user_input)
    sec = flattened.pop("dew_point_settings", None)
    if isinstance(sec, dict):
        flattened.update(sec)
    return flattened


def _opt_str(val: Any) -> str | None:
    if not isinstance(val, str):
        return None
    clean = val.strip()
    return None if (not clean or clean.lower() == "none") else clean


def build_circulator_dict(user_input: dict[str, Any], existing_id: str | None = None) -> dict[str, Any]:
    """Build a canonical circulator configuration dict from flattened flow input."""
    from ..const import (
        CIRCULATOR_TYPE_ON_OFF,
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
        DEFAULT_CIRCULATOR_ALLOW_COOLING,
        DEFAULT_CIRCULATOR_ANTI_SEIZE,
        DEFAULT_CIRCULATOR_MIN_SPEED,
        DEFAULT_CIRCULATOR_OUTPUT_SCALE,
        DEFAULT_CIRCULATOR_OVERRUN_S,
        DEFAULT_CIRCULATOR_PROFILE,
        DEFAULT_CIRCULATOR_TARGET_DELTA_T,
        DEFAULT_CIRCULATOR_VALVE_DELAY,
        make_hydraulic_slug,
    )

    name = str(user_input.get(CONF_CIRCULATOR_NAME) or "").strip()
    cid = existing_id or make_hydraulic_slug(name)
    data: dict[str, Any] = {
        CONF_CIRCULATOR_ID: cid,
        CONF_CIRCULATOR_NAME: name,
        CONF_CIRCULATOR_TYPE: user_input.get(CONF_CIRCULATOR_TYPE, CIRCULATOR_TYPE_ON_OFF),
        CONF_CIRCULATOR_ENTITY: _opt_str(user_input.get(CONF_CIRCULATOR_ENTITY)) or "",
        CONF_CIRCULATOR_VALVE_DELAY: float(user_input.get(CONF_CIRCULATOR_VALVE_DELAY, DEFAULT_CIRCULATOR_VALVE_DELAY)),
        CONF_CIRCULATOR_OVERRUN: float(user_input.get(CONF_CIRCULATOR_OVERRUN, DEFAULT_CIRCULATOR_OVERRUN_S)),
        CONF_CIRCULATOR_ALLOW_COOLING: bool(user_input.get(CONF_CIRCULATOR_ALLOW_COOLING, DEFAULT_CIRCULATOR_ALLOW_COOLING)),
        CONF_CIRCULATOR_ANTI_SEIZE: bool(user_input.get(CONF_CIRCULATOR_ANTI_SEIZE, DEFAULT_CIRCULATOR_ANTI_SEIZE)),
        CONF_CIRCULATOR_PROFILE: user_input.get(CONF_CIRCULATOR_PROFILE, DEFAULT_CIRCULATOR_PROFILE),
        CONF_CIRCULATOR_OUTPUT_SCALE: user_input.get(CONF_CIRCULATOR_OUTPUT_SCALE, DEFAULT_CIRCULATOR_OUTPUT_SCALE),
        CONF_CIRCULATOR_MIN_SPEED: float(user_input.get(CONF_CIRCULATOR_MIN_SPEED, DEFAULT_CIRCULATOR_MIN_SPEED)),
        CONF_CIRCULATOR_TARGET_DELTA_T: float(user_input.get(CONF_CIRCULATOR_TARGET_DELTA_T, DEFAULT_CIRCULATOR_TARGET_DELTA_T)),
    }
    for key in (CONF_CIRCULATOR_SUPPLY_SENSOR, CONF_CIRCULATOR_RETURN_SENSOR):
        val = _opt_str(user_input.get(key))
        if val:
            data[key] = val
    for key in (CONF_CIRCULATOR_CUSTOM_OFF_DUTY, CONF_CIRCULATOR_CUSTOM_MIN_DUTY, CONF_CIRCULATOR_CUSTOM_MAX_DUTY):
        raw = user_input.get(key)
        if raw is not None and raw != "":
            data[key] = float(raw)
    return data


def build_mixer_dict(user_input: dict[str, Any], existing_id: str | None = None) -> dict[str, Any]:
    """Build a canonical mixing valve configuration dict from flattened flow input."""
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
        CONF_MIXER_SETPOINT_ENTITY,
        CONF_MIXER_SOFT_START_RATE,
        CONF_MIXER_SUPPLY_SENSOR,
        CONF_MIXER_TYPE,
        CONF_MIXER_UFH_ABS_TRIP_TEMP,
        CONF_MIXER_VALVE_ENTITY,
        CONF_MIXER_VALVE_SCALE,
        DEFAULT_MIXER_EMERGENCY_HOLD_S,
        DEFAULT_MIXER_EMERGENCY_OFFSET_C,
        DEFAULT_MIXER_INVERT_OUTPUT,
        DEFAULT_MIXER_MIN_FLOW_C,
        DEFAULT_MIXER_PI_KI,
        DEFAULT_MIXER_PI_KP,
        DEFAULT_MIXER_PRIMARY_OFFSET_C,
        DEFAULT_MIXER_SOFT_START_RATE_C,
        DEFAULT_MIXER_UFH_ABS_TRIP_C,
        DEFAULT_MIXER_UFH_MAX_FLOW_C,
        DEFAULT_MIXER_VALVE_SCALE,
        EMITTER_TYPE_UNDERFLOOR,
        MIXER_TYPE_MECHANICAL,
        make_hydraulic_slug,
    )

    name = str(user_input.get(CONF_MIXER_NAME) or "").strip()
    mid = existing_id or make_hydraulic_slug(name)
    data: dict[str, Any] = {
        CONF_MIXER_ID: mid,
        CONF_MIXER_NAME: name,
        CONF_MIXER_TYPE: user_input.get(CONF_MIXER_TYPE, MIXER_TYPE_MECHANICAL),
        CONF_MIXER_EMITTER_TYPE: user_input.get(CONF_MIXER_EMITTER_TYPE, EMITTER_TYPE_UNDERFLOOR),
        CONF_MIXER_MIN_FLOW_TEMP: float(user_input.get(CONF_MIXER_MIN_FLOW_TEMP, DEFAULT_MIXER_MIN_FLOW_C)),
        CONF_MIXER_MAX_FLOW_TEMP: float(user_input.get(CONF_MIXER_MAX_FLOW_TEMP, DEFAULT_MIXER_UFH_MAX_FLOW_C)),
        CONF_MIXER_PRIMARY_OFFSET: float(user_input.get(CONF_MIXER_PRIMARY_OFFSET, DEFAULT_MIXER_PRIMARY_OFFSET_C)),
        CONF_MIXER_HARDWARE_SAFETY_ACK: bool(user_input.get(CONF_MIXER_HARDWARE_SAFETY_ACK, False)),
        CONF_MIXER_SOFT_START_RATE: float(user_input.get(CONF_MIXER_SOFT_START_RATE, DEFAULT_MIXER_SOFT_START_RATE_C)),
        CONF_MIXER_EMERGENCY_OFFSET: float(user_input.get(CONF_MIXER_EMERGENCY_OFFSET, DEFAULT_MIXER_EMERGENCY_OFFSET_C)),
        CONF_MIXER_UFH_ABS_TRIP_TEMP: float(user_input.get(CONF_MIXER_UFH_ABS_TRIP_TEMP, DEFAULT_MIXER_UFH_ABS_TRIP_C)),
        CONF_MIXER_EMERGENCY_HOLD_S: float(user_input.get(CONF_MIXER_EMERGENCY_HOLD_S, DEFAULT_MIXER_EMERGENCY_HOLD_S)),
        CONF_MIXER_VALVE_SCALE: user_input.get(CONF_MIXER_VALVE_SCALE, DEFAULT_MIXER_VALVE_SCALE),
        CONF_MIXER_INVERT_OUTPUT: bool(user_input.get(CONF_MIXER_INVERT_OUTPUT, DEFAULT_MIXER_INVERT_OUTPUT)),
        CONF_MIXER_PI_KP: float(user_input.get(CONF_MIXER_PI_KP, DEFAULT_MIXER_PI_KP)),
        CONF_MIXER_PI_KI: float(user_input.get(CONF_MIXER_PI_KI, DEFAULT_MIXER_PI_KI)),
    }
    for key in (
        CONF_MIXER_SETPOINT_ENTITY,
        CONF_MIXER_VALVE_ENTITY,
        CONF_MIXER_SUPPLY_SENSOR,
        CONF_MIXER_DEHUMIDIFIER_ENTITY,
        CONF_MIXER_CONDENSATION_SENSOR,
    ):
        val = _opt_str(user_input.get(key))
        if val:
            data[key] = val
    return data

