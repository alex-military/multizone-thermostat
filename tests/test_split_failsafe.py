"""Regression tests for SplitZoneManager fail-safe state checks, command retries, and frost priority."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.const import (
    CONF_ZONE_NAME,
    CONF_ZONE_SPLIT_CLIMATE,
    CONF_ZONE_SPLIT_ROLE,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    SPLIT_ROLE_HEAT_COOL,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.split.split_controller import SplitZoneManager


def _make_split_manager(split_state="heat"):
    hass = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state=split_state, attributes={}))

    coord = MagicMock()
    coord.zones = [
        {
            CONF_ZONE_NAME: "Salotto",
            CONF_ZONE_SPLIT_CLIMATE: "climate.split_salotto",
            CONF_ZONE_SPLIT_ROLE: SPLIT_ROLE_HEAT_COOL,
        }
    ]
    coord.get_master_state.return_value = True
    coord.get_persistent_data.side_effect = lambda key, default=None: default
    coord.frost_protection = None
    coord.anti_frost = None

    mgr = SplitZoneManager(hass, coord)
    cid = make_zone_entity_id("Salotto")
    mgr._split_active_states[cid] = True
    return hass, coord, mgr, cid


def test_split_unavailable_does_not_suppress_hydronics():
    """If split entity is unavailable or unknown, hydronic demand must not be suppressed."""
    hass, _, mgr, cid = _make_split_manager("unavailable")
    assert mgr.should_suppress_hydronic_demand(cid) is False

    hass.states.get.return_value = SimpleNamespace(state="unknown", attributes={})
    assert mgr.should_suppress_hydronic_demand(cid) is False


def test_split_off_after_grace_period_does_not_suppress_hydronics():
    """If split remains off past command grace period, hydronics must not stay suppressed."""
    _, _, mgr, cid = _make_split_manager(HVAC_MODE_OFF)
    mgr._last_split_commands[cid] = {"mode": HVAC_MODE_HEAT, "target": 21.0}
    mgr._last_command_timestamps[cid] = 100.0

    # Within 30s grace period -> still suppressed while waiting for state update
    with patch("time.monotonic", return_value=110.0):
        assert mgr.should_suppress_hydronic_demand(cid) is True

    # Past 30s grace period -> fail-safe, stop suppressing and clear cached command
    with patch("time.monotonic", return_value=135.0):
        assert mgr.should_suppress_hydronic_demand(cid) is False
        assert cid not in mgr._last_split_commands


def test_split_frost_emergency_overrides_hydronic_suppression():
    """Active frost emergency on a zone must never be suppressed by an active split."""
    _, coord, mgr, cid = _make_split_manager("heat")
    assert mgr.should_suppress_hydronic_demand(cid) is True

    coord.frost_protection = MagicMock()
    coord.frost_protection.is_zone_in_frost_emergency = MagicMock(return_value=True)
    assert mgr.should_suppress_hydronic_demand(cid) is False


@pytest.mark.asyncio
async def test_split_sync_retries_when_service_call_fails():
    """Failed service call must not cache command so the next sync retries."""
    hass, _, mgr, cid = _make_split_manager("off")
    hass.services.async_call = AsyncMock(side_effect=RuntimeError("HA service error"))

    await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 21.0)
    assert cid not in mgr._last_split_commands

    # Next attempt succeeds and caches command
    hass.services.async_call = AsyncMock()
    await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 21.0)
    assert mgr._last_split_commands[cid] == {"mode": HVAC_MODE_HEAT, "target": 21.0}
    assert hass.services.async_call.await_count == 2


@pytest.mark.asyncio
async def test_cold_start_already_off_sends_no_command():
    """Cold start / reload with split already off in HA must send 0 service calls and populate cache."""
    hass, _, mgr, cid = _make_split_manager(HVAC_MODE_OFF)
    hass.states.get.return_value = SimpleNamespace(state=HVAC_MODE_OFF, attributes={"temperature": 22})
    assert cid not in mgr._last_split_commands

    await mgr.async_sync_split(cid, HVAC_MODE_OFF, None)
    await mgr.async_sync_split(cid, HVAC_MODE_OFF, 20.2)

    hass.services.async_call.assert_not_awaited()
    assert mgr._last_split_commands[cid] == {"mode": HVAC_MODE_OFF, "target": None}


@pytest.mark.asyncio
async def test_target_change_while_off_sends_no_command():
    """Changing zone target while split stays off must send 0 service calls."""
    hass, _, mgr, cid = _make_split_manager(HVAC_MODE_OFF)
    hass.states.get.return_value = SimpleNamespace(state=HVAC_MODE_OFF, attributes={"temperature": 22})

    await mgr.async_update_zone_split(cid, current_temp=19.0, target_temp=20.0, zone_hvac_mode=HVAC_MODE_HEAT)
    await mgr.async_update_zone_split(cid, current_temp=19.0, target_temp=22.0, zone_hvac_mode=HVAC_MODE_HEAT)

    hass.services.async_call.assert_not_awaited()
    assert mgr._last_split_commands[cid] == {"mode": HVAC_MODE_OFF, "target": None}


@pytest.mark.asyncio
async def test_set_local_manual_off_avoids_redundant_and_duplicate_off():
    """set_local_manual_on(False) sends 0 calls if already off, and 1 total if turning off from heat."""
    hass, _, mgr, cid = _make_split_manager(HVAC_MODE_OFF)
    created_coros = []

    def _capture_task(coro):
        created_coros.append(coro)
        return MagicMock()

    hass.async_create_task = MagicMock(side_effect=_capture_task)
    mgr._local_split_manual_on[cid] = False
    mgr._split_active_states[cid] = False

    # Already off in HA -> no OFF task scheduled
    mgr.set_local_manual_on(cid, False)
    assert len(created_coros) == 0
    assert mgr._last_split_commands[cid] == {"mode": HVAC_MODE_OFF, "target": None}

    # Currently heat in HA -> 1 OFF task scheduled; immediate async_sync_split within cooldown skips duplicate
    hass.states.get.return_value = SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"temperature": 22})
    mgr._local_split_manual_on[cid] = True
    mgr._split_active_states[cid] = True
    with patch("time.monotonic", return_value=200.0):
        mgr.set_local_manual_on(cid, False)
    assert len(created_coros) == 1
    await created_coros[0]
    assert hass.services.async_call.await_count == 1

    # HA state hasn't updated yet (still reports heat), immediate sync within cooldown must not send duplicate OFF
    with patch("time.monotonic", return_value=201.0):
        await mgr.async_sync_split(cid, HVAC_MODE_OFF, None)
    assert hass.services.async_call.await_count == 1


@pytest.mark.asyncio
async def test_active_split_respects_step_and_sends_only_changed_calls():
    """Active split rounds to target_temp_step, skips matching setpoint, and omits redundant set_hvac_mode."""
    hass, _, mgr, cid = _make_split_manager(HVAC_MODE_HEAT)
    hass.states.get.return_value = SimpleNamespace(
        state=HVAC_MODE_HEAT,
        attributes={"temperature": 22, "target_temp_step": 1.0},
    )

    # 21.7 rounds to 22.0 with step 1.0 -> already matches HA state (heat @ 22) -> 0 calls
    await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 21.7)
    hass.services.async_call.assert_not_awaited()
    assert mgr._last_split_commands[cid] == {"mode": HVAC_MODE_HEAT, "target": 21.7}

    # 23.0 differs from 22 -> ONLY set_temperature(23.0), no set_hvac_mode
    await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 23.0)
    assert hass.services.async_call.await_count == 1
    call_args = hass.services.async_call.await_args_list[0].args
    assert call_args[0] == "climate"
    assert call_args[1] == "set_temperature"
    assert call_args[2]["temperature"] == 23.0


@pytest.mark.asyncio
async def test_rapid_duplicate_active_call_within_cooldown_skipped():
    """If HA state hasn't updated to heat yet, immediate duplicate call within cooldown must be suppressed."""
    hass, _, mgr, cid = _make_split_manager(HVAC_MODE_OFF)
    hass.states.get.return_value = SimpleNamespace(state=HVAC_MODE_OFF, attributes={"temperature": 20})

    with patch("time.monotonic", return_value=300.0):
        await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 22.0)
    assert hass.services.async_call.await_count == 2  # set_hvac_mode + set_temperature

    # State still shows off 1s later -> suppressed within COMMAND_MIN_INTERVAL_SEC
    with patch("time.monotonic", return_value=301.0):
        await mgr.async_sync_split(cid, HVAC_MODE_HEAT, 22.0)
    assert hass.services.async_call.await_count == 2
