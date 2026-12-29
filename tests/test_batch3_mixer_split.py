"""Unit tests for Batch 3 split: mixer_safety (pure) and mixer_actuators."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from custom_components.multizone_thermostat.boiler import (
    mixer_actuators,
    mixer_safety,
    mixing_valve_controller,
)
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveConfig,
    MixingValveRuntimeState,
)
from custom_components.multizone_thermostat.const import (
    DEFAULT_MIXER_FROZEN_CHECK_S,
    DEFAULT_MIXER_KEEPALIVE_S,
    DEFAULT_MIXER_MAX_STEP_PCT,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_MECHANICAL,
    VALVE_SCALE_VOLT,
)


class _FakeHass:
    def __init__(self) -> None:
        self._states: dict[str, SimpleNamespace] = {}
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False):
            self.calls.append((domain, service, dict(data)))

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(self, entity_id: str, state: str, attrs: dict | None = None) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id, state=state, attributes=dict(attrs or {})
        )


def test_blocking_safety_states_reexported() -> None:
    """Verify BLOCKING_SAFETY_STATES is re-exported identically from mixer_safety."""
    assert mixing_valve_controller.BLOCKING_SAFETY_STATES is mixer_safety.BLOCKING_SAFETY_STATES


def test_mixer_safety_lockout_and_actuator_guards() -> None:
    """Pure tests for lockout guard, actuator fault/recovery, and reset_safety_state."""
    cfg = MixingValveConfig(
        id="m1",
        name="UFH",
        mixer_type=MIXER_TYPE_LOCAL_CONTROLLER,
        setpoint_entity="number.ufh_sp",
        min_flow_temp=20.0,
        max_flow_temp=40.0,
    )
    st = MixingValveRuntimeState(safety_state="manual_lockout", _pi_integral=12.0)
    act = mixer_safety.evaluate_lockout_guard(cfg, st)
    assert act.halted is True
    assert act.local_setpoint_c == 20.0
    assert st._pi_integral == 0.0

    mixer_safety.reset_safety_state(st)
    assert st.safety_state == "normal"
    assert st.is_anomaly is False
    assert st.valve_position_pct == 0.0

    # Actuator unavailable under load -> fault; recovery -> normal
    act_unavail = mixer_safety.evaluate_actuator_guard(
        cfg, st, "number.ufh_sp", False, eff_demand=50.0, linked_pump_running=False
    )
    assert act_unavail.halted is True
    assert act_unavail.stop_pumps_reason is not None
    assert act_unavail.notify_tag == "actuator_fault"
    assert st.safety_state == "actuator_fault"

    act_rec = mixer_safety.evaluate_actuator_guard(
        cfg, st, "number.ufh_sp", True, eff_demand=50.0, linked_pump_running=True
    )
    assert act_rec.halted is False
    assert st.safety_state == "normal"


def test_mixer_safety_sensor_watchdog_and_condensation() -> None:
    """Pure tests for mechanical vs electronic sensor watchdog and condensation lockout."""
    mech_cfg = MixingValveConfig(id="m_mech", name="Mech", mixer_type=MIXER_TYPE_MECHANICAL, emitter_type="radiator")
    st = MixingValveRuntimeState()
    # Mechanical non-UFH idle -> not halted
    assert mixer_safety.evaluate_sensor_watchdog(mech_cfg, st, None, "stale", False, 0.0, False).halted is False
    # Mechanical non-UFH active -> halted, does not stop pumps
    act_m = mixer_safety.evaluate_sensor_watchdog(mech_cfg, st, None, "stale", False, 40.0, False)
    assert act_m.halted is True
    assert act_m.stop_pumps_reason is None

    elec_cfg = MixingValveConfig(
        id="m_el",
        name="Elec",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        supply_temp_sensor="sensor.sup",
        emitter_type=EMITTER_TYPE_UNDERFLOOR,
    )
    st_el = MixingValveRuntimeState()
    act_el = mixer_safety.evaluate_sensor_watchdog(elec_cfg, st_el, None, "unavailable", True, 0.0, False)
    assert act_el.halted is True
    assert act_el.stop_pumps_reason == "unavailable"
    assert mixer_safety.evaluate_sensor_watchdog(elec_cfg, st_el, 30.0, None, True, 0.0, False).halted is False
    assert st_el.safety_state == "normal"
    assert st_el.has_valid_supply is True

    # Condensation lockout & recovery
    c_act = mixer_safety.evaluate_condensation_guard(
        elec_cfg, st_el, "m_el", HVAC_MODE_COOL, {"m_el"}, {"m_el": 18.5}, True
    )
    assert c_act.halted is True
    assert c_act.local_setpoint_c == 18.5
    assert st_el.safety_state == "condensation_lockout"

    mixer_safety.evaluate_condensation_guard(
        elec_cfg, st_el, "m_el", HVAC_MODE_COOL, set(), {"m_el": 18.5}, True
    )
    assert st_el.safety_state == "normal"


def test_mixer_safety_inversion_overtemp_softstart_and_frozen() -> None:
    """Pure tests for anti-inversion, two-stage overtemp/lockout, soft-start, and frozen sensor."""
    cfg = MixingValveConfig(
        id="m1",
        name="UFH",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        supply_temp_sensor="sensor.sup",
        min_flow_temp=20.0,
        max_flow_temp=40.0,
        emergency_trip_offset_c=4.0,
        ufh_abs_trip_temp=48.0,
        emergency_trip_hold_s=30.0,
        soft_start_rate_c_per_15m=2.0,
    )
    st = MixingValveRuntimeState(valve_position_pct=0.0)

    # Anti-inversion: closed valve with rising temp above eff_max
    assert mixer_safety.evaluate_inversion_guard(cfg, st, HVAC_MODE_HEAT, 42.0, 40.0, 0.0).halted is False
    inv_act = mixer_safety.evaluate_inversion_guard(cfg, st, HVAC_MODE_HEAT, 46.0, 40.0, 60.0)
    assert inv_act.halted is True
    assert inv_act.notify_tag == "inversion_fault"
    assert st.safety_state == "inversion_fault"

    mixer_safety.reset_safety_state(st)

    # Pre-alarm (+2°C)
    pa = mixer_safety.evaluate_overtemp_guard(cfg, st, HVAC_MODE_HEAT, 42.5, 40.0, True, 100.0)
    assert pa.halted is True
    assert st.safety_state == "pre_alarm"

    # Overtemp hold -> emergency_trip -> rearm hysteresis (< 37.0) -> 3 trips manual_lockout
    for i in range(3):
        t0 = 200.0 + i * 200.0
        assert mixer_safety.evaluate_overtemp_guard(cfg, st, HVAC_MODE_HEAT, 45.0, 40.0, True, t0).halted is True
        assert st.safety_state == "pre_alarm"
        trip = mixer_safety.evaluate_overtemp_guard(cfg, st, HVAC_MODE_HEAT, 45.0, 40.0, True, t0 + 35.0)
        assert trip.halted is True
        if i < 2:
            assert st.safety_state == "emergency_trip"
            assert trip.notify_tag == "emergency_trip"
            # Still above rearm margin (37.0)
            assert mixer_safety.evaluate_overtemp_guard(cfg, st, HVAC_MODE_HEAT, 38.0, 40.0, True, t0 + 50.0).halted is True
            # Below rearm margin -> clears
            assert mixer_safety.evaluate_overtemp_guard(cfg, st, HVAC_MODE_HEAT, 36.0, 40.0, True, t0 + 60.0).halted is False
            assert st.safety_state == "normal"
        else:
            assert st.safety_state == "manual_lockout"
            assert trip.notify_tag == "manual_lockout"

    mixer_safety.reset_safety_state(st)

    # Soft-start ramp from cold slab (22°C, +2°C / 15m)
    assert mixer_safety.apply_soft_start_ramp(cfg, st, 38.0, 22.0, 0.0, True) == pytest.approx(24.0)
    assert mixer_safety.apply_soft_start_ramp(cfg, st, 38.0, 22.0, 900.0, True) == pytest.approx(26.0)
    assert mixer_safety.apply_soft_start_ramp(cfg, st, 25.0, 22.0, 0.0, True) == pytest.approx(25.0)
    assert st.soft_start_cap is None

    # Frozen sensor trip & recovery
    st.valve_position_pct = 80.0
    assert mixer_safety.evaluate_frozen_sensor_guard(cfg, st, 25.0, 35.0, 80.0, True, True, 0.0).halted is False
    frz = mixer_safety.evaluate_frozen_sensor_guard(
        cfg, st, 25.0, 35.0, 80.0, True, True, DEFAULT_MIXER_FROZEN_CHECK_S + 5.0
    )
    assert frz.halted is True
    assert frz.notify_tag == "frozen_sensor"
    assert st.safety_state == "sensor_fault"
    assert st._frozen_tripped is True
    # Recovery once delta >= min threshold
    rec = mixer_safety.evaluate_frozen_sensor_guard(
        cfg, st, 27.0, 35.0, 80.0, True, True, DEFAULT_MIXER_FROZEN_CHECK_S + 20.0
    )
    assert rec.halted is False
    assert st._frozen_tripped is False
    assert st.safety_state == "normal"


@pytest.mark.asyncio
async def test_mixer_actuators_pi_setpoint_valve_and_anti_seize() -> None:
    """Verify step_direct_pi, local keepalive, direct 0-10V/inversion/valve domain, and anti-seize."""
    hass = _FakeHass()
    hass.set_state("number.local_sp", "25.0", {"min": 20.0, "max": 45.0, "step": 0.5, "unit_of_measurement": "°C"})
    hass.set_state("number.direct_v", "0.0", {"min": 0.0, "max": 10.0, "step": 0.1})
    hass.set_state("valve.direct_v2", "0")

    cfg_local = MixingValveConfig(
        id="ml", name="Local", mixer_type=MIXER_TYPE_LOCAL_CONTROLLER, setpoint_entity="number.local_sp"
    )
    st_local = MixingValveRuntimeState()
    await mixer_actuators.async_send_local_setpoint(hass, cfg_local, st_local, 33.24, now=10.0)
    assert hass.calls[-1] == ("number", "set_value", {"entity_id": "number.local_sp", "value": 33.0})
    # Within keepalive and unchanged -> no call
    count_before = len(hass.calls)
    await mixer_actuators.async_send_local_setpoint(hass, cfg_local, st_local, 33.1, now=20.0)
    assert len(hass.calls) == count_before
    # After keepalive -> re-sent
    await mixer_actuators.async_send_local_setpoint(
        hass, cfg_local, st_local, 33.1, now=10.0 + DEFAULT_MIXER_KEEPALIVE_S
    )
    assert len(hass.calls) == count_before + 1

    # Direct PI deadband, rate limit, and COOL sign
    cfg_dir = MixingValveConfig(
        id="md",
        name="Direct",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        valve_entity="number.direct_v",
        valve_scale=VALVE_SCALE_VOLT,
        invert_output=True,
        pi_kp=10.0,
        pi_ki=0.05,
    )
    st_dir = MixingValveRuntimeState(valve_position_pct=20.0)
    assert mixer_actuators.step_direct_pi(cfg_dir, st_dir, 30.0, 29.8, 15.0, HVAC_MODE_HEAT) == 20.0
    pos_heat = mixer_actuators.step_direct_pi(cfg_dir, st_dir, 40.0, 25.0, 15.0, HVAC_MODE_HEAT)
    assert pos_heat == pytest.approx(20.0 + DEFAULT_MIXER_MAX_STEP_PCT)

    st_cool = MixingValveRuntimeState(valve_position_pct=0.0)
    pos_cool = mixer_actuators.step_direct_pi(cfg_dir, st_cool, 18.0, 22.0, 15.0, HVAC_MODE_COOL)
    assert pos_cool > 0.0

    # Inverted 0-10V output: 40% logical -> 60% -> 6.0V
    await mixer_actuators.async_send_direct_valve_position(hass, cfg_dir, st_dir, 40.0, force=True)
    assert hass.calls[-1] == ("number", "set_value", {"entity_id": "number.direct_v", "value": 6.0})
    # Anti-wear deadband suppresses small change
    c_before = len(hass.calls)
    await mixer_actuators.async_send_direct_valve_position(hass, cfg_dir, st_dir, 40.5, force=False)
    assert len(hass.calls) == c_before

    # Valve domain
    cfg_v = MixingValveConfig(
        id="mv", name="Valve", mixer_type=MIXER_TYPE_DIRECT_0_10V, valve_entity="valve.direct_v2"
    )
    st_v = MixingValveRuntimeState()
    await mixer_actuators.async_send_direct_valve_position(hass, cfg_v, st_v, 75.0, force=True)
    assert hass.calls[-1] == ("valve", "set_valve_position", {"entity_id": "valve.direct_v2", "position": 75})

    # Anti-seize opens to 100% then closes to 0%
    hass.calls.clear()
    await mixer_actuators.async_exercise_anti_seize(hass, {"mv": cfg_v}, {"mv": st_v}, duration_s=0.0)
    assert [c[2]["position"] for c in hass.calls] == [100, 0]
    assert st_v.status_reason == "IDLE - Anti-seize complete"
