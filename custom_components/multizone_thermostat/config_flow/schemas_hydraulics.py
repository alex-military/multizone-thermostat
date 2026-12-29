"""Phase 12 Config/Options Flow schemas for external circulators, mixing valves & dew-point."""
from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import data_entry_flow
from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.helpers import selector

from ..const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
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
    CONF_CONDENSATION_SENSOR,
    CONF_DEHUMIDIFIER_ENTITY,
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
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_MIXING_VALVE_ID,
    DEFAULT_CIRCULATOR_ALLOW_COOLING,
    DEFAULT_CIRCULATOR_ANTI_SEIZE,
    DEFAULT_CIRCULATOR_MIN_SPEED,
    DEFAULT_CIRCULATOR_OUTPUT_SCALE,
    DEFAULT_CIRCULATOR_OVERRUN_S,
    DEFAULT_CIRCULATOR_PROFILE,
    DEFAULT_CIRCULATOR_TARGET_DELTA_T,
    DEFAULT_CIRCULATOR_VALVE_DELAY,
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
    EMITTER_TYPE_FANCOIL,
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
    VALVE_SCALE_PERCENT,
    VALVE_SCALE_VOLT,
)


def _opt_entity_key(key: str, suggested: str | None):
    return vol.Optional(key, description={"suggested_value": suggested}) if suggested else vol.Optional(key)


def get_hydraulics_prompt_schema(
    has_circulators: bool = False,
    has_mixers: bool = False,
    dehumidifier_entity: str | None = None,
    condensation_sensor: str | None = None,
) -> vol.Schema:
    """Progressive disclosure prompt for external circulators, mixing valves & dew-point watchdog."""
    return vol.Schema({
        vol.Required("has_external_circulators", default=has_circulators): bool,
        vol.Required("has_mixing_valves", default=has_mixers): bool,
        vol.Optional("dew_point_settings"): data_entry_flow.section(
            vol.Schema({
                _opt_entity_key(CONF_DEHUMIDIFIER_ENTITY, dehumidifier_entity): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=["humidifier", "switch", "climate"])
                ),
                _opt_entity_key(CONF_CONDENSATION_SENSOR, condensation_sensor): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain=BINARY_SENSOR_DOMAIN)
                ),
            }),
            {"collapsed": True},
        ),
    })


