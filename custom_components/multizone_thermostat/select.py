"""Select platform for Multizone Thermostat: Global Preset."""
from __future__ import annotations

import logging

from homeassistant.components.climate import HVACMode
from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    DOMAIN,
    GLOBAL_PRESET_MANUAL,
    GLOBAL_PRESETS,
    ZONE_MODES,
    ZONE_MODE_PRIMARY,
    ZONE_MODE_SECONDARY,
    ZONE_MODE_BYPASS,
    CONF_ZONE_NAME,
    KEY_DEMAND_STRATEGY,
    make_zone_entity_id,
    make_via_device_kwargs,
)
from .coordinator import MultizoneCoordinator
from .demand_aggregator import VALID_DEMAND_STRATEGIES, DEMAND_STRATEGY_MAX

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the select platform."""
    coordinator: MultizoneCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]

    entities: list[SelectEntity] = [
        MultizoneGlobalPresetSelect(coordinator, entry.entry_id),
        MultizoneDemandStrategySelect(coordinator, entry.entry_id),
        MultizoneScheduleProfileSelect(coordinator, entry.entry_id),
    ]
    
    for zone in coordinator.zones:
        zone_name = zone[CONF_ZONE_NAME]
        entities.append(MultizoneZoneSelect(coordinator, entry.entry_id, zone_name))
        
    async_add_entities(entities)


class MultizoneGlobalPresetSelect(RestoreEntity, SelectEntity):
    """Global preset selector for the entire heating system."""

    _attr_has_entity_name = True
    _attr_translation_key = "global_preset"
    _attr_icon = "mdi:home-thermometer"

    def __init__(self, coordinator: MultizoneCoordinator, entry_id: str) -> None:
        """Initialize the global preset selector."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_global_preset"
        
        self._attr_options = GLOBAL_PRESETS

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def current_option(self) -> str:
        """Return the current selected option."""
        return self._coordinator.zone_manager.current_global_preset

    async def async_added_to_hass(self) -> None:
        """Restore previous state unless scheduler or storage already set an authoritative preset."""
        await super().async_added_to_hass()
        sched_mgr = getattr(self._coordinator, "schedule_manager", None)
        sched_enabled = bool(sched_mgr and getattr(sched_mgr, "scheduler_enabled", False) is True)
        if not sched_enabled:
            last_state = await self.async_get_last_state()
            if last_state is not None and last_state.state in self.options:
                self._coordinator.zone_manager.set_global_preset(last_state.state)
            elif not getattr(self._coordinator.zone_manager, "current_global_preset", None):
                self._coordinator.zone_manager.set_global_preset(GLOBAL_PRESET_MANUAL)

        self._coordinator.register_select("global_preset", self)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        if option not in self.options:
            _LOGGER.warning("Invalid option: %s", option)
            return

        # Notify coordinator to apply the new preset to all zones
        await self._coordinator.zone_manager.async_set_global_preset(option)
        self.async_write_ha_state()  # NEW-WARN-03: ensure UI updates immediately

    async def async_will_remove_from_hass(self) -> None:
        """Unregister from coordinator on removal."""
        for attr in ("_select_entities", "_selects"):
            reg = getattr(self._coordinator, attr, None)
            if isinstance(reg, dict):
                reg.pop("global_preset", None)


