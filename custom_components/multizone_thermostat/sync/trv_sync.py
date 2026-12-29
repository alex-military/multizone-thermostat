"""TRV target synchronization, demand-driven valve control, and knob feedback mixin."""
from __future__ import annotations

import logging
import math
import time
from typing import Any

import homeassistant.util.dt as dt_util
from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_TEMPERATURE, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, State

from ..const import (
    TRV_CALIB_MODE_DISABLED,
    TRV_CALIB_MODE_EXTERNAL,
    TRV_CONTROL_MODE_DEMAND_DRIVEN,
    TRV_CONTROL_MODE_STANDARD,
    from_celsius,
    get_state_temp_unit,
    to_celsius,
)

_LOGGER = logging.getLogger(__name__)


class TrvSyncMixin:
    """Handles virtual-to-TRV synchronization and physical TRV event feedback."""

    @property
    def demand_valve_open(self) -> bool | None:
        """Return the current demand-driven virtual valve open state, if active."""
        return self._demand_valve_open

    def _read_zone_demand_and_master(
        self, explicit_demand: float | None = None
    ) -> tuple[float, bool, bool]:
        """Safely read zone demand (0-100), master active flag, and bypass status."""
        demand_val = 0.0
        raw_demand = explicit_demand
        if raw_demand is None and hasattr(self._coordinator, "get_zone_demand"):
            raw_demand = self._coordinator.get_zone_demand(self._entity_id)
        if (
            isinstance(raw_demand, (int, float))
            and not isinstance(raw_demand, bool)
            and math.isfinite(float(raw_demand))
        ):
            demand_val = max(0.0, min(100.0, float(raw_demand)))

        master_on = True
        if hasattr(self._coordinator, "get_master_state"):
            raw_master = self._coordinator.get_master_state()
            if isinstance(raw_master, bool):
                master_on = raw_master

        is_bypassed = False
        if hasattr(self._coordinator, "get_zone_mode"):
            raw_mode = self._coordinator.get_zone_mode(self._entity_id)
            if isinstance(raw_mode, str) and raw_mode == "bypass":
                is_bypassed = True

        return demand_val, master_on, is_bypassed

    def _evaluate_demand_valve_state(
        self,
        demand: float,
        master_on: bool,
        is_bypassed: bool,
        target_hvac_mode: HVACMode,
    ) -> bool:
        """Evaluate demand-driven open/close state with hysteresis and debounce."""
        now_mono = time.monotonic()
        if self._is_safety_open_override() and target_hvac_mode not in (HVACMode.COOL, "cool"):
            self._demand_valve_open = True
            self._last_demand_switch_mono = now_mono
            return True
        if target_hvac_mode == HVACMode.OFF or not master_on or is_bypassed:
            self._demand_valve_open = False
            self._last_demand_switch_mono = None
            return False

        if demand >= self._trv_demand_open_threshold:
            desired = True
        elif demand <= 0.0:
            desired = False
        else:
            desired = bool(self._demand_valve_open)

        if self._demand_valve_open is None:
            self._demand_valve_open = desired
            if desired:
                self._last_demand_switch_mono = now_mono
            return desired

        if desired != self._demand_valve_open:
            last_ts = self._last_demand_switch_mono
            if last_ts is None or (now_mono - last_ts) >= self._trv_demand_debounce_s:
                self._demand_valve_open = desired
                self._last_demand_switch_mono = now_mono

        return self._demand_valve_open

    async def async_demand_driven_tick(
        self,
        master_hvac_mode: HVACMode,
        master_target_temp: float | None,
        master_current_temp: float | None,
        safety_fallback_active: bool,
        has_external_sensor: bool,
        zone_demand: float | None = None,
    ) -> None:
        """Periodic 10s check to re-evaluate demand-driven TRV valve targets."""
        if self._trv_control_mode != TRV_CONTROL_MODE_DEMAND_DRIVEN or not self._climates:
            return
        await self.async_sync_trvs(
            master_hvac_mode=master_hvac_mode,
            master_target_temp=master_target_temp,
            master_current_temp=master_current_temp,
            safety_fallback_active=safety_fallback_active,
            has_external_sensor=has_external_sensor,
            zone_demand=zone_demand,
        )

    async def async_sync_trvs(
        self,
        master_hvac_mode: HVACMode,
        master_target_temp: float | None,
        master_current_temp: float | None,
        safety_fallback_active: bool,
        has_external_sensor: bool,
        zone_demand: float | None = None,
    ) -> None:
        """Sync target temperature and mode to all sub-slave TRVs."""
        if not self._climates:
            return

        async with self._sync_lock:
            coord_master_mode = getattr(getattr(self, "_coordinator", None), "master_hvac_mode", None)
            if (
                master_hvac_mode in (HVACMode.OFF, HVACMode.COOL, "off", "cool")
                or (
                    coord_master_mode in (HVACMode.COOL, "cool")
                    and not self._is_safety_open_override()
                )
            ):
                target_hvac_mode = HVACMode.OFF
            else:
                target_hvac_mode = HVACMode.HEAT

            effective_demand_driven = (
                self._trv_control_mode == TRV_CONTROL_MODE_DEMAND_DRIVEN
                and not safety_fallback_active
                and target_hvac_mode == HVACMode.HEAT
                and master_current_temp is not None
            )
            demand_valve_open = False
            if self._trv_control_mode == TRV_CONTROL_MODE_DEMAND_DRIVEN:
                if safety_fallback_active:
                    self._demand_valve_open = None
                    self._last_demand_switch_mono = None
                else:
                    demand_val, master_on, is_bypassed = self._read_zone_demand_and_master(zone_demand)
                    demand_valve_open = self._evaluate_demand_valve_state(
                        demand_val, master_on, is_bypassed, target_hvac_mode
                    )

            for trv in self._climates:
                try:
                    st = self.hass.states.get(trv)
                    if not st or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                        continue

                    mode_changed = (st.state != target_hvac_mode)
                    # Sync HVAC Mode if supported by the TRV
                    if mode_changed:
                        supported_modes = st.attributes.get("hvac_modes")
                        if not supported_modes or target_hvac_mode in supported_modes:
                            await self.hass.services.async_call(
                                "climate",
                                "set_hvac_mode",
                                {"entity_id": trv, "hvac_mode": target_hvac_mode},
                                blocking=True,
                                context=self._internal_context,
                            )

                    if self._calibration_mode == TRV_CALIB_MODE_DISABLED:
                        calib_entity = None
                        calib_state = None
                        resolved_calib_mode = TRV_CALIB_MODE_DISABLED
                        self.trv_health.setdefault(trv, {})["ext_temp_feed_mode"] = TRV_CALIB_MODE_DISABLED
                    else:
                        calib_entity = self._calibrations.get(trv)
                        calib_state = self.hass.states.get(calib_entity) if calib_entity else None
                        resolved_calib_mode = (
                            self.resolve_calibration_mode(calib_entity, calib_state)
                            if calib_entity
                            else None
                        )
                    if (
                        has_external_sensor
                        and calib_entity
                        and resolved_calib_mode == TRV_CALIB_MODE_EXTERNAL
                    ):
                        if safety_fallback_active:
                            self._last_ext_temp_push.pop(trv, None)
                            await self._async_set_trv_sensor_source(trv, use_remote=False)
                        elif master_current_temp is not None:
                            await self._async_push_external_temp(
                                trv, calib_entity, float(master_current_temp)
                            )

                    # When syncing OFF, update last_known so delta is correct on resume
                    if target_hvac_mode == HVACMode.OFF:
                        device_target = st.attributes.get(ATTR_TEMPERATURE)
                        if device_target is not None:
                            try:
                                dt_val = to_celsius(float(device_target), get_state_temp_unit(st), self.hass)
                                if dt_val > 7.0 and not self._authoritative_sync:
                                    self._last_known_trv_targets[trv] = dt_val
                            except (ValueError, TypeError):
                                pass
                        continue

                    # Sync Target Temp & Calibration
                    if master_target_temp is not None:
                        trv_target = float(master_target_temp)
                        trv_curr_f = self._parse_trv_current_temp_c(st)

                        if has_external_sensor and not safety_fallback_active and master_current_temp is not None and trv_curr_f is not None:
                            try:
                                master_curr_f = float(master_current_temp)
                            except (ValueError, TypeError):
                                master_curr_f = None

                            if master_curr_f is not None:
                                if calib_entity:
                                    if resolved_calib_mode == TRV_CALIB_MODE_EXTERNAL:
                                        pass  # Already handled via absolute external temperature push
                                    else:
                                        await self._async_sync_trv_offset(
                                            trv,
                                            calib_entity,
                                            calib_state,
                                            master_curr_f,
                                            trv_curr_f,
                                        )
                                elif self._calibration_mode != TRV_CALIB_MODE_DISABLED and not effective_demand_driven:
                                    temp_offset = max(-3.0, min(3.0, trv_curr_f - master_curr_f))
                                    trv_target = master_target_temp + temp_offset
                                    trv_target = max(5.0, min(35.0, trv_target))

                        idle_closed_limit_c: float | None = None
                        if effective_demand_driven and master_current_temp is not None:
                            room_c = float(master_current_temp)
                            sensor_comp = 0.0
                            if not calib_entity and has_external_sensor and trv_curr_f is not None:
                                sensor_comp = max(-3.0, min(3.0, trv_curr_f - room_c))
                            eff_room = room_c + sensor_comp
                            eff_target = float(master_target_temp) + sensor_comp
                            if demand_valve_open:
                                if self._is_safety_open_override():
                                    trv_target = eff_room + self._trv_open_boost
                                else:
                                    trv_target = min(
                                        eff_room + self._trv_open_boost,
                                        eff_target + self._trv_open_boost,
                                    )
                            else:
                                idle_closed_limit_c = max(5.0, min(35.0, eff_room - self._trv_close_offset))
                                trv_target = min(
                                    eff_target,
                                    eff_room - self._trv_close_offset,
                                )
                            trv_target = max(5.0, min(35.0, trv_target))
                        
                        out_target = from_celsius(trv_target, self.hass)
                        step = st.attributes.get("target_temp_step")
                        try:
                            step_val = float(step) if step is not None else 0.5
                        except (ValueError, TypeError):
                            step_val = 0.5
                        if step_val > 0:
                            out_target = round(out_target / step_val) * step_val

                        trv_min = st.attributes.get("min_temp")
                        trv_max = st.attributes.get("max_temp")
                        try:
                            min_val = float(trv_min) if trv_min is not None else from_celsius(5.0, self.hass)
                        except (ValueError, TypeError):
                            min_val = from_celsius(5.0, self.hass)
                        try:
                            max_val = float(trv_max) if trv_max is not None else from_celsius(35.0, self.hass)
                        except (ValueError, TypeError):
                            max_val = from_celsius(35.0, self.hass)
                        out_target = round(max(min_val, min(max_val, out_target)), 2)
                        sent_c = round(to_celsius(out_target, None, self.hass), 2)

                        idle_closed_limit: float | None = None
                        if idle_closed_limit_c is not None:
                            idle_closed_limit = from_celsius(idle_closed_limit_c, self.hass)
                            if step_val > 0:
                                idle_closed_limit = round(idle_closed_limit / step_val) * step_val
                            idle_closed_limit = round(max(min_val, min(max_val, idle_closed_limit)), 2)

                        current_device_target = st.attributes.get(ATTR_TEMPERATURE)
                        try:
                            curr_dev_target_f = float(current_device_target) if current_device_target is not None else None
                        except (ValueError, TypeError):
                            curr_dev_target_f = None

                        health = self.trv_health.setdefault(trv, {})
                        if self._trv_control_mode == TRV_CONTROL_MODE_DEMAND_DRIVEN:
                            health["trv_control_mode"] = (
                                TRV_CONTROL_MODE_DEMAND_DRIVEN
                                if effective_demand_driven
                                else f"{TRV_CONTROL_MODE_STANDARD}_fallback"
                            )
                            health["demand_valve_open"] = (
                                demand_valve_open if effective_demand_driven else None
                            )
                        else:
                            health["trv_control_mode"] = TRV_CONTROL_MODE_STANDARD

                        skip_idle_chatter = (
                            effective_demand_driven
                            and not demand_valve_open
                            and not mode_changed
                            and curr_dev_target_f is not None
                            and curr_dev_target_f >= min_val
                            and (
                                out_target >= curr_dev_target_f
                                or (idle_closed_limit is not None and curr_dev_target_f <= idle_closed_limit)
                            )
                        )

                        if not skip_idle_chatter and (mode_changed or curr_dev_target_f != out_target):
                            try:
                                self._pending_trv_targets[trv] = sent_c
                                await self.hass.services.async_call(
                                    "climate",
                                    "set_temperature",
                                    {"entity_id": trv, "temperature": out_target},
                                    blocking=True,
                                    context=self._internal_context,
                                )
                                health["last_command_target"] = sent_c
                                health["last_command_mode"] = str(target_hvac_mode)
                                health["last_command_time"] = dt_util.now().isoformat()
                                health["last_command_time_monotonic"] = time.monotonic()
                                health["sync_status"] = "PENDING_CONFIRMATION"

                                self._last_known_trv_targets[trv] = sent_c
                                self._coordinator.record_diagnostic_event("TRV_COMMAND_SENT", {
                                    "zone": self._zone_name,
                                    "trv": trv,
                                    "target": sent_c,
                                    "mode": str(target_hvac_mode),
                                })
                            except Exception as err:
                                _LOGGER.error("Failed to send temperature to TRV %s: %s", trv, err)
                                health["sync_status"] = "FAILED"
                                health["consecutive_timeouts"] = health.get("consecutive_timeouts", 0) + 1
                                health["last_error"] = str(err)
                                self._coordinator.record_diagnostic_event("TRV_COMMAND_FAILED", {
                                    "zone": self._zone_name,
                                    "trv": trv,
                                    "error": str(err),
                                })
                                self._pending_trv_targets.pop(trv, None)
                        elif not skip_idle_chatter:
                            self._last_known_trv_targets[trv] = sent_c
                except Exception as err:
                    _LOGGER.error("Error syncing TRV %s in zone %s: %s", trv, self._zone_name, err)

    async def process_trv_change(
        self,
        event: Event,
        master_context_id: str | None,
        master_hvac_mode: HVACMode,
        master_min_temp: float,
        master_max_temp: float
    ) -> tuple[HVACMode | None, float | None]:
        """
        Handle a physical TRV change.
        Returns (new_hvac_mode, delta_target_temp) if the master needs to update.
        """
        async with self._trv_event_lock:
            entity_id = event.data.get("entity_id")
            new_state: State | None = event.data.get("new_state")
            old_state: State | None = event.data.get("old_state")

            if not new_state or not old_state:
                return None, None

            raw_new_temp = new_state.attributes.get(ATTR_TEMPERATURE)
            try:
                new_temp = (
                    to_celsius(float(raw_new_temp), get_state_temp_unit(new_state), self.hass)
                    if raw_new_temp is not None
                    else None
                )
            except (ValueError, TypeError):
                new_temp = None

            raw_old_state_temp = old_state.attributes.get(ATTR_TEMPERATURE)
            try:
                old_state_temp = (
                    to_celsius(float(raw_old_state_temp), get_state_temp_unit(old_state), self.hass)
                    if raw_old_state_temp is not None
                    else None
                )
            except (ValueError, TypeError):
                old_state_temp = None

            # 1. Check pending command confirmation FIRST (even if event carries _internal_context!)
            if entity_id in self._pending_trv_targets:
                pending = self._pending_trv_targets[entity_id]
                if new_temp is not None and abs(new_temp - pending) <= 0.55:
                    self._pending_trv_targets.pop(entity_id, None)
                    self._last_known_trv_targets[entity_id] = new_temp
                    health = self.trv_health.setdefault(entity_id, {})
                    sent_mono = health.get("last_command_time_monotonic")
                    latency = round(time.monotonic() - sent_mono, 2) if sent_mono else None
                    health["sync_status"] = "IN_SYNC"
                    health["latency_s"] = latency
                    health["last_ack_time"] = dt_util.now().isoformat()
                    health["last_reported_temp"] = new_temp
                    health["consecutive_timeouts"] = 0
                    self._coordinator.record_diagnostic_event("TRV_CONFIRMED", {
                        "zone": self._zone_name,
                        "trv": entity_id,
                        "target": new_temp,
                        "latency_s": latency,
                    })
                    return None, None

            # 2. Ignore self-generated events that were not pending target confirmations
            event_ctx = getattr(event, "context", None)
            if event_ctx and getattr(event_ctx, "id", None) in (master_context_id, self._internal_context.id):
                return None, None

            if new_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                return None, None

            # 3. If still in _pending_trv_targets on an external event:
            #    If target temperature did not change in this state update (e.g. current_temperature report)
            #    and command was sent recently (<30s), keep waiting; otherwise clear pending so physical knob works.
            if entity_id in self._pending_trv_targets:
                health = self.trv_health.get(entity_id, {})
                sent_mono = health.get("last_command_time_monotonic")
                is_recent = sent_mono is not None and (time.monotonic() - sent_mono) < 30.0
                if is_recent and new_temp == old_state_temp:
                    return None, None
                self._pending_trv_targets.pop(entity_id, None)

            raw_old_temp = self._last_known_trv_targets.get(entity_id)
            try:
                old_temp = float(raw_old_temp) if raw_old_temp is not None else old_state_temp
            except (ValueError, TypeError):
                old_temp = old_state_temp

            physical_sync_enabled = self._coordinator.get_persistent_data(self._sync_switch_key, True)

            # Filter network reconnection from unavailable/unknown
            if old_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                if self._authoritative_sync and physical_sync_enabled:
                    if new_state.state == HVACMode.OFF and master_hvac_mode not in (HVACMode.OFF, HVACMode.COOL, "off", "cool"):
                        if new_temp is not None and new_temp > 7.0:
                            self._last_known_trv_targets[entity_id] = new_temp
                        return HVACMode.OFF, None
                    if new_state.state in (HVACMode.HEAT, "idle", "auto") and master_hvac_mode == HVACMode.OFF:
                        if new_temp is not None and new_temp > 7.0:
                            self._last_known_trv_targets[entity_id] = new_temp
                        if master_hvac_mode in (HVACMode.COOL, "cool"):
                            return None, None
                        return HVACMode.HEAT, None
                if new_temp is not None and new_temp > 7.0:
                    self._last_known_trv_targets[entity_id] = new_temp
                return None, None

            # Normalize "idle" as active heating sub-state (equivalent to HVACMode.HEAT for mode transitions)
            eff_new_mode = HVACMode.HEAT if new_state.state == "idle" else new_state.state
            eff_old_mode = HVACMode.HEAT if old_state.state == "idle" else old_state.state

            if eff_new_mode == HVACMode.OFF and eff_old_mode != HVACMode.OFF:
                if new_temp is not None and new_temp > 7.0 and not self._authoritative_sync:
                    self._last_known_trv_targets[entity_id] = new_temp
                if physical_sync_enabled or self._authoritative_sync:
                    return (
                        HVACMode.OFF
                        if master_hvac_mode not in (HVACMode.OFF, HVACMode.COOL, "off", "cool")
                        else None
                    ), None
                return None, None

            if eff_new_mode == HVACMode.HEAT and eff_old_mode == HVACMode.OFF:
                if new_temp is not None and new_temp > 7.0:
                    self._last_known_trv_targets[entity_id] = new_temp
                if master_hvac_mode in (HVACMode.COOL, "cool"):
                    # TRV turned on during cooling season: force it back to OFF and never switch zone to heat
                    try:
                        await self.hass.services.async_call(
                            "climate",
                            "set_hvac_mode",
                            {"entity_id": entity_id, "hvac_mode": HVACMode.OFF},
                            context=self._internal_context,
                        )
                    except Exception as err:
                        _LOGGER.debug("Failed to force TRV %s to OFF during cooling: %s", entity_id, err)
                    return None, None
                if (physical_sync_enabled or self._authoritative_sync) and master_hvac_mode != HVACMode.HEAT:
                    return HVACMode.HEAT, None
                return None, None

            if not (physical_sync_enabled or self._authoritative_sync) or master_hvac_mode == HVACMode.OFF or eff_new_mode == HVACMode.OFF or eff_old_mode == HVACMode.OFF:
                if new_temp is not None and new_temp > 7.0:
                    self._last_known_trv_targets[entity_id] = new_temp
                return None, None

            if new_temp is not None and old_temp is not None:
                if abs(new_temp - old_temp) > 0.01:
                    delta = new_temp - old_temp
                    self._last_known_trv_targets[entity_id] = new_temp
                    if master_hvac_mode in (HVACMode.COOL, "cool"):
                        # In cooling season, TRV knob delta must not change heating setpoint or turn on heat
                        if eff_new_mode != HVACMode.OFF:
                            try:
                                await self.hass.services.async_call(
                                    "climate",
                                    "set_hvac_mode",
                                    {"entity_id": entity_id, "hvac_mode": HVACMode.OFF},
                                    context=self._internal_context,
                                )
                            except Exception as err:
                                _LOGGER.debug("Failed to force TRV %s to OFF during cooling knob delta: %s", entity_id, err)
                        return None, None
                    self._coordinator.record_diagnostic_event("TRV_KNOB_DELTA", {
                        "zone": self._zone_name,
                        "trv": entity_id,
                        "delta": round(delta, 1),
                        "old_temp": old_temp,
                        "new_temp": new_temp,
                    })
                    return None, delta

            return None, None

