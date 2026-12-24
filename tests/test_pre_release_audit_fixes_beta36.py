"""Regression tests for pre-release live Home Assistant audit fixes (v6.1.0-beta.36)."""
from __future__ import annotations

import importlib
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from homeassistant.components.climate import HVACAction, HVACMode
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, State

from custom_components.multizone_thermostat.autotune import PassiveAutotuneObserver
from custom_components.multizone_thermostat.boiler.heat_pump_backend import CentralHeatPumpBackend
from custom_components.multizone_thermostat.boiler.relay_backend import RelayBoilerBackend
from custom_components.multizone_thermostat.climate import MultizoneVirtualThermostat
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CALIBRATIONS,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_TRV_CALIBRATION_MODE,
    CONF_ZONE_WINDOW_SENSOR,
    DOMAIN,
    TRV_CALIB_MODE_AUTO,
    ZONE_MODE_BYPASS,
    ZONE_MODE_PRIMARY,
    ZONE_ROLE_HYDRONIC,
    ZONE_ROLE_INDEPENDENT,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.pwm_engine import PWMEngine
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.zone_controller import ZoneController
from custom_components.multizone_thermostat.zone_manager import ZoneManager


def _make_relay_env(*, min_cycle_on: float = 5.0, min_cycle_off: float = 5.0, t0: float = 10000.0):
    hass = MagicMock()
    states: dict[str, State] = {
        "switch.caldaia": State("switch.caldaia", STATE_OFF),
        "switch.termosifone_soppalco": State("switch.termosifone_soppalco", STATE_OFF),
    }
    call_order: list[tuple[str, str, str]] = []

    async def _fake_call(domain, service, data, **kwargs):
        eid = data.get("entity_id")
        call_order.append((domain, service, eid))
        if domain == "switch" and eid in states:
            states[eid] = State(eid, STATE_ON if service == "turn_on" else STATE_OFF)

    hass.states = MagicMock()
    hass.states.get.side_effect = lambda eid: states.get(eid)
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock(side_effect=_fake_call)

    coord = MagicMock()
    coord._min_cycle_on = min_cycle_on
    coord._min_cycle_off = min_cycle_off
    coord.enable_gas_heater = True
    coord.enable_heat_pump = False
    coord.heat_pump_cooling = False
    coord.heat_pump_backend = None
    coord.is_dhw_active = False
    coord.master_hvac_mode = "heat"
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.get_persistent_data.return_value = None
    coord.plant_diagnostics = None
    coord.demand_aggregator = SimpleNamespace(
        _zone_roles={"climate.multizone_thermostat_camera_soppalco": ZONE_ROLE_HYDRONIC}
    )

    with patch("time.monotonic", return_value=t0):
        backend = RelayBoilerBackend(
            hass, coord, "switch.caldaia", min_cycle_on, min_cycle_off, 0.0
        )
        coord.boiler_backend = backend
        sm = ZoneSyncManager(
            hass=hass,
            coordinator=coord,
            zone_name="Camera Soppalco",
            entity_id="climate.multizone_thermostat_camera_soppalco",
            climates=[],
            switches=["switch.termosifone_soppalco"],
            calibrations={},
            emitter_type="radiator",
        )
    return hass, states, coord, backend, sm, call_order


