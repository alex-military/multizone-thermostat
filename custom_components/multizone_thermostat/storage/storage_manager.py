import logging
import inspect
import math
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store
import homeassistant.util.dt as dt_util
try:
    from homeassistant.exceptions import HomeAssistantError
except ImportError:  # Minimal stub environment
    HomeAssistantError = Exception  # type: ignore[misc,assignment]

_LOGGER = logging.getLogger(__name__)

from ..const import (
    DOMAIN,
    CONF_MASTER_HVAC_MODE,
    HVAC_MODE_HEAT,
    HVAC_MODE_COOL,
    KEY_DEMAND_STRATEGY,
)
from ..demand_aggregator import VALID_DEMAND_STRATEGIES
try:
    from ..custom_types import PreWindowState
except ImportError:
    from ..zone_manager import PreWindowState

WINDOW_STORAGE_VERSION = 1
PRESET_STORAGE_VERSION = 1
SETTINGS_STORAGE_VERSION = 1

class StorageManager:
    """Gestisce la persistenza locale (I/O) dell'integrazione Multizone Thermostat."""

    def __init__(self, hass: HomeAssistant, entry_id: str):
        self.hass = hass
        self.entry_id = entry_id
        
        # Bug 2 Fixed: Isolate window states per entry_id
        self._window_store = Store(hass, WINDOW_STORAGE_VERSION, f"{DOMAIN}_{entry_id}_window_states")
        self._preset_store = Store(hass, PRESET_STORAGE_VERSION, f"{DOMAIN}_{entry_id}_presets")
        self._settings_store = Store(hass, SETTINGS_STORAGE_VERSION, f"{DOMAIN}_{entry_id}_settings")
        
        # Legacy store for migration
        self._legacy_window_store = Store(hass, WINDOW_STORAGE_VERSION, f"{DOMAIN}.window_states")
        
        self._pre_window_state: dict[str, str] = {}
        self._presets_heat: dict[str, dict] = {}
        self._presets_cool: dict[str, dict] = {}
        self._presets: dict[str, dict] = self._presets_heat
        self._settings: dict[str, Any] = {}
        self._pending_settings_save_deadline: float | None = None

    @property
    def pre_window_state(self) -> dict[str, str]:
        return self._pre_window_state

    @property
    def presets(self) -> dict[str, dict]:
        """Backward-compatible access returning heating presets."""
        return self._presets_heat

    @property
    def presets_heat(self) -> dict[str, dict]:
        """Return heating presets."""
        return self._presets_heat

    @property
    def presets_cool(self) -> dict[str, dict]:
        """Return cooling presets."""
        return self._presets_cool

    @property
    def settings(self) -> dict[str, Any]:
        return self._settings

    def _get_settings_data(self) -> dict[str, Any]:
        self._pending_settings_save_deadline = None
        return self._settings

    def _schedule_settings_save(self, delay: float) -> None:
        """Schedule _settings_store delayed save without pushing back a shorter pending save."""
        if not hasattr(self, "_settings_store") or self._settings_store is None:
            return
        now = time.monotonic()
        target_deadline = now + max(0.0, float(delay))
        pending = getattr(self, "_pending_settings_save_deadline", None)
        if pending is not None and pending > now and target_deadline > pending:
            return
        self._pending_settings_save_deadline = target_deadline
        self._settings_store.async_delay_save(self._get_settings_data, delay)

    async def _async_safe_load(self, store: Any, label: str) -> Any:
        """Load JSON store safely, returning None on corruption or I/O errors."""
        if store is None:
            return None
        try:
            res = store.async_load()
            return await res if inspect.isawaitable(res) else res
        except (HomeAssistantError, OSError, ValueError, TypeError) as err:
            _LOGGER.warning("Failed to load %s store; falling back to defaults: %s", label, err)
            return None

    def _get_window_data(self) -> dict[str, str]:
        return self._pre_window_state

    def _get_preset_data(self) -> dict[str, dict]:
        return {
            "presets_heat": self._presets_heat,
            "presets_cool": self._presets_cool,
        }

    async def async_initialize(self) -> None:
        """Load all stored states from disk."""
        stored_windows = await self._async_safe_load(self._window_store, "window_states")
        if stored_windows is None:
            # Try to migrate from legacy global window store
            stored_windows = await self._async_safe_load(self._legacy_window_store, "legacy_window_states")
            if stored_windows and isinstance(stored_windows, dict):
                _LOGGER.info("Migrating legacy window states to entry-specific storage")
                converted = {
                    k: PreWindowState(v) if isinstance(v, dict) else v
                    for k, v in stored_windows.items()
                }
                self._pre_window_state.clear()
                self._pre_window_state.update(converted)
                # Save immediately to new store
                self._window_store.async_delay_save(self._get_window_data, 1.0)
        
        if stored_windows and isinstance(stored_windows, dict):
            converted = {
                k: PreWindowState(v) if isinstance(v, dict) else v
                for k, v in stored_windows.items()
            }
            self._pre_window_state.clear()
            self._pre_window_state.update(converted)
            _LOGGER.debug("Loaded pre_window_state from storage: %s", self._pre_window_state)
            
        stored_presets = await self._async_safe_load(self._preset_store, "presets")
        if stored_presets and isinstance(stored_presets, dict):
            if "presets_heat" in stored_presets or "presets_cool" in stored_presets:
                raw_ph = stored_presets.get("presets_heat")
                raw_pc = stored_presets.get("presets_cool")
                self._presets_heat.clear()
                self._presets_heat.update(raw_ph if isinstance(raw_ph, dict) else {})
                self._presets_cool.clear()
                self._presets_cool.update(raw_pc if isinstance(raw_pc, dict) else {})
            else:
                self._presets_heat.clear()
                self._presets_heat.update(stored_presets)
                self._presets_cool.clear()
            _LOGGER.debug("Loaded presets from storage: heat=%s, cool=%s", self._presets_heat, self._presets_cool)
            
        stored_settings = await self._async_safe_load(self._settings_store, "settings")
        if stored_settings and isinstance(stored_settings, dict):
            self._settings.clear()
            self._settings.update(stored_settings)
            _LOGGER.debug("Loaded settings from storage: %s", self._settings)

    def get_data(self, key: str, default: Any = None) -> Any:
        """Get a persistent setting."""
        return self._settings.get(key, default)

    async def async_set_data(self, key: str, value: Any) -> None:
        """Set a persistent setting and save."""
        self._settings[key] = value
        # Bug 3 Fixed: Use delay_save for settings to prevent IO spam (5 seconds)
        self._schedule_settings_save(5.0)

    async def async_save_windows(self, pre_window_state: dict[str, str | dict]) -> None:
        """Save window states to storage."""
        if pre_window_state is not self._pre_window_state:
            converted = {
                k: PreWindowState(v) if isinstance(v, dict) else v
                for k, v in pre_window_state.items()
            }
            self._pre_window_state.clear()
            self._pre_window_state.update(converted)
        # Bug 3 Fixed: Use delay_save
        self._window_store.async_delay_save(self._get_window_data, 5.0)

    async def async_save_presets(
        self,
        presets_heat: dict[str, dict] | None = None,
        presets_cool: dict[str, dict] | None = None,
    ) -> None:
        """Save presets to storage."""
        if presets_heat is not None:
            if isinstance(presets_heat, dict) and ("presets_heat" in presets_heat or "presets_cool" in presets_heat):
                self._presets_heat.clear()
                self._presets_heat.update(presets_heat.get("presets_heat", {}))
                if "presets_cool" in presets_heat:
                    self._presets_cool.clear()
                    self._presets_cool.update(presets_heat.get("presets_cool", {}))
            elif presets_heat is not self._presets_heat:
                self._presets_heat.clear()
                self._presets_heat.update(presets_heat)
        if presets_cool is not None and presets_cool is not self._presets_cool:
            self._presets_cool.clear()
            self._presets_cool.update(presets_cool)
        # Bug 3 Fixed: Use delay_save
        self._preset_store.async_delay_save(self._get_preset_data, 5.0)

    async def async_save_autotuner_states(
        self,
        autotuners_heat: dict,
        autotuners_cool: dict | None = None,
    ) -> None:
        """Save autotuner learning progress to storage for both heating and cooling tracks."""
        if autotuners_cool is None and isinstance(autotuners_heat, dict):
            # Check if autotuners_heat already contains "heat" or is flat dict
            if "heat" in autotuners_heat or "cool" in autotuners_heat:
                await self.async_set_data("autotuners", autotuners_heat)
                return
            data = {
                "heat": {climate_id: tuner.dump_state() for climate_id, tuner in autotuners_heat.items()},
                "cool": {},
            }
        else:
            data = {
                "heat": {climate_id: tuner.dump_state() for climate_id, tuner in autotuners_heat.items()},
                "cool": {climate_id: tuner.dump_state() for climate_id, tuner in (autotuners_cool or {}).items()},
            }
        await self.async_set_data("autotuners", data)

    async def async_save_thermal_states(self, thermal_models: dict) -> None:
        """Save thermal model learning progress to storage."""
        data = {climate_id: model.dump_state() for climate_id, model in thermal_models.items()}
        await self.async_set_data("thermal_models", data)

    def debounced_save_thermal_states(self, thermal_models: dict) -> None:
        """Debounced save of thermal model learning progress (avoid SD card wear)."""
        data = {climate_id: model.dump_state() for climate_id, model in thermal_models.items()}
        self._settings["thermal_models"] = data
        
        # Bug 1 Fixed: Use native HA Store delay_save which guarantees flush on HA stop
        self._schedule_settings_save(120.0)

    def debounced_save_settings(self, delay: float = 60.0) -> None:
        """Debounced save of settings/runtime timestamps (avoids SD card wear)."""
        self._schedule_settings_save(delay)

    def async_unload(self) -> None:
        """Cancel any pending tasks on unload."""
        # Note: Store handles its own shutdown flushing via HA core events.
        pass

    async def async_load_coordinator_storage(self, coordinator: Any) -> None:
        """Load stored window states, presets and settings and initialize coordinator state."""
        window_store = getattr(coordinator, "_store", self._window_store)
        legacy_window_store = getattr(coordinator, "_legacy_window_store", self._legacy_window_store)
        preset_store = getattr(coordinator, "_preset_store", self._preset_store)
        settings_store = getattr(coordinator, "_settings_store", self._settings_store)

        stored = await self._async_safe_load(window_store, "window_states")
        if stored is None and legacy_window_store:
            stored = await self._async_safe_load(legacy_window_store, "legacy_window_states")
            if stored and isinstance(stored, dict):
                _LOGGER.info("Migrating legacy window states to entry storage")
                res_save = window_store.async_save(stored)
                if inspect.isawaitable(res_save):
                    await res_save
        if stored and isinstance(stored, dict):
            parsed_stored = {
                k: PreWindowState(v) if isinstance(v, dict) else v
                for k, v in stored.items()
            }
            zm = getattr(coordinator, "zone_manager", None)
            from ..zone_manager import ZoneManager
            if isinstance(zm, ZoneManager):
                zm.set_pre_window_state(parsed_stored)
            elif zm is not None:
                if isinstance(getattr(zm, "_pre_window_state", None), dict):
                    zm._pre_window_state.clear()
                    zm._pre_window_state.update(parsed_stored)
                elif hasattr(zm, "set_pre_window_state"):
                    zm.set_pre_window_state(parsed_stored)
            self._pre_window_state.clear()
            self._pre_window_state.update(parsed_stored)
            _LOGGER.debug(
                "Loaded pre_window_state from storage: %s",
                getattr(zm, "pre_window_state", getattr(zm, "_pre_window_state", None)),
            )

        settings_stored = await self._async_safe_load(settings_store, "settings")
        if settings_stored and isinstance(settings_stored, dict):
            self._settings.clear()
            self._settings.update(settings_stored)
            _LOGGER.debug("Loaded settings from storage: %s", self._settings)

        saved_hvac_mode = self._settings.get(CONF_MASTER_HVAC_MODE)
        if saved_hvac_mode in (HVAC_MODE_HEAT, HVAC_MODE_COOL):
            coordinator.master_hvac_mode = saved_hvac_mode

        preset_stored = await self._async_safe_load(preset_store, "presets")
        if preset_stored and isinstance(preset_stored, dict):
            if "presets_heat" in preset_stored or "presets_cool" in preset_stored:
                raw_ph = preset_stored.get("presets_heat")
                raw_pc = preset_stored.get("presets_cool")
                self._presets_heat.clear()
                self._presets_heat.update(raw_ph if isinstance(raw_ph, dict) else {})
                self._presets_cool.clear()
                self._presets_cool.update(raw_pc if isinstance(raw_pc, dict) else {})
            else:
                self._presets_heat.clear()
                self._presets_heat.update(preset_stored)
                self._presets_cool.clear()
            _LOGGER.debug("Loaded presets from storage: heat=%s, cool=%s", self.presets_heat, self.presets_cool)

        if self._settings.get(KEY_DEMAND_STRATEGY) in VALID_DEMAND_STRATEGIES:
            coordinator.demand_aggregator.strategy = self._settings[KEY_DEMAND_STRATEGY]

        raw_zone_modes = self._settings.get("zone_modes")
        saved_zone_modes = raw_zone_modes if isinstance(raw_zone_modes, dict) else {}
        zm = getattr(coordinator, "zone_manager", None)
        from ..zone_manager import ZoneManager
        pre_win = (
            zm.pre_window_state
            if isinstance(zm, ZoneManager)
            else getattr(zm, "_pre_window_state", getattr(zm, "pre_window_state", {}))
        )
        if zm and hasattr(zm, "load_state"):
            zm.load_state(
                pre_win,
                self.presets_heat,
                saved_zone_modes,
                self.presets_cool,
            )
        for cid, mode in saved_zone_modes.items():
            if cid in coordinator._climate_callbacks:
                coordinator._climate_callbacks[cid]()

        autotune_data = self._settings.get("autotuners", {})
        thermal_data = self._settings.get("thermal_models", {})
        if hasattr(coordinator, "zone_controller"):
            coordinator.zone_controller.load_state(autotune_data, thermal_data)
        else:
            for climate_id, tuner in getattr(coordinator, "_autotuners", {}).items():
                if climate_id in autotune_data:
                    tuner.load_state(autotune_data[climate_id])
                    if tuner.state == tuner.STATE_COMPLETED:
                        coordinator._pids[climate_id].set_pid_param(kp=tuner.kp, ki=tuner.ki, kd=tuner.kd)
            for climate_id, model in getattr(coordinator, "_thermal_models", {}).items():
                if climate_id in thermal_data:
                    model.load_state(thermal_data[climate_id])

        saved_wall_time = self._settings.get("last_active_wall_time")
        if saved_wall_time is not None and not isinstance(saved_wall_time, bool):
            try:
                parsed_wall = float(saved_wall_time)
                if math.isfinite(parsed_wall):
                    coordinator._last_active_time = time.monotonic() - max(0.0, time.time() - parsed_wall)
            except (ValueError, TypeError):
                pass

        if hasattr(coordinator, "schedule_manager"):
            coordinator.schedule_manager.load_from_storage()
            if coordinator.schedule_manager.scheduler_enabled or coordinator.schedule_manager.profile_expires_at:
                res_sched = coordinator.schedule_manager.async_evaluate_schedule(dt_util.now())
                if inspect.isawaitable(res_sched):
                    await res_sched
