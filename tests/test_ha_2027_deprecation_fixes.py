"""Regression tests for HA 2026.12 / 2027.x deprecation fixes.

Ensures:
- Deprecated ClimateEntity.current_temperature / .target_temperature are never
  accessed when native_current_temperature / native_target_temperature exist
  (including when they return None).
- Deprecated DeviceRegistry.async_get_device is never called when
  async_get_device_by_identifier is available.
- Legacy stubs and bare MagicMock objects continue to work seamlessly.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.multizone_thermostat.boiler.heat_pump_backend import (
    CentralHeatPumpBackend,
)
from custom_components.multizone_thermostat.boiler.plant_orchestrator import (
    PlantOrchestrator,
)
from custom_components.multizone_thermostat.calendar_manager import CalendarManager
from custom_components.multizone_thermostat.config_flow.options_flow import (
    MultizoneOptionsFlow,
)
from custom_components.multizone_thermostat.const import (
    CONF_ZONES,
    CONF_ZONE_NAME,
    DOMAIN,
    GLOBAL_PRESET_MANUAL,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    ZONE_MODE_PRIMARY,
    async_get_device_by_identifier_compat,
    get_climate_current_temperature,
    get_climate_target_temperature,
    make_zone_entity_id,
)
from custom_components.multizone_thermostat.demand_aggregator import DemandAggregator
from custom_components.multizone_thermostat.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.multizone_thermostat.schedule.smart_return import (
    SmartReturnPlanner,
)
from custom_components.multizone_thermostat.zone_controller import ZoneController
from custom_components.multizone_thermostat.zone_manager import ZoneManager


class _StrictHA2026ClimateEntity:
    """Mimics HA 2026.12+ ClimateEntity raising if deprecated properties are read."""

    def __init__(
        self,
        current: float | None,
        target: float | None,
        hvac_mode: str = HVAC_MODE_HEAT,
        hvac_action: str = "heating",
        preset_mode: str | None = "comfort",
        entity_id: str = "climate.multizone_thermostat_salone",
        humidity: float | None = 55.0,
    ) -> None:
        self._native_current = current
        self._native_target = target
        self.hvac_mode = hvac_mode
        self.hvac_action = hvac_action
        self.preset_mode = preset_mode
        self.entity_id = entity_id
        self.native_temperature_unit = "°C"
        self.current_humidity = humidity
        self._pending_trv_targets = {}
        self._last_known_trv_targets = {}

    @property
    def native_current_temperature(self) -> float | None:
        return self._native_current

    @property
    def native_target_temperature(self) -> float | None:
        return self._native_target

    @property
    def current_temperature(self):
        raise AssertionError("deprecated current_temperature property accessed")

    @property
    def target_temperature(self):
        raise AssertionError("deprecated target_temperature property accessed")

    def get_trv_health(self):
        return {}


class _StrictHA2027DeviceRegistry:
    """Mimics HA 2027.8+ DeviceRegistry raising if async_get_device is called."""

    def __init__(self, devices: dict[tuple[tuple[str, str], str], object]) -> None:
        self._devices = devices
        self.removed: list[str] = []
        self.calls: list[tuple[tuple[str, str], str]] = []

    def async_get_device_by_identifier(
        self, identifier: tuple[str, str], config_entry_id: str
    ):
        self.calls.append((identifier, config_entry_id))
        return self._devices.get((identifier, config_entry_id))

    def async_get_device(self, *args, **kwargs):
        raise AssertionError("deprecated async_get_device called")

    def async_remove_device(self, device_id: str) -> None:
        self.removed.append(device_id)


def _make_hass_states(states_map: dict | None = None):
    hass = MagicMock()
    mapping = states_map or {}
    hass.states.get.side_effect = lambda eid: mapping.get(eid)
    hass.services.async_call = AsyncMock()
    hass.config.units.temperature_unit = "°C"
    return hass


def test_temp_compat_helpers_strict_and_legacy():
    strict = _StrictHA2026ClimateEntity(current=19.5, target=21.0)
    assert get_climate_current_temperature(strict) == pytest.approx(19.5)
    assert get_climate_target_temperature(strict) == pytest.approx(21.0)

    # Returning None from native_* MUST NOT fall back to deprecated property
    strict_none = _StrictHA2026ClimateEntity(current=None, target=None)
    assert get_climate_current_temperature(strict_none) is None
    assert get_climate_current_temperature(strict_none, default=False) is None
    assert get_climate_target_temperature(strict_none) is None

    # Entity with no temperature attrs preserves caller default (e.g. False)
    empty = SimpleNamespace()
    assert get_climate_current_temperature(empty, default=False) is False
    assert get_climate_target_temperature(empty, default=False) is False
    assert get_climate_current_temperature(None, default=False) is False

    # Legacy entity with only deprecated attributes still works
    legacy = SimpleNamespace(current_temperature=18.2, target_temperature=20.4)
    assert get_climate_current_temperature(legacy) == pytest.approx(18.2)
    assert get_climate_target_temperature(legacy) == pytest.approx(20.4)

    # Bare MagicMock with only legacy attribute set still works
    mock_legacy = MagicMock()
    mock_legacy.current_temperature = 17.9
    mock_legacy.target_temperature = 22.1
    assert get_climate_current_temperature(mock_legacy) == pytest.approx(17.9)
    assert get_climate_target_temperature(mock_legacy) == pytest.approx(22.1)


@pytest.mark.asyncio
async def test_plant_orchestrator_uses_native_temps_only():
    cid = make_zone_entity_id("Salone")
    hass = _make_hass_states()
    ent = _StrictHA2026ClimateEntity(current=18.0, target=21.0, entity_id=cid)
    ent_none = _StrictHA2026ClimateEntity(
        current=None,
        target=21.0,
        entity_id=make_zone_entity_id("Camera"),
    )
    cid_none = ent_none.entity_id

    captured_states = {}

    async def fake_update_zone(zone_id, state_obj):
        captured_states[zone_id] = state_obj
        return 50.0 if zone_id == cid else 0.0

    zone_ctrl = MagicMock()
    zone_ctrl.async_update_zone = AsyncMock(side_effect=fake_update_zone)

    agg = DemandAggregator()
    agg.set_zone_demand(cid, 40.0)
    agg.set_zone_demand(cid_none, 30.0)

    coord = SimpleNamespace(
        hass=hass,
        zones=[{CONF_ZONE_NAME: "Salone"}, {CONF_ZONE_NAME: "Camera"}],
        _climate_entities={cid: ent, cid_none: ent_none},
        zone_controller=zone_ctrl,
        demand_aggregator=agg,
        get_master_state=lambda: True,
        master_hvac_mode=HVAC_MODE_HEAT,
        enable_gas_heater=True,
        enable_heat_pump=False,
        heat_pump_backend=None,
        heat_pump_cooling=False,
        is_dhw_active=False,
        frost_manager=None,
        plant_diagnostics=None,
        energy_manager=None,
        split_manager=None,
        get_zone_mode=lambda _c: ZONE_MODE_PRIMARY,
        resolve_zone_id=lambda c: c,
        _climate_callbacks={},
    )

    boiler = MagicMock()
    boiler.async_update = AsyncMock()
    orch = PlantOrchestrator(hass, agg, boiler, coord)

    # Proactive refresh fallback (line 229)
    await orch._async_refresh_zones_proactively(force=True)
    assert captured_states[cid].attributes["current_temperature"] == pytest.approx(18.0)
    assert captured_states[cid].attributes["temperature"] == pytest.approx(21.0)
    assert "current_temperature" not in captured_states[cid_none].attributes

    # Heating arbitration (lines 546 & 624): ent_none demand must be zeroed
    await orch._async_update_boiler(force_refresh_zones=False)
    assert agg.get_zone_demand(cid_none) == 0.0
    boiler.async_update.assert_awaited()

    # Cooling demand fallback (line 330)
    agg.set_zone_demand(cid, 0.0)
    ent._native_current = 26.0
    ent._native_target = 24.0
    ent.hvac_mode = HVAC_MODE_COOL
    cool_dem, cool_peak = orch._calculate_cooling_demand()
    assert cool_peak == cid
    assert cool_dem == pytest.approx(100.0)


@pytest.mark.asyncio
async def test_zone_manager_zone_controller_diagnostics_hp_calendar_smart_return():
    cid = make_zone_entity_id("Salone")
    ent = _StrictHA2026ClimateEntity(current=19.0, target=21.5, entity_id=cid, humidity=60.0)
    hass = _make_hass_states()

    # ZoneManager.async_set_global_preset (line 284)
    coord_zm = MagicMock()
    coord_zm.zones = [{CONF_ZONE_NAME: "Salone", "climate_id": cid}]
    coord_zm._climate_entities = {cid: ent}
    coord_zm._select_entities = {}
    coord_zm.master_hvac_mode = HVAC_MODE_HEAT
    zm = ZoneManager(hass, coord_zm)
    zm._current_global_preset = GLOBAL_PRESET_MANUAL
    await zm.async_set_global_preset("comfort")
    assert zm._presets_heat["manual"][cid]["target_temp"] == pytest.approx(21.5)

    # ZoneController.get_zone_demand_attributes (line 230)
    coord_zc = MagicMock()
    coord_zc.zones = [{CONF_ZONE_NAME: "Salone", "climate_id": cid}]
    coord_zc._climate_entities = {cid: ent}
    coord_zc.resolve_zone_id = lambda c: c
    zc = ZoneController(hass, coord_zc)
    zc._last_zone_telemetry[cid] = {"active_track": "heat", "control_mode": "off"}
    fake_pid = MagicMock()
    fake_pid.get_diagnostics.return_value = {"pid_target": 15.0, "kp": 1, "ki": 0, "kd": 0}
    zc._pids_heat[cid] = fake_pid
    attrs = zc.get_zone_demand_attributes(cid)
    assert attrs["set_point"] == pytest.approx(21.5)

    # SmartReturnPlanner.get_zone_current_temp (line 98)
    sr = SmartReturnPlanner(coord_zc, hass=hass)
    assert sr.get_zone_current_temp(cid) == pytest.approx(19.0)

    # diagnostics.async_get_config_entry_diagnostics (lines 198-199)
    entry = SimpleNamespace(
        entry_id="entry_1", version=2, domain=DOMAIN, title="MZ", data={}, options={}
    )
    coord_diag = MagicMock()
    coord_diag.zones = [{CONF_ZONE_NAME: "Salone", "climate_id": cid}]
    coord_diag._climate_entities = {cid: ent}
    coord_diag._pids = {}
    coord_diag._pids_cool = {}
    coord_diag.zone_controller.get_autotuner.return_value = None
    coord_diag.zone_controller.get_thermal_model.return_value = None
    coord_diag.plant_diagnostics = None
    coord_diag.heat_pump_backend = None
    coord_diag.anti_seize_manager = None
    coord_diag.get_zone_mode.return_value = ZONE_MODE_PRIMARY
    coord_diag.get_zone_demand.return_value = 0.0
    coord_diag.is_zone_in_frost_emergency.return_value = False
    coord_diag.diagnostics_history = []
    coord_diag.energy_manager = None
    coord_diag._last_active_time = 0.0
    coord_diag.is_dhw_active = False
    coord_diag.get_master_state.return_value = True
    coord_diag.zone_manager.current_global_preset = "comfort"
    coord_diag.get_persistent_data.return_value = True
    hass.data = {DOMAIN: {"entry_1": {"coordinator": coord_diag}}}
    diag = await async_get_config_entry_diagnostics(hass, entry)
    z_diag = diag["zones"][cid]
    assert z_diag["current_temperature"] == pytest.approx(19.0)
    assert z_diag["target_temperature"] == pytest.approx(21.5)

    # CentralHeatPumpBackend._calculate_safe_cooling_min_temp (line 509)
    ent.hvac_mode = HVAC_MODE_COOL
    coord_hp = MagicMock()
    coord_hp.zones = [{CONF_ZONE_NAME: "Salone", "climate_id": cid}]
    coord_hp._climate_entities = {cid: ent}
    coord_hp.weather_sensor_id = None
    coord_hp.split_manager = None
    hp = CentralHeatPumpBackend(
        hass, coord_hp, hp_type="climate", hp_entity="climate.hp", cool_min_temp=7.0
    )
    safe_min = hp._calculate_safe_cooling_min_temp()
    # Dew point at 19.0°C, 60% RH is ~11.1°C -> safe floor ~13.1°C
    assert safe_min > 12.0

    # CalendarManager smart start temp lookup (line 361)
    ent.hvac_mode = HVAC_MODE_HEAT
    coord_cal = MagicMock()
    coord_cal.hass = hass
    coord_cal.zones = [{CONF_ZONE_NAME: "Salone"}]
    coord_cal._climate_entities = {cid: ent}
    coord_cal.master_hvac_mode = HVAC_MODE_HEAT
    coord_cal.zone_manager.current_global_preset = "comfort"
    coord_cal.zone_manager.get_preset_temperature.return_value = 22.0
    coord_cal.zone_controller.thermal_models = {cid: SimpleNamespace(heating_rate=2.0)}
    coord_cal._climate_callbacks = {}
    cal = CalendarManager(coord_cal)
    now = datetime(2026, 12, 26, 10, 0, tzinfo=timezone.utc)
    future_ev = {
        "start": (now + timedelta(minutes=30)).isoformat(),
        "summary": "Comfort",
    }
    await cal._async_process_calendar_events([], future_ev, now)
    assert cal.smart_start_overrides.get(cid) == pytest.approx(22.0)


def test_device_registry_compat_and_remove_zone_strict():
    dev = SimpleNamespace(id="dev_1")
    strict_reg = _StrictHA2027DeviceRegistry({((DOMAIN, "entry_1_zone_room_1"), "entry_1"): dev})
    assert (
        async_get_device_by_identifier_compat(
            strict_reg, (DOMAIN, "entry_1_zone_room_1"), "entry_1"
        )
        is dev
    )
    assert strict_reg.calls == [((DOMAIN, "entry_1_zone_room_1"), "entry_1")]

    # Legacy registry without async_get_device_by_identifier
    legacy_calls = []

    class _LegacyReg:
        def async_get_device(self, identifiers=None):
            legacy_calls.append(identifiers)
            return dev

    assert (
        async_get_device_by_identifier_compat(
            _LegacyReg(), (DOMAIN, "entry_1_zone_room_1"), "entry_1"
        )
        is dev
    )
    assert legacy_calls == [{(DOMAIN, "entry_1_zone_room_1")}]

    # Bare MagicMock that only configures async_get_device
    mock_reg = MagicMock()
    mock_reg.async_get_device = MagicMock(return_value=dev)
    assert (
        async_get_device_by_identifier_compat(
            mock_reg, (DOMAIN, "entry_1_zone_room_1"), "entry_1"
        )
        is dev
    )
    mock_reg.async_get_device.assert_called_once_with(identifiers={(DOMAIN, "entry_1_zone_room_1")})

    # Options flow remove_zone uses async_get_device_by_identifier on HA 2027.8+
    flow = MultizoneOptionsFlow()
    flow.hass = _make_hass_states()
    flow.config_entry = SimpleNamespace(entry_id="entry_1", data={CONF_ZONES: []}, options={})
    flow._zones = [{CONF_ZONE_NAME: "Room 1"}]
    flow._save_options = MagicMock(return_value={"type": "create_entry"})
    ent_reg = MagicMock()
    ent_reg.async_get_entity_id.return_value = None
    with (
        patch("homeassistant.helpers.entity_registry.async_get", return_value=ent_reg),
        patch(
            "homeassistant.helpers.entity_registry.async_entries_for_device",
            return_value=[SimpleNamespace(entity_id="sensor.room_1_temp")],
        ),
        patch("homeassistant.helpers.device_registry.async_get", return_value=strict_reg),
        patch(
            "custom_components.multizone_thermostat.config_flow.options_flow._remove_entity_from_registry"
        ),
    ):
        asyncio.run(flow.async_step_remove_zone({"zone_name": "Room 1"}))

    assert "dev_1" in strict_reg.removed
    ent_reg.async_remove.assert_called_with("sensor.room_1_temp")
