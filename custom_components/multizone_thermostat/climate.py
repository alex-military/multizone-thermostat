"""Climate platform for Multizone Thermostat: Hybrid Master Virtual Thermostats."""
from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import time
from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_TEMPERATURE,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant, callback, Event, State
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.restore_state import RestoreEntity

from .const import (
    CONF_ZONES,
    CONF_ZONE_NAME,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_INVERT_SWITCH,
    DEFAULT_ZONE_INVERT_SWITCH,
    CONF_ZONE_VALVES,
    CONF_ZONE_INVERT_VALVE,
    DEFAULT_ZONE_INVERT_VALVE,
    CONF_VALVE_SCALE,
    DEFAULT_VALVE_SCALE,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_TARGET_TEMP,
    CONF_ZONE_TEMP_STEP,
    DEFAULT_ZONE_TEMP_STEP,
    normalize_zone_temp_step,
    CONF_ZONE_CALIBRATIONS,
    CONF_ZONE_TRV_CALIBRATION_MODE,
    CONF_ZONE_TRV_SENSOR_SELECTS,
    TRV_CALIB_MODE_DISABLED,
    DEFAULT_TRV_CALIB_MODE,
    CONF_ZONE_TRV_CONTROL_MODE,
    DEFAULT_TRV_CONTROL_MODE,
    CONF_ZONE_TRV_OPEN_BOOST,
    DEFAULT_TRV_OPEN_BOOST,
    CONF_ZONE_TRV_CLOSE_OFFSET,
    DEFAULT_TRV_CLOSE_OFFSET,
    TRV_CONTROL_MODE_DEMAND_DRIVEN,
    CONF_ZONE_ALLOW_PASSIVE_HEAT,
    CONF_ZONE_SENSOR_TIMEOUT,
    DEFAULT_SENSOR_TIMEOUT_MIN,
    CONF_ZONE_WEIGHT,
    DEFAULT_ZONE_WEIGHT,
    CONF_ZONE_AUTHORITATIVE_SYNC,
    DEFAULT_AUTHORITATIVE_SYNC,
    DOMAIN,
    get_state_temp_unit,
    make_zone_entity_id,
    make_via_device_kwargs,
    to_celsius,
)
from .sync_manager import ZoneSyncManager
from .state_restorer import ZoneStateRestorer

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hybrid Master Virtual Thermostats from a config entry."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]["coordinator"]
    zones = coordinator.zones

    if not zones:
        return

    entities = []
    for zone_data in zones:
        entities.append(
            MultizoneVirtualThermostat(
                hass=hass,
                entry_id=config_entry.entry_id,
                zone_data=zone_data,
            )
        )

    async_add_entities(entities)


