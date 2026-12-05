"""Regression tests for relay boiler / local valve PWM sync, overshoot fast-close, and hvac_action consistency."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.climate import HVACAction, HVACMode
from homeassistant.core import State

from custom_components.multizone_thermostat.boiler.relay_backend import RelayBoilerBackend
from custom_components.multizone_thermostat.climate import MultizoneVirtualThermostat
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_NAME,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_TEMP_SENSOR,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    ZONE_MODE_PRIMARY,
    ZONE_ROLE_HYDRONIC,
    ZONE_ROLE_INDEPENDENT,
)
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.zone_controller import ZoneController


def _make_sync_env(
    *,
    min_cycle_on: float = 5.0,
    min_cycle_off: float = 5.0,
    emitter_type: str = "radiator",
    zone_role: str = ZONE_ROLE_HYDRONIC,
    is_modulating: bool = False,
    with_relay_backend: bool = True,
    initial_time: float = 0.0,
):
    hass = MagicMock()
    switch_states: dict[str, State] = {
        "switch.boiler": State("switch.boiler", "off"),
        "switch.zone_valve": State("switch.zone_valve", "off"),
    }
    hass.states = MagicMock()
    hass.states.get.side_effect = lambda eid: switch_states.get(eid)
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord._min_cycle_on = min_cycle_on
    coord._min_cycle_off = min_cycle_off
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.get_persistent_data.return_value = None
    coord.enable_heat_pump = False
    coord.heat_pump_cooling = False
    coord.is_dhw_active = False
    coord.plant_diagnostics = None
    coord.demand_aggregator = SimpleNamespace(
        _zone_roles={"climate.multizone_thermostat_salone": zone_role}
    )

    if with_relay_backend:
        with patch("time.monotonic", return_value=initial_time):
            backend = RelayBoilerBackend(
                hass, coord, "switch.boiler", min_cycle_on, min_cycle_off, 0.0
            )
            backend.is_modulating = is_modulating
        coord.boiler_backend = backend
    else:
        backend = None
        coord.boiler_backend = None

    with patch("time.monotonic", return_value=initial_time):
        sm = ZoneSyncManager(
            hass=hass,
            coordinator=coord,
            zone_name="Salone",
            entity_id="climate.multizone_thermostat_salone",
            climates=[],
            switches=["switch.zone_valve"],
            calibrations={},
            emitter_type=emitter_type,
        )

    return hass, switch_states, coord, backend, sm


def _make_climate_entity(
    *,
    switches: list[str] | None = None,
    climates: list[str] | None = None,
    valves: list[str] | None = None,
    min_cycle_on: float = 5.0,
    min_cycle_off: float = 5.0,
) -> tuple[MultizoneVirtualThermostat, MagicMock]:
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get.return_value = None
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord._min_cycle_on = min_cycle_on
    coord._min_cycle_off = min_cycle_off
    coord.enable_gas_heater = True
    coord.enable_heat_pump = False
    coord.master_hvac_mode = "heat"
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.get_zone_demand.return_value = 0.0
    coord.get_persistent_data.return_value = None
    coord.can_zone_cool.return_value = False
    coord.split_manager = None
    coord.calendar_manager = None
    coord.schedule_manager = None
    coord.plant_diagnostics = None
    coord.zone_controller = None
    coord.demand_aggregator.get_zone_weight.return_value = 1.0
    coord.zone_manager.is_passive_heat_allowed.return_value = True
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    zone_cfg = {
        CONF_ZONE_NAME: "Salone",
        CONF_ZONE_TEMP_SENSOR: "sensor.t_salone",
        CONF_ZONE_SWITCHES: switches if switches is not None else [],
        "climates": climates if climates is not None else [],
        "valves": valves if valves is not None else [],
    }
    ent = MultizoneVirtualThermostat(hass, "e1", zone_cfg)
    ent._hvac_mode = HVACMode.HEAT
    ent._target_temperature = 21.0
    ent._current_temperature = 20.0
    return ent, coord


def test_local_pwm_initialized_phase_locked():
    """ZoneSyncManager must initialize _local_pwm with phase_locked=True."""
    _, _, _, _, sm = _make_sync_env(with_relay_backend=False)
    assert sm._local_pwm.phase_locked is True


@pytest.mark.asyncio
async def test_relay_peak_zone_stays_open_no_double_pwm():
    """Peak zone under a relay boiler must stay OPEN across boiler ON/OFF phases without double chopping."""
    t_now = [10000.0]
    _, switch_states, coord, backend, sm = _make_sync_env(
        min_cycle_on=5.0, min_cycle_off=5.0, initial_time=t_now[0]
    )
    zone_demand = [80.0]
    coord.get_zone_demand.side_effect = lambda _cid: zone_demand[0]

    # Step across a full 30-minute window (covering 20-min adaptive boiler PWM ON and OFF phases)
    for step in range(0, 1800, 30):
        t_now[0] = 10000.0 + step
        with patch("time.monotonic", return_value=t_now[0]):
            await backend.async_update(zone_demand[0], "Salone", False)
            switch_states["switch.boiler"] = State(
                "switch.boiler", "on" if backend._boiler_pwm.current_state else "off"
            )
            await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.3, target_temp=21.0)
            switch_states["switch.zone_valve"] = State(
                "switch.zone_valve", "on" if sm._local_pwm_state else "off"
            )

        assert sm._local_pwm.pwm_interval == 1200.0
        assert sm._local_pwm_state is True

    # Trickle demand (1.0%) is below min_effective_demand (~2.6%) and must NOT trigger peak bypass
    t_now[0] = 12000.0
    zone_demand[0] = 1.0
    backend._last_demand = 1.0
    with patch("time.monotonic", return_value=t_now[0]):
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.0, target_temp=21.0)
    assert sm._local_pwm_state is False


@pytest.mark.asyncio
async def test_relay_sub_peak_zone_defers_during_boiler_off_and_aligns_on_boiler_on():
    """Sub-peak switch zone defers opening while boiler is OFF, then aligns to boiler ON window."""
    # Choose grid-aligned 1200s epoch: cycle_start = 12000.0
    # At 80% boiler demand on 1200s cycle with min_off=300s:
    # Proportional dilatation stretches ON=1200s [12000..13200), OFF=300s [13200..13500)
    _, switch_states, coord, backend, sm = _make_sync_env(
        min_cycle_on=5.0, min_cycle_off=5.0, initial_time=12000.0
    )
    coord.get_zone_demand.return_value = 30.0

    # Force boiler into its OFF phase at t=13250 (80% demand, cycle started at 12000)
    with patch("time.monotonic", return_value=12000.0):
        await backend.async_update(80.0, "Salone", False)
    with patch("time.monotonic", return_value=13250.0):
        await backend.async_update(80.0, "Salone", False)
    assert backend._boiler_pwm.current_state is False
    switch_states["switch.boiler"] = State("switch.boiler", "off")

    # Sub-peak zone (30% < 80%) must defer opening while boiler is in OFF pause
    with patch("time.monotonic", return_value=13250.0):
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=19.8, target_temp=21.0)
    assert sm._local_pwm_state is False

    # New boiler cycle starts at t=13500.0 -> boiler turns ON, sub-peak zone opens aligned to boiler cycle_start_time
    with patch("time.monotonic", return_value=13500.0):
        await backend.async_update(80.0, "Salone", False)
        assert backend._boiler_pwm.current_state is True
        switch_states["switch.boiler"] = State("switch.boiler", "on")
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=19.8, target_temp=21.0)
    assert sm._local_pwm_state is True
    assert sm._local_pwm.cycle_start_time == backend._boiler_pwm.cycle_start_time

    # At 30% on 1200s cycle -> 360s ON (closes at 13860s, cleanly inside boiler's ON window)
    with patch("time.monotonic", return_value=13870.0):
        await backend.async_update(80.0, "Salone", False)
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.0, target_temp=21.0)
    assert sm._local_pwm_state is False


@pytest.mark.asyncio
async def test_overshoot_fast_close_bypasses_boiler_min_cycle_on_when_safe():
    """Overshooting switch zone closes promptly after 60s instead of waiting 300s boiler min_cycle_on."""
    t_start = 24000.0
    _, switch_states, coord, backend, sm = _make_sync_env(
        min_cycle_on=5.0, min_cycle_off=5.0, initial_time=t_start
    )
    # Zone is currently ON (opened at t_start) while another zone ("Salone") is peak at 82%
    sm._local_pwm_state = True
    sm._last_pwm_change = t_start
    sm._local_pwm.current_state = True
    switch_states["switch.zone_valve"] = State("switch.zone_valve", "on")

    with patch("time.monotonic", return_value=t_start):
        await backend.async_update(82.0, "Salone", False)
    coord.get_zone_demand.return_value = 9.0

    # At t + 120s (< 300s min_cycle_on), current_temp=20.6 >= target=20.5 + 0.05 -> closes immediately
    with patch("time.monotonic", return_value=t_start + 120.0):
        changed = await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.6, target_temp=20.5)
    assert changed is True
    assert sm._local_pwm_state is False

    # While already OFF and overshooting (20.6 > 20.5) with 10% residual demand, stays OFF even after min_off
    with patch("time.monotonic", return_value=t_start + 600.0):
        coord.get_zone_demand.return_value = 10.0
        changed = await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.6, target_temp=20.5)
    assert changed is False
    assert sm._local_pwm_state is False


@pytest.mark.asyncio
async def test_overshoot_does_not_deadhead_sole_peak_locked_boiler():
    """If the overshooting zone is the sole peak zone holding a locked boiler, keep valve open until boiler min_cycle_on expires."""
    t_start = 24000.0
    _, switch_states, coord, backend, sm = _make_sync_env(
        min_cycle_on=5.0, min_cycle_off=5.0, initial_time=t_start
    )
    sm._local_pwm_state = True
    sm._last_pwm_change = t_start
    sm._local_pwm.current_state = True
    switch_states["switch.zone_valve"] = State("switch.zone_valve", "on")

    # Boiler started ON at t_start driven solely by this zone's 9% demand
    with patch("time.monotonic", return_value=t_start):
        await backend.async_update(9.0, "Salone", False)
    backend._last_boiler_change = t_start
    coord.get_zone_demand.return_value = 9.0

    # At t + 120s (< 300s boiler min_cycle_on): must stay OPEN so boiler is not deadheaded
    with patch("time.monotonic", return_value=t_start + 120.0):
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.6, target_temp=20.5)
    assert sm._local_pwm_state is True

    # Once boiler min_cycle_on (300s) has elapsed: closes immediately
    with patch("time.monotonic", return_value=t_start + 305.0):
        changed = await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.6, target_temp=20.5)
    assert changed is True
    assert sm._local_pwm_state is False


def test_hvac_action_idle_on_trickle_and_overshoot_for_switch_zone():
    """Switch-only zone reports IDLE when closed on trickle or overshoot demand, but HEATING when open or TRV."""
    # 1. Switch-only zone closed on trickle demand (1.6% < ~2.08% on 900s/300s) -> IDLE
    ent, coord = _make_climate_entity(switches=["switch.s"])
    ent._sync_manager._local_pwm_state = False
    coord.get_zone_demand.return_value = 1.6
    assert ent.hvac_action == HVACAction.IDLE

    # 2. Switch-only zone closed while overshooting (20.6 >= 20.55) with 5% residual demand -> IDLE
    ent._target_temperature = 20.5
    ent._current_temperature = 20.6
    coord.get_zone_demand.return_value = 5.0
    assert ent.hvac_action == HVACAction.IDLE

    # 3. Switch-only zone below target (20.0 vs 21.0) with 40% demand -> HEATING
    ent._target_temperature = 21.0
    ent._current_temperature = 20.0
    coord.get_zone_demand.return_value = 40.0
    assert ent.hvac_action == HVACAction.HEATING

    # 4. Switch-only zone physically ON even with 1.6% demand -> HEATING
    ent._sync_manager._local_pwm_state = True
    coord.get_zone_demand.return_value = 1.6
    assert ent.hvac_action == HVACAction.HEATING

    # 5. TRV zone (no switches) with 1.6% demand -> HEATING
    trv_ent, trv_coord = _make_climate_entity(switches=[], climates=["climate.trv"])
    trv_coord.get_zone_demand.return_value = 1.6
    assert trv_ent.hvac_action == HVACAction.HEATING


@pytest.mark.asyncio
async def test_independent_zone_and_modulating_plant_keep_local_pwm():
    """Independent zone role and modulating plants must not couple to relay boiler PWM or override emitter interval."""
    # 1. Independent zone with underfloor emitter keeps 1800s interval even if relay backend is present
    _, _, coord_ind, backend_ind, sm_ind = _make_sync_env(
        min_cycle_on=5.0,
        min_cycle_off=5.0,
        emitter_type=EMITTER_TYPE_UNDERFLOOR,
        zone_role=ZONE_ROLE_INDEPENDENT,
        initial_time=0.0,
    )
    backend_ind._last_demand = 60.0
    backend_ind._boiler_pwm.current_state = False
    coord_ind.get_zone_demand.return_value = 60.0

    with patch("time.monotonic", return_value=100.0):
        await sm_ind.async_pwm_tick(HVACMode.HEAT, current_temp=20.0, target_temp=21.0)
    assert sm_ind._local_pwm.pwm_interval == 1800.0
    assert sm_ind._get_relay_boiler_pwm()[0] is None

    # 2. Modulating plant (is_modulating=True) keeps local PWM uncoupled
    _, _, coord_mod, backend_mod, sm_mod = _make_sync_env(
        min_cycle_on=5.0,
        min_cycle_off=5.0,
        emitter_type=EMITTER_TYPE_UNDERFLOOR,
        zone_role=ZONE_ROLE_HYDRONIC,
        is_modulating=True,
        initial_time=0.0,
    )
    backend_mod._last_demand = 60.0
    coord_mod.get_zone_demand.return_value = 60.0

    with patch("time.monotonic", return_value=100.0):
        await sm_mod.async_pwm_tick(HVACMode.HEAT, current_temp=20.0, target_temp=21.0)
    assert sm_mod._local_pwm.pwm_interval == 1800.0
    assert sm_mod._get_relay_boiler_pwm()[0] is None


def test_zone_controller_pwm_output_on_reads_sync_manager():
    """ZoneController.get_zone_demand_attributes must expose pwm_output_on from _sync_manager.local_pwm_state."""
    ent, coord = _make_climate_entity(switches=["switch.s"])
    ent._sync_manager._local_pwm_state = True

    coord.zones = [{CONF_ZONE_NAME: "Salone", CONF_ZONE_SWITCHES: ["switch.s"]}]
    coord._climate_entities = {"climate.multizone_thermostat_salone": ent}
    coord.resolve_zone_id.side_effect = lambda cid: cid

    zc = ZoneController(ent.hass, coord)
    attrs = zc.get_zone_demand_attributes("climate.multizone_thermostat_salone")
    assert attrs["pwm_output_on"] is True
