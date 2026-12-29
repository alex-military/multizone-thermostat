"""Validators for Multizone Thermostat config flow."""

def validate_opentherm_temps(min_temp: float, max_temp: float) -> dict[str, str]:
    """Validate OpenTherm temperature ranges."""
    errors = {}
    if min_temp >= max_temp:
        errors["base"] = "invalid_temp_range"
    return errors

def validate_plants_selection(enable_gas: bool, enable_hp: bool) -> dict[str, str]:
    """Validate that at least one central plant generator is selected."""
    errors = {}
    if not enable_gas and not enable_hp:
        errors["base"] = "no_plants_selected"
    return errors

def validate_heat_pump_temps(min_temp: float, max_temp: float) -> dict[str, str]:
    """Validate Heat Pump temperature ranges for OpenTherm mode."""
    errors = {}
    if min_temp >= max_temp:
        errors["base"] = "invalid_temp_range"
    return errors

def validate_heat_pump_cool_temps(min_temp: float, max_temp: float) -> dict[str, str]:
    """Validate Heat Pump cooling temperature ranges."""
    errors = {}
    if min_temp >= max_temp:
        errors["base"] = "hp_temps_invalid"
    return errors

from ..const import (
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    DEFAULT_ZONE_ROLE,
    ZONE_ROLE_DIAGNOSTIC,
    make_zone_entity_id,
)

def validate_zone_input(
    zone_name: str,
    climates: list[str],
    switches: list[str],
    already_added: list[str],
    valves: list[str] | None = None,
    split_climate: str | None = None,
    zone_role: str = DEFAULT_ZONE_ROLE,
    temp_sensor: str | None = None,
) -> dict[str, str]:
    """Validate user input when adding or editing a zone."""
    errors = {}
    existing_slugs = {make_zone_entity_id(name) for name in already_added if name}
    if not zone_name:
        errors[CONF_ZONE_NAME] = "zone_name_required"
    elif zone_name in already_added or make_zone_entity_id(zone_name) in existing_slugs:
        errors[CONF_ZONE_NAME] = "zone_name_exists"
    elif zone_role == ZONE_ROLE_DIAGNOSTIC:
        if not temp_sensor or temp_sensor == "none":
            errors[CONF_ZONE_TEMP_SENSOR] = "temp_sensor_required"
    elif not climates and not switches and not (valves or []) and not split_climate:
        errors["base"] = "no_actuators_selected"
    return errors

def validate_geofencing(geofencing_enabled: bool, presence_sensor: str | None) -> dict[str, str]:
    """Validate geofencing configuration."""
    errors = {}
    if geofencing_enabled and not presence_sensor:
        errors["presence_sensor"] = "presence_sensor_required"
    return errors


from ..const import (
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_NAME,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_NAME,
    CONF_MIXER_SETPOINT_ENTITY,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_VALVE_ENTITY,
    DEFAULT_MIXER_UFH_WARN_MAX_FLOW_C,
    EMITTER_TYPE_UNDERFLOOR,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
    make_hydraulic_slug,
)


def validate_circulator_input(
    name: str,
    entity_id: str | None,
    existing_names: list[str],
    pump_type: str,
) -> dict[str, str]:
    """Validate external circulator configuration."""
    errors: dict[str, str] = {}
    clean_name = (name or "").strip()
    existing_slugs = {make_hydraulic_slug(n) for n in existing_names if n}
    if not clean_name:
        errors[CONF_CIRCULATOR_NAME] = "circulator_name_required"
    elif clean_name in existing_names or make_hydraulic_slug(clean_name) in existing_slugs:
        errors[CONF_CIRCULATOR_NAME] = "circulator_name_exists"
    if not entity_id or entity_id == "none":
        errors[CONF_CIRCULATOR_ENTITY] = "circulator_entity_required"
    return errors


def validate_mixer_input(
    name: str,
    mixer_type: str,
    existing_names: list[str],
    min_flow_temp: float,
    max_flow_temp: float,
    emitter_type: str,
    setpoint_entity: str | None = None,
    hardware_safety_ack: bool = False,
    valve_entity: str | None = None,
    supply_temp_sensor: str | None = None,
) -> dict[str, str]:
    """Validate mixing valve configuration including UFH hardware safety acknowledgment."""
    errors: dict[str, str] = {}
    clean_name = (name or "").strip()
    existing_slugs = {make_hydraulic_slug(n) for n in existing_names if n}
    if not clean_name:
        errors[CONF_MIXER_NAME] = "mixer_name_required"
    elif clean_name in existing_names or make_hydraulic_slug(clean_name) in existing_slugs:
        errors[CONF_MIXER_NAME] = "mixer_name_exists"
    if min_flow_temp >= max_flow_temp:
        errors["base"] = "invalid_temp_range"
    if mixer_type == MIXER_TYPE_LOCAL_CONTROLLER and (not setpoint_entity or setpoint_entity == "none"):
        errors[CONF_MIXER_SETPOINT_ENTITY] = "mixer_setpoint_required"
    if mixer_type == MIXER_TYPE_DIRECT_0_10V:
        if not valve_entity or valve_entity == "none":
            errors[CONF_MIXER_VALVE_ENTITY] = "mixer_valve_required"
        if not supply_temp_sensor or supply_temp_sensor == "none":
            errors[CONF_MIXER_SUPPLY_SENSOR] = "mixer_supply_sensor_required"
    if (
        emitter_type == EMITTER_TYPE_UNDERFLOOR
        and (mixer_type != MIXER_TYPE_MECHANICAL or max_flow_temp > DEFAULT_MIXER_UFH_WARN_MAX_FLOW_C)
        and not hardware_safety_ack
    ):
        errors[CONF_MIXER_HARDWARE_SAFETY_ACK] = "hardware_safety_ack_required"
    return errors
