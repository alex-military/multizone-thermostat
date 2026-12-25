"""Regression tests for OpenTherm anti-short-cycling (min_cycle_on / min_cycle_off)."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.boiler.opentherm_backend import OpenThermBoilerBackend
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator


def _make_backend_and_states(min_cycle_on: float = 5.0, min_cycle_off: float = 5.0):
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "number.ot_sp": SimpleNamespace(state="0.0", attributes={"min": 0.0, "max": 75.0}),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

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
        "number.ot_sp",
        min_temp=30.0,
        max_temp=70.0,
        min_cycle_on=min_cycle_on,
        min_cycle_off=min_cycle_off,
    )
    return backend, hass, coord, states


@pytest.mark.asyncio
async def test_opentherm_hold_on_hold_off_and_free_modulation():
    """Verify HOLD_ON, HOLD_OFF, and unrestricted modulation while running."""
    backend, hass, _, states = _make_backend_and_states(min_cycle_on=5.0, min_cycle_off=5.0)
    now = 10_000.0

    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        # 1. Cold start at t=0 -> 50% demand -> 50.0°C
        await backend.async_update(demand=50.0, peak_zone="Living", frost_emergency=False)
        assert backend._current_running_state is True
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(50.0)
        states["number.ot_sp"] = SimpleNamespace(state="50.0", attributes={"min": 0.0, "max": 75.0})

        # 2. Free modulation while ON at t=30s (< min_cycle_on): 25% -> 40.0°C, 80% -> 62.0°C
        now += 30.0
        await backend.async_update(demand=25.0, peak_zone="Living", frost_emergency=False)
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(40.0)
        states["number.ot_sp"] = SimpleNamespace(state="40.0", attributes={"min": 0.0, "max": 75.0})

        now += 15.0
        await backend.async_update(demand=80.0, peak_zone="Living", frost_emergency=False)
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(62.0)
        states["number.ot_sp"] = SimpleNamespace(state="62.0", attributes={"min": 0.0, "max": 75.0})

        # 3. Demand drops to 0% at t=60s (< 300s min_cycle_on) -> HOLD_ON at min_temp (30.0°C)
        now += 15.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend._current_running_state is True
        assert "HOLD_ON" in backend.status_reason
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(30.0)
        states["number.ot_sp"] = SimpleNamespace(state="30.0", attributes={"min": 0.0, "max": 75.0})

        # 4. At t=310s (>= 300s min_cycle_on) -> shuts off cleanly (0.0°C)
        now += 250.0
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend._current_running_state is False
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(0.0)
        states["number.ot_sp"] = SimpleNamespace(state="0.0", attributes={"min": 0.0, "max": 75.0})

        # 5. Demand returns at t=370s (60s < 300s min_cycle_off) -> HOLD_OFF stays at 0.0°C
        now += 60.0
        hass.services.async_call.reset_mock()
        await backend.async_update(demand=40.0, peak_zone="Living", frost_emergency=False)
        assert backend._current_running_state is False
        assert "HOLD_OFF" in backend.status_reason
        hass.services.async_call.assert_not_awaited()

        # 6. At t=620s (310s >= 300s min_cycle_off) -> ignites and modulates freely
        now += 250.0
        await backend.async_update(demand=40.0, peak_zone="Living", frost_emergency=False)
        assert backend._current_running_state is True
        assert "MODULATING" in backend.status_reason
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(46.0)


@pytest.mark.asyncio
async def test_opentherm_frost_dhw_and_emergency_off_bypass_holds():
    """Frost bypasses HOLD_OFF, DHW and emergency_off bypass HOLD_ON, and coordinator setters update timers."""
    backend, hass, coord, states = _make_backend_and_states(min_cycle_on=5.0, min_cycle_off=5.0)
    now = 20_000.0

    with patch("custom_components.multizone_thermostat.boiler.opentherm_backend.time.monotonic", side_effect=lambda: now):
        # Turn ON at t=0
        await backend.async_update(demand=50.0, peak_zone="Living", frost_emergency=False)
        states["number.ot_sp"] = SimpleNamespace(state="50.0", attributes={"min": 0.0, "max": 75.0})

        # DHW active at t=30s bypasses HOLD_ON -> immediate shutdown
        now += 30.0
        coord.is_dhw_active = True
        await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
        assert backend._current_running_state is False
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(0.0)
        states["number.ot_sp"] = SimpleNamespace(state="0.0", attributes={"min": 0.0, "max": 75.0})
        coord.is_dhw_active = False

        # Frost emergency at t=60s bypasses HOLD_OFF -> immediate ignition
        now += 30.0
        await backend.async_update(demand=60.0, peak_zone="Frost Emergency", frost_emergency=True)
        assert backend._current_running_state is True
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(30.0)
        states["number.ot_sp"] = SimpleNamespace(state="30.0", attributes={"min": 0.0, "max": 75.0})

        # async_emergency_off bypasses HOLD_ON and starts min_cycle_off dwell
        now += 20.0
        await backend.async_emergency_off()
        assert backend._current_running_state is False
        assert hass.services.async_call.await_args.args[2]["value"] == pytest.approx(0.0)
        states["number.ot_sp"] = SimpleNamespace(state="0.0", attributes={"min": 0.0, "max": 75.0})

        now += 30.0
        await backend.async_update(demand=50.0, peak_zone="Living", frost_emergency=False)
        assert backend._current_running_state is False
        assert "HOLD_OFF" in backend.status_reason

    # Dynamic coordinator setters forward to OpenTherm backend
    fake_coord = SimpleNamespace(_min_cycle_on=5.0, _min_cycle_off=5.0, boiler_backend=backend, heat_pump_backend=None)
    MultizoneCoordinator.set_min_cycle_on(fake_coord, 12.0)
    MultizoneCoordinator.set_min_cycle_off(fake_coord, 8.0)
    assert backend._min_cycle_on == pytest.approx(12.0)
    assert backend._min_cycle_off == pytest.approx(8.0)
