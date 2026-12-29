"""Comprehensive regression test suite for v6.1.0-beta.30 audit fixes."""
from __future__ import annotations

import datetime
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat import _async_register_services
from custom_components.multizone_thermostat.boiler.heat_pump_backend import CentralHeatPumpBackend
from custom_components.multizone_thermostat.boiler.opentherm_backend import OpenThermBoilerBackend
from custom_components.multizone_thermostat.boiler.plant_decision import (
    ELECTRIC_ONLY,
    ELECTRIC_PRIORITY,
    GAS_ONLY,
    PlantInputs,
    decide_heating,
)
from custom_components.multizone_thermostat.config_flow.options_flow import MultizoneOptionsFlow
from custom_components.multizone_thermostat.const import (
    CONF_ENABLE_HEAT_PUMP,
    CONF_HEAT_PUMP_ENTITY,
    CONF_ZONE_NAME,
    DOMAIN,
    GLOBAL_PRESET_COMFORT,
    GLOBAL_PRESET_SLEEP,
    HP_TYPE_CLIMATE,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    KEY_AUTO_NIGHT_MODE,
    KEY_GEOFENCING_TOGGLE,
    KEY_MORNING_TIME,
    SOURCE_PRIORITY_GAS_ONLY,
    ZONE_MODE_BYPASS,
    ZONE_MODE_PRIMARY,
    ZONE_ROLE_DIAGNOSTIC,
    ZONE_ROLE_INDEPENDENT,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.cooling_policy import CoolingPolicy
from custom_components.multizone_thermostat.coordinator import MultizoneCoordinator
from custom_components.multizone_thermostat.energy.energy_manager import EnergyManager
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import (
    ANOMALY_NONE,
    evaluate_zone_anomalies,
)
from custom_components.multizone_thermostat.pwm_engine import PWMEngine
from custom_components.multizone_thermostat.routine_manager import RoutineManager
from custom_components.multizone_thermostat.schedule.manager import ScheduleProfileManager
from custom_components.multizone_thermostat.sensor import (
    MultizoneMasterDemandSensor,
    ThermalSensorBase,
    _tracked_zone_entities,
)
from custom_components.multizone_thermostat.split.split_controller import SplitZoneManager
from custom_components.multizone_thermostat.storage.storage_manager import StorageManager
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.thermal_model import ThermalObserver
from custom_components.multizone_thermostat.zone_controller import ZoneController


ROOT_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = ROOT_DIR / "frontend" / "src"


# ---------------------------------------------------------------------------
# Workstream A: Control Loop, Thermal Math, PWM, CoolingPolicy, ZoneController
# ---------------------------------------------------------------------------


def test_thermal_observer_90m_cooling_history_and_winter_kloss():
    """90m idle cooling sampled every 15s stays complete and winter k_loss commits cleanly."""
    obs = ThermalObserver("climate.living_room", temp_delta_threshold=0.05)

    t0 = 1_000_000.0
    now = t0
    with patch("custom_components.multizone_thermostat.thermal_model.time.monotonic", side_effect=lambda: now):
        for i in range(360):
            now = t0 + i * 15.0
            temp = 21.0 - (0.14 * i / 360.0)
            obs.update(temp, is_heating=False, outdoor_temp=6.0)

        assert len(obs._cooling_window_history) >= 80
        assert (now - obs._cooling_window_history[0][0]) >= 5300.0

        now = t0 + 360 * 15.0
        obs.update(20.84, is_heating=False, outdoor_temp=6.0)
        assert obs._pending_cooling_sample is not None
        now += 610.0
        obs.update(20.84, is_heating=False, outdoor_temp=6.0)

    assert obs.cooling_rate > 0.0

    obs2 = ThermalObserver("climate.kitchen")
    for r, k in [(0.15, 0.020), (0.16, 0.021), (0.14, 0.019)]:
        assert obs2._commit_cooling_sample(r, k) is True

    # Rate 0.60 > 2.5 * 0.15 (0.375), yet k_loss=0.022 is consistent with median ~0.020
    assert obs2._commit_cooling_sample(0.60, 0.022) is True


def test_pwm_engine_phase_locked_honors_min_on_on_cold_start():
    """phase_locked=True starts fresh at `now` when remaining aligned ON window < min_on."""
    now = 900.0 + 700.0  # 200s remaining (< min_on=300s)
    with patch("custom_components.multizone_thermostat.pwm_engine.time.monotonic", side_effect=lambda: now):
        pwm = PWMEngine(pwm_interval=900.0, min_on=300.0, min_off=180.0, phase_locked=True)
        assert pwm.calculate(20.0) is True
        assert pwm.cycle_start_time == pytest.approx(now)


def test_cooling_policy_hydronic_cool_excludes_split_diagnostic_independent():
    """can_zone_hydronic_cool excludes diagnostic_only, independent, and radiator zones."""
    coord = MagicMock()
    coord.enable_heat_pump = True
    coord.heat_pump_cooling = True
    coord._climate_aliases = {}
    coord.zones = [
        {CONF_ZONE_NAME: "Underfloor", "emitter_type": "underfloor", "valves": ["switch.v1"]},
        {CONF_ZONE_NAME: "Radiators", "emitter_type": "radiator", "valves": ["switch.v2"]},
        {CONF_ZONE_NAME: "Study Diag", "zone_role": ZONE_ROLE_DIAGNOSTIC},
        {CONF_ZONE_NAME: "Office Indep", "zone_role": ZONE_ROLE_INDEPENDENT, "valves": ["switch.v3"]},
    ]
    policy = CoolingPolicy(coord)
    assert policy.can_zone_hydronic_cool(make_zone_entity_id("Underfloor")) is True
    assert policy.can_zone_hydronic_cool(make_zone_entity_id("Radiators")) is False
    assert policy.can_zone_hydronic_cool(make_zone_entity_id("Study Diag")) is False
    assert policy.can_zone_hydronic_cool(make_zone_entity_id("Office Indep")) is False


@pytest.mark.asyncio
async def test_zone_controller_solar_guard_bypass_frost_and_dhw_split():
    """ZoneController guards solar offset under GAS_ONLY, overrides bypass on frost, and keeps Split AC active during DHW."""
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="20.0", attributes={"unit_of_measurement": "°C"}))

    coord = MagicMock()
    coord.hass = hass
    coord.enable_heat_pump = False
    coord.zones = [{CONF_ZONE_NAME: "Living", "temp_sensor": "sensor.t1"}]
    coord.solar_surplus = True
    coord.enable_energy_management = True
    coord.solar_overheat_offset = 1.5
    coord.energy_manager = MagicMock()
    coord.energy_manager.get_heat_source_priority = MagicMock(return_value=SOURCE_PRIORITY_GAS_ONLY)
    coord.zone_manager = MagicMock()
    coord.zone_manager.get_zone_mode = MagicMock(return_value=ZONE_MODE_BYPASS)
    coord.frost_manager = MagicMock()
    coord.frost_manager.is_zone_in_frost_emergency = MagicMock(return_value=True)
    coord.anti_seize_manager = MagicMock(is_running=False)
    coord.plant_diagnostics = None
    demands_map = {}
    coord.demand_aggregator = MagicMock()
    coord.demand_aggregator.set_zone_demand = MagicMock(side_effect=lambda k, v: demands_map.__setitem__(k, v))
    coord.demand_aggregator.get_zone_demand = MagicMock(side_effect=lambda k: demands_map.get(k, 0.0))
    coord.is_dhw_active = False
    coord.is_zone_hydronic_enabled = MagicMock(return_value=True)
    coord.is_zone_cooling_enabled = MagicMock(return_value=True)
    coord._climate_entities = {}
    coord._climate_aliases = {}
    coord.split_manager = MagicMock()
    coord.split_manager.has_split = MagicMock(return_value=True)
    coord.split_manager.is_split_active = MagicMock(return_value=True)
    coord.split_manager.should_suppress_hydronic_demand = MagicMock(return_value=False)
    coord.split_manager.get_split_info = MagicMock(return_value={"split_role": "heat_cool"})
    coord.split_manager.calculate_injected_target = MagicMock(return_value=23.0)
    coord.split_manager.async_update_zone_split = AsyncMock()
    coord.split_manager.async_sync_split = AsyncMock()

    zc = ZoneController(hass, coord)

    # 1. Solar offset must be 0.0 under GAS_ONLY even when solar_surplus is active
    assert zc._get_solar_offset() == 0.0

    # 2. Bypass zone still produces demand when frost emergency is active for that zone
    cid = make_zone_entity_id("Living")
    state_heat = SimpleNamespace(
        state=HVAC_MODE_HEAT,
        attributes={"current_temperature": 4.0, "temperature": 6.0, "unit_of_measurement": "°C"},
    )
    demand = await zc.async_update_zone(cid, state_heat)
    assert demand > 0.0

    # 3. During DHW active, Split AC still syncs while hydronic demand stays 0.0
    coord.is_dhw_active = True
    coord.frost_manager.is_zone_in_frost_emergency.return_value = False
    coord.zone_manager.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    demands_map[cid] = 0.0
    demand_dhw = await zc.async_update_zone(cid, state_heat)
    assert demand_dhw == 0.0
    coord.split_manager.async_update_zone_split.assert_awaited()


