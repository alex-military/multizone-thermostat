from __future__ import annotations

from datetime import timedelta
import logging
import math
from typing import Any

try:
    from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
except ImportError:
    from homeassistant.components.sensor import SensorEntity, SensorStateClass

    class SensorDeviceClass:  # type: ignore[no-redef]
        """Fallback SensorDeviceClass for minimal test stubs."""

        DURATION = "duration"

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.const import PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)

from .const import (
    DOMAIN,
    CONF_ZONES,
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_HUMIDITY_SENSOR,
    CONF_ZONE_WINDOW_SENSOR,
    from_celsius,
    get_zone_role,
    is_diagnostic_zone,
    make_circulator_device_info,
    make_hydraulic_slug,
    make_mixer_device_info,
    make_zone_entity_id,
    make_via_device_kwargs,
    make_zone_device_info,
    to_celsius,
)
from .boiler.circulator_controller import CirculatorManager
from .boiler.mixing_valve_controller import MixingValveManager

_LOGGER = logging.getLogger(__name__)


def _tracked_zone_entities(coordinator: Any, climate_id: str, include_diag_temp: bool = False) -> list[str]:
    """Return deduplicated entity IDs to track for a zone (including renamed IDs and diag sensors)."""
    tracked: list[str] = []
    if isinstance(climate_id, str) and climate_id:
        tracked.append(climate_id)
    get_real = getattr(coordinator, "get_real_entity_id", None) if coordinator is not None else None
    if callable(get_real):
        resolved = get_real(climate_id)
        if isinstance(resolved, str) and resolved and resolved not in tracked:
            tracked.append(resolved)
    if include_diag_temp and coordinator is not None:
        zm = getattr(coordinator, "zone_manager", None)
        zone_conf = zm.get_zone(climate_id) if zm and callable(getattr(zm, "get_zone", None)) else None
        if isinstance(zone_conf, dict) and is_diagnostic_zone(zone_conf):
            t_sensor = zone_conf.get(CONF_ZONE_TEMP_SENSOR) or zone_conf.get("temp_sensor")
            if isinstance(t_sensor, str) and t_sensor and t_sensor not in tracked:
                tracked.append(t_sensor)
    return tracked


