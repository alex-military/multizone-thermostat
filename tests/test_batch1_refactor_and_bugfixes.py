"""Unit and regression tests for Batch 1 refactoring and Phase 12 bug fixes."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.multizone_thermostat.binary_sensor import (
    MultizoneCirculatorAnomalyBinarySensor,
)
from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorManager,
)
from custom_components.multizone_thermostat.boiler.heat_pump_backend import (
    CentralHeatPumpBackend,
)
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveManager,
)
from custom_components.multizone_thermostat.boiler.opentherm_backend import (
    OpenThermBoilerBackend,
)
from custom_components.multizone_thermostat.boiler.plant_helpers import (
    apply_mixing_primary_constraint,
    get_outdoor_temperature,
    get_plant_emitter_type,
    has_mixed_underfloor,
    resolve_direct_demand,
    resolve_effective_has_mixing,
)
from custom_components.multizone_thermostat.boiler.plant_orchestrator import (
    PlantOrchestrator,
)
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_OVERRUN,
    CONF_CIRCULATOR_TYPE,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_PRIMARY_OFFSET,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    MIXER_TYPE_MECHANICAL,
    ZONE_MODE_BYPASS,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.utils import (
    float_or,
    get_attrs,
    get_state,
    now_utc,
    opt_float,
    quantize_number_value,
    read_temp_sensor_c,
)


class _FakeHass:
    def __init__(self, initial_states: dict[str, SimpleNamespace] | None = None) -> None:
        self._states: dict[str, SimpleNamespace] = dict(initial_states or {})
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False, context=None):
            self.calls.append((domain, service, dict(data)))

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(
        self,
        entity_id: str,
        state: str,
        attrs: dict | None = None,
        last_updated: datetime | None = None,
    ) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            state=state,
            attributes=dict(attrs or {}),
            last_updated=last_updated,
        )


def test_utils_numeric_and_time_helpers() -> None:
    """Verify opt_float, float_or, now_utc, get_state, and get_attrs."""
    assert opt_float("12.5") == 12.5
    assert opt_float(7) == 7.0
    assert opt_float(None) is None
    assert opt_float("") is None
    assert opt_float(True) is None
    assert opt_float("nan") is None
    assert opt_float("inf") is None
    assert opt_float(MagicMock()) is None

    assert float_or("3.2", 9.0) == 3.2
    assert float_or(None, 9.0) == 9.0
    assert float_or(False, 4.0) == 4.0

    ts = now_utc()
    assert isinstance(ts, datetime)
    assert ts.tzinfo is not None

    hass = _FakeHass()
    hass.set_state("sensor.t", "21.5", {"unit_of_measurement": "°C"})
    st = get_state(hass, "sensor.t")
    assert st is not None
    assert get_state(hass, None) is None
    assert get_state(None, "sensor.t") is None
    assert get_attrs(st) == {"unit_of_measurement": "°C"}
    assert get_attrs(None) == {}


def test_utils_quantize_number_value_modes() -> None:
    """OpenTherm mode skips clamping while mixer mode clamps to [min, max]."""
    st = SimpleNamespace(attributes={"min": 20.0, "max": 60.0, "step": 1.0})
    assert quantize_number_value(75.4, st, clamp_bounds=False) == 75.0
    assert quantize_number_value(75.4, st, clamp_bounds=True) == 60.0
    assert quantize_number_value(10.2, st, clamp_bounds=True) == 20.0

    st_half = SimpleNamespace(attributes={"min": 0.0, "max": 10.0, "step": 0.5})
    assert quantize_number_value(3.3, st_half, clamp_bounds=True) == 3.5

    st_no_attrs = SimpleNamespace(attributes=None)
    assert quantize_number_value(3.37, st_no_attrs, clamp_bounds=False) == 3.37
    assert quantize_number_value(3.37, st_no_attrs, clamp_bounds=True) == 3.4


def test_utils_read_temp_sensor_c() -> None:
    """Verify read_temp_sensor_c error reasons and Fahrenheit conversion."""
    hass = _FakeHass()
    assert read_temp_sensor_c(hass, None) == (None, None)
    assert read_temp_sensor_c(hass, "sensor.missing") == (None, "unavailable")

    hass.set_state("sensor.unavail", "unavailable")
    assert read_temp_sensor_c(hass, "sensor.unavail") == (None, "unavailable")

    hass.set_state("sensor.bad", "abc")
    assert read_temp_sensor_c(hass, "sensor.bad") == (None, "non-numeric")

    hass.set_state("sensor.inf", "inf")
    assert read_temp_sensor_c(hass, "sensor.inf") == (None, "non-finite")

    old_ts = datetime.now(timezone.utc) - timedelta(seconds=600)
    hass.set_state("sensor.stale", "25.0", {"unit_of_measurement": "°C"}, last_updated=old_ts)
    assert read_temp_sensor_c(hass, "sensor.stale", stale_s=300.0) == (None, "stale")

    hass.set_state("sensor.f", "68.0", {"unit_of_measurement": "°F"})
    temp_c, err = read_temp_sensor_c(hass, "sensor.f")
    assert err is None
    assert temp_c == pytest.approx(20.0, abs=0.1)


def test_plant_helpers_basic_and_mixing() -> None:
    """Verify plant_helpers functions directly."""
    hass = _FakeHass()
    hass.set_state("weather.home", "sunny", {"temperature": 5.0, "temperature_unit": "°C"})
    zones = [
        {CONF_ZONE_NAME: "Living", "climate_id": "climate.living", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_RADIATOR},
        {CONF_ZONE_NAME: "Bath", "climate_id": "climate.bath", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR},
    ]
    mixer_mgr = SimpleNamespace(
        has_mixing_valves=True,
        get_zone_mixer_id=lambda zcid: "mix_ufh" if zcid == "climate.bath" else None,
    )
    coord = SimpleNamespace(
        weather_sensor_id="weather.home",
        zones=zones,
        mixing_valve_manager=mixer_mgr,
        required_primary_flow_temp=43.0,
        _has_active_direct_zones=True,
        _direct_zones_demand=40.0,
    )
    assert get_outdoor_temperature(hass, coord) == 5.0
    assert get_plant_emitter_type(coord, "Living") == EMITTER_TYPE_RADIATOR
    assert get_plant_emitter_type(coord) == EMITTER_TYPE_UNDERFLOOR
    assert has_mixed_underfloor(coord) is True
    assert resolve_effective_has_mixing(coord, False) is True
    assert resolve_direct_demand(coord, 100.0) == 40.0
    assert apply_mixing_primary_constraint(coord, 51.0, 35.0, 75.0, 1.0, False) == 51.0
    assert apply_mixing_primary_constraint(coord, 39.0, 35.0, 75.0, 1.0, False) == 43.0
    # When no direct zones active, follow required_primary_flow_temp directly
    coord._has_active_direct_zones = False
    assert resolve_direct_demand(coord, 100.0) == 100.0
    assert apply_mixing_primary_constraint(coord, 75.0, 35.0, 75.0, 1.0, False) == 43.0


@pytest.mark.asyncio
async def test_bug1_circulator_fault_clears_after_mixer_reset_when_idle() -> None:
    """Bug #1: resetting a tripped mixer while idle clears circulator emergency_stopped fault without overrun."""
    hass = _FakeHass()
    hass.set_state("switch.pump_ufh", "off")
    hass.set_state("sensor.ufh_supply", "35.0", {"unit_of_measurement": "°C"})

    zone = {
        CONF_ZONE_NAME: "UFH Zone",
        "climate_id": make_zone_entity_id("UFH Zone"),
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
        CONF_ZONE_CIRCULATOR_ID: "pump_ufh",
        CONF_ZONE_MIXING_VALVE_ID: "mix_ufh",
    }
    coord = SimpleNamespace(
        zones=[zone],
        get_zone_mode=lambda cid: "primary",
        master_device_id=None,
    )
    circ_mgr = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "pump_ufh",
                CONF_CIRCULATOR_NAME: "UFH Pump",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
                CONF_CIRCULATOR_ENTITY: "switch.pump_ufh",
                CONF_CIRCULATOR_OVERRUN: 180,
            }
        ],
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "mix_ufh",
                CONF_MIXER_NAME: "UFH Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_MIXER_MIN_FLOW_TEMP: 20.0,
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_PRIMARY_OFFSET: 5.0,
                CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            }
        ],
    )
    coord.circulator_manager = circ_mgr
    coord.mixing_valve_manager = mixer_mgr

    anomaly_sensor = MultizoneCirculatorAnomalyBinarySensor(coord, "entry1", "pump_ufh", "UFH Pump")

    # Simulate mixer safety block causing circulator emergency stop
    await circ_mgr.async_update_all(
        zone_demands={zone["climate_id"]: 50.0},
        hvac_mode=HVAC_MODE_HEAT,
        blocked_circulators={"pump_ufh"},
        now_mono=10.0,
    )
    p_state = circ_mgr.get_state("pump_ufh")
    assert p_state is not None
    assert p_state.fault == "emergency_stopped"
    assert anomaly_sensor.is_on is True

    # Reset mixer lockout and update circulator while zone demand is 0%
    assert mixer_mgr.reset_safety_lockout("mix_ufh") is True
    await circ_mgr.async_update_all(
        zone_demands={zone["climate_id"]: 0.0},
        hvac_mode=HVAC_MODE_HEAT,
        blocked_circulators=set(),
        now_mono=20.0,
    )
    assert p_state.fault == "none"
    assert anomaly_sensor.is_on is False
    assert p_state.in_overrun is False
    assert p_state.is_running is False