def get_circulator_schema(
    current_data: dict[str, Any] | None = None,
    include_add_another: bool = True,
) -> vol.Schema:
    """Schema to add or edit an external circulator / booster pump."""
    d = current_data or {}
    schema_dict: dict[Any, Any] = {
        vol.Required(CONF_CIRCULATOR_NAME, default=d.get(CONF_CIRCULATOR_NAME, "")): str,
        vol.Required(CONF_CIRCULATOR_TYPE, default=d.get(CONF_CIRCULATOR_TYPE, CIRCULATOR_TYPE_ON_OFF)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=CIRCULATOR_TYPE_ON_OFF, label="ON/OFF Relay (switch.*)"),
                    selector.SelectOptionDict(value=CIRCULATOR_TYPE_VARIABLE, label="Variable Speed 0-10V / PWM (number.*)"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
    }
    ent_val = d.get(CONF_CIRCULATOR_ENTITY)
    schema_dict[
        vol.Required(CONF_CIRCULATOR_ENTITY, default=ent_val) if ent_val else vol.Required(CONF_CIRCULATOR_ENTITY)
    ] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=[SWITCH_DOMAIN, "number", "input_number"])
    )
    schema_dict[vol.Optional(CONF_CIRCULATOR_VALVE_DELAY, default=d.get(CONF_CIRCULATOR_VALVE_DELAY, DEFAULT_CIRCULATOR_VALVE_DELAY))] = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=300, step=5, mode=selector.NumberSelectorMode.BOX)
    )
    schema_dict[vol.Optional(CONF_CIRCULATOR_OVERRUN, default=d.get(CONF_CIRCULATOR_OVERRUN, DEFAULT_CIRCULATOR_OVERRUN_S))] = selector.NumberSelector(
        selector.NumberSelectorConfig(min=0, max=900, step=10, mode=selector.NumberSelectorMode.BOX)
    )
    schema_dict[vol.Optional(CONF_CIRCULATOR_ALLOW_COOLING, default=d.get(CONF_CIRCULATOR_ALLOW_COOLING, DEFAULT_CIRCULATOR_ALLOW_COOLING))] = bool
    schema_dict[vol.Optional(CONF_CIRCULATOR_ANTI_SEIZE, default=d.get(CONF_CIRCULATOR_ANTI_SEIZE, DEFAULT_CIRCULATOR_ANTI_SEIZE))] = bool

    var_dict: dict[Any, Any] = {
        vol.Optional(CONF_CIRCULATOR_PROFILE, default=d.get(CONF_CIRCULATOR_PROFILE, DEFAULT_CIRCULATOR_PROFILE)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value="linear_0_10v", label="Linear 0-10V / 0-100%"),
                    selector.SelectOptionDict(value="grundfos_profile_a", label="Grundfos Profile A (ALPHA1 L / UPM3 Heating — Inverted)"),
                    selector.SelectOptionDict(value="grundfos_profile_c", label="Grundfos Profile C (Solar / Direct)"),
                    selector.SelectOptionDict(value="wilo_ipwm1_heating", label="Wilo iPWM1 (Heating — Inverted)"),
                    selector.SelectOptionDict(value="wilo_ipwm2_solar", label="Wilo iPWM2 (Solar / Direct)"),
                    selector.SelectOptionDict(value="custom", label="Custom PWM Curve"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_CIRCULATOR_OUTPUT_SCALE, default=d.get(CONF_CIRCULATOR_OUTPUT_SCALE, DEFAULT_CIRCULATOR_OUTPUT_SCALE)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=VALVE_SCALE_PERCENT, label="Percentage (0 - 100%)"),
                    selector.SelectOptionDict(value=VALVE_SCALE_VOLT, label="Voltage (0.0 - 10.0 V)"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_CIRCULATOR_MIN_SPEED, default=d.get(CONF_CIRCULATOR_MIN_SPEED, DEFAULT_CIRCULATOR_MIN_SPEED)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=5, max=90, step=1, mode=selector.NumberSelectorMode.BOX)
        ),
        _opt_entity_key(CONF_CIRCULATOR_SUPPLY_SENSOR, d.get(CONF_CIRCULATOR_SUPPLY_SENSOR)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=SENSOR_DOMAIN, device_class="temperature")
        ),
        _opt_entity_key(CONF_CIRCULATOR_RETURN_SENSOR, d.get(CONF_CIRCULATOR_RETURN_SENSOR)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=SENSOR_DOMAIN, device_class="temperature")
        ),
        vol.Optional(CONF_CIRCULATOR_TARGET_DELTA_T, default=d.get(CONF_CIRCULATOR_TARGET_DELTA_T, DEFAULT_CIRCULATOR_TARGET_DELTA_T)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=20, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_CIRCULATOR_CUSTOM_OFF_DUTY, default=d.get(CONF_CIRCULATOR_CUSTOM_OFF_DUTY, 0.0)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=100, step=1, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_CIRCULATOR_CUSTOM_MIN_DUTY, default=d.get(CONF_CIRCULATOR_CUSTOM_MIN_DUTY, 25.0)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=100, step=1, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_CIRCULATOR_CUSTOM_MAX_DUTY, default=d.get(CONF_CIRCULATOR_CUSTOM_MAX_DUTY, 100.0)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=100, step=1, mode=selector.NumberSelectorMode.BOX)
        ),
    }
    schema_dict[vol.Optional("variable_pump_settings")] = data_entry_flow.section(
        vol.Schema(var_dict),
        {"collapsed": True},
    )
    if include_add_another:
        schema_dict[vol.Optional("add_another", default=False)] = bool
    return vol.Schema(schema_dict)


