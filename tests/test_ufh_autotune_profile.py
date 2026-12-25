"""Regression tests for Underfloor Heating (UFH) Smart PID autotuner profile."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from custom_components.multizone_thermostat.autotune import PassiveAutotuneObserver
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_NAME,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.zone_controller import ZoneController


def test_ufh_simc_bounds_and_fancoil_parity():
    """Underfloor emitter uses calm SIMC bounds while fancoil matches radiator."""
    L = 180.0
    slope = 0.0004

    rad = PassiveAutotuneObserver._derive_pid_from_fopdt(L, slope, emitter_type="radiator")
    fan = PassiveAutotuneObserver._derive_pid_from_fopdt(L, slope, emitter_type="fancoil")
    ufh = PassiveAutotuneObserver._derive_pid_from_fopdt(L, slope, emitter_type="underfloor")

    assert fan == rad
    assert rad[0] > 60.0

    ufh_kp, ufh_ki, ufh_kd = ufh
    assert 10.0 <= ufh_kp <= 60.0
    assert ufh_ki <= 0.02
    # Ti >= 2400s -> ufh_kp / ufh_ki >= 2400 (allowing 5-decimal rounding on ki)
    assert ufh_ki <= (ufh_kp / 2400.0) + 1e-5
    assert ufh_kd <= 500.0


def test_zone_controller_wires_emitter_type_to_autotuners():
    """ZoneController initializes heat and cool autotuners with zone emitter_type."""
    hass = MagicMock()
    coord = MagicMock()
    coord.zones = [
        {CONF_ZONE_NAME: "Living UFH", CONF_ZONE_EMITTER_TYPE: "underfloor"},
        {CONF_ZONE_NAME: "Bath Default"},
    ]

    zc = ZoneController(hass, coord)
    ufh_id = make_zone_entity_id("Living UFH")
    def_id = make_zone_entity_id("Bath Default")

    assert zc.get_autotuner(ufh_id, mode="heat").emitter_type == "underfloor"
    assert zc.get_autotuner(ufh_id, mode="cool").emitter_type == "underfloor"
    assert zc.get_autotuner(def_id, mode="heat").emitter_type == "radiator"
    assert zc.get_autotuner(def_id, mode="cool").emitter_type == "radiator"


def test_ufh_weekly_ema_caps_kp_and_ki():
    """Weekly EMA refinement on an underfloor observer never exceeds UFH Kp/Ki caps."""
    obs = PassiveAutotuneObserver("climate.ufh_room", required_cycles=3, mode="heat", emitter_type="underfloor")
    obs.state = obs.STATE_COMPLETED
    obs._learned_kp = 58.0
    obs._learned_ki = 0.0195
    obs._learned_kd = 300.0
    obs._baseline_kp = 55.0
    obs._baseline_ki = 0.019
    obs._baseline_kd = 300.0
    obs.last_weekly_update = 1_000.0

    obs.weekly_candidates = [
        {"Kp": 200.0, "Ki": 0.10, "Kd": 450.0},
        {"Kp": 220.0, "Ki": 0.12, "Kd": 460.0},
        {"Kp": 210.0, "Ki": 0.11, "Kd": 455.0},
    ]

    now_wall = 1_000.0 + obs.WEEKLY_INTERVAL_SECONDS + 60.0
    obs._update_weekly_learning(
        current_temp=21.0,
        is_active=False,
        now_mono=50_000.0,
        wall_time=now_wall,
        demand=0.0,
        cooling_rate=0.05,
    )

    assert obs._learned_kp <= obs.UFH_MAX_AUTOTUNE_KP
    assert obs._learned_ki <= obs.UFH_MAX_AUTOTUNE_KI
    assert obs.kp <= 60.0
    assert obs.ki <= 0.02