@pytest.mark.asyncio
async def test_bug2_mixed_plant_direct_radiators_use_own_demand() -> None:
    """Bug #2: OpenTherm and HP evaluate direct radiator curve at direct demand (40%), not UFH aggregate (100%)."""
    hass = _FakeHass()
    hass.set_state("number.ot_target", "40.0", {"min": 35.0, "max": 75.0, "step": 1.0})
    hass.set_state("number.hp_target", "30.0", {"min": 25.0, "max": 55.0, "step": 1.0})
    hass.set_state("sensor.ufh_supply", "32.0", {"unit_of_measurement": "°C"})

    z_rad = {
        CONF_ZONE_NAME: "Radiators",
        "climate_id": make_zone_entity_id("Radiators"),
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_RADIATOR,
    }
    z_ufh = {
        CONF_ZONE_NAME: "Underfloor",
        "climate_id": make_zone_entity_id("Underfloor"),
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
        CONF_ZONE_MIXING_VALVE_ID: "mix_ufh",
    }

    agg = DemandAggregator([z_rad, z_ufh])
    agg.set_zone_demand(z_rad["climate_id"], 40.0)
    agg.set_zone_demand(z_ufh["climate_id"], 100.0)

    coord = SimpleNamespace(
        hass=hass,
        zones=[z_rad, z_ufh],
        weather_sensor_id=None,
        has_mixing_valve=False,
        required_primary_flow_temp=None,
        _has_active_direct_zones=False,
        _direct_zones_demand=0.0,
        get_zone_mode=lambda cid: "primary",
        get_persistent_data=lambda key, default=None: default,
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "mix_ufh",
                CONF_MIXER_NAME: "UFH Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_MIXER_MIN_FLOW_TEMP: 20.0,
                CONF_MIXER_MAX_FLOW_TEMP: 40.0,
                CONF_MIXER_PRIMARY_OFFSET: 3.0,
                CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
            }
        ],
    )
    coord.mixing_valve_manager = mixer_mgr

    # Prime valid supply sensor and run hydraulics orchestrator step
    orch = PlantOrchestrator(hass, agg, None, coord)
    await orch._async_update_hydraulics(HVAC_MODE_HEAT, frost_emergency=False)
    await orch._async_update_hydraulics(HVAC_MODE_HEAT, frost_emergency=False)

    assert coord._has_active_direct_zones is True
    assert coord._direct_zones_demand == pytest.approx(40.0)
    assert coord.required_primary_flow_temp == pytest.approx(43.0)

    # OpenTherm 35..75°C with direct=40% => 35 + 0.4 * 40 = 51.0°C (NOT 75.0°C!)
    ot = OpenThermBoilerBackend(hass, coord, "number.ot_target", min_temp=35.0, max_temp=75.0)
    await ot.async_update(demand=100.0, peak_zone="Underfloor", frost_emergency=False)
    ot_calls = [c for c in hass.calls if c[2].get("entity_id") == "number.ot_target"]
    assert ot_calls
    assert ot_calls[-1][2]["value"] == pytest.approx(51.0)

    # Heat Pump 25..55°C with direct=40% => 25 + 0.4 * 30 = 37.0°C, raised by req_primary=43.0°C => 43.0°C (NOT 55.0°C!)
    coord.required_primary_flow_temp = 41.0
    hp = CentralHeatPumpBackend(hass, coord, "opentherm", "number.hp_target", min_temp=25.0, max_temp=55.0)
    await hp.async_update(demand=100.0, peak_zone="Underfloor", frost_emergency=False, hvac_mode=HVAC_MODE_HEAT)
    hp_calls = [c for c in hass.calls if c[2].get("entity_id") == "number.hp_target"]
    assert hp_calls
    assert hp_calls[-1][2]["value"] == pytest.approx(41.0)