@pytest.mark.asyncio
async def test_fix1_relay_hold_on_keeps_valve_open_and_syncs_before_ignition():
    """Relay HOLD_ON keeps open valve open until min_cycle_on ends; ignition opens valve BEFORE boiler switch."""
    now = [12000.0]
    with (
        patch("custom_components.multizone_thermostat.boiler.relay_backend.time.monotonic", side_effect=lambda: now[0]),
        patch("custom_components.multizone_thermostat.sync_manager.time.monotonic", side_effect=lambda: now[0]),
        patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now[0]),
        patch("time.monotonic", side_effect=lambda: now[0]),
    ):
        hass, states, coord, backend, sm, call_order = _make_relay_env(
            min_cycle_on=5.0, min_cycle_off=5.0, t0=now[0]
        )
        zone_demand = [60.0]
        coord.get_zone_demand.side_effect = lambda _cid: zone_demand[0]

        # Wire a fake climate entity so pre-ignition sync calls the zone's PWM tick
        async def _tick_wrapper(_now):
            await sm.async_pwm_tick(HVACMode.HEAT, current_temp=19.8, target_temp=20.2)

        fake_ent = SimpleNamespace(
            _switches=["switch.termosifone_soppalco"],
            _async_pwm_tick=_tick_wrapper,
            entity_id="climate.multizone_thermostat_camera_soppalco",
        )
        coord._climate_entities = {"climate.multizone_thermostat_camera_soppalco": fake_ent}

        # 1. Ignition: switch.termosifone_soppalco MUST be turned ON BEFORE switch.caldaia
        await backend.async_update(60.0, "Camera Soppalco", False)
        assert call_order == [
            ("switch", "turn_on", "switch.termosifone_soppalco"),
            ("switch", "turn_on", "switch.caldaia"),
        ]
        assert sm.local_pwm_state is True
        assert backend.is_in_hold_on is False

        # 2. Demand drops to 0% after 120s (< 300s min_cycle_on) -> HOLD_ON activates
        now[0] += 120.0
        zone_demand[0] = 0.0
        await backend.async_update(0.0, None, False)
        assert backend.is_in_hold_on is True
        assert states["switch.caldaia"].state == STATE_ON

        # Valve MUST remain open while relay boiler is held ON to avoid dead-heading
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.3, target_temp=20.2)
        assert sm.local_pwm_state is True
        assert states["switch.termosifone_soppalco"].state == STATE_ON

        # 3. Once min_cycle_on expires -> boiler turns OFF -> valve closes cleanly
        now[0] += 200.0
        await backend.async_update(0.0, None, False)
        assert backend.is_in_hold_on is False
        assert states["switch.caldaia"].state == STATE_OFF
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.3, target_temp=20.2)
        assert sm.local_pwm_state is False
        assert states["switch.termosifone_soppalco"].state == STATE_OFF

        # 4. High demand returns during min_cycle_off -> HOLD_OFF keeps closed valve closed
        now[0] += 60.0
        zone_demand[0] = 96.0
        await backend.async_update(96.0, "Camera Soppalco", False)
        assert backend.is_in_hold_off is True
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.0, target_temp=20.2)
        assert sm.local_pwm_state is False
        assert states["switch.termosifone_soppalco"].state == STATE_OFF


@pytest.mark.asyncio
async def test_fix1_heat_pump_hold_properties_sync_hydronic_valve():
    """CentralHeatPumpBackend exposes is_in_hold_on / is_in_hold_off and SyncManager honors them."""
    hass = MagicMock()
    states = {"switch.zone_valve": State("switch.zone_valve", STATE_ON)}
    hass.states = MagicMock()
    hass.states.get.side_effect = lambda eid: states.get(eid)
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord._min_cycle_on = 5.0
    coord._min_cycle_off = 5.0
    coord.enable_gas_heater = False
    coord.enable_heat_pump = True
    coord.heat_pump_cooling = True
    coord.boiler_backend = None
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.get_zone_demand.return_value = 0.0
    coord.get_persistent_data.return_value = None
    coord.demand_aggregator = SimpleNamespace(
        _zone_roles={"climate.multizone_thermostat_ufh": ZONE_ROLE_HYDRONIC}
    )

    hp = CentralHeatPumpBackend(hass, coord, "switch", "switch.hp")
    coord.heat_pump_backend = hp

    sm = ZoneSyncManager(
        hass=hass,
        coordinator=coord,
        zone_name="UFH",
        entity_id="climate.multizone_thermostat_ufh",
        climates=[],
        switches=["switch.zone_valve"],
        calibrations={},
        emitter_type="underfloor",
    )
    sm._local_pwm_state = True

    hp._status_reason = "HOLD_ON - PDC min run time: 120s"
    assert hp.is_in_hold_on is True
    assert hp.is_in_hold_off is False
    await sm.async_pwm_tick(HVACMode.HEAT, current_temp=21.1, target_temp=21.0)
    assert sm.local_pwm_state is True

    # Cooling mode also honors HP HOLD_ON for non-radiator emitters
    await sm.async_pwm_tick(HVACMode.COOL, current_temp=24.0, target_temp=24.5)
    assert sm.local_pwm_state is True

    hp._status_reason = "HOLD_OFF - PDC anti-short-cycle: 180s"
    assert hp.is_in_hold_on is False
    assert hp.is_in_hold_off is True
    sm._local_pwm_state = False
    coord.get_zone_demand.return_value = 80.0
    await sm.async_pwm_tick(HVACMode.HEAT, current_temp=20.0, target_temp=21.0)
    assert sm.local_pwm_state is False