def get_mixer_schema(
    current_data: dict[str, Any] | None = None,
    include_add_another: bool = True,
) -> vol.Schema:
    """Schema to add or edit a mixing valve circuit."""
    d = current_data or {}
    schema_dict: dict[Any, Any] = {
        vol.Required(CONF_MIXER_NAME, default=d.get(CONF_MIXER_NAME, "")): str,
        vol.Required(CONF_MIXER_TYPE, default=d.get(CONF_MIXER_TYPE, MIXER_TYPE_MECHANICAL)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=MIXER_TYPE_MECHANICAL, label="Mechanical (Thermostatic Head)"),
                    selector.SelectOptionDict(value=MIXER_TYPE_LOCAL_CONTROLLER, label="Electronic with Local Controller (ESPHome / PLC)"),
                    selector.SelectOptionDict(value=MIXER_TYPE_DIRECT_0_10V, label="Electronic Direct 0-10V / 0-100% (HA Secondary PI Loop)"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_MIXER_EMITTER_TYPE, default=d.get(CONF_MIXER_EMITTER_TYPE, EMITTER_TYPE_UNDERFLOOR)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=EMITTER_TYPE_UNDERFLOOR, label="Underfloor Heating"),
                    selector.SelectOptionDict(value=EMITTER_TYPE_RADIATOR, label="Radiators"),
                    selector.SelectOptionDict(value=EMITTER_TYPE_FANCOIL, label="Fan Coils"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
                translation_key="emitter_type",
            )
        ),
        vol.Optional(CONF_MIXER_MIN_FLOW_TEMP, default=d.get(CONF_MIXER_MIN_FLOW_TEMP, DEFAULT_MIXER_MIN_FLOW_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=15, max=60, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_MAX_FLOW_TEMP, default=d.get(CONF_MIXER_MAX_FLOW_TEMP, DEFAULT_MIXER_UFH_MAX_FLOW_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=20, max=80, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_PRIMARY_OFFSET, default=d.get(CONF_MIXER_PRIMARY_OFFSET, DEFAULT_MIXER_PRIMARY_OFFSET_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=20, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        _opt_entity_key(CONF_MIXER_SETPOINT_ENTITY, d.get(CONF_MIXER_SETPOINT_ENTITY)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["number", "input_number", CLIMATE_DOMAIN])
        ),
        _opt_entity_key(CONF_MIXER_VALVE_ENTITY, d.get(CONF_MIXER_VALVE_ENTITY)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["number", "input_number", "valve"])
        ),
        _opt_entity_key(CONF_MIXER_SUPPLY_SENSOR, d.get(CONF_MIXER_SUPPLY_SENSOR)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=SENSOR_DOMAIN, device_class="temperature")
        ),
        vol.Optional(CONF_MIXER_HARDWARE_SAFETY_ACK, default=bool(d.get(CONF_MIXER_HARDWARE_SAFETY_ACK, False))): bool,
    }
    adv_dict: dict[Any, Any] = {
        vol.Optional(CONF_MIXER_SOFT_START_RATE, default=d.get(CONF_MIXER_SOFT_START_RATE, DEFAULT_MIXER_SOFT_START_RATE_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=15, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_EMERGENCY_OFFSET, default=d.get(CONF_MIXER_EMERGENCY_OFFSET, DEFAULT_MIXER_EMERGENCY_OFFSET_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=10, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_UFH_ABS_TRIP_TEMP, default=d.get(CONF_MIXER_UFH_ABS_TRIP_TEMP, DEFAULT_MIXER_UFH_ABS_TRIP_C)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=35, max=60, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_EMERGENCY_HOLD_S, default=d.get(CONF_MIXER_EMERGENCY_HOLD_S, DEFAULT_MIXER_EMERGENCY_HOLD_S)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=180, step=5, mode=selector.NumberSelectorMode.BOX)
        ),
        _opt_entity_key(CONF_MIXER_DEHUMIDIFIER_ENTITY, d.get(CONF_MIXER_DEHUMIDIFIER_ENTITY)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["humidifier", "switch", "climate"])
        ),
        _opt_entity_key(CONF_MIXER_CONDENSATION_SENSOR, d.get(CONF_MIXER_CONDENSATION_SENSOR)): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=BINARY_SENSOR_DOMAIN)
        ),
        vol.Optional(CONF_MIXER_VALVE_SCALE, default=d.get(CONF_MIXER_VALVE_SCALE, DEFAULT_MIXER_VALVE_SCALE)): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[
                    selector.SelectOptionDict(value=VALVE_SCALE_PERCENT, label="Percentage (0 - 100%)"),
                    selector.SelectOptionDict(value=VALVE_SCALE_VOLT, label="Voltage (0.0 - 10.0 V)"),
                ],
                mode=selector.SelectSelectorMode.DROPDOWN,
            )
        ),
        vol.Optional(CONF_MIXER_INVERT_OUTPUT, default=bool(d.get(CONF_MIXER_INVERT_OUTPUT, DEFAULT_MIXER_INVERT_OUTPUT))): bool,
        vol.Optional(CONF_MIXER_PI_KP, default=d.get(CONF_MIXER_PI_KP, DEFAULT_MIXER_PI_KP)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0.5, max=20.0, step=0.5, mode=selector.NumberSelectorMode.BOX)
        ),
        vol.Optional(CONF_MIXER_PI_KI, default=d.get(CONF_MIXER_PI_KI, DEFAULT_MIXER_PI_KI)): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0.0, max=0.2, step=0.005, mode=selector.NumberSelectorMode.BOX)
        ),
    }
    schema_dict[vol.Optional("mixer_advanced_settings")] = data_entry_flow.section(
        vol.Schema(adv_dict),
        {"collapsed": True},
    )
    if include_add_another:
        schema_dict[vol.Optional("add_another", default=False)] = bool
    return vol.Schema(schema_dict)


