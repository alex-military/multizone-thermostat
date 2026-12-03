"""Validators for Multizone Thermostat config flow."""

def validate_opentherm_temps(min_temp: float, max_temp: float) -> dict[str, str]:
    """Validate OpenTherm temperature ranges."""
    errors = {}
    if min_temp >= max_temp:
        errors["base"] = "invalid_temp_range"
    return errors

from ..const import CONF_ZONE_NAME, make_zone_entity_id

def validate_zone_input(
    zone_name: str,
    climates: list[str],
    switches: list[str],
    already_added: list[str],
    valves: list[str] | None = None,
) -> dict[str, str]:
    """Validate user input when adding or editing a zone."""
    errors = {}
    existing_ids = {make_zone_entity_id(n) for n in already_added if isinstance(n, str) and n}
    if not zone_name:
        errors[CONF_ZONE_NAME] = "zone_name_required"
    elif zone_name in already_added or make_zone_entity_id(zone_name) in existing_ids:
        errors[CONF_ZONE_NAME] = "zone_name_exists"
    elif not climates and not switches and not (valves or []):
        errors["base"] = "no_actuators_selected"
    return errors

def validate_geofencing(geofencing_enabled: bool, presence_sensor: str | None) -> dict[str, str]:
    """Validate geofencing configuration."""
    errors = {}
    if geofencing_enabled and not presence_sensor:
        errors["presence_sensor"] = "presence_sensor_required"
    return errors