@pytest.mark.asyncio
async def test_fix2_no_cold_open_flap_during_boiler_off_and_pwm_cooldown_preserved():
    """Closed sub-peak valve does not flap open while relay boiler is OFF; PWM keeps OFF cooldown across transient 0%."""
    now = [24000.0]
    with (
        patch("custom_components.multizone_thermostat.boiler.relay_backend.time.monotonic", side_effect=lambda: now[0]),
        patch("custom_components.multizone_thermostat.sync_manager.time.monotonic", side_effect=lambda: now[0]),
        patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now[0]),
        patch("time.monotonic", side_effect=lambda: now[0]),
    ):
        _, _, coord, backend, sm, _ = _make_relay_env(min_cycle_on=5.0, min_cycle_off=5.0, t0=now[0])
        # Boiler is OFF in its pause phase at 46% peak demand (Salone)
        backend._boiler_pwm.current_state = False
        backend._last_demand = 46.0
        sm._local_pwm_state = False
        sm._last_pwm_change = now[0] - 600.0
        sm._local_pwm._in_off_phase = True
        sm._local_pwm._last_cycle_on = 300.0
        sm._local_pwm.cycle_start_time = now[0] - 400.0
        coord.get_zone_demand.return_value = 45.0  # within 2% of boiler_demand=46%

        # Must NOT cold-open via peak bypass while boiler is OFF
        await sm.async_pwm_tick(HVACMode.HEAT, current_temp=19.8, target_temp=20.2)
        assert sm.local_pwm_state is False

        # Direct PWMEngine test: 5 min ON -> transient 0% dip -> 5.3% demand 6 min later must stay OFF
        pwm = PWMEngine(pwm_interval=1200.0, min_on=300.0, min_off=300.0, phase_locked=True)
        now[0] = 36000.0
        assert pwm.calculate(6.0) is True
        now[0] = 36305.0
        assert pwm.calculate(0.0) is False
        assert pwm._in_off_phase is True
        now[0] = 36665.0  # 6 min after stop, 11 min after start -> required cycle = 300 / 0.053 = 5660s (capped at 4800s)
        assert pwm.calculate(5.3) is False

        # reset() clears the cooldown latch cleanly (used by async_emergency_off)
        pwm.reset()
        assert pwm._in_off_phase is False
        assert pwm.calculate(5.3) is True


@pytest.mark.asyncio
async def test_fix2_emergency_off_resets_boiler_pwm_cooldown():
    """RelayBoilerBackend.async_emergency_off resets boiler PWM OFF-phase cooldown."""
    now = [40000.0]
    with (
        patch("custom_components.multizone_thermostat.boiler.relay_backend.time.monotonic", side_effect=lambda: now[0]),
        patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now[0]),
    ):
        _, _, _, backend, _, _ = _make_relay_env(min_cycle_on=5.0, min_cycle_off=5.0, t0=now[0])
        assert backend._boiler_pwm.calculate(6.0) is True
        now[0] += 305.0
        assert backend._boiler_pwm.calculate(0.0) is False
        assert backend._boiler_pwm._in_off_phase is True

        await backend.async_emergency_off()
        assert backend._boiler_pwm._in_off_phase is False
        assert backend._boiler_pwm.current_state is False


