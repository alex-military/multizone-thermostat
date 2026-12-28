"""Regression tests for Issue #26: OpenTherm number setpoint keepalive & step quantization."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.boiler.opentherm_backend import (
    SETPOINT_KEEPALIVE_INTERVAL,
    OpenThermBoilerBackend,
)


def _make_env(
    *,
    entity_id: str = "number.boiler_selected_flow_temperature",
    initial_state: str = "5",
    attrs: dict | None = None,
    min_temp: float = 28.0,
    max_temp: float = 48.0,
    ch_switch: str | None = None,
    ch_state: str = "off",
):
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    states: dict[str, SimpleNamespace] = {
        entity_id: SimpleNamespace(
            state=initial_state,
            attributes=dict(attrs) if attrs is not None else {"min": 5, "max": 48, "step": 1},
        ),
    }
    if ch_switch:
        states[ch_switch] = SimpleNamespace(state=ch_state, attributes={})
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord.hass = hass
    coord.is_dhw_active = False
    coord.has_mixing_valve = False
    coord.weather_sensor_id = None
    coord.zones = []
    coord.get_persistent_data = MagicMock(return_value=0.0)

    backend = OpenThermBoilerBackend(
        hass,
        coord,
        entity_id,
        min_temp=min_temp,
        max_temp=max_temp,
        ch_switch=ch_switch,
    )
    return backend, hass, states


def _number_calls(hass) -> list[float]:
    return [
        c.args[2]["value"]
        for c in hass.services.async_call.call_args_list
        if c.args[0] == "number" and c.args[1] == "set_value"
    ]


@pytest.mark.asyncio
async def test_keepalive_refreshes_stable_integer_setpoint_every_45s():
    """EMS-ESP scenario: stable 38°C setpoint is refreshed every 45s without setting _pending_command."""
    backend, hass, states = _make_env(
        initial_state="5",
        attrs={"min": 5, "max": 48, "step": 1},
        min_temp=28.0,
        max_temp=48.0,
    )
    now = 1000.0
    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        # t=0: demand 50% -> 38.0°C (value changed: 5 -> 38)
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]
        assert backend._pending_command is not None

        # Confirmed by EMS-ESP as "38"
        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="38", attributes={"min": 5, "max": 48, "step": 1}
        )
        hass.services.async_call.reset_mock()

        # t=10, 20, 30, 40s: no refresh yet (and confirmation clears _pending_command)
        for offset in (10.0, 20.0, 30.0, 40.0):
            now = 1000.0 + offset
            await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == []
        assert backend._pending_command is None

        # t=45s: keepalive fires at 38.0 without overwriting _pending_command
        now = 1000.0 + SETPOINT_KEEPALIVE_INTERVAL
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]
        assert backend._pending_command is None

        # t=60s: silent
        hass.services.async_call.reset_mock()
        now = 1000.0 + 60.0
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == []

        # t=90s: second keepalive fires
        now = 1000.0 + 2 * SETPOINT_KEEPALIVE_INTERVAL
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]
        assert backend._pending_command is None


@pytest.mark.asyncio
async def test_post_restart_arms_keepalive_without_spurious_initial_send():
    """After restart when entity state already matches target, arm timer and refresh at 45s."""
    backend, hass, _ = _make_env(
        initial_state="38",
        attrs={"min": 5, "max": 48, "step": 1},
        min_temp=28.0,
        max_temp=48.0,
    )
    now = 5000.0
    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == []
        assert backend._last_setpoint_sent_time == now

        now += 40.0
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == []

        now += 5.0
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]


@pytest.mark.asyncio
async def test_step_quantization_prevents_10s_spam_and_handles_edge_cases():
    """Quantize target setpoint to entity step while gracefully handling missing/invalid/offset steps."""
    # step=1: 38.4 -> 38.0 (no spam at t=10s), 38.6 -> 39.0
    backend, hass, states = _make_env(
        initial_state="30",
        attrs={"min": 5, "max": 48, "step": 1},
        min_temp=28.0,
        max_temp=48.0,
    )
    now = 2000.0
    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        # 52% of 20°C + 28 = 38.4°C
        await backend.async_update(demand=52.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]

        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="38", attributes={"min": 5, "max": 48, "step": 1}
        )
        hass.services.async_call.reset_mock()
        now += 10.0
        await backend.async_update(demand=52.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == []

        # 53% of 20°C + 28 = 38.6°C -> 39.0
        now += 10.0
        await backend.async_update(demand=53.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [39.0]

    # step=0.5: 38.3 -> 38.5
    backend_half, hass_half, _ = _make_env(
        initial_state="30",
        attrs={"min": 20, "max": 60, "step": 0.5},
        min_temp=28.0,
        max_temp=48.0,
    )
    # 51.5% of 20 + 28 = 38.3°C
    await backend_half.async_update(demand=51.5, peak_zone="Casa", frost_emergency=False)
    assert _number_calls(hass_half) == [38.5]

    # Non-integer min + integer step: min=0.5, step=1.0, 38.4 -> 38.5
    backend_off, hass_off, _ = _make_env(
        initial_state="30",
        attrs={"min": 0.5, "max": 60.5, "step": 1.0},
        min_temp=28.0,
        max_temp=48.0,
    )
    await backend_off.async_update(demand=52.0, peak_zone="Casa", frost_emergency=False)
    assert _number_calls(hass_off) == [38.5]

    # Missing / None / 0 / invalid / bool step -> keep 1-decimal precision (38.4)
    for bad_attrs in ({}, {"step": None}, {"step": 0}, {"step": -1}, {"step": "bad"}, {"step": True}):
        backend_bad, hass_bad, _ = _make_env(
            initial_state="30",
            attrs=bad_attrs,
            min_temp=28.0,
            max_temp=48.0,
        )
        await backend_bad.async_update(demand=52.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass_bad) == [38.4]


@pytest.mark.asyncio
@pytest.mark.parametrize("use_ch_switch", [False, True])
async def test_no_keepalive_while_off(use_ch_switch: bool):
    """When demand is 0% (OFF), periodic keepalive must not fire even after 120s."""
    ch = "switch.ch" if use_ch_switch else None
    backend, hass, states = _make_env(
        initial_state="5",
        attrs={"min": 5, "max": 48, "step": 1},
        min_temp=28.0,
        max_temp=48.0,
        ch_switch=ch,
        ch_state="on",
    )
    now = 3000.0
    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        # First turn ON so _last_setpoint_sent_time is populated
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="38", attributes={"min": 5, "max": 48, "step": 1}
        )
        if ch:
            states[ch] = SimpleNamespace(state="on", attributes={})

        # Turn OFF
        now += 10.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        if ch:
            states[ch] = SimpleNamespace(state="off", attributes={})
            states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
                state="28", attributes={"min": 5, "max": 48, "step": 1}
            )
        else:
            states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
                state="5", attributes={"min": 5, "max": 48, "step": 1}
            )
        hass.services.async_call.reset_mock()

        # Advance 120s while OFF -> zero setpoint writes
        now += 120.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert _number_calls(hass) == []


@pytest.mark.asyncio
async def test_reignition_after_long_off_with_ch_switch_resends_identical_setpoint():
    """Turning back ON via ch_switch after >45s OFF at identical setpoint immediately re-pushes it."""
    backend, hass, states = _make_env(
        initial_state="30",
        attrs={"min": 5, "max": 48, "step": 1},
        min_temp=28.0,
        max_temp=48.0,
        ch_switch="switch.ch",
        ch_state="off",
    )
    now = 4000.0
    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="38", attributes={"min": 5, "max": 48, "step": 1}
        )
        states["switch.ch"] = SimpleNamespace(state="on", attributes={})

        # Off for 60s, setpoint kept at 38
        now += 10.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        states["switch.ch"] = SimpleNamespace(state="off", attributes={})
        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="28", attributes={"min": 5, "max": 48, "step": 1}
        )

        # Even if EMS-ESP still reports "38" when demand returns at 50% after 60s
        states["number.boiler_selected_flow_temperature"] = SimpleNamespace(
            state="38", attributes={"min": 5, "max": 48, "step": 1}
        )
        hass.services.async_call.reset_mock()
        now += 60.0
        await backend.async_update(demand=50.0, peak_zone="Casa", frost_emergency=False)
        assert _number_calls(hass) == [38.0]
        assert ("switch", "turn_on", {"entity_id": "switch.ch"}) in [
            c.args for c in hass.services.async_call.call_args_list
        ]
