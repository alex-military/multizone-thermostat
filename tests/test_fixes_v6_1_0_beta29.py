"""Regression & feature tests for v6.1.0-beta.29 manual OpenTherm telemetry sensor overrides."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.config_flow import MultizoneConfigFlow
from custom_components.multizone_thermostat.config_flow.options_flow import MultizoneOptionsFlow
from custom_components.multizone_thermostat.const import (
    CONF_BOILER_MODE,
    CONF_DHW_ACTIVE_SENSOR,
    CONF_ENABLE_GAS_HEATER,
    CONF_OPENTHERM_CH_SWITCH,
    CONF_OPENTHERM_ENTITY,
    CONF_OPENTHERM_FAULT_SENSOR,
    CONF_OPENTHERM_FLAME_SENSOR,
    CONF_OPENTHERM_FLOW_TEMP_SENSOR,
    CONF_OPENTHERM_MAX_TEMP,
    CONF_OPENTHERM_MIN_TEMP,
    CONF_OPENTHERM_MODULATION_SENSOR,
    CONF_OPENTHERM_PRESSURE_SENSOR,
    CONF_OPENTHERM_RETURN_TEMP_SENSOR,
    CONF_ZONES,
    MODE_OPENTHERM,
)
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator
from custom_components.multizone_thermostat.plant_config import PlantConfig
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import get_opentherm_diagnostics


def _build_ot_hass_and_reg(states_map: dict, reg_entries: list):
    hass = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states_map.get(eid))
    ent_reg = MagicMock()
    ent_reg.async_get = MagicMock(side_effect=lambda eid: next((e for e in reg_entries if e.entity_id == eid), None))
    return hass, ent_reg


def test_opentherm_manual_overrides_take_priority_over_attributes_and_discovery():
    """All 6 manual overrides must take priority over ot_entity attributes and companion discovery."""
    states_map = {
        "climate.virtual_ot": SimpleNamespace(
            state="heat",
            attributes={
                "current_temperature": 70.0,
                "return_temperature": 60.0,
                "water_pressure": 0.9,
                "modulation_level": 12.0,
                "flame_active": True,
                "fault_code": "E99",
            },
        ),
        "sensor.ot_companion_fault": SimpleNamespace(state="F01", attributes={}),
        "sensor.ot_companion_pressure": SimpleNamespace(state="0.8", attributes={}),
        "sensor.ot_companion_return_temp": SimpleNamespace(state="61.0", attributes={}),
        "sensor.ot_companion_modulation": SimpleNamespace(state="15.0", attributes={}),
        "binary_sensor.ot_companion_flame": SimpleNamespace(state="on", attributes={}),
        # Explicit manual override entities (including F->C and kPa->bar normalization)
        "sensor.manual_flow": SimpleNamespace(state="122.0", attributes={"unit_of_measurement": "°F"}),  # 50.0 C
        "sensor.manual_return": SimpleNamespace(state="104.0", attributes={"unit_of_measurement": "°F"}),  # 40.0 C
        "sensor.manual_pressure": SimpleNamespace(state="165.0", attributes={"unit_of_measurement": "kPa"}),  # 1.65 bar
        "sensor.manual_modulation": SimpleNamespace(state="48.5", attributes={}),
        "binary_sensor.manual_flame": SimpleNamespace(state="off", attributes={}),
        "binary_sensor.manual_fault": SimpleNamespace(state="off", attributes={}),
    }
    reg_entries = [
        SimpleNamespace(entity_id="climate.virtual_ot", device_id="dev_ot", config_entry_id="cfg_ot", domain="climate", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="sensor.ot_companion_fault", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="sensor.ot_companion_pressure", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class="pressure", device_class="pressure"),
        SimpleNamespace(entity_id="sensor.ot_companion_return_temp", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class="temperature", device_class="temperature"),
        SimpleNamespace(entity_id="sensor.ot_companion_modulation", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="binary_sensor.ot_companion_flame", device_id="dev_ot", config_entry_id="cfg_ot", domain="binary_sensor", original_device_class=None, device_class=None),
    ]
    hass, ent_reg = _build_ot_hass_and_reg(states_map, reg_entries)

    coord = MagicMock()
    coord.opentherm_entity = "climate.virtual_ot"
    coord.dhw_active_sensor = None
    coord.opentherm_flow_temp_sensor = "sensor.manual_flow"
    coord.opentherm_return_temp_sensor = "sensor.manual_return"
    coord.opentherm_pressure_sensor = "sensor.manual_pressure"
    coord.opentherm_modulation_sensor = "sensor.manual_modulation"
    coord.opentherm_flame_sensor = "binary_sensor.manual_flame"
    coord.opentherm_fault_sensor = "binary_sensor.manual_fault"

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag = get_opentherm_diagnostics(coord, hass)

    assert diag["enabled"] is True
    assert diag["flow_temperature"] == 50.0
    assert diag["return_temperature"] == 40.0
    assert diag["water_pressure"] == 1.65
    assert diag["modulation_level"] == 48.5
    assert diag["flame_active"] is False
    assert diag["fault_active"] is False
    assert diag["fault_code"] is None
    assert diag["condensing_optimal"] is True

    states_map["binary_sensor.manual_flame"] = SimpleNamespace(state="on", attributes={})
    states_map["binary_sensor.manual_fault"] = SimpleNamespace(state="E42", attributes={})
    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag2 = get_opentherm_diagnostics(coord, hass)

    assert diag2["flame_active"] is True
    assert diag2["fault_active"] is True
    assert diag2["fault_code"] == "E42"


def test_opentherm_partial_override_preserves_auto_discovery_for_unconfigured_metrics():
    """Partial overrides use explicit sensors while unconfigured metrics keep auto-discovery."""
    states_map = {
        "climate.virtual_ot": SimpleNamespace(
            state="heat",
            attributes={"current_temperature": 52.0},
        ),
        "sensor.ot_pressure": SimpleNamespace(state="1.5", attributes={}),
        "sensor.ot_modulation": SimpleNamespace(state="63.0", attributes={}),
        "binary_sensor.ot_flame": SimpleNamespace(state="on", attributes={}),
        "sensor.ot_noisy_fault": SimpleNamespace(state="ERR_NOISY", attributes={}),
        "sensor.manual_return": SimpleNamespace(state="44.2", attributes={}),
        "sensor.manual_fault": SimpleNamespace(state="no fault", attributes={}),
    }
    reg_entries = [
        SimpleNamespace(entity_id="climate.virtual_ot", device_id="dev_ot", config_entry_id="cfg_ot", domain="climate", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="sensor.ot_pressure", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class="pressure", device_class="pressure"),
        SimpleNamespace(entity_id="sensor.ot_modulation", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="binary_sensor.ot_flame", device_id="dev_ot", config_entry_id="cfg_ot", domain="binary_sensor", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="sensor.ot_noisy_fault", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
    ]
    hass, ent_reg = _build_ot_hass_and_reg(states_map, reg_entries)

    coord = MagicMock()
    coord.opentherm_entity = "climate.virtual_ot"
    coord.dhw_active_sensor = None
    coord.opentherm_flow_temp_sensor = None
    coord.opentherm_return_temp_sensor = "sensor.manual_return"
    coord.opentherm_pressure_sensor = None
    coord.opentherm_modulation_sensor = None
    coord.opentherm_flame_sensor = None
    coord.opentherm_fault_sensor = "sensor.manual_fault"

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag = get_opentherm_diagnostics(coord, hass)

    assert diag["flow_temperature"] == 52.0
    assert diag["return_temperature"] == 44.2
    assert diag["water_pressure"] == 1.5
    assert diag["modulation_level"] == 63.0
    assert diag["flame_active"] is True
    assert diag["fault_active"] is False
    assert diag["fault_code"] is None


def test_opentherm_all_overrides_none_keeps_auto_discovery_intact():
    """Leaving all manual overrides None keeps original auto-discovery behavior."""
    states_map = {
        "climate.std_ot": SimpleNamespace(
            state="heat",
            attributes={
                "current_temperature": 55.0,
                "return_temperature": 49.0,
                "pressure": 1.4,
                "modulation": 35.0,
                "flame": True,
                "fault_code": "E11",
            },
        ),
    }
    hass, ent_reg = _build_ot_hass_and_reg(states_map, [])
    coord = MagicMock()
    coord.opentherm_entity = "climate.std_ot"
    coord.dhw_active_sensor = None
    with patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg):
        diag = get_opentherm_diagnostics(coord, hass)

    assert diag["flow_temperature"] == 55.0
    assert diag["return_temperature"] == 49.0
    assert diag["water_pressure"] == 1.4
    assert diag["modulation_level"] == 35.0
    assert diag["flame_active"] is True
    assert diag["fault_active"] is True
    assert diag["fault_code"] == "E11"


@pytest.mark.asyncio
async def test_options_flow_opentherm_manual_sensors_roundtrip_and_clear():
    """Verify nested opentherm_sensors section saves, persists on unrelated edit, and clears when emptied."""
    flow = MultizoneOptionsFlow()
    hass = MagicMock()
    flow.hass = hass
    entry = MagicMock()
    entry.entry_id = "entry_ot_manual"
    entry.data = {
        CONF_ENABLE_GAS_HEATER: True,
        CONF_BOILER_MODE: MODE_OPENTHERM,
        CONF_OPENTHERM_ENTITY: "climate.my_ot",
        CONF_OPENTHERM_MIN_TEMP: 35.0,
        CONF_OPENTHERM_MAX_TEMP: 75.0,
        CONF_ZONES: [],
    }
    entry.options = {}
    entry.update_listeners = [MagicMock()]
    flow.config_entry = entry

    flow.async_create_entry = MagicMock(side_effect=lambda title, data: {"type": "create_entry", "data": data})
    flow.async_show_form = MagicMock(side_effect=lambda step_id, data_schema, **kwargs: {"type": "form", "step_id": step_id})

    await flow.async_step_init()

    res = await flow.async_step_boiler_opentherm({
        CONF_OPENTHERM_ENTITY: "climate.my_ot",
        CONF_OPENTHERM_MIN_TEMP: 30.0,
        CONF_OPENTHERM_MAX_TEMP: 65.0,
        CONF_OPENTHERM_CH_SWITCH: "switch.ot_ch",
        CONF_DHW_ACTIVE_SENSOR: "binary_sensor.ot_dhw",
        "opentherm_sensors": {
            CONF_OPENTHERM_FLOW_TEMP_SENSOR: "sensor.m_flow",
            CONF_OPENTHERM_RETURN_TEMP_SENSOR: "sensor.m_return",
            CONF_OPENTHERM_PRESSURE_SENSOR: "sensor.m_press",
            CONF_OPENTHERM_MODULATION_SENSOR: "sensor.m_mod",
            CONF_OPENTHERM_FLAME_SENSOR: "binary_sensor.m_flame",
            CONF_OPENTHERM_FAULT_SENSOR: "sensor.m_fault",
        },
    })
    assert res["type"] == "create_entry"
    saved = hass.config_entries.async_update_entry.call_args[1]["data"]
    assert saved[CONF_OPENTHERM_FLOW_TEMP_SENSOR] == "sensor.m_flow"
    assert saved[CONF_OPENTHERM_RETURN_TEMP_SENSOR] == "sensor.m_return"
    assert saved[CONF_OPENTHERM_PRESSURE_SENSOR] == "sensor.m_press"
    assert saved[CONF_OPENTHERM_MODULATION_SENSOR] == "sensor.m_mod"
    assert saved[CONF_OPENTHERM_FLAME_SENSOR] == "binary_sensor.m_flame"
    assert saved[CONF_OPENTHERM_FAULT_SENSOR] == "sensor.m_fault"

    entry.data = saved
    flow2 = MultizoneOptionsFlow()
    flow2.hass = hass
    flow2.config_entry = entry
    flow2.async_create_entry = MagicMock(side_effect=lambda title, data: {"type": "create_entry", "data": data})
    flow2.async_show_form = MagicMock(side_effect=lambda step_id, data_schema, **kwargs: {"type": "form", "step_id": step_id})
    await flow2.async_step_init()
    await flow2.async_step_edit_calendar({"global_calendar": "none"})
    saved2 = hass.config_entries.async_update_entry.call_args[1]["data"]
    assert saved2[CONF_OPENTHERM_FLOW_TEMP_SENSOR] == "sensor.m_flow"
    assert saved2[CONF_OPENTHERM_FAULT_SENSOR] == "sensor.m_fault"

    res3 = await flow2.async_step_boiler_opentherm({
        CONF_OPENTHERM_ENTITY: "climate.my_ot",
        CONF_OPENTHERM_MIN_TEMP: 30.0,
        CONF_OPENTHERM_MAX_TEMP: 65.0,
        "opentherm_sensors": {},
    })
    assert res3["type"] == "create_entry"
    saved3 = hass.config_entries.async_update_entry.call_args[1]["data"]
    for key in (
        CONF_OPENTHERM_FLOW_TEMP_SENSOR,
        CONF_OPENTHERM_RETURN_TEMP_SENSOR,
        CONF_OPENTHERM_PRESSURE_SENSOR,
        CONF_OPENTHERM_MODULATION_SENSOR,
        CONF_OPENTHERM_FLAME_SENSOR,
        CONF_OPENTHERM_FAULT_SENSOR,
    ):
        assert key not in saved3


@pytest.mark.asyncio
async def test_config_flow_opentherm_manual_sensors_confirm_and_plant_config():
    """Verify initial config flow saves manual OT sensors and PlantConfig + Coordinator expose them."""
    flow = MultizoneConfigFlow()
    flow.hass = MagicMock()
    flow.async_step_add_zone = AsyncMock(return_value={"type": "form", "step_id": "add_zone"})
    flow.async_create_entry = MagicMock(side_effect=lambda title, data: {"type": "create_entry", "data": data})

    flow._enable_gas = True
    flow._boiler_mode = MODE_OPENTHERM
    await flow.async_step_boiler_opentherm({
        CONF_OPENTHERM_ENTITY: "number.ot_ch_setpoint",
        CONF_OPENTHERM_MIN_TEMP: 32.0,
        CONF_OPENTHERM_MAX_TEMP: 70.0,
        CONF_DHW_ACTIVE_SENSOR: "binary_sensor.dhw",
        "opentherm_sensors": {
            CONF_OPENTHERM_FLOW_TEMP_SENSOR: "sensor.flow",
            CONF_OPENTHERM_RETURN_TEMP_SENSOR: "sensor.ret",
            CONF_OPENTHERM_PRESSURE_SENSOR: "sensor.press",
            CONF_OPENTHERM_MODULATION_SENSOR: "sensor.mod",
            CONF_OPENTHERM_FLAME_SENSOR: "binary_sensor.flame",
            CONF_OPENTHERM_FAULT_SENSOR: "sensor.fault",
        },
    })
    flow._zones = [{"name": "Living", "climate_entities": ["climate.living_trv"]}]
    confirm_res = await flow.async_step_confirm(user_input={})
    created_data = confirm_res["data"]

    assert created_data[CONF_OPENTHERM_FLOW_TEMP_SENSOR] == "sensor.flow"
    assert created_data[CONF_OPENTHERM_RETURN_TEMP_SENSOR] == "sensor.ret"
    assert created_data[CONF_OPENTHERM_PRESSURE_SENSOR] == "sensor.press"
    assert created_data[CONF_OPENTHERM_MODULATION_SENSOR] == "sensor.mod"
    assert created_data[CONF_OPENTHERM_FLAME_SENSOR] == "binary_sensor.flame"
    assert created_data[CONF_OPENTHERM_FAULT_SENSOR] == "sensor.fault"

    entry = SimpleNamespace(entry_id="test_entry", data=created_data, options={})
    cfg = PlantConfig.from_entry(entry)
    assert cfg.opentherm_flow_temp_sensor == "sensor.flow"
    assert cfg.opentherm_return_temp_sensor == "sensor.ret"
    assert cfg.opentherm_pressure_sensor == "sensor.press"
    assert cfg.opentherm_modulation_sensor == "sensor.mod"
    assert cfg.opentherm_flame_sensor == "binary_sensor.flame"
    assert cfg.opentherm_fault_sensor == "sensor.fault"

    hass = MagicMock()
    hass.data = {}
    with patch("custom_components.multizone_thermostat.storage.storage_manager.Store", return_value=MagicMock()):
        coord = MultizoneCoordinator(hass, entry)

    assert coord.opentherm_flow_temp_sensor == "sensor.flow"
    assert coord.opentherm_return_temp_sensor == "sensor.ret"
    assert coord.opentherm_pressure_sensor == "sensor.press"
    assert coord.opentherm_modulation_sensor == "sensor.mod"
    assert coord.opentherm_flame_sensor == "binary_sensor.flame"
    assert coord.opentherm_fault_sensor == "sensor.fault"
