"""Frost protection safety module."""
from __future__ import annotations

import inspect
import logging
from typing import TYPE_CHECKING

from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
from ..const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    DEFAULT_ANTI_FROST_ENABLED,
    DEFAULT_FROST_PROTECTION_TEMP,
    HVAC_MODE_HEAT,
    HVAC_MODE_OFF,
    KEY_ANTI_FROST_ENABLED,
    KEY_FROST_PROTECTION_TEMP,
    make_zone_entity_id,
    to_celsius,
    from_celsius,
)

SERVICE_SET_TEMPERATURE = "set_temperature"

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)


class FrostManager:
    """Manages anti-frost protection checks and emergency actions."""

    def __init__(self, hass: HomeAssistant, coordinator) -> None:
        """Initialize frost manager."""
        self.hass = hass
        self.coordinator = coordinator
        self._pre_frost_targets: dict[str, float] = {}
        self._pre_frost_modes: dict[str, str] = {}
        self._logged_frost_emergencies: set[str] = set()
        self._sync_pre_frost_targets_from_storage()

    def _sync_pre_frost_targets_from_storage(self) -> None:
        """Synchronize pre-frost targets and modes from coordinator persistent storage."""
        if hasattr(self.coordinator, "get_persistent_data"):
            try:
                stored = self.coordinator.get_persistent_data("pre_frost_targets", {})
                stored_modes = self.coordinator.get_persistent_data("pre_frost_modes", {})
            except AttributeError:
                return
            if isinstance(stored, dict):
                for k, v in stored.items():
                    if k not in self._pre_frost_targets:
                        try:
                            self._pre_frost_targets[k] = float(v)
                        except (ValueError, TypeError):
                            pass
            if isinstance(stored_modes, dict):
                for k, v in stored_modes.items():
                    if k not in self._pre_frost_modes and isinstance(v, str):
                        self._pre_frost_modes[k] = v

    async def _async_persist_pre_frost_targets(self) -> None:
        """Persist pre-frost targets and modes cleanly."""
        data = dict(self._pre_frost_targets)
        modes_data = dict(self._pre_frost_modes)
        if hasattr(self.coordinator, "async_set_persistent_data"):
            res = self.coordinator.async_set_persistent_data("pre_frost_targets", data)
            if inspect.isawaitable(res):
                await res
            res_m = self.coordinator.async_set_persistent_data("pre_frost_modes", modes_data)
            if inspect.isawaitable(res_m):
                await res_m
        if hasattr(self.coordinator, "_settings") and isinstance(self.coordinator._settings, dict):
            self.coordinator._settings["pre_frost_targets"] = data
            self.coordinator._settings["pre_frost_modes"] = modes_data
        if hasattr(self.coordinator, "_persistent_data") and isinstance(self.coordinator._persistent_data, dict):
            self.coordinator._persistent_data["pre_frost_targets"] = data
            self.coordinator._persistent_data["pre_frost_modes"] = modes_data

    def _get_real_entity_id(self, climate_id: str) -> str:
        """Resolve canonical climate_id to live HA entity_id."""
        get_real = getattr(self.coordinator, "get_real_entity_id", None)
        resolved = get_real(climate_id) if callable(get_real) else None
        return resolved if isinstance(resolved, str) and resolved else climate_id

    def is_zone_in_frost_emergency(self, climate_id: str) -> bool:
        """Return True if anti-frost is enabled and zone temperature is below the safety threshold."""
        if not self.coordinator.get_persistent_data(KEY_ANTI_FROST_ENABLED, DEFAULT_ANTI_FROST_ENABLED):
            return False

        # Try virtual thermostat temperature first
        real_id = self._get_real_entity_id(climate_id)
        st = self.hass.states.get(real_id)
        current_temp = None
        is_faulty = (
            self.coordinator.plant_diagnostics.has_critical_sensor_fault(climate_id)
            if hasattr(self.coordinator, "plant_diagnostics")
            else False
        )
        if st and not is_faulty:
            raw_ct = st.attributes.get("current_temperature")
            if raw_ct is not None:
                try:
                    st_unit = st.attributes.get("temperature_unit") or st.attributes.get("unit_of_measurement")
                    current_temp = to_celsius(float(raw_ct), st_unit, self.hass)
                except (ValueError, TypeError):
                    current_temp = None

        # WARN-02: Fallback — average TRV sensor readings if virtual thermostat has no temperature yet
        # (e.g., right after boot before TRVs have reported back)
        if current_temp is None:
            zone = self.coordinator.zone_manager.get_zone(climate_id)
            if zone:
                trv_temps = []
                for trv in (zone.get(CONF_ZONE_CLIMATES) or zone.get("climate_entities") or []):
                    trv_st = self.hass.states.get(trv)
                    if trv_st:
                        t = trv_st.attributes.get("current_temperature")
                        if t is not None:
                            try:
                                trv_unit = trv_st.attributes.get("temperature_unit") or trv_st.attributes.get("unit_of_measurement")
                                trv_temps.append(to_celsius(float(t), trv_unit, self.hass))
                            except (ValueError, TypeError):
                                pass
                if trv_temps:
                    current_temp = sum(trv_temps) / len(trv_temps)
                    _LOGGER.debug(
                        "Frost check for %s: using avg TRV temp %.1f°C (virtual has no reading)",
                        climate_id,
                        current_temp,
                    )

        if current_temp is None:
            return False

        frost_temp = float(
            self.coordinator.get_persistent_data(KEY_FROST_PROTECTION_TEMP, DEFAULT_FROST_PROTECTION_TEMP)
        )
        try:
            return float(current_temp) < frost_temp
        except (ValueError, TypeError):
            return False

    async def async_handle_frost_emergencies(self) -> bool:
        """Evaluate frost emergency across all zones and trigger emergency heating if needed.
        
        Returns True if any zone triggered a frost emergency.
        """
        frost_emergency = False
        self._sync_pre_frost_targets_from_storage()
        if not self.coordinator.get_persistent_data(KEY_ANTI_FROST_ENABLED, DEFAULT_ANTI_FROST_ENABLED):
            self._logged_frost_emergencies.clear()
            if self._pre_frost_targets or self._pre_frost_modes:
                affected = set(self._pre_frost_targets) | set(self._pre_frost_modes)
                any_popped = False
                for cid in affected:
                    restored_target = self._pre_frost_targets.pop(cid, None)
                    restored_mode = self._pre_frost_modes.pop(cid, None)
                    if restored_target is not None or restored_mode is not None:
                        any_popped = True
                    if restored_target is not None:
                        out_restored = round(from_celsius(restored_target, self.hass), 1)
                        await self.hass.services.async_call(
                            CLIMATE_DOMAIN,
                            SERVICE_SET_TEMPERATURE,
                            {ATTR_ENTITY_ID: cid, ATTR_TEMPERATURE: out_restored},
                            blocking=False,
                        )
                    if restored_mode is not None:
                        await self.coordinator._async_set_hvac_mode(cid, restored_mode)
                if any_popped:
                    await self._async_persist_pre_frost_targets()
            return False

        for zone in self.coordinator.zones:
            climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
            if self.is_zone_in_frost_emergency(climate_id):
                frost_emergency = True
                if climate_id not in self._logged_frost_emergencies:
                    _LOGGER.warning(
                        "Anti-Frost emergency triggered for zone %s! Forcing emergency heating.",
                        climate_id,
                    )
                    self._logged_frost_emergencies.add(climate_id)
                # Force zone demand to 100% so boiler PWM activates
                self.coordinator.set_zone_demand(climate_id, 100.0)
                # Force zone to HEAT mode if OFF, preserving original mode
                real_id = self._get_real_entity_id(climate_id)
                st = self.hass.states.get(real_id)
                if st and st.state == HVAC_MODE_OFF:
                    if climate_id not in self._pre_frost_modes:
                        self._pre_frost_modes[climate_id] = str(st.state)
                        await self._async_persist_pre_frost_targets()
                    await self.coordinator._async_set_hvac_mode(climate_id, HVAC_MODE_HEAT)

                # Set target temperature above frost threshold so TRV internal PID opens valve
                frost_target = (
                    float(
                        self.coordinator.get_persistent_data(
                            KEY_FROST_PROTECTION_TEMP, DEFAULT_FROST_PROTECTION_TEMP
                        )
                    )
                    + 3.0
                )
                out_frost_target = round(from_celsius(frost_target, self.hass), 1)
                st = self.hass.states.get(real_id)
                if st:
                    curr_user_target = st.attributes.get(ATTR_TEMPERATURE)
                    if isinstance(curr_user_target, (int, float)) and climate_id not in self._pre_frost_targets:
                        st_unit = st.attributes.get("temperature_unit") or st.attributes.get("unit_of_measurement")
                        try:
                            self._pre_frost_targets[climate_id] = to_celsius(float(curr_user_target), st_unit, self.hass)
                            await self._async_persist_pre_frost_targets()
                        except (ValueError, TypeError):
                            pass
                if not st or st.attributes.get(ATTR_TEMPERATURE) != out_frost_target:
                    await self.hass.services.async_call(
                        CLIMATE_DOMAIN,
                        SERVICE_SET_TEMPERATURE,
                        {ATTR_ENTITY_ID: real_id, ATTR_TEMPERATURE: out_frost_target},
                        blocking=False,
                    )
            else:
                self._logged_frost_emergencies.discard(climate_id)
                restored_target = self._pre_frost_targets.pop(climate_id, None)
                restored_mode = self._pre_frost_modes.pop(climate_id, None)
                if restored_target is not None or restored_mode is not None:
                    await self._async_persist_pre_frost_targets()
                if restored_target is not None:
                    real_id = self._get_real_entity_id(climate_id)
                    out_restored = round(from_celsius(restored_target, self.hass), 1)
                    await self.hass.services.async_call(
                        CLIMATE_DOMAIN,
                        SERVICE_SET_TEMPERATURE,
                        {ATTR_ENTITY_ID: real_id, ATTR_TEMPERATURE: out_restored},
                        blocking=False,
                    )
                if restored_mode is not None:
                    await self.coordinator._async_set_hvac_mode(climate_id, restored_mode)

        return frost_emergency