def get_assign_zone_hydraulics_schema(
    zones: list[dict[str, Any]],
    circulators: list[dict[str, Any]],
    mixing_valves: list[dict[str, Any]],
) -> vol.Schema:
    """Assign configured circulators and mixing valves to existing zones."""
    schema_dict: dict[Any, Any] = {}
    circ_opts = [
        selector.SelectOptionDict(value="none", label="Internal boiler pump / None"),
        *[
            selector.SelectOptionDict(value=str(c[CONF_CIRCULATOR_ID]), label=str(c.get(CONF_CIRCULATOR_NAME) or c[CONF_CIRCULATOR_ID]))
            for c in circulators
            if c.get(CONF_CIRCULATOR_ID)
        ],
    ]
    mix_opts = [
        selector.SelectOptionDict(value="none", label="None (Direct from generator)"),
        *[
            selector.SelectOptionDict(value=str(m[CONF_MIXER_ID]), label=str(m.get(CONF_MIXER_NAME) or m[CONF_MIXER_ID]))
            for m in mixing_valves
            if m.get(CONF_MIXER_ID)
        ],
    ]
    for i, z in enumerate(zones):
        if circulators:
            cur_c = z.get(CONF_ZONE_CIRCULATOR_ID) or "none"
            schema_dict[vol.Optional(f"zone_circ_{i}", default=cur_c)] = selector.SelectSelector(
                selector.SelectSelectorConfig(options=circ_opts, mode=selector.SelectSelectorMode.DROPDOWN)
            )
        if mixing_valves:
            cur_m = z.get(CONF_ZONE_MIXING_VALVE_ID) or "none"
            schema_dict[vol.Optional(f"zone_mixer_{i}", default=cur_m)] = selector.SelectSelector(
                selector.SelectSelectorConfig(options=mix_opts, mode=selector.SelectSelectorMode.DROPDOWN)
            )
    return vol.Schema(schema_dict)


def get_options_hydraulics_menu_schema(has_circulators: bool, has_mixers: bool) -> vol.Schema:
    """Options menu for managing circulators, mixing valves & dew-point watchdog."""
    opts: dict[str, str] = {
        "add_circulator": "Add External Circulator",
    }
    if has_circulators:
        opts["edit_circulator"] = "Edit External Circulator"
        opts["remove_circulator"] = "Remove External Circulator"
    opts["add_mixer"] = "Add Mixing Valve"
    if has_mixers:
        opts["edit_mixer"] = "Edit Mixing Valve"
        opts["remove_mixer"] = "Remove Mixing Valve"
    opts["edit_dew_point"] = "Edit Dew-Point & Dehumidifier Watchdog"
    return vol.Schema({vol.Required("hydraulics_action"): vol.In(opts)})


def get_options_dew_point_schema(
    dehumidifier_entity: str | None = None,
    condensation_sensor: str | None = None,
) -> vol.Schema:
    """Schema to edit global dew-point watchdog entities."""
    return vol.Schema({
        _opt_entity_key(CONF_DEHUMIDIFIER_ENTITY, dehumidifier_entity): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=["humidifier", "switch", "climate"])
        ),
        _opt_entity_key(CONF_CONDENSATION_SENSOR, condensation_sensor): selector.EntitySelector(
            selector.EntitySelectorConfig(domain=BINARY_SENSOR_DOMAIN)
        ),
    })
