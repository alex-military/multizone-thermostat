"""Unit tests for Batch 2 refactoring: services, registry_cleanup, schemas_hydraulics, hydraulics_flow."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

import custom_components.multizone_thermostat as mz_init
from custom_components.multizone_thermostat import services as mz_services
from custom_components.multizone_thermostat.config_flow import (
    MultizoneConfigFlow,
    MultizoneOptionsFlow,
    schemas as cf_schemas,
    schemas_hydraulics as cf_schemas_hyd,
)
from custom_components.multizone_thermostat.config_flow.registry_cleanup import (
    cleanup_circulator_registry,
    cleanup_mixer_registry,
    cleanup_zone_registry,
    cleanup_zone_role_entities,
)
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_TYPE,
    CONF_CONDENSATION_SENSOR,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_TYPE,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    MIXER_TYPE_MECHANICAL,
    ZONE_ROLE_DIAGNOSTIC,
    ZONE_ROLE_INDEPENDENT,
    make_hydraulic_slug,
)


def test_init_reexports_services_identically() -> None:
    """Verify __init__.py re-exports every service schema and helper from services.py."""
    names = [
        "SERVICE_SAVE_SCHEDULE_PROFILE_SCHEMA",
        "SERVICE_ACTIVATE_SCHEDULE_PROFILE_SCHEMA",
        "SERVICE_DUPLICATE_SCHEDULE_PROFILE_SCHEMA",
        "SERVICE_SET_SMART_RETURN_SCHEMA",
        "SERVICE_CANCEL_SMART_RETURN_SCHEMA",
        "SERVICE_CLEAR_ZONE_OVERRIDE_SCHEMA",
        "SERVICE_SET_PRESET_TEMPERATURE_SCHEMA",
        "SERVICE_SET_MASTER_OPERATION_MODE_SCHEMA",
        "SERVICE_SET_PID_SCHEMA",
        "SERVICE_RESET_AUTOTUNE_SCHEMA",
        "_async_refresh_orchestrator",
        "_get_active_coordinators",
        "_extract_entity_ids",
        "_finite_float",
        "_async_register_services",
        "async_register_services",
    ]
    for name in names:
        assert getattr(mz_init, name) is getattr(mz_services, name), f"Mismatch for {name}"


def test_schemas_reexports_hydraulics_identically() -> None:
    """Verify config_flow/schemas.py re-exports all Phase 12 schemas from schemas_hydraulics.py."""
    names = [
        "_opt_entity_key",
        "get_hydraulics_prompt_schema",
        "get_circulator_schema",
        "get_mixer_schema",
        "get_assign_zone_hydraulics_schema",
        "get_options_hydraulics_menu_schema",
        "get_options_dew_point_schema",
    ]
    for name in names:
        assert getattr(cf_schemas, name) is getattr(cf_schemas_hyd, name), f"Mismatch for {name}"


def test_registry_cleanup_zone_and_roles() -> None:
    """Verify cleanup_zone_registry and cleanup_zone_role_entities remove expected entities and device."""
    hass = SimpleNamespace()
    removed_entities: list[str] = []
    removed_devices: list[str] = []
    removed_by_cb: list[str] = []

    ent_reg = MagicMock()
    ent_reg.async_get_entity_id.side_effect = lambda dom, _dom, uid: f"{dom}.{uid}" if (
        "zone_mode" in uid or "pid_kp" in uid or "demand" in uid
    ) else None
    ent_reg.async_remove.side_effect = lambda eid: removed_entities.append(eid)

    dev_reg = MagicMock()
    dev_reg.async_get_device.side_effect = lambda identifiers: (
        SimpleNamespace(id="dev_living") if (DOMAIN, "e1_zone_living") in identifiers else None
    )
    dev_reg.async_remove_device.side_effect = lambda did: removed_devices.append(did)

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch(
            "homeassistant.helpers.entity_registry.async_entries_for_device",
            return_value=[SimpleNamespace(entity_id="sensor.stray_living")],
        ),
        patch("homeassistant.helpers.device_registry.async_get", return_value=dev_reg),
    ):
        cleanup_zone_registry(
            hass,
            "e1",
            "Living",
            remove_entity_fn=lambda _h, eid: removed_by_cb.append(eid),
        )
        assert removed_by_cb
        assert "sensor.stray_living" in removed_entities
        assert "dev_living" in removed_devices
        assert any("zone_mode" in e for e in removed_entities)
        assert any("pid_kp" in e for e in removed_entities)

        removed_entities.clear()
        removed_by_cb.clear()
        cleanup_zone_role_entities(
            hass,
            "e1",
            "Living",
            ZONE_ROLE_INDEPENDENT,
            remove_entity_fn=lambda _h, eid: removed_by_cb.append(eid),
        )
        assert removed_by_cb == []
        assert all("zone_mode" in e for e in removed_entities)
        assert len(removed_entities) == 2

        removed_entities.clear()
        cleanup_zone_role_entities(
            hass,
            "e1",
            "Living",
            ZONE_ROLE_DIAGNOSTIC,
            remove_entity_fn=lambda _h, eid: removed_by_cb.append(eid),
        )
        assert removed_by_cb
        assert any("pid_kp" in e for e in removed_entities)
        assert any("demand" in e for e in removed_entities)


def test_registry_cleanup_circulator_and_mixer() -> None:
    """Verify cleanup_circulator_registry and cleanup_mixer_registry remove entities and devices."""
    hass = SimpleNamespace()
    removed_entities: list[str] = []
    removed_devices: list[str] = []

    ent_reg = MagicMock()
    ent_reg.async_get_entity_id.side_effect = lambda dom, _dom, uid: f"{dom}.{uid}"
    ent_reg.async_remove.side_effect = lambda eid: removed_entities.append(eid)

    safe_c = make_hydraulic_slug("pump_1")
    safe_m = make_hydraulic_slug("mix_1")
    dev_reg = MagicMock()
    dev_reg.async_get_device.side_effect = lambda identifiers: (
        SimpleNamespace(id="dev_c")
        if (DOMAIN, f"e1_circulator_{safe_c}") in identifiers
        else (SimpleNamespace(id="dev_m") if (DOMAIN, f"e1_mixer_{safe_m}") in identifiers else None)
    )
    dev_reg.async_remove_device.side_effect = lambda did: removed_devices.append(did)

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.device_registry.async_get", return_value=dev_reg),
    ):
        cleanup_circulator_registry(hass, "e1", "pump_1")
        cleanup_mixer_registry(hass, "e1", "mix_1")

    assert any("circulator_speed" in e for e in removed_entities)
    assert any("circulator_anomaly" in e for e in removed_entities)
    assert any("mixer_target_flow" in e for e in removed_entities)
    assert any("mixer_anomaly" in e for e in removed_entities)
    assert any("mixer_reset_safety" in e for e in removed_entities)
    assert "dev_c" in removed_devices
    assert "dev_m" in removed_devices


@pytest.mark.asyncio
async def test_hydraulics_config_flow_mixin_sequence() -> None:
    """Verify HydraulicsConfigFlowMixin navigates prompt -> circ -> mixer -> assign -> confirm."""
    flow = MultizoneConfigFlow()
    flow._zones = [{CONF_ZONE_NAME: "Living"}]
    flow.async_step_confirm = MagicMock(return_value={"type": "form", "step_id": "confirm"})

    async def _fake_confirm():
        return {"type": "form", "step_id": "confirm"}

    flow.async_step_confirm = _fake_confirm

    res1 = await flow.async_step_hydraulics(
        {
            "has_external_circulators": True,
            "has_mixing_valves": True,
            "dew_point_settings": {
                CONF_DEHUMIDIFIER_ENTITY: "switch.dehum",
                CONF_CONDENSATION_SENSOR: "binary_sensor.cond",
            },
        }
    )
    assert res1["step_id"] == "add_circulator"
    assert flow._dehumidifier_entity == "switch.dehum"
    assert flow._condensation_sensor == "binary_sensor.cond"

    res2 = await flow.async_step_add_circulator(
        {
            CONF_CIRCULATOR_NAME: "UFH Pump",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
            CONF_CIRCULATOR_ENTITY: "switch.ufh_pump",
            "add_another": False,
        }
    )
    assert res2["step_id"] == "add_mixer"
    assert len(flow._circulators) == 1

    res3 = await flow.async_step_add_mixer(
        {
            CONF_MIXER_NAME: "UFH Mixer",
            CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 20.0,
            CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            "add_another": False,
        }
    )
    assert res3["step_id"] == "assign_zone_hydraulics"
    assert len(flow._mixing_valves) == 1

    cid = flow._circulators[0][CONF_CIRCULATOR_ID]
    mid = flow._mixing_valves[0][CONF_MIXER_ID]
    res4 = await flow.async_step_assign_zone_hydraulics({"zone_circ_0": cid, "zone_mixer_0": mid})
    assert res4["step_id"] == "confirm"
    assert flow._zones[0][CONF_ZONE_CIRCULATOR_ID] == cid
    assert flow._zones[0][CONF_ZONE_MIXING_VALVE_ID] == mid


@pytest.mark.asyncio
async def test_hydraulics_options_flow_mixin_crud() -> None:
    """Verify HydraulicsOptionsFlowMixin handles add/edit/remove circulator, mixer & dew-point."""
    flow = MultizoneOptionsFlow()
    flow.hass = SimpleNamespace()
    flow.config_entry = SimpleNamespace(entry_id="opt1", data={}, options={})
    flow._zones = [{CONF_ZONE_NAME: "Living"}]
    flow._save_options = MagicMock(return_value={"type": "create_entry"})

    # Menu routing
    menu_res = await flow.async_step_manage_hydraulics({"hydraulics_action": "add_circulator"})
    assert menu_res["step_id"] == "add_circulator"

    # Add circulator
    add_c = await flow.async_step_add_circulator(
        {
            CONF_CIRCULATOR_NAME: "Main Pump",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
            CONF_CIRCULATOR_ENTITY: "switch.main_pump",
        }
    )
    assert add_c["type"] == "create_entry"
    cid = flow._circulators[0][CONF_CIRCULATOR_ID]
    flow._zones[0][CONF_ZONE_CIRCULATOR_ID] = cid

    # Edit circulator (select then update)
    sel_c = await flow.async_step_edit_circulator({CONF_CIRCULATOR_ID: cid})
    assert sel_c["step_id"] == "edit_circulator"
    upd_c = await flow.async_step_edit_circulator(
        {
            CONF_CIRCULATOR_NAME: "Main Pump Renamed",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
            CONF_CIRCULATOR_ENTITY: "switch.main_pump",
        }
    )
    assert upd_c["type"] == "create_entry"
    assert flow._circulators[0][CONF_CIRCULATOR_NAME] == "Main Pump Renamed"

    # Add & edit & remove mixer
    add_m = await flow.async_step_add_mixer(
        {
            CONF_MIXER_NAME: "Floor Mix",
            CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 20.0,
            CONF_MIXER_MAX_FLOW_TEMP: 40.0,
        }
    )
    assert add_m["type"] == "create_entry"
    mid = flow._mixing_valves[0][CONF_MIXER_ID]
    flow._zones[0][CONF_ZONE_MIXING_VALVE_ID] = mid

    await flow.async_step_edit_mixer({CONF_MIXER_ID: mid})
    upd_m = await flow.async_step_edit_mixer(
        {
            CONF_MIXER_NAME: "Floor Mix Updated",
            CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 22.0,
            CONF_MIXER_MAX_FLOW_TEMP: 42.0,
        }
    )
    assert upd_m["type"] == "create_entry"
    assert flow._mixing_valves[0][CONF_MIXER_NAME] == "Floor Mix Updated"

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=MagicMock(async_get_entity_id=MagicMock(return_value=None))),
        patch("homeassistant.helpers.device_registry.async_get", return_value=MagicMock(async_get_device=MagicMock(return_value=None))),
    ):
        rm_c = await flow.async_step_remove_circulator({CONF_CIRCULATOR_ID: cid})
        assert rm_c["type"] == "create_entry"
        assert flow._circulators == []
        assert CONF_ZONE_CIRCULATOR_ID not in flow._zones[0]

        rm_m = await flow.async_step_remove_mixer({CONF_MIXER_ID: mid})
        assert rm_m["type"] == "create_entry"
        assert flow._mixing_valves == []
        assert CONF_ZONE_MIXING_VALVE_ID not in flow._zones[0]

    # Edit dew-point
    dp_res = await flow.async_step_edit_dew_point(
        {
            CONF_DEHUMIDIFIER_ENTITY: "humidifier.main",
            CONF_CONDENSATION_SENSOR: "binary_sensor.dew",
        }
    )
    assert dp_res["type"] == "create_entry"
    assert flow._dehumidifier_entity == "humidifier.main"
    assert flow._condensation_sensor == "binary_sensor.dew"
