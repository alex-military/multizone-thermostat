"""Proportional / 0-10V zone valve synchronization mixin."""
from __future__ import annotations

from collections.abc import Mapping
import logging
import math

from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE

from ..const import EMITTER_TYPE_RADIATOR, VALVE_SCALE_VOLT

_LOGGER = logging.getLogger(__name__)


class ProportionalValveSyncMixin:
    """Handles proportional and 0-10V valve position updates with deadband and overrun hold."""

    async def async_sync_proportional_valves(self, master_hvac_mode: HVACMode) -> None:
        """Synchronize proportional and 0-10V valves to current zone demand."""
        if not self._valves:
            return

        master_on = self._coordinator.get_master_state() if hasattr(self._coordinator, "get_master_state") else True
        zone_mode = self._coordinator.get_zone_mode(self._entity_id) if hasattr(self._coordinator, "get_zone_mode") else None
        is_cooling = master_hvac_mode in (HVACMode.COOL, "cool")
        hp_cooling_allowed = bool(getattr(self._coordinator, "enable_heat_pump", False) and getattr(self._coordinator, "heat_pump_cooling", True))

        frost_fn = getattr(self, "_is_frost_emergency_override", None)
        frost_override = bool(frost_fn()) if callable(frost_fn) else False
        safety_override = self._is_safety_open_override()
        if frost_override or (safety_override and not (is_cooling and master_on)):
            demand_val = float(self._coordinator.get_zone_demand(self._entity_id))
            target_pct = max(100.0, demand_val)
        elif (
            not master_on
            or master_hvac_mode in (HVACMode.OFF, "off")
            or zone_mode == "bypass"
            or (is_cooling and (not hp_cooling_allowed or self._emitter_type == EMITTER_TYPE_RADIATOR))
        ):
            target_pct = 0.0
        else:
            target_pct = float(self._coordinator.get_zone_demand(self._entity_id))

        target_pct = max(0.0, min(100.0, target_pct))
        # Phase 12 — Anti-deadheading: keep proportional valve partially open during pump overrun
        circ_mgr = getattr(self._coordinator, "circulator_manager", None)
        if (
            target_pct <= 0.0
            and circ_mgr is not None
            and getattr(circ_mgr, "has_circulators", False) is True
            and circ_mgr.is_zone_in_pump_overrun(self._entity_id) is True
        ):
            max_last_pct = 0.0
            for ve in self._valves:
                lv = self._last_valve_positions.get(ve)
                if lv is not None:
                    lp = (lv * 10.0) if self._valve_scale == VALVE_SCALE_VOLT else float(lv)
                    if self._invert_valve:
                        lp = 100.0 - lp
                    if lp > max_last_pct:
                        max_last_pct = lp
            if max_last_pct > 0.0:
                target_pct = max(20.0, min(100.0, max_last_pct))
        effective_pct = (100.0 - target_pct) if self._invert_valve else target_pct

        for valve_entity in self._valves:
            st = self.hass.states.get(valve_entity)
            if not st or st.state == STATE_UNAVAILABLE:
                continue
            target_val = round(effective_pct / 10.0, 1) if self._valve_scale == VALVE_SCALE_VOLT else round(effective_pct, 1)
            last_val = self._last_valve_positions.get(valve_entity)
            domain = valve_entity.split(".", 1)[0]

            curr_val: float | None = None
            raw_state = getattr(st, "state", None)
            if domain in ("number", "input_number") and isinstance(raw_state, (str, int, float)) and not isinstance(raw_state, bool):
                try:
                    parsed = float(raw_state)
                    if math.isfinite(parsed):
                        curr_val = parsed
                except (ValueError, TypeError):
                    curr_val = None
            elif domain == "valve":
                v_attrs = getattr(st, "attributes", None)
                pos_raw = (
                    (v_attrs.get("current_position") if "current_position" in v_attrs else v_attrs.get("position"))
                    if isinstance(v_attrs, Mapping)
                    else None
                )
                if isinstance(pos_raw, (str, int, float)) and not isinstance(pos_raw, bool):
                    try:
                        parsed = float(pos_raw)
                        if math.isfinite(parsed):
                            curr_val = parsed
                    except (ValueError, TypeError):
                        curr_val = None
                elif isinstance(raw_state, str) and raw_state == "closed":
                    curr_val = 0.0

            if curr_val is not None and abs(curr_val - target_val) < 0.05:
                self._last_valve_positions[valve_entity] = target_val
                continue

            # Deadband: only update if change is significant (>= 0.5% or 0.05V) or when going to 0 / 100
            if last_val is not None:
                threshold = 0.05 if self._valve_scale == VALVE_SCALE_VOLT else 0.5
                if abs(target_val - last_val) < threshold and target_val not in (0.0, 100.0, 10.0):
                    continue

            try:
                if domain == "valve":
                    await self.hass.services.async_call(
                        "valve",
                        "set_valve_position",
                        {ATTR_ENTITY_ID: valve_entity, "position": int(round(effective_pct))},
                        context=self._internal_context,
                    )
                elif domain in ("number", "input_number"):
                    await self.hass.services.async_call(
                        domain,
                        "set_value",
                        {ATTR_ENTITY_ID: valve_entity, "value": target_val},
                        context=self._internal_context,
                    )
                self._last_valve_positions[valve_entity] = target_val
            except Exception as err:
                _LOGGER.error("Failed to set proportional valve position for %s: %s", valve_entity, err)

    async_sync_valves = async_sync_proportional_valves

