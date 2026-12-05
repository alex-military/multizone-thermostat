"""Regression tests for Issue #23 (OpenTherm unknown state recovery) and Issue #24 (TRV sync with disabled calibration)."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_TEMPERATURE

from custom_components.multizone_thermostat.boiler.opentherm_backend import OpenThermBoilerBackend
from custom_components.multizone_thermostat.const import (
    TRV_CALIB_MODE_AUTO,
    TRV_CALIB_MODE_DISABLED,
    TRV_CONTROL_MODE_DEMAND_DRIVEN,
    TRV_CONTROL_MODE_STANDARD,
)
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager


def _make_ot_backend(hass, entity_id: str, ch_switch: str | None = None) -> OpenThermBoilerBackend:
    coord = MagicMock()
    coord.zones = []
    coord.weather_sensor_id = None
    coord.has_mixing_valve = False
    coord.is_dhw_active = False
    coord.plant_diagnostics = None
    coord.get_persistent_data.return_value = 0.0
    return OpenThermBoilerBackend(hass, coord, entity_id, 30.0, 70.0, ch_switch=ch_switch)


# ---------------------------------------------------------------------------
# Issue #23: OpenTherm Gateway 'unknown' state after restart
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_issue23_opentherm_number_unknown_with_demand_sends_setpoint_and_ch_on():
    """When OT number entity and ch_switch recover as 'unknown' after restart, active demand must write setpoint & turn on CH."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "number.ot_ch_setpoint": MagicMock(
            state="unknown",
            attributes={"min": 0.0, "max": 80.0, "unit_of_measurement": "°C"},
        ),
        "switch.ot_ch_enable": MagicMock(state="unknown", attributes={}),
    }
    hass.states.get.side_effect = lambda eid: states.get(eid)

    backend = _make_ot_backend(hass, "number.ot_ch_setpoint", ch_switch="switch.ot_ch_enable")
    await backend.async_update(60.0, "Living", False)

    calls = [(c.args[0], c.args[1], c.args[2]) for c in hass.services.async_call.call_args_list]
    assert ("number", "set_value", {"entity_id": "number.ot_ch_setpoint", "value": 54.0}) in calls
    assert ("switch", "turn_on", {"entity_id": "switch.ot_ch_enable"}) in calls


@pytest.mark.asyncio
async def test_issue23_opentherm_number_unknown_no_demand_recovers_to_off():
    """When OT number entity is 'unknown' and demand is 0, write min setpoint (no ch_switch) or turn off ch_switch."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "number.ot_ch_setpoint": MagicMock(
            state="unknown",
            attributes={"min": 0.0, "max": 80.0, "unit_of_measurement": "°C"},
        ),
    }
    hass.states.get.side_effect = lambda eid: states.get(eid)

    backend = _make_ot_backend(hass, "number.ot_ch_setpoint", ch_switch=None)
    await backend.async_update(0.0, None, False)

    hass.services.async_call.assert_called_once_with(
        "number",
        "set_value",
        {"entity_id": "number.ot_ch_setpoint", "value": 0.0},
        blocking=False,
    )


@pytest.mark.asyncio
async def test_issue23_opentherm_unavailable_still_skips_updates():
    """Fix A regression check: truly 'unavailable' OpenTherm entity must still skip service calls."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "number.ot_ch_setpoint": MagicMock(
            state="unavailable",
            attributes={"min": 0.0, "max": 80.0, "unit_of_measurement": "°C"},
        ),
        "switch.ot_ch_enable": MagicMock(state="unavailable", attributes={}),
    }
    hass.states.get.side_effect = lambda eid: states.get(eid)

    backend = _make_ot_backend(hass, "number.ot_ch_setpoint", ch_switch="switch.ot_ch_enable")
    await backend.async_update(60.0, "Living", False)
    await backend.async_emergency_off()
    hass.services.async_call.assert_not_called()


@pytest.mark.asyncio
async def test_issue23_opentherm_climate_unknown_with_demand_sets_temp_and_heat():
    """Climate-domain OpenTherm entity in 'unknown' state must receive target temp and heat mode."""
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "climate.ot_boiler": MagicMock(state="unknown", attributes={"temperature": None}),
    }
    hass.states.get.side_effect = lambda eid: states.get(eid)

    backend = _make_ot_backend(hass, "climate.ot_boiler")
    await backend.async_update(50.0, "Living", False)

    calls = [(c.args[0], c.args[1], c.args[2]) for c in hass.services.async_call.call_args_list]
    assert ("climate", "set_temperature", {"entity_id": "climate.ot_boiler", "temperature": 50.0}) in calls
    assert ("climate", "set_hvac_mode", {"entity_id": "climate.ot_boiler", "hvac_mode": "heat"}) in calls


# ---------------------------------------------------------------------------
# Issue #24: TRV disabled calibration must NOT shift setpoints in Standard mode
# ---------------------------------------------------------------------------


def _make_multi_trv_sync_mgr(
    trvs: list[str],
    *,
    calibration_mode: str,
    control_mode: str,
    calibrations: dict[str, str] | None = None,
):
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {}
    hass.states.get.side_effect = lambda eid: states.get(eid)
    coord = MagicMock()
    coord.get_persistent_data.return_value = True
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = "primary"
    coord.get_zone_demand.return_value = 60.0
    mgr = ZoneSyncManager(
        hass=hass,
        coordinator=coord,
        zone_name="GreatRoom",
        entity_id="climate.great_room",
        climates=trvs,
        switches=[],
        calibrations=calibrations or {},
        calibration_mode=calibration_mode,
        trv_control_mode=control_mode,
    )
    return mgr, hass, states


