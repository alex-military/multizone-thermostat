"""Regression tests for Issue #22 follow-up fixes (master): OpenTherm hold valve sync, multi-device discovery, UI clarity & Min Cycle OFF ceiling."""
from __future__ import annotations

import json
import pathlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.climate import HVACMode
from homeassistant.core import State

from custom_components.multizone_thermostat.boiler.opentherm_backend import OpenThermBoilerBackend
from custom_components.multizone_thermostat.const import (
    CONF_MIN_CYCLE_OFF,
    MODE_OPENTHERM,
    ZONE_MODE_PRIMARY,
)
from custom_components.multizone_thermostat.number import async_setup_entry as number_async_setup_entry
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import get_opentherm_diagnostics
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager


def _make_ot_env(*, min_cycle_on: float = 10.0, min_cycle_off: float = 50.0):
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    states: dict[str, State] = {
        "number.ot_sp": State("number.ot_sp", "0.0", {"min": 0.0, "max": 75.0}),
        "switch.zone_valve": State("switch.zone_valve", "off"),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))
    hass.services = MagicMock()

    async def _fake_call(domain, service, data, **kwargs):
        eid = data.get("entity_id")
        if domain == "switch" and eid in states:
            new_state = "on" if service == "turn_on" else "off"
            states[eid] = State(eid, new_state)
        elif domain == "number" and eid in states:
            states[eid] = State(eid, str(data.get("value", 0.0)), states[eid].attributes)

    hass.services.async_call = AsyncMock(side_effect=_fake_call)

    coord = MagicMock()
    coord.hass = hass
    coord._min_cycle_on = min_cycle_on
    coord._min_cycle_off = min_cycle_off
    coord.is_dhw_active = False
    coord.has_mixing_valve = True
    coord.zones = []
    coord.get_persistent_data = MagicMock(return_value=None)
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.plant_diagnostics = MagicMock(_current_boiler_start=None)

    backend = OpenThermBoilerBackend(
        hass,
        coord,
        "number.ot_sp",
        min_temp=50.0,
        max_temp=65.0,
        min_cycle_on=min_cycle_on,
        min_cycle_off=min_cycle_off,
    )
    coord.boiler_backend = backend

    sm = ZoneSyncManager(
        hass=hass,
        coordinator=coord,
        zone_name="Spalnia",
        entity_id="climate.multizone_thermostat_spalnia",
        climates=[],
        switches=["switch.zone_valve"],
        calibrations={},
    )
    sm._last_pwm_change = -10_000.0
    return hass, states, coord, backend, sm


@pytest.mark.asyncio
async def test_opentherm_hold_properties_and_open_valve_stays_open_during_hold_on():
    """Open zone switch stays open while OpenTherm is in HOLD_ON and closes once HOLD_ON finishes."""
    now = 10_000.0
    with (
        patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now),
        patch("custom_components.multizone_thermostat.sync_manager.time.monotonic", side_effect=lambda: now),
        patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now),
    ):
        hass, states, coord, backend, sm = _make_ot_env(min_cycle_on=10.0, min_cycle_off=50.0)

        coord.get_zone_demand.return_value = 60.0
        await backend.async_update(demand=60.0, peak_zone="Spalnia", frost_emergency=False)
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.8, target_temp=22.0)
        assert backend.is_in_hold_on is False
        assert backend.is_in_hold_off is False
        assert sm.local_pwm_state is True
        assert states["switch.zone_valve"].state == "on"

        now += 120.0
        coord.get_zone_demand.return_value = 0.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend.is_in_hold_on is True
        assert backend.is_in_hold_off is False

        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=22.1, target_temp=22.0)
        assert sm.local_pwm_state is True
        assert states["switch.zone_valve"].state == "on"

        now += 600.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend.is_in_hold_on is False
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=22.1, target_temp=22.0)
        assert sm.local_pwm_state is False
        assert states["switch.zone_valve"].state == "off"


@pytest.mark.asyncio
async def test_closed_valve_remains_closed_during_hold_on_and_hold_off_then_opens():
    """Closed valves stay closed during HOLD_ON and HOLD_OFF, and open cleanly when HOLD_OFF expires."""
    now = 20_000.0
    with (
        patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now),
        patch("custom_components.multizone_thermostat.sync_manager.time.monotonic", side_effect=lambda: now),
        patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now),
    ):
        hass, states, coord, backend, sm = _make_ot_env(min_cycle_on=10.0, min_cycle_off=50.0)

        await backend.async_update(demand=60.0, peak_zone="Other", frost_emergency=False)
        now += 60.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend.is_in_hold_on is True

        coord.get_zone_demand.return_value = 0.0
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=22.0, target_temp=22.0)
        assert sm.local_pwm_state is False
        assert states["switch.zone_valve"].state == "off"

        now += 600.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend.is_in_hold_on is False

        now += 600.0
        coord.get_zone_demand.return_value = 50.0
        await backend.async_update(demand=50.0, peak_zone="Spalnia", frost_emergency=False)
        assert backend.is_in_hold_off is True

        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.8, target_temp=22.0)
        assert sm.local_pwm_state is False
        assert states["switch.zone_valve"].state == "off"

        sm._is_safety_open_override = MagicMock(return_value=True)
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.8, target_temp=22.0)
        assert sm.local_pwm_state is True
        assert states["switch.zone_valve"].state == "on"
        sm._is_safety_open_override = MagicMock(return_value=False)

        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.8, target_temp=22.0)
        assert sm.local_pwm_state is False

        now += 3100.0
        await backend.async_update(demand=50.0, peak_zone="Spalnia", frost_emergency=False)
        assert backend.is_in_hold_off is False
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.8, target_temp=22.0)
        assert sm.local_pwm_state is True
        assert states["switch.zone_valve"].state == "on"


