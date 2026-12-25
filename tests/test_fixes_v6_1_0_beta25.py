"""Regression tests for v6.1.0-beta.25 fixes."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_TEMPERATURE

from custom_components.multizone_thermostat.climate import MultizoneVirtualThermostat
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CALIBRATIONS,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_TRV_CALIBRATION_MODE,
    DOMAIN,
    TRV_CALIB_MODE_AUTO,
    TRV_CALIB_MODE_DISABLED,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import get_opentherm_diagnostics
from custom_components.multizone_thermostat.plant_diagnostics.efficiency import (
    get_zone_energy_class,
    get_zone_radiator_sizing,
    get_zone_thermal_retention_hours,
)
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.thermal_model import ThermalObserver
from custom_components.multizone_thermostat.zone_controller import ZoneController


def _make_zone_controller_coord(zone_name: str = "Camera Soppalco"):
    hass = MagicMock()
    demands = {}
    coord = MagicMock()
    coord.zones = [{"name": zone_name}]
    coord.demand_aggregator = MagicMock()
    coord.demand_aggregator.get_zone_demand = MagicMock(side_effect=lambda cid: demands.get(cid, 0.0))
    coord.demand_aggregator.set_zone_demand = MagicMock(side_effect=lambda cid, d: demands.update({cid: d}))
    coord.get_zone_demand = coord.demand_aggregator.get_zone_demand
    coord.get_zone_mode = MagicMock(return_value="primary")
    coord.plant_diagnostics = MagicMock()
    coord.plant_diagnostics.has_critical_sensor_fault = MagicMock(return_value=False)
    coord.weather_sensor_id = None
    coord.is_dhw_active = False
    coord.enable_heat_pump = False
    coord.heat_pump_cooling = False
    coord.is_modulating_plant = False
    coord.split_manager = None
    return hass, coord, ZoneController(hass, coord), make_zone_entity_id(zone_name)


@pytest.mark.asyncio
async def test_hysteresis_learning_turns_off_at_target_without_overshoot():
    """Hysteresis must cut demand to 0% at target regardless of thermal_inertia."""
    for inertia in (0.0, 0.073, 0.342):
        _hass, _coord, zc, cid = _make_zone_controller_coord("Camera Soppalco")
        zc.get_thermal_model(cid).thermal_inertia = inertia

        d_on = await zc.async_update_zone(
            cid, SimpleNamespace(state="heat", attributes={"current_temperature": 20.1, "temperature": 20.5})
        )
        assert d_on == 100.0

        # Still inside [20.2, 20.5) -> keeps heating
        d_hold = await zc.async_update_zone(
            cid, SimpleNamespace(state="heat", attributes={"current_temperature": 20.4, "temperature": 20.5})
        )
        assert d_hold == 100.0

        # At exact target (20.5) and above (20.7): must turn OFF (0.0), never +0.3C above target
        d_target = await zc.async_update_zone(
            cid, SimpleNamespace(state="heat", attributes={"current_temperature": 20.5, "temperature": 20.5})
        )
        assert d_target == 0.0

        # Turn back ON at target - 0.3 (20.2)
        d_reheat = await zc.async_update_zone(
            cid, SimpleNamespace(state="heat", attributes={"current_temperature": 20.2, "temperature": 20.5})
        )
        assert d_reheat == 100.0

        d_above = await zc.async_update_zone(
            cid, SimpleNamespace(state="heat", attributes={"current_temperature": 20.7, "temperature": 20.5})
        )
        assert d_above == 0.0


@pytest.mark.asyncio
async def test_cooling_hysteresis_learning_turns_off_at_target():
    """Cooling hysteresis must cut demand to 0% when target is reached."""
    _hass, coord, zc, cid = _make_zone_controller_coord("Living")
    coord.enable_heat_pump = True
    coord.heat_pump_cooling = True
    zc._autotuners_cool[cid].state = "cooling"

    d_on = await zc.async_update_zone(
        cid, SimpleNamespace(state="cool", attributes={"current_temperature": 24.4, "temperature": 24.0})
    )
    assert d_on == 100.0

    d_off = await zc.async_update_zone(
        cid, SimpleNamespace(state="cool", attributes={"current_temperature": 24.0, "temperature": 24.0})
    )
    assert d_off == 0.0


@pytest.mark.asyncio
async def test_trv_offset_syncs_on_trv_thermal_drift_and_heartbeat():
    """TRV thermal drift triggers offset calibration via both TRV event and periodic heartbeat."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "climate.termosifone_studio": SimpleNamespace(
            state=HVACMode.HEAT,
            attributes={
                ATTR_TEMPERATURE: 19.5,
                "current_temperature": 21.5,
                "min_temp": 5.0,
                "max_temp": 35.0,
            },
        ),
        "number.termosifone_studio_local_temperature_calibration": SimpleNamespace(
            state="-0.4",
            attributes={"min": -9.5, "max": 9.5, "step": 0.5},
        ),
    }
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    coord = MagicMock()
    coord.boiler_switch = "switch.caldaia"
    coord.get_zone_mode.return_value = "secondary"
    coord.demand_aggregator.get_zone_weight.return_value = 1.0
    coord.zone_manager.is_passive_heat_allowed.return_value = True
    coord.plant_diagnostics = None
    coord.schedule_manager = None
    coord.calendar_manager = None
    coord.master_hvac_mode = "heat"
    coord.master_device_id = "master_dev"
    coord.get_persistent_data = MagicMock(return_value=True)
    hass.data = {DOMAIN: {"entry_1": {"coordinator": coord}}}

    zone_data = {
        CONF_ZONE_NAME: "Camera Soppalco 2",
        CONF_ZONE_CLIMATES: ["climate.termosifone_studio"],
        CONF_ZONE_TEMP_SENSOR: "sensor.sensore_camera_soppalco_2_temperature",
        CONF_ZONE_CALIBRATIONS: {
            "climate.termosifone_studio": "number.termosifone_studio_local_temperature_calibration"
        },
        CONF_ZONE_TRV_CALIBRATION_MODE: TRV_CALIB_MODE_AUTO,
    }

    entity = MultizoneVirtualThermostat(hass=hass, entry_id="entry_1", zone_data=zone_data)
    entity._hvac_mode = HVACMode.HEAT
    entity._target_temperature = 19.5
    entity._current_temperature = 18.8
    entity._safety_fallback_active = False

    clock = {"now": 1000.0}
    with patch("custom_components.multizone_thermostat.sync_manager.time.monotonic", side_effect=lambda: clock["now"]):
        # 1. TRV drifts up to 21.5C while external sensor stays frozen at 18.8C -> triggers offset write (-3.1C)
        old_st = SimpleNamespace(
            state=HVACMode.HEAT,
            attributes={ATTR_TEMPERATURE: 19.5, "current_temperature": 21.0},
        )
        new_st = states["climate.termosifone_studio"]
        event = SimpleNamespace(
            data={"entity_id": "climate.termosifone_studio", "old_state": old_st, "new_state": new_st},
            context=None,
        )
        await entity._async_on_trv_changed(event)
        num_calls = [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"]
        assert len(num_calls) == 1
        assert num_calls[0].args[2]["value"] == pytest.approx(-3.1)

        # 2. Periodic heartbeat handles offset mode after cooldown expires
        hass.services.async_call.reset_mock()
        states["number.termosifone_studio_local_temperature_calibration"] = SimpleNamespace(
            state="-3.1",
            attributes={"min": -9.5, "max": 9.5, "step": 0.5},
        )
        states["climate.termosifone_studio"].attributes["current_temperature"] = 20.5  # drifted after partial settle
        clock["now"] = 1400.0  # > 300s settle and 180s cooldown
        await entity._sync_manager.async_external_temp_heartbeat(
            master_current_temp=18.8,
            safety_fallback_active=False,
            has_external_sensor=True,
        )
        num_calls = [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"]
        assert len(num_calls) == 1
        assert num_calls[0].args[2]["value"] == pytest.approx(-4.8)

        # 3. Skips offset sync when TRV is OFF or calibration mode is DISABLED
        hass.services.async_call.reset_mock()
        states["climate.termosifone_studio"] = SimpleNamespace(
            state=HVACMode.OFF,
            attributes={ATTR_TEMPERATURE: 19.5, "current_temperature": 22.0},
        )
        clock["now"] = 2000.0
        await entity._sync_manager.async_sync_trv_offset_on_drift(
            "climate.termosifone_studio", 18.8, False, True
        )
        assert [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"] == []

        mgr_disabled = ZoneSyncManager(
            hass=hass,
            coordinator=coord,
            zone_name="Test",
            entity_id="climate.test",
            climates=["climate.termosifone_studio"],
            switches=[],
            calibrations=zone_data[CONF_ZONE_CALIBRATIONS],
            calibration_mode=TRV_CALIB_MODE_DISABLED,
        )
        states["climate.termosifone_studio"] = new_st
        await mgr_disabled.async_sync_trv_offset_on_drift(
            "climate.termosifone_studio", 18.8, False, True
        )
        assert [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"] == []


def test_opentherm_companion_sensors_discovered_when_dhw_sensor_configured():
    """Configured dhw_active_sensor must not disable OpenTherm companion sensor discovery."""
    hass = MagicMock()
    states_map = {
        "climate.boiler_thermostat": SimpleNamespace(state="heat", attributes={"current_temperature": 42.0}),
        "binary_sensor.custom_dhw": SimpleNamespace(state="off", attributes={}),
        "binary_sensor.boiler_dhw_charging": SimpleNamespace(state="on", attributes={}),
        "sensor.boiler_water_pressure": SimpleNamespace(state="1.65", attributes={"unit_of_measurement": "bar"}),
        "sensor.boiler_return_temperature": SimpleNamespace(state="36.4", attributes={"unit_of_measurement": "°C"}),
        "sensor.boiler_modulation": SimpleNamespace(state="44.0", attributes={}),
        "binary_sensor.boiler_flame": SimpleNamespace(state="on", attributes={}),
        "sensor.boiler_fault_code": SimpleNamespace(state="E12", attributes={}),
    }
    hass.states.get = MagicMock(side_effect=lambda eid: states_map.get(eid))

    def _entry(eid, dom, dev_cls=None):
        return SimpleNamespace(
            entity_id=eid,
            device_id="dev_boiler",
            config_entry_id="ot_cfg",
            domain=dom,
            original_device_class=dev_cls,
            device_class=dev_cls,
        )

    reg_entries = [
        _entry("climate.boiler_thermostat", "climate"),
        _entry("sensor.boiler_water_pressure", "sensor", "pressure"),
        _entry("sensor.boiler_return_temperature", "sensor", "temperature"),
        _entry("sensor.boiler_modulation", "sensor"),
        _entry("binary_sensor.boiler_flame", "binary_sensor"),
        _entry("sensor.boiler_fault_code", "sensor"),
        _entry("binary_sensor.boiler_dhw_charging", "binary_sensor"),
    ]
    ent_reg = MagicMock()
    ent_reg.async_get = MagicMock(side_effect=lambda eid: reg_entries[0] if eid == "climate.boiler_thermostat" else None)

    coord = MagicMock()
    coord.opentherm_entity = "climate.boiler_thermostat"
    coord.dhw_active_sensor = "binary_sensor.custom_dhw"

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag = get_opentherm_diagnostics(coord, hass)

    assert diag["enabled"] is True
    assert diag["water_pressure"] == pytest.approx(1.65)
    assert diag["return_temperature"] == pytest.approx(36.4)
    assert diag["modulation_level"] == pytest.approx(44.0)
    assert diag["flame_active"] is True
    assert diag["fault_active"] is True
    assert diag["fault_code"] == "E12"
    # Auto-discovered binary_sensor.boiler_dhw_charging=on must NOT override explicit binary_sensor.custom_dhw=off
    assert diag["dhw_active"] is False

    states_map["binary_sensor.custom_dhw"] = SimpleNamespace(state="on", attributes={})
    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag_on = get_opentherm_diagnostics(coord, hass)
    assert diag_on["dhw_active"] is True
    assert diag_on["water_pressure"] == pytest.approx(1.65)
    assert diag_on["modulation_level"] == pytest.approx(44.0)


def test_underfloor_slow_cooling_learning_and_efficiency_thresholds():
    """High-insulation / underfloor zones must leave 'Learning...' on slow cooling rates."""
    t = [1000.0]
    with patch("time.monotonic", side_effect=lambda: t[0]):
        obs = ThermalObserver("climate.living_ufh")
        obs.update(20.00, is_heating=False, outdoor_temp=10.0)
        # 100 minutes (6000s) slow linear cooling of 0.16C => 0.096 C/h
        for step in range(1, 11):
            t[0] += 600.0
            obs.update(20.00 - step * 0.016, is_heating=False, outdoor_temp=10.0)
        # Rebound confirmation window (10+ min without warming rebound)
        t[0] += 650.0
        obs.update(19.83, is_heating=False, outdoor_temp=10.0)

        assert obs.cooling_rate >= 0.05
        assert obs.cooling_rate == pytest.approx(0.096, rel=0.1)

        # Short noisy 0.16C drop in only 20 min must NOT be committed
        obs_fast = ThermalObserver("climate.living_ufh_short")
        obs_fast.update(20.00, is_heating=False, outdoor_temp=10.0)
        for step in range(1, 5):
            t[0] += 300.0
            obs_fast.update(20.00 - step * 0.04, is_heating=False, outdoor_temp=10.0)
        t[0] += 650.0
        obs_fast.update(19.84, is_heating=False, outdoor_temp=10.0)
        assert obs_fast.cooling_rate == 0.0

    # Efficiency thresholds accept slow UFH rates (h_rate=0.08, c_rate=0.03, delta_t=5.5C)
    thermal = SimpleNamespace(heating_rate=0.08, cooling_rate=0.03, k_loss=0.0)
    coord = MagicMock()
    coord.zones = [{"name": "UFH"}]
    coord._climate_entities = {}
    coord.master_hvac_mode = "heat"
    coord.weather_sensor_id = "sensor.outdoor"
    coord.zone_controller.get_thermal_model = MagicMock(return_value=thermal)

    hass = MagicMock()
    hass.states.get = MagicMock(
        side_effect=lambda eid: (
            SimpleNamespace(state="heat", attributes={"current_temperature": 20.5})
            if eid == "climate.multizone_thermostat_ufh"
            else SimpleNamespace(state="15.0", attributes={})
        )
    )

    assert get_zone_radiator_sizing(coord, "climate.multizone_thermostat_ufh") == "Optimal"
    assert get_zone_thermal_retention_hours(coord, "climate.multizone_thermostat_ufh") == 33.3
    assert get_zone_energy_class(coord, hass, "climate.multizone_thermostat_ufh") == "A4"
