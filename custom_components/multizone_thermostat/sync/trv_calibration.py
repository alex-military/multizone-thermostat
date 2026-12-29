"""TRV offset & external room temperature calibration mixin."""
from __future__ import annotations

from collections.abc import Mapping
import logging
import math
import re
import time
from typing import Any

import homeassistant.util.dt as dt_util
from homeassistant.components.climate import HVACMode
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import State

from ..const import (
    TRV_CALIB_MODE_DISABLED,
    TRV_CALIB_MODE_EXTERNAL,
    TRV_CALIB_MODE_OFFSET,
    from_celsius,
    to_celsius,
)

_LOGGER = logging.getLogger(__name__)


class TrvCalibrationMixin:
    """Handles TRV calibration mode resolution, external temp feed, and offset sync."""

    def resolve_calibration_mode(self, calib_entity: str, calib_state: State | None) -> str:
        """Resolve whether a calibration entity uses offset, external temperature, or is disabled."""
        if self._calibration_mode == TRV_CALIB_MODE_DISABLED:
            return TRV_CALIB_MODE_DISABLED
        if self._calibration_mode == TRV_CALIB_MODE_OFFSET:
            return TRV_CALIB_MODE_OFFSET
        if self._calibration_mode == TRV_CALIB_MODE_EXTERNAL:
            return TRV_CALIB_MODE_EXTERNAL

        eid = str(calib_entity).lower()
        if (
            "calibration" in eid
            or "offset" in eid
            or re.search(r"(^|_|\.)cal($|_)", eid)
        ):
            return TRV_CALIB_MODE_OFFSET
        if any(
            kw in eid
            for kw in (
                "external_temp",
                "remote_temp",
                "external_measured_room_sensor",
                "room_sensor_temp",
                "external_sensor",
            )
        ):
            return TRV_CALIB_MODE_EXTERNAL

        attrs = getattr(calib_state, "attributes", None) if calib_state is not None else None
        if isinstance(attrs, Mapping):
            raw_min = attrs.get("min")
            raw_max = attrs.get("max")
            try:
                if raw_min is not None and raw_max is not None:
                    min_v = float(raw_min)
                    max_v = float(raw_max)
                    if math.isfinite(min_v) and math.isfinite(max_v):
                        if min_v >= 0.0 and max_v >= 30.0:
                            return TRV_CALIB_MODE_EXTERNAL
                        if min_v < 0.0 and max_v <= 15.0:
                            return TRV_CALIB_MODE_OFFSET
            except (ValueError, TypeError):
                pass

        return TRV_CALIB_MODE_OFFSET

    async def _async_set_trv_sensor_source(self, trv: str, use_remote: bool) -> None:
        """Optionally switch TRV sensor source select entity between remote and local."""
        select_entity = self._trv_sensor_selects.get(trv)
        if not select_entity:
            return
        sel_state = self.hass.states.get(select_entity)
        if not sel_state or sel_state.state == STATE_UNAVAILABLE:
            return
        attrs = getattr(sel_state, "attributes", None)
        if not isinstance(attrs, Mapping):
            return
        raw_options = attrs.get("options")
        if not isinstance(raw_options, (list, tuple)):
            return
        options = [str(opt) for opt in raw_options]
        if not options:
            return

        valid_options = [(opt, opt.lower()) for opt in options if "offline" not in opt.lower()]
        if not valid_options:
            return

        if use_remote:
            exact_names = ("remote_temperature", "external", "remote", "external_sensor", "external_2")
            partial_kws = ("remote", "external")
        else:
            exact_names = ("local_temperature", "internal", "local", "internal_sensor", "built_in")
            partial_kws = ("local", "internal")

        target_opt: str | None = None
        for candidate in exact_names:
            for opt, opt_low in valid_options:
                if opt_low == candidate:
                    target_opt = opt
                    break
            if target_opt is not None:
                break

        if target_opt is None:
            for opt, opt_low in valid_options:
                if any(kw in opt_low for kw in partial_kws):
                    target_opt = opt
                    break

        if target_opt is not None and sel_state.state != target_opt:
            try:
                await self.hass.services.async_call(
                    "select",
                    "select_option",
                    {"entity_id": select_entity, "option": target_opt},
                    blocking=True,
                    context=self._internal_context,
                )
            except Exception as err:
                _LOGGER.warning(
                    "Failed to switch TRV sensor source %s for %s to '%s': %s",
                    select_entity,
                    trv,
                    target_opt,
                    err,
                )

    async def _async_push_external_temp(
        self,
        trv: str,
        calib_entity: str,
        master_current_temp: float,
        force: bool = False,
    ) -> bool:
        """Push absolute external room temperature to TRV external temperature input with heartbeat."""
        try:
            master_curr_f = float(master_current_temp)
        except (ValueError, TypeError):
            return False
        if not math.isfinite(master_curr_f):
            return False

        calib_state = self.hass.states.get(calib_entity)
        if calib_state is not None and calib_state.state == STATE_UNAVAILABLE:
            return False

        attrs = getattr(calib_state, "attributes", None) if calib_state is not None else None
        has_attrs = isinstance(attrs, Mapping)

        c_unit = attrs.get("unit_of_measurement") if has_attrs else None
        if c_unit is not None and str(c_unit).strip().lower() in ("°f", "f", "fahrenheit"):
            val_out = from_celsius(master_curr_f, unit=str(c_unit))
        else:
            val_out = master_curr_f

        raw_step = attrs.get("step") if has_attrs else None
        step_val: float | None = None
        if raw_step is not None:
            try:
                parsed_step = float(raw_step)
                if math.isfinite(parsed_step) and parsed_step > 0.0:
                    step_val = parsed_step
            except (ValueError, TypeError):
                step_val = None
        if step_val is not None:
            val_out = round(round(val_out / step_val) * step_val, 4)
        else:
            val_out = round(val_out, 1)

        if has_attrs:
            c_min = attrs.get("min")
            c_max = attrs.get("max")
            if c_min is not None:
                try:
                    min_v = float(c_min)
                    if math.isfinite(min_v):
                        val_out = max(min_v, val_out)
                except (ValueError, TypeError):
                    pass
            if c_max is not None:
                try:
                    max_v = float(c_max)
                    if math.isfinite(max_v):
                        val_out = min(max_v, val_out)
                except (ValueError, TypeError):
                    pass

        now_mono = time.monotonic()
        last_val, last_ts = self._last_ext_temp_push.get(trv, (None, None))
        curr_num: float | None = None
        if calib_state is not None and calib_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            try:
                parsed_curr = float(calib_state.state)
                if math.isfinite(parsed_curr):
                    curr_num = parsed_curr
            except (ValueError, TypeError):
                curr_num = None

        heartbeat_due = (last_ts is None) or ((now_mono - last_ts) >= self._ext_temp_heartbeat_s)
        value_changed = (
            (curr_num is None)
            or (round(abs(val_out - curr_num), 3) >= 0.1)
            or (last_val is not None and round(abs(val_out - last_val), 3) >= 0.1)
        )

        if not force and not heartbeat_due and not value_changed:
            return False

        if (
            not force
            and not heartbeat_due
            and last_ts is not None
            and (now_mono - last_ts) < self._ext_temp_min_interval_s
            and last_val is not None
            and round(abs(val_out - last_val), 3) < 0.5
        ):
            return False

        try:
            await self._async_set_trv_sensor_source(trv, use_remote=True)
            domain = "input_number" if calib_entity.startswith("input_number.") else "number"
            await self.hass.services.async_call(
                domain,
                "set_value",
                {"entity_id": calib_entity, "value": val_out},
                blocking=True,
                context=self._internal_context,
            )
            self._last_ext_temp_push[trv] = (val_out, now_mono)
            health = self.trv_health.setdefault(trv, {})
            health["ext_temp_feed_mode"] = TRV_CALIB_MODE_EXTERNAL
            health["last_ext_temp_sent"] = val_out
            health["last_ext_temp_time"] = dt_util.now().isoformat()
            return True
        except Exception as err:
            _LOGGER.warning(
                "Failed to push external temperature to %s for TRV %s: %s",
                calib_entity,
                trv,
                err,
            )
            return False

    def _parse_trv_current_temp_c(self, st: State) -> float | None:
        """Parse and normalize a physical TRV's current_temperature to Celsius."""
        trv_current = st.attributes.get("current_temperature")
        if trv_current is None:
            return None
        try:
            trv_attrs = st.attributes if isinstance(getattr(st, "attributes", None), Mapping) else {}
            trv_unit = trv_attrs.get("temperature_unit") or trv_attrs.get("unit_of_measurement")
            parsed = to_celsius(float(trv_current), trv_unit, self.hass)
            return parsed if math.isfinite(parsed) else None
        except (ValueError, TypeError):
            return None

    async def async_external_temp_heartbeat(
        self,
        master_current_temp: float | None,
        safety_fallback_active: bool,
        has_external_sensor: bool,
    ) -> None:
        """Periodic heartbeat / fallback check for TRVs with external temperature or offset calibration."""
        if (
            self._calibration_mode == TRV_CALIB_MODE_DISABLED
            or not has_external_sensor
            or not self._calibrations
            or not self._climates
        ):
            return

        async with self._sync_lock:
            for trv in self._climates:
                calib_entity = self._calibrations.get(trv)
                if not calib_entity:
                    continue
                st = self.hass.states.get(trv)
                if not st or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                    continue
                calib_state = self.hass.states.get(calib_entity)
                resolved_mode = self.resolve_calibration_mode(calib_entity, calib_state)
                if resolved_mode == TRV_CALIB_MODE_EXTERNAL:
                    if safety_fallback_active:
                        self._last_ext_temp_push.pop(trv, None)
                        await self._async_set_trv_sensor_source(trv, use_remote=False)
                    elif master_current_temp is not None:
                        await self._async_push_external_temp(
                            trv, calib_entity, float(master_current_temp)
                        )
                elif resolved_mode == TRV_CALIB_MODE_OFFSET:
                    if not safety_fallback_active and master_current_temp is not None:
                        trv_curr_f = self._parse_trv_current_temp_c(st)
                        if trv_curr_f is not None:
                            should_sync = st.state != HVACMode.OFF or (
                                abs(float(master_current_temp) - trv_curr_f)
                                >= max(self._offset_deadband_c, 1.0)
                            )
                            if should_sync:
                                await self._async_sync_trv_offset(
                                    trv,
                                    calib_entity,
                                    calib_state,
                                    float(master_current_temp),
                                    trv_curr_f,
                                )

    async def async_sync_trv_offset_on_drift(
        self,
        trv: str,
        master_current_temp: float | None,
        safety_fallback_active: bool,
        has_external_sensor: bool,
    ) -> None:
        """Re-evaluate TRV offset calibration when the TRV's own temperature drifts."""
        if (
            self._calibration_mode == TRV_CALIB_MODE_DISABLED
            or safety_fallback_active
            or not has_external_sensor
            or master_current_temp is None
            or not self._calibrations
            or trv not in self._calibrations
        ):
            return

        async with self._sync_lock:
            st = self.hass.states.get(trv)
            if not st or st.state in (STATE_UNAVAILABLE, STATE_UNKNOWN, HVACMode.OFF):
                return
            calib_entity = self._calibrations.get(trv)
            if not calib_entity:
                return
            calib_state = self.hass.states.get(calib_entity)
            if self.resolve_calibration_mode(calib_entity, calib_state) != TRV_CALIB_MODE_OFFSET:
                return
            trv_curr_f = self._parse_trv_current_temp_c(st)
            if trv_curr_f is not None:
                await self._async_sync_trv_offset(
                    trv,
                    calib_entity,
                    calib_state,
                    float(master_current_temp),
                    trv_curr_f,
                )

    async def _async_sync_trv_offset(
        self,
        trv: str,
        calib_entity: str,
        calib_state: State | None,
        master_curr_f: float,
        trv_curr_f: float,
    ) -> None:
        """Synchronize TRV temperature_offset with deadband, cooldown, and anti-ratchet guard."""
        try:
            if calib_state is not None and calib_state.state == STATE_UNAVAILABLE:
                return

            now_mono = time.monotonic()
            current_calib_value = 0.0
            calib_state_valid = False
            if calib_state and calib_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN):
                try:
                    parsed = float(calib_state.state)
                    if math.isfinite(parsed):
                        current_calib_value = parsed
                        calib_state_valid = True
                except (ValueError, TypeError):
                    pass

            # Detect external/manual reset or adjustment of the calibration entity
            last_written = self._last_written_calib.get(trv)
            if (
                last_written is not None
                and calib_state_valid
                and abs(current_calib_value - last_written) >= 0.15
            ):
                self._pending_calib.pop(trv, None)
                self._last_written_calib.pop(trv, None)
                self._last_offset_write_ts.pop(trv, None)
                self._offset_unresponsive_count[trv] = 0
                self._offset_stalled[trv] = False
                self.trv_health.setdefault(trv, {})["offset_stalled"] = False

            effective_base_calib = current_calib_value
            if trv in self._pending_calib:
                _written_off, prev_trv_curr, prev_base_calib, expected_delta_c, sent_ts = (
                    self._pending_calib[trv]
                )
                trv_shift = trv_curr_f - prev_trv_curr
                moved_expected = (
                    expected_delta_c != 0.0
                    and (trv_shift * expected_delta_c) > 0.0
                    and abs(trv_shift) >= max(0.1, 0.3 * abs(expected_delta_c))
                )
                if moved_expected:
                    self._pending_calib.pop(trv, None)
                    self._offset_unresponsive_count[trv] = 0
                    self._offset_stalled[trv] = False
                    self.trv_health.setdefault(trv, {})["offset_stalled"] = False
                elif (now_mono - sent_ts) < self._offset_settle_s:
                    effective_base_calib = prev_base_calib
                else:
                    self._pending_calib.pop(trv, None)
                    if abs(expected_delta_c) >= 0.3:
                        cnt = self._offset_unresponsive_count.get(trv, 0) + 1
                        self._offset_unresponsive_count[trv] = cnt
                        if cnt >= self._offset_max_unresponsive:
                            self._offset_stalled[trv] = True
                            self.trv_health.setdefault(trv, {})["offset_stalled"] = True
                            _LOGGER.warning(
                                "TRV %s current_temperature did not respond after %d offset writes "
                                "(common when externally bound via Matter/Thread); pausing offset "
                                "integration. Consider setting trv_calibration_mode to 'disabled'.",
                                trv,
                                cnt,
                            )

            health = self.trv_health.setdefault(trv, {})
            health["ext_temp_feed_mode"] = TRV_CALIB_MODE_OFFSET

            if self._offset_stalled.get(trv):
                return

            delta_c = master_curr_f - trv_curr_f
            if abs(delta_c) < self._offset_deadband_c:
                return

            last_ts = self._last_offset_write_ts.get(trv)
            if last_ts is not None and (now_mono - last_ts) < self._offset_min_interval_s:
                return

            c_unit = (
                calib_state.attributes.get("unit_of_measurement")
                if (calib_state and getattr(calib_state, "attributes", None))
                else None
            )
            if c_unit is not None and str(c_unit).strip().lower() in ("°f", "f", "fahrenheit"):
                delta_out = delta_c * 9.0 / 5.0
            else:
                delta_out = delta_c

            offset = round(effective_base_calib + delta_out, 1)
            if calib_state:
                c_min = calib_state.attributes.get("min")
                c_max = calib_state.attributes.get("max")
                if c_min is not None:
                    try:
                        offset = max(float(c_min), offset)
                    except (ValueError, TypeError):
                        pass
                if c_max is not None:
                    try:
                        offset = min(float(c_max), offset)
                    except (ValueError, TypeError):
                        pass

            if not calib_state_valid or abs(offset - current_calib_value) >= 0.1:
                domain = "number" if not calib_entity.startswith("input_number.") else "input_number"
                await self.hass.services.async_call(
                    domain,
                    "set_value",
                    {"entity_id": calib_entity, "value": offset},
                    blocking=True,
                    context=self._internal_context,
                )
                self._last_offset_write_ts[trv] = now_mono
                self._last_written_calib[trv] = offset
                self._pending_calib[trv] = (
                    offset,
                    trv_curr_f,
                    effective_base_calib,
                    delta_c,
                    now_mono,
                )
        except Exception as calib_err:
            _LOGGER.warning(
                "Failed to update calibration entity %s for TRV %s: %s",
                calib_entity,
                trv,
                calib_err,
            )

