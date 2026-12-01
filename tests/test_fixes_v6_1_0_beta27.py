"""Regression tests for v6.1.0-beta.27 relay backend & autotuner fixes."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.autotune import PassiveAutotuneObserver
from custom_components.multizone_thermostat.boiler.relay_backend import RelayBoilerBackend
from custom_components.multizone_thermostat.plant_diagnostics.engine import PlantDiagnosticsEngine


def _make_coord(boiler_state_ref):
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.states.get = MagicMock(side_effect=lambda eid: boiler_state_ref["st"] if eid == "switch.caldaia" else None)

    coord = MagicMock()
    coord.hass = hass
    coord.zones = [{"name": "Salone"}]
    coord.boiler_mode = "relay"
    coord.enable_heat_pump = False
    coord.enable_gas_heater = True
    coord.master_hvac_mode = "heat"
    coord.is_dhw_active = False
    coord.record_diagnostic_event = MagicMock()
    coord.get_master_state = MagicMock(return_value=True)
    diag = PlantDiagnosticsEngine(coord)
    coord.plant_diagnostics = diag
    return hass, coord, diag


@pytest.mark.asyncio
async def test_relay_emergency_off_closes_boiler_runtime_tracking():
    """Master OFF / async_emergency_off must close _current_boiler_start once switch confirms OFF."""
    state_ref = {"st": SimpleNamespace(state="on", attributes={})}
    hass, coord, diag = _make_coord(state_ref)
    backend = RelayBoilerBackend(hass, coord, "switch.caldaia", 10.0, 10.0, 0.0)

    t = [1000.0]
    with patch("time.monotonic", side_effect=lambda: t[0]):
        await backend.async_update(100.0, "Salone", False)
        assert diag._current_boiler_start == 1000.0
        assert diag.is_any_generator_running() is True

        # Master turns OFF 30 minutes later: sends turn_off
        t[0] = 2800.0
        await backend.async_emergency_off()
        hass.services.async_call.assert_awaited_with(
            "switch", "turn_off", {"entity_id": "switch.caldaia"}, blocking=False
        )

        # Switch confirms OFF and orchestrator runs emergency_off tick while Master is OFF
        state_ref["st"] = SimpleNamespace(state="off", attributes={})
        t[0] = 2805.0
        await backend.async_emergency_off()
        assert diag._current_boiler_start is None
        assert diag.is_any_generator_running() is False
        assert backend._last_known_boiler_on is False
        assert backend._pending_command is None

        # Even 10 hours later while Master stays OFF, runtime must stay at 0.5h (not grow to 24.0h)
        t[0] = 2805.0 + 36000.0
        assert diag.get_boiler_daily_runtime_hours() == pytest.approx(0.5)


@pytest.mark.asyncio
async def test_relay_no_spurious_hold_off_or_hold_on_while_command_in_flight():
    """Rapid second-zone ticks before switch state confirms must not falsely report HOLD_OFF or HOLD_ON."""
    state_ref = {"st": SimpleNamespace(state="off", attributes={})}
    hass, coord, _diag = _make_coord(state_ref)
    backend = RelayBoilerBackend(hass, coord, "switch.caldaia", 10.0, 10.0, 0.0)
    backend._last_boiler_change = 100.0

    t = [2000.0]  # > 10 min since last change
    with patch("time.monotonic", side_effect=lambda: t[0]):
        # Zone 1 sends turn_on (pending command=("on", 2000.0))
        await backend.async_update(100.0, "Salone", False)
        assert "ON - Demand" in backend.status_reason
        assert hass.services.async_call.await_count == 1

        # Zone 2 updates 1ms later while HA switch state still shows "off"
        t[0] = 2000.001
        await backend.async_update(100.0, "Camera Matrimoniale", False)
        assert "HOLD_OFF" not in backend.status_reason
        assert "ON - Demand" in backend.status_reason
        assert hass.services.async_call.await_count == 1

        # Confirm boiler ON, then test rapid second tick while turn_off is in flight
        state_ref["st"] = SimpleNamespace(state="on", attributes={})
        t[0] = 2001.0
        await backend.async_update(100.0, "Salone", False)
        assert backend._pending_command is None

        hass.services.async_call.reset_mock()
        t[0] = 3000.0  # > 10 min min_cycle_on elapsed
        await backend.async_update(0.0, None, False)
        assert "OFF - Cycle ended" in backend.status_reason
        assert hass.services.async_call.await_count == 1

        t[0] = 3000.001
        await backend.async_update(0.0, None, False)
        assert "HOLD_ON" not in backend.status_reason
        assert "OFF - Cycle ended" in backend.status_reason
        assert hass.services.async_call.await_count == 1


def test_autotune_discards_short_truncated_cycle_under_180s():
    """Heating/cooling cycles truncated below 180s must be discarded cleanly."""
    tuner = PassiveAutotuneObserver("Camera Soppalco", required_cycles=3, mode="heat")
    t = 1000.0
    tuner.update(20.1, True, now=t)
    # Ramp for only 169s (< 180s)
    for offset, temp in ((30.0, 20.2), (65.0, 20.3), (100.0, 20.4), (135.0, 20.45), (169.0, 20.5)):
        tuner.update(temp, True, now=t + offset)
    tuner.update(20.5, False, now=t + 169.0)
    assert len(tuner.completed_cycles) == 0

    # Ramp >= 180s (210s) with 5+ samples -> accepted as cycle 1/3
    t2 = 2000.0
    tuner.update(20.1, True, now=t2)
    for offset, temp in ((35.0, 20.2), (75.0, 20.3), (120.0, 20.4), (170.0, 20.5), (210.0, 20.6)):
        tuner.update(temp, True, now=t2 + offset)
    tuner.update(20.6, False, now=t2 + 210.0)
    assert len(tuner.completed_cycles) == 1
