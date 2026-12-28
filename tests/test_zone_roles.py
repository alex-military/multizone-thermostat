"""Tests for Zone Roles (hydronic, diagnostic_only, independent) across backend, config flow, and frontend."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Ensure dummy_ha modules are used cleanly if earlier tests injected mocks
sys.meta_path[:] = [
    f for f in sys.meta_path if f.__class__.__name__ != "HomeAssistantMockFinder"
]
for _mod_name in (
    "homeassistant.components.select",
    "homeassistant.helpers.restore_state",
    "homeassistant.helpers.entity",
    "homeassistant.helpers.selector",
    "homeassistant.data_entry_flow",
):
    if _mod_name in sys.modules and isinstance(sys.modules[_mod_name], MagicMock):
        del sys.modules[_mod_name]

from custom_components.multizone_thermostat import (
    binary_sensor as bs_platform,
    button as button_platform,
    climate as climate_platform,
    number as number_platform,
    select as select_platform,
    sensor as sensor_platform,
    switch as switch_platform,
)
from custom_components.multizone_thermostat.config_flow.options_flow import MultizoneOptionsFlow
from custom_components.multizone_thermostat.config_flow.validators import validate_zone_input
from custom_components.multizone_thermostat.const import (
    CONF_BOILER_SWITCH,
    CONF_ENABLE_GAS_HEATER,
    CONF_ZONES,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_ROLE,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_TEMP_SENSOR,
    DOMAIN,
    ZONE_MODE_PRIMARY,
    ZONE_ROLE_DIAGNOSTIC,
    ZONE_ROLE_HYDRONIC,
    ZONE_ROLE_INDEPENDENT,
    get_zone_role,
    is_diagnostic_zone,
    is_independent_zone,
    make_zone_entity_id,
    zone_calls_central_plant,
)
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator
from custom_components.multizone_thermostat.demand_aggregator import (
    DEMAND_STRATEGY_MAX,
    DEMAND_STRATEGY_WEIGHTED_AVERAGE,
    DemandAggregator,
)
from custom_components.multizone_thermostat.plant_config import PlantConfig
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import evaluate_zone_anomalies
from custom_components.multizone_thermostat.plant_diagnostics.const import (
    ANOMALY_NONE,
    ANOMALY_SENSOR_TIMEOUT,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
CC_DIR = ROOT_DIR / "custom_components" / "multizone_thermostat"


def _make_coord(zones_cfg: list[dict], boiler_switch: str | None = "switch.boiler"):
    hass = MagicMock()
    hass.data = {DOMAIN: {}}
    hass.states = MagicMock()
    hass.states.get.return_value = None
    hass.states.async_all.return_value = []
    hass.async_create_task = MagicMock(
        side_effect=lambda c: c.close() if hasattr(c, "close") else MagicMock()
    )
    entry = MagicMock()
    entry.entry_id = "zone_role_test_entry"
    entry.version = 1
    entry.domain = DOMAIN
    entry.title = "Zone Role Test"
    entry.data = {
        CONF_ENABLE_GAS_HEATER: True,
        CONF_BOILER_SWITCH: boiler_switch or "",
        CONF_ZONES: zones_cfg,
    }
    entry.options = {}
    coord = MultizoneCoordinator(hass, entry)
    coord.storage = MagicMock()
    coord.storage.async_save_autotuner_states = AsyncMock()
    coord.storage.async_save_thermal_models = AsyncMock()
    hass.data[DOMAIN][entry.entry_id] = {"coordinator": coord}
    return hass, entry, coord


def test_zone_role_helpers_and_plant_config() -> None:
    """Verify zone role helper functions and PlantConfig parsing."""
    hyd = {CONF_ZONE_NAME: "Living"}
    diag = {CONF_ZONE_NAME: "Kitchen", CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC, CONF_ZONE_TEMP_SENSOR: "sensor.kitchen_t"}
    indep = {CONF_ZONE_NAME: "Bath Heater", CONF_ZONE_ROLE: ZONE_ROLE_INDEPENDENT, CONF_ZONE_SWITCHES: ["switch.bath_heater"]}

    assert get_zone_role(hyd) == ZONE_ROLE_HYDRONIC
    assert get_zone_role(diag) == ZONE_ROLE_DIAGNOSTIC
    assert get_zone_role(indep) == ZONE_ROLE_INDEPENDENT

    assert not is_diagnostic_zone(hyd)
    assert is_diagnostic_zone(diag)
    assert not is_diagnostic_zone(indep)

    assert not is_independent_zone(hyd)
    assert not is_independent_zone(diag)
    assert is_independent_zone(indep)

    assert zone_calls_central_plant(hyd) is True
    assert zone_calls_central_plant(diag) is False
    assert zone_calls_central_plant(indep) is False

    cfg = PlantConfig.from_entry(SimpleNamespace(data={CONF_ZONES: [hyd, diag, indep]}, options={}))
    assert [z.zone_role for z in cfg.zone_configs] == [
        ZONE_ROLE_HYDRONIC,
        ZONE_ROLE_DIAGNOSTIC,
        ZONE_ROLE_INDEPENDENT,
    ]


def test_validate_zone_input_by_role() -> None:
    """Verify validation rules for hydronic, diagnostic_only, and independent zones."""
    # Diagnostic Only requires temp_sensor, allows 0 actuators
    err_missing_ts = validate_zone_input(
        "Kitchen", [], [], [], zone_role=ZONE_ROLE_DIAGNOSTIC, temp_sensor=None
    )
    assert err_missing_ts == {CONF_ZONE_TEMP_SENSOR: "temp_sensor_required"}

    err_ok_diag = validate_zone_input(
        "Kitchen", [], [], [], zone_role=ZONE_ROLE_DIAGNOSTIC, temp_sensor="sensor.kitchen_t"
    )
    assert err_ok_diag == {}

    # Independent still requires at least one actuator
    err_indep_no_act = validate_zone_input(
        "Bath", [], [], [], zone_role=ZONE_ROLE_INDEPENDENT, temp_sensor="sensor.bath_t"
    )
    assert err_indep_no_act == {"base": "no_actuators_selected"}

    err_indep_ok = validate_zone_input(
        "Bath", [], ["switch.bath_heater"], [], zone_role=ZONE_ROLE_INDEPENDENT, temp_sensor="sensor.bath_t"
    )
    assert err_indep_ok == {}


@pytest.mark.asyncio
async def test_platforms_entity_filtering_for_all_three_roles() -> None:
    """Verify platform setups only create appropriate entities for hydronic, diagnostic_only, and independent."""
    zones_cfg = [
        {
            CONF_ZONE_NAME: "Living",
            CONF_ZONE_ROLE: ZONE_ROLE_HYDRONIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.living_t",
            CONF_ZONE_SWITCHES: ["switch.living_valve"],
        },
        {
            CONF_ZONE_NAME: "Kitchen",
            CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.kitchen_t",
        },
        {
            CONF_ZONE_NAME: "Bathroom",
            CONF_ZONE_ROLE: ZONE_ROLE_INDEPENDENT,
            CONF_ZONE_TEMP_SENSOR: "sensor.bath_t",
            CONF_ZONE_SWITCHES: ["switch.bath_heater"],
        },
    ]
    hass, entry, coord = _make_coord(zones_cfg)
    kitchen_cid = make_zone_entity_id("Kitchen")
    coord.zone_controller.get_thermal_model(kitchen_cid).k_loss = 0.015

    # 1. Climate: Living + Bathroom only (no Kitchen)
    climates = []
    await climate_platform.async_setup_entry(hass, entry, lambda ents, _u=False: climates.extend(ents))
    climate_zones = {c._zone_data[CONF_ZONE_NAME]: c for c in climates}
    assert set(climate_zones.keys()) == {"Living", "Bathroom"}
    assert climate_zones["Bathroom"].extra_state_attributes["zone_role"] == ZONE_ROLE_INDEPENDENT
    assert climate_zones["Living"].extra_state_attributes["zone_role"] == ZONE_ROLE_HYDRONIC

    # 2. Select: Living only (no Kitchen, no Bathroom because independent does not call central plant)
    selects = []
    await select_platform.async_setup_entry(hass, entry, lambda ents, _u=False: selects.extend(ents))
    zone_select_names = [s._zone_name for s in selects if hasattr(s, "_zone_name")]
    assert zone_select_names == ["Living"]

    # 3. Switch / Number / Button: Living + Bathroom only (no Kitchen)
    switches, numbers, buttons = [], [], []
    await switch_platform.async_setup_entry(hass, entry, lambda ents, _u=False: switches.extend(ents))
    await number_platform.async_setup_entry(hass, entry, lambda ents, _u=False: numbers.extend(ents))
    await button_platform.async_setup_entry(hass, entry, lambda ents, _u=False: buttons.extend(ents))

    def _zname(ent):
        return getattr(ent, "_zone_name", None) or getattr(ent, "_name", None)

    assert all(_zname(e) != "Kitchen" and "kitchen" not in getattr(e, "entity_id", "").lower() for e in switches)
    assert all(_zname(e) != "Kitchen" for e in numbers)
    assert all(_zname(e) != "Kitchen" for e in buttons)

    # 4. Sensor: Kitchen only gets CoolingRate, EnergyClass, RetentionTime (no DemandSensor / HeatingRate / ThermalInertia / Autotune)
    sensors = []
    await sensor_platform.async_setup_entry(hass, entry, lambda ents, _u=False: sensors.extend(ents))
    kitchen_sensors = [s for s in sensors if _zname(s) == "Kitchen"]
    kitchen_types = {type(s).__name__ for s in kitchen_sensors}
    assert kitchen_types == {
        "CoolingRateSensor",
        "MultizoneZoneEnergyClassSensor",
        "MultizoneZoneRetentionTimeSensor",
    }
    ec_sensor = next(s for s in kitchen_sensors if type(s).__name__ == "MultizoneZoneEnergyClassSensor")
    ec_attrs = ec_sensor.extra_state_attributes
    assert ec_attrs["zone_role"] == ZONE_ROLE_DIAGNOSTIC
    assert ec_attrs["zone_id"] == kitchen_cid
    assert ec_attrs["temp_sensor"] == "sensor.kitchen_t"
    assert ec_attrs["k_loss"] == 0.015

    bath_demand = next(
        s for s in sensors if type(s).__name__ == "DemandSensor" and _zname(s) == "Bathroom"
    )
    assert bath_demand.extra_state_attributes["zone_role"] == ZONE_ROLE_INDEPENDENT

    # 5. Binary sensor: Kitchen STILL gets MultizoneZoneAnomalyBinarySensor
    binaries = []
    await bs_platform.async_setup_entry(hass, entry, lambda ents, _u=False: binaries.extend(ents))
    kitchen_bs = [b for b in binaries if _zname(b) == "Kitchen" or "kitchen" in (getattr(b, "unique_id", "") or "").lower()]
    assert len(kitchen_bs) == 1
    assert type(kitchen_bs[0]).__name__ == "MultizoneZoneAnomalyBinarySensor"


def test_demand_aggregator_isolates_diagnostic_and_independent_zones() -> None:
    """Neither diagnostic_only nor independent zones contribute to central plant demand."""
    zones_cfg = [
        {CONF_ZONE_NAME: "Living", CONF_ZONE_ROLE: ZONE_ROLE_HYDRONIC},
        {CONF_ZONE_NAME: "Kitchen", CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC},
        {CONF_ZONE_NAME: "Bathroom", CONF_ZONE_ROLE: ZONE_ROLE_INDEPENDENT},
    ]
    for strategy in (DEMAND_STRATEGY_MAX, DEMAND_STRATEGY_WEIGHTED_AVERAGE):
        da = DemandAggregator(zones=zones_cfg, strategy=strategy)
        living_cid = make_zone_entity_id("Living")
        kitchen_cid = make_zone_entity_id("Kitchen")
        bath_cid = make_zone_entity_id("Bathroom")

        da.set_zone_demand(living_cid, 0.0)
        da.set_zone_demand(kitchen_cid, 100.0)
        da.set_zone_demand(bath_cid, 95.0)

        res = da.calculate()
        assert res.demand == 0.0
        assert res.peak_zone is None
        assert "Kitchen" not in res.primary_demands
        assert "Bathroom" not in res.primary_demands

        # When Living is at 40%, Weighted Average denominator must ONLY include Living (weight=1), not Kitchen/Bath!
        da.set_zone_demand(living_cid, 40.0)
        res2 = da.calculate(zones=zones_cfg)
        assert res2.demand == 40.0
        assert res2.peak_zone == "Living"


@pytest.mark.asyncio
async def test_zone_controller_diagnostic_zone_updates_thermal_observer_and_returns_zero() -> None:
    """Diagnostic zone calls update_diagnostic_zone and never instantiates a PID or emits demand."""
    zones_cfg = [
        {
            CONF_ZONE_NAME: "Kitchen",
            CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.kitchen_t",
        }
    ]
    hass, _entry, coord = _make_coord(zones_cfg)
    zc = coord.zone_controller
    cid = make_zone_entity_id("Kitchen")

    assert cid not in zc._pids

    # Feed monotonic samples every 15 min so ThermalObserver captures + confirms cooling rate
    now_mono = [1000.0]

    def _mono():
        return now_mono[0]

    model = zc.get_thermal_model(cid)
    with patch("custom_components.multizone_thermostat.thermal_model.time.monotonic", side_effect=_mono):
        for temp_str in ("21.0", "20.8", "20.6", "20.4", "20.2", "20.2"):
            hass.states.get.return_value = SimpleNamespace(
                state=temp_str, attributes={"unit_of_measurement": "°C"}
            )
            demand = await zc.async_update_zone(cid, None)
            assert demand == 0.0
            now_mono[0] += 900.0

    assert model._last_temp == 20.2
    assert model.cooling_rate > 0.0


def test_evaluate_zone_anomalies_for_diagnostic_zone() -> None:
    """Diagnostic zone anomalies check sensor availability without requiring a climate.* entity."""
    zones_cfg = [
        {
            CONF_ZONE_NAME: "Kitchen",
            CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.kitchen_t",
        }
    ]
    hass, _entry, coord = _make_coord(zones_cfg)
    cid = make_zone_entity_id("Kitchen")
    state_dict: dict = {}

    # 1. Unavailable temperature sensor triggers SENSOR_TIMEOUT
    hass.states.get.side_effect = lambda eid: (
        SimpleNamespace(state="unavailable", attributes={}) if eid == "sensor.kitchen_t" else None
    )
    atype, details = evaluate_zone_anomalies(coord, hass, cid, state_dict, boiler_on=False)
    assert atype == ANOMALY_SENSOR_TIMEOUT
    assert "sensor.kitchen_t" in details

    # 2. Healthy temperature reading returns ANOMALY_NONE
    hass.states.get.side_effect = lambda eid: (
        SimpleNamespace(
            state="21.4",
            attributes={"unit_of_measurement": "°C"},
            last_updated=datetime.now(timezone.utc),
        )
        if eid == "sensor.kitchen_t"
        else None
    )
    atype_ok, details_ok = evaluate_zone_anomalies(coord, hass, cid, state_dict, boiler_on=False)
    assert atype_ok == ANOMALY_NONE
    assert "nominal" in details_ok.lower()


@pytest.mark.asyncio
async def test_options_flow_add_diagnostic_upgrade_and_registry_cleanup() -> None:
    """Verify OptionsFlow adds diagnostic_only skipping TRV calibration, cleans up entities on downgrade, and preserves thermal models on upgrade."""
    zones_cfg = [
        {
            CONF_ZONE_NAME: "Bathroom",
            CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.bath_t",
        }
    ]
    hass, entry, coord = _make_coord(zones_cfg)
    bath_cid = make_zone_entity_id("Bathroom")
    coord.zone_controller.get_thermal_model(bath_cid).k_loss = 0.019

    # Mock entity registry cleanup on downgrade
    mock_reg = MagicMock()
    living_cid = make_zone_entity_id("Living")
    prefix = f"{DOMAIN}_{entry.entry_id}"
    uid_map = {
        ("select", f"{prefix}_zone_mode_living"): "select.living_zone_mode",
        ("switch", f"{prefix}_passive_heat_living"): "switch.living_passive_heat",
        ("number", f"{prefix}_pid_kp_living"): "number.living_pid_kp",
        ("button", f"{prefix}_reset_autotune_living"): "button.living_reset_autotune",
        ("sensor", f"{prefix}_demand_living"): "sensor.living_demand",
        ("sensor", f"{prefix}_cooling_rate_living"): "sensor.living_cooling_rate",
        ("sensor", f"{prefix}_energy_class_living"): "sensor.living_energy_class",
        ("climate", f"{prefix}_zone_living"): living_cid,
    }
    mock_reg.async_get_entity_id.side_effect = lambda d, dom, uid: uid_map.get((d, uid))

    flow = MultizoneOptionsFlow()
    flow.hass = hass
    flow.config_entry = entry

    with patch("custom_components.multizone_thermostat.config_flow.options_flow.er.async_get", return_value=mock_reg):
        flow._cleanup_zone_role_entities("Living", ZONE_ROLE_DIAGNOSTIC)

    removed_eids = {call.args[0] for call in mock_reg.async_remove.call_args_list}
    assert living_cid in removed_eids
    assert "sensor.living_demand" in removed_eids
    assert "select.living_zone_mode" in removed_eids
    assert "switch.living_passive_heat" in removed_eids
    assert "number.living_pid_kp" in removed_eids
    assert "button.living_reset_autotune" in removed_eids
    # Cooling rate & energy class MUST remain intact
    assert "sensor.living_cooling_rate" not in removed_eids
    assert "sensor.living_energy_class" not in removed_eids

    # Verify upgrade edit_zone (diagnostic_only -> hydronic) saves role & keeps thermal model
    flow._zones = list(zones_cfg)
    flow._current_zone_name = "Bathroom"
    flow._editing_zone_index = 0
    flow._save_options = MagicMock(return_value={"type": "create_entry"})
    flow.async_step_trv_calibration_edit = AsyncMock(return_value={"type": "form", "step_id": "trv_calibration_edit"})

    await flow.async_step_edit_zone(
        user_input={
            CONF_ZONE_NAME: "Bathroom",
            CONF_ZONE_ROLE: ZONE_ROLE_HYDRONIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.bath_t",
            "trv_settings": {CONF_ZONE_CLIMATES: ["climate.bath_trv"]},
            "valve_settings": {},
            "relay_settings": {},
            "safety_settings": {},
            "split_settings": {},
        }
    )
    assert flow._zones[0][CONF_ZONE_ROLE] == ZONE_ROLE_HYDRONIC
    assert flow._zones[0][CONF_ZONE_CLIMATES] == ["climate.bath_trv"]
    flow.async_step_trv_calibration_edit.assert_awaited_once()
    assert coord.zone_controller.get_thermal_model(bath_cid).k_loss == 0.019

    # Verify adding a new diagnostic_only zone completes directly without trv_calibration step
    flow._save_options.reset_mock()
    flow.async_step_trv_calibration_add = AsyncMock(return_value={"type": "form", "step_id": "trv_calibration_add"})
    await flow.async_step_add_zone(
        user_input={
            CONF_ZONE_NAME: "Kitchen",
            CONF_ZONE_ROLE: ZONE_ROLE_DIAGNOSTIC,
            CONF_ZONE_TEMP_SENSOR: "sensor.kitchen_t",
            "trv_settings": {},
            "valve_settings": {},
            "relay_settings": {},
            "safety_settings": {},
            "split_settings": {},
        }
    )
    assert any(z[CONF_ZONE_NAME] == "Kitchen" and z[CONF_ZONE_ROLE] == ZONE_ROLE_DIAGNOSTIC for z in flow._zones)
    flow.async_step_trv_calibration_add.assert_not_awaited()
    flow._save_options.assert_called_once()


def test_frontend_bundle_contains_zone_role_support() -> None:
    """Verify bundled frontend includes translations, zone_energy_card, and telemetry_card zone_role markers."""
    bundle = (CC_DIR / "www" / "multizone-thermostat-card.js").read_text(encoding="utf-8")
    src_trans = (ROOT_DIR / "frontend" / "src" / "01_translations.js").read_text(encoding="utf-8")
    for token in (
        "zone_role_diagnostic",
        "zone_role_independent",
        "diagnostic_only",
        "sizing-box",
        "pid-panel",
        "hide_style_switcher",
        "diagnosticZoneCards",
        "section_title",
    ):
        assert token in bundle, f"Missing '{token}' in built frontend bundle"

    assert src_trans.count("diag_section_diagnostic_zones:") == 6
    assert src_trans.count("diag_section_diagnostic_zones_sub:") == 6