def _is_fahrenheit_system(hass: Any) -> bool:
    """Return True if Home Assistant is configured to display Fahrenheit temperatures."""
    cfg = getattr(hass, "config", None)
    units = getattr(cfg, "units", None) if cfg is not None else None
    temp_unit = getattr(units, "temperature_unit", None) if units is not None else None
    if temp_unit is None:
        return False
    return str(temp_unit).strip().lower() in (
        "°f",
        "f",
        "fahrenheit",
        str(getattr(UnitOfTemperature, "FAHRENHEIT", "°F")).lower(),
    )


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up demand and diagnostic sensors for each virtual thermostat and plant."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]
    zones = getattr(coordinator, "zones", None) or []

    entities: list[SensorEntity] = []

    # Plant-wide diagnostic sensors
    if hasattr(coordinator, "plant_diagnostics"):
        entities.append(MultizonePlantHealthSensor(hass, config_entry.entry_id, coordinator))
        entities.append(MultizoneBoilerCyclesSensor(hass, config_entry.entry_id, coordinator))
        entities.append(MultizoneBoilerDailyRuntimeSensor(hass, config_entry.entry_id, coordinator))
        entities.append(MultizoneMasterDemandSensor(hass, config_entry.entry_id, coordinator))

    for zone in zones:
        climate_entity_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
        name = zone.get(CONF_ZONE_NAME, climate_entity_id.split(".")[-1].replace("_", " ").title())
        if is_diagnostic_zone(zone):
            entities.append(CoolingRateSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
            entities.append(MultizoneZoneEnergyClassSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
            entities.append(MultizoneZoneRetentionTimeSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
            continue
        entities.append(DemandSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(AutotuneSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(HeatingRateSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(CoolingRateSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(ThermalInertiaSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(MultizoneZoneEnergyClassSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(MultizoneZoneRetentionTimeSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))
        entities.append(MultizoneZoneRadiatorSizingSensor(hass, config_entry.entry_id, name, climate_entity_id, coordinator))

    # Phase 12 — External Circulator & Mixing Valve Diagnostic Sensors
    circ_mgr = getattr(coordinator, "circulator_manager", None)
    if isinstance(circ_mgr, CirculatorManager) and circ_mgr.has_circulators:
        for cid, cfg in circ_mgr.configs.items():
            entities.append(
                MultizoneCirculatorSpeedSensor(
                    hass, config_entry.entry_id, cid, cfg.name, coordinator
                )
            )

    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    if isinstance(mixer_mgr, MixingValveManager) and mixer_mgr.has_mixing_valves:
        for mid, cfg in mixer_mgr.configs.items():
            entities.append(
                MultizoneMixerTargetFlowSensor(
                    hass, config_entry.entry_id, mid, cfg.name, coordinator
                )
            )

    if entities:
        async_add_entities(entities)

class DemandSensor(SensorEntity):
    """Sensor that reports the PID heating demand (0-100%)."""

    _attr_has_entity_name = True
    _attr_translation_key = "demand"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:heating-coil"

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        """Initialize the sensor."""
        self.hass = hass
        self._name = name
        self._climate_entity_id = climate_entity_id
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_demand_{climate_entity_id}"
        
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, self._name, master_dev_id)

    @property
    def native_value(self) -> float:
        """Return the current demand."""
        demand = self._coordinator.get_zone_demand(self._climate_entity_id)
        return round(demand, 1) if demand is not None else 0.0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return live PID breakdown and zone control telemetry."""
        zc = getattr(self._coordinator, "zone_controller", None)
        getter = getattr(zc, "get_zone_demand_attributes", None)
        attrs: dict[str, Any] = {}
        if callable(getter):
            raw_attrs = getter(self._climate_entity_id)
            if isinstance(raw_attrs, dict):
                attrs = dict(raw_attrs)
        zm = getattr(self._coordinator, "zone_manager", None)
        zone_conf = zm.get_zone(self._climate_entity_id) if zm and callable(getattr(zm, "get_zone", None)) else None
        if isinstance(zone_conf, dict):
            attrs["zone_role"] = get_zone_role(zone_conf)
        return attrs

    async def async_added_to_hass(self) -> None:
        """Listen to updates from the climate entity."""
        await super().async_added_to_hass()
        # Since demand is updated when the climate entity updates, we listen to the climate entity
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                _tracked_zone_entities(self._coordinator, self._climate_entity_id),
                self._async_on_climate_change,
            )
        )
        
    @callback
    def _async_on_climate_change(self, event):
        """Update sensor when climate entity updates."""
        self.async_write_ha_state()

class AutotuneSensor(SensorEntity):
    """Sensor that reports the Autotuning progress and parameters."""

    _attr_has_entity_name = True
    _attr_translation_key = "autotuning"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:brain"

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        self.hass = hass
        self._name = name
        self._climate_entity_id = climate_entity_id
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_autotune_{climate_entity_id}"
        
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, self._name, master_dev_id)

    _AUTOTUNE_I18N: dict[str, tuple[str, str, str, str, str]] = {
        "en": ("Heat", "Cool", "Smart PID Active", "Learning", "Manual Override"),
        "it": ("Caldo", "Freddo", "Smart PID Attivo", "Apprendimento", "Manual Override"),
        "ru": ("Обогрев", "Охлаждение", "Smart PID Активен", "Обучение", "Ручной режим"),
        "de": ("Heizen", "Kühlen", "Smart PID Aktiv", "Lernphase", "Manueller Modus"),
        "fr": ("Chauffage", "Refroidissement", "Smart PID Actif", "Apprentissage", "Mode Manuel"),
        "es": ("Calor", "Frío", "Smart PID Activo", "Aprendizaje", "Modo Manual"),
    }

    @property
    def native_value(self) -> str:
        """Return the current autotuner state for the active season."""
        zc = getattr(self._coordinator, "zone_controller", None)
        if not zc:
            return "unknown"
        season = getattr(self._coordinator, "master_hvac_mode", "heat") or "heat"
        season_mode = "cool" if str(season).lower() == "cool" else "heat"
        tuner = zc.get_autotuner(self._climate_entity_id, mode=season_mode)
        if not tuner:
            return "unknown"
        raw_lang = getattr(getattr(self.hass, "config", None), "language", None)
        lang_code = str(raw_lang).strip().lower()[:2] if isinstance(raw_lang, str) and raw_lang.strip() else "en"
        heat_lbl, cool_lbl, active_lbl, learning_lbl, manual_lbl = self._AUTOTUNE_I18N.get(
            lang_code, self._AUTOTUNE_I18N["en"]
        )
        season_label = cool_lbl if season_mode == "cool" else heat_lbl
        overrides = getattr(tuner, "manual_overrides", None)
        if overrides:
            if tuner.state == tuner.STATE_COMPLETED:
                return f"{active_lbl} ({season_label}) + Manual"
            return f"{manual_lbl} ({season_label})"
        if tuner.state == tuner.STATE_COMPLETED:
            return f"{active_lbl} ({season_label})"
        return f"{learning_lbl} {season_label} ({len(tuner.completed_cycles)}/{tuner.required_cycles})"

    @property
    def extra_state_attributes(self):
        """Return detailed dual-track heat and cool PID & autotuner parameters."""
        zc = getattr(self._coordinator, "zone_controller", None)
        if not zc:
            return {}
        season = getattr(self._coordinator, "master_hvac_mode", "heat") or "heat"
        season_mode = "cool" if str(season).lower() == "cool" else "heat"
        tuner_heat = zc.get_autotuner(self._climate_entity_id, mode="heat")
        tuner_cool = zc.get_autotuner(self._climate_entity_id, mode="cool")

        active_tuner = tuner_cool if season_mode == "cool" else tuner_heat
        overrides = (active_tuner.manual_overrides or {}) if active_tuner else {}
        completed = bool(active_tuner and active_tuner.state == active_tuner.STATE_COMPLETED)
        kp_active = round(active_tuner.kp, 2) if active_tuner and (completed or "Kp" in overrides) else 0.0
        ki_active = round(active_tuner.ki, 4) if active_tuner and (completed or "Ki" in overrides) else 0.0
        kd_active = round(active_tuner.kd, 2) if active_tuner and (completed or "Kd" in overrides) else 0.0

        heat_overrides = (tuner_heat.manual_overrides or {}) if tuner_heat else {}
        cool_overrides = (tuner_cool.manual_overrides or {}) if tuner_cool else {}

        attrs = {
            "active_season": season_mode,
            "Kp": kp_active,
            "Ki": ki_active,
            "Kd": kd_active,
            "learned_kp": round(active_tuner._learned_kp, 2) if active_tuner else 0.0,
            "learned_ki": round(active_tuner._learned_ki, 4) if active_tuner else 0.0,
            "learned_kd": round(active_tuner._learned_kd, 2) if active_tuner else 0.0,
            "manual_overrides": sorted(overrides.keys()),
            "weekly_candidates_count": len(active_tuner.weekly_candidates) if active_tuner else 0,
            "weekly_guardrail_status": getattr(active_tuner, "last_weekly_guardrail_status", "idle") if active_tuner else "idle",
            "heat_status": tuner_heat.state if tuner_heat else "unknown",
            "heat_cycles": f"{len(tuner_heat.completed_cycles)}/{tuner_heat.required_cycles}" if tuner_heat else "0/3",
            "heat_kp": round(tuner_heat.kp, 2) if tuner_heat and (tuner_heat.state == tuner_heat.STATE_COMPLETED or "Kp" in heat_overrides) else 0.0,
            "heat_ki": round(tuner_heat.ki, 4) if tuner_heat and (tuner_heat.state == tuner_heat.STATE_COMPLETED or "Ki" in heat_overrides) else 0.0,
            "heat_kd": round(tuner_heat.kd, 2) if tuner_heat and (tuner_heat.state == tuner_heat.STATE_COMPLETED or "Kd" in heat_overrides) else 0.0,
            "cool_status": tuner_cool.state if tuner_cool else "unknown",
            "cool_cycles": f"{len(tuner_cool.completed_cycles)}/{tuner_cool.required_cycles}" if tuner_cool else "0/3",
            "cool_kp": round(tuner_cool.kp, 2) if tuner_cool and (tuner_cool.state == tuner_cool.STATE_COMPLETED or "Kp" in cool_overrides) else 0.0,
            "cool_ki": round(tuner_cool.ki, 4) if tuner_cool and (tuner_cool.state == tuner_cool.STATE_COMPLETED or "Ki" in cool_overrides) else 0.0,
            "cool_kd": round(tuner_cool.kd, 2) if tuner_cool and (tuner_cool.state == tuner_cool.STATE_COMPLETED or "Kd" in cool_overrides) else 0.0,
        }
        return attrs

    async def async_added_to_hass(self) -> None:
        """Listen to updates."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                _tracked_zone_entities(self._coordinator, self._climate_entity_id),
                self._async_on_climate_change,
            )
        )
        if hasattr(self._coordinator, "register_pid_listener"):
            self._coordinator.register_pid_listener(self._on_pid_change)
            self.async_on_remove(
                lambda: self._coordinator.unregister_pid_listener(self._on_pid_change)
            )

    @callback
    def _on_pid_change(self) -> None:
        self.async_write_ha_state()

    @callback
    def _async_on_climate_change(self, event):
        self.async_write_ha_state()

class ThermalSensorBase(SensorEntity):
    """Base class for thermal model sensors."""

    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        self.hass = hass
        self._name = name
        self._climate_entity_id = climate_entity_id
        self._coordinator = coordinator
        
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, self._name, master_dev_id)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                _tracked_zone_entities(self._coordinator, self._climate_entity_id, include_diag_temp=True),
                self._async_on_climate_change,
            )
        )

    @callback
    def _async_on_climate_change(self, event):
        self.async_write_ha_state()

class HeatingRateSensor(ThermalSensorBase):
    """Sensor that reports the Heating Rate (°C/hr or °F/hr)."""
    _attr_icon = "mdi:thermometer-chevron-up"
    _attr_translation_key = "heating_rate"
    
    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_heating_rate_{climate_entity_id}"
        
    @property
    def native_value(self) -> float:
        zc = getattr(self._coordinator, "zone_controller", None)
        model = zc.get_thermal_model(self._climate_entity_id) if zc else None
        if not model:
            return 0.0
        val = model.heating_rate * (1.8 if _is_fahrenheit_system(self.hass) else 1.0)
        return round(val, 2)

    @property
    def native_unit_of_measurement(self) -> str:
        return "°F/hr" if _is_fahrenheit_system(self.hass) else "°C/hr"

class CoolingRateSensor(ThermalSensorBase):
    """Sensor that reports the Cooling Rate (°C/hr or °F/hr)."""
    _attr_icon = "mdi:thermometer-chevron-down"
    _attr_translation_key = "cooling_rate"
    
    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_cooling_rate_{climate_entity_id}"
        
    @property
    def native_value(self) -> float:
        zc = getattr(self._coordinator, "zone_controller", None)
        model = zc.get_thermal_model(self._climate_entity_id) if zc else None
        if not model:
            return 0.0
        val = model.cooling_rate * (1.8 if _is_fahrenheit_system(self.hass) else 1.0)
        return round(val, 2)

    @property
    def native_unit_of_measurement(self) -> str:
        return "°F/hr" if _is_fahrenheit_system(self.hass) else "°C/hr"

class ThermalInertiaSensor(ThermalSensorBase):
    """Sensor that reports the Thermal Inertia (°C or °F delta)."""
    _attr_icon = "mdi:waves"
    _attr_translation_key = "thermal_inertia"
    
    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_thermal_inertia_{climate_entity_id}"
        
    @property
    def native_value(self) -> float:
        zc = getattr(self._coordinator, "zone_controller", None)
        model = zc.get_thermal_model(self._climate_entity_id) if zc else None
        if not model:
            return 0.0
        val = model.thermal_inertia * (1.8 if _is_fahrenheit_system(self.hass) else 1.0)
        return round(val, 2)

    @property
    def native_unit_of_measurement(self) -> str:
        return "°F" if _is_fahrenheit_system(self.hass) else "°C"


class MultizonePlantHealthSensor(SensorEntity):
    """Sensor that reports the overall physical heating plant health status."""

    _attr_has_entity_name = True
    _attr_translation_key = "plant_health_status"

    def __init__(self, hass: HomeAssistant, entry_id: str, coordinator) -> None:
        self.hass = hass
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_plant_health"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def native_value(self) -> str:
        """Return human-readable plant health rating."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return "N/A"
        return engine.get_plant_health_summary().get("label", "Optimal")

    @property
    def icon(self) -> str:
        """Dynamic icon based on health status."""
        val = self.native_value
        if val in ("Optimal", "Ottimale"):
            return "mdi:check-decagram"
        elif val in ("Critical", "Critico"):
            return "mdi:alert-octagon"
        return "mdi:alert"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return full plant health details."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return {}
        return engine.get_plant_health_summary()

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._update_state, timedelta(seconds=60)
            )
        )


class MultizoneMasterDemandSensor(SensorEntity):
    """Aggregated demand actually sent to the plant (what the boiler/HP 'sees')."""

    _attr_has_entity_name = True
    _attr_translation_key = "master_demand"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_icon = "mdi:gauge"

    def __init__(self, hass: HomeAssistant, entry_id: str, coordinator) -> None:
        self.hass = hass
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_master_demand"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    def _aggregate(self):
        orch = getattr(self._coordinator, "plant_orchestrator", None)
        agg = getattr(orch, "last_aggregate", None)
        if agg is not None:
            return agg
        master_on = bool(self._coordinator.get_master_state())
        try:
            frost_emergency = any(
                self._coordinator.is_zone_in_frost_emergency(cid)
                for cid in list(getattr(self._coordinator, "_climate_callbacks", {}).keys())
            )
        except AttributeError:
            frost_emergency = False
        dem_agg = getattr(self._coordinator, "demand_aggregator", None)
        if (master_on or frost_emergency) and dem_agg is not None:
            try:
                return dem_agg.calculate(
                    is_dhw_active=bool(getattr(self._coordinator, "is_dhw_active", False)),
                    frost_emergency=frost_emergency,
                )
            except AttributeError:
                pass
        return None

    @property
    def native_value(self) -> float:
        agg = self._aggregate()
        return round(agg.demand, 1) if agg is not None else 0.0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        agg = self._aggregate()
        backend = getattr(self._coordinator, "boiler_backend", None)
        hp_backend = getattr(self._coordinator, "heat_pump_backend", None)
        raw_boiler_mode = getattr(self._coordinator, "boiler_mode", None)
        boiler_mode = str(raw_boiler_mode).lower() if isinstance(raw_boiler_mode, str) else ""

        enable_hp = getattr(self._coordinator, "enable_heat_pump", False) is True
        enable_gas = getattr(self._coordinator, "enable_gas_heater", False) is True

        if enable_hp and hp_backend is not None:
            boiler_type = "heat_pump"
        elif boiler_mode == "opentherm" or getattr(backend, "is_modulating", False) is True or isinstance(getattr(self._coordinator, "opentherm_entity", None), str):
            boiler_type = "opentherm"
        elif boiler_mode in ("central", "centralized") or (backend is not None and type(backend).__name__ == "CentralizedBoilerBackend"):
            boiler_type = "centralized"
        else:
            boiler_type = "relay"

        boiler_active = bool(agg is not None and getattr(agg, "demand", 0.0) > 0.0)
        if boiler_type == "relay" and backend is not None and isinstance(getattr(backend, "_last_known_boiler_on", None), bool):
            boiler_active = bool(backend._last_known_boiler_on)
        elif boiler_type == "heat_pump" and hp_backend is not None and isinstance(getattr(hp_backend, "_last_state_on", None), bool):
            boiler_active = bool(hp_backend._last_state_on)

        attrs: dict[str, Any] = {
            "master_on": self._coordinator.get_master_state(),
            "master_hvac_mode": getattr(self._coordinator, "master_hvac_mode", "heat"),
            "boiler_type": boiler_type,
            "boiler_active": boiler_active,
            "boiler_status": getattr(self._coordinator, "boiler_status_reason", None) or getattr(backend, "status_reason", None),
        }
        if enable_hp and enable_gas:
            attrs["is_bivalent"] = True

        plant_diag = getattr(self._coordinator, "plant_diagnostics", None)
        ot_fn = getattr(plant_diag, "get_opentherm_diagnostics", None)
        if callable(ot_fn):
            try:
                ot = ot_fn()
                if isinstance(ot, dict) and ot.get("enabled"):
                    if "flame_active" in ot and isinstance(ot["flame_active"], bool):
                        attrs["boiler_active"] = ot["flame_active"]
                        attrs["flame_active"] = ot["flame_active"]
                    for src_k, dst_k in (
                        ("flow_temperature", "flow_temp"),
                        ("return_temperature", "return_temp"),
                        ("modulation_level", "modulation_level"),
                        ("water_pressure", "water_pressure"),
                        ("condensing_optimal", "condensing_optimal"),
                    ):
                        if ot.get(src_k) is not None:
                            attrs[dst_k] = ot[src_k]
            except (KeyError, AttributeError, TypeError, ValueError):
                pass

        w_id = getattr(self._coordinator, "weather_sensor_id", None) or getattr(self._coordinator, "weather_sensor", None)
        if isinstance(w_id, str) and w_id not in ("", "none") and self.hass is not None and hasattr(self.hass, "states"):
            w_st = self.hass.states.get(w_id)
            if w_st is not None and getattr(w_st, "state", None) not in ("unavailable", "unknown", None):
                try:
                    w_attrs = getattr(w_st, "attributes", None) or {}
                    raw_out = w_attrs.get("temperature") if w_id.startswith("weather.") else w_st.state
                    if raw_out is not None and not isinstance(raw_out, bool):
                        parsed_out = float(raw_out)
                        if math.isfinite(parsed_out):
                            w_unit = (w_attrs.get("temperature_unit") or w_attrs.get("unit_of_measurement")) if hasattr(w_attrs, "get") else None
                            c_out = to_celsius(parsed_out, w_unit, self.hass)
                            if math.isfinite(c_out):
                                attrs["outdoor_temp"] = round(from_celsius(c_out, hass=self.hass), 1)
                except (ValueError, TypeError):
                    pass

        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            try:
                if hasattr(energy_mgr, "is_solar_boost_active") and callable(energy_mgr.is_solar_boost_active):
                    attrs["solar_boost_active"] = bool(energy_mgr.is_solar_boost_active())
                soc_fn = getattr(energy_mgr, "get_battery_soc", None)
                soc_val = soc_fn() if callable(soc_fn) else getattr(energy_mgr, "_last_battery_soc", None)
                if isinstance(soc_val, (int, float)) and not isinstance(soc_val, bool):
                    attrs["battery_soc"] = round(float(soc_val), 1)
            except (AttributeError, TypeError, ValueError):
                pass

        if agg is not None:
            attrs.update({
                "peak_zone": agg.peak_zone,
                "strategy": agg.strategy,
                "dhw_active": agg.dhw_active,
                "frost_emergency": agg.frost_emergency,
                "primary_demands": {k: round(v, 1) for k, v in agg.primary_demands.items()},
                "secondary_demands": {k: round(v, 1) for k, v in agg.secondary_demands.items()},
            })
        else:
            attrs["reason"] = "Master OFF" if not attrs["master_on"] else "no data yet"
        return attrs

    @callback
    def _on_demand_changed(self, _climate_id: str, _demand: float) -> None:
        self.async_write_ha_state()

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update_state, timedelta(seconds=15))
        )
        agg = getattr(self._coordinator, "demand_aggregator", None)
        if agg is not None:
            try:
                agg.register_on_demand_changed(self._on_demand_changed)
                self.async_on_remove(
                    lambda: agg.unregister_on_demand_changed(self._on_demand_changed)
                )
            except AttributeError:
                pass


class MultizoneBoilerCyclesSensor(SensorEntity):
    """Sensor reporting boiler ignition frequency (cycles/hour)."""

    _attr_has_entity_name = True
    _attr_translation_key = "boiler_cycles_per_hour"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "cycles/h"
    _attr_icon = "mdi:fire-alert"

    def __init__(self, hass: HomeAssistant, entry_id: str, coordinator) -> None:
        self.hass = hass
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_boiler_cycles_per_hour"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def native_value(self) -> int:
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        return engine.get_boiler_cycles_per_hour() if engine else 0

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._update_state, timedelta(seconds=60)
            )
        )


_SENSOR_DURATION_CLASS = getattr(SensorDeviceClass, "DURATION", "duration")

class MultizoneBoilerDailyRuntimeSensor(SensorEntity):
    """Sensor reporting total boiler running hours in the past 24 hours."""

    _attr_has_entity_name = True
    _attr_translation_key = "boiler_daily_runtime"
    _attr_device_class = _SENSOR_DURATION_CLASS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = "h"
    _attr_icon = "mdi:timer-sand"

    def __init__(self, hass: HomeAssistant, entry_id: str, coordinator) -> None:
        self.hass = hass
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_boiler_daily_runtime"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def native_value(self) -> float:
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        return engine.get_boiler_daily_runtime_hours() if engine else 0.0

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._update_state, timedelta(seconds=60)
            )
        )


class MultizoneZoneEnergyClassSensor(ThermalSensorBase):
    """Sensor reporting the theoretical energy efficiency class of a zone."""

    _attr_icon = "mdi:home-lightning-bolt-outline"
    _attr_translation_key = "energy_class"

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_energy_class_{climate_entity_id}"
        self._attr_state_class = None

    @property
    def native_value(self) -> str:
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return "N/A"
        return engine.get_zone_energy_class(self._climate_entity_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        zc = getattr(self._coordinator, "zone_controller", None)
        thermal = zc.get_thermal_model(self._climate_entity_id) if zc else None
        zm = getattr(self._coordinator, "zone_manager", None)
        zone_conf = zm.get_zone(self._climate_entity_id) if zm and callable(getattr(zm, "get_zone", None)) else None
        if not isinstance(zone_conf, dict):
            zone_conf = next(
                (
                    z for z in (getattr(self._coordinator, "zones", []) or [])
                    if isinstance(z, dict)
                    and (z.get("climate_id") == self._climate_entity_id or make_zone_entity_id(z.get(CONF_ZONE_NAME, "")) == self._climate_entity_id)
                ),
                None,
            )
        attrs: dict[str, Any] = {
            "zone_id": self._climate_entity_id,
            "zone_name": self._name,
            "zone_role": get_zone_role(zone_conf),
            "cooling_rate": round(thermal.cooling_rate, 3) if thermal else 0.0,
            "heating_rate": round(thermal.heating_rate, 3) if thermal else 0.0,
            "thermal_inertia": round(thermal.thermal_inertia, 2) if thermal else 0.0,
            "k_loss": round(float(getattr(thermal, "k_loss", 0.0) or 0.0), 4) if thermal else 0.0,
        }
        if isinstance(zone_conf, dict):
            attrs["temp_sensor"] = zone_conf.get(CONF_ZONE_TEMP_SENSOR)
            attrs["humidity_sensor"] = zone_conf.get(CONF_ZONE_HUMIDITY_SENSOR)
            attrs["window_sensor"] = zone_conf.get(CONF_ZONE_WINDOW_SENSOR)
        return attrs


class MultizoneZoneRetentionTimeSensor(ThermalSensorBase):
    """Sensor reporting hours required for the zone to lose 1°C."""

    _attr_icon = "mdi:clock-fast"
    _attr_translation_key = "thermal_retention_time"
    _attr_device_class = _SENSOR_DURATION_CLASS
    _attr_native_unit_of_measurement = "h"

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_thermal_retention_{climate_entity_id}"

    @property
    def native_value(self) -> float | None:
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return None
        return engine.get_zone_thermal_retention_hours(self._climate_entity_id)


class MultizoneZoneRadiatorSizingSensor(ThermalSensorBase):
    """Sensor evaluating if radiators/emitters in the zone are properly sized."""

    _attr_icon = "mdi:radiator"
    _attr_translation_key = "radiator_sizing"

    def __init__(self, hass: HomeAssistant, entry_id: str, name: str, climate_entity_id: str, coordinator) -> None:
        super().__init__(hass, entry_id, name, climate_entity_id, coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_radiator_sizing_{climate_entity_id}"
        self._attr_state_class = None

    @property
    def native_value(self) -> str:
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return "N/A"
        return engine.get_zone_radiator_sizing(self._climate_entity_id)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        zc = getattr(self._coordinator, "zone_controller", None)
        thermal = zc.get_thermal_model(self._climate_entity_id) if zc else None
        if thermal and thermal.cooling_rate > 0.01:
            ratio = round(thermal.heating_rate / thermal.cooling_rate, 2)
        else:
            ratio = None
        return {
            "power_to_loss_ratio": ratio,
        }


class MultizoneCirculatorSpeedSensor(SensorEntity):
    """Diagnostic sensor reporting external circulator speed (%) and ΔT telemetry."""

    _attr_has_entity_name = True
    _attr_translation_key = "circulator_speed"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:pump"

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        circulator_id: str,
        circulator_name: str,
        coordinator: Any,
    ) -> None:
        """Initialize the circulator speed sensor."""
        self.hass = hass
        self._entry_id = entry_id
        self._circulator_id = circulator_id
        self._circulator_name = circulator_name
        self._coordinator = coordinator
        safe_cid = make_hydraulic_slug(circulator_id)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_circulator_speed_{safe_cid}"
        self._attr_device_info = make_circulator_device_info(
            entry_id, circulator_name, circulator_id, getattr(coordinator, "master_device_id", None)
        )

    @property
    def native_value(self) -> float:
        """Return logical speed percentage (0-100%)."""
        circ_mgr = getattr(self._coordinator, "circulator_manager", None)
        st = circ_mgr.get_state(self._circulator_id) if isinstance(circ_mgr, CirculatorManager) else None
        return round(float(st.speed_pct), 1) if st is not None else 0.0

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return circulator telemetry and profile metadata."""
        circ_mgr = getattr(self._coordinator, "circulator_manager", None)
        if not isinstance(circ_mgr, CirculatorManager):
            return {"circulator_id": self._circulator_id}
        st = circ_mgr.get_state(self._circulator_id)
        cfg = circ_mgr.configs.get(self._circulator_id)
        attrs = st.to_dict() if st is not None else {}
        attrs["circulator_id"] = self._circulator_id
        if cfg is not None:
            attrs["pump_type"] = cfg.pump_type
            attrs["pump_profile"] = cfg.pump_profile
            attrs["target_entity"] = cfg.entity_id
        return attrs

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Periodically refresh circulator speed."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update_state, timedelta(seconds=30))
        )


class MultizoneMixerTargetFlowSensor(SensorEntity):
    """Diagnostic sensor reporting mixing valve target supply temperature (°C)."""

    _attr_has_entity_name = True
    _attr_translation_key = "mixer_target_flow"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = getattr(SensorDeviceClass, "TEMPERATURE", None)
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:thermometer-water"

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        mixer_id: str,
        mixer_name: str,
        coordinator: Any,
    ) -> None:
        """Initialize the mixing valve target flow sensor."""
        self.hass = hass
        self._entry_id = entry_id
        self._mixer_id = mixer_id
        self._mixer_name = mixer_name
        self._coordinator = coordinator
        safe_mid = make_hydraulic_slug(mixer_id)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_mixer_target_flow_{safe_mid}"
        self._attr_device_info = make_mixer_device_info(
            entry_id, mixer_name, mixer_id, getattr(coordinator, "master_device_id", None)
        )

    @property
    def native_value(self) -> float | None:
        """Return target flow temperature in °C."""
        mixer_mgr = getattr(self._coordinator, "mixing_valve_manager", None)
        st = mixer_mgr.get_state(self._mixer_id) if isinstance(mixer_mgr, MixingValveManager) else None
        return st.target_flow_temp if st is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return mixing valve telemetry and limits."""
        mixer_mgr = getattr(self._coordinator, "mixing_valve_manager", None)
        if not isinstance(mixer_mgr, MixingValveManager):
            return {"mixer_id": self._mixer_id}
        st = mixer_mgr.get_state(self._mixer_id)
        cfg = mixer_mgr.configs.get(self._mixer_id)
        attrs = st.to_dict() if st is not None else {}
        attrs["mixer_id"] = self._mixer_id
        if cfg is not None:
            attrs["mixer_type"] = cfg.mixer_type
            attrs["max_flow_temp"] = cfg.max_flow_temp
            attrs["primary_offset_c"] = cfg.primary_offset_c
        return attrs

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Periodically refresh mixer target flow temperature."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update_state, timedelta(seconds=30))
        )



