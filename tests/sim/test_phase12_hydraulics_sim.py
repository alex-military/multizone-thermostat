"""Multi-hour closed-loop physics simulation & extra unit tests for Phase 12."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.boiler.circulator_controller import (
    CirculatorManager,
)
from custom_components.multizone_thermostat.boiler.mixing_valve_controller import (
    MixingValveManager,
)
from custom_components.multizone_thermostat.boiler.opentherm_backend import (
    OpenThermBoilerBackend,
)
from custom_components.multizone_thermostat.boiler.plant_orchestrator import (
    PlantOrchestrator,
)
from custom_components.multizone_thermostat.boiler.pump_profiles import (
    PROFILE_GRUNDFOS_A,
)
from custom_components.multizone_thermostat.const import (
    CIRCULATOR_TYPE_ON_OFF,
    CIRCULATOR_TYPE_VARIABLE,
    CONF_CIRCULATOR_ENTITY,
    CONF_CIRCULATOR_ID,
    CONF_CIRCULATOR_MIN_SPEED,
    CONF_CIRCULATOR_NAME,
    CONF_CIRCULATOR_PROFILE,
    CONF_CIRCULATOR_RETURN_SENSOR,
    CONF_CIRCULATOR_SUPPLY_SENSOR,
    CONF_CIRCULATOR_TARGET_DELTA_T,
    CONF_CIRCULATOR_TYPE,
    CONF_MIXER_EMITTER_TYPE,
    CONF_MIXER_ID,
    CONF_MIXER_MAX_FLOW_TEMP,
    CONF_MIXER_MIN_FLOW_TEMP,
    CONF_MIXER_NAME,
    CONF_MIXER_PI_KI,
    CONF_MIXER_PI_KP,
    CONF_MIXER_PRIMARY_OFFSET,
    CONF_MIXER_SOFT_START_RATE,
    CONF_MIXER_SUPPLY_SENSOR,
    CONF_MIXER_TYPE,
    CONF_MIXER_VALVE_ENTITY,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    DOMAIN,
    EMITTER_TYPE_UNDERFLOOR,
    HVAC_MODE_HEAT,
    MIXER_TYPE_DIRECT_0_10V,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.multizone_thermostat.safety.anti_seize import AntiSeizeManager
from custom_components.multizone_thermostat.safety.dew_point_watchdog import (
    DewPointWatchdog,
)


class _SimHass:
    def __init__(self) -> None:
        self._states: dict[str, SimpleNamespace] = {}
        self.states = SimpleNamespace(get=lambda eid: self._states.get(eid))
        self.calls: list[tuple[str, str, dict]] = []
        self.valve_cmd: float = 0.0
        self.pump_duty: float = 98.0
        self.boiler_sp: float = 50.0

        async def _async_call(domain: str, service: str, data: dict, blocking: bool = False, context=None):
            self.calls.append((domain, service, dict(data)))
            eid = data.get("entity_id")
            if domain == "number" and service == "set_value":
                val = float(data["value"])
                if eid == "number.wb_mixer_0_10v":
                    self.valve_cmd = val
                    self.set_state(eid, str(val), {"min": 0, "max": 100, "step": 1})
                elif eid == "number.grundfos_pwm":
                    self.pump_duty = val
                    self.set_state(eid, str(val), {"min": 0, "max": 100, "step": 1})
                elif eid == "number.bosch_ot_flow":
                    self.boiler_sp = val
                    self.set_state(eid, str(val), {"min": 50, "max": 80, "step": 1, "unit_of_measurement": "°C"})
            elif domain == "switch" and service in ("turn_on", "turn_off"):
                self.set_state(eid, "on" if service == "turn_on" else "off")

        self.services = SimpleNamespace(async_call=AsyncMock(side_effect=_async_call))
        self.config = SimpleNamespace(units=SimpleNamespace(temperature_unit="°C"))

    def set_state(self, entity_id: str, state: str, attrs: dict | None = None) -> None:
        self._states[entity_id] = SimpleNamespace(
            entity_id=entity_id,
            state=state,
            attributes=dict(attrs or {}),
            last_updated=None,
        )


def _setup_wb_sim(inverted_wiring: bool = False):
    hass = _SimHass()
    hass.set_state("number.bosch_ot_flow", "50", {"min": 50, "max": 80, "step": 1, "unit_of_measurement": "°C"})
    hass.set_state("number.grundfos_pwm", "98", {"min": 0, "max": 100, "step": 1})
    hass.set_state("number.wb_mixer_0_10v", "0", {"min": 0, "max": 100, "step": 1})
    hass.set_state("sensor.ufh_supply", "20.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.ufh_return", "19.0", {"unit_of_measurement": "°C"})
    hass.set_state("sensor.outdoor", "4.0", {"unit_of_measurement": "°C"})

    zone = {
        CONF_ZONE_NAME: "Floor",
        "climate_id": make_zone_entity_id("Floor"),
        CONF_ZONE_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
        CONF_ZONE_CIRCULATOR_ID: "alpha1l",
        CONF_ZONE_MIXING_VALVE_ID: "wb_mix",
    }
    coord = SimpleNamespace(
        hass=hass,
        zones=[zone],
        weather_sensor_id="sensor.outdoor",
        has_mixing_valve=False,
        enable_gas_heater=True,
        enable_heat_pump=False,
        heat_pump_cooling=False,
        master_hvac_mode=HVAC_MODE_HEAT,
        required_primary_flow_temp=None,
        _has_active_direct_zones=False,
        _climate_entities={},
        _climate_callbacks={},
        _min_cycle_on=5,
        _min_cycle_off=5,
        get_master_state=lambda: True,
        get_zone_mode=lambda cid: "primary",
        resolve_zone_id=lambda cid: cid,
        get_persistent_data=lambda k, d=None: d,
        reset_last_active_time=lambda: None,
        record_diagnostic_event=lambda *a, **kw: None,
    )
    circ_mgr = CirculatorManager(
        hass,
        coord,
        [
            {
                CONF_CIRCULATOR_ID: "alpha1l",
                CONF_CIRCULATOR_NAME: "Grundfos ALPHA1 L",
                CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_VARIABLE,
                CONF_CIRCULATOR_ENTITY: "number.grundfos_pwm",
                CONF_CIRCULATOR_PROFILE: PROFILE_GRUNDFOS_A,
                CONF_CIRCULATOR_MIN_SPEED: 25.0,
                CONF_CIRCULATOR_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_CIRCULATOR_RETURN_SENSOR: "sensor.ufh_return",
                CONF_CIRCULATOR_TARGET_DELTA_T: 5.0,
            }
        ],
    )
    mixer_mgr = MixingValveManager(
        hass,
        coord,
        [
            {
                CONF_MIXER_ID: "wb_mix",
                CONF_MIXER_NAME: "WB7 Mixer",
                CONF_MIXER_TYPE: MIXER_TYPE_DIRECT_0_10V,
                CONF_MIXER_VALVE_ENTITY: "number.wb_mixer_0_10v",
                CONF_MIXER_SUPPLY_SENSOR: "sensor.ufh_supply",
                CONF_MIXER_EMITTER_TYPE: EMITTER_TYPE_UNDERFLOOR,
                CONF_MIXER_MIN_FLOW_TEMP: 25.0,
                CONF_MIXER_MAX_FLOW_TEMP: 38.0,
                CONF_MIXER_PRIMARY_OFFSET: 5.0,
                CONF_MIXER_SOFT_START_RATE: 4.0,
                CONF_MIXER_PI_KP: 4.0,
                CONF_MIXER_PI_KI: 0.02,
            }
        ],
    )
    coord.circulator_manager = circ_mgr
    coord.mixing_valve_manager = mixer_mgr
    coord.dew_point_watchdog = DewPointWatchdog(hass, coord, None)
    da = DemandAggregator(zones=[zone])
    da.set_zone_demand(zone["climate_id"], 85.0)
    ot = OpenThermBoilerBackend(hass, coord, "number.bosch_ot_flow", min_temp=50.0, max_temp=75.0)
    orch = PlantOrchestrator(hass, da, ot, coord, None)
    return hass, coord, zone, circ_mgr, mixer_mgr, orch


@pytest.mark.asyncio
async def test_4h_closed_loop_hydraulics_simulation_and_boiler_spike():
    """4-hour closed-loop simulation: soft-start, stability, boiler 70°C spike, Grundfos inverted PWM."""
    hass, coord, zone, circ_mgr, mixer_mgr, orch = _setup_wb_sim()
    t_supply = 20.0
    t_return = 19.0
    dt_s = 20.0
    tau_s = 90.0
    demands = {zone["climate_id"]: 85.0}
    max_supply = t_supply
    tail_errors: list[float] = []

    for step in range(720):  # 720 * 20s = 4 hours
        now = float(step * dt_s)
        t_primary = 70.0 if 400 <= step <= 430 else hass.boiler_sp

        # Step physics (3-way blending + first-order lag)
        frac = max(0.0, min(1.0, hass.valve_cmd / 100.0))
        t_blend = t_return + frac * (t_primary - t_return)
        alpha = dt_s / (tau_s + dt_s)
        t_supply += alpha * (t_blend - t_supply)
        t_return += (dt_s / 300.0) * ((t_supply - 4.5) - t_return)
        max_supply = max(max_supply, t_supply)

        hass.set_state("sensor.ufh_supply", f"{t_supply:.2f}", {"unit_of_measurement": "°C"})
        hass.set_state("sensor.ufh_return", f"{t_return:.2f}", {"unit_of_measurement": "°C"})

        await mixer_mgr.async_update_all(demands, circulator_manager=circ_mgr, now_mono=now)
        await circ_mgr.async_update_all(demands, blocked_circulators=mixer_mgr.get_blocked_circulator_ids(), now_mono=now)
        assert 10.0 <= hass.pump_duty <= 84.0
        assert hass.boiler_sp >= 50.0

        tgt = mixer_mgr.get_state("wb_mix").target_flow_temp
        if step >= 540 and tgt is not None:
            tail_errors.append(abs(t_supply - tgt))

    assert max_supply <= 40.5, f"UFH supply overshot safe limit: {max_supply:.2f}°C"
    assert max(tail_errors) <= 1.2, f"Closed-loop failed to settle: max tail error={max(tail_errors):.2f}°C"
    assert mixer_mgr.get_state("wb_mix").safety_state == "normal"

    # Shutdown drives Grundfos ALPHA1 L to 98% (OFF) and mixer to 0%
    await circ_mgr.async_emergency_stop_all("End of sim")
    await mixer_mgr.async_emergency_close_all()
    assert hass.pump_duty == 98.0
    assert hass.valve_cmd == 0.0


@pytest.mark.asyncio
async def test_closed_loop_inverted_wiring_triggers_anti_inversion_lockout():
    """When physical valve runs inverted (100 - cmd), Anti-Inversion Guard locks out and stops Grundfos pump."""
    hass, coord, zone, circ_mgr, mixer_mgr, _ = _setup_wb_sim(inverted_wiring=True)
    demands = {zone["climate_id"]: 85.0}
    hass.set_state("sensor.ufh_supply", "41.0", {"unit_of_measurement": "°C"})
    mixer_mgr.get_state("wb_mix").valve_position_pct = 0.0

    tripped = False
    for step in range(20):
        now = float(step * 20.0)
        # Inverted physical valve is open while commanded 0% -> supply climbs
        t_sup = 41.0 + step * 0.4
        hass.set_state("sensor.ufh_supply", f"{t_sup:.2f}", {"unit_of_measurement": "°C"})
        await mixer_mgr.async_update_all(demands, circulator_manager=circ_mgr, now_mono=now)
        await circ_mgr.async_update_all(demands, blocked_circulators=mixer_mgr.get_blocked_circulator_ids(), now_mono=now)
        if mixer_mgr.get_state("wb_mix").safety_state == "inversion_fault":
            tripped = True
            break

    assert tripped is True
    assert hass.pump_duty == 98.0  # Grundfos ALPHA1 L halted safely!
    assert hass.valve_cmd == 0.0


@pytest.mark.asyncio
async def test_diagnostics_exports_hydraulics_section():
    hass, coord, zone, circ_mgr, mixer_mgr, _ = _setup_wb_sim()
    coord.zone_manager = SimpleNamespace(current_global_preset="comfort")
    coord.zone_controller = SimpleNamespace(
        get_autotuner=lambda cid, mode=None: None,
        get_thermal_model=lambda cid: None,
        get_pid=lambda cid, mode=None: None,
        pids_cool={},
    )
    coord._pids = {}
    coord._pids_cool = {}
    coord._autotuners = {}
    coord._thermal_models = {}
    coord.boiler_mode = "opentherm"
    coord.boiler_switch = None
    coord.opentherm_entity = "number.bosch_ot_flow"
    coord.is_dhw_active = False
    coord._valve_delay = 0
    coord.get_zone_demand = lambda cid: 0.0
    coord.is_zone_in_frost_emergency = lambda cid: False
    coord._pre_window_state = {}
    coord._last_active_time = 10.0
    coord.plant_diagnostics = None
    coord.heat_pump_backend = None
    coord.anti_seize_manager = None
    coord.energy_manager = None
    coord.required_primary_flow_temp = 43.0
    entry = SimpleNamespace(entry_id="e1", version=2, domain=DOMAIN, title="MZ", data={}, options={})
    hass.data = {DOMAIN: {"e1": {"coordinator": coord}}}

    diag = await async_get_config_entry_diagnostics(hass, entry)
    assert "hydraulics" in diag
    assert "alpha1l" in diag["hydraulics"]["circulators"]
    assert "wb_mix" in diag["hydraulics"]["mixing_valves"]
    assert diag["hydraulics"]["required_primary_flow_temp"] == 43.0
    assert diag["zones"][zone["climate_id"]]["circulator_id"] == "alpha1l"
    assert diag["zones"][zone["climate_id"]]["mixing_valve_id"] == "wb_mix"


@pytest.mark.asyncio
async def test_direct_mixer_anti_seize_cycles_open_and_closes():
    hass, coord, zone, circ_mgr, mixer_mgr, _ = _setup_wb_sim()
    with patch("asyncio.sleep", new=AsyncMock()):
        await mixer_mgr.async_exercise_anti_seize(duration_s=10.0)
    valve_cmds = [c[2]["value"] for c in hass.calls if c[2].get("entity_id") == "number.wb_mixer_0_10v"]
    assert valve_cmds == [100.0, 0.0]


@pytest.mark.asyncio
async def test_circulator_per_circuit_trv_readiness_hold_and_grace():
    hass = _SimHass()
    hass.set_state("switch.p1", "off")
    hass.set_state("climate.trv_z1", "heat", {"position": 0, "hvac_action": "idle"})
    zone = {
        CONF_ZONE_NAME: "Z1",
        "climate_id": make_zone_entity_id("Z1"),
        CONF_ZONE_CLIMATES: ["climate.trv_z1"],
        CONF_ZONE_CIRCULATOR_ID: "p1",
    }
    coord = SimpleNamespace(
        zones=[zone],
        get_zone_mode=lambda cid: "primary",
        get_zone_demand=lambda cid: 60.0,
        resolve_zone_id=lambda cid: cid,
    )
    mgr = CirculatorManager(
        hass,
        coord,
        [{CONF_CIRCULATOR_ID: "p1", CONF_CIRCULATOR_TYPE: CIRCULATOR_TYPE_ON_OFF, CONF_CIRCULATOR_ENTITY: "switch.p1"}],
    )
    # Closed TRV holds circulator start
    await mgr.async_update_all({zone["climate_id"]: 60.0}, now_mono=0.0)
    assert mgr.get_state("p1").is_running is False
    assert mgr.get_state("p1").status_reason.startswith("HOLD_TRV_CLOSED")

    # After 120s grace period -> starts anyway
    await mgr.async_update_all({zone["climate_id"]: 60.0}, now_mono=121.0)
    assert mgr.get_state("p1").is_running is True