def test_bug3_cooling_eligibility_and_blocked_circuits() -> None:
    """Bug #3: COOL mode filters ineligible zones in _collect_zone_demands and skips blocked circuits."""
    hass = _FakeHass()
    z_rad = {CONF_ZONE_NAME: "Rad", "climate_id": "climate.rad", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_RADIATOR}
    z_split = {CONF_ZONE_NAME: "Split", "climate_id": "climate.split", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR}
    z_ok = {CONF_ZONE_NAME: "FloorOK", "climate_id": "climate.floor_ok", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR}
    z_bypass = {CONF_ZONE_NAME: "Bypass", "climate_id": "climate.bypass", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR}
    z_fault = {CONF_ZONE_NAME: "Fault", "climate_id": "climate.fault", CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR}
    z_locked = {
        CONF_ZONE_NAME: "Locked",
        "climate_id": "climate.locked",
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
        CONF_ZONE_MIXING_VALVE_ID: "mix_locked",
    }
    z_pump_bad = {
        CONF_ZONE_NAME: "PumpBad",
        "climate_id": "climate.pump_bad",
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
        CONF_ZONE_CIRCULATOR_ID: "pump_bad",
    }

    zones = [z_rad, z_split, z_ok, z_bypass, z_fault, z_locked, z_pump_bad]
    climates = {
        "climate.rad": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=27.0, target_temperature=24.0),
        "climate.split": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=27.0, target_temperature=24.0),
        "climate.floor_ok": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=25.0, target_temperature=24.0),
        "climate.bypass": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=28.0, target_temperature=24.0),
        "climate.fault": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=28.0, target_temperature=24.0),
        "climate.locked": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=28.0, target_temperature=24.0),
        "climate.pump_bad": SimpleNamespace(hvac_mode=HVAC_MODE_COOL, current_temperature=28.0, target_temperature=24.0),
    }

    agg = DemandAggregator(zones)
    agg.set_zone_demand("climate.rad", 80.0)
    agg.set_zone_demand("climate.split", 70.0)
    agg.set_zone_demand("climate.floor_ok", 0.0)  # should get delta > 0.2 fallback: 1.0 * 50 = 50.0
    agg.set_zone_demand("climate.bypass", 90.0)
    agg.set_zone_demand("climate.fault", 95.0)
    agg.set_zone_demand("climate.locked", 85.0)
    agg.set_zone_demand("climate.pump_bad", 88.0)

    coord = SimpleNamespace(
        zones=zones,
        _climate_entities=climates,
        zone_manager=SimpleNamespace(get_zone=lambda cid: next((z for z in zones if z["climate_id"] == cid), None)),
        get_zone_mode=lambda cid: ZONE_MODE_BYPASS if cid == "climate.bypass" else "primary",
        can_zone_hydronic_cool=lambda cid: cid != "climate.rad",
        split_manager=SimpleNamespace(
            has_split=lambda cid: cid == "climate.split",
            is_split_active=lambda cid: cid == "climate.split",
        ),
        plant_diagnostics=SimpleNamespace(
            has_critical_sensor_fault=lambda cid: cid == "climate.fault",
        ),
    )

    circ_mgr = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "pump_bad",
                CONF_CIRCULATOR_NAME: "Bad Pump",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF,
                CONF_CIRCULATOR_ENTITY: "switch.bad_pump",
            }
        ],
    )
    circ_mgr.get_state("pump_bad").fault = "entity_unavailable"

    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "mix_locked",
                CONF_MIXER_NAME: "Locked Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_MECHANICAL,
            }
        ],
    )
    mixer_mgr.get_state("mix_locked").safety_state = "condensation_lockout"

    coord.circulator_manager = circ_mgr
    coord.mixing_valve_manager = mixer_mgr

    orch = PlantOrchestrator(hass, agg, None, coord)

    cool_demands = orch._collect_zone_demands(hvac_mode=HVAC_MODE_COOL)
    assert cool_demands["climate.rad"] == 0.0
    assert cool_demands["climate.split"] == 0.0
    assert cool_demands["climate.bypass"] == 0.0
    assert cool_demands["climate.fault"] == 0.0
    assert cool_demands["climate.floor_ok"] == pytest.approx(50.0)

    # _calculate_cooling_demand must skip locked mixer and faulted circulator
    peak_dem, peak_zone = orch._calculate_cooling_demand()
    assert peak_zone == "climate.floor_ok"
    assert peak_dem == pytest.approx(50.0)