@pytest.mark.asyncio
async def test_issue24_trv_calibration_disabled_standard_mode_no_virtual_offset():
    """With calibration=DISABLED and control=STANDARD, all 9 TRVs must receive the exact master setpoint."""
    trvs = [f"climate.eve_{i}" for i in range(1, 10)]
    trv_currs = [14.0, 16.5, 16.0, 16.0, 16.0, 16.5, 16.0, 15.0, 13.5]

    mgr, hass, states = _make_multi_trv_sync_mgr(
        trvs,
        calibration_mode=TRV_CALIB_MODE_DISABLED,
        control_mode=TRV_CONTROL_MODE_STANDARD,
    )
    for trv, curr in zip(trvs, trv_currs):
        states[trv] = MagicMock(
            state=HVACMode.HEAT,
            attributes={ATTR_TEMPERATURE: 15.0, "current_temperature": curr, "min_temp": 5.0, "max_temp": 35.0},
        )

    await mgr.async_sync_trvs(
        master_hvac_mode=HVACMode.HEAT,
        master_target_temp=16.0,
        master_current_temp=16.5,
        safety_fallback_active=False,
        has_external_sensor=True,
    )

    set_calls = [
        c.args[2]
        for c in hass.services.async_call.call_args_list
        if c.args[0] == "climate" and c.args[1] == "set_temperature"
    ]
    assert len(set_calls) == 9
    assert all(call["temperature"] == pytest.approx(16.0) for call in set_calls)

    # Now raise master setpoint to 17.0 °C: all 9 TRVs must receive exact 17.0 °C
    hass.services.async_call.reset_mock()
    for trv in trvs:
        states[trv].attributes[ATTR_TEMPERATURE] = 16.0

    await mgr.async_sync_trvs(
        master_hvac_mode=HVACMode.HEAT,
        master_target_temp=17.0,
        master_current_temp=16.5,
        safety_fallback_active=False,
        has_external_sensor=True,
    )

    set_calls_17 = [
        c.args[2]
        for c in hass.services.async_call.call_args_list
        if c.args[0] == "climate" and c.args[1] == "set_temperature"
    ]
    assert len(set_calls_17) == 9
    assert all(call["temperature"] == pytest.approx(17.0) for call in set_calls_17)
    assert [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"] == []


@pytest.mark.asyncio
async def test_issue24_trv_auto_without_calib_entity_still_compensates_setpoint():
    """With calibration=AUTO and no calib entity in STANDARD mode, virtual setpoint compensation remains active."""
    mgr, hass, states = _make_multi_trv_sync_mgr(
        ["climate.trv_cold"],
        calibration_mode=TRV_CALIB_MODE_AUTO,
        control_mode=TRV_CONTROL_MODE_STANDARD,
    )
    states["climate.trv_cold"] = MagicMock(
        state=HVACMode.HEAT,
        attributes={ATTR_TEMPERATURE: 16.0, "current_temperature": 14.0, "min_temp": 5.0, "max_temp": 35.0},
    )

    await mgr.async_sync_trvs(
        master_hvac_mode=HVACMode.HEAT,
        master_target_temp=17.0,
        master_current_temp=16.5,
        safety_fallback_active=False,
        has_external_sensor=True,
    )

    set_calls = [
        c.args[2]
        for c in hass.services.async_call.call_args_list
        if c.args[0] == "climate" and c.args[1] == "set_temperature"
    ]
    assert len(set_calls) == 1
    assert set_calls[0]["temperature"] == pytest.approx(14.5)


@pytest.mark.asyncio
async def test_issue24_trv_disabled_demand_driven_still_uses_bounded_overdrive():
    """With calibration=DISABLED and control=DEMAND_DRIVEN, bounded overdrive still opens the valve cleanly."""
    mgr, hass, states = _make_multi_trv_sync_mgr(
        ["climate.eve_1"],
        calibration_mode=TRV_CALIB_MODE_DISABLED,
        control_mode=TRV_CONTROL_MODE_DEMAND_DRIVEN,
        calibrations={"climate.eve_1": "number.eve_1_offset"},
    )
    states["climate.eve_1"] = MagicMock(
        state=HVACMode.HEAT,
        attributes={ATTR_TEMPERATURE: 20.0, "current_temperature": 19.5, "min_temp": 5.0, "max_temp": 35.0},
    )
    states["number.eve_1_offset"] = MagicMock(state="0.0", attributes={"min": -2.5, "max": 2.5})

    await mgr.async_sync_trvs(
        master_hvac_mode=HVACMode.HEAT,
        master_target_temp=20.0,
        master_current_temp=19.2,
        safety_fallback_active=False,
        has_external_sensor=True,
        zone_demand=60.0,
    )

    set_calls = [
        c.args[2]
        for c in hass.services.async_call.call_args_list
        if c.args[0] == "climate" and c.args[1] == "set_temperature"
    ]
    assert len(set_calls) == 1
    assert set_calls[0]["temperature"] == pytest.approx(21.0)
    assert [c for c in hass.services.async_call.call_args_list if c.args[0] == "number"] == []
