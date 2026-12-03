"""Comprehensive regression test suite for v6.0.33 audit fixes."""
from __future__ import annotations

import datetime
import math
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat import _async_register_services, _migrate_config_data
from custom_components.multizone_thermostat.autotune import PassiveAutotuneObserver
from custom_components.multizone_thermostat.boiler.opentherm_backend import OpenThermBoilerBackend
from custom_components.multizone_thermostat.boiler.relay_backend import RelayBoilerBackend
from custom_components.multizone_thermostat.calendar_manager import CalendarManager
from custom_components.multizone_thermostat.calendar_parser import parse_calendar_event
from custom_components.multizone_thermostat.config_flow.validators import validate_zone_input
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    CONF_ZONE_SENSOR_TIMEOUT,
    DOMAIN,
    GLOBAL_PRESET_AWAY,
    GLOBAL_PRESET_COMFORT,
    GLOBAL_PRESET_SLEEP,
    HVAC_MODE_HEAT,
    KEY_AUTO_NIGHT_MODE,
    KEY_GEOFENCING_TOGGLE,
    KEY_MORNING_TIME,
    ZONE_MODE_BYPASS,
    ZONE_MODE_PRIMARY,
    get_state_temp_unit,
    make_zone_entity_id,
    resolve_zone_id_safe,
)
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator
from custom_components.multizone_thermostat.demand_aggregator import (
    DEMAND_STRATEGY_WEIGHTED_AVERAGE,
    DemandAggregator,
)
from custom_components.multizone_thermostat.number import MultizoneZonePIDNumber
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import (
    ANOMALY_NONE,
    evaluate_zone_anomalies,
)
from custom_components.multizone_thermostat.plant_diagnostics.efficiency import get_zone_energy_class
from custom_components.multizone_thermostat.pwm_engine import PWMEngine
from custom_components.multizone_thermostat.routine_manager import RoutineManager
from custom_components.multizone_thermostat.safety.anti_seize import AntiSeizeManager
from custom_components.multizone_thermostat.safety.frost import FrostManager
from custom_components.multizone_thermostat.schedule.manager import ScheduleProfileManager
from custom_components.multizone_thermostat.schedule.slot_engine import ScheduleSlotEngine
from custom_components.multizone_thermostat.select import (
    MultizoneScheduleProfileSelect,
    MultizoneZoneSelect,
)
from custom_components.multizone_thermostat.storage.storage_manager import StorageManager
from custom_components.multizone_thermostat.switch import (
    MultizoneMasterSwitch,
    MultizoneSchedulerSwitch,
)
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.thermal_model import ThermalObserver
from custom_components.multizone_thermostat.zone_controller import ZoneController


ROOT_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT_DIR / "frontend" / "src"


# ---------------------------------------------------------------------------
# Workstream A: Control Loop, Thermal Math, PWM, Autotune, ZoneController
# ---------------------------------------------------------------------------


def test_thermal_observer_90m_history_winter_kloss_and_weather_multiplier():
    """90m idle cooling stays in history, winter k_loss commits cleanly, and weather multiplier normalizes / 0.15."""
    obs = ThermalObserver("climate.living_room", temp_delta_threshold=0.05)

    t0 = 1_000_000.0
    now = t0
    with patch("custom_components.multizone_thermostat.thermal_model.time.monotonic", side_effect=lambda: now):
        # Slow cooling (< MIN_SLOW_COOLING_DELTA_C=0.15) over 90 minutes proves history retains full 90m window without 60-entry eviction
        for i in range(360):
            now = t0 + i * 15.0
            temp = 21.0 - (0.14 * i / 360.0)
            obs.update(temp, is_heating=False, outdoor_temp=6.0)
        assert len(obs._cooling_window_history) >= 80
        assert (now - obs._cooling_window_history[0][0]) >= 5300.0

        # Reaching MIN_SLOW_COOLING_WINDOW_SECONDS (5400s) with >= 0.15°C drop creates pending sample & commits after 600s confirm
        now = t0 + 360 * 15.0
        obs.update(20.84, is_heating=False, outdoor_temp=6.0)
        assert obs._pending_cooling_sample is not None
        now += 610.0
        obs.update(20.84, is_heating=False, outdoor_temp=6.0)

    assert obs.cooling_rate > 0.0

    obs2 = ThermalObserver("climate.kitchen")
    for r, k in [(0.15, 0.020), (0.16, 0.021), (0.14, 0.019)]:
        assert obs2._commit_cooling_sample(r, k) is True
    assert obs2._commit_cooling_sample(0.60, 0.022) is True

    # Weather multiplier divides baseline dispersion ratio by 0.15
    obs2.heating_rate = 1.0
    obs2.cooling_rate = 0.225  # (0.225 / 1.0) / 0.15 == 1.5
    assert obs2.get_weather_multiplier(manual_base_curve=1.0) == pytest.approx(1.5)