# ---------------------------------------------------------------------------
# Workstream B: Backends, PlantDecision, Energy, Split, Sync
# ---------------------------------------------------------------------------


def test_plant_decision_strict_gas_only_and_electric_only():
    """GAS_ONLY and ELECTRIC_ONLY never silently fall back to the other generator."""
    res_gas = decide_heating(PlantInputs(demand=60.0, priority=GAS_ONLY, gas_enabled=False, hp_enabled=True, hp_available=True))
    assert res_gas.gas_demand == 0.0 and res_gas.hp_demand == 0.0 and res_gas.reason == "GAS_ONLY"

    res_elec = decide_heating(PlantInputs(demand=60.0, priority=ELECTRIC_ONLY, gas_enabled=True, hp_enabled=True, hp_available=False))
    assert res_elec.gas_demand == 0.0 and res_elec.hp_demand == 0.0 and res_elec.reason == "ELECTRIC_ONLY"

    res_pri = decide_heating(PlantInputs(demand=60.0, priority=ELECTRIC_PRIORITY, gas_enabled=True, hp_enabled=True, hp_available=False))
    assert res_pri.gas_demand == 60.0 and res_pri.hp_demand == 0.0


@pytest.mark.asyncio
async def test_opentherm_unavailable_turns_off_ch_switch_and_fahrenheit_off_clamp():
    """Offline OpenTherm entity turns CH switch OFF when still 'on'; OFF target clamps safely in F."""
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°F"))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "climate.ot": SimpleNamespace(state="unavailable", attributes={}),
        "switch.ot_ch": SimpleNamespace(state="on", attributes={}),
        "number.ot_sp": SimpleNamespace(state="120.0", attributes={"min": 68.0, "max": 176.0, "unit_of_measurement": "°F"}),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    coord = MagicMock()
    coord.hass = hass
    coord.get_persistent_data = MagicMock(return_value=1.0)
    coord.zones = []
    coord.has_mixing_valve = False
    backend = OpenThermBoilerBackend(
        hass,
        coord,
        opentherm_entity="climate.ot",
        min_temp=20.0,
        max_temp=75.0,
        ch_switch="switch.ot_ch",
    )
    await backend.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
    hass.services.async_call.assert_awaited_once_with(
        "switch", "turn_off", {"entity_id": "switch.ot_ch"}, blocking=False
    )

    hass.services.async_call.reset_mock()
    backend2 = OpenThermBoilerBackend(
        hass,
        coord,
        opentherm_entity="number.ot_sp",
        min_temp=20.0,
        max_temp=75.0,
    )
    await backend2.async_update(demand=0.0, peak_zone=None, frost_emergency=False)
    # 20.0 C -> 68.0 F (value must never inflate to max 176.0 on clamp)
    call_args = hass.services.async_call.await_args
    assert call_args.args[:2] == ("number", "set_value")
    assert call_args.args[2]["value"] == pytest.approx(68.0)


