"""Regression tests for v6.1.0-beta.28 PID overshoot unwind & OpenTherm fault filter fixes."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from custom_components.multizone_thermostat.pid import PID
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import get_opentherm_diagnostics


def test_pid_positive_integral_unwinds_during_slight_overshoot():
    """Verify positive steady-state integral unwinds cleanly to 0 during +0.1C overshoot even when P+I <= 0."""
    pid = PID(kp=30.0, ki=0.005, kd=0.0, out_min=0.0, out_max=100.0)
    # Seed initial state at setpoint 19.4 with steady-state integral = 1.4%
    pid.calc(19.4, 19.4, input_time=1000.0, last_input_time=None)
    pid.integral = 1.4

    # Temperature rises to 19.5 (+0.1C overshoot): P = -3.0%, I = +1.4%, pre_output = -1.6% <= 0
    # Over 30 min (6 steps x 300s), delta_i = 0.005 * (-0.1) * 300 = -0.15% per step -> must unwind to 0.0
    for step in range(1, 15):
        t = 1000.0 + step * 300.0
        out, _ = pid.calc(19.5, 19.4, input_time=t, last_input_time=t - 300.0)
        assert out == pytest.approx(0.0)

    assert pid.integral == pytest.approx(0.0)

    # Returning back to exact setpoint 19.4 must output 0.0% (not jump back to 1.4%)
    out_return, _ = pid.calc(19.4, 19.4, input_time=1000.0 + 15 * 300.0, last_input_time=1000.0 + 14 * 300.0)
    assert out_return == pytest.approx(0.0)

    # Verify upper saturation anti-windup still blocks positive growth when pre_output >= out_max
    pid_sat = PID(kp=120.0, ki=0.1, kd=0.0, out_min=0.0, out_max=100.0)
    pid_sat.calc(19.0, 20.0, input_time=100.0, last_input_time=None)
    pid_sat.integral = 10.0
    pid_sat.calc(19.0, 20.0, input_time=200.0, last_input_time=100.0)
    assert pid_sat.integral <= 10.0


def test_opentherm_empty_and_benign_fault_states_do_not_trigger_alarm():
    """Empty/whitespace/benign OpenTherm fault states must not trigger false fault alarms."""
    for benign in ("", "   ", "0", "0.0", "no error", "no_fault", "normal", "clear", "ok", "healthy"):
        hass = MagicMock()
        states_map = {
            "climate.boiler_ot": SimpleNamespace(
                state="heat",
                attributes={"current_temperature": 40.0, "fault_code": "   "},
            ),
            "sensor.boiler_fault_code": SimpleNamespace(state=benign, attributes={}),
        }
        hass.states.get = MagicMock(side_effect=lambda eid, sm=states_map: sm.get(eid))

        reg_entries = [
            SimpleNamespace(entity_id="climate.boiler_ot", device_id="dev_ot", config_entry_id="cfg_ot", domain="climate", original_device_class=None, device_class=None),
            SimpleNamespace(entity_id="sensor.boiler_fault_code", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
        ]
        ent_reg = MagicMock()
        ent_reg.async_get = MagicMock(return_value=reg_entries[0])

        coord = MagicMock()
        coord.opentherm_entity = "climate.boiler_ot"
        coord.dhw_active_sensor = None

        with (
            patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
            patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
            patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
        ):
            diag = get_opentherm_diagnostics(coord, hass)

        assert diag["fault_active"] is False, f"False fault triggered for state={benign!r}"
        assert diag["fault_code"] is None

    # Real fault code still triggers properly
    hass = MagicMock()
    states_map = {
        "climate.boiler_ot": SimpleNamespace(state="heat", attributes={"current_temperature": 40.0}),
        "sensor.boiler_fault_code": SimpleNamespace(state=" E12 ", attributes={}),
    }
    hass.states.get = MagicMock(side_effect=lambda eid: states_map.get(eid))
    reg_entries = [
        SimpleNamespace(entity_id="climate.boiler_ot", device_id="dev_ot", config_entry_id="cfg_ot", domain="climate", original_device_class=None, device_class=None),
        SimpleNamespace(entity_id="sensor.boiler_fault_code", device_id="dev_ot", config_entry_id="cfg_ot", domain="sensor", original_device_class=None, device_class=None),
    ]
    ent_reg = MagicMock()
    ent_reg.async_get = MagicMock(return_value=reg_entries[0])
    coord = MagicMock()
    coord.opentherm_entity = "climate.boiler_ot"
    coord.dhw_active_sensor = None

    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch("homeassistant.helpers.entity_registry.async_entries_for_device", return_value=reg_entries),
        patch("homeassistant.helpers.entity_registry.async_entries_for_config_entry", return_value=reg_entries, create=True),
    ):
        diag_fault = get_opentherm_diagnostics(coord, hass)

    assert diag_fault["fault_active"] is True
    assert diag_fault["fault_code"] == "E12"
