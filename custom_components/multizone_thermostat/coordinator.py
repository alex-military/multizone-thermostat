"""Coordinator for Multizone Thermostat: handles all heating logic."""
from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import Mapping
from datetime import datetime, timedelta, time as dt_time
import logging
import time
from typing import Any

import homeassistant.util.dt as dt_util

from homeassistant.components.climate import (
    ClimateEntityFeature,
    SERVICE_SET_HVAC_MODE,
    SERVICE_SET_PRESET_MODE,
    SERVICE_SET_TEMPERATURE,
    DOMAIN as CLIMATE_DOMAIN,
)
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_TEMPERATURE,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_ON,
    STATE_OFF,
)
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store

from .const import (
    CONF_BOILER_SWITCH,
    CONF_BOILER_MODE,
    MODE_RELAY,
    MODE_OPENTHERM,
    MODE_CENTRAL,
    MODE_NONE,
    CONF_OPENTHERM_ENTITY,
    CONF_OPENTHERM_MIN_TEMP,
    CONF_OPENTHERM_MAX_TEMP,
    CONF_OPENTHERM_CH_SWITCH,
    CONF_DHW_ACTIVE_SENSOR,
    CONF_OPENTHERM_FLOW_TEMP_SENSOR,
    CONF_OPENTHERM_RETURN_TEMP_SENSOR,
    CONF_OPENTHERM_PRESSURE_SENSOR,
    CONF_OPENTHERM_MODULATION_SENSOR,
    CONF_OPENTHERM_FLAME_SENSOR,
    CONF_OPENTHERM_FAULT_SENSOR,
    CONF_ZONES,
    CONF_PRESENCE_SENSOR,
    CONF_ANTI_SEIZE_ENABLED,
    CONF_ANTI_SEIZE_IDLE_DAYS,
    CONF_ANTI_SEIZE_DURATION,
    CONF_ANTI_SEIZE_BOILER,
    CONF_ZONE_NAME,
    make_zone_entity_id,
    CONF_ZONE_WINDOW_SENSOR,
    CONF_ZONE_TRV_SYNC,
    CONF_ZONE_ANTI_SEIZE,
    CONF_ZONE_CLIMATES,
    DOMAIN,
    GLOBAL_PRESET_MANUAL,
    HVAC_ACTION_HEATING,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    PRESET_MANUAL,
    PRESET_OFF,
    KEY_NIGHT_TIME,
    KEY_MORNING_TIME,
    KEY_AUTO_NIGHT_MODE,
    KEY_GEOFENCING_TOGGLE,
    KEY_PRE_AWAY_PRESET,
    KEY_PRE_NIGHT_PRESET,
    KEY_ANTI_SEIZE_ENABLED,
    KEY_ANTI_SEIZE_IDLE_DAYS,
    KEY_ANTI_SEIZE_DURATION,
    CONF_MIN_CYCLE_ON,
    CONF_MIN_CYCLE_OFF,
    CONF_VALVE_DELAY,
    DEFAULT_MIN_CYCLE_ON,
    DEFAULT_MIN_CYCLE_OFF,
    DEFAULT_VALVE_DELAY,
    GLOBAL_PRESET_SLEEP,
    GLOBAL_PRESET_AWAY,
    GLOBAL_PRESET_COMFORT,
    ZONE_MODE_PRIMARY,
    ZONE_MODE_SECONDARY,
    ZONE_MODE_BYPASS,
    CONF_GLOBAL_CALENDAR,
    KEY_ANTI_FROST_ENABLED,
    KEY_FROST_PROTECTION_TEMP,
    DEFAULT_FROST_PROTECTION_TEMP,
    DEFAULT_ANTI_FROST_ENABLED,
    KEY_PASSIVE_HEAT_PREFIX,
    CONF_ZONE_ALLOW_PASSIVE_HEAT,
    CONF_WEATHER_SENSOR,
    KEY_WEATHER_CURVE,
    KEY_DEMAND_STRATEGY,
)
from .demand_aggregator import VALID_DEMAND_STRATEGIES
from .pwm_engine import PWMEngine
from .thermal_model import ThermalObserver
from .calendar_parser import parse_calendar_event, CalendarOverride