@pytest.mark.asyncio
async def test_heat_pump_mode_reversal_dwell_and_numeric_state_sync():
    """HEAT <-> COOL reversal forces compressor off dwell; numeric number state does not infer HEAT mode."""
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {
        "number.hp_flow": SimpleNamespace(state="35.0", attributes={"min": 20.0, "max": 55.0}),
    }
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    coord = MagicMock()
    coord.hass = hass
    coord.zones = []
    coord.has_mixing_valve = False
    coord.get_persistent_data = MagicMock(return_value=1.0)
    coord.hp_min_cycle_on = 60.0
    coord.hp_min_cycle_off = 120.0

    hp = CentralHeatPumpBackend(
        hass,
        coord,
        hp_type="number",
        hp_entity="number.hp_flow",
        min_temp=20.0,
        max_temp=55.0,
        valve_delay=0,
    )
    await hp.async_update(demand=50.0, peak_zone=None, frost_emergency=False, hvac_mode=HVAC_MODE_HEAT)
    assert hp._current_running_state is True
    assert hp._current_running_mode == HVAC_MODE_HEAT

    # Immediately flip to COOL -> must enter reversal HOLD_OFF dwell
    await hp.async_update(demand=50.0, peak_zone=None, frost_emergency=False, hvac_mode=HVAC_MODE_COOL)
    assert hp._current_running_state is False
    assert "mode reversal" in hp._status_reason


