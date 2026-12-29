"""Button platform for Multizone Thermostat: per-zone autotuner reset."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_ZONE_NAME,
    DOMAIN,
    is_diagnostic_zone,
    make_hydraulic_slug,
    make_mixer_device_info,
    make_zone_device_info,
    make_zone_entity_id,
)
from .boiler.mixing_valve_controller import MixingValveManager

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up button entities from a config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]

    entities: list[ButtonEntity] = []
    for zone in coordinator.zones:
        if is_diagnostic_zone(zone):
            continue
        zone_name = zone.get(CONF_ZONE_NAME)
        if not zone_name:
            continue
        zone_device_info = make_zone_device_info(
            config_entry.entry_id,
            zone_name,
            getattr(coordinator, "master_device_id", None),
        )
        entities.append(
            MultizoneResetAutotuneButton(
                coordinator,
                config_entry.entry_id,
                zone_name,
                zone_device_info,
            )
        )

    # Phase 12 — Mixing Valve Safety Reset Buttons
    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    if isinstance(mixer_mgr, MixingValveManager) and mixer_mgr.has_mixing_valves:
        for mid, cfg in mixer_mgr.configs.items():
            entities.append(
                MultizoneMixerResetSafetyButton(
                    coordinator,
                    config_entry.entry_id,
                    mid,
                    cfg.name,
                )
            )

    async_add_entities(entities)


class MultizoneResetAutotuneButton(ButtonEntity):
    """Master Control button to reset a zone's Smart PID autotuner."""

    _attr_has_entity_name = True
    _attr_translation_key = "reset_autotuner"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:restart-alert"

    def __init__(
        self,
        coordinator: Any,
        entry_id: str,
        zone_name: str,
        device_info: DeviceInfo | None = None,
    ) -> None:
        """Initialize the reset autotuner button."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._zone_name = zone_name
        self._climate_id = make_zone_entity_id(zone_name)

        safe_name = zone_name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_reset_autotune_{safe_name}"
        if device_info is None:
            master_dev_id = getattr(coordinator, "master_device_id", None)
            device_info = make_zone_device_info(entry_id, zone_name, master_dev_id)
        self._attr_device_info = device_info

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes for reset autotune button."""
        return {
            "target_climate_entity": self._climate_id,
            "multizone_type": "reset_autotune",
            "zone_name": self._zone_name,
        }

    async def async_press(self) -> None:
        """Reset autotuner cycles and learned gains for this zone."""
        zc = getattr(self._coordinator, "zone_controller", None)
        if zc is not None:
            await zc.async_reset_zone_autotuner(self._climate_id)
        if hasattr(self._coordinator, "async_set_pid_manual_unlock"):
            await self._coordinator.async_set_pid_manual_unlock(self._zone_name, False)
        if hasattr(self._coordinator, "async_notify_pid_entities"):
            self._coordinator.async_notify_pid_entities()
        _LOGGER.info("Reset Autotuner button pressed for zone %s (%s)", self._zone_name, self._climate_id)


class MultizoneMixerResetSafetyButton(ButtonEntity):
    """Button to manually reset a mixing valve safety lockout or trip state."""

    _attr_has_entity_name = True
    _attr_translation_key = "mixer_reset_safety"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:shield-refresh"

    def __init__(
        self,
        coordinator: Any,
        entry_id: str,
        mixer_id: str,
        mixer_name: str,
    ) -> None:
        """Initialize the mixing valve safety reset button."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._mixer_id = mixer_id
        self._mixer_name = mixer_name
        safe_mid = make_hydraulic_slug(mixer_id)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_mixer_reset_safety_{safe_mid}"
        self._attr_device_info = make_mixer_device_info(
            entry_id, mixer_name, mixer_id, getattr(coordinator, "master_device_id", None)
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return metadata for the mixing valve safety reset button."""
        return {
            "mixer_id": self._mixer_id,
            "mixer_name": self._mixer_name,
            "multizone_type": "mixer_reset_safety",
        }

    async def async_press(self) -> None:
        """Reset mixing valve safety lockout and trip counter."""
        mixer_mgr = getattr(self._coordinator, "mixing_valve_manager", None)
        if isinstance(mixer_mgr, MixingValveManager):
            mixer_mgr.reset_safety_lockout(self._mixer_id)
            _LOGGER.info("Safety lockout reset button pressed for mixer %s (%s)", self._mixer_name, self._mixer_id)
