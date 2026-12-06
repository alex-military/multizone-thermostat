"""Regression tests for Issue #25: Anti-Frost infinite event loop & log deduplication."""
from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    KEY_ANTI_FROST_ENABLED,
    KEY_FROST_PROTECTION_TEMP,
    ZONE_MODE_PRIMARY,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.listener_manager import ListenerManager
from custom_components.multizone_thermostat.safety.frost import FrostManager
from custom_components.multizone_thermostat.zone_controller import ZoneController


def _make_zone_controller(
    *,
    zone_name: str = "TP",
    frost_active: bool = False,
    is_faulty: bool = False,
) -> tuple[ZoneController, MagicMock, DemandAggregator, str]:
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=None)

    cid = make_zone_entity_id(zone_name)
    agg = DemandAggregator(hass)
    agg.register_zone(cid, mode=ZONE_MODE_PRIMARY, weight=1.0)

    coord = MagicMock()
    coord.hass = hass
    coord.zones = [{CONF_ZONE_NAME: zone_name}]
    coord.resolve_zone_id = MagicMock(side_effect=lambda x: x)
    coord.demand_aggregator = agg
    coord.zone_manager = MagicMock()
    coord.zone_manager.get_zone_mode = MagicMock(return_value=ZONE_MODE_PRIMARY)
    coord.zone_manager.is_zone_window_open = MagicMock(return_value=False)
    coord.frost_manager = MagicMock()
    coord.frost_manager.is_zone_in_frost_emergency = MagicMock(return_value=frost_active)
    coord.anti_seize_manager = MagicMock(is_running=False)
    coord.plant_diagnostics = MagicMock()
    coord.plant_diagnostics.has_critical_sensor_fault = MagicMock(return_value=is_faulty)
    coord.is_dhw_active = False
    coord.enable_heat_pump = False
    coord.is_modulating_plant = False
    coord.master_hvac_mode = HVAC_MODE_HEAT
    coord.split_manager = None
    coord.energy_manager = None
    coord.cooling_policy = None
    coord._climate_entities = {}

    zc = ZoneController(hass, coord)
    return zc, coord, agg, cid


