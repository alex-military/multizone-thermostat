"""Binary sensor platform for Multizone Thermostat: plant & zone anomaly detection."""
from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    DOMAIN,
    CONF_ZONES,
    CONF_ZONE_NAME,
    make_circulator_device_info,
    make_hydraulic_slug,
    make_mixer_device_info,
    make_zone_entity_id,
    make_via_device_kwargs,
    make_zone_device_info,
)
from .boiler.circulator_controller import CirculatorManager
from .boiler.mixing_valve_controller import MixingValveManager

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors for Multizone Thermostat."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]
    zones = coordinator.zones

    entities: list[BinarySensorEntity] = []

    # 1. Global Plant Anomaly Binary Sensor
    entities.append(MultizonePlantAnomalyBinarySensor(coordinator, config_entry.entry_id))

    # 2. Per-Zone Anomaly Binary Sensors
    for zone in zones:
        climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
        name = zone.get(CONF_ZONE_NAME, climate_id.split(".")[-1].replace("_", " ").title())
        entities.append(MultizoneZoneAnomalyBinarySensor(coordinator, config_entry.entry_id, name, climate_id))

    # 3. Phase 12 — External Circulator & Mixing Valve Anomaly Binary Sensors
    circ_mgr = getattr(coordinator, "circulator_manager", None)
    if isinstance(circ_mgr, CirculatorManager) and circ_mgr.has_circulators:
        for cid, cfg in circ_mgr.configs.items():
            entities.append(
                MultizoneCirculatorAnomalyBinarySensor(
                    coordinator, config_entry.entry_id, cid, cfg.name
                )
            )

    mixer_mgr = getattr(coordinator, "mixing_valve_manager", None)
    if isinstance(mixer_mgr, MixingValveManager) and mixer_mgr.has_mixing_valves:
        for mid, cfg in mixer_mgr.configs.items():
            entities.append(
                MultizoneMixerAnomalyBinarySensor(
                    coordinator, config_entry.entry_id, mid, cfg.name
                )
            )

    async_add_entities(entities)


class MultizonePlantAnomalyBinarySensor(BinarySensorEntity):
    """Binary sensor that turns ON if any plant-wide or zone anomaly is detected."""

    _attr_has_entity_name = True
    _attr_translation_key = "plant_anomaly"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:alert-circle-outline"

    def __init__(self, coordinator: Any, entry_id: str) -> None:
        """Initialize the plant anomaly sensor."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_plant_anomaly"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="Master Control",
            manufacturer="Custom Integration",
            model="Master Control",
        )
        self._notified_active: bool = False

    @property
    def is_on(self) -> bool:
        """Return True if any anomaly is present in the plant."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return False
        summary = engine.get_plant_health_summary()
        return summary["status"] != "optimal"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return details of all active anomalies."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return {}
        summary = engine.get_plant_health_summary()
        return {
            "health_status": summary["status"],
            "anomalies_count": summary["anomalies_count"],
            "anomalies": summary["anomalies"],
            "cycles_per_hour": summary["cycles_per_hour"],
            "daily_runtime_hours": summary["daily_runtime_hours"],
        }

    async def async_added_to_hass(self) -> None:
        """Periodically refresh anomaly evaluations and manage notifications."""
        await super().async_added_to_hass()

        async def _async_tick(_):
            self.async_write_ha_state()
            engine = getattr(self._coordinator, "plant_diagnostics", None)
            if not engine:
                return
            summary = engine.get_plant_health_summary()
            anomalies = summary.get("anomalies", [])
            notif_id = f"multizone_thermostat_plant_anomaly_{self._entry_id}"
            if anomalies and not self._notified_active:
                bullet_lines = "\n".join([f"- **{a['zone']}**: {a['description']}" for a in anomalies])
                try:
                    await self.hass.services.async_call(
                        "persistent_notification",
                        "create",
                        {
                            "notification_id": notif_id,
                            "title": "Multizone Thermostat — Plant Notification",
                            "message": f"Warning: anomalies detected in heating plant:\n\n{bullet_lines}\n\nCheck Diagnostics dashboard for details.",
                        },
                    )
                    self._notified_active = True
                except Exception as err:
                    _LOGGER.debug("Failed to create plant anomaly notification %s: %s", notif_id, err)
            elif not anomalies and self._notified_active:
                try:
                    await self.hass.services.async_call(
                        "persistent_notification",
                        "dismiss",
                        {
                            "notification_id": notif_id,
                        },
                    )
                    self._notified_active = False
                except Exception as err:
                    _LOGGER.debug("Failed to dismiss plant anomaly notification %s: %s", notif_id, err)

        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                _async_tick,
                timedelta(seconds=60),
            )
        )