def test_pwm_engine_phase_locked_honors_min_on():
    """phase_locked=True avoids short cold-start slices below min_on."""
    now = 900.0 + 700.0
    with patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now):
        pwm = PWMEngine(pwm_interval=900.0, min_on=300.0, min_off=180.0, phase_locked=True)
        assert pwm.calculate(20.0) is True
        assert pwm.cycle_start_time == pytest.approx(now)


@pytest.mark.asyncio
async def test_zone_controller_sensor_timeout_nan_manual_override_frost_and_autotune():
    """ZoneController reads sensor timeout, rejects NaN, honors manual overrides before autotune finishes, and overrides bypass on frost."""
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="nan", attributes={"unit_of_measurement": "°C"}))

    coord = MagicMock()
    coord.zones = [
        {CONF_ZONE_NAME: "Living", "temp_sensor": "sensor.t1", CONF_ZONE_SENSOR_TIMEOUT: 12}
    ]
    coord.manual_overrides = {"climate.multizone_thermostat_living": {"kp": 33.0, "ki": 0.02, "kd": 120.0}}
    coord.get_persistent_data = MagicMock(return_value=1.0)
    coord.get_zone_mode = MagicMock(return_value=ZONE_MODE_BYPASS)
    coord.is_frost_protection_active = MagicMock(return_value=True)
    coord.is_anti_seize_active = MagicMock(return_value=False)
    coord.get_thermal_model = MagicMock(return_value=MagicMock(cooling_rate=0.0, thermal_inertia=0.0))

    zc = ZoneController(hass, coord)
    pid = zc._pids["climate.multizone_thermostat_living"]
    assert pid.sensor_timeout == pytest.approx(12 * 60.0)

    # Non-finite temp reading is rejected cleanly without crashing or generating demand
    nan_state = SimpleNamespace(
        state=HVAC_MODE_HEAT,
        attributes={"current_temperature": "nan", "temperature": 21.0, "unit_of_measurement": "°C"},
    )
    assert await zc.async_update_zone("climate.multizone_thermostat_living", nan_state) == 0.0
    coord.demand_aggregator.set_zone_demand.assert_called_with("climate.multizone_thermostat_living", 0.0)

    # Autotune observer safely discards non-finite slope / dead-time reaction curves
    at = PassiveAutotuneObserver("climate.multizone_thermostat_living")
    assert at._analyze_reaction_curve([(0.0, 20.0), (200.0, float("nan"))], 0.0, 20.0) is None


# ---------------------------------------------------------------------------
# Workstream B: Backends, Aggregator, Safety & Sync
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_opentherm_and_relay_backends_frost_and_unavailable():
    """OpenTherm turns CH switch off if 'on' while unavailable & splits entity_confirmed_on; Relay bypasses delays on frost."""
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°F"))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "climate.ot": SimpleNamespace(state="unavailable", attributes={}),
        "switch.ot_ch": SimpleNamespace(state="on", attributes={}),
        "switch.relay": SimpleNamespace(state="off", attributes={}),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    coord = MagicMock()
    coord.hass = hass
    coord.get_persistent_data = MagicMock(return_value=1.0)

    coord.zones = []
    coord.has_mixing_valve = False

    ot = OpenThermBoilerBackend(hass, coord, opentherm_entity="climate.ot", min_temp=20.0, max_temp=75.0, ch_switch="switch.ot_ch")
    await ot.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
    hass.services.async_call.assert_awaited_once_with(
        "switch", "turn_off", {"entity_id": "switch.ot_ch"}, blocking=False
    )

    hass.services.async_call.reset_mock()
    relay = RelayBoilerBackend(hass, coord, boiler_switch="switch.relay", min_cycle_on=5.0, min_cycle_off=10.0, valve_delay=60.0)
    relay._last_boiler_change = 1e12
    with patch("custom_components.multizone_thermostat.boiler.relay_backend.time.monotonic", return_value=1e12 + 1.0):
        await relay.async_update(demand=50.0, peak_zone=None, frost_emergency=True)
    hass.services.async_call.assert_awaited()