class MultizoneVirtualThermostat(RestoreEntity, ClimateEntity):
    """A Hybrid Master Virtual Thermostat that controls sub-slave TRVs and Switches."""

    _attr_has_entity_name = False
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_min_temp = 5.0
    _attr_max_temp = 35.0
    _attr_target_temperature_step = DEFAULT_ZONE_TEMP_STEP

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        zone_data: dict[str, Any],
    ) -> None:
        """Initialize the virtual thermostat."""
        self.hass = hass
        self._name = zone_data[CONF_ZONE_NAME]
        self._attr_name = self._name
        self._temp_sensor = zone_data.get(CONF_ZONE_TEMP_SENSOR)
        self._climates = zone_data.get(CONF_ZONE_CLIMATES, [])
        self._switches = zone_data.get(CONF_ZONE_SWITCHES, [])
        self._invert_switch: bool = bool(
            zone_data.get(CONF_ZONE_INVERT_SWITCH, DEFAULT_ZONE_INVERT_SWITCH)
        )
        self._valves = zone_data.get(CONF_ZONE_VALVES, [])
        self._invert_valve: bool = bool(
            zone_data.get(CONF_ZONE_INVERT_VALVE, DEFAULT_ZONE_INVERT_VALVE)
        )
        self._valve_scale = zone_data.get(CONF_VALVE_SCALE, DEFAULT_VALVE_SCALE)
        self._calibrations = zone_data.get(CONF_ZONE_CALIBRATIONS, {})
        self._trv_calibration_mode: str = zone_data.get(
            CONF_ZONE_TRV_CALIBRATION_MODE, DEFAULT_TRV_CALIB_MODE
        )
        self._trv_sensor_selects: dict[str, str] = (
            zone_data.get(CONF_ZONE_TRV_SENSOR_SELECTS, {}) or {}
        )
        self._trv_control_mode: str = zone_data.get(
            CONF_ZONE_TRV_CONTROL_MODE, DEFAULT_TRV_CONTROL_MODE
        )
        try:
            self._trv_open_boost: float = float(
                zone_data.get(CONF_ZONE_TRV_OPEN_BOOST, DEFAULT_TRV_OPEN_BOOST)
            )
        except (ValueError, TypeError):
            self._trv_open_boost = DEFAULT_TRV_OPEN_BOOST
        try:
            self._trv_close_offset: float = float(
                zone_data.get(CONF_ZONE_TRV_CLOSE_OFFSET, DEFAULT_TRV_CLOSE_OFFSET)
            )
        except (ValueError, TypeError):
            self._trv_close_offset = DEFAULT_TRV_CLOSE_OFFSET
        self._sensor_timeout_min = zone_data.get(CONF_ZONE_SENSOR_TIMEOUT, DEFAULT_SENSOR_TIMEOUT_MIN)
        self._authoritative_sync: bool = bool(
            zone_data.get(CONF_ZONE_AUTHORITATIVE_SYNC, DEFAULT_AUTHORITATIVE_SYNC)
        )
        self._safety_fallback_active = False
        
        self._hvac_mode = HVACMode.OFF
        self._target_temperature = zone_data.get(CONF_ZONE_TARGET_TEMP, 20.0)
        self._target_temp_step: float = normalize_zone_temp_step(
            zone_data.get(CONF_ZONE_TEMP_STEP, DEFAULT_ZONE_TEMP_STEP)
        )
        self._attr_target_temperature_step = self._target_temp_step
        self._current_temperature: float | None = None
        
        self._coordinator = hass.data[DOMAIN][entry_id]["coordinator"]
        self._entry_id = entry_id
        
        vt_entity_id = make_zone_entity_id(self._name)
        safe_name = self._name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        self._attr_unique_id = f"{DOMAIN}_{entry_id}_zone_{safe_name}"
        
        master_dev_id = getattr(self._coordinator, "master_device_id", None)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{entry_id}_zones")},
            name="Heating Zones",
            manufacturer="Multizone Thermostat",
            model="Hybrid Zone Controller",
            **make_via_device_kwargs(entry_id, master_dev_id),
        )

        self._canonical_id = vt_entity_id
        self.entity_id = vt_entity_id
        self._unsub_listeners: list = []

        self._sync_manager = ZoneSyncManager(
            hass=self.hass,
            coordinator=self._coordinator,
            zone_name=self._name,
            entity_id=self.entity_id,
            climates=self._climates,
            switches=self._switches,
            invert_switch=self._invert_switch,
            calibrations=self._calibrations,
            valves=self._valves,
            valve_scale=self._valve_scale,
            invert_valve=self._invert_valve,
            authoritative_sync=self._authoritative_sync,
            calibration_mode=self._trv_calibration_mode,
            trv_sensor_selects=self._trv_sensor_selects,
            trv_control_mode=self._trv_control_mode,
            trv_open_boost=self._trv_open_boost,
            trv_close_offset=self._trv_close_offset,
        )

    @property
    def name(self) -> str:
        return f"Zone {self._name}"

    @property
    def hvac_mode(self) -> HVACMode:
        return self._hvac_mode

    def _is_switch_only_idle(self, demand: float, is_cooling: bool = False) -> bool:
        """Return True when a switch-only zone is closed on trickle/overshoot demand."""
        if not self._switches or self._climates or self._valves:
            return False
        if self._sync_manager.local_pwm_state is True:
            return False
        local_pwm = getattr(self._sync_manager, "_local_pwm", None)
        min_eff_fn = getattr(local_pwm, "min_effective_demand", None)
        if callable(min_eff_fn):
            raw_floor = min_eff_fn()
            if isinstance(raw_floor, (int, float)) and not isinstance(raw_floor, bool):
                if float(raw_floor) > 0.0 and demand < float(raw_floor):
                    return True
        cur = self._current_temperature
        tgt = self.target_temperature
        if (
            isinstance(cur, (int, float))
            and not isinstance(cur, bool)
            and isinstance(tgt, (int, float))
            and not isinstance(tgt, bool)
            and demand < 25.0
        ):
            if is_cooling and cur <= tgt - 0.05:
                return True
            if not is_cooling and cur >= tgt + 0.05:
                return True
        return False

    @property
    def hvac_action(self) -> HVACAction:
        if self._hvac_mode == HVACMode.OFF:
            return HVACAction.OFF

        demand = self._coordinator.get_zone_demand(self.entity_id)
        if demand > 0 and not self._is_switch_only_idle(demand, is_cooling=False):
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def current_temperature(self) -> float | None:
        return self._current_temperature

    @property
    def target_temperature(self) -> float | None:
        if hasattr(self._coordinator, "calendar_manager"):
            override_temp = self._coordinator.calendar_manager.temp_overrides.get(self.entity_id)
            if override_temp is not None and isinstance(override_temp, (int, float)):
                return float(override_temp)
        sched_manager = getattr(self._coordinator, "schedule_manager", None)
        if sched_manager:
            is_enabled = getattr(sched_manager, "scheduler_enabled", False) is True
            has_smart_return = isinstance(getattr(sched_manager, "smart_return", None), dict)
            if is_enabled or has_smart_return:
                sched_temp = sched_manager.get_effective_target(self.entity_id)
                if sched_temp is not None and isinstance(sched_temp, (int, float)):
                    return float(sched_temp)
        return self._target_temperature

    @property
    def target_temperature_step(self) -> float:
        return self._target_temp_step

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        attrs = {
            "temperature_sensor": self._temp_sensor,
            "climates": self._climates,
            "switches": self._switches,
            "valves": self._valves,
            "valve_scale": self._valve_scale,
            "calibrations": self._calibrations,
            "trv_calibration_mode": self._trv_calibration_mode,
            "trv_sensor_selects": self._trv_sensor_selects,
            "trv_control_mode": self._trv_control_mode,
            "trv_open_boost": self._trv_open_boost,
            "trv_close_offset": self._trv_close_offset,
            "trv_demand_valve_open": getattr(self._sync_manager, "demand_valve_open", None),
            "hybrid_zone": True,
            "local_pwm_active": self._sync_manager.local_pwm_state,
            "boiler_entity_id": self._coordinator.boiler_switch,
            "zone_mode": self._coordinator.get_zone_mode(self.entity_id),
            "zone_weight": self._coordinator.demand_aggregator.get_zone_weight(self.entity_id),
            "authoritative_climate_sync": self._authoritative_sync,
            "allow_passive_heat": self._coordinator.zone_manager.is_passive_heat_allowed(self.entity_id),
            "safety_fallback_active": self._safety_fallback_active,
            "sensor_timeout_min": self._sensor_timeout_min,
        }
        if hasattr(self._coordinator, "plant_diagnostics"):
            bat = self._coordinator.plant_diagnostics.get_zone_battery_level(self.entity_id)
            if bat is not None:
                attrs["battery_level"] = bat
        sched_manager = getattr(self._coordinator, "schedule_manager", None)
        if sched_manager and hasattr(sched_manager, "manual_overrides") and isinstance(getattr(sched_manager, "manual_overrides", None), dict):
            manual_ovs = sched_manager.manual_overrides
            attrs["schedule_manual_override"] = self.entity_id in manual_ovs
            attrs["schedule_override_until"] = manual_ovs.get(self.entity_id, {}).get("until")
            smart_info = getattr(sched_manager, "smart_start_info", None)
            if isinstance(smart_info, dict):
                attrs["smart_start_active"] = self.entity_id in smart_info
                attrs["smart_start_detail"] = smart_info.get(self.entity_id)
            if hasattr(sched_manager, "_get_zone_heating_rate"):
                hr = sched_manager._get_zone_heating_rate(self.entity_id)
                if isinstance(hr, (int, float)):
                    attrs["heating_rate"] = hr
        tuner_getter = getattr(self._coordinator, "get_autotuner", None)
        tuner = tuner_getter(self.entity_id) if callable(tuner_getter) else None
        if tuner and isinstance(getattr(tuner, "kp", None), (int, float)):
            attrs["pid_kp"] = round(float(tuner.kp), 2)
            attrs["pid_ki"] = round(float(tuner.ki), 4)
            attrs["pid_kd"] = round(float(tuner.kd), 2)
            learned_kp = getattr(tuner, "_learned_kp", tuner.kp)
            learned_ki = getattr(tuner, "_learned_ki", tuner.ki)
            learned_kd = getattr(tuner, "_learned_kd", tuner.kd)
            if isinstance(learned_kp, (int, float)):
                attrs["learned_kp"] = round(float(learned_kp), 2)
                attrs["learned_ki"] = round(float(learned_ki), 4)
                attrs["learned_kd"] = round(float(learned_kd), 2)
            if isinstance(getattr(tuner, "state", None), str):
                attrs["autotune_state"] = tuner.state
            if isinstance(getattr(tuner, "completed_cycles", None), list):
                attrs["autotune_cycles"] = len(tuner.completed_cycles)
            if isinstance(getattr(tuner, "required_cycles", None), int):
                attrs["autotune_required_cycles"] = tuner.required_cycles
            overrides = getattr(tuner, "manual_overrides", None)
            if isinstance(overrides, dict):
                attrs["pid_manual_overrides"] = sorted(overrides.keys())
            weekly = getattr(tuner, "weekly_candidates", None)
            if isinstance(weekly, list):
                attrs["weekly_candidates_count"] = len(weekly)
            can_restore = getattr(tuner, "can_restore_pre_reset", False)
            attrs["autotune_can_restore"] = bool(can_restore)
            snap = getattr(tuner, "_pre_reset_snapshot", None)
            if isinstance(snap, dict):
                learned = snap.get("learned_pid") or {}
                if learned.get("Kp"):
                    attrs["autotune_backup_pid"] = {
                        "Kp": round(float(learned.get("Kp", 0.0)), 1),
                        "Ki": round(float(learned.get("Ki", 0.0)), 4),
                        "Kd": round(float(learned.get("Kd", 0.0)), 1),
                    }
        unlock_getter = getattr(self._coordinator, "get_pid_manual_unlock", None)
        if callable(unlock_getter):
            unlock_val = unlock_getter(self._name)
            if isinstance(unlock_val, bool):
                attrs["pid_manual_unlock"] = unlock_val
        return attrs

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set HVAC mode."""
        self._hvac_mode = hvac_mode
        if hvac_mode == HVACMode.OFF:
            self._sync_manager._local_pwm_state = False
            self._coordinator.set_zone_demand(self.entity_id, 0.0)
        self.async_write_ha_state()
        await self._trigger_trv_sync()
        await self._sync_manager.async_sync_switches()
        await self._sync_manager.async_sync_proportional_valves(self._hvac_mode)

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set target temperature."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return

        self._target_temperature = temperature
        if (
            hasattr(self._coordinator, "calendar_manager")
            and self.entity_id in self._coordinator.calendar_manager.temp_overrides
        ):
            self._coordinator.calendar_manager.temp_overrides[self.entity_id] = temperature

        sched_manager = getattr(self._coordinator, "schedule_manager", None)
        sched_enabled = bool(sched_manager and getattr(sched_manager, "scheduler_enabled", False) is True)
        if sched_enabled:
            sched_manager.record_manual_override(self.entity_id, temperature)
            if hasattr(self.hass, "async_create_task"):
                self.hass.async_create_task(sched_manager.async_save_to_storage())
        else:
            current_preset = self._coordinator.get_global_preset()
            if current_preset and current_preset != "none":
                self._coordinator.zone_manager.update_preset_temperature(current_preset, self.entity_id, temperature)

        self.async_write_ha_state()
        await self._trigger_trv_sync()

    async def async_added_to_hass(self) -> None:
        """Run when entity about to be added."""
        await super().async_added_to_hass()
        
        self._coordinator.register_climate(
            self.entity_id,
            self.async_write_ha_state,
            self,
            canonical_id=self._canonical_id,
        )

        self._hvac_mode, self._target_temperature = await ZoneStateRestorer.async_restore_state(
            self, self._hvac_mode, self._target_temperature
        )
                
        self._update_current_temp()

        if self._temp_sensor:
            self._unsub_listeners.append(
                async_track_state_change_event(
                    self.hass, [self._temp_sensor], self._on_temp_changed
                )
            )

        if self._climates:
            self._unsub_listeners.append(
                async_track_state_change_event(
                    self.hass, self._climates, self._on_trv_changed_wrapper
                )
            )
            self._sync_manager.init_known_targets()

        if self._switches:
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass, self._async_pwm_tick, timedelta(seconds=10)
                )
            )

        if self._valves:
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass, self._async_valve_tick, timedelta(seconds=10)
                )
            )

        if (
            self._climates
            and self._temp_sensor
            and self._calibrations
            and self._trv_calibration_mode != TRV_CALIB_MODE_DISABLED
        ):
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass, self._async_ext_temp_heartbeat_tick, timedelta(minutes=10)
                )
            )

        if self._climates and self._trv_control_mode == TRV_CONTROL_MODE_DEMAND_DRIVEN:
            self._unsub_listeners.append(
                async_track_time_interval(
                    self.hass, self._async_trv_demand_tick, timedelta(seconds=10)
                )
            )

        await self._trigger_trv_sync()
        if self._valves:
            await self._sync_manager.async_sync_proportional_valves(self._hvac_mode)

    async def async_will_remove_from_hass(self) -> None:
        """Clean up listeners."""
        for unsub in self._unsub_listeners:
            unsub()
        self._unsub_listeners.clear()
        self._coordinator.unregister_climate(self.entity_id)

    def get_trv_health(self) -> dict[str, Any]:
        """Return sanitized TRV health, communication status and latency statistics."""
        return self._sync_manager.get_trv_health()

    @callback
    def _on_temp_changed(self, event: Event) -> None:
        """Handle external temperature sensor changes."""
        new_state: State | None = event.data.get("new_state")
        if new_state is None or new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            # Sensore non valido: valuta subito il fallback sui TRV senza
            # attendere il prossimo aggiornamento periodico.
            self._update_current_temp()
            self.async_write_ha_state()
            if self._safety_fallback_active and self._calibrations and self._climates:
                self.hass.async_create_task(
                    self._sync_manager.async_external_temp_heartbeat(
                        master_current_temp=self._current_temperature,
                        safety_fallback_active=True,
                        has_external_sensor=bool(self._temp_sensor),
                    )
                )
            if (
                self._safety_fallback_active
                and self._climates
                and self._trv_control_mode == TRV_CONTROL_MODE_DEMAND_DRIVEN
            ):
                self.hass.async_create_task(self._trigger_trv_sync())
            return

        try:
            attrs = getattr(new_state, "attributes", None) or {}
            unit = attrs.get("unit_of_measurement") if hasattr(attrs, "get") else None
            self._current_temperature = to_celsius(float(new_state.state), unit, self.hass)
            if self._safety_fallback_active:
                _LOGGER.info("Zone %s: External temp sensor recovered. Exiting safety fallback.", self._name)
                self._safety_fallback_active = False
            self.async_write_ha_state()
            self.hass.async_create_task(self._trigger_trv_sync())
        except ValueError:
            _LOGGER.error("Unable to parse temperature: %s", new_state.state)

    def check_sensor_staleness(self) -> bool:
        """Re-evaluate current temperature for sensor timeout or recovery."""
        if not self._temp_sensor:
            return False
        prev_temp = self._current_temperature
        prev_fallback = self._safety_fallback_active
        self._update_current_temp()
        if self._current_temperature != prev_temp or self._safety_fallback_active != prev_fallback:
            self.async_write_ha_state()
            return True
        return False

    def _update_current_temp(self) -> None:
        """Fetch current temperature, falling back to internal TRV readings if sensor is offline/timed out."""
        ext_temp_valid = False
        if self._temp_sensor:
            state = self.hass.states.get(self._temp_sensor)
            if state and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                try:
                    now = time.time()
                    reported = state.last_reported if hasattr(state, "last_reported") else getattr(state, "last_updated", None)
                    ts = reported.timestamp() if (reported and hasattr(reported, "timestamp")) else None
                    elapsed = (now - ts) if isinstance(ts, (int, float)) else 0.0
                    
                    if self._sensor_timeout_min == 0 or elapsed <= (self._sensor_timeout_min * 60):
                        attrs = getattr(state, "attributes", None) or {}
                        unit = attrs.get("unit_of_measurement") if hasattr(attrs, "get") else None
                        self._current_temperature = to_celsius(float(state.state), unit, self.hass)
                        ext_temp_valid = True
                        if self._safety_fallback_active:
                            _LOGGER.info("Zone %s: External temp sensor recovered. Exiting safety fallback.", self._name)
                            self._safety_fallback_active = False
                    else:
                        _LOGGER.warning("Zone %s: Sensor timeout reached (%d min). Falling back to TRVs.", self._name, int(elapsed / 60))
                except (ValueError, TypeError):
                    pass

        if not ext_temp_valid:
            temps = []
            for trv in self._climates:
                st = self.hass.states.get(trv)
                if st and st.attributes.get("current_temperature") is not None:
                    try:
                        temps.append(
                            to_celsius(
                                float(st.attributes["current_temperature"]),
                                get_state_temp_unit(st),
                                self.hass,
                            )
                        )
                    except (ValueError, TypeError):
                        pass
            if temps:
                self._current_temperature = sum(temps) / len(temps)
                if self._temp_sensor and not self._safety_fallback_active:
                    self._safety_fallback_active = True
                    _LOGGER.warning("Zone %s: Safety fallback active, using onboard TRV average: %.1f°C", self._name, self._current_temperature)
            else:
                self._current_temperature = None

    @callback
    def _on_trv_changed_wrapper(self, event: Event) -> None:
        """Wrapper for TRV changes."""
        if not self._temp_sensor or self._safety_fallback_active:
            new_state: State | None = event.data.get("new_state")
            old_state: State | None = event.data.get("old_state")
            if new_state:
                new_current = new_state.attributes.get("current_temperature")
                old_current = old_state.attributes.get("current_temperature") if old_state else None
                if new_current is not None and new_current != old_current:
                    self._update_current_temp()
                    self.async_write_ha_state()

        self.hass.async_create_task(self._async_on_trv_changed(event))

    async def _async_on_trv_changed(self, event: Event) -> None:
        """Handle TRV knob changes delegating to SyncManager."""
        ctx = getattr(self, "_context", None)
        ctx_id = ctx.id if ctx else None
        new_mode, delta_temp = await self._sync_manager.process_trv_change(
            event=event,
            master_context_id=ctx_id,
            master_hvac_mode=self._hvac_mode,
            master_min_temp=self._attr_min_temp,
            master_max_temp=self._attr_max_temp
        )

        needs_sync = False
        if new_mode is not None:
            self._hvac_mode = new_mode
            if new_mode == HVACMode.OFF:
                self._sync_manager._local_pwm_state = False
                self._coordinator.set_zone_demand(self.entity_id, 0.0)
                await self._sync_manager.async_sync_switches()
                await self._sync_manager.async_sync_proportional_valves(self._hvac_mode)
            needs_sync = True
            
        if delta_temp is not None and self._target_temperature is not None and self._hvac_mode != HVACMode.OFF:
            sched_manager = getattr(self._coordinator, "schedule_manager", None)
            sched_enabled = bool(sched_manager and getattr(sched_manager, "scheduler_enabled", False) is True)
            if sched_enabled:
                base_temp = self.target_temperature if self.target_temperature is not None else self._target_temperature
                new_temp = max(self._attr_min_temp, min(self._attr_max_temp, base_temp + delta_temp))
                self._target_temperature = new_temp
                if (
                    hasattr(self._coordinator, "calendar_manager")
                    and self.entity_id in self._coordinator.calendar_manager.temp_overrides
                ):
                    self._coordinator.calendar_manager.temp_overrides[self.entity_id] = self._target_temperature
                sched_manager.record_manual_override(self.entity_id, new_temp)
                if hasattr(self.hass, "async_create_task"):
                    self.hass.async_create_task(sched_manager.async_save_to_storage())
            else:
                self._target_temperature = max(self._attr_min_temp, min(self._attr_max_temp, self._target_temperature + delta_temp))
                if (
                    hasattr(self._coordinator, "calendar_manager")
                    and self.entity_id in self._coordinator.calendar_manager.temp_overrides
                ):
                    self._coordinator.calendar_manager.temp_overrides[self.entity_id] = self._target_temperature
                current_preset = self._coordinator.get_global_preset()
                if current_preset and current_preset != "none":
                    self._coordinator.zone_manager.update_preset_temperature(
                        current_preset, self.entity_id, self._target_temperature
                    )
            needs_sync = True
            
        if needs_sync:
            self.async_write_ha_state()
            await self._trigger_trv_sync()
        elif (
            self._hvac_mode == HVACMode.HEAT
            and self._temp_sensor
            and not self._safety_fallback_active
            and self._current_temperature is not None
            and self._calibrations
            and self._trv_calibration_mode != TRV_CALIB_MODE_DISABLED
        ):
            trv_eid = event.data.get("entity_id")
            new_state = event.data.get("new_state")
            old_state = event.data.get("old_state")
            if trv_eid and trv_eid in self._calibrations and new_state is not None:
                new_curr = new_state.attributes.get("current_temperature")
                old_curr = old_state.attributes.get("current_temperature") if old_state else None
                if new_curr is not None and new_curr != old_curr:
                    await self._sync_manager.async_sync_trv_offset_on_drift(
                        trv=trv_eid,
                        master_current_temp=self._current_temperature,
                        safety_fallback_active=self._safety_fallback_active,
                        has_external_sensor=bool(self._temp_sensor),
                    )

    async def _trigger_trv_sync(self) -> None:
        """Helper to invoke SyncManager's TRV sync."""
        zone_demand = (
            self._coordinator.get_zone_demand(self.entity_id)
            if hasattr(self._coordinator, "get_zone_demand")
            else None
        )
        await self._sync_manager.async_sync_trvs(
            master_hvac_mode=self._hvac_mode,
            master_target_temp=self.target_temperature,
            master_current_temp=self._current_temperature,
            safety_fallback_active=self._safety_fallback_active,
            has_external_sensor=bool(self._temp_sensor),
            zone_demand=zone_demand,
        )

    async def _async_pwm_tick(self, now: Any) -> None:
        """Evaluate local PWM for switches."""
        if await self._sync_manager.async_pwm_tick(
            self._hvac_mode,
            current_temp=self._current_temperature,
            target_temp=self.target_temperature,
        ):
            self.async_write_ha_state()

    async def _async_valve_tick(self, now: Any) -> None:
        """Evaluate and synchronize proportional valves."""
        await self._sync_manager.async_sync_proportional_valves(self._hvac_mode)

    async def _async_ext_temp_heartbeat_tick(self, now: Any) -> None:
        """Periodically refresh external temperature feed and fallback source on TRVs."""
        self.check_sensor_staleness()
        await self._sync_manager.async_external_temp_heartbeat(
            master_current_temp=self._current_temperature,
            safety_fallback_active=self._safety_fallback_active,
            has_external_sensor=bool(self._temp_sensor),
        )

    async def _async_trv_demand_tick(self, now: Any) -> None:
        """Periodically re-evaluate demand-driven TRV open/close targets."""
        self.check_sensor_staleness()
        zone_demand = (
            self._coordinator.get_zone_demand(self.entity_id)
            if hasattr(self._coordinator, "get_zone_demand")
            else None
        )
        await self._sync_manager.async_demand_driven_tick(
            master_hvac_mode=self._hvac_mode,
            master_target_temp=self.target_temperature,
            master_current_temp=self._current_temperature,
            safety_fallback_active=self._safety_fallback_active,
            has_external_sensor=bool(self._temp_sensor),
            zone_demand=zone_demand,
        )