def test_fix3_window_sensor_unavailable_unknown_keeps_bypass():
    """Temporary unavailable/unknown on window sensor must NOT cancel active bypass; 'off' restores it."""
    hass = MagicMock()
    hass.async_create_task = MagicMock(side_effect=lambda c: c.close() if hasattr(c, "close") else None)
    coord = MagicMock()
    coord.zones = [{CONF_ZONE_NAME: "Salone", CONF_ZONE_WINDOW_SENSOR: "binary_sensor.finestra_salone"}]
    coord.is_zone_in_frost_emergency.return_value = False
    coord._climate_entities = {}
    zone_select = MagicMock()
    zone_select.async_select_option = AsyncMock()
    cid = make_zone_entity_id("Salone")
    coord._select_entities = {f"zone_mode_{cid}": zone_select}
    coord.demand_aggregator = MagicMock()
    coord.split_manager = None
    coord.async_save_storage = AsyncMock()

    zm = ZoneManager(hass, coord)
    # 1. Window opens -> zone bypassed
    zm.async_on_window_state_changed(
        Event("state_changed", {"entity_id": "binary_sensor.finestra_salone", "new_state": State("binary_sensor.finestra_salone", "on")})
    )
    assert cid in zm._pre_window_state
    zm._zone_modes[cid] = ZONE_MODE_BYPASS
    zone_select.async_select_option.reset_mock()

    # 2. Sensor drops unavailable / unknown -> bypass & pre-window state MUST be preserved
    for transient in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        zm.async_on_window_state_changed(
            Event("state_changed", {"entity_id": "binary_sensor.finestra_salone", "new_state": State("binary_sensor.finestra_salone", transient)})
        )
        assert cid in zm._pre_window_state
        assert zm._zone_modes[cid] == ZONE_MODE_BYPASS
        zone_select.async_select_option.assert_not_called()

    # 3. Sensor genuinely closes ("off") -> restores cleanly
    zm.async_on_window_state_changed(
        Event("state_changed", {"entity_id": "binary_sensor.finestra_salone", "new_state": State("binary_sensor.finestra_salone", "off")})
    )
    assert cid not in zm._pre_window_state
    zone_select.async_select_option.assert_called_once_with(ZONE_MODE_PRIMARY)


def test_fix4_climate_native_temperature_api_compat():
    """MultizoneVirtualThermostat exposes native_* properties and omits deprecated ones when HA supports native API."""
    import homeassistant.components.climate as cl_mod
    import custom_components.multizone_thermostat.climate as mz_climate

    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get.return_value = None
    coord = MagicMock()
    coord.calendar_manager = None
    coord.schedule_manager = None
    coord.master_device_id = "m"
    coord.boiler_switch = "switch.caldaia"
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    ent = MultizoneVirtualThermostat(hass, "e1", {CONF_ZONE_NAME: "Salone", CONF_ZONE_TEMP_SENSOR: "sensor.t"})
    ent._current_temperature = 19.4
    ent._target_temperature = 21.2
    assert ent._attr_native_temperature_unit == "°C"
    assert ent.native_current_temperature == pytest.approx(19.4)
    assert ent.native_target_temperature == pytest.approx(21.2)

    # Simulate HA 2026.12+ ClimateEntity having native_current_temperature
    had_attr = hasattr(cl_mod.ClimateEntity, "native_current_temperature")
    try:
        if not had_attr:
            cl_mod.ClimateEntity.native_current_temperature = property(lambda self: None)
        reloaded = importlib.reload(mz_climate)
        cls = reloaded.MultizoneVirtualThermostat
        assert reloaded._CLIMATE_HAS_NATIVE_TEMP_API is True
        assert "_attr_native_temperature_unit" in cls.__dict__
        assert "native_current_temperature" in cls.__dict__
        assert "native_target_temperature" in cls.__dict__
        assert "_attr_temperature_unit" not in cls.__dict__
        assert "current_temperature" not in cls.__dict__
        assert "target_temperature" not in cls.__dict__
    finally:
        if not had_attr:
            delattr(cl_mod.ClimateEntity, "native_current_temperature")
        importlib.reload(mz_climate)