_LOGGER = logging.getLogger(__name__)

ATTR_HVAC_ACTION = "hvac_action"
ATTR_HVAC_MODE = "hvac_mode"
ATTR_PRESET_MODE = "preset_mode"

_CLIMATE_RELEVANT_ATTRS = (
    "current_temperature",
    "temperature",
    "preset_mode",
    "zone_mode",
    "master_hvac_mode",
    "safety_fallback_active",
    "temperature_unit",
    "unit_of_measurement",
)

WINDOW_STORAGE_VERSION = 1
WINDOW_STORAGE_KEY = f"{DOMAIN}.window_states"
PRESET_STORAGE_KEY = f"{DOMAIN}.presets"
PRESET_STORAGE_VERSION = 1
SETTINGS_STORAGE_KEY = f"{DOMAIN}.settings"
SETTINGS_STORAGE_VERSION = 1


class MultizoneCoordinator:
    """Central coordinator that manages all heating logic."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: Any,
    ) -> None:
        """Initialize the coordinator."""
        self.hass = hass
        self.entry_id = entry.entry_id
        options = getattr(entry, "options", None) or {}
        config = {**(entry.data or {}), **(options if isinstance(options, dict) else {})}
        self.boiler_mode = config.get(CONF_BOILER_MODE, MODE_RELAY)
        self.boiler_switch = config.get(CONF_BOILER_SWITCH)
        self.opentherm_entity = config.get(CONF_OPENTHERM_ENTITY)
        self.opentherm_min_temp = config.get(CONF_OPENTHERM_MIN_TEMP, 35.0)
        self.opentherm_max_temp = config.get(CONF_OPENTHERM_MAX_TEMP, 75.0)
        self.opentherm_ch_switch = config.get(CONF_OPENTHERM_CH_SWITCH)
        self.dhw_active_sensor = config.get(CONF_DHW_ACTIVE_SENSOR)
        self.opentherm_flow_temp_sensor = config.get(CONF_OPENTHERM_FLOW_TEMP_SENSOR)
        self.opentherm_return_temp_sensor = config.get(CONF_OPENTHERM_RETURN_TEMP_SENSOR)
        self.opentherm_pressure_sensor = config.get(CONF_OPENTHERM_PRESSURE_SENSOR)
        self.opentherm_modulation_sensor = config.get(CONF_OPENTHERM_MODULATION_SENSOR)
        self.opentherm_flame_sensor = config.get(CONF_OPENTHERM_FLAME_SENSOR)
        self.opentherm_fault_sensor = config.get(CONF_OPENTHERM_FAULT_SENSOR)
        self.zones = config.get(CONF_ZONES, [])
        self.presence_sensor = config.get(CONF_PRESENCE_SENSOR)
        self.weather_sensor_id = config.get(CONF_WEATHER_SENSOR)
        self.global_calendar_id = config.get(CONF_GLOBAL_CALENDAR)
        self.master_device_id: str | None = None
        
        # Internal state tracking
        self._master_state: bool = False
        self._master_switch: Any = None
        self._min_cycle_on = float(config.get(CONF_MIN_CYCLE_ON, DEFAULT_MIN_CYCLE_ON))
        self._min_cycle_off = float(config.get(CONF_MIN_CYCLE_OFF, DEFAULT_MIN_CYCLE_OFF))
        self._valve_delay = float(config.get(CONF_VALVE_DELAY, DEFAULT_VALVE_DELAY))
        self._climate_callbacks = {}
        self._last_active_time = time.monotonic()

        from .zone_manager import ZoneManager
        self.zone_manager = ZoneManager(hass, self)

        from .demand_aggregator import DemandAggregator
        self.demand_aggregator = DemandAggregator(
            zones=self.zones,
            mode_getter=lambda cid: self.get_zone_mode(cid)
        )
        self.demand_aggregator.coordinator = self

        from .zone_controller import ZoneController
        self.zone_controller = ZoneController(hass, self)

        from .storage.storage_manager import StorageManager
        self.storage = StorageManager(hass, self.entry_id)

        # Share Store instances and backing dicts with StorageManager to prevent split-brain overwrites
        self._store = self.storage._window_store
        self._legacy_window_store = self.storage._legacy_window_store
        self._preset_store = self.storage._preset_store
        self._settings_store = self.storage._settings_store

        from .calendar_manager import CalendarManager
        self.calendar_manager = CalendarManager(self)

        from .schedule_manager import ScheduleProfileManager
        self.schedule_manager = ScheduleProfileManager(self)

        from .routine_manager import RoutineManager
        self.routine_manager = RoutineManager(
            hass,
            self.presence_sensor,
            self.get_persistent_data,
            self.async_set_persistent_data,
            self.get_global_preset,
            self.async_set_global_preset
        )

        from .safety.frost import FrostManager
        self.frost_manager = FrostManager(hass, self)

        from .safety.anti_seize import AntiSeizeManager
        self.anti_seize_manager = AntiSeizeManager(hass, self)

        from .plant_diagnostics.engine import PlantDiagnosticsEngine
        self.plant_diagnostics = PlantDiagnosticsEngine(self)

        from .boiler.opentherm_backend import OpenThermBoilerBackend
        from .boiler.relay_backend import RelayBoilerBackend
        from .boiler.centralized_backend import CentralizedBoilerBackend
        if self.boiler_mode in (MODE_CENTRAL, MODE_NONE):
            self.boiler_backend = CentralizedBoilerBackend(hass, self)
        elif self.boiler_mode == "opentherm":
            self.boiler_backend = OpenThermBoilerBackend(
                hass, 
                self, 
                self.opentherm_entity, 
                self.opentherm_min_temp, 
                self.opentherm_max_temp,
                self.opentherm_ch_switch,
                int(getattr(self, "_valve_delay", 0)),
                min_cycle_on=self._min_cycle_on,
                min_cycle_off=self._min_cycle_off,
            )
        else:
            self.boiler_backend = RelayBoilerBackend(
                hass, 
                self, 
                self.boiler_switch, 
                self._min_cycle_on, 
                self._min_cycle_off, 
                self._valve_delay
            )

        self._unsub_listeners: list = []
        self._select_entities: dict[str, Any] = {}  # key -> select object
        
        # PID / autotune / thermal models are owned by ZoneController; these are
        # aliases to the SAME dicts (no duplicate, stale objects).
        self._pids = self.zone_controller.pids
        self._autotuners = self.zone_controller.autotuners
        self._thermal_models = self.zone_controller.thermal_models

        self._presets: dict[str, dict[str, dict[str, Any]]] = self.storage._presets
        self._current_global_preset: str = GLOBAL_PRESET_MANUAL
        
        self._settings: dict[str, Any] = self.storage._settings

        # Software Diagnostics: Ring Buffer and State Reason
        self._diagnostics_history: deque[dict[str, Any]] = deque(maxlen=100)
        self._climate_entities: dict[str, Any] = {}
        self._entity_id_aliases: dict[str, str] = {}
        self._pid_listeners: list = []
        self._boiler_status_reason: str = "OFF - Initializing"

        from .boiler.plant_orchestrator import PlantOrchestrator
        self.plant_orchestrator = PlantOrchestrator(hass, self.demand_aggregator, self.boiler_backend, self)


    def register_master_switch(self, switch_entity) -> None:
        """Register the master switch entity."""
        self._master_switch = switch_entity

    def resolve_zone_id(self, climate_id: str) -> str:
        """Resolve a potentially renamed entity_id back to its canonical zone entity_id."""
        return self._entity_id_aliases.get(climate_id, climate_id)

    def get_real_entity_id(self, climate_id: str) -> str:
        """Resolve a canonical or aliased zone id to the live Home Assistant entity_id."""
        canon = self.resolve_zone_id(climate_id)
        entities = getattr(self, "_climate_entities", None)
        if isinstance(entities, dict):
            ent = entities.get(canon)
            ent_id = getattr(ent, "entity_id", None) if ent is not None else None
            if isinstance(ent_id, str) and ent_id:
                return ent_id
        aliases = getattr(self, "_entity_id_aliases", None)
        if isinstance(aliases, dict):
            for real_id, mapped_canon in aliases.items():
                if mapped_canon == canon and isinstance(real_id, str) and real_id:
                    return real_id
        return canon

    def register_pid_listener(self, callback_fn) -> None:
        """Register a callback to be notified when PID or autotune state changes."""
        if callback_fn not in self._pid_listeners:
            self._pid_listeners.append(callback_fn)

    def unregister_pid_listener(self, callback_fn) -> None:
        """Unregister a PID state listener."""
        if callback_fn in self._pid_listeners:
            self._pid_listeners.remove(callback_fn)

    def async_notify_pid_entities(self) -> None:
        """Notify all PID numbers, unlock switches, autotune sensors, and climate entities."""
        for cb in list(self._pid_listeners):
            try:
                cb()
            except Exception:
                pass
        for cb in list(self._climate_callbacks.values()):
            try:
                cb()
            except Exception:
                pass

    def get_pid_manual_unlock(self, zone_name: str) -> bool:
        """Return whether manual PID editing is unlocked for a zone."""
        safe = str(zone_name).lower().replace(" ", "_")
        return bool(self.get_persistent_data(f"pid_manual_unlock_{safe}", False))

    async def async_set_pid_manual_unlock(self, zone_name: str, unlocked: bool) -> None:
        """Persist manual PID edit unlock flag for a zone and notify entities."""
        safe = str(zone_name).lower().replace(" ", "_")
        await self.async_set_persistent_data(f"pid_manual_unlock_{safe}", bool(unlocked))
        self.async_notify_pid_entities()

    def register_climate(
        self,
        entity_id: str,
        callback,
        entity_instance: Any = None,
        canonical_id: str | None = None,
    ) -> None:
        """Register a climate entity for state updates and diagnostics."""
        canon = canonical_id if canonical_id else entity_id
        if canon != entity_id:
            self._entity_id_aliases[entity_id] = canon
        self._climate_callbacks[canon] = callback
        self.demand_aggregator.register_climate_callback(canon, callback)
        if entity_instance is not None:
            self._climate_entities[canon] = entity_instance

    def unregister_climate(self, entity_id: str) -> None:
        """Unregister a climate entity on removal."""
        canon = self.resolve_zone_id(entity_id)
        self._entity_id_aliases.pop(entity_id, None)
        self._climate_callbacks.pop(canon, None)
        self._climate_entities.pop(canon, None)
        if hasattr(self, "demand_aggregator"):
            self.demand_aggregator.unregister_climate_callback(canon)

    @property
    def _zone_modes(self) -> dict[str, str]:
        """Alias to zone modes owned by ZoneManager."""
        return self.zone_manager._zone_modes

    @property
    def _zone_demands(self) -> dict[str, float]:
        """Alias to zone demands owned by DemandAggregator."""
        return self.demand_aggregator._zone_demands

    @property
    def _pre_window_state(self) -> dict[str, str]:
        """Alias to pre-window states owned by ZoneManager."""
        return self.zone_manager._pre_window_state

    @_pre_window_state.setter
    def _pre_window_state(self, val: dict[str, str]) -> None:
        self.zone_manager._pre_window_state = val

    @property
    def last_active_time(self) -> float:
        """Return monotonic timestamp of when system was last active."""
        return self._last_active_time

    def reset_last_active_time(self) -> None:
        """Reset the last active time timestamp to now."""
        self._last_active_time = time.monotonic()
        if hasattr(self, "_settings") and isinstance(self._settings, dict):
            self._settings["last_active_wall_time"] = time.time()
        if hasattr(self, "storage") and hasattr(self.storage, "debounced_save_settings"):
            self.storage.debounced_save_settings()

    @property
    def is_dhw_active(self) -> bool:
        """Return True if Domestic Hot Water (DHW) production is active."""
        # 1. Explicit user-configured DHW active sensor
        dhw_sensor = getattr(self, "dhw_active_sensor", None)
        if dhw_sensor:
            st = self.hass.states.get(dhw_sensor)
            if st and st.state not in ("unavailable", "unknown"):
                val = str(st.state).lower()
                if val in ("on", "true", "1", "charging", "heat", "heating", "active"):
                    return True
                if st.attributes:
                    for ak in ("charging", "is_charging", "dhw_active", "active"):
                        av = st.attributes.get(ak)
                        if av is True or (isinstance(av, str) and av.lower() in ("true", "on", "1")):
                            return True
                return False

        # 2. Plant diagnostics / OpenTherm auto-discovery
        if hasattr(self, "plant_diagnostics"):
            if self.plant_diagnostics.get_opentherm_diagnostics().get("dhw_active", False):
                return True

        # 3. Direct fallback for well-known standard EMS-ESP entities (e.g. in Relay mode)
        for std_id in ("binary_sensor.boiler_dhw_charging", "binary_sensor.dhw_charging"):
            st = self.hass.states.get(std_id)
            if st and st.state.lower() in ("on", "true", "1", "charging", "heat", "heating"):
                return True

        return False
                    
    @property
    def boiler_status_reason(self) -> str:
        """Return human-readable explanation of why the boiler is currently in its state."""
        return getattr(self.boiler_backend, "status_reason", "unknown")
                    
    @property
    def diagnostics_history(self) -> list[dict[str, Any]]:
        """Return recent diagnostic trace history."""
        return list(self._diagnostics_history)
        
    def record_diagnostic_event(self, event_type: str, details: dict[str, Any] | None = None) -> None:
        """Record a diagnostic event in the circular trace buffer (fail-safe)."""
        try:
            entry: dict[str, Any] = {
                "timestamp": dt_util.now().isoformat(),
                "type": event_type,
            }
            if details:
                entry.update(details)
            self._diagnostics_history.append(entry)
        except Exception:
            pass


    @property
    def current_global_preset(self) -> str:
        return self.zone_manager.current_global_preset

    def get_global_preset(self) -> str:
        return self.zone_manager.get_global_preset()

    async def async_set_global_preset(self, preset: str) -> None:
        await self.zone_manager.async_set_global_preset(preset)

    def get_persistent_data(self, key: str, default: Any = None) -> Any:
        """Get a persistent setting."""
        return self._settings.get(key, default)
        
    async def async_set_persistent_data(self, key: str, value: Any) -> None:
        """Set a persistent setting."""
        self._settings[key] = value
        if hasattr(self, "storage") and self.storage:
            self.storage._pending_settings_save_deadline = None
        await self._settings_store.async_save(self._settings)



    def debounced_save_thermal_states(self, thermal_models) -> None:
        if hasattr(self, "storage") and self.storage:
            self.storage.debounced_save_thermal_states(thermal_models)

    async def async_load_storage(self) -> None:
        """Load stored window states and presets."""
        try:
            stored = await self._store.async_load()
        except Exception as err:
            _LOGGER.warning("Failed to load window store; resetting to defaults: %s", err)
            stored = None
        if stored is None and hasattr(self, "_legacy_window_store"):
            try:
                stored = await self._legacy_window_store.async_load()
            except Exception as err:
                _LOGGER.warning("Failed to load legacy window store: %s", err)
                stored = None
            if stored and isinstance(stored, dict):
                _LOGGER.info("Migrating legacy window states to entry storage")
                await self._store.async_save(stored)
        if stored and isinstance(stored, dict):
            self.zone_manager._pre_window_state.clear()
            self.zone_manager._pre_window_state.update(stored)
            self.storage._pre_window_state.clear()
            self.storage._pre_window_state.update(stored)
            _LOGGER.debug("Loaded pre_window_state from storage: %s", self.zone_manager._pre_window_state)
            
        try:
            preset_stored = await self._preset_store.async_load()
        except Exception as err:
            _LOGGER.warning("Failed to load preset store; resetting to defaults: %s", err)
            preset_stored = None
        if preset_stored and isinstance(preset_stored, dict):
            self._presets.clear()
            self._presets.update(preset_stored)
            _LOGGER.debug("Loaded presets from storage: %s", self._presets)
            
        try:
            settings_stored = await self._settings_store.async_load()
        except Exception as err:
            _LOGGER.warning("Failed to load settings store; resetting to defaults: %s", err)
            settings_stored = None
        if settings_stored and isinstance(settings_stored, dict):
            self._settings.clear()
            self._settings.update(settings_stored)
            _LOGGER.debug("Loaded settings from storage: %s", self._settings)

        if self._settings.get(KEY_DEMAND_STRATEGY) in VALID_DEMAND_STRATEGIES:
            self.demand_aggregator.strategy = self._settings[KEY_DEMAND_STRATEGY]
            
        # Always load stored state into ZoneManager (even if settings_stored is empty)
        saved_zone_modes = self._settings.get("zone_modes", {})
        self.zone_manager.load_state(
            self.zone_manager._pre_window_state,
            self._presets,
            saved_zone_modes
        )
        for cid, mode in saved_zone_modes.items():
            if cid in self._climate_callbacks:
                self._climate_callbacks[cid]()
        
        # Load autotuner states
        autotune_data = self._settings.get("autotuners", {})
        for climate_id, tuner in self._autotuners.items():
            if climate_id in autotune_data:
                tuner.load_state(autotune_data[climate_id])
                if tuner.state == tuner.STATE_COMPLETED or getattr(tuner, "manual_overrides", None):
                    self.zone_controller._apply_tuner_pid_to_controller(climate_id)
                    _LOGGER.info(
                        "Restored Smart PID for %s: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                        climate_id,
                        tuner.kp,
                        tuner.ki,
                        tuner.kd,
                    )

        # Load thermal models states
        thermal_data = self._settings.get("thermal_models", {})
        for climate_id, model in self._thermal_models.items():
            if climate_id in thermal_data:
                model.load_state(thermal_data[climate_id])
                _LOGGER.info("Restored Thermal Model for %s: Heating=%.2f, Cooling=%.2f, Inertia=%.2f", 
                             climate_id, model.heating_rate, model.cooling_rate, model.thermal_inertia)

        saved_wall_time = self._settings.get("last_active_wall_time")
        if saved_wall_time is not None:
            try:
                self._last_active_time = time.monotonic() - max(0.0, time.time() - float(saved_wall_time))
            except (ValueError, TypeError):
                pass

        if hasattr(self, "schedule_manager"):
            self.schedule_manager.load_from_storage()
            if self.schedule_manager.scheduler_enabled or self.schedule_manager.profile_expires_at:
                await self.schedule_manager.async_evaluate_schedule(dt_util.now())

    async def async_save_storage(self) -> None:
        """Save window states, presets and settings to storage."""
        await self._store.async_save(self.zone_manager._pre_window_state)
        await self._preset_store.async_save(self.zone_manager._presets)
        await self._settings_store.async_save(self._settings)

    async def _async_save_autotuner_states(self) -> None:
        """Save autotuner learning progress to storage."""
        data = {climate_id: tuner.dump_state() for climate_id, tuner in self._autotuners.items()}
        await self.async_set_persistent_data("autotuners", data)

    async def _async_save_thermal_states(self) -> None:
        """Save thermal model learning progress to storage."""
        data = {climate_id: model.dump_state() for climate_id, model in self._thermal_models.items()}
        await self.async_set_persistent_data("thermal_models", data)

    async def _async_save_presets_storage(self) -> None:
        """Save presets to storage."""
        # Save the dictionary maintained by the zone manager
        await self._preset_store.async_save(self.zone_manager._presets)

    def register_select(self, key: str, select_entity: Any) -> None:
        """Register a select entity."""
        self._select_entities[key] = select_entity


    def set_min_cycle_on(self, value: float) -> None:
        self._min_cycle_on = value
        if hasattr(self, "boiler_backend") and hasattr(self.boiler_backend, "set_min_cycle_on"):
            self.boiler_backend.set_min_cycle_on(int(value))
        
    def set_min_cycle_off(self, value: float) -> None:
        self._min_cycle_off = value
        if hasattr(self, "boiler_backend") and hasattr(self.boiler_backend, "set_min_cycle_off"):
            self.boiler_backend.set_min_cycle_off(int(value))
        
    def set_valve_delay(self, value: float) -> None:
        self._valve_delay = value
        if hasattr(self, "boiler_backend") and hasattr(self.boiler_backend, "set_valve_delay"):
            self.boiler_backend.set_valve_delay(int(value))

    @property
    def master_enabled(self) -> bool:
        """Return master switch state."""
        return self._master_state

    @master_enabled.setter
    def master_enabled(self, state: bool) -> None:
        """Set master switch state."""
        self._master_state = bool(state)

    def set_master_state(self, state: bool) -> None:
        """Set master state (called by master switch entity)."""
        self._master_state = state

    def get_master_state(self) -> bool:
        """Get current master state."""
        return self._master_state

    def async_setup_listeners(self) -> None:
        """Set up state change listeners for all climate entities."""
        tracked_ids: set[str] = {
            make_zone_entity_id(z[CONF_ZONE_NAME])
            for z in self.zones
            if z.get(CONF_ZONE_NAME)
        }
        tracked_ids.update(self._entity_id_aliases.keys())
        for ent in self._climate_entities.values():
            eid = getattr(ent, "entity_id", None)
            if eid:
                tracked_ids.add(eid)
        climate_entities = sorted(tracked_ids)

        if climate_entities:
            self._unsub_listeners.append(
                async_track_state_change_event(
                    self.hass,
                    climate_entities,
                    self._async_on_climate_state_changed,
                )
            )
            _LOGGER.debug(
                "Listening to climate state changes for: %s", climate_entities
            )
            
        # Listen for window sensors
        window_sensors = [
            z[CONF_ZONE_WINDOW_SENSOR] for z in self.zones 
            if z.get(CONF_ZONE_WINDOW_SENSOR) and z[CONF_ZONE_WINDOW_SENSOR] != "none"
        ]
        
        if window_sensors:
            self._unsub_listeners.append(
                async_track_state_change_event(
                    self.hass,
                    window_sensors,
                    self.zone_manager.async_on_window_state_changed,
                )
            )
            _LOGGER.debug(
                "Listening to window state changes for: %s", window_sensors
            )

        # Start periodic PWM evaluation (every 10 seconds)
        self._unsub_listeners.append(
            async_track_time_interval(
                self.hass,
                self.plant_orchestrator.async_tick,
                timedelta(seconds=10)
            )
        )

        self.routine_manager.async_setup_listeners()

        # Listen every minute for Schedule Profile evaluation
        if hasattr(self, "schedule_manager"):
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass,
                    self.schedule_manager.async_evaluate_schedule,
                    timedelta(minutes=1),
                )
            )

        # Listen every hour for Anti-Seize check
        self._unsub_listeners.append(
            async_track_time_interval(
                self.hass,
                self.anti_seize_manager.check_anti_seize,
                timedelta(hours=1),
            )
        )
        
        # Listen every 5 minutes for Calendar API checks
        if self.global_calendar_id:
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass,
                    self.calendar_manager.async_check_global_calendar,
                    timedelta(minutes=5),
                )
            )
            # Check immediately on startup
            self.hass.async_create_task(self.calendar_manager.async_check_global_calendar(dt_util.now()))


    def async_teardown_listeners(self) -> None:
        """Remove all state change listeners."""
        if hasattr(self, "routine_manager") and self.routine_manager:
            self.routine_manager.cleanup()
        if hasattr(self, "anti_seize_manager") and self.anti_seize_manager:
            anti_seize_task = getattr(self.anti_seize_manager, "_task", None)
            if anti_seize_task and not anti_seize_task.done():
                anti_seize_task.cancel()
        backend_task = getattr(self.boiler_backend, "_pending_boiler_task", None)
        if backend_task and not backend_task.done():
            backend_task.cancel()
            self.boiler_backend._pending_boiler_task = None

        for unsub in self._unsub_listeners:
            unsub()
        self._unsub_listeners.clear()


    async def _async_on_climate_state_changed(self, event) -> None:
        entity_id = event.data.get("entity_id")
        new_state = event.data.get("new_state")
        if not new_state:
            return
        old_state = event.data.get("old_state")
        if old_state is not None:
            old_attrs = getattr(old_state, "attributes", None)
            new_attrs = getattr(new_state, "attributes", None)
            if (
                isinstance(old_attrs, Mapping)
                and isinstance(new_attrs, Mapping)
                and getattr(old_state, "state", None) == getattr(new_state, "state", None)
                and all(old_attrs.get(k) == new_attrs.get(k) for k in _CLIMATE_RELEVANT_ATTRS)
            ):
                return
        canon_id = self.resolve_zone_id(entity_id)
        demand = await self.zone_controller.async_update_zone(canon_id, new_state)
        self.demand_aggregator.set_zone_demand(canon_id, demand)
        # Immediately trigger boiler update to improve UI responsiveness when lowering target
        if hasattr(self, "plant_orchestrator"):
            await self.plant_orchestrator._async_update_boiler()


    def get_zone_mode(self, climate_id: str) -> str:
        return self.zone_manager.get_zone_mode(self.resolve_zone_id(climate_id))

    def set_zone_mode(self, climate_id: str, mode: str, save_to_preset: bool = True) -> None:
        self.zone_manager.set_zone_mode(self.resolve_zone_id(climate_id), mode, save_to_preset=save_to_preset)
        
    def get_zone_demand(self, climate_id: str) -> float:
        return self.demand_aggregator.get_zone_demand(self.resolve_zone_id(climate_id))

    def set_zone_demand(self, climate_id: str, demand: float) -> None:
        self.demand_aggregator.set_zone_demand(self.resolve_zone_id(climate_id), demand)

    def get_autotuner(self, climate_id: str):
        return self.zone_controller.get_autotuner(self.resolve_zone_id(climate_id))

    def is_zone_in_frost_emergency(self, climate_id: str) -> bool:
        """Return True if anti-frost is enabled and zone temperature is below the safety threshold."""
        if hasattr(self, "frost_manager") and self.frost_manager:
            return self.frost_manager.is_zone_in_frost_emergency(climate_id)
        return False
        
    async def async_apply_master_on(self) -> None:
        """Master turned ON: set heat mode for enabled zones, off for disabled."""
        _LOGGER.debug("Master ON → applying to all zones")
        for zone in self.zones:
            climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
            mode = self.zone_manager.get_zone_mode(climate_id)
            zone_enabled = (mode != ZONE_MODE_BYPASS)
            if zone_enabled:
                await self._async_set_hvac_mode(climate_id, HVAC_MODE_HEAT)
            else:
                await self._async_set_hvac_mode(climate_id, HVAC_MODE_OFF)

    async def async_apply_master_off(self) -> None:
        """Master turned OFF: turn off all non-frost zones and stop idle boiler."""
        _LOGGER.debug("Master OFF → turning off all zones")
        frost_mgr = getattr(self, "frost_manager", None)
        any_frost_active = False
        for zone in self.zones:
            climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
            if (
                frost_mgr is not None
                and callable(getattr(frost_mgr, "is_zone_in_frost_emergency", None))
                and frost_mgr.is_zone_in_frost_emergency(climate_id) is True
            ):
                any_frost_active = True
                _LOGGER.warning("Master OFF skipped for zone %s due to active frost emergency", climate_id)
                continue
            await self._async_set_hvac_mode(climate_id, HVAC_MODE_OFF)
        if any_frost_active:
            _LOGGER.warning("Master OFF: keeping boiler available for active frost emergency")
            return
        # Boiler will auto-turn off via state change listener,
        # but we also force it off here for safety ignoring locks
        await self.plant_orchestrator.boiler_backend.async_emergency_off()



    async def _async_set_hvac_mode(self, climate_entity: str, mode: str) -> None:
        """Set HVAC mode on a climate entity."""
        real_entity = self.get_real_entity_id(climate_entity)
        state = self.hass.states.get(real_entity)
        if state is None:
            _LOGGER.warning("Climate entity %s not found, skipping", real_entity)
            return
            
        current_mode = state.state
        if current_mode == mode:
            return
        _LOGGER.debug("Setting %s → hvac_mode: %s", real_entity, mode)
        await self.hass.services.async_call(
            CLIMATE_DOMAIN,
            SERVICE_SET_HVAC_MODE,
            {ATTR_ENTITY_ID: real_entity, ATTR_HVAC_MODE: mode},
            blocking=False,
        )

