"""Switch platform for Multizone Thermostat: master switch + per-zone switches."""
from __future__ import annotations

import inspect
import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
try:
    from homeassistant.const import EntityCategory
except ImportError:
    try:
        from homeassistant.helpers.entity import EntityCategory
    except ImportError:
        from enum import StrEnum
        class EntityCategory(StrEnum):
            CONFIG = "config"
            DIAGNOSTIC = "diagnostic"
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    DOMAIN,
    CONF_GEOFENCING_ENABLED,
    KEY_GEOFENCING_TOGGLE,
    KEY_AUTO_NIGHT_MODE,
    KEY_ANTI_SEIZE_ENABLED,
    KEY_ANTI_FROST_ENABLED,
    DEFAULT_ANTI_FROST_ENABLED,
    KEY_PHYSICAL_SYNC_PREFIX,
    KEY_PASSIVE_HEAT_PREFIX,
    CONF_ZONES,
    CONF_ZONE_NAME,
    CONF_ZONE_CLIMATES,
    make_zone_entity_id,
    make_via_device_kwargs,
    make_zone_device_info,
    is_diagnostic_zone,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switch entities from a config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]

    entities: list[SwitchEntity] = []

    # Master switch
    master_switch = MultizoneMasterSwitch(coordinator, config_entry.entry_id)
    entities.append(master_switch)

    # Weekly Scheduler Switch
    scheduler_switch = MultizoneSchedulerSwitch(coordinator, config_entry.entry_id)
    entities.append(scheduler_switch)

    # (Zone switches are now Select entities in select.py)

    # Auto Night Mode
    entities.append(MultizoneAutoNightModeSwitch(coordinator, config_entry.entry_id))

    # Geofencing (if enabled)
    cfg = {**config_entry.data, **getattr(config_entry, "options", {})}
    if cfg.get(CONF_GEOFENCING_ENABLED, True):
        entities.append(MultizoneGeofencingSwitch(coordinator, config_entry.entry_id))

    # Anti-seize Switch
    entities.append(MultizoneAntiSeizeSwitch(coordinator, config_entry.entry_id))

    # Anti-Frost Protection Switch
    entities.append(MultizoneAntiFrostSwitch(coordinator, config_entry.entry_id))

    # Per-Zone Physical Control Synchronization Switches (for zones with climates)
    zones = coordinator.zones
    for zone in zones:
        if is_diagnostic_zone(zone):
            continue
        zone_name = zone[CONF_ZONE_NAME]
        if zone.get(CONF_ZONE_CLIMATES) or zone.get("climate_entities"):
            entities.append(MultizonePhysicalSyncSwitch(coordinator, config_entry.entry_id, zone_name))
        # Per-Zone Passive Heat Switch (Dynamic Toggle for fancoils without valves / mezzanines)
        entities.append(MultizonePassiveHeatSwitch(coordinator, config_entry.entry_id, zone_name))
        # Per-Zone Manual PID Safety Unlock Switch (on Master Control device)
        entities.append(MultizonePIDManualUnlockSwitch(coordinator, config_entry.entry_id, zone_name))

    # Phase 11: Master Split Heating & Cooling switches
    entities.append(MultizoneMasterAllowSplitHeatingSwitch(coordinator, config_entry.entry_id))
    entities.append(MultizoneMasterAllowSplitCoolingSwitch(coordinator, config_entry.entry_id))

    async_add_entities(entities, True)


def _make_device_info(entry_id: str, master_device_id: str | None = None, device_type: str = "main") -> DeviceInfo:
    """Create a shared device info for all entities of this integration instance."""
    via_kwargs = make_via_device_kwargs(entry_id, master_device_id)
    if device_type == "time_geofencing":
        return DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_time_geofencing")},
            name="Time & Geofencing",
            manufacturer="Custom Integration",
            model="Time & Geofencing Settings",
            **via_kwargs,
        )
        
    return DeviceInfo(
        identifiers={(DOMAIN, entry_id)},
        name="Master Control",
        manufacturer="Custom Integration",
        model="Master Control",
    )


