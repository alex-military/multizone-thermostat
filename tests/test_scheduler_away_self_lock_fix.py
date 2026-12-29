"""Regression tests for scheduler Away/Sleep self-lock fix."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

sys.meta_path[:] = [
    f for f in sys.meta_path if f.__class__.__name__ != "HomeAssistantMockFinder"
]
for _mod_name in (
    "homeassistant.components.select",
    "homeassistant.components.number",
    "homeassistant.components.switch",
    "homeassistant.components.button",
    "homeassistant.components.sensor",
    "homeassistant.helpers.restore_state",
    "homeassistant.helpers.entity",
):
    if _mod_name in sys.modules and isinstance(sys.modules[_mod_name], MagicMock):
        del sys.modules[_mod_name]

from homeassistant.components.climate.const import HVACMode

from custom_components.multizone_thermostat.calendar_manager import CalendarManager
from custom_components.multizone_thermostat.const import (
    CONF_BOILER_MODE,
    CONF_PRESENCE_SENSOR,
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONES,
    GLOBAL_PRESET_AWAY,
    GLOBAL_PRESET_COMFORT,
    GLOBAL_PRESET_MANUAL,
    GLOBAL_PRESET_SLEEP,
    KEY_AUTO_NIGHT_MODE,
    KEY_GEOFENCING_TOGGLE,
    MODE_CENTRAL,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator


class _FakeClimate:
    def __init__(self, target: float = 20.0) -> None:
        self.hvac_mode = HVACMode.HEAT
        self._hvac_mode = HVACMode.HEAT
        self._target_temperature = target

    async def async_apply_internal_target(self, temp_c: float) -> None:
        self._target_temperature = float(temp_c)


def _make_coord(with_presence: bool = False):
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=None)
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.async_create_task = MagicMock(
        side_effect=lambda coro: coro.close() if hasattr(coro, "close") else MagicMock()
    )

    zone_names = ["Living Room", "Bedroom 1", "Bedroom 2"]
    entry = SimpleNamespace(
        entry_id="away_self_lock_entry",
        data={
            CONF_BOILER_MODE: MODE_CENTRAL,
            CONF_PRESENCE_SENSOR: "person.jerome" if with_presence else None,
            CONF_ZONES: [
                {CONF_ZONE_NAME: name, CONF_ZONE_TEMP_SENSOR: f"sensor.t_{i}"}
                for i, name in enumerate(zone_names, start=1)
            ],
        },
        options={},
    )
    coord = MultizoneCoordinator(hass, entry)
    coord.async_set_persistent_data = AsyncMock(
        side_effect=lambda k, v: coord._settings.__setitem__(k, v)
    )
    coord._async_save_presets_storage = AsyncMock()
    coord.schedule_manager.async_save_to_storage = AsyncMock()

    cids = {name: make_zone_entity_id(name) for name in zone_names}
    coord._climate_entities = {cid: _FakeClimate(20.0) for cid in cids.values()}

    # Configure distinct preset temperatures so Away vs Comfort is unmistakable
    zm = coord.zone_manager
    zm._presets_heat = {
        GLOBAL_PRESET_COMFORT: {
            cids["Living Room"]: {"target_temp": 20.5},
            cids["Bedroom 1"]: {"target_temp": 20.0},
            cids["Bedroom 2"]: {"target_temp": 20.0},
        },
        GLOBAL_PRESET_AWAY: {
            cids["Living Room"]: {"target_temp": 15.0},
            cids["Bedroom 1"]: {"target_temp": 15.0},
            cids["Bedroom 2"]: {"target_temp": 15.0},
        },
        GLOBAL_PRESET_SLEEP: {
            cids["Living Room"]: {"target_temp": 17.5},
            cids["Bedroom 1"]: {"target_temp": 17.0},
            cids["Bedroom 2"]: {"target_temp": 17.0},
        },
    }
    return coord, cids


@pytest.mark.asyncio
async def test_scheduler_away_majority_does_not_self_lock_across_ticks():
    """Scheduler syncing dominant_preset='away' must not treat its own sync as external Away."""
    coord, cids = _make_coord()
    sched = coord.schedule_manager
    living = cids["Living Room"]
    bed1 = cids["Bedroom 1"]
    bed2 = cids["Bedroom 2"]

    coord.zone_manager.set_global_preset(GLOBAL_PRESET_MANUAL)
    sched.scheduler_enabled = True
    sched.profiles["standard"] = {
        "name": "Standard",
        "baseline_preset": GLOBAL_PRESET_AWAY,
        "days": {
            "mon": {
                living: [{"start": "06:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
                bed1: [{"start": "18:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
                bed2: [{"start": "18:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
            }
        },
    }
    sched.active_profile = "standard"

    t0 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
    # Tick 1: Living=comfort (20.5), Bed1/Bed2=away baseline (15.0) -> dominant_preset='away'
    await sched.async_evaluate_schedule(t0)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)
    assert sched.schedule_overrides[bed1] == pytest.approx(15.0)
    assert sched.schedule_overrides[bed2] == pytest.approx(15.0)

    # Tick 2 & Tick 3: must NOT wipe schedule_overrides
    for minutes in (1, 2):
        await sched.async_evaluate_schedule(t0 + timedelta(minutes=minutes))
        assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
        assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True
        assert sched.schedule_overrides[living] == pytest.approx(20.5)
        assert sched.schedule_overrides[bed1] == pytest.approx(15.0)
        assert sched.schedule_overrides[bed2] == pytest.approx(15.0)

    # Later tick at 18:30: all 3 zones in comfort -> transitions back to 'comfort'
    t_evening = datetime(2026, 12, 28, 18, 30, tzinfo=timezone.utc)
    await sched.async_evaluate_schedule(t_evening)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_COMFORT
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_COMFORT) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)
    assert sched.schedule_overrides[bed1] == pytest.approx(20.0)
    assert sched.schedule_overrides[bed2] == pytest.approx(20.0)


@pytest.mark.asyncio
async def test_explicit_away_overrides_scheduler_and_manual_reset_recovers_cleanly():
    """Explicit async_set_global_preset('away') overrides immediately; Manual + clear recovers."""
    coord, cids = _make_coord()
    sched = coord.schedule_manager
    living = cids["Living Room"]
    bed1 = cids["Bedroom 1"]
    bed2 = cids["Bedroom 2"]

    coord.zone_manager.set_global_preset(GLOBAL_PRESET_MANUAL)
    sched.scheduler_enabled = True
    sched.profiles["standard"] = {
        "name": "Standard",
        "baseline_preset": GLOBAL_PRESET_AWAY,
        "days": {
            "mon": {
                living: [{"start": "06:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
                bed1: [{"start": "18:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
                bed2: [{"start": "18:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
            }
        },
    }
    sched.active_profile = "standard"

    t0 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
    await sched.async_evaluate_schedule(t0)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)

    # User explicitly selects Away even though scheduler already synced Away
    await coord.zone_manager.async_set_global_preset(GLOBAL_PRESET_AWAY)
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is False
    assert living not in sched.schedule_overrides
    assert coord._climate_entities[living]._target_temperature == pytest.approx(15.0)

    # Next tick preserves external Away
    await sched.async_evaluate_schedule(t0 + timedelta(minutes=1))
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.schedule_overrides == {}

    # User selects Manual and clears all overrides -> scheduler resumes without re-locking
    await coord.zone_manager.async_set_global_preset(GLOBAL_PRESET_MANUAL)
    await sched.async_clear_manual_override(now=t0 + timedelta(minutes=2))
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)

    await sched.async_evaluate_schedule(t0 + timedelta(minutes=3))
    assert sched.schedule_overrides[living] == pytest.approx(20.5)
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True


@pytest.mark.asyncio
async def test_geofencing_away_overrides_scheduler_synced_away():
    """Real geofencing not_home always overrides scheduler even when scheduler synced 'away'."""
    coord, cids = _make_coord(with_presence=True)
    sched = coord.schedule_manager
    living = cids["Living Room"]

    coord._settings[KEY_GEOFENCING_TOGGLE] = True
    coord.routine_manager._last_known_presence = "home"
    coord.zone_manager.set_global_preset(GLOBAL_PRESET_MANUAL)
    sched.scheduler_enabled = True
    sched.profiles["standard"] = {
        "name": "Standard",
        "baseline_preset": GLOBAL_PRESET_AWAY,
        "days": {
            "mon": {
                living: [{"start": "06:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
            }
        },
    }
    sched.active_profile = "standard"

    t0 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
    await sched.async_evaluate_schedule(t0)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)

    # Presence leaves home -> geofence Away overrides scheduler
    coord.routine_manager._last_known_presence = "not_home"
    await sched.async_evaluate_schedule(t0 + timedelta(minutes=1))
    assert sched.schedule_overrides == {}
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY


@pytest.mark.asyncio
async def test_auto_night_sleep_majority_does_not_self_lock_but_explicit_sleep_overrides():
    """With Auto-Night enabled, scheduler-synced 'sleep' keeps evaluating; explicit 'sleep' locks."""
    coord, cids = _make_coord()
    sched = coord.schedule_manager
    living = cids["Living Room"]
    bed1 = cids["Bedroom 1"]
    bed2 = cids["Bedroom 2"]

    coord._settings[KEY_AUTO_NIGHT_MODE] = True
    coord.zone_manager.set_global_preset(GLOBAL_PRESET_MANUAL)
    sched.scheduler_enabled = True
    sched.profiles["standard"] = {
        "name": "Standard",
        "baseline_preset": GLOBAL_PRESET_SLEEP,
        "days": {
            "mon": {
                living: [{"start": "06:00", "end": "22:00", "preset": GLOBAL_PRESET_COMFORT}],
            }
        },
    }
    sched.active_profile = "standard"

    t0 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
    # Tick 1: Living=comfort, Bed1/Bed2=sleep baseline -> dominant_preset='sleep'
    await sched.async_evaluate_schedule(t0)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_SLEEP
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_SLEEP) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)
    assert sched.schedule_overrides[bed1] == pytest.approx(17.0)
    assert sched.schedule_overrides[bed2] == pytest.approx(17.0)

    # Tick 2: must NOT self-lock
    await sched.async_evaluate_schedule(t0 + timedelta(minutes=1))
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_SLEEP) is True
    assert sched.schedule_overrides[living] == pytest.approx(20.5)

    # Explicit async_set_global_preset('sleep') with Auto-Night enabled overrides immediately
    await coord.zone_manager.async_set_global_preset(GLOBAL_PRESET_SLEEP)
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_SLEEP) is False
    assert sched.schedule_overrides == {}
    assert coord._climate_entities[living]._target_temperature == pytest.approx(17.5)

    # Next tick respects external Auto-Night Sleep
    await sched.async_evaluate_schedule(t0 + timedelta(minutes=2))
    assert sched.schedule_overrides == {}


@pytest.mark.asyncio
async def test_calendar_manager_respects_scheduler_synced_vs_external_away():
    """Calendar overrides apply when Away is scheduler-synced, and stay blocked when Away is external."""
    coord, cids = _make_coord()
    sched = coord.schedule_manager
    living = cids["Living Room"]
    cal_mgr = CalendarManager(coord)
    coord.calendar_manager = cal_mgr

    sched.scheduler_enabled = True
    sched.profiles["standard"] = {
        "name": "Standard",
        "baseline_preset": GLOBAL_PRESET_AWAY,
        "days": {},
    }
    sched.active_profile = "standard"

    t0 = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
    # Scheduler syncs global preset to 'away'
    await sched.async_evaluate_schedule(t0)
    assert coord.zone_manager.current_global_preset == GLOBAL_PRESET_AWAY
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is True

    # Calendar event with global temperature override applies because Away is scheduler-synced
    ev_now = [{"start": t0.isoformat(), "end": (t0 + timedelta(hours=1)).isoformat(), "summary": "21.5"}]
    await cal_mgr._async_process_calendar_events(ev_now, [], t0)
    assert cal_mgr.current_event_overrides.get(living) == pytest.approx(21.5)

    # Reset calendar and switch to external Away
    await cal_mgr._async_process_calendar_events([], [], t0 + timedelta(hours=2))
    await coord.zone_manager.async_set_global_preset(GLOBAL_PRESET_AWAY)
    assert sched.is_preset_scheduler_synced(GLOBAL_PRESET_AWAY) is False

    # Now calendar override must be blocked by external Away lock
    t_later = t0 + timedelta(hours=3)
    ev_later = [{"start": t_later.isoformat(), "end": (t_later + timedelta(hours=1)).isoformat(), "summary": "22.0"}]
    await cal_mgr._async_process_calendar_events(ev_later, [], t_later)
    assert living not in cal_mgr.current_event_overrides