@pytest.mark.asyncio
async def test_sync_manager_safety_open_override_and_cool_off_echo():
    """SyncManager holds valves open during Frost/Anti-Seize and ignores COOL OFF echo from idle TRV."""
    hass = MagicMock()
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="heat", attributes={"temperature": 21.0}))

    coord = MagicMock()
    coord.hass = hass
    coord.frost_manager = MagicMock()
    coord.frost_manager.is_zone_in_frost_emergency = MagicMock(return_value=True)
    coord.anti_seize_manager = None
    coord.master_hvac_mode = HVAC_MODE_COOL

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

    # COOL OFF echo guard: new_state has state="off" while zone hvac_mode is COOL
    coord.frost_manager.is_zone_in_frost_emergency.return_value = False
    coord._climate_entities = {"climate.z1": SimpleNamespace(hvac_mode=HVAC_MODE_COOL)}
    coord.get_persistent_data = MagicMock(return_value=True)
    sm._authoritative_sync = True
    event = SimpleNamespace(
        context=None,
        data={
            "entity_id": "climate.trv1",
            "new_state": SimpleNamespace(state=HVAC_MODE_OFF, attributes={"temperature": 21.0}),
            "old_state": SimpleNamespace(state=HVAC_MODE_HEAT, attributes={"temperature": 21.0}),
        },
    )
    new_mode, delta_temp = await sm.process_trv_change(
        event,
        master_context_id="master_ctx",
        master_hvac_mode=HVAC_MODE_COOL,
        master_min_temp=5.0,
        master_max_temp=30.0,
    )
    assert new_mode is None and delta_temp is None


