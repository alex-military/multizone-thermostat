"""Regression tests for Issue #28: rapid Master OFF/ON & mode toggle race conditions."""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.const import (
    CONF_MASTER_HVAC_MODE,
    CONF_ZONE_NAME,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    ZONE_MODE_BYPASS,
    ZONE_MODE_PRIMARY,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.master_controller import MasterController
from custom_components.multizone_thermostat.switch import MultizoneMasterSwitch


def _build_fixture(
    zone_names: tuple[str, ...] = ("A", "B"),
    *,
    zone_modes: dict[str, str] | None = None,
    frost_zones: set[str] | None = None,
    initial_mode: str = HVAC_MODE_HEAT,
    initial_states: dict[str, str] | None = None,
):
    cids = [make_zone_entity_id(n) for n in zone_names]
    zones = [{CONF_ZONE_NAME: n} for n in zone_names]
    states = {cid: (initial_states or {}).get(cid, HVAC_MODE_HEAT) for cid in cids}
    z_modes = {cid: (zone_modes or {}).get(cid, ZONE_MODE_PRIMARY) for cid in cids}
    frost_set = set(frost_zones or ())

    events: dict[str, tuple[asyncio.Event, asyncio.Event]] = {}
    in_flight = {"count": 0, "max": 0}
    call_log: list[tuple[str, str, str]] = []
    targets: dict[str, float] = {}

    async def _async_call(domain: str, service: str, data: dict, blocking: bool = True):
        eid = data["entity_id"]
        in_flight["count"] += 1
        in_flight["max"] = max(in_flight["max"], in_flight["count"])
        try:
            if service == "set_hvac_mode":
                mode = data["hvac_mode"]
                call_log.append(("set_hvac_mode", eid, mode))
                states[eid] = mode
                key = f"mode:{eid}:{mode}"
                if key in events:
                    started, release = events.pop(key)
                    started.set()
                    await release.wait()
            elif service == "set_temperature":
                temp = float(data["temperature"])
                call_log.append(("set_temperature", eid, str(temp)))
                targets[eid] = temp
        finally:
            in_flight["count"] -= 1

    hass = SimpleNamespace(
        states=SimpleNamespace(
            get=lambda eid: SimpleNamespace(state=states[eid], attributes={})
            if eid in states
            else None
        ),
        services=SimpleNamespace(async_call=_async_call),
        config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C")),
    )

    boiler_backend = SimpleNamespace(async_emergency_off=AsyncMock())
    hp_backend = SimpleNamespace(async_emergency_off=AsyncMock())

    coord = SimpleNamespace(
        hass=hass,
        zones=zones,
        master_hvac_mode=initial_mode,
        _master_state=True,
        _climate_entities={},
        _select_entities={},
        _master_switch=None,
        plant_orchestrator=SimpleNamespace(
            boiler_backend=boiler_backend,
            heat_pump_backend=hp_backend,
        ),
        boiler_backend=boiler_backend,
        heat_pump_backend=hp_backend,
        schedule_manager=None,
        frost_manager=SimpleNamespace(
            is_zone_in_frost_emergency=lambda cid: cid in frost_set
        ),
        zone_manager=SimpleNamespace(
            current_global_preset="comfort",
            get_zone_mode=lambda cid: z_modes.get(cid, ZONE_MODE_PRIMARY),
            get_preset_temperature=lambda _p, _cid, m: 24.0 if m == HVAC_MODE_COOL else 21.0,
        ),
        can_zone_cool=lambda _cid: True,
        resolve_zone_id=lambda eid: eid,
        get_real_entity_id=lambda cid: cid,
        async_set_persistent_data=AsyncMock(),
        async_update_all_climates=AsyncMock(),
        async_notify_pid_entities=MagicMock(),
    )
    coord.set_master_state = lambda val: setattr(coord, "_master_state", bool(val))
    coord.get_master_state = lambda: bool(coord._master_state)

    ctrl = MasterController(coord)
    coord.master_controller = ctrl
    coord.async_apply_master_on = ctrl.async_apply_master_on
    coord.async_apply_master_off = ctrl.async_apply_master_off
    coord.async_set_master_hvac_mode = ctrl.async_set_master_hvac_mode

    master_switch = MultizoneMasterSwitch(coord, "entry_1")
    master_switch.async_write_ha_state = MagicMock()
    coord._master_switch = master_switch

    def pause_on(eid: str, mode: str) -> tuple[asyncio.Event, asyncio.Event]:
        started = asyncio.Event()
        release = asyncio.Event()
        events[f"mode:{eid}:{mode}"] = (started, release)
        return started, release

    return SimpleNamespace(
        cids=cids,
        states=states,
        targets=targets,
        call_log=call_log,
        in_flight=in_flight,
        coord=coord,
        ctrl=ctrl,
        master_switch=master_switch,
        boiler_backend=boiler_backend,
        hp_backend=hp_backend,
        pause_on=pause_on,
    )


@pytest.mark.asyncio
async def test_rapid_master_off_then_on_leaves_all_zones_heat_and_skips_emergency_off():
    """Exact Issue #28 repro: OFF suspended on A, ON arrives, then A releases."""
    env = _build_fixture(("A", "B"))
    cid_a, cid_b = env.cids
    started, release = env.pause_on(cid_a, HVAC_MODE_OFF)

    off_task = asyncio.create_task(env.master_switch.async_turn_off())
    await started.wait()

    on_task = asyncio.create_task(env.master_switch.async_turn_on())
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(off_task, on_task)

    assert env.in_flight["max"] == 1
    assert env.master_switch.is_on is True
    assert env.states[cid_a] == HVAC_MODE_HEAT
    assert env.states[cid_b] == HVAC_MODE_HEAT
    env.boiler_backend.async_emergency_off.assert_not_awaited()
    env.hp_backend.async_emergency_off.assert_not_awaited()


@pytest.mark.asyncio
async def test_rapid_master_on_then_off_leaves_all_zones_off_and_stops_generators():
    """Reverse race: ON suspended on A, OFF arrives before target apply on A."""
    env = _build_fixture(
        ("A", "B"),
        initial_states={
            make_zone_entity_id("A"): HVAC_MODE_OFF,
            make_zone_entity_id("B"): HVAC_MODE_OFF,
        },
    )
    cid_a, cid_b = env.cids
    env.coord.set_master_state(False)
    started, release = env.pause_on(cid_a, HVAC_MODE_HEAT)

    on_task = asyncio.create_task(env.master_switch.async_turn_on())
    await started.wait()

    off_task = asyncio.create_task(env.master_switch.async_turn_off())
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(on_task, off_task)

    assert env.in_flight["max"] == 1
    assert env.master_switch.is_on is False
    assert cid_a not in env.targets
    assert env.states[cid_a] == HVAC_MODE_OFF
    assert env.states[cid_b] == HVAC_MODE_OFF
    env.boiler_backend.async_emergency_off.assert_awaited_once()
    env.hp_backend.async_emergency_off.assert_awaited_once()


@pytest.mark.asyncio
async def test_repeated_master_toggles_off_on_off_skips_superseded_middle_request():
    """OFF suspended on A -> ON queued -> OFF queued: middle ON is skipped completely."""
    env = _build_fixture(("A", "B"))
    cid_a, cid_b = env.cids
    started, release = env.pause_on(cid_a, HVAC_MODE_OFF)

    t1 = asyncio.create_task(env.master_switch.async_turn_off())
    await started.wait()

    t2 = asyncio.create_task(env.master_switch.async_turn_on())
    await asyncio.sleep(0)
    t3 = asyncio.create_task(env.master_switch.async_turn_off())
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(t1, t2, t3)

    assert env.in_flight["max"] == 1
    assert env.master_switch.is_on is False
    assert all(mode != HVAC_MODE_HEAT for kind, _e, mode in env.call_log if kind == "set_hvac_mode")
    assert env.states[cid_a] == HVAC_MODE_OFF
    assert env.states[cid_b] == HVAC_MODE_OFF
    env.boiler_backend.async_emergency_off.assert_awaited_once()
    env.hp_backend.async_emergency_off.assert_awaited_once()


@pytest.mark.asyncio
async def test_master_off_superseded_on_last_zone_skips_generator_emergency_off():
    """OFF finishes A, suspends on last zone B, ON arrives: emergency off must not run."""
    env = _build_fixture(("A", "B"))
    cid_a, cid_b = env.cids
    started, release = env.pause_on(cid_b, HVAC_MODE_OFF)

    off_task = asyncio.create_task(env.master_switch.async_turn_off())
    await started.wait()

    on_task = asyncio.create_task(env.master_switch.async_turn_on())
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(off_task, on_task)

    assert env.master_switch.is_on is True
    assert env.states[cid_a] == HVAC_MODE_HEAT
    assert env.states[cid_b] == HVAC_MODE_HEAT
    env.boiler_backend.async_emergency_off.assert_not_awaited()
    env.hp_backend.async_emergency_off.assert_not_awaited()


@pytest.mark.asyncio
async def test_rapid_master_off_then_on_respects_bypass_and_frost_protection():
    """OFF skips frost-emergency zone C and keeps generators alive; OFF->ON keeps bypass zone B off."""
    cid_a = make_zone_entity_id("A")
    cid_b = make_zone_entity_id("B")
    cid_c = make_zone_entity_id("C")

    # Part 1: standalone OFF with active frost emergency on C
    env_frost = _build_fixture(
        ("A", "B", "C"),
        zone_modes={cid_b: ZONE_MODE_BYPASS},
        frost_zones={cid_c},
        initial_states={cid_a: HVAC_MODE_HEAT, cid_b: HVAC_MODE_OFF, cid_c: HVAC_MODE_HEAT},
    )
    await env_frost.master_switch.async_turn_off()
    assert env_frost.states[cid_a] == HVAC_MODE_OFF
    assert env_frost.states[cid_b] == HVAC_MODE_OFF
    assert env_frost.states[cid_c] == HVAC_MODE_HEAT
    env_frost.boiler_backend.async_emergency_off.assert_not_awaited()
    env_frost.hp_backend.async_emergency_off.assert_not_awaited()

    # Part 2: rapid OFF -> ON keeps bypass zone B off and restores A & C
    env_race = _build_fixture(
        ("A", "B", "C"),
        zone_modes={cid_b: ZONE_MODE_BYPASS},
        frost_zones={cid_c},
        initial_states={cid_a: HVAC_MODE_HEAT, cid_b: HVAC_MODE_OFF, cid_c: HVAC_MODE_HEAT},
    )
    started, release = env_race.pause_on(cid_a, HVAC_MODE_OFF)
    off_task = asyncio.create_task(env_race.master_switch.async_turn_off())
    await started.wait()
    on_task = asyncio.create_task(env_race.master_switch.async_turn_on())
    await asyncio.sleep(0)
    release.set()
    await asyncio.gather(off_task, on_task)

    assert env_race.master_switch.is_on is True
    assert env_race.states[cid_a] == HVAC_MODE_HEAT
    assert env_race.states[cid_b] == HVAC_MODE_OFF
    assert env_race.states[cid_c] == HVAC_MODE_HEAT


@pytest.mark.asyncio
async def test_master_hvac_mode_change_while_off_does_not_abort_running_master_off():
    """Changing master mode to COOL while master is OFF must not cancel in-flight OFF."""
    env = _build_fixture(("A", "B"))
    cid_a, cid_b = env.cids
    started, release = env.pause_on(cid_a, HVAC_MODE_OFF)

    off_task = asyncio.create_task(env.master_switch.async_turn_off())
    await started.wait()

    mode_task = asyncio.create_task(env.ctrl.async_set_master_hvac_mode(HVAC_MODE_COOL))
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(off_task, mode_task)

    assert env.master_switch.is_on is False
    assert env.coord.master_hvac_mode == HVAC_MODE_COOL
    env.coord.async_set_persistent_data.assert_awaited_once_with(CONF_MASTER_HVAC_MODE, HVAC_MODE_COOL)
    assert env.states[cid_a] == HVAC_MODE_OFF
    assert env.states[cid_b] == HVAC_MODE_OFF
    env.boiler_backend.async_emergency_off.assert_awaited_once()
    env.hp_backend.async_emergency_off.assert_awaited_once()


@pytest.mark.asyncio
async def test_rapid_master_hvac_mode_cool_then_heat_converges_to_heat():
    """Master ON: COOL suspended on A, HEAT arrives -> converges cleanly to HEAT."""
    env = _build_fixture(("A", "B"))
    cid_a, cid_b = env.cids
    started, release = env.pause_on(cid_a, HVAC_MODE_COOL)

    cool_task = asyncio.create_task(env.ctrl.async_set_master_hvac_mode(HVAC_MODE_COOL))
    await started.wait()

    heat_task = asyncio.create_task(env.ctrl.async_set_master_hvac_mode(HVAC_MODE_HEAT))
    await asyncio.sleep(0)
    release.set()

    await asyncio.gather(cool_task, heat_task)

    assert env.in_flight["max"] == 1
    assert env.coord.master_hvac_mode == HVAC_MODE_HEAT
    assert env.states[cid_a] == HVAC_MODE_HEAT
    assert env.states[cid_b] == HVAC_MODE_HEAT
    assert env.targets[cid_a] == pytest.approx(21.0)
    assert env.targets[cid_b] == pytest.approx(21.0)
