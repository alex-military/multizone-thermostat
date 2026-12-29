"""Regression tests for post-refactoring audit fixes (Part A: Backend)."""
from __future__ import annotations

import math
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat import (
    _migrate_config_data,
    async_unload_entry,
)
from custom_components.multizone_thermostat.autotune import PassiveAutotuneObserver
from custom_components.multizone_thermostat.boiler import mixer_actuators, mixer_safety
from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorConfig,
    CirculatorManager,
    CirculatorRuntimeState,
)
from custom_components.multizone_thermostat.boiler.heat_pump_backend import CentralHeatPumpBackend
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveConfig,
    MixingValveManager,
    MixingValveRuntimeState,
)
from custom_components.multizone_thermostat.boiler.plant_orchestrator import PlantOrchestrator
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_NAME,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    SPLIT_ROLE_COOLING_ONLY,
)
from custom_components.multizone_thermostat.energy.energy_manager import EnergyManager
from custom_components.multizone_thermostat.plant_diagnostics.anomalies import (
    get_battery_level,
    get_opentherm_diagnostics,
)
from custom_components.multizone_thermostat.safety.frost import FrostProtectionManager
from custom_components.multizone_thermostat.storage.storage_manager import StorageManager
from custom_components.multizone_thermostat.sync_manager import ZoneSyncManager
from custom_components.multizone_thermostat.zone_controller import ZoneController


class _FakeHass:
    def __init__(self) -> None:
        self._states: dict[str, SimpleNamespace] = {}
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []
        self.data: dict = {}

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False):
            self.calls.append((domain, service, dict(data)))

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(self, entity_id: str, state: object, attrs: dict | None = None) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            state=state,
            attributes=dict(attrs or {}),
        )


def test_finding1_gas_boiler_ch_switch_off_authoritative() -> None:
    hass = _FakeHass()
    hass.set_state("switch.boiler_ch", "off")
    hass.set_state("climate.opentherm", "heat", {"hvac_action": "heating"})
    boiler_backend = SimpleNamespace(
        ch_switch="switch.boiler_ch",
        opentherm_entity="climate.opentherm",
    )
    coord = SimpleNamespace(
        boiler_ch_switch="switch.boiler_ch",
        opentherm_entity="climate.opentherm",
        boiler_backend=boiler_backend,
    )
    orch = PlantOrchestrator(hass, SimpleNamespace(), boiler_backend, coord)
    assert orch._is_gas_boiler_confirmed_on() is False


def test_finding2_frozen_sensor_guard_stays_tripped_when_idle() -> None:
    cfg = MixingValveConfig(
        id="m1",
        name="Underfloor",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        supply_temp_sensor="sensor.supply",
        valve_entity="number.valve",
    )
    state = MixingValveRuntimeState()
    state._frozen_tripped = True
    state._frozen_ref_temp = 25.0
    state.status_reason = "Frozen supply sensor"
    action = mixer_safety.evaluate_frozen_sensor_guard(
        cfg=cfg,
        state=state,
        supply_c=25.0,
        target_flow=35.0,
        eff_demand=0.0,
        linked_pump_running=False,
        has_linked_circs=False,
        now=1000.0,
    )
    assert action.halted is True
    assert state._frozen_tripped is True
    assert state._frozen_ref_temp == 25.0
    assert action.stop_pumps_reason == "Frozen supply sensor"


def test_finding3_overtemp_guard_stays_tripped_when_supply_missing() -> None:
    cfg = MixingValveConfig(
        id="m1",
        name="Underfloor",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        supply_temp_sensor="sensor.supply",
        valve_entity="number.valve",
        max_flow_temp=45.0,
    )
    state = MixingValveRuntimeState()
    state.safety_state = "emergency_trip"
    state.status_reason = "Overtemp trip"
    action = mixer_safety.evaluate_overtemp_guard(
        cfg=cfg,
        state=state,
        hvac_mode=HVAC_MODE_HEAT,
        supply_c=None,
        eff_max=45.0,
        is_ufh=True,
        now=1000.0,
    )
    assert action.halted is True
    assert state.safety_state == "emergency_trip"


@pytest.mark.asyncio
async def test_finding15_direct_valve_skips_redundant_writes() -> None:
    hass = _FakeHass()
    hass.set_state("number.valve", "0.0")
    cfg = MixingValveConfig(
        id="m1",
        name="Underfloor",
        mixer_type=MIXER_TYPE_DIRECT_0_10V,
        valve_entity="number.valve",
    )
    state = MixingValveRuntimeState()
    state._last_sent_valve_pct = 0.0
    await mixer_actuators.async_send_direct_valve_position(
        hass, cfg, state, 0.0, force=False
    )
    assert hass.calls == []