def test_fix5_weekly_autotune_and_guardrail_paused_when_off():
    """Weekly EMA update and guardrail expiry must NOT fire while allow_weekly_update=False."""
    t0 = 1_700_000_000.0
    tuner = PassiveAutotuneObserver("climate.salone", required_cycles=3, mode="heat")
    tuner.state = tuner.STATE_COMPLETED
    tuner._learned_kp = 50.0
    tuner._learned_ki = 0.015
    tuner._learned_kd = 500.0
    tuner._baseline_kp = 50.0
    tuner._baseline_ki = 0.015
    tuner._baseline_kd = 500.0
    tuner._sync_effective_pid()
    tuner.last_weekly_update = t0
    tuner.weekly_candidates = [
        {"Kp": 58.0, "Ki": 0.02, "Kd": 500.0, "timestamp": t0 + 100.0},
        {"Kp": 60.0, "Ki": 0.021, "Kd": 500.0, "timestamp": t0 + 200.0},
        {"Kp": 59.0, "Ki": 0.019, "Kd": 500.0, "timestamp": t0 + 300.0},
    ]

    week_later = t0 + 7 * 86400.0 + 120.0
    tuner.update(18.0, False, now=week_later, demand=0.0, cooling_rate=0.2, allow_weekly_update=False)
    assert tuner.weekly_updated_last_tick is False
    assert tuner.kp == pytest.approx(50.0)
    assert len(tuner.weekly_candidates) == 3

    # Guardrail timeout also paused when allow_weekly_update=False
    tuner._pending_weekly_check = {
        "pre_kp": 48.0,
        "pre_ki": 0.014,
        "pre_kd": 500.0,
        "baseline_overshoot": 0.1,
        "post_overshoots": [],
        "applied_at": t0,
    }
    tuner.last_weekly_guardrail_status = "monitoring"
    tuner.update(18.0, False, now=t0 + 20 * 86400.0, demand=0.0, cooling_rate=0.2, allow_weekly_update=False)
    assert tuner._pending_weekly_check is not None
    assert tuner.last_weekly_guardrail_status == "monitoring"

    # Once allow_weekly_update=True with no pending candidates, guardrail timeout completes normally
    saved_candidates = list(tuner.weekly_candidates)
    tuner.weekly_candidates.clear()
    tuner.update(18.0, True, now=t0 + 20 * 86400.0, demand=25.0, cooling_rate=0.2, allow_weekly_update=True)
    assert tuner._pending_weekly_check is None
    assert tuner.last_weekly_guardrail_status == "inconclusive_kept"

    # And once weekly_candidates are present with allow_weekly_update=True, weekly EMA applies cleanly
    tuner.weekly_candidates = saved_candidates
    tuner.update(18.0, True, now=t0 + 20 * 86400.0 + 60.0, demand=25.0, cooling_rate=0.2, allow_weekly_update=True)
    assert tuner.weekly_updated_last_tick is True
    assert tuner.kp != pytest.approx(50.0)
    assert tuner.last_weekly_guardrail_status == "monitoring"