def test_energy_manager_soc_cache_blip_and_timer_cleanup():
    """EnergyManager caches last valid SoC across brief blips and cancels timers on unload."""
    hass = MagicMock()
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="72.0"))
    coord = MagicMock()
    em = EnergyManager(hass, coord, {"battery_soc_sensor": "sensor.soc"})
    assert em.get_battery_soc() == 72.0

    hass.states.get.return_value = SimpleNamespace(state="unavailable")
    assert em.get_battery_soc() == 72.0

    unsub = MagicMock()
    em._unsub_surplus_timer = unsub
    em._unsub_discharge_timer = MagicMock()
    em.async_unload()
    unsub.assert_called_once()
    assert em._unsub_surplus_timer is None


@pytest.mark.asyncio
async def test_split_controller_skips_unavailable():
    """SplitZoneManager skips command/cache when split climate entity is unavailable."""
    hass = MagicMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    states = {"climate.split1": SimpleNamespace(state="unavailable")}
    hass.states = MagicMock()
    hass.states.get = MagicMock(side_effect=lambda eid: states.get(eid))

    coord = MagicMock()
    coord.hass = hass
    coord.zones = [{CONF_ZONE_NAME: "Z1", "split_climate": "climate.split1"}]
    coord.get_persistent_data = MagicMock(return_value=False)
    sc = SplitZoneManager(hass, coord)

    await sc.async_sync_split("climate.multizone_thermostat_z1", HVAC_MODE_COOL, 24.0)
    hass.services.async_call.assert_not_awaited()
    assert "climate.multizone_thermostat_z1" not in sc._last_split_commands


# ---------------------------------------------------------------------------
# Workstream C: Coordinator Aliases, Sensors, Diagnostics
# ---------------------------------------------------------------------------


def test_coordinator_get_real_entity_id_and_diagnostics_fixes():
    """get_real_entity_id resolves virtual IDs, overshoot ignores manual drops, independent zones skip hydronic checks."""
    coord = MagicMock()
    coord._entity_id_aliases = {}
    coord.resolve_zone_id = MagicMock(side_effect=lambda x: coord._entity_id_aliases.get(x, x))
    coord._climate_entities = {"climate.multizone_thermostat_salotto": SimpleNamespace(entity_id="climate.salotto")}
    coord.zones = []
    assert MultizoneCoordinator.get_real_entity_id(coord, "climate.multizone_thermostat_salotto") == "climate.salotto"

    # Demand sensor uses weather_sensor_id & energy_manager.get_battery_soc()
    coord.demand_aggregator = None
    coord.plant_orchestrator = SimpleNamespace(
        last_aggregate=SimpleNamespace(
            demand=10.0,
            peak_zone="climate.z1",
            strategy="max",
            dhw_active=False,
            frost_emergency=False,
            primary_demands={},
            secondary_demands={},
        )
    )
    coord.get_master_state = MagicMock(return_value=True)
    coord.weather_sensor_id = "sensor.outdoor_ext"
    coord.energy_manager = MagicMock()
    coord.energy_manager.get_battery_soc = MagicMock(return_value=80.0)
    coord.energy_manager.is_solar_boost_active = MagicMock(return_value=True)
    coord.hass = MagicMock()
    coord.hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    coord.hass.states = MagicMock()
    coord.hass.states.get = MagicMock(return_value=SimpleNamespace(state="50.0", attributes={"unit_of_measurement": "°F"}))
    sensor = MultizoneMasterDemandSensor.__new__(MultizoneMasterDemandSensor)
    sensor.hass = coord.hass
    sensor._coordinator = coord
    sensor._entry_id = "entry1"
    attrs = sensor.extra_state_attributes
    assert attrs["outdoor_temp"] == pytest.approx(10.0)
    assert attrs["battery_soc"] == pytest.approx(80.0)

    # Diagnostic sensor tracks temp_sensor for diagnostic_only zones
    diag_zone = {CONF_ZONE_NAME: "Hall", "zone_role": ZONE_ROLE_DIAGNOSTIC, "temp_sensor": "sensor.hall_t"}
    coord.zone_manager = MagicMock()
    coord.zone_manager.get_zone = MagicMock(return_value=diag_zone)
    assert "sensor.hall_t" in _tracked_zone_entities(coord, "climate.multizone_thermostat_hall", include_diag_temp=True)

    # 1) last_heating_target suppresses false overshoot on manual setpoint drop
    # 2) Independent zone skips hydronic ghost-heating anomaly and clears ghost_heat_start_temp
    coord2 = MagicMock()
    coord2.opentherm_entity = None
    coord2.dhw_active_sensor = None
    coord2.get_zone_demand = MagicMock(return_value=0.0)
    coord2.get_real_entity_id = MagicMock(side_effect=lambda cid: cid)
    z_hyd = {CONF_ZONE_NAME: "Hyd"}
    z_ind = {CONF_ZONE_NAME: "Indep", "zone_role": ZONE_ROLE_INDEPENDENT}
    coord2.zone_manager = MagicMock()
    coord2.zone_manager.get_zone = MagicMock(side_effect=lambda cid: z_ind if cid == "climate.z_ind" else z_hyd)
    coord2.zone_manager.is_passive_heat_allowed = MagicMock(return_value=False)
    states2 = {
        "climate.z_hyd": SimpleNamespace(
            state=HVAC_MODE_HEAT,
            attributes={"current_temperature": 22.0, "temperature": 19.0, "unit_of_measurement": "°C"},
        ),
        "climate.z_ind": SimpleNamespace(
            state=HVAC_MODE_HEAT,
            attributes={"current_temperature": 21.0, "temperature": 21.0, "unit_of_measurement": "°C"},
        ),
    }
    hass2 = MagicMock()
    hass2.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))
    hass2.states = MagicMock()
    hass2.states.get = MagicMock(side_effect=lambda eid: states2.get(eid))

    hyd_state = {"last_heating_time": time.monotonic() - 60.0, "last_heating_target": 22.0}
    assert evaluate_zone_anomalies(coord2, hass2, "climate.z_hyd", hyd_state, boiler_on=False)[0] == ANOMALY_NONE

    ind_state = {"ghost_heat_start_temp": 19.0}
    assert evaluate_zone_anomalies(coord2, hass2, "climate.z_ind", ind_state, boiler_on=True)[0] == ANOMALY_NONE
    assert ind_state["ghost_heat_start_temp"] is None