@pytest.mark.asyncio
async def test_finding17_circulator_anti_seize_skips_blocked() -> None:
    hass = _FakeHass()
    hass.set_state("switch.pump_a", "off")
    hass.set_state("switch.pump_b", "off")
    mgr = CirculatorManager(hass, SimpleNamespace())
    mgr._configs["a"] = CirculatorConfig(
        id="a", name="Pump A", entity_id="switch.pump_a"
    )
    mgr._configs["b"] = CirculatorConfig(
        id="b", name="Pump B", entity_id="switch.pump_b"
    )
    mgr._states["a"] = CirculatorRuntimeState()
    mgr._states["b"] = CirculatorRuntimeState()
    await mgr.async_exercise_anti_seize(duration_s=0.01, blocked_circulators={"a"})
    targets = [c[2]["entity_id"] for c in hass.calls]
    assert "switch.pump_a" not in targets
    assert "switch.pump_b" in targets


def test_finding10_battery_bool_and_opentherm_nan_rejected() -> None:
    hass = _FakeHass()
    hass.set_state("sensor.trv", "20", {"battery": True})
    assert get_battery_level(hass, "sensor.trv") is None

    hass.set_state("sensor.flow", "nan")
    hass.set_state("sensor.ret", "inf")
    hass.set_state("sensor.press", "nan", {"unit_of_measurement": "bar"})
    hass.set_state("sensor.mod", "-inf")
    coord = SimpleNamespace(
        opentherm_entity=None,
        dhw_active_sensor=None,
        opentherm_flow_temp_sensor="sensor.flow",
        opentherm_return_temp_sensor="sensor.ret",
        opentherm_pressure_sensor="sensor.press",
        opentherm_modulation_sensor="sensor.mod",
        opentherm_flame_sensor=None,
        opentherm_fault_sensor=None,
    )
    tel = get_opentherm_diagnostics(coord, hass)
    assert tel["flow_temperature"] is None
    assert tel["return_temperature"] is None
    assert tel["water_pressure"] is None
    assert tel["modulation_level"] is None


@pytest.mark.asyncio
async def test_unload_order_stops_hydraulics_and_tears_down_first() -> None:
    events: list[str] = []

    class _Coord:
        def async_teardown_listeners(self) -> None:
            events.append("teardown")

        async def async_save_storage(self) -> None:
            events.append("save")

        circulator_manager = SimpleNamespace(
            async_emergency_stop_all=AsyncMock(side_effect=lambda reason: events.append(f"circ:{reason}"))
        )
        mixer_manager = SimpleNamespace(
            async_emergency_close_all=AsyncMock(side_effect=lambda: events.append("mixer"))
        )
        boiler_backend = SimpleNamespace(
            async_emergency_off=AsyncMock(side_effect=lambda: events.append("boiler"))
        )
        heat_pump_backend = SimpleNamespace(
            async_emergency_off=AsyncMock(side_effect=lambda: events.append("hp"))
        )

    hass = SimpleNamespace(
        config_entries=SimpleNamespace(async_unload_platforms=AsyncMock(return_value=True)),
        data={DOMAIN: {"e1": {"coordinator": _Coord()}}},
    )
    entry = SimpleNamespace(entry_id="e1")
    ok = await async_unload_entry(hass, entry)
    assert ok is True
    assert events == ["teardown", "circ:Unload", "mixer", "boiler", "hp", "save"]
    assert "e1" not in hass.data[DOMAIN]


def test_migrate_pops_virtual_thermostats_from_both_dicts() -> None:
    data = {"virtual_thermostats": [{"name": "Living"}], "zones": []}
    opts = {"virtual_thermostats": [{"name": "Living"}, {"name": "Kitchen"}]}
    new_data, new_opts, migrated = _migrate_config_data(data, opts)
    assert migrated is True
    assert "virtual_thermostats" not in new_data
    assert "virtual_thermostats" not in new_opts
    names = [z[CONF_ZONE_NAME] for z in new_data["zones"]]
    assert names == ["Living", "Kitchen"]


def test_energy_manager_safe_float_rejects_bool_and_nan() -> None:
    hass = _FakeHass()
    em = EnergyManager(hass, MagicMock(), {})
    assert em._safe_float(True) is None
    assert em._safe_float("nan") is None
    assert em._safe_float("inf") is None
    assert em._safe_float("42.5") == 42.5


