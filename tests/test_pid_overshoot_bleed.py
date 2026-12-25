"""Regression tests for PID overshoot integral bleed and Scheduler save toast (beta)."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from custom_components.multizone_thermostat.pid import PID
from custom_components.multizone_thermostat.pid_wrapper import MultizonePID

ROOT_DIR = Path(__file__).resolve().parent.parent
WWW_DIR = ROOT_DIR / "custom_components" / "multizone_thermostat" / "www"


def test_steady_state_and_minor_overshoot_preserve_integral():
    """Error at 0.0, -0.1, or -0.25 (below hot_tolerance=0.3) must NOT trigger overshoot bleed."""
    for err_temp in (20.0, 20.1, 20.25):
        pid = PID(kp=30.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, hot_tolerance=0.3)
        pid.calc(20.0, 20.0, input_time=0.0, last_input_time=None)
        pid.integral = 40.0
        pid.calc(err_temp, 20.0, input_time=60.0, last_input_time=0.0)
        assert pid.integral == pytest.approx(40.0)


def test_camera_soppalco_overshoot_bleed_drops_demand_promptly():
    """Camera Soppalco scenario: I=67.6%, current=22.1, target=21.5 drops to 0% within <= 120s."""
    pid = PID(kp=33.22, ki=0.0311, kd=500.0, out_min=0.0, out_max=100.0, hot_tolerance=0.3)
    pid.calc(21.1, 21.5, input_time=0.0, last_input_time=None)
    pid.integral = 67.6

    out = 100.0
    for step in range(1, 13):  # 12 * 10s = 120s
        t = step * 10.0
        out, updated = pid.calc(22.1, 21.5, input_time=t, last_input_time=t - 10.0)
        assert updated is True

    assert out == pytest.approx(0.0)


def test_low_ki_underfloor_overshoot_bleed_drops_demand_promptly():
    """Low-Ki underfloor scenario (Ki=0.002, I=60%, error=-0.6) drops to 0% within <= 180s."""
    pid = PID(kp=20.0, ki=0.002, kd=0.0, out_min=0.0, out_max=100.0, hot_tolerance=0.3)
    pid.calc(20.0, 20.0, input_time=0.0, last_input_time=None)
    pid.integral = 60.0

    out = 100.0
    for step in range(1, 19):  # 18 * 10s = 180s
        t = step * 10.0
        out, _ = pid.calc(20.6, 20.0, input_time=t, last_input_time=t - 10.0)

    assert out == pytest.approx(0.0)


def test_overshoot_bleed_is_dt_invariant():
    """With Ki=0, 6 steps of 10s bleed identically to 1 step of 60s."""
    pid_10s = PID(kp=20.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, hot_tolerance=0.3)
    pid_10s.calc(20.0, 20.0, input_time=0.0, last_input_time=None)
    pid_10s.integral = 50.0
    for step in range(1, 7):
        t = step * 10.0
        pid_10s.calc(20.6, 20.0, input_time=t, last_input_time=t - 10.0)

    pid_60s = PID(kp=20.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, hot_tolerance=0.3)
    pid_60s.calc(20.0, 20.0, input_time=0.0, last_input_time=None)
    pid_60s.integral = 50.0
    pid_60s.calc(20.6, 20.0, input_time=60.0, last_input_time=0.0)

    assert pid_10s.integral == pytest.approx(pid_60s.integral, rel=1e-6)


def test_cooling_mode_overshoot_bleed():
    """Cooling mode (current=23.4 < target=24.0) mirrors error and bleeds positive integral."""
    wrapper = MultizonePID(kp=20.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, action="cool")
    with patch("time.monotonic", return_value=1000.0):
        wrapper.update_sensor_timestamp()
        wrapper.calc(24.0, 24.0)
    wrapper._pid.integral = 60.0

    with patch("time.monotonic", return_value=1120.0):
        wrapper.update_sensor_timestamp()
        demand = wrapper.calc(23.4, 24.0)

    assert wrapper._pid.integral < 20.0
    assert demand == pytest.approx(0.0)


def test_scheduler_card_bundles_include_save_toast_feedback():
    """Built JS bundles must include save toast keys, helper, and error handling."""
    for bundle_name in ("multizone-thermostat-card.js", "multizone-thermostat-card-v24.js"):
        content = (WWW_DIR / bundle_name).read_text(encoding="utf-8")
        assert "sched_save_ok" in content
        assert "sched_save_err" in content
        assert "_showSaveToast" in content
        assert "save_schedule_profile failed" in content