class MultizoneMasterSwitch(RestoreEntity, SwitchEntity):
    """Master switch that enables/disables the entire heating system."""

    _attr_has_entity_name = True
    _attr_translation_key = "master"
    _attr_icon = "mdi:home-thermometer"

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize master switch."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_master"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))
        self._is_on: bool = False

    @property
    def is_on(self) -> bool:
        """Return true if switch is on."""
        return self._coordinator._master_state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        attrs = {
            "multizone_type": "master",
            "boiler_switch": self._coordinator.boiler_switch,
            "boiler_status_reason": self._coordinator.boiler_status_reason,
            "boiler_mode": self._coordinator.boiler_mode,
            "master_hvac_mode": getattr(self._coordinator, "master_hvac_mode", "heat"),
            "season": "summer" if getattr(self._coordinator, "master_hvac_mode", "heat") == "cool" else "winter",
        }
        if hasattr(self._coordinator, "schedule_manager") and hasattr(self._coordinator.schedule_manager, "get_state_summary"):
            attrs["schedule_status"] = self._coordinator.schedule_manager.get_state_summary()
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn master on."""
        self._is_on = True
        self._coordinator.set_master_state(True)
        await self._coordinator.async_apply_master_on()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn master off."""
        self._is_on = False
        self._coordinator.set_master_state(False)
        await self._coordinator.async_apply_master_off()
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Restore state on HA restart."""
        await super().async_added_to_hass()
        self._coordinator.register_master_switch(self)
        last_state = await self.async_get_last_state()
        if last_state is not None:
            is_on = last_state.state == "on"
            self._coordinator.set_master_state(is_on)
            _LOGGER.debug("Master switch restored to: %s", is_on)

    async def async_will_remove_from_hass(self) -> None:
        """Clean up when entity is removed from hass."""
        if getattr(self._coordinator, "_master_switch", None) is self:
            self._coordinator._master_switch = None
        await super().async_will_remove_from_hass()



class MultizoneAutoNightModeSwitch(SwitchEntity):
    """Switch to enable/disable Auto Night Mode."""

    _attr_has_entity_name = True
    _attr_translation_key = "auto_night_mode"
    _attr_icon = "mdi:theme-light-dark"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_auto_night"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None), "time_geofencing")

    @property
    def is_on(self) -> bool:
        """Return true if auto night mode is enabled."""
        return self._coordinator.get_persistent_data(KEY_AUTO_NIGHT_MODE, False)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable auto night mode."""
        await self._coordinator.async_set_persistent_data(KEY_AUTO_NIGHT_MODE, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable auto night mode."""
        await self._coordinator.async_set_persistent_data(KEY_AUTO_NIGHT_MODE, False)
        self.async_write_ha_state()


class MultizoneGeofencingSwitch(SwitchEntity):
    """Switch to dynamically enable/disable Geofencing."""

    _attr_has_entity_name = True
    _attr_translation_key = "geofencing"
    _attr_icon = "mdi:map-marker-radius"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_geofencing"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None), "time_geofencing")

    @property
    def is_on(self) -> bool:
        """Return true if geofencing is enabled."""
        return self._coordinator.get_persistent_data(KEY_GEOFENCING_TOGGLE, True)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable geofencing."""
        await self._coordinator.async_set_persistent_data(KEY_GEOFENCING_TOGGLE, True)
        rm = getattr(self._coordinator, "routine_manager", None)
        if rm is not None and callable(getattr(rm, "sync_presence_from_state", None)):
            rm.sync_presence_from_state()
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable geofencing."""
        await self._coordinator.async_set_persistent_data(KEY_GEOFENCING_TOGGLE, False)
        self.async_write_ha_state()

class MultizoneAntiSeizeSwitch(SwitchEntity):
    """Switch to dynamically enable/disable Anti-Seize (Summer Protection)."""

    _attr_has_entity_name = True
    _attr_translation_key = "anti_seize"
    _attr_icon = "mdi:valve-open"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_anti_seize"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))

    @property
    def is_on(self) -> bool:
        """Return true if anti-seize is enabled."""
        return self._coordinator.get_persistent_data(KEY_ANTI_SEIZE_ENABLED, False)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable anti-seize."""
        await self._coordinator.async_set_persistent_data(KEY_ANTI_SEIZE_ENABLED, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable anti-seize."""
        await self._coordinator.async_set_persistent_data(KEY_ANTI_SEIZE_ENABLED, False)
        self.async_write_ha_state()


class MultizoneAntiFrostSwitch(SwitchEntity):
    """Switch to globally enable/disable Anti-Frost protection."""

    _attr_has_entity_name = True
    _attr_translation_key = "anti_frost_protection"
    _attr_icon = "mdi:snowflake-alert"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_anti_frost"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))

    @property
    def is_on(self) -> bool:
        """Return true if anti-frost is enabled."""
        return self._coordinator.get_persistent_data(KEY_ANTI_FROST_ENABLED, DEFAULT_ANTI_FROST_ENABLED)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable anti-frost."""
        await self._coordinator.async_set_persistent_data(KEY_ANTI_FROST_ENABLED, True)
        self.async_write_ha_state()
        orch = getattr(self._coordinator, "plant_orchestrator", None)
        if orch is not None and callable(getattr(orch, "async_refresh", None)):
            res = orch.async_refresh()
            if inspect.isawaitable(res):
                await res

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable anti-frost."""
        await self._coordinator.async_set_persistent_data(KEY_ANTI_FROST_ENABLED, False)
        self.async_write_ha_state()
        orch = getattr(self._coordinator, "plant_orchestrator", None)
        if orch is not None and callable(getattr(orch, "async_refresh", None)):
            res = orch.async_refresh()
            if inspect.isawaitable(res):
                await res


class MultizonePhysicalSyncSwitch(SwitchEntity):
    """Switch to dynamically enable/disable physical thermostat/TRV control sync for a zone."""

    _attr_has_entity_name = True
    _attr_translation_key = "physical_controls_sync"
    _attr_icon = "mdi:knob"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str, zone_name: str) -> None:
        """Initialize per-zone physical sync switch."""
        self._coordinator = coordinator
        self._zone_name = zone_name
        safe_name = zone_name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        self._safe_name = safe_name
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_physical_sync_{safe_name}"
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, zone_name, master_dev_id)

    @property
    def is_on(self) -> bool:
        """Return true if physical sync is enabled for this zone."""
        key = f"{KEY_PHYSICAL_SYNC_PREFIX}{self._safe_name}"
        return self._coordinator.get_persistent_data(key, True)

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable physical controls synchronization."""
        key = f"{KEY_PHYSICAL_SYNC_PREFIX}{self._safe_name}"
        await self._coordinator.async_set_persistent_data(key, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable physical controls synchronization (lock virtual target/mode from physical overrides)."""
        key = f"{KEY_PHYSICAL_SYNC_PREFIX}{self._safe_name}"
        await self._coordinator.async_set_persistent_data(key, False)
        self.async_write_ha_state()


class MultizonePassiveHeatSwitch(SwitchEntity):
    """Switch to dynamically enable/disable passive heat allowance for a zone (e.g. fancoil without valve or open mezzanine)."""

    _attr_has_entity_name = True
    _attr_translation_key = "passive_heat"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str, zone_name: str) -> None:
        """Initialize per-zone passive heat switch."""
        self._coordinator = coordinator
        self._zone_name = zone_name
        safe_name = zone_name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        self._safe_name = safe_name
        self._climate_id = make_zone_entity_id(zone_name)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_passive_heat_{safe_name}"
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, zone_name, master_dev_id)

    @property
    def is_on(self) -> bool:
        """Return true if passive heat is allowed for this zone."""
        return self._coordinator.zone_manager.is_passive_heat_allowed(self._climate_id)

    @property
    def icon(self) -> str:
        """Return dynamic icon based on state."""
        return "mdi:radiator-disabled" if self.is_on else "mdi:radiator"

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable passive heat allowance."""
        key = f"{KEY_PASSIVE_HEAT_PREFIX}{self._safe_name}"
        await self._coordinator.async_set_persistent_data(key, True)
        self.async_write_ha_state()
        notify = getattr(self._coordinator, "notify_climate", None)
        if callable(notify):
            notify(self._climate_id)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable passive heat allowance."""
        key = f"{KEY_PASSIVE_HEAT_PREFIX}{self._safe_name}"
        await self._coordinator.async_set_persistent_data(key, False)
        self.async_write_ha_state()
        notify = getattr(self._coordinator, "notify_climate", None)
        if callable(notify):
            notify(self._climate_id)







class MultizoneSchedulerSwitch(RestoreEntity, SwitchEntity):
    """Switch to enable or disable the weekly multi-profile scheduler."""

    _attr_has_entity_name = True
    _attr_translation_key = "weekly_scheduler"
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize scheduler switch."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_weekly_scheduler"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))
        coordinator._scheduler_switch = self

    @property
    def is_on(self) -> bool:
        """Return true if scheduler is enabled."""
        if hasattr(self._coordinator, "schedule_manager"):
            return bool(self._coordinator.schedule_manager.scheduler_enabled)
        return False

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        attrs: dict[str, Any] = {}
        if hasattr(self._coordinator, "schedule_manager") and hasattr(self._coordinator.schedule_manager, "get_state_summary"):
            attrs["schedule_status"] = self._coordinator.schedule_manager.get_state_summary()
        return attrs

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on weekly scheduler."""
        if hasattr(self._coordinator, "schedule_manager"):
            await self._coordinator.schedule_manager.async_set_scheduler_enabled(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off weekly scheduler."""
        if hasattr(self._coordinator, "schedule_manager"):
            await self._coordinator.schedule_manager.async_set_scheduler_enabled(False)
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self) -> None:
        """Clear coordinator reference on entity removal."""
        await super().async_will_remove_from_hass()
        if getattr(self._coordinator, "_scheduler_switch", None) is self:
            self._coordinator._scheduler_switch = None



class MultizoneMasterAllowSplitHeatingSwitch(SwitchEntity):
    """Switch to globally enable or disable Split AC heating."""

    _attr_has_entity_name = True
    _attr_translation_key = "master_allow_split_heating"
    _attr_icon = "mdi:heat-pump"

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_allow_split_heating"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))

    @property
    def is_on(self) -> bool:
        """Return True if split heating is allowed."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            return bool(energy_mgr.is_split_heating_allowed())
        return True

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on split heating permission."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            await energy_mgr.async_set_split_heating_allowed(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off split heating permission."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            await energy_mgr.async_set_split_heating_allowed(False)
        self.async_write_ha_state()


class MultizoneMasterAllowSplitCoolingSwitch(SwitchEntity):
    """Switch to globally enable or disable Split AC cooling."""

    _attr_has_entity_name = True
    _attr_translation_key = "master_allow_split_cooling"
    _attr_icon = "mdi:air-conditioner"

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize switch."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_allow_split_cooling"
        self._attr_device_info = _make_device_info(entry_id, getattr(coordinator, "master_device_id", None))

    @property
    def is_on(self) -> bool:
        """Return True if split cooling is allowed."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            return bool(energy_mgr.is_split_cooling_allowed())
        return True

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on split cooling permission."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            await energy_mgr.async_set_split_cooling_allowed(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off split cooling permission."""
        energy_mgr = getattr(self._coordinator, "energy_manager", None)
        if energy_mgr is not None:
            await energy_mgr.async_set_split_cooling_allowed(False)
        self.async_write_ha_state()


class MultizonePIDManualUnlockSwitch(SwitchEntity):
    """Safety switch unlocking manual PID parameter editing for a zone on Master Control."""

    _attr_has_entity_name = True
    _attr_translation_key = "pid_manual_unlock"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: Any, entry_id: str, zone_name: str) -> None:
        """Initialize the PID manual unlock switch."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._zone_name = zone_name
        self._climate_id = make_zone_entity_id(zone_name)

        safe_name = zone_name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_pid_manual_unlock_{safe_name}"
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, zone_name, master_dev_id)

    @property
    def icon(self) -> str:
        return "mdi:lock-open-alert" if self.is_on else "mdi:lock"

    @property
    def is_on(self) -> bool:
        return bool(self._coordinator.get_pid_manual_unlock(self._zone_name))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "target_climate_entity": self._climate_id,
            "multizone_type": "pid_manual_unlock",
            "zone_name": self._zone_name,
            "warning": "Unlocking allows manual modification of Kp/Ki/Kd for this zone.",
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if hasattr(self._coordinator, "register_pid_listener"):
            self._coordinator.register_pid_listener(self._on_pid_change)
            self.async_on_remove(
                lambda: self._coordinator.unregister_pid_listener(self._on_pid_change)
            )

    @callback
    def _on_pid_change(self) -> None:
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Unlock manual PID editing for this zone."""
        await self._coordinator.async_set_pid_manual_unlock(self._zone_name, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Lock manual PID editing for this zone."""
        await self._coordinator.async_set_pid_manual_unlock(self._zone_name, False)
        self.async_write_ha_state()