def test_energy_manager_timer_clears_only_own_handle() -> None:
    hass = _FakeHass()
    em = EnergyManager(hass, MagicMock(), {})
    em._async_on_energy_state_change = MagicMock()
    em._unsub_surplus_timer = lambda: None
    em._unsub_discharge_timer = lambda: None
    em._on_expiry_timer_fired(None, attr_name="_unsub_surplus_timer")
    assert em._unsub_surplus_timer is None
    assert em._unsub_discharge_timer is not None


@pytest.mark.asyncio
async def test_storage_manager_ignores_malformed_dicts_and_nonfinite_wall_time() -> None:
    hass = _FakeHass()
    sm = StorageManager(hass, "entry1")
    sm._window_store = SimpleNamespace(async_load=AsyncMock(return_value={}))
    sm._preset_store = SimpleNamespace(
        async_load=AsyncMock(return_value={"presets_heat": "bad", "presets_cool": []})
    )
    sm._settings_store = SimpleNamespace(
        async_load=AsyncMock(
            return_value={
                "zone_modes": "bad",
                "last_active_wall_time": float("nan"),
            }
        )
    )
    coord = SimpleNamespace(
        master_hvac_mode=HVAC_MODE_HEAT,
        _last_active_time=123.0,
        _climate_callbacks={},
        zone_manager=SimpleNamespace(load_state=MagicMock(), pre_window_state={}),
        demand_aggregator=SimpleNamespace(strategy="weighted"),
    )
    await sm.async_load_coordinator_storage(coord)
    assert sm.presets_heat == {}
    assert sm.presets_cool == {}
    assert coord._last_active_time == 123.0


def test_autotune_load_state_ignores_nonfinite_values() -> None:
    tuner = PassiveAutotuneObserver("climate.living")
    tuner.load_state(
        {
            "last_weekly_update": float("nan"),
            "manual_overrides": {"kp": "inf", "ki": 0.05},
            "baseline_pid": {"Kp": "nan", "Ki": 0.1, "Kd": 1.0},
            "completed_cycles": [{}] * 3,
            "learned_pid": {"Kp": True, "Ki": 0.1, "Kd": 1.0},
        }
    )
    assert math.isfinite(tuner.last_weekly_update)
    assert tuner.manual_overrides == {"Ki": 0.05}
    assert tuner._baseline_kp == 0.0


def test_hp_cooling_candidate_allows_underfloor_split_cooling_only() -> None:
    coord = SimpleNamespace(
        zones=[],
        resolve_zone_id=lambda z: z,
        get_zone_mode=lambda z: "primary",
    )
    hp = CentralHeatPumpBackend(_FakeHass(), coord, hp_type="climate", hp_entity="climate.hp")
    z_uf = {
        CONF_ZONE_NAME: "Living",
        "split_role": SPLIT_ROLE_COOLING_ONLY,
        "emitter_type": EMITTER_TYPE_UNDERFLOOR,
    }
    z_rad = {
        CONF_ZONE_NAME: "Bedroom",
        "split_role": SPLIT_ROLE_COOLING_ONLY,
        "emitter_type": "radiator",
    }
    assert hp._is_zone_cooling_candidate(z_uf) is True
    assert hp._is_zone_cooling_candidate(z_rad) is False


@pytest.mark.asyncio
async def test_frost_apply_zone_target_prefers_internal_hook() -> None:
    hass = _FakeHass()
    internal = AsyncMock()
    coord = SimpleNamespace(
        _climate_entities={"climate.living": SimpleNamespace(async_apply_internal_target=internal)},
        get_real_entity_id=lambda cid: "climate.living_real",
    )
    fm = FrostProtectionManager(hass, coord)
    await fm._async_apply_zone_target("climate.living", 12.0)
    internal.assert_awaited_once_with(12.0)
    assert hass.calls == []


def test_sync_manager_frost_vs_anti_seize_helper() -> None:
    coord = SimpleNamespace(
        frost_manager=SimpleNamespace(is_zone_in_frost_emergency=lambda cid: False),
        anti_seize_manager=SimpleNamespace(is_running=True),
    )
    sm = ZoneSyncManager(_FakeHass(), coord, "Living", "climate.living", [], [], {})
    assert sm._is_frost_emergency_override() is False
    assert sm._is_safety_open_override() is True


