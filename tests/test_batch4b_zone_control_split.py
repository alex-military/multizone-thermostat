"""Unit tests for Batch 4b split: zone_control/ helpers."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_SPLIT_CLIMATE,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_VALVES,
    CONF_ZONE_WINDOW_SENSOR,
    KEY_WEATHER_CURVE,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.zone_control import (
    DHW_INTEGRAL_HOLD_MAX_SECONDS,
    check_sensor_freshness,
    compute_heat_pid_target,
    compute_relay_weather_ff,
    detect_zone_actuator_type,
    find_zone_config,
    get_outdoor_temp_c,
    is_zone_window_open,
    update_dhw_hold_transition,
)
from custom_components.multizone_thermostat.zone_controller import ZoneController


def test_zone_controller_dhw_constant_preserved() -> None:
    assert ZoneController.DHW_INTEGRAL_HOLD_MAX_SECONDS == DHW_INTEGRAL_HOLD_MAX_SECONDS == 900.0


def test_sensor_reader_helpers() -> None:
    cid = make_zone_entity_id("Living")
    zones = [
        {
            CONF_ZONE_NAME: "Living",
            "climate_id": cid,
            CONF_ZONE_WINDOW_SENSOR: "binary_sensor.win_living",
            CONF_ZONE_VALVES: ["number.v1"],
            CONF_ZONE_CLIMATES: ["climate.trv1"],
        },
        {
            CONF_ZONE_NAME: "Bed",
            "climate_id": make_zone_entity_id("Bed"),
            CONF_ZONE_SWITCHES: ["switch.bed"],
            CONF_ZONE_SPLIT_CLIMATE: "climate.split_bed",
        },
    ]
    assert find_zone_config(zones, cid) is zones[0]
    assert find_zone_config(zones, "climate.missing") is None

    states = {
        "binary_sensor.win_living": SimpleNamespace(state="on"),
        "weather.home": SimpleNamespace(
            domain="weather",
            entity_id="weather.home",
            state="cloudy",
            attributes={"temperature": 4.0, "temperature_unit": "°C"},
        ),
    }
    hass = SimpleNamespace(
        states=SimpleNamespace(get=lambda eid: states.get(eid)),
        config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C")),
    )
    coord = SimpleNamespace(
        weather_sensor_id="weather.home",
        zone_manager=SimpleNamespace(_pre_window_state={}),
        _climate_entities={},
    )
    assert is_zone_window_open(hass, coord, zones, cid) is True
    assert get_outdoor_temp_c(hass, coord) == 4.0
    coord.weather_sensor_id = "none"
    assert get_outdoor_temp_c(hass, coord) is None

    assert detect_zone_actuator_type(zones, cid, "heat") == "mixed"
    assert detect_zone_actuator_type(zones, make_zone_entity_id("Bed"), "cool") == "split"
    assert detect_zone_actuator_type(zones, "climate.unknown", "cool") == "split"

    last_seen: dict[str, float] = {}
    last_rep: dict[str, object] = {}
    st = SimpleNamespace(last_reported=datetime.now(timezone.utc))
    assert check_sensor_freshness(hass, coord, zones, cid, 20.5, st, last_seen, last_rep) is True
    assert check_sensor_freshness(hass, coord, zones, cid, 20.5, st, last_seen, last_rep) is True


def test_dhw_hold_transition_short_vs_prolonged() -> None:
    p1 = MagicMock()
    pids = {"climate.z1": p1}
    post_check: set[str] = set()

    # DHW starts
    was_dhw, started = update_dhw_hold_transition(False, True, None, 100.0, pids, post_check)
    assert was_dhw is True and started == 100.0

    # Short draw (300s <= 900s) -> bumpless hold (preserve_integral=True)
    was_dhw, started = update_dhw_hold_transition(True, False, 100.0, 400.0, pids, post_check)
    assert was_dhw is False and started is None
    assert "climate.z1" in post_check
    p1.clear_samples.assert_called_with(preserve_integral=True)

    # Prolonged draw (1200s > 900s) -> reset integral (preserve_integral=False)
    p1.clear_samples.reset_mock()
    was_dhw, started = update_dhw_hold_transition(True, False, 100.0, 1300.0, pids, post_check)
    assert was_dhw is False and started is None
    assert post_check == set()
    p1.clear_samples.assert_called_with(preserve_integral=False)


def test_compute_heat_pid_target_and_relay_weather_ff() -> None:
    tm = SimpleNamespace(
        thermal_inertia=0.6,
        heating_rate=1.0,
        get_weather_multiplier=lambda manual_base_curve: manual_base_curve,
    )
    pid_ctrl = SimpleNamespace(_pid=SimpleNamespace(integral=10.0, last_slope=0.5 / 3600.0))
    post_check = {"climate.z1"}
    bypass: set[str] = set()

    pid_target, offset = compute_heat_pid_target(
        "climate.z1", 21.0, 20.4, 20.6, tm, pid_ctrl, post_check, bypass
    )
    assert "climate.z1" not in post_check
    assert pid_target < 21.0
    assert offset == pytest.approx(21.0 - pid_target, abs=0.002)

    # Bypass latches when integral <= 0 and between effective_target and target
    pid_ctrl._pid.integral = 0.0
    pid_target_b, offset_b = compute_heat_pid_target(
        "climate.z1", 21.0, 20.4, 20.6, tm, pid_ctrl, set(), bypass
    )
    assert "climate.z1" in bypass
    assert pid_target_b == 21.0 and offset_b == 0.0

    # Weather FF for relay plant vs modulating plant vs overheat
    hass = SimpleNamespace(
        states=SimpleNamespace(
            get=lambda eid: SimpleNamespace(
                state="0.0", attributes={"unit_of_measurement": "°C"}
            )
            if eid == "sensor.out"
            else None
        ),
        config=SimpleNamespace(units=SimpleNamespace(temperature_unit="°C")),
    )
    coord = SimpleNamespace(
        is_modulating_plant=False,
        weather_sensor_id="sensor.out",
        get_persistent_data=lambda key, default=0.0: 3.0 if key == KEY_WEATHER_CURVE else default,
    )
    # delta_t = 20.4 - 0 = 20.4 * 3 = 61.2 -> capped at 40.0
    assert compute_relay_weather_ff(hass, coord, tm, 19.0, 20.4) == 40.0
    # Overheat taper at -0.25 below effective_target -> 50%
    assert compute_relay_weather_ff(hass, coord, tm, 20.15, 20.4) == pytest.approx(20.0, abs=0.1)
    # Overheat >= 0 -> 0.0
    assert compute_relay_weather_ff(hass, coord, tm, 20.5, 20.4) == 0.0
    # Modulating plant -> 0.0
    coord.is_modulating_plant = True
    assert compute_relay_weather_ff(hass, coord, tm, 19.0, 20.4) == 0.0