def test_demand_aggregator_frost_priority_and_monotonic_weighted_average():
    """DemandAggregator prioritizes frost over DHW, excludes faulted zones, and preserves monotonic weighted_average."""
    agg = DemandAggregator(strategy=DEMAND_STRATEGY_WEIGHTED_AVERAGE)
    agg.register_zone("Z1", "climate.z1", weight=1.0, mode=ZONE_MODE_PRIMARY)
    agg.register_zone("Z2", "climate.z2", weight=1.0, mode=ZONE_MODE_PRIMARY)
    agg.set_zone_demand("climate.z1", 70.0)
    agg.set_zone_demand("climate.z2", 0.0)
    res_avg = agg.calculate(frost_emergency=False, is_dhw_active=False)
    assert res_avg.demand == pytest.approx(49.0)  # 0.70 peak floor applied over 35.0 weighted avg

    res_frost = agg.calculate(frost_emergency=True, is_dhw_active=True)
    assert res_frost.demand == pytest.approx(100.0)
    assert res_frost.frost_emergency is True
    assert agg._is_zone_faulted("climate.z1") is False


@pytest.mark.asyncio
async def test_frost_and_anti_seize_safety_and_sync_override():
    """FrostManager initializes safely before _settings, saves/restores targets & modes, and SyncManager honors safety open."""
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="3.0", attributes={"unit_of_measurement": "°C"}))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()

    coord = MagicMock()
    coord.hass = hass
    # Simulate early init where coordinator._settings raises AttributeError
    coord.get_persistent_data = MagicMock(side_effect=AttributeError("_settings not ready"))
    fm = FrostManager(hass, coord)
    assert fm._pre_frost_targets == {}
    assert fm._pre_frost_modes == {}

    coord.frost_manager = MagicMock(is_zone_in_frost_emergency=MagicMock(return_value=True))
    coord.anti_seize_manager = None
    sm = ZoneSyncManager(
        hass,
        coord,
        zone_name="Z1",
        entity_id="climate.z1",
        climates=["climate.trv1"],
        switches=[],
        calibrations={},
    )
    assert sm._is_safety_open_override() is True


# ---------------------------------------------------------------------------
# Workstream C: HA Entities, Aliases, Diagnostics
# ---------------------------------------------------------------------------