def test_opentherm_discovery_ignores_unrelated_other_device_pressure_allows_boiler_named_and_same_device():
    """Multi-device config_entry fallback must ignore unrelated sensors while keeping boiler-named and same-device sensors."""
    ot_id = "number.wbe2_i_opentherm_11_upravlenie_nagrevom"
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    states = {
        ot_id: State(ot_id, "0.0", {}),
        "sensor.wb_mai6_water_pressure": State(
            "sensor.wb_mai6_water_pressure", "4.3", {"device_class": "pressure", "unit_of_measurement": "bar"}
        ),
        "sensor.boiler_water_pressure": State(
            "sensor.boiler_water_pressure", "1.45", {"device_class": "pressure", "unit_of_measurement": "bar"}
        ),
        "sensor.ot_pressure_same_dev": State(
            "sensor.ot_pressure_same_dev", "1.6", {"device_class": "pressure", "unit_of_measurement": "bar"}
        ),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    ot_entry = SimpleNamespace(entity_id=ot_id, device_id="dev_ot", config_entry_id="ce_wb", domain="number")
    unrelated_entry = SimpleNamespace(
        entity_id="sensor.wb_mai6_water_pressure",
        device_id="dev_mai6",
        config_entry_id="ce_wb",
        domain="sensor",
        original_device_class="pressure",
        device_class="pressure",
    )
    boiler_named_entry = SimpleNamespace(
        entity_id="sensor.boiler_water_pressure",
        device_id="dev_ems_boiler",
        config_entry_id="ce_wb",
        domain="sensor",
        original_device_class="pressure",
        device_class="pressure",
    )
    same_dev_entry = SimpleNamespace(
        entity_id="sensor.ot_pressure_same_dev",
        device_id="dev_ot",
        config_entry_id="ce_wb",
        domain="sensor",
        original_device_class="pressure",
        device_class="pressure",
    )

    reg = MagicMock()
    reg.async_get = lambda eid: ot_entry if eid == ot_id else None
    hass.data = {"entity_registry": reg}

    coord = MagicMock()
    coord.boiler_mode = MODE_OPENTHERM
    coord.enable_gas_heater = True
    coord.opentherm_entity = ot_id
    coord.dhw_active_sensor = None

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=[]),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=[ot_entry, unrelated_entry], create=True),
    ):
        diag1 = get_opentherm_diagnostics(coord, hass)
    assert diag1["water_pressure"] is None

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=[]),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=[ot_entry, unrelated_entry, boiler_named_entry], create=True),
    ):
        diag2 = get_opentherm_diagnostics(coord, hass)
    assert diag2["water_pressure"] == pytest.approx(1.45)

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=[same_dev_entry]),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=[ot_entry, same_dev_entry, unrelated_entry], create=True),
    ):
        diag3 = get_opentherm_diagnostics(coord, hass)
    assert diag3["water_pressure"] == pytest.approx(1.6)


@pytest.mark.asyncio
async def test_min_cycle_off_ceiling_extended_to_120_and_translations_valid():
    """Verify Min Cycle OFF max is 120 min and all translation files parse with updated weather sensor labels."""
    hass = MagicMock()
    coord = MagicMock()
    coord.zones = []
    entry = SimpleNamespace(entry_id="test_entry")
    hass.data = {"multizone_thermostat": {"test_entry": {"coordinator": coord}}}
    added = []

    await number_async_setup_entry(hass, entry, added.extend)
    min_off_ent = next(e for e in added if getattr(e, "_key", None) == CONF_MIN_CYCLE_OFF)
    max_val = getattr(min_off_ent, "native_max_value", getattr(min_off_ent, "_attr_native_max_value", None))
    assert max_val == 120

    base = pathlib.Path(__file__).resolve().parent.parent / "custom_components" / "multizone_thermostat"
    for f in [base / "strings.json"] + sorted((base / "translations").glob("*.json")):
        data = json.loads(f.read_text(encoding="utf-8"))
        step_wc = data["options"]["step"]["edit_weather_comp"]
        assert step_wc["title"]
        assert "Weather Curve" in step_wc["description"]