@pytest.mark.asyncio
async def test_fix6_trv_phantom_heating_offset_recenter_and_startup_grace():
    """Verify all 3 TRV fixes: overshoot idle hvac_action, OFF-state large offset recenter, startup grace."""
    hass = MagicMock()
    states: dict[str, State] = {
        "climate.termosifone_studio": State(
            "climate.termosifone_studio",
            HVACMode.HEAT,
            {"current_temperature": 19.6, "temperature": 19.5, "hvac_action": "idle"},
        ),
        "number.termosifone_studio_local_temperature_calibration": State(
            "number.termosifone_studio_local_temperature_calibration",
            "-3.5",
            {"min": -9.5, "max": 9.5, "step": 0.5},
        ),
        "sensor.sensore_camera_soppalco_2_temperature": State(
            "sensor.sensore_camera_soppalco_2_temperature", STATE_UNAVAILABLE
        ),
    }
    hass.states = MagicMock()
    hass.states.get.side_effect = lambda eid: states.get(eid)
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord.master_device_id = "m"
    coord.boiler_switch = "switch.caldaia"
    coord.get_master_state.return_value = True
    coord.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord.get_zone_demand.return_value = 0.4
    coord.get_persistent_data.return_value = True
    coord.split_manager = None
    coord.calendar_manager = None
    coord.schedule_manager = None
    coord.plant_diagnostics = None
    coord.can_zone_cool.return_value = False
    coord.demand_aggregator.get_zone_weight.return_value = 1.0
    coord.zone_manager.is_passive_heat_allowed.return_value = True
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    zone_data = {
        CONF_ZONE_NAME: "Camera Soppalco 2",
        CONF_ZONE_CLIMATES: ["climate.termosifone_studio"],
        CONF_ZONE_TEMP_SENSOR: "sensor.sensore_camera_soppalco_2_temperature",
        CONF_ZONE_CALIBRATIONS: {
            "climate.termosifone_studio": "number.termosifone_studio_local_temperature_calibration"
        },
        CONF_ZONE_TRV_CALIBRATION_MODE: TRV_CALIB_MODE_AUTO,
    }
    ent = MultizoneVirtualThermostat(hass, "e1", zone_data)
    ent._hvac_mode = HVACMode.HEAT
    ent._target_temperature = 19.5
    ent._current_temperature = 19.6

    # 6a: TRV-only zone overshooting with 0.4% demand and idle physical TRV -> IDLE
    assert ent.hvac_action == HVACAction.IDLE
    # If physical TRV is actually heating, keep HEATING
    states["climate.termosifone_studio"] = State(
        "climate.termosifone_studio",
        HVACMode.HEAT,
        {"current_temperature": 19.6, "temperature": 19.5, "hvac_action": "heating"},
    )
    assert ent.hvac_action == HVACAction.HEATING

    # 6b: OFF-state large stale offset (>= 1.0°C) re-centers; small drift (< 1.0°C) does not
    states["climate.termosifone_studio"] = State(
        "climate.termosifone_studio",
        HVACMode.OFF,
        {"current_temperature": 15.8, "temperature": 19.5, "hvac_action": "idle"},
    )
    hass.services.async_call.reset_mock()
    await ent._sync_manager.async_external_temp_heartbeat(16.2, False, True)
    assert hass.services.async_call.call_count == 0  # delta = 0.4 < 1.0

    states["climate.termosifone_studio"] = State(
        "climate.termosifone_studio",
        HVACMode.OFF,
        {"current_temperature": 13.0, "temperature": 19.5, "hvac_action": "idle"},
    )
    await ent._sync_manager.async_external_temp_heartbeat(16.2, False, True)
    assert hass.services.async_call.call_count == 1
    assert hass.services.async_call.call_args.args[2]["value"] == pytest.approx(-0.3)

    # 6c: Startup grace period suppresses false fallback before external sensor first arrives
    now = [5000.0]
    with patch("custom_components.multizone_thermostat.climate.time.monotonic", side_effect=lambda: now[0]):
        ent._added_monotonic = 5000.0
        ent._has_received_ext_temp = False
        ent._safety_fallback_active = False
        ent._update_current_temp()
        assert ent._safety_fallback_active is False
        assert ent._current_temperature is None

        # After 90s grace period expires, fallback activates as expected
        now[0] = 5100.0
        ent._update_current_temp()
        assert ent._safety_fallback_active is True
        assert ent._current_temperature == pytest.approx(13.0)


def test_fix7_demand_attrs_clear_stale_pid_terms_when_off():
    """Demand sensor attributes must zero out stale p_term/i_term/d_term/error/raw_output when OFF/bypass."""
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get.return_value = None
    coord = MagicMock()
    cid = make_zone_entity_id("Camera Matrimoniale")
    coord.zones = [{CONF_ZONE_NAME: "Camera Matrimoniale", CONF_ZONE_SWITCHES: ["switch.mat"]}]
    coord.resolve_zone_id.side_effect = lambda x: x
    coord._climate_entities = {
        cid: SimpleNamespace(native_target_temperature=21.0, target_temperature=21.0)
    }

    zc = ZoneController(hass, coord)
    pid = zc.get_pid(cid, "heat")
    pid.set_pid_param(kp=38.22, ki=0.0056, kd=500.0)
    pid.calc(22.6, 21.0)  # seed stale negative error=-1.6, p_term=-61.15
    zc._last_zone_telemetry[cid] = {"control_mode": "off", "active_track": "heat"}

    attrs = zc.get_zone_demand_attributes(cid)
    assert attrs["p_term"] == 0.0
    assert attrs["i_term"] == 0.0
    assert attrs["d_term"] == 0.0
    assert attrs["integral_accumulator"] == 0.0
    assert attrs["error"] == 0.0
    assert attrs["raw_output"] == 0.0
    assert attrs["clamped_output"] == 0.0
    assert attrs["set_point"] == 21.0
    assert attrs["kp"] == pytest.approx(38.22)