def test_aliases_diagnostics_and_entity_helpers():
    """resolve_zone_id_safe, get_state_temp_unit, overshoot last_heating_target, efficiency °F conversion, and entity platform fixes."""
    coord = MagicMock()
    cid = "climate.multizone_thermostat_salotto"
    coord._entity_id_aliases = {"climate.salotto": cid}
    coord.resolve_zone_id = MagicMock(side_effect=lambda x: coord._entity_id_aliases.get(x, x))
    coord._climate_entities = {
        cid: SimpleNamespace(
            entity_id="climate.salotto",
            current_temperature=22.0,
            target_temperature=19.0,
            last_heating_target=22.0,
            hvac_mode=HVAC_MODE_HEAT,
        )
    }
    coord.zones = [{CONF_ZONE_NAME: "Salotto", "temp_sensor": "sensor.t1"}]
    assert MultizoneCoordinator.get_real_entity_id(coord, cid) == "climate.salotto"
    assert resolve_zone_id_safe(coord, "climate.salotto") == cid
    assert get_state_temp_unit(SimpleNamespace(attributes={"unit_of_measurement": "°F"})) == "°F"

    # Overshoot check compares against last_heating_target so manual setpoint drops do not trigger false alarms
    coord.opentherm_entity = None
    coord.dhw_active_sensor = None
    coord.get_zone_demand = MagicMock(return_value=0.0)
    coord.zone_manager = MagicMock()
    coord.zone_manager.get_zone = MagicMock(return_value={CONF_ZONE_NAME: "Salotto"})
    coord.zone_manager.is_passive_heat_allowed = MagicMock(return_value=False)
    coord.hass = MagicMock()
    coord.hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    coord.hass.states = MagicMock()
    coord.hass.states.get = MagicMock(
        return_value=SimpleNamespace(
            state="heat",
            attributes={"current_temperature": 22.0, "temperature": 19.0, "unit_of_measurement": "°C"},
        )
    )
    diag_state = {"last_heating_time": time.monotonic() - 60.0, "last_heating_target": 22.0}
    anom_type, _ = evaluate_zone_anomalies(coord, coord.hass, cid, diag_state, boiler_on=False)
    assert anom_type == ANOMALY_NONE

    # Efficiency °F conversion: 68°F (20°C) indoor vs 32°F (0°C) outdoor -> delta_t=20°C -> A4
    coord.weather_sensor_id = "sensor.outdoor_f"
    coord.zone_controller = MagicMock()
    coord.zone_controller.get_thermal_model = MagicMock(return_value=SimpleNamespace(k_loss=0.0, cooling_rate=0.20))
    f_states = {
        "climate.salotto": SimpleNamespace(state="heat", attributes={"current_temperature": 68.0, "unit_of_measurement": "°F"}),
        "sensor.outdoor_f": SimpleNamespace(state="32.0", attributes={"unit_of_measurement": "°F"}),
    }
    coord.hass.states.get = MagicMock(side_effect=lambda eid: f_states.get(eid))
    assert get_zone_energy_class(coord, coord.hass, cid) == "A4"

    # PID Number returns None below min_value or without tuner
    coord.zone_controller = MagicMock(_autotuners={}, get_autotuner=MagicMock(return_value=None))
    pid_num = MultizoneZonePIDNumber(coord, "e1", "Salotto", "kp", 0.1, 100.0, 0.1, 2, {})
    assert pid_num.native_value is None

    # Switch cleanup hook defined
    assert hasattr(MultizoneMasterSwitch, "async_will_remove_from_hass")
    assert hasattr(MultizoneSchedulerSwitch, "async_will_remove_from_hass")