@pytest.mark.asyncio
async def test_mixer_frozen_latch_survives_idle_demand_drop() -> None:
    hass = _FakeHass()
    hass.set_state("number.valve", "0.0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.supply", "27.5", {"unit_of_measurement": "°C"})
    zone = {
        CONF_ZONE_NAME: "Floor",
        "climate_id": "climate.multizone_thermostat_floor",
        "emitter_type": EMITTER_TYPE_UNDERFLOOR,
        "mixing_valve_id": "m1",
    }
    coord = SimpleNamespace(
        zones=[zone],
        get_zone_mode=lambda z: "primary",
        resolve_zone_id=lambda z: z,
    )
    mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                "id": "m1",
                "name": "UFH",
                "mixer_type": MIXER_TYPE_DIRECT_0_10V,
                "valve_entity": "number.valve",
                "supply_temp_sensor": "sensor.supply",
                "emitter_type": EMITTER_TYPE_UNDERFLOOR,
                "min_flow_temp": 25.0,
                "max_flow_temp": 38.0,
            }
        ],
    )
    st = mgr.get_state("m1")
    st._frozen_tripped = True
    st._frozen_ref_temp = 27.5
    st.safety_state = "sensor_fault"
    st.status_reason = "FAULT - Frozen/detached supply sensor suspected"

    await mgr.async_update_all({"climate.multizone_thermostat_floor": 0.0}, now_mono=100.0)
    assert st._frozen_tripped is True
    assert st._frozen_ref_temp == 27.5
    assert st.safety_state == "sensor_fault"


@pytest.mark.asyncio
async def test_mixer_emergency_trip_survives_supply_unavailable() -> None:
    hass = _FakeHass()
    hass.set_state("number.valve", "0.0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.supply", "unavailable")
    zone = {
        CONF_ZONE_NAME: "Floor",
        "climate_id": "climate.multizone_thermostat_floor",
        "emitter_type": EMITTER_TYPE_UNDERFLOOR,
        "mixing_valve_id": "m1",
    }
    coord = SimpleNamespace(
        zones=[zone],
        get_zone_mode=lambda z: "primary",
        resolve_zone_id=lambda z: z,
    )
    mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                "id": "m1",
                "name": "UFH",
                "mixer_type": MIXER_TYPE_DIRECT_0_10V,
                "valve_entity": "number.valve",
                "supply_temp_sensor": "sensor.supply",
                "emitter_type": EMITTER_TYPE_UNDERFLOOR,
                "min_flow_temp": 25.0,
                "max_flow_temp": 38.0,
            }
        ],
    )
    st = mgr.get_state("m1")
    st.safety_state = "emergency_trip"
    st.status_reason = "Overtemp trip"

    await mgr.async_update_all({"climate.multizone_thermostat_floor": 80.0}, now_mono=100.0)
    assert st.safety_state == "emergency_trip"

    # Sensor returns still hot -> remains emergency_trip
    hass.set_state("sensor.supply", "42.0", {"unit_of_measurement": "°C"})
    await mgr.async_update_all({"climate.multizone_thermostat_floor": 80.0}, now_mono=120.0)
    assert st.safety_state == "emergency_trip"


@pytest.mark.asyncio
async def test_mixer_sensor_fault_no_redundant_writes_and_skips_antiseize() -> None:
    hass = _FakeHass()
    hass.set_state("number.valve", "0.0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.supply", "unavailable")
    zone = {
        CONF_ZONE_NAME: "Floor",
        "climate_id": "climate.multizone_thermostat_floor",
        "emitter_type": EMITTER_TYPE_UNDERFLOOR,
        "mixing_valve_id": "m1",
    }
    coord = SimpleNamespace(
        zones=[zone],
        get_zone_mode=lambda z: "primary",
        resolve_zone_id=lambda z: z,
    )
    mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                "id": "m1",
                "name": "UFH",
                "mixer_type": MIXER_TYPE_DIRECT_0_10V,
                "valve_entity": "number.valve",
                "supply_temp_sensor": "sensor.supply",
                "emitter_type": EMITTER_TYPE_UNDERFLOOR,
                "min_flow_temp": 25.0,
                "max_flow_temp": 38.0,
            }
        ],
    )
    st = mgr.get_state("m1")
    st.safety_state = "sensor_fault"
    st._last_sent_valve_pct = 0.0

    await mgr.async_update_all({"climate.multizone_thermostat_floor": 50.0}, now_mono=100.0)
    assert [c for c in hass.calls if c[0] == "number"] == []

    await mgr.async_exercise_anti_seize(duration_s=0.01)
    assert [c for c in hass.calls if c[0] == "number"] == []