class MultizoneDemandStrategySelect(RestoreEntity, SelectEntity):
    """Demand aggregation strategy selector for the heating system."""

    _attr_has_entity_name = True
    _attr_translation_key = "demand_strategy"
    _attr_icon = "mdi:chart-bell-curve-cumulative"

    def __init__(self, coordinator: MultizoneCoordinator, entry_id: str) -> None:
        """Initialize the demand strategy selector."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_demand_strategy"
        self._attr_options = list(VALID_DEMAND_STRATEGIES)

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def options(self) -> list[str]:
        """Return the list of available options."""
        return self._attr_options

    @property
    def current_option(self) -> str:
        """Return the current selected option."""
        return self._coordinator.demand_aggregator.strategy

    async def async_added_to_hass(self) -> None:
        """Restore previous state."""
        await super().async_added_to_hass()
        saved = self._coordinator.get_persistent_data(KEY_DEMAND_STRATEGY)
        if saved in self.options:
            self._coordinator.demand_aggregator.strategy = saved
        else:
            last_state = await self.async_get_last_state()
            if last_state is not None and last_state.state in self.options:
                self._coordinator.demand_aggregator.strategy = last_state.state

        self._coordinator.register_select("demand_strategy", self)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        if option not in self.options:
            _LOGGER.warning("Invalid demand strategy: %s", option)
            return

        self._coordinator.demand_aggregator.strategy = option
        await self._coordinator.async_set_persistent_data(KEY_DEMAND_STRATEGY, option)
        if hasattr(self._coordinator, "plant_orchestrator") and self._coordinator.plant_orchestrator:
            await self._coordinator.plant_orchestrator._async_update_boiler()
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self) -> None:
        """Unregister from coordinator on removal."""
        for attr in ("_select_entities", "_selects"):
            reg = getattr(self._coordinator, attr, None)
            if isinstance(reg, dict):
                reg.pop("demand_strategy", None)


class MultizoneZoneSelect(RestoreEntity, SelectEntity):
    """Zone mode selector for each zone."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MultizoneCoordinator, entry_id: str, zone_name: str) -> None:
        """Initialize the zone mode selector."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._zone_name = zone_name
        self._climate_id = make_zone_entity_id(zone_name)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_zone_mode_{self._climate_id.replace('.', '_')}"
        self._attr_name = f"{zone_name} Mode"
        
        self._attr_options = ZONE_MODES
        self._attr_extra_state_attributes = {
            "zone_name": zone_name,
            "climate_entity": self._climate_id
        }

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        master_dev_id = getattr(self._coordinator, "master_device_id", None)
        return DeviceInfo(
            identifiers={(DOMAIN, f"{self._entry_id}_zone_modes")},
            name="Zone Modes",
            manufacturer="Custom Integration",
            model="Zone Modes",
            **make_via_device_kwargs(self._entry_id, master_dev_id),
        )

    @property
    def icon(self) -> str:
        """Return the icon based on the current option."""
        opt = self.current_option
        if opt == ZONE_MODE_SECONDARY:
            return "mdi:link-variant"
        if opt == ZONE_MODE_BYPASS:
            return "mdi:cancel"
        return "mdi:star-circle-outline"

    @property
    def current_option(self) -> str:
        """Return the current selected option."""
        return self._coordinator.get_zone_mode(self._climate_id)

    async def async_added_to_hass(self) -> None:
        """Restore previous state without clobbering coordinator-restored zone mode."""
        await super().async_added_to_hass()
        zm = getattr(self._coordinator, "zone_manager", None)
        zone_modes = getattr(zm, "_zone_modes", None) if zm is not None else None
        resolve_fn = getattr(self._coordinator, "resolve_zone_id", None)
        canon = resolve_fn(self._climate_id) if callable(resolve_fn) else self._climate_id
        if not (isinstance(zone_modes, dict) and canon in zone_modes):
            last_state = await self.async_get_last_state()
            if last_state is not None and last_state.state in self.options:
                self._coordinator.set_zone_mode(self._climate_id, last_state.state, save_to_preset=False)
            else:
                self._coordinator.set_zone_mode(self._climate_id, ZONE_MODE_PRIMARY, save_to_preset=False)

        self._coordinator.register_select(f"zone_mode_{self._climate_id}", self)

    async def async_select_option(self, option: str) -> None:
        """Change the selected option."""
        if option not in self.options:
            _LOGGER.warning("Invalid option: %s", option)
            return

        # Notify coordinator
        self._coordinator.set_zone_mode(self._climate_id, option)
        self.async_write_ha_state()
        
        # Turn off climate if bypass, or turn on if primary/secondary and master is on
        get_real = getattr(self._coordinator, "get_real_entity_id", None)
        resolved = get_real(self._climate_id) if callable(get_real) else None
        real_cid = resolved if isinstance(resolved, str) and resolved else self._climate_id
        climate_state = self.hass.states.get(real_cid)
        if option == ZONE_MODE_BYPASS:
            if climate_state and climate_state.state != HVACMode.OFF:
                try:
                    await self.hass.services.async_call(
                        "climate",
                        "set_hvac_mode",
                        {"entity_id": real_cid, "hvac_mode": HVACMode.OFF},
                        blocking=False,
                    )
                except Exception as ex:
                    _LOGGER.warning("Could not turn off climate %s: %s", real_cid, ex)
        else:
            if self._coordinator.get_master_state() and climate_state and climate_state.state != HVACMode.HEAT:
                try:
                    await self.hass.services.async_call(
                        "climate",
                        "set_hvac_mode",
                        {"entity_id": real_cid, "hvac_mode": HVACMode.HEAT},
                        blocking=False,
                    )
                except Exception as ex:
                    _LOGGER.warning("Could not turn on climate %s: %s", real_cid, ex)

    async def async_will_remove_from_hass(self) -> None:
        """Unregister from coordinator on removal."""
        for attr in ("_select_entities", "_selects"):
            reg = getattr(self._coordinator, attr, None)
            if isinstance(reg, dict):
                reg.pop(f"zone_mode_{self._climate_id}", None)


class MultizoneScheduleProfileSelect(RestoreEntity, SelectEntity):
    """Schedule profile selector for multi-profile scheduler."""

    _attr_has_entity_name = True
    _attr_translation_key = "schedule_profile"
    _attr_name = "Schedule Profile"
    _attr_icon = "mdi:calendar-multiselect"

    def __init__(self, coordinator: MultizoneCoordinator, entry_id: str) -> None:
        """Initialize schedule profile select entity."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_schedule_profile"
        coordinator._profile_select = self

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )

    @property
    def options(self) -> list[str]:
        """Return list of available schedule profiles."""
        if hasattr(self._coordinator, "schedule_manager") and hasattr(
            self._coordinator.schedule_manager, "profiles"
        ):
            return list(self._coordinator.schedule_manager.profiles.keys())
        return ["standard", "smart_working", "holiday"]

    @property
    def current_option(self) -> str | None:
        """Return active schedule profile."""
        if hasattr(self._coordinator, "schedule_manager"):
            return self._coordinator.schedule_manager.active_profile
        return "standard"

    async def async_added_to_hass(self) -> None:
        """Register entity when added to HA."""
        await super().async_added_to_hass()
        self._coordinator.register_select("schedule_profile", self)

    async def async_select_option(self, option: str) -> None:
        """Select a schedule profile."""
        if option not in self.options:
            _LOGGER.warning("Invalid schedule profile option: %s", option)
            return
        if hasattr(self._coordinator, "schedule_manager"):
            await self._coordinator.schedule_manager.async_activate_profile(option)
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self) -> None:
        """Unregister from coordinator on removal."""
        if getattr(self._coordinator, "_profile_select", None) is self:
            self._coordinator._profile_select = None
        for attr in ("_select_entities", "_selects"):
            reg = getattr(self._coordinator, attr, None)
            if isinstance(reg, dict):
                reg.pop("schedule_profile", None)