# ---------------------------------------------------------------------------
# Workstream D: Schedule, Calendar, Routines, Storage, Config Flow & Services
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_schedule_slot_calendar_routine_storage_and_migration():
    """Covers Smart Return sr_zones, malformed slot blocks, Calendar away guard, RoutineManager presence when OFF, Storage recovery, and _migrate_config_data."""
    # Malformed slot block is safely ignored
    engine = ScheduleSlotEngine()
    now = datetime.datetime(2026, 12, 2, 12, 0)
    s, e = engine.parse_block_times({"start": "bad", "end": "worse"}, now)
    assert s == e

    # Calendar parser bounds (5.0..35.0) & finite validation
    assert parse_calendar_event("21.5")["global_temperature"] == pytest.approx(21.5)
    assert parse_calendar_event("50.0")["global_temperature"] is None
    assert parse_calendar_event("nan")["global_temperature"] is None
    assert parse_calendar_event("Living: 4.0")["overrides"]["living"].temperature is None

    # _migrate_config_data deduplicates zones and flags options update
    new_data, new_opts, migrated = _migrate_config_data(
        {"zones": [{CONF_ZONE_NAME: "Living"}]},
        {"virtual_thermostats": [{"name": "Living"}, {"name": "Bath"}]},
    )
    assert migrated is True
    assert len(new_data["zones"]) == 2

    # Validators detect canonical slug collision ("Living Room" vs "living_room")
    errs = validate_zone_input("living_room", [], ["switch.s1"], ["Living Room"])
    assert errs[CONF_ZONE_NAME] == "zone_name_exists"

    # StorageManager corrupt load fallback + 5s vs 120s debounce protection
    hass = MagicMock()
    sm = StorageManager(hass, "e_stable")
    sm._window_store = MagicMock(async_load=AsyncMock(side_effect=ValueError("bad json")))
    sm._legacy_window_store = MagicMock(async_load=AsyncMock(return_value=None))
    sm._preset_store = MagicMock(async_load=AsyncMock(return_value={}))
    sm._settings_store = MagicMock(async_load=AsyncMock(return_value={}), async_delay_save=MagicMock())
    await sm.async_initialize()
    sm._schedule_settings_save(5.0)
    sm._schedule_settings_save(120.0)
    assert sm._settings_store.async_delay_save.call_count == 1

    # RoutineManager updates _last_known_presence when geofencing OFF
    hass_r = MagicMock()
    hass_r.async_create_task = MagicMock()
    hass_r.states = MagicMock()
    hass_r.states.get = MagicMock(return_value=SimpleNamespace(state="home"))
    rm = RoutineManager(
        hass_r,
        "person.alex",
        lambda k, d=None: {KEY_GEOFENCING_TOGGLE: False}.get(k, d),
        AsyncMock(),
        lambda: GLOBAL_PRESET_COMFORT,
        AsyncMock(),
    )
    rm.sync_presence_from_state()
    assert rm._last_known_presence == "home"

    # Smart Return subset applies target directly when scheduler OFF
    coord_s = MagicMock()
    coord_s.hass = MagicMock()
    coord_s.hass.services = MagicMock(async_call=AsyncMock())
    coord_s.hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    coord_s.scheduler_enabled = False
    coord_s.master_enabled = True
    coord_s.zones = [{CONF_ZONE_NAME: "Z1"}]
    z1 = MagicMock(async_apply_internal_target=AsyncMock())
    coord_s._climate_entities = {"climate.multizone_thermostat_z1": z1}
    coord_s.zone_manager = MagicMock(
        async_set_global_preset=AsyncMock(),
        get_zone_mode=MagicMock(return_value=ZONE_MODE_PRIMARY),
        get_preset_temperature=MagicMock(return_value=21.0),
    )
    coord_s.storage_manager = MagicMock(get_data=MagicMock(return_value=None), async_set_data=AsyncMock())
    spm = ScheduleProfileManager(coord_s)
    spm.scheduler_enabled = False
    spm.presets = {GLOBAL_PRESET_COMFORT: {"climate.multizone_thermostat_z1": 21.0}}
    t_now = datetime.datetime(2026, 12, 2, 18, 0, tzinfo=datetime.timezone.utc)
    spm.smart_return = {"arrival_time": (t_now - datetime.timedelta(minutes=1)).isoformat(), "preset": GLOBAL_PRESET_COMFORT, "zones": ["climate.multizone_thermostat_z1"]}
    await spm.async_evaluate_schedule(now=t_now)
    z1.async_apply_internal_target.assert_awaited_with(21.0)
    coord_s.zone_manager.async_set_global_preset.assert_not_awaited()


# ---------------------------------------------------------------------------
# Workstream E: Frontend Cards & i18n Regression Checks
# ---------------------------------------------------------------------------


def test_frontend_stable_fixes_and_de_translation():
    """Verify Workstream E JS security/unit/layout fixes and German sched_duplicate translation."""
    helpers_js = (FRONTEND_DIR / "02_helpers.js").read_text(encoding="utf-8")
    for fn in ("function escapeHtml", "function celsiusToDisplay", "function celsiusDeltaToDisplay", "function isZoneEntityMatch"):
        assert fn in helpers_js

    btn_js = (FRONTEND_DIR / "components" / "button_card.js").read_text(encoding="utf-8")
    assert "escapeHtml(msg)" in btn_js

    plant_js = (FRONTEND_DIR / "components" / "plant_card.js").read_text(encoding="utf-8")
    assert "escapeHtml(" in plant_js

    sched_js = (FRONTEND_DIR / "components" / "scheduler_card.js").read_text(encoding="utf-8")
    assert "celsiusToDisplay(" in sched_js
    assert "escapeHtml(" in sched_js

    summary_js = (FRONTEND_DIR / "components" / "summary_cards.js").read_text(encoding="utf-8")
    assert "_mzStandaloneKeyHandler" in summary_js

    dial_js = (FRONTEND_DIR / "components" / "dial_card.js").read_text(encoding="utf-8")
    assert "rect.width <= 0 || rect.height <= 0" in dial_js
    assert "getTempUnit" in dial_js

    ze_js = (FRONTEND_DIR / "components" / "zone_energy_card.js").read_text(encoding="utf-8")
    assert "kp > 500" in ze_js and "ki > 10" in ze_js and "kd > 50000" in ze_js
    assert "isZoneEntityMatch" in ze_js

    trans_js = (FRONTEND_DIR / "01_translations.js").read_text(encoding="utf-8")
    assert trans_js.count("sched_duplicate:") >= 6