@pytest.mark.asyncio
async def test_issue25_frost_loop_settled_and_deduplicated(caplog):
    """End-to-end Issue #25: faulty sensor + outdoor -1.2°C settles at 100%, no ping-pong, deduped warnings."""
    cid = make_zone_entity_id("TP")
    outdoor_temp = "-1.2"
    states_map: dict[str, SimpleNamespace] = {
        cid: SimpleNamespace(
            entity_id=cid,
            state=HVAC_MODE_HEAT,
            attributes={"current_temperature": None, "temperature": 10.0, "hvac_action": "idle"},
        ),
        "weather.home": SimpleNamespace(
            entity_id="weather.home",
            state="cloudy",
            attributes={"temperature": outdoor_temp, "unit_of_measurement": "°C"},
        ),
    }

    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states_map.get(eid))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    agg = DemandAggregator(hass)
    agg.register_zone(cid, mode=ZONE_MODE_PRIMARY, weight=1.0)

    coord = MagicMock()
    coord.hass = hass
    coord.zones = [{CONF_ZONE_NAME: "TP"}]
    coord._unsub_listeners = []
    coord._entity_id_aliases = {}
    coord._climate_entities = {}
    coord.weather_sensor_id = "weather.home"
    coord.resolve_zone_id = MagicMock(side_effect=lambda x: x)
    coord.get_real_entity_id = MagicMock(return_value=cid)
    coord.get_persistent_data = MagicMock(
        side_effect=lambda k, d=None: True if k == KEY_ANTI_FROST_ENABLED else (7.0 if k == KEY_FROST_PROTECTION_TEMP else d)
    )
    coord.async_set_persistent_data = AsyncMock()
    coord._async_set_hvac_mode = AsyncMock()
    coord.demand_aggregator = agg
    coord.set_zone_demand = MagicMock(side_effect=lambda z, d: agg.set_zone_demand(z, d))
    coord.zone_manager = MagicMock()
    coord.zone_manager.get_zone = MagicMock(return_value={CONF_ZONE_NAME: "TP"})
    coord.zone_manager.get_zone_mode = MagicMock(return_value=ZONE_MODE_PRIMARY)
    coord.zone_manager.is_zone_window_open = MagicMock(return_value=False)
    coord.plant_diagnostics = MagicMock()
    coord.plant_diagnostics.has_critical_sensor_fault = MagicMock(return_value=True)
    coord.anti_seize_manager = MagicMock(is_running=False)
    coord.is_dhw_active = False
    coord.enable_heat_pump = False
    coord.is_modulating_plant = False
    coord.master_hvac_mode = HVAC_MODE_HEAT
    coord.split_manager = None
    coord.energy_manager = None
    coord.cooling_policy = None

    frost_mgr = FrostManager(hass, coord)
    coord.frost_manager = frost_mgr
    zc = ZoneController(hass, coord)
    coord.zone_controller = zc

    lm = ListenerManager(coord)
    callback_count = 0

    def _on_climate_cb() -> None:
        nonlocal callback_count
        callback_count += 1

    agg.register_climate_callback(cid, _on_climate_cb)

    async def _fake_refresh() -> None:
        await frost_mgr.async_handle_frost_emergencies()

    coord.plant_orchestrator = MagicMock()
    coord.plant_orchestrator._async_update_boiler = AsyncMock(side_effect=_fake_refresh)
    coord.plant_orchestrator.async_refresh = AsyncMock(side_effect=_fake_refresh)

    with caplog.at_level(logging.WARNING, logger="custom_components.multizone_thermostat.safety.frost"):
        # 1. FrostManager triggers emergency -> demand goes 0 -> 100 (1 callback)
        assert await frost_mgr.async_handle_frost_emergencies() is True
        assert agg.get_zone_demand(cid) == 100.0
        assert callback_count == 1

        # 2. Simulate HA dispatching climate state_changed where only hvac_action changed
        old_st = states_map[cid]
        new_st = SimpleNamespace(
            entity_id=cid,
            state=HVAC_MODE_HEAT,
            attributes={"current_temperature": None, "temperature": 10.0, "hvac_action": "heating"},
        )
        states_map[cid] = new_st
        await lm.async_on_climate_state_changed(
            SimpleNamespace(data={"entity_id": cid, "old_state": old_st, "new_state": new_st})
        )
        assert agg.get_zone_demand(cid) == 100.0
        assert callback_count == 1

        # 3. Even if ZoneController.async_update_zone is invoked directly (no old_state), demand stays 100%
        await lm.async_on_climate_state_changed(
            SimpleNamespace(data={"entity_id": cid, "old_state": None, "new_state": new_st})
        )
        assert agg.get_zone_demand(cid) == 100.0
        assert callback_count == 1

        # 4. Repeated frost evaluations do not spam warnings
        await frost_mgr.async_handle_frost_emergencies()
        await frost_mgr.async_handle_frost_emergencies()

        outdoor_warns = [r for r in caplog.records if "Sensor faulty & no valves" in r.message]
        emergency_warns = [r for r in caplog.records if "Anti-Frost emergency triggered" in r.message]
        assert len(outdoor_warns) == 1
        assert len(emergency_warns) == 1

        # 5. Clear frost (outdoor warms above 2°C) then re-enter -> logs once more
        states_map["weather.home"] = SimpleNamespace(
            entity_id="weather.home",
            state="cloudy",
            attributes={"temperature": "5.0", "unit_of_measurement": "°C"},
        )
        assert await frost_mgr.async_handle_frost_emergencies() is False

        states_map["weather.home"] = SimpleNamespace(
            entity_id="weather.home",
            state="cloudy",
            attributes={"temperature": "-2.0", "unit_of_measurement": "°C"},
        )
        assert await frost_mgr.async_handle_frost_emergencies() is True

        outdoor_warns = [r for r in caplog.records if "Sensor faulty & no valves" in r.message]
        emergency_warns = [r for r in caplog.records if "Anti-Frost emergency triggered" in r.message]
        assert len(outdoor_warns) == 2
        assert len(emergency_warns) == 2