# ---------------------------------------------------------------------------
# Workstream D: Schedule, Routines, Storage, OptionsFlow, Services
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_schedule_smart_return_subset_and_clear_override_persistence():
    """Smart Return with sr_zones applies directly when scheduler OFF; async_clear_manual_override persists."""
    hass = MagicMock()
    hass.services = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    coord = MagicMock()
    coord.hass = hass
    coord.scheduler_enabled = False
    coord.master_enabled = True
    coord.master_hvac_mode = HVAC_MODE_HEAT
    coord.zones = [{CONF_ZONE_NAME: "Z1"}, {CONF_ZONE_NAME: "Z2"}]
    coord.zone_manager = MagicMock()
    coord.zone_manager.async_set_global_preset = AsyncMock()
    coord.zone_manager.get_zone_mode = MagicMock(return_value=ZONE_MODE_PRIMARY)
    coord.zone_manager.get_preset_temperature = MagicMock(return_value=21.5)
    coord.async_set_master_enabled = AsyncMock()
    coord.async_set_zone_hvac_mode = AsyncMock()
    z1_ent = MagicMock()
    z1_ent.async_apply_internal_target = AsyncMock()
    coord._climate_entities = {"climate.multizone_thermostat_z1": z1_ent}
    coord._settings = {}
    coord._settings_store = MagicMock()
    coord._settings_store.async_save = AsyncMock()
    coord.storage_manager = MagicMock()
    coord.storage_manager.get_data = MagicMock(return_value=None)
    coord.storage_manager.async_set_data = AsyncMock()

    spm = ScheduleProfileManager(coord)
    spm.scheduler_enabled = False
    spm.presets = {GLOBAL_PRESET_COMFORT: {"climate.multizone_thermostat_z1": 21.5}}
    now = datetime.datetime(2026, 12, 2, 18, 0, tzinfo=datetime.timezone.utc)
    spm.smart_return = {
        "arrival_time": (now - datetime.timedelta(minutes=1)).isoformat(),
        "preset": GLOBAL_PRESET_COMFORT,
        "zones": ["climate.multizone_thermostat_z1"],
    }
    await spm.async_evaluate_schedule(now=now)
    z1_ent.async_apply_internal_target.assert_awaited_with(21.5)
    coord.zone_manager.async_set_global_preset.assert_not_awaited()

    spm.manual_overrides["climate.multizone_thermostat_z1"] = "2026-12-02T19:00:00"
    await spm.async_clear_manual_override("climate.multizone_thermostat_z1")
    coord._settings_store.async_save.assert_awaited()