class MultizoneZoneAnomalyBinarySensor(BinarySensorEntity):
    """Binary sensor that turns ON if an anomaly is detected in this specific zone."""

    _attr_has_entity_name = True
    _attr_translation_key = "zone_anomaly"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:radiator-alert"

    def __init__(self, coordinator: Any, entry_id: str, name: str, climate_id: str) -> None:
        """Initialize the zone anomaly sensor."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._name = name
        self._climate_id = climate_id
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_anomaly_{climate_id}"
        master_dev_id = getattr(coordinator, "master_device_id", None)
        self._attr_device_info = make_zone_device_info(entry_id, self._name, master_dev_id)

    @property
    def is_on(self) -> bool:
        """Return True if an anomaly is detected in this zone."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return False
        anomaly_type, _ = engine.evaluate_zone_anomalies(self._climate_id)
        return anomaly_type != "none"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return anomaly type and description."""
        engine = getattr(self._coordinator, "plant_diagnostics", None)
        if not engine:
            return {}
        anomaly_type, details = engine.evaluate_zone_anomalies(self._climate_id)
        return {
            "anomaly_type": anomaly_type,
            "details": details,
        }

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Periodically refresh anomaly evaluations."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass,
                self._update_state,
                timedelta(seconds=60),
            )
        )


class MultizoneCirculatorAnomalyBinarySensor(BinarySensorEntity):
    """Binary sensor that turns ON when an external circulator reports a fault or ΔT anomaly."""

    _attr_has_entity_name = True
    _attr_translation_key = "circulator_anomaly"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:pump-off"

    def __init__(self, coordinator: Any, entry_id: str, circulator_id: str, circulator_name: str) -> None:
        """Initialize the circulator anomaly binary sensor."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._circulator_id = circulator_id
        self._circulator_name = circulator_name
        safe_cid = make_hydraulic_slug(circulator_id)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_circulator_anomaly_{safe_cid}"
        self._attr_device_info = make_circulator_device_info(
            entry_id, circulator_name, circulator_id, getattr(coordinator, "master_device_id", None)
        )

    @property
    def is_on(self) -> bool:
        """Return True if the circulator has an active fault or ΔT anomaly."""
        circ_mgr = getattr(self._coordinator, "circulator_manager", None)
        st = circ_mgr.get_state(self._circulator_id) if isinstance(circ_mgr, CirculatorManager) else None
        return st is not None and (st.fault != "none" or st.delta_t_anomaly != "none")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return circulator diagnostics and metadata."""
        circ_mgr = getattr(self._coordinator, "circulator_manager", None)
        if not isinstance(circ_mgr, CirculatorManager):
            return {"circulator_id": self._circulator_id}
        st = circ_mgr.get_state(self._circulator_id)
        cfg = circ_mgr.configs.get(self._circulator_id)
        attrs = st.to_dict() if st is not None else {}
        attrs["circulator_id"] = self._circulator_id
        if cfg is not None:
            attrs["pump_type"] = cfg.pump_type
            attrs["target_entity"] = cfg.entity_id
        return attrs

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Periodically refresh circulator anomaly state."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update_state, timedelta(seconds=30))
        )


class MultizoneMixerAnomalyBinarySensor(BinarySensorEntity):
    """Binary sensor that turns ON when a mixing valve enters a safety warning, trip or fault state."""

    _attr_has_entity_name = True
    _attr_translation_key = "mixer_anomaly"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:valve-closed"

    def __init__(self, coordinator: Any, entry_id: str, mixer_id: str, mixer_name: str) -> None:
        """Initialize the mixing valve anomaly binary sensor."""
        self._coordinator = coordinator
        self._entry_id = entry_id
        self._mixer_id = mixer_id
        self._mixer_name = mixer_name
        safe_mid = make_hydraulic_slug(mixer_id)
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_mixer_anomaly_{safe_mid}"
        self._attr_device_info = make_mixer_device_info(
            entry_id, mixer_name, mixer_id, getattr(coordinator, "master_device_id", None)
        )

    @property
    def is_on(self) -> bool:
        """Return True if the mixing valve has an active safety anomaly."""
        mixer_mgr = getattr(self._coordinator, "mixing_valve_manager", None)
        st = mixer_mgr.get_state(self._mixer_id) if isinstance(mixer_mgr, MixingValveManager) else None
        return bool(st is not None and st.is_anomaly)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return mixing valve safety state and metadata."""
        mixer_mgr = getattr(self._coordinator, "mixing_valve_manager", None)
        if not isinstance(mixer_mgr, MixingValveManager):
            return {"mixer_id": self._mixer_id}
        st = mixer_mgr.get_state(self._mixer_id)
        cfg = mixer_mgr.configs.get(self._mixer_id)
        attrs = st.to_dict() if st is not None else {}
        attrs["mixer_id"] = self._mixer_id
        if cfg is not None:
            attrs["mixer_type"] = cfg.mixer_type
        return attrs

    @callback
    def _update_state(self, _) -> None:
        self.async_write_ha_state()

    async def async_added_to_hass(self) -> None:
        """Periodically refresh mixing valve anomaly state."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._update_state, timedelta(seconds=30))
        )



