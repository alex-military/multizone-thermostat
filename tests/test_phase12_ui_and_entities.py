"""Tests for Phase 12 Milestone 3: Entities, Diagnostics, Config/Options Flow & Wiki."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.binary_sensor import (
    MultizoneCirculatorAnomalyBinarySensor,
    MultizoneMixerAnomalyBinarySensor,
    async_setup_entry as binary_sensor_async_setup_entry,
)
from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorManager,
)
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveManager,
)
from custom_components.multizone_thermostat.button import (
    MultizoneMixerResetSafetyButton,
    async_setup_entry as button_async_setup_entry,
)
from custom_components.multizone_thermostat.config_flow import MultizoneConfigFlow
from custom_components.multizone_thermostat.config_flow.options_flow import (
    MultizoneOptionsFlow,
)
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
    CONF_CIRCULATORS,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_PROFILE,
    CONF_CIRCULATOR_TYPE,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_SETPOINT_ENTITY,
    CONF_MIXER_TYPE,
    CONF_MIXING_VALVES,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    CONF_ZONE_SWITCHES,
    CONF_ZONES,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
)
from custom_components.multizone_thermostat.plant_diagnostics.engine import (
    PlantDiagnosticsEngine,
)
from custom_components.multizone_thermostat.sensor import (
    MultizoneCirculatorSpeedSensor,
    MultizoneMixerTargetFlowSensor,
    async_setup_entry as sensor_async_setup_entry,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
CC_DIR = ROOT_DIR / "custom_components" / "multizone_thermostat"


def _make_flow_hass():
    hass = MagicMock()
    hass.data = {DOMAIN: {}}
    hass.states = MagicMock()
    hass.states.async_all.return_value = []
    hass.states.get.return_value = None
    hass.config_entries = MagicMock()
    hass.config_entries.async_update_entry = MagicMock()
    hass.config_entries.async_reload = AsyncMock()
    hass.async_create_task = MagicMock(
        side_effect=lambda c: c.close() if hasattr(c, "close") else MagicMock()
    )
    return hass


def _make_coord_with_hydraulics(hass, circulators=None, mixers=None):
    zones = [{CONF_ZONE_NAME: "Living"}]
    coord = SimpleNamespace(
        hass=hass,
        master_device_id="master_dev",
        zones=zones,
        is_modulating_plant=True,
        enable_heat_pump=False,
        enable_gas_heater=True,
        boiler_mode="relay",
        get_master_state=lambda: True,
        resolve_zone_id=lambda cid: cid,
    )
    coord.circulator_manager = CirculatorManager(hass, coord, circulators or [])
    coord.mixing_valve_manager = MixingValveManager(hass, coord, mixers or [])
    coord.plant_diagnostics = PlantDiagnosticsEngine(coord)
    return coord


# ---------------------------------------------------------------------------
# 1. Entities, Localization Keys & Zero-Config Gating
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_hydraulic_entities_lifecycle_localization_and_reset_button():
    hass = MagicMock()
    hass.config = SimpleNamespace(language="en", units=SimpleNamespace(temperature_unit="°C"))
    entry = SimpleNamespace(entry_id="e1")

    circs = [
        {
            CONF_CIRCULATOR_ID: "p_ufh",
            CONF_CIRCULATOR_NAME: "UFH Pump",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_VARIABLE,
            CONF_CIRCULATOR_ENTITY: "number.ufh_pump",
            CONF_CIRCULATOR_PROFILE: "grundfos_profile_a",
        }
    ]
    mixers = [
        {
            CONF_MIXER_ID: "m_ufh",
            CONF_MIXER_NAME: "UFH Mixer",
            CONF_MIXER_TYPE: MIXER_TYPE_LOCAL_CONTROLLER,
            CONF_MIXER_SETPOINT_ENTITY: "number.ufh_sp",
        }
    ]
    coord = _make_coord_with_hydraulics(hass, circulators=circs, mixers=mixers)
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    sensors, bin_sensors, buttons = [], [], []
    await sensor_async_setup_entry(hass, entry, sensors.extend)
    await binary_sensor_async_setup_entry(hass, entry, bin_sensors.extend)
    await button_async_setup_entry(hass, entry, buttons.extend)

    speed_s = next(s for s in sensors if isinstance(s, MultizoneCirculatorSpeedSensor))
    flow_s = next(s for s in sensors if isinstance(s, MultizoneMixerTargetFlowSensor))
    circ_bs = next(b for b in bin_sensors if isinstance(b, MultizoneCirculatorAnomalyBinarySensor))
    mix_bs = next(b for b in bin_sensors if isinstance(b, MultizoneMixerAnomalyBinarySensor))
    reset_btn = next(b for b in buttons if isinstance(b, MultizoneMixerResetSafetyButton))

    # Populate runtime state
    c_st = coord.circulator_manager.get_state("p_ufh")
    c_st.speed_pct = 55.5
    c_st.delta_t_anomaly = "low_delta_t"
    m_st = coord.mixing_valve_manager.get_state("m_ufh")
    m_st.target_flow_temp = 34.5
    m_st.safety_state = "manual_lockout"
    m_st.is_anomaly = True
    m_st.trip_timestamps = [10.0, 20.0, 30.0]

    assert speed_s.native_value == 55.5
    assert flow_s.native_value == 34.5
    assert circ_bs.is_on is True
    assert mix_bs.is_on is True

    # Reset button clears manual lockout
    await reset_btn.async_press()
    assert m_st.safety_state == "normal"
    assert m_st.is_anomaly is False
    assert mix_bs.is_on is False
    assert m_st.trip_timestamps == []

    # Verify translation keys exist in strings.json and all 6 locales, no hardcoded _attr_name
    for ent, domain in (
        (speed_s, "sensor"),
        (flow_s, "sensor"),
        (circ_bs, "binary_sensor"),
        (mix_bs, "binary_sensor"),
        (reset_btn, "button"),
    ):
        assert ent._attr_has_entity_name is True
        assert getattr(ent, "_attr_name", None) is None
        tk = ent._attr_translation_key
        for p in [CC_DIR / "strings.json", *[CC_DIR / "translations" / f"{l}.json" for l in ("en", "it", "de", "fr", "es", "ru")]]:
            doc = json.loads(p.read_text(encoding="utf-8"))
            assert tk in doc["entity"][domain], f"Missing {domain}.{tk} in {p.name}"

    # Zero extra hydraulic entities when unconfigured
    empty_coord = _make_coord_with_hydraulics(hass, circulators=[], mixers=[])
    hass.data = {DOMAIN: {"e1": {"coordinator": empty_coord}}}
    s0, b0, bt0 = [], [], []
    await sensor_async_setup_entry(hass, entry, s0.extend)
    await binary_sensor_async_setup_entry(hass, entry, b0.extend)
    await button_async_setup_entry(hass, entry, bt0.extend)
    assert not any(isinstance(x, (MultizoneCirculatorSpeedSensor, MultizoneMixerTargetFlowSensor)) for x in s0)
    assert not any(isinstance(x, (MultizoneCirculatorAnomalyBinarySensor, MultizoneMixerAnomalyBinarySensor)) for x in b0)
    assert not any(isinstance(x, MultizoneMixerResetSafetyButton) for x in bt0)


# ---------------------------------------------------------------------------
# 2. PlantDiagnosticsEngine Hydraulic Anomalies
# ---------------------------------------------------------------------------


def test_plant_diagnostics_reports_circulator_and_mixer_anomalies():
    hass = MagicMock()
    coord = _make_coord_with_hydraulics(
        hass,
        circulators=[{CONF_CIRCULATOR_ID: "p1", CONF_CIRCULATOR_NAME: "Pump 1", CONF_CIRCULATOR_ENTITY: "switch.p1"}],
        mixers=[{CONF_MIXER_ID: "m1", CONF_MIXER_NAME: "Mixer 1", CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL}],
    )
    diag = coord.plant_diagnostics

    assert diag.get_plant_health_summary()["status"] == "optimal"

    # Warning on ΔT anomaly
    cst = coord.circulator_manager.get_state("p1")
    cst.delta_t_anomaly = "low_delta_t"
    cst.measured_delta_t = 0.9
    summary = diag.get_plant_health_summary()
    assert summary["status"] == "warning"
    assert any(a["type"] == "circulator_low_delta_t" for a in summary["anomalies"])

    # Warning on return fallback
    cst.delta_t_anomaly = "none"
    cst.fault = "return_sensor_fallback"
    assert any(a["type"] == "circulator_return_fallback" for a in diag.get_plant_health_summary()["anomalies"])

    # Critical on unavailable circulator
    cst.fault = "entity_unavailable"
    cst.status_reason = "FAULT - Pump entity unavailable"
    assert diag.get_plant_health_summary()["status"] == "critical"

    # Critical on mixer emergency trip
    cst.fault = "none"
    mst = coord.mixing_valve_manager.get_state("m1")
    mst.is_anomaly = True
    mst.safety_state = "emergency_trip"
    mst.status_reason = "EMERGENCY_TRIP"
    summary_m = diag.get_plant_health_summary()
    assert summary_m["status"] == "critical"
    assert any(a["type"] == "mixer_emergency_trip" for a in summary_m["anomalies"])


# ---------------------------------------------------------------------------
# 3. Config Flow Progressive Disclosure & Validation
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_config_flow_hydraulics_skip_and_full_flow():
    hass = _make_flow_hass()

    # Path A: both toggles False -> straight to confirm
    flow_skip = MultizoneConfigFlow()
    flow_skip.hass = hass
    flow_skip._zones = [{CONF_ZONE_NAME: "Living", CONF_ZONE_SWITCHES: ["switch.z1"]}]
    flow_skip.async_show_form = MagicMock(side_effect=lambda **kw: {"type": "form", **kw})
    res = await flow_skip.async_step_hydraulics(
        {"has_external_circulators": False, "has_mixing_valves": False}
    )
    assert res["step_id"] == "confirm"

    # Path B: full flow with circulator + electronic UFH mixer (ack validation!)
    flow = MultizoneConfigFlow()
    flow.hass = hass
    flow._zones = [{CONF_ZONE_NAME: "Living", CONF_ZONE_SWITCHES: ["switch.z1"]}]
    flow.async_show_form = MagicMock(side_effect=lambda **kw: {"type": "form", **kw})
    flow.async_create_entry = MagicMock(side_effect=lambda **kw: {"type": "create_entry", **kw})

    res_h = await flow.async_step_hydraulics(
        {"has_external_circulators": True, "has_mixing_valves": True}
    )
    assert res_h["step_id"] == "add_circulator"

    res_c = await flow.async_step_add_circulator(
        {
            CONF_CIRCULATOR_NAME: "UFH Pump",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
            CONF_CIRCULATOR_ENTITY: "switch.ufh_pump",
            "add_another": False,
        }
    )
    assert res_c["step_id"] == "add_mixer"

    # Missing hardware_safety_ack on electronic UFH mixer -> error
    res_m_err = await flow.async_step_add_mixer(
        {
            CONF_MIXER_NAME: "UFH Mixer",
            CONF_MIXER_TYPE: MIXER_TYPE_LOCAL_CONTROLLER,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 25.0,
            CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            CONF_MIXER_SETPOINT_ENTITY: "number.ufh_sp",
            CONF_MIXER_HARDWARE_SAFETY_ACK: False,
        }
    )
    assert res_m_err["errors"][CONF_MIXER_HARDWARE_SAFETY_ACK] == "hardware_safety_ack_required"

    # Valid submission with ack
    res_m_ok = await flow.async_step_add_mixer(
        {
            CONF_MIXER_NAME: "UFH Mixer",
            CONF_MIXER_TYPE: MIXER_TYPE_LOCAL_CONTROLLER,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 25.0,
            CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            CONF_MIXER_SETPOINT_ENTITY: "number.ufh_sp",
            CONF_MIXER_HARDWARE_SAFETY_ACK: True,
        }
    )
    assert res_m_ok["step_id"] == "assign_zone_hydraulics"

    res_assign = await flow.async_step_assign_zone_hydraulics(
        {"zone_circ_0": "ufh_pump", "zone_mixer_0": "ufh_mixer"}
    )
    assert res_assign["step_id"] == "confirm"

    created = await flow.async_step_confirm(user_input={})
    data = created["data"]
    assert data[CONF_CIRCULATORS][0][CONF_CIRCULATOR_ID] == "ufh_pump"
    assert data[CONF_MIXING_VALVES][0][CONF_MIXER_ID] == "ufh_mixer"
    assert data[CONF_ZONES][0][CONF_ZONE_CIRCULATOR_ID] == "ufh_pump"
    assert data[CONF_ZONES][0][CONF_ZONE_MIXING_VALVE_ID] == "ufh_mixer"


# ---------------------------------------------------------------------------
# 4. Options Flow Add/Edit/Remove Hydraulics & Cascade Cleanup
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_options_flow_manage_hydraulics_and_cascade_remove():
    hass = _make_flow_hass()
    opt = MultizoneOptionsFlow()
    opt.hass = hass
    entry = MagicMock()
    entry.entry_id = "e1"
    entry.data = {
        CONF_ZONES: [
            {
                CONF_ZONE_NAME: "Floor1",
                CONF_ZONE_SWITCHES: ["switch.z1"],
                CONF_ZONE_CIRCULATOR_ID: "p1",
                CONF_ZONE_MIXING_VALVE_ID: "m1",
            }
        ],
        CONF_CIRCULATORS: [
            {
                CONF_CIRCULATOR_ID: "p1",
                CONF_CIRCULATOR_NAME: "Pump 1",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
                CONF_CIRCULATOR_ENTITY: "switch.p1",
            }
        ],
        CONF_MIXING_VALVES: [
            {
                CONF_MIXER_ID: "m1",
                CONF_MIXER_NAME: "Mixer 1",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
            }
        ],
    }
    entry.options = {}
    opt.config_entry = entry
    opt.async_show_form = MagicMock(side_effect=lambda **kw: {"type": "form", **kw})
    opt.async_create_entry = MagicMock(side_effect=lambda **kw: {"type": "create_entry", **kw})

    await opt.async_step_init(None)

    # Remove circulator -> unassigns zone
    await opt.async_step_remove_circulator({CONF_CIRCULATOR_ID: "p1"})
    assert opt._circulators == []
    assert CONF_ZONE_CIRCULATOR_ID not in opt._zones[0]
    assert opt._zones[0][CONF_ZONE_MIXING_VALVE_ID] == "m1"

    # Remove mixer -> unassigns zone
    await opt.async_step_remove_mixer({CONF_MIXER_ID: "m1"})
    assert opt._mixing_valves == []
    assert CONF_ZONE_MIXING_VALVE_ID not in opt._zones[0]

    # Add new circulator and mixer via manage_hydraulics
    await opt.async_step_add_circulator(
        {
            CONF_CIRCULATOR_NAME: "Pump 2",
            CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
            CONF_CIRCULATOR_ENTITY: "switch.p2",
        }
    )
    assert len(opt._circulators) == 1
    assert opt._circulators[0][CONF_CIRCULATOR_ID] == "pump_2"

    # Zone edit schema exposes circulator dropdown only when configured
    res_edit_form = await opt.async_step_edit_zone({"zone_name": "Floor1"})
    schema_keys = {getattr(k, "schema", k) for k in res_edit_form["data_schema"].schema}
    assert CONF_ZONE_CIRCULATOR_ID in schema_keys
    assert CONF_ZONE_MIXING_VALVE_ID not in schema_keys


# ---------------------------------------------------------------------------
# 5. Wiki Documentation & ESPHome Templates (EN + IT)
# ---------------------------------------------------------------------------


def test_wiki_esphome_templates_present_in_en_and_it():
    for rel in ("docs/wiki/hydraulics_mixers.md", "docs/wiki/it/hydraulics_mixers.md"):
        content = (ROOT_DIR / rel).read_text(encoding="utf-8")
        assert "grundfos_profile_a" in content
        assert "watchdog_timeout_ms" in content
        assert "local_trip_temp" in content
        assert "0-10V" in content or "0–10V" in content
        assert "3-point" in content.lower() or "3-punti" in content.lower()
        assert "ESBE ARA600" in content
