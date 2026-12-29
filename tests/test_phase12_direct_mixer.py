"""Comprehensive tests for Phase 12.2: Direct 0-10V / 0-100% mixing valve (PI loop + Anti-Inversion Guard)."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorManager,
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
    PROFILE_GRUNDFOS_A,
)
from custom_components.multizone_thermostat.button import (
    MultizoneMixerResetSafetyButton,
)
from custom_components.multizone_thermostat.config_flow import MultizoneConfigFlow
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_MIN_SPEED,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_PROFILE,
    CONF_CIRCULATOR_TYPE,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_HARDWARE_SAFETY_ACK,
    CONF_MIXER_ID,
    CONF_MIXER_INVERT_OUTPUT,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_PI_KI,
    CONF_MIXER_PI_KP,
    CONF_MIXER_PRIMARY_OFFSET,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_MIXER_VALVE_ENTITY,
    CONF_MIXER_VALVE_SCALE,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    VALVE_SCALE_VOLT,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.plant_diagnostics.engine import (
    PlantDiagnosticsEngine,
)
from custom_components.multizone_thermostat.safety.dew_point_watchdog import (
    DewPointWatchdog,
)


class _FakeHass:
    def __init__(self) -> None:
        self._states: dict[str, SimpleNamespace] = {}
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False, context=None):
            self.calls.append((domain, service, dict(data)))

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(self, entity_id: str, state: str, attrs: dict | None = None) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            state=state,
            attributes=dict(attrs or {}),
            last_updated=None,
        )


def _make_coord(zones: list[dict], weather_sensor_id: str | None = None) -> SimpleNamespace:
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
        get_persistent_data=lambda k, d=None: d,
        reset_last_active_time=lambda: None,
        record_diagnostic_event=lambda *a, **kw: None,
    )


def _make_zone(name: str, circ_id: str | None = None, mixer_id: str | None = None) -> dict:
    z = {
        CONF_ZONE_NAME: name,
        "climate_id": make_zone_entity_id(name),
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
    }
    if circ_id:
        z[CONF_ZONE_CIRCULATOR_ID] = circ_id
    if mixer_id:
        z[CONF_ZONE_MIXING_VALVE_ID] = mixer_id
    return z


@pytest.mark.asyncio
async def test_direct_0_10v_pi_ramp_deadband_min_change_and_anti_windup():
    hass = _FakeHass()
    hass.set_state("number.wb_mixer", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.ufh_sup", "26.0", {"unit_of_measurement": "°C"})
    zone = _make_zone("UFH", mixer_id="m_dir")
    coord = _make_coord([zone])
    mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m_dir",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.wb_mixer",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_sup",
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_PI_KP: 4.0,
                CONF_MIXER_PI_KI: 0.02,
            }
        ],
    )
    dem = {zone["climate_id"]: 100.0}  # target = 40.0, supply = 26.0 -> err = +14.0

    # Tick 1: max step rate-limit clamps first opening to +8.0%
    await mgr.async_update_all(dem, now_mono=0.0)
    st = mgr.get_state("m_dir")
    assert st.valve_position_pct == 8.0
    assert hass.calls[-1] == ("number", "set_value", {"entity_id": "number.wb_mixer", "value": 8.0})

    # Tick 2: +8.0% more -> 16.0%
    await mgr.async_update_all(dem, now_mono=20.0)
    assert st.valve_position_pct == 16.0

    # Enter ±0.5°C deadband (target 40.0, supply 39.7) -> holds 16.0%, zero new calls
    calls_before = len(hass.calls)
    hass.set_state("sensor.ufh_sup", "39.7", {"unit_of_measurement": "°C"})
    await mgr.async_update_all(dem, now_mono=40.0)
    assert st.valve_position_pct == 16.0
    assert len(hass.calls) == calls_before

    # Min change < 2% suppressed: small overshoot moves < 2% -> no call sent
    hass.set_state("sensor.ufh_sup", "40.6", {"unit_of_measurement": "°C"})  # err = -0.6
    # Reset integral to keep delta small around prev=16
    st._pi_integral = 18.0
    await mgr.async_update_all(dem, now_mono=60.0)
    assert abs(st.valve_position_pct - 16.0) < 2.0
    assert len(hass.calls) == calls_before


@pytest.mark.asyncio
async def test_direct_0_10v_invert_volt_and_valve_domain():
    hass = _FakeHass()
    hass.set_state("number.v_volt", "10.0", {"min": 0.0, "max": 10.0, "step": 0.1})
    hass.set_state("valve.v_pos", "open", {"current_position": 0})
    hass.set_state("sensor.sup", "28.0", {"unit_of_measurement": "°C"})

    z1 = _make_zone("Z1", mixer_id="m_volt")
    z2 = _make_zone("Z2", mixer_id="m_valve")
    coord = _make_coord([z1, z2])
    mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m_volt",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.v_volt",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.sup",
                CONF_MIXER_VALVE_SCALE: VALVE_SCALE_VOLT,
                CONF_MIXER_INVERT_OUTPUT: True,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            },
            {
                CONF_MIXER_ID: "m_valve",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "valve.v_pos",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.sup",
                CONF_MIXER_INVERT_OUTPUT: False,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            },
        ],
    )
    await mgr.async_update_all({z1["climate_id"]: 100.0, z2["climate_id"]: 100.0}, now_mono=0.0)
    # 8% open inverted = 92% -> 9.2 V
    assert ("number", "set_value", {"entity_id": "number.v_volt", "value": 9.2}) in hass.calls
    # 8% open direct valve domain
    assert ("valve", "set_valve_position", {"entity_id": "valve.v_pos", "position": 8}) in hass.calls


@pytest.mark.asyncio
async def test_direct_0_10v_anti_inversion_guard_lockout_and_manual_reset():
    hass = _FakeHass()
    hass.set_state("switch.p_ufh", "on")
    hass.set_state("number.wb_mixer", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.ufh_sup", "41.0", {"unit_of_measurement": "°C"})

    zone = _make_zone("UFH", circ_id="p_ufh", mixer_id="m_inv")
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
                CONF_MIXER_ID: "m_inv",
                CONF_MIXER_NAME: "UFH Direct",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.wb_mixer",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_sup",
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
            }
        ],
    )
    coord.hass = hass
    coord.circulator_manager = circ_mgr
    coord.mixing_valve_manager = mixer_mgr
    coord.plant_diagnostics = PlantDiagnosticsEngine(coord)
    mixer_mgr.get_state("m_inv").valve_position_pct = 0.0  # commanded closed

    dem = {zone["climate_id"]: 50.0}
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=0.0)
    assert mixer_mgr.get_state("m_inv").safety_state == "normal"

    # Supply rises +1.5°C within 180s while valve <= 5% -> inversion_fault lockout!
    hass.set_state("sensor.ufh_sup", "42.6", {"unit_of_measurement": "°C"})
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=60.0)
    st = mixer_mgr.get_state("m_inv")
    assert st.safety_state == "inversion_fault"
    assert st.is_anomaly is True
    assert "p_ufh" in mixer_mgr.get_blocked_circulator_ids()
    assert any(c[0] == "persistent_notification" for c in hass.calls)
    assert coord.plant_diagnostics.get_plant_health_summary()["status"] == "critical"

    # Does NOT auto-rearm after cooling down
    hass.set_state("sensor.ufh_sup", "28.0", {"unit_of_measurement": "°C"})
    await mixer_mgr.async_update_all(dem, circulator_manager=circ_mgr, now_mono=300.0)
    assert st.safety_state == "inversion_fault"

    # Manual reset button clears lockout
    btn = MultizoneMixerResetSafetyButton(coord, "e1", "m_inv", "UFH Direct")
    await btn.async_press()
    assert st.safety_state == "normal"
    assert st.is_anomaly is False


@pytest.mark.asyncio
async def test_direct_0_10v_cool_reversed_sign_overrun_sensor_and_actuator_faults():
    hass = _FakeHass()
    hass.set_state("switch.p1", "on")
    hass.set_state("number.m1", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.sup", "21.0", {"unit_of_measurement": "°C"})

    zone = _make_zone("UFH", circ_id="p1", mixer_id="m1")
    coord = _make_coord([zone])
    circ_mgr = CirculatorManager(
        hass,
        coord,
        [{CONF_CIRCULATOR_ID: "p1", CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF, CONF_CIRCULATOR_ENTITY: "switch.p1"}],
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "m1",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.m1",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.sup",
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
            }
        ],
    )
    # In COOL mode supply=21°C > target=17°C -> opens valve (+8%)
    await mixer_mgr.async_update_all(
        {zone["climate_id"]: 100.0},
        hvac_mode=HVAC_MODE_COOL,
        circulator_manager=circ_mgr,
        dew_point_floor_by_mixer={"m1": 17.0},
        now_mono=0.0,
    )
    assert mixer_mgr.get_state("m1").valve_position_pct == 8.0

    # Condensation lockout slams valve to 0%
    await mixer_mgr.async_update_all(
        {zone["climate_id"]: 100.0},
        hvac_mode=HVAC_MODE_COOL,
        circulator_manager=circ_mgr,
        dew_point_floor_by_mixer={"m1": 17.0},
        condensation_blocked_mixers={"m1"},
        now_mono=20.0,
    )
    assert mixer_mgr.get_state("m1").valve_position_pct == 0.0
    assert mixer_mgr.get_state("m1").safety_state == "condensation_lockout"

    # Idle / overrun recirculation closes valve to 0%
    await mixer_mgr.async_update_all(
        {zone["climate_id"]: 0.0},
        hvac_mode=HVAC_MODE_HEAT,
        circulator_manager=circ_mgr,
        now_mono=40.0,
    )
    assert mixer_mgr.get_state("m1").valve_position_pct == 0.0

    # Missing/unavailable supply sensor drives valve to 0% and halts pump
    hass.set_state("sensor.sup", "unavailable")
    await mixer_mgr.async_update_all(
        {zone["climate_id"]: 80.0},
        hvac_mode=HVAC_MODE_HEAT,
        circulator_manager=circ_mgr,
        now_mono=60.0,
    )
    assert mixer_mgr.get_state("m1").safety_state == "sensor_fault"
    assert "p1" in mixer_mgr.get_blocked_circulator_ids()

    # Actuator unavailable triggers actuator_fault and halts pump
    hass.set_state("sensor.sup", "30.0", {"unit_of_measurement": "°C"})
    hass.set_state("number.m1", "unavailable")
    await mixer_mgr.async_update_all(
        {zone["climate_id"]: 80.0},
        hvac_mode=HVAC_MODE_HEAT,
        circulator_manager=circ_mgr,
        now_mono=80.0,
    )
    assert mixer_mgr.get_state("m1").safety_state == "actuator_fault"
    assert "p1" in mixer_mgr.get_blocked_circulator_ids()


@pytest.mark.asyncio
async def test_e2e_wiren_board_bosch_gaz_6000_grundfos_alpha1l_direct_0_10v():
    """End-to-end GitHub #22 scenario: Bosch Gaz 6000 (min 50°C) + Grundfos ALPHA1 L + direct 0-10V UFH mixer."""
    hass = _FakeHass()
    hass.set_state("number.bosch_ot_flow", "50", {"min": 50, "max": 80, "step": 1, "unit_of_measurement": "°C"})
    hass.set_state("number.grundfos_pwm", "98", {"min": 0, "max": 100, "step": 1})
    hass.set_state("number.wb_mixer_0_10v", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.ufh_supply", "29.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.outdoor", "4.0", {"unit_of_measurement": "°C"})

    z_ufh = _make_zone("Floor", circ_id="alpha1l", mixer_id="wb_mix")
    coord = _make_coord([z_ufh], weather_sensor_id="sensor.outdoor")
    coord.circulator_manager = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "alpha1l",
                CONF_CIRCULATOR_NAME: "Grundfos ALPHA1 L",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_VARIABLE,
                CONF_CIRCULATOR_ENTITY: "number.grundfos_pwm",
                CONF_CIRCULATOR_PROFILE: PROFILE_GRUNDFOS_A,
                CONF_CIRCULATOR_MIN_SPEED: 25.0,
            }
        ],
    )
    coord.mixing_valve_manager = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "wb_mix",
                CONF_MIXER_NAME: "WB7 Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.wb_mixer_0_10v",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_MIXER_MAX_FLOW_TEMP: 38.0,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_PRIMARY_OFFSET: 5.0,
            }
        ],
    )
    coord.dew_point_watchdog = DewPointWatchdog(hass, coord, None)

    da = DemandAggregator(zones=[z_ufh])
    da.set_zone_demand(z_ufh["climate_id"], 80.0)
    ot = OpenThermBoilerBackend(hass, coord, "number.bosch_ot_flow", min_temp=50.0, max_temp=75.0)
    orch = PlantOrchestrator(hass, da, ot, coord, None)

    await orch._async_update_boiler(force_refresh_zones=False)

    # Grundfos ALPHA1 L receives inverted PWM duty < 84% (running!)
    pump_calls = [c for c in hass.calls if c[2].get("entity_id") == "number.grundfos_pwm"]
    assert pump_calls and pump_calls[-1][2]["value"] < 84.0
    # WB7 mixer opens smoothly (<= 8%)
    mixer_calls = [c for c in hass.calls if c[2].get("entity_id") == "number.wb_mixer_0_10v"]
    assert mixer_calls and 0.0 < mixer_calls[-1][2]["value"] <= 8.0
    # Boiler respects Bosch Gaz 6000 min_temp >= 50°C
    boiler_calls = [c for c in hass.calls if c[2].get("entity_id") == "number.bosch_ot_flow"]
    assert all(c[2]["value"] >= 50.0 for c in boiler_calls)


@pytest.mark.asyncio
async def test_config_flow_direct_0_10v_validation():
    hass = MagicMock()
    hass.data = {DOMAIN: {}}
    hass.states = MagicMock()
    hass.states.async_all.return_value = []

    flow = MultizoneConfigFlow()
    flow.hass = hass
    flow.async_show_form = MagicMock(side_effect=lambda **kw: {"type": "form", **kw})

    res_err = await flow.async_step_add_mixer(
        {
            CONF_MIXER_NAME: "WB Mixer",
            CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
            CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            CONF_MIXER_MIN_FLOW_TEMP: 25.0,
            CONF_MIXER_MAX_FLOW_TEMP: 40.0,
            CONF_MIXER_HARDWARE_SAFETY_ACK: False,
        }
    )
    assert res_err["errors"][CONF_MIXER_VALVE_ENTITY] == "mixer_valve_required"
    assert res_err["errors"][CONF_MIXER_SUPPLY_SENSOR] == "mixer_supply_sensor_required"
    assert res_err["errors"][CONF_MIXER_HARDWARE_SAFETY_ACK] == "hardware_safety_ack_required"