@pytest.mark.asyncio
async def test_listener_manager_climate_input_filter():
    """Ignore output-only attr diffs; process meaningful state/attr changes and missing old_state."""
    coord = MagicMock()
    coord.resolve_zone_id = MagicMock(side_effect=lambda x: x)
    coord.zone_controller = MagicMock()
    coord.zone_controller.async_update_zone = AsyncMock(return_value=42.0)
    coord.demand_aggregator = MagicMock()
    coord.plant_orchestrator = MagicMock()
    coord.plant_orchestrator.async_refresh = AsyncMock()
    coord._unsub_listeners = []
    lm = ListenerManager(coord)

    base_attrs = {
        "current_temperature": 19.5,
        "temperature": 21.0,
        "preset_mode": "comfort",
        "zone_mode": "primary",
        "hvac_action": "idle",
        "local_pwm_active": False,
    }
    old_st = SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs))

    # 1. Only hvac_action / local_pwm_active changed -> ignored
    output_only_attrs = dict(base_attrs, hvac_action="heating", local_pwm_active=True)
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=output_only_attrs),
            }
        )
    )
    coord.zone_controller.async_update_zone.assert_not_awaited()

    # 2. Target temperature changed -> processed
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs, temperature=22.0)),
            }
        )
    )
    assert coord.zone_controller.async_update_zone.await_count == 1

    # 3. current_temperature changed -> processed
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs, current_temperature=19.0)),
            }
        )
    )
    assert coord.zone_controller.async_update_zone.await_count == 2

    # 4. HVAC state changed -> processed
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_OFF, attributes=dict(base_attrs)),
            }
        )
    )
    assert coord.zone_controller.async_update_zone.await_count == 3

    # 5. preset_mode or zone_mode changed -> processed
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs, preset_mode="away")),
            }
        )
    )
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": old_st,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs, zone_mode="bypass")),
            }
        )
    )
    assert coord.zone_controller.async_update_zone.await_count == 5

    # 6. Missing old_state -> processed
    await lm.async_on_climate_state_changed(
        SimpleNamespace(
            data={
                "entity_id": "climate.z1",
                "old_state": None,
                "new_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes=dict(base_attrs)),
            }
        )
    )
    assert coord.zone_controller.async_update_zone.await_count == 6


@pytest.mark.asyncio
async def test_zone_controller_frost_emergency_priority():
    """ZoneController keeps demand at 100% during frost emergency regardless of temp/fault/off."""
    # 1. current_temp=None
    zc_frost, _, agg_f, cid = _make_zone_controller(frost_active=True, is_faulty=False)
    d = await zc_frost.async_update_zone(
        cid, SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"current_temperature": None, "temperature": 10.0})
    )
    assert d == 100.0
    assert agg_f.get_zone_demand(cid) == 100.0
    assert zc_frost._last_zone_telemetry[cid]["control_mode"] == "frost_emergency"

    zc_no, _, agg_n, cid_n = _make_zone_controller(frost_active=False, is_faulty=False)
    assert await zc_no.async_update_zone(
        cid_n, SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"current_temperature": None, "temperature": 10.0})
    ) == 0.0
    assert agg_n.get_zone_demand(cid_n) == 0.0

    # 2. is_faulty=True with numeric temp
    zc_fault_frost, _, agg_ff, cid_ff = _make_zone_controller(frost_active=True, is_faulty=True)
    assert await zc_fault_frost.async_update_zone(
        cid_ff, SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"current_temperature": 4.0, "temperature": 10.0})
    ) == 100.0
    assert agg_ff.get_zone_demand(cid_ff) == 100.0

    zc_fault_no, _, agg_fn, cid_fn = _make_zone_controller(frost_active=False, is_faulty=True)
    assert await zc_fault_no.async_update_zone(
        cid_fn, SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"current_temperature": 4.0, "temperature": 10.0})
    ) == 0.0
    assert agg_fn.get_zone_demand(cid_fn) == 0.0

    # 3. hvac_mode=off
    zc_off_frost, _, agg_of, cid_of = _make_zone_controller(frost_active=True, is_faulty=False)
    assert await zc_off_frost.async_update_zone(
        cid_of, SimpleNamespace(state=HVAC_MODE_OFF, attributes={"current_temperature": 4.0, "temperature": 10.0})
    ) == 100.0
    assert agg_of.get_zone_demand(cid_of) == 100.0
    assert zc_off_frost._last_zone_telemetry[cid_of]["control_mode"] == "frost_emergency"

    zc_off_no, _, agg_on, cid_on = _make_zone_controller(frost_active=False, is_faulty=False)
    assert await zc_off_no.async_update_zone(
        cid_on, SimpleNamespace(state=HVAC_MODE_OFF, attributes={"current_temperature": 4.0, "temperature": 10.0})
    ) == 0.0
    assert agg_on.get_zone_demand(cid_on) == 0.0
