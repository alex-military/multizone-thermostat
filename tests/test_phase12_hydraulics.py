"""Comprehensive tests for Phase 12: external circulators, mixing valves & dew-point watchdog."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorManager,
)
from custom_components.multizone_thermostat.boiler.heat_pump_backend import (
    CentralHeatPumpBackend,
)
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveManager,
)
from custom_components.multizone_thermostat.boiler.opentherm_backend import (
    OpenThermBoilerBackend,
)
from custom_components.multizone_thermostat.boiler.plant_orchestrator import (
    PlantOrchestrator,
)
from custom_components.multizone_thermostat.boiler.pump_profiles import (
    PROFILE_CUSTOM,
    PROFILE_GRUNDFOS_A,
    PROFILE_GRUNDFOS_C,
    PROFILE_LINEAR,
    PROFILE_WILO_IPWM1,
    PROFILE_WILO_IPWM2,
    PUMP_PROFILES,
    compute_delta_t_target_speed,
    duty_to_entity_value,
    map_speed_to_duty,
    resolve_pump_profile,
)
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
    CONF_CIRCULATOR_CUSTOM_MAX_DUTY,
    CONF_CIRCULATOR_CUSTOM_MIN_DUTY,
    CONF_CIRCULATOR_CUSTOM_OFF_DUTY,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_MIN_SPEED,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_OUTPUT_SCALE,
    CONF_CIRCULATOR_OVERRUN,
    CONF_CIRCULATOR_PROFILE,
    CONF_CIRCULATOR_RETURN_SENSOR,
    CONF_CIRCULATOR_SUPPLY_SENSOR,
    CONF_CIRCULATOR_TARGET_DELTA_T,
    CONF_CIRCULATOR_TYPE,
    CONF_CIRCULATOR_VALVE_DELAY,
    CONF_MIXER_CONDENSATION_SENSOR,
    CONF_MIXER_DEHUMIDIFIER_ENTITY,
    CONF_MIXER_EMERGENCY_HOLD_S,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_PRIMARY_OFFSET,
    CONF_MIXER_SETPOINT_ENTITY,
    CONF_MIXER_SOFT_START_RATE,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_HUMIDITY_SENSOR,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
    VALVE_SCALE_VOLT,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.safety.dew_point_watchdog import (
    DewPointWatchdog,
    compute_dew_point,
)
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager


class _FakeHass:
    def __init__(self, initial_states: dict[str, SimpleNamespace] | None = None) -> None:
        self._states: dict[str, SimpleNamespace] = dict(initial_states or {})
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False, context=None):
            self.calls.append((domain, service, dict(data)))

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(self, entity_id: str, state: str, attrs: dict | None = None, last_updated: datetime | None = None) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            state=state,
            attributes=dict(attrs or {}),
            last_updated=last_updated,
        )


def _make_zone(name: str, emitter: str = EMITTER_TYPE_UNDERFLOOR, circ_id: str | None = None, mixer_id: str | None = None, temp_sensor: str | None = None, hum_sensor: str | None = None) -> dict:
    z = {
        CONF_ZONE_NAME: name,
        "climate_id": make_zone_entity_id(name),
        CONF_ZONE_EMITTER_TYPE: emitter,
    }
    if circ_id:
        z[CONF_ZONE_CIRCULATOR_ID] = circ_id
    if mixer_id:
        z[CONF_ZONE_MIXING_VALVE_ID] = mixer_id
    if temp_sensor:
        z[CONF_ZONE_TEMP_SENSOR] = temp_sensor
    if hum_sensor:
        z[CONF_ZONE_HUMIDITY_SENSOR] = hum_sensor
    return z


def _make_coord(zones: list[dict], weather_sensor_id: str | None = None, persist: dict | None = None) -> SimpleNamespace:
    store = dict(persist or {})
    return SimpleNamespace(
        zones=zones,
        weather_sensor_id=weather_sensor_id,
        has_mixing_valve=False,
        enable_gas_heater=True,
        enable_heat_pump=False,
        heat_pump_cooling=True,
        master_hvac_mode=HVAC_MODE_HEAT,
        required_primary_flow_temp=None,
        _has_active_direct_zones=False,
        _climate_entities={},
        _climate_callbacks={},
        _min_cycle_on=5,
        _min_cycle_off=5,
        get_master_state=lambda: True,
        get_zone_mode=lambda cid: "primary",
        resolve_zone_id=lambda cid: cid,
        get_persistent_data=lambda k, d=None: store.get(k, d),
        reset_last_active_time=lambda: None,
        record_diagnostic_event=lambda *a, **kw: None,
    )


# ---------------------------------------------------------------------------
# 1. Pure Pump Profile Catalog & ΔT Math
# ---------------------------------------------------------------------------

def test_pump_profiles_and_grundfos_inversion():
    ga = resolve_pump_profile(PROFILE_GRUNDFOS_A)
    assert ga.is_inverted is True
    assert map_speed_to_duty(0.0, ga, min_speed_pct=25.0) == 98.0
    assert map_speed_to_duty(25.0, ga, min_speed_pct=25.0) == 84.0
    assert map_speed_to_duty(100.0, ga, min_speed_pct=25.0) == 10.0
    mid = map_speed_to_duty(62.5, ga, min_speed_pct=25.0)
    assert 46.0 <= mid <= 48.0

    lin = resolve_pump_profile(PROFILE_LINEAR)
    assert lin.is_inverted is False
    assert map_speed_to_duty(0.0, lin, 25.0) == 0.0
    assert map_speed_to_duty(25.0, lin, 25.0) == 25.0
    assert map_speed_to_duty(100.0, lin, 25.0) == 100.0

    gc = resolve_pump_profile(PROFILE_GRUNDFOS_C)
    assert gc.is_inverted is False
    assert map_speed_to_duty(0.0, gc, 20.0) == 3.0
    assert map_speed_to_duty(100.0, gc, 20.0) == 90.0

    w1 = resolve_pump_profile(PROFILE_WILO_IPWM1)
    assert w1.is_inverted is True
    assert map_speed_to_duty(0.0, w1, 20.0) == 98.0
    assert map_speed_to_duty(100.0, w1, 20.0) == 10.0

    w2 = resolve_pump_profile(PROFILE_WILO_IPWM2)
    assert w2.is_inverted is False
    assert map_speed_to_duty(0.0, w2, 20.0) == 3.0
    assert map_speed_to_duty(100.0, w2, 20.0) == 95.0

    custom_inv = resolve_pump_profile(PROFILE_CUSTOM, custom_off=99.0, custom_min=80.0, custom_max=5.0)
    assert custom_inv.is_inverted is True
    assert map_speed_to_duty(0.0, custom_inv) == 99.0
    assert map_speed_to_duty(100.0, custom_inv) == 5.0

    custom_dir = resolve_pump_profile(PROFILE_CUSTOM, custom_off=0.0, custom_min=10.0, custom_max=90.0)
    assert custom_dir.is_inverted is False
    assert set(PUMP_PROFILES.keys()) == {
        PROFILE_LINEAR,
        PROFILE_GRUNDFOS_A,
        PROFILE_GRUNDFOS_C,
        PROFILE_WILO_IPWM1,
        PROFILE_WILO_IPWM2,
    }


def test_duty_to_entity_value_volt_and_step_quantization():
    assert duty_to_entity_value(75.0, output_scale=VALVE_SCALE_VOLT, entity_min=0.0, entity_max=10.0, entity_step=0.5) == 7.5
    assert duty_to_entity_value(98.0, output_scale="percent", entity_min=0.0, entity_max=100.0, entity_step=5.0) == 100.0
    assert duty_to_entity_value(12.3, output_scale="percent", entity_min=10.0, entity_max=90.0, entity_step=2.0) == 12.0


def test_delta_t_speed_algorithm_and_fallback():
    # High ΔT -> ramp up capped to +5%
    spd, mode, dt = compute_delta_t_target_speed(50.0, 38.0, 29.0, target_delta_t=5.0, min_speed_pct=25.0, demand_pct=60.0)
    assert mode == "delta_t"
    assert dt == 9.0
    assert spd == 55.0

    # Low ΔT -> ramp down capped to -5%
    spd, mode, dt = compute_delta_t_target_speed(50.0, 35.0, 33.5, target_delta_t=5.0, min_speed_pct=25.0, demand_pct=60.0)
    assert mode == "delta_t"
    assert dt == 1.5
    assert spd == 45.0

    # Deadband hold
    spd, mode, dt = compute_delta_t_target_speed(48.0, 35.2, 30.0, target_delta_t=5.0, min_speed_pct=25.0, demand_pct=60.0)
    assert mode == "delta_t"
    assert spd == 48.0

    # Cooling mode uses return - supply
    spd, mode, dt = compute_delta_t_target_speed(40.0, 17.0, 24.0, target_delta_t=4.0, min_speed_pct=25.0, demand_pct=50.0, hvac_mode="cool")
    assert mode == "delta_t"
    assert dt == 7.0
    assert spd == 45.0

    # Missing return sensor -> automatic fallback to proportional demand
    spd, mode, dt = compute_delta_t_target_speed(40.0, 35.0, None, target_delta_t=5.0, min_speed_pct=25.0, demand_pct=70.0)
    assert mode == "demand_fallback"
    assert dt is None
    assert spd == 70.0


# ---------------------------------------------------------------------------
# 2. CirculatorManager (ON/OFF, Variable Grundfos A, Delay, Overrun, Faults)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_circulator_grundfos_a_variable_delay_overrun_and_estop():
    hass = _FakeHass()
    hass.set_state("number.ufh_pump", "98", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.ufh_supply", "35.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.ufh_return", "27.0", {"unit_of_measurement": "°C"})

    zone = _make_zone("Living", EMITTER_TYPE_UNDERFLOOR, circ_id="p_ufh")
    coord = _make_coord([zone])
    mgr = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "p_ufh",
                CONF_CIRCULATOR_NAME: "UFH Pump",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_VARIABLE,
                CONF_CIRCULATOR_ENTITY: "number.ufh_pump",
                CONF_CIRCULATOR_PROFILE: PROFILE_GRUNDFOS_A,
                CONF_CIRCULATOR_MIN_SPEED: 25.0,
                CONF_CIRCULATOR_VALVE_DELAY: 30,
                CONF_CIRCULATOR_OVERRUN: 180,
                CONF_CIRCULATOR_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_CIRCULATOR_RETURN_SENSOR: "sensor.ufh_return",
                CONF_CIRCULATOR_TARGET_DELTA_T: 5.0,
            }
        ],
    )
    demands = {zone["climate_id"]: 60.0}

    # Valve delay active at t=100
    await mgr.async_update_all(demands, now_mono=100.0)
    assert mgr.get_state("p_ufh").in_valve_delay is True
    assert mgr.get_state("p_ufh").is_running is False
    assert not hass.calls

    # After 30s delay -> pump starts with Grundfos A inverted duty
    await mgr.async_update_all(demands, now_mono=131.0)
    st = mgr.get_state("p_ufh")
    assert st.is_running is True
    assert st.control_mode == "delta_t"
    assert hass.calls[-1][0] == "number"
    assert hass.calls[-1][2]["value"] < 84.0  # inverted curve!

    # Demand drops to 0 -> enters overrun for 180s at min speed (duty 84%)
    hass.set_state("number.ufh_pump", str(hass.calls[-1][2]["value"]), {"min": 0, "max": 100, "step": 1})
    await mgr.async_update_all({zone["climate_id"]: 0.0}, now_mono=200.0)
    assert mgr.is_in_overrun("p_ufh") is True
    assert mgr.is_zone_in_pump_overrun(zone["climate_id"]) is True
    assert hass.calls[-1][2]["value"] == 84.0

    # After overrun expires -> turns OFF with Grundfos A safe off_duty = 98%
    hass.set_state("number.ufh_pump", "84", {"min": 0, "max": 100, "step": 1})
    await mgr.async_update_all({zone["climate_id"]: 0.0}, now_mono=381.0)
    assert mgr.is_in_overrun("p_ufh") is False
    assert mgr.get_state("p_ufh").is_running is False
    assert hass.calls[-1][2]["value"] == 98.0

    # Emergency stop drives Grundfos A directly to 98%
    hass.set_state("number.ufh_pump", "40", {"min": 0, "max": 100, "step": 1})
    await mgr.async_emergency_stop("p_ufh", "Trip test")
    assert hass.calls[-1][2]["value"] == 98.0
    assert mgr.get_state("p_ufh").fault == "emergency_stopped"


@pytest.mark.asyncio
async def test_circulator_return_fallback_and_delta_t_diagnostics():
    hass = _FakeHass()
    hass.set_state("number.pump", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.sup", "35.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.ret", "unavailable")

    zone = _make_zone("Z1", circ_id="p1")
    coord = _make_coord([zone])
    mgr = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "p1",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_VARIABLE,
                CONF_CIRCULATOR_ENTITY: "number.pump",
                CONF_CIRCULATOR_SUPPLY_SENSOR: "sensor.sup",
                CONF_CIRCULATOR_RETURN_SENSOR: "sensor.ret",
                CONF_CIRCULATOR_TARGET_DELTA_T: 5.0,
            }
        ],
    )
    await mgr.async_update_all({zone["climate_id"]: 65.0}, now_mono=10.0)
    st = mgr.get_state("p1")
    assert st.control_mode == "demand_fallback"
    assert st.fault == "return_sensor_fallback"
    assert st.speed_pct == 65.0

    # Return recovers with low ΔT = 0.8°C -> anomaly after 600s
    hass.set_state("sensor.ret", "34.2", {"unit_of_measurement": "°C"})
    await mgr.async_update_all({zone["climate_id"]: 65.0}, now_mono=620.0)
    assert st.delta_t_anomaly == "low_delta_t"
    assert st.fault == "none"

    # High ΔT = 13.0°C -> high_delta_t
    hass.set_state("sensor.ret", "22.0", {"unit_of_measurement": "°C"})
    await mgr.async_update_all({zone["climate_id"]: 65.0}, now_mono=650.0)
    assert st.delta_t_anomaly == "high_delta_t"


@pytest.mark.asyncio
async def test_circulator_unavailable_blocks_circuit_and_on_off_pump():
    hass = _FakeHass()
    hass.set_state("switch.p_onoff", "off")
    zone = _make_zone("Floor1", EMITTER_TYPE_RADIATOR, circ_id="p_onoff")
    coord = _make_coord([zone])
    mgr = CirculatorManager(
        hass,
        coord,
        [{CONF_CIRCULATOR_ID: "p_onoff", CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF, CONF_CIRCULATOR_ENTITY: "switch.p_onoff", CONF_CIRCULATOR_OVERRUN: 120}],
    )
    await mgr.async_update_all({zone["climate_id"]: 50.0}, now_mono=10.0)
    assert mgr.get_state("p_onoff").is_running is True
    assert hass.calls[-1] == ("switch", "turn_on", {"entity_id": "switch.p_onoff"})

    hass.set_state("switch.p_onoff", "unavailable")
    await mgr.async_update_all({zone["climate_id"]: 50.0}, now_mono=20.0)
    assert mgr.is_circulator_faulted("p_onoff") is True
    assert mgr.is_zone_circuit_blocked(zone["climate_id"]) is True


@pytest.mark.asyncio
async def test_sync_manager_holds_switch_and_proportional_valve_during_overrun():
    hass = _FakeHass()
    hass.set_state("switch.z1_valve", "on")
    hass.set_state("number.z1_prop", "50", {"min": 0, "max": 100})
    zone = _make_zone("Z1", EMITTER_TYPE_UNDERFLOOR, circ_id="p_ufh")
    coord = _make_coord([zone])
    coord.get_zone_demand = lambda cid: 0.0
    circ_mgr = SimpleNamespace(
        has_circulators=True,
        is_zone_in_pump_overrun=lambda cid: cid == zone["climate_id"],
    )
    coord.circulator_manager = circ_mgr

    sm = ZoneSyncManager(
        hass,
        coord,
        "Z1",
        zone["climate_id"],
        climates=[],
        switches=["switch.z1_valve"],
        calibrations={},
        valves=["number.z1_prop"],
        emitter_type=EMITTER_TYPE_UNDERFLOOR,
    )
    sm._last_valve_positions["number.z1_prop"] = 50.0

    hold_on, hold_off = sm._get_central_plant_hold_state(is_cooling=False)
    assert hold_on is True
    assert hold_off is False

    await sm.async_sync_proportional_valves(HVAC_MODE_HEAT)
    # Must stay open at 50% instead of slamming to 0%
    assert not any(c[2].get("value") == 0.0 for c in hass.calls)


# ---------------------------------------------------------------------------
# 3. MixingValveManager Safety Engine
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_mixer_ufh_cap_and_two_stage_overtemp_lockout_reset():
    hass = _FakeHass()
    hass.set_state("switch.p_ufh", "on")
    hass.set_state("number.mixer_sp", "30", {"min": 20, "max": 60, "step": 0.5})
    hass.set_state("sensor.mixer_sup", "35.0", {"unit_of_measurement": "°C"})

    zone = _make_zone("UFH1", EMITTER_TYPE_UNDERFLOOR, circ_id="p_ufh", mixer_id="m_ufh")
    coord = _make_coord([zone])
    circ_mgr = CirculatorManager(
        hass,
        coord,
        [{CONF_CIRCULATOR_ID: "p_ufh", CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF, CONF_CIRCULATOR_ENTITY: "switch.p_ufh"}],
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m_ufh",
                CONF_MIXER_NAME: "UFH Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_LOCAL_CONTROLLER,
                CONF_MIXER_SETPOINT_ENTITY: "number.mixer_sp",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.mixer_sup",
                CONF_MIXER_MAX_FLOW_TEMP: 52.0,  # clamped to 45 without ack
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_PRIMARY_OFFSET: 5.0,
                CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
                CONF_MIXER_HARDWARE_SAFETY_ACK: False,
                CONF_MIXER_EMERGENCY_HOLD_S: 30.0,
            }
        ],
    )
    assert mixer_mgr.effective_max_flow_temp("m_ufh") == 45.0

    # Normal active run
    dem = {zone["climate_id"]: 80.0}
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=0.0)
    assert mixer_mgr.get_state("m_ufh").safety_state == "normal"
    assert mixer_mgr.get_required_primary_flow_temp() is not None

    # Pre-alarm at 47.0°C (eff_max 45 + 2)
    hass.set_state("sensor.mixer_sup", "47.0", {"unit_of_measurement": "°C"})
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=10.0)
    assert mixer_mgr.get_state("m_ufh").safety_state == "pre_alarm"
    assert mixer_mgr.get_required_primary_flow_temp() is None

    # Emergency threshold = min(45+4, 48) = 48.0°C; trip after 30s hold
    for trip_idx, base_t in enumerate([100.0, 300.0, 500.0], start=1):
        hass.set_state("sensor.mixer_sup", "48.5", {"unit_of_measurement": "°C"})
        await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=base_t)
        assert mixer_mgr.get_state("m_ufh").safety_state == "pre_alarm"
        await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=base_t + 31.0)
        if trip_idx < 3:
            assert mixer_mgr.get_state("m_ufh").safety_state == "emergency_trip"
            assert "p_ufh" in mixer_mgr.get_blocked_circulator_ids()
            # Not rearmed above 42°C (45 - 3)
            hass.set_state("sensor.mixer_sup", "42.5", {"unit_of_measurement": "°C"})
            await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=base_t + 50.0)
            assert mixer_mgr.get_state("m_ufh").safety_state == "emergency_trip"
            # Rearms below 42°C
            hass.set_state("sensor.mixer_sup", "41.5", {"unit_of_measurement": "°C"})
            await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=base_t + 60.0)
            assert mixer_mgr.get_state("m_ufh").safety_state == "normal"
        else:
            assert mixer_mgr.get_state("m_ufh").safety_state == "manual_lockout"

    # Cannot auto-rearm from manual lockout even when cooled down
    hass.set_state("sensor.mixer_sup", "28.0", {"unit_of_measurement": "°C"})
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=700.0)
    assert mixer_mgr.get_state("m_ufh").safety_state == "manual_lockout"

    # Explicit manual reset clears lockout
    assert mixer_mgr.reset_safety_lockout("m_ufh") is True
    assert mixer_mgr.get_state("m_ufh").safety_state == "normal"


@pytest.mark.asyncio
async def test_mixer_keepalive_frozen_sensor_actuator_fault_and_soft_start():
    hass = _FakeHass()
    hass.set_state("switch.p_ufh", "on")
    hass.set_state("number.mixer_sp", "25", {"min": 20, "max": 45, "step": 0.5})
    hass.set_state("sensor.mixer_sup", "20.0", {"unit_of_measurement": "°C"})

    zone = _make_zone("UFH1", EMITTER_TYPE_UNDERFLOOR, circ_id="p_ufh", mixer_id="m_ufh")
    coord = _make_coord([zone])
    circ_mgr = CirculatorManager(
        hass,
        coord,
        [{CONF_CIRCULATOR_ID: "p_ufh", CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF, CONF_CIRCULATOR_ENTITY: "switch.p_ufh"}],
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m_ufh",
                CONF_MIXER_TYPE: MIXER_TYPE_LOCAL_CONTROLLER,
                CONF_MIXER_SETPOINT_ENTITY: "number.mixer_sp",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.mixer_sup",
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_SOFT_START_RATE: 4.0,
            }
        ],
    )
    dem = {zone["climate_id"]: 100.0}
    await circ_mgr.async_update_all(dem, now_mono=0.0)

    # Cold start at 20°C -> soft-start caps at 25.0°C (max(min_flow=25, 20+4))
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=0.0)
    assert mixer_mgr.get_state("m_ufh").target_flow_temp == 25.0
    sent_count = len([c for c in hass.calls if c[0] == "number"])
    assert sent_count == 1

    # 46s later -> keepalive refreshes setpoint even without change
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=46.0)
    assert len([c for c in hass.calls if c[0] == "number"]) == 2

    # Frozen sensor after 720s under load -> sensor_fault & pump stopped
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=721.0)
    assert mixer_mgr.get_state("m_ufh").safety_state == "sensor_fault"
    assert "p_ufh" in mixer_mgr.get_blocked_circulator_ids()

    # Reset and test unavailable actuator stops linked pump
    mixer_mgr.reset_safety_lockout("m_ufh")
    hass.set_state("number.mixer_sp", "unavailable")
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=800.0)
    assert mixer_mgr.get_state("m_ufh").safety_state == "actuator_fault"
    assert "p_ufh" in mixer_mgr.get_blocked_circulator_ids()


@pytest.mark.asyncio
async def test_mixer_stale_and_implausible_sensor():
    hass = _FakeHass()
    stale_ts = datetime.now(timezone.utc) - timedelta(seconds=600)
    hass.set_state("sensor.sup", "35.0", {"unit_of_measurement": "°C"}, last_updated=stale_ts)
    zone = _make_zone("UFH", EMITTER_TYPE_UNDERFLOOR, mixer_id="m1")
    coord = _make_coord([zone])
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [{CONF_MIXER_ID: "m1", CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL, CONF_MIXER_SUPPLY_SENSOR: "sensor.sup"}],
    )
    await mixer_mgr.async_update_all({zone["climate_id"]: 50.0}, now_mono=10.0)
    assert mixer_mgr.get_state("m1").safety_state == "sensor_fault"

    # Implausible reading in HEAT
    hass.set_state("sensor.sup", "110.0", {"unit_of_measurement": "°C"}, last_updated=datetime.now(timezone.utc))
    await mixer_mgr.async_update_all({zone["climate_id"]: 50.0}, now_mono=20.0)
    assert mixer_mgr.get_state("m1").safety_state == "sensor_fault"


# ---------------------------------------------------------------------------
# 4. Multi-Circuit Primary Coordination (Bosch Gaz 6000 + Mixed Plant + Compat)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_opentherm_bosch_gaz_6000_min_temp_and_mixed_circuits():
    hass = _FakeHass()
    hass.set_state("number.ot_flow", "50", {"min": 40, "max": 80, "step": 1, "unit_of_measurement": "°C"})
    hass.set_state("sensor.out", "5.0", {"unit_of_measurement": "°C"})

    z_rad = _make_zone("Radiators", EMITTER_TYPE_RADIATOR)  # direct
    z_ufh = _make_zone("Floor", EMITTER_TYPE_UNDERFLOOR, mixer_id="m_ufh")  # mixed
    coord = _make_coord([z_rad, z_ufh], weather_sensor_id="sensor.out")
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m_ufh",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
                CONF_MIXER_MAX_FLOW_TEMP: 35.0,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_PRIMARY_OFFSET: 5.0,
            }
        ],
    )
    coord.mixing_valve_manager = mixer_mgr

    # Bosch Gaz 6000 min_temp = 50°C
    ot = OpenThermBoilerBackend(hass, coord, "number.ot_flow", min_temp=50.0, max_temp=75.0)

    # UFH only calling (35+5 = 40°C req) -> clamped to generator min_temp = 50.0°C
    coord.required_primary_flow_temp = 40.0
    coord._has_active_direct_zones = False
    await ot.async_update(demand=80.0, peak_zone="Floor", frost_emergency=False)
    # 40°C < min_temp 50°C -> stays at 50°C (no unnecessary call or clamped to 50)
    st_val = float(hass.calls[-1][2]["value"]) if hass.calls else 50.0
    assert st_val == 50.0

    # Both direct radiators AND mixed UFH active -> high T allowed (not capped at 40°C!)
    coord.required_primary_flow_temp = 40.0
    coord._has_active_direct_zones = True
    await ot.async_update(demand=100.0, peak_zone="Radiators", frost_emergency=False)
    assert hass.calls[-1][2]["value"] > 50.0


@pytest.mark.asyncio
async def test_heat_pump_mixed_circuits_drops_to_primary_req():
    hass = _FakeHass()
    hass.set_state("number.hp_flow", "30", {"min": 25, "max": 55, "step": 1, "unit_of_measurement": "°C"})
    z_rad = _make_zone("Radiators", EMITTER_TYPE_RADIATOR)
    z_ufh = _make_zone("Floor", EMITTER_TYPE_UNDERFLOOR, mixer_id="m_ufh")
    coord = _make_coord([z_rad, z_ufh])
    coord.mixing_valve_manager = MixingValveManager(
        hass,
        coord,
        [{CONF_MIXER_ID: "m_ufh", CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL, CONF_MIXER_MAX_FLOW_TEMP: 35.0, CONF_MIXER_PRIMARY_OFFSET: 5.0}],
    )
    hp = CentralHeatPumpBackend(hass, coord, "opentherm", "number.hp_flow", min_temp=25.0, max_temp=55.0)
    coord.required_primary_flow_temp = 38.0
    coord._has_active_direct_zones = False
    await hp.async_update(demand=100.0, peak_zone="Floor", frost_emergency=False, hvac_mode=HVAC_MODE_HEAT)
    assert hass.calls[-1][2]["value"] == 38.0


@pytest.mark.asyncio
async def test_orchestrator_zero_config_backward_compat():
    hass = _FakeHass()
    zone = _make_zone("Living", EMITTER_TYPE_RADIATOR)
    coord = _make_coord([zone])
    coord.circulator_manager = CirculatorManager(hass, coord, [])
    coord.mixing_valve_manager = MixingValveManager(hass, coord, [])
    coord.dew_point_watchdog = DewPointWatchdog(hass, coord, None)

    da = DemandAggregator(zones=[zone])
    da.set_zone_demand(zone["climate_id"], 50.0)
    boiler = SimpleNamespace(is_modulating=False, async_update=AsyncMock(), async_emergency_off=AsyncMock())
    orch = PlantOrchestrator(hass, da, boiler, coord, None)
    await orch._async_update_boiler(force_refresh_zones=False)
    boiler.async_update.assert_awaited_once()
    assert coord.required_primary_flow_temp is None


# ---------------------------------------------------------------------------
# 5. DewPointWatchdog (Level A Dehumidifier & Level B Hard Condensation Lock)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_dew_point_watchdog_dehumidifier_and_hard_lock():
    dp = compute_dew_point(25.0, 65.0)
    assert dp is not None and 17.5 <= dp <= 18.5

    hass = _FakeHass()
    hass.set_state("sensor.t1", "25.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.h1", "65.0", {"unit_of_measurement": "%"})
    hass.set_state("switch.dehum", "off")
    hass.set_state("humidifier.dehum2", "off")
    hass.set_state("climate.dehum3", "off")
    hass.set_state("binary_sensor.cond1", "off")
    hass.set_state("sensor.m_sup", "18.5", {"unit_of_measurement": "°C"})

    zone = _make_zone("UFH1", EMITTER_TYPE_UNDERFLOOR, circ_id="p1", mixer_id="m1", temp_sensor="sensor.t1", hum_sensor="sensor.h1")
    coord = _make_coord([zone])
    cfg = SimpleNamespace(
        dehumidifier_entity="switch.dehum",
        condensation_sensor=None,
        dehumidifier_rh_on=60.0,
        dehumidifier_rh_off=54.0,
        dehumidifier_min_run_s=720.0,
    )
    watchdog = DewPointWatchdog(hass, coord, cfg)
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m1",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
                CONF_MIXER_SUPPLY_SENSOR: "sensor.m_sup",
                CONF_MIXER_DEHUMIDIFIER_ENTITY: "climate.dehum3",
                CONF_MIXER_CONDENSATION_SENSOR: "binary_sensor.cond1",
            }
        ],
    )
    mixer_mgr.get_state("m1").actual_supply_temp = 18.5  # <= dp (~18.0) + 1.0 -> hard lock!

    floors, blocked = await watchdog.async_update(HVAC_MODE_COOL, mixing_valve_manager=mixer_mgr, now_mono=0.0)
    assert "m1" in blocked
    assert floors["m1"] == pytest.approx(dp + 2.0, abs=0.2)
    assert ("switch", "turn_on", {"entity_id": "switch.dehum"}) in hass.calls
    assert ("climate", "set_hvac_mode", {"entity_id": "climate.dehum3", "hvac_mode": "dry"}) in hass.calls

    # Min run time holds dehumidifier ON even after RH drops to 50%
    hass.set_state("switch.dehum", "on")
    hass.set_state("climate.dehum3", "dry")
    hass.set_state("sensor.h1", "50.0", {"unit_of_measurement": "%"})
    mixer_mgr.get_state("m1").actual_supply_temp = 21.0
    hass.calls.clear()
    await watchdog.async_update(HVAC_MODE_COOL, mixing_valve_manager=mixer_mgr, now_mono=300.0)
    assert not any(c[1] == "turn_off" for c in hass.calls)

    # After 720s min run time and RH < 54% -> turns OFF
    await watchdog.async_update(HVAC_MODE_COOL, mixing_valve_manager=mixer_mgr, now_mono=725.0)
    assert ("switch", "turn_off", {"entity_id": "switch.dehum"}) in hass.calls
    assert ("climate", "set_hvac_mode", {"entity_id": "climate.dehum3", "hvac_mode": "off"}) in hass.calls

    # Physical condensation sensor triggers hard lock even at warm supply temp
    hass.set_state("binary_sensor.cond1", "on")
    _, blocked = await watchdog.async_update(HVAC_MODE_COOL, mixing_valve_manager=mixer_mgr, now_mono=800.0)
    assert "m1" in blocked