@pytest.mark.asyncio
async def test_routine_manager_presence_cache_when_toggle_off_and_sleep_overnight():
    """RoutineManager tracks _last_known_presence when geofencing OFF, and handles sleep -> pre_night."""
    hass = MagicMock()
    coros = []
    hass.async_create_task = MagicMock(side_effect=lambda c: coros.append(c) or MagicMock())
    hass.states = MagicMock()
    hass.states.get = MagicMock(return_value=SimpleNamespace(state="home"))

    store = {
        KEY_GEOFENCING_TOGGLE: False,
        KEY_AUTO_NIGHT_MODE: True,
        KEY_MORNING_TIME: "07:00",
        "pre_night_preset": GLOBAL_PRESET_COMFORT,
    }
    set_preset = AsyncMock()
    rm = RoutineManager(
        hass,
        "person.alex",
        lambda k, d=None: store.get(k, d),
        AsyncMock(side_effect=lambda k, v: store.__setitem__(k, v)),
        lambda: GLOBAL_PRESET_SLEEP,
        set_preset,
    )
    rm.sync_presence_from_state()
    assert rm._last_known_presence == "home"

    ev = MagicMock()
    ev.data = {"old_state": SimpleNamespace(state="home"), "new_state": SimpleNamespace(state="not_home")}
    rm._async_on_presence_changed(ev)
    assert rm._last_known_presence == "not_home"

    now = datetime.datetime(2026, 12, 2, 7, 1, tzinfo=datetime.timezone.utc)
    with patch("custom_components.multizone_thermostat.routine_manager.dt_util.now", return_value=now):
        rm._async_check_schedule(now)
    for c in coros:
        await c
    set_preset.assert_awaited_with(GLOBAL_PRESET_COMFORT)


@pytest.mark.asyncio
async def test_storage_manager_corrupt_json_fallback_and_debounce_priority():
    """StorageManager survives corrupt JSON load and never delays an earlier 5s save with a 120s save."""
    hass = MagicMock()
    sm = StorageManager(hass, "entry_test")
    sm._window_store = MagicMock()
    sm._window_store.async_load = AsyncMock(side_effect=ValueError("corrupt json"))
    sm._legacy_window_store = MagicMock()
    sm._legacy_window_store.async_load = AsyncMock(return_value=None)
    sm._preset_store = MagicMock()
    sm._preset_store.async_load = AsyncMock(return_value={})
    sm._settings_store = MagicMock()
    sm._settings_store.async_load = AsyncMock(return_value={})

    await sm.async_initialize()
    assert sm.settings == {}

    sm._settings_store.async_delay_save = MagicMock()
    sm._schedule_settings_save(5.0)
    assert sm._settings_store.async_delay_save.call_count == 1
    sm._schedule_settings_save(120.0)
    assert sm._settings_store.async_delay_save.call_count == 1


@pytest.mark.asyncio
async def test_options_flow_hp_entity_validation_and_services_validation_error():
    """OptionsFlow requires CONF_HEAT_PUMP_ENTITY when HP enabled; invalid Smart Return raises ServiceValidationError."""
    flow = MultizoneOptionsFlow()
    flow.hass = MagicMock()
    flow.hass.states = MagicMock()
    flow.hass.states.async_all = MagicMock(return_value=[])
    flow.async_show_form = MagicMock(side_effect=lambda **kw: {"type": "form", **kw})

    res = await flow.async_step_edit_heat_pump({CONF_ENABLE_HEAT_PUMP: True, CONF_HEAT_PUMP_ENTITY: ""})
    assert res["errors"][CONF_HEAT_PUMP_ENTITY] == "no_plants_selected"

    from homeassistant.exceptions import HomeAssistantError
    hass = MagicMock()
    registered = {}
    hass.services = MagicMock()
    hass.services.async_register = MagicMock(side_effect=lambda dom, srv, fn, **kw: registered.setdefault(srv, fn))
    coord = MagicMock()
    coord.zones = [{CONF_ZONE_NAME: "Living"}]
    coord.schedule_manager = MagicMock()
    coord.schedule_manager.async_set_smart_return = AsyncMock(side_effect=ValueError("invalid arrival_time"))
    coord.schedule_manager.async_duplicate_profile = AsyncMock(side_effect=ValueError("missing profile"))
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    await _async_register_services(hass)
    with pytest.raises(HomeAssistantError):
        await registered["set_smart_return"](SimpleNamespace(data={"arrival_time": "bad", "preset": "comfort"}))
    with pytest.raises(HomeAssistantError):
        await registered["duplicate_schedule_profile"](SimpleNamespace(data={"source_profile_id": "missing", "target_profile_id": "copy"}))


# ---------------------------------------------------------------------------
# Workstream E: Frontend Cards & i18n Regression Checks
# ---------------------------------------------------------------------------


def test_frontend_beta_fixes_and_i18n_keys_present():
    """Verify Workstream E JS fixes and all 9 added translation keys across all 6 languages."""
    chart_js = (FRONTEND_DIR / "components" / "chart_engine.js").read_text(encoding="utf-8")
    assert "if (!cfg) return '';" in chart_js

    tele_js = (FRONTEND_DIR / "components" / "telemetry_card.js").read_text(encoding="utf-8")
    assert "data.panels[2] ?" in tele_js
    assert "if (data.panels[2])" in tele_js
    assert "history.map(v => typeof v === 'number' ? celsiusToDisplay" not in tele_js

    sched_js = "\n".join(
        (FRONTEND_DIR / "components" / name).read_text(encoding="utf-8")
        for name in (
            "scheduler_styles.js",
            "scheduler_card.js",
            "scheduler_timeline.js",
            "scheduler_modal.js",
        )
    )
    assert "modal-overlay" in sched_js and "modal-box" in sched_js

    dial_js = (FRONTEND_DIR / "components" / "dial_card.js").read_text(encoding="utf-8")
    assert "rect.width <= 0 || rect.height <= 0" in dial_js
    assert "getTempUnit" in dial_js

    btn_js = (FRONTEND_DIR / "components" / "button_card.js").read_text(encoding="utf-8")
    assert "escapeHtml(msg)" in btn_js

    ze_js = (FRONTEND_DIR / "components" / "zone_energy_card.js").read_text(encoding="utf-8")
    assert "kp > 500" in ze_js and "ki > 10" in ze_js and "kd > 50000" in ze_js
    assert "catch (err)" in ze_js

    trans_js = (FRONTEND_DIR / "01_translations.js").read_text(encoding="utf-8")
    required_keys = [
        "active_zones",
        "standby_idle",
        "cool_mode",
        "fault_detected",
        "target_temp",
        "sched_delete",
        "preset",
        "sched_smart_return",
        "valve_label",
    ]
    for key in required_keys:
        assert trans_js.count(f"{key}:") >= 6, f"Expected key {key} across all 6 languages in 01_translations.js"
