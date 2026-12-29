"""Dew-point, preventive dehumidification, and condensation lockout watchdog (Phase 12).

Level A: Optional dehumidifier control (`humidifier.*`, `switch.*`, `climate.*` in `dry`)
         with hysteresis and compressor min-run-time protection.
Level B: Hard condensation lockout triggered by supply temperature approaching
         room dew point OR a physical condensation binary sensor.
"""
from __future__ import annotations

from collections.abc import Mapping
import logging
import math
import time
from typing import Any

from ..const import (
    CONF_CONDENSATION_SENSOR,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_DEHUMIDIFIER_MIN_RUN_S,
    CONF_DEHUMIDIFIER_RH_OFF,
    CONF_DEHUMIDIFIER_RH_ON,
    CONF_ZONE_HUMIDITY_SENSOR,
    CONF_ZONE_MIXING_VALVE_ID,
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    DEFAULT_DEHUMIDIFIER_MIN_RUN_S,
    DEFAULT_DEHUMIDIFIER_RH_OFF,
    DEFAULT_DEHUMIDIFIER_RH_ON,
    HVAC_MODE_COOL,
    get_climate_current_temperature,
    get_state_temp_unit,
    make_zone_entity_id,
    to_celsius,
    zone_calls_central_plant,
)

_LOGGER = logging.getLogger(__name__)


def compute_dew_point(temp_c: float, rh_pct: float) -> float | None:
    """Compute Magnus-formula dew point in °C safely."""
    try:
        t_val = float(temp_c)
        rh = float(rh_pct)
        if not (math.isfinite(t_val) and math.isfinite(rh)):
            return None
        rh_clamped = max(1.0, min(100.0, rh))
        a, b = 17.27, 237.7
        alpha = ((a * t_val) / (b + t_val)) + math.log(rh_clamped / 100.0)
        dp = (b * alpha) / (a - alpha)
        return round(dp, 2) if math.isfinite(dp) else None
    except (ValueError, TypeError, ZeroDivisionError):
        return None


class DewPointWatchdog:
    """Monitors room dew point, humidity, and physical condensation sensors."""

    def __init__(self, hass: Any, coordinator: Any, config: Any = None) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._global_dehum: str | None = getattr(config, CONF_DEHUMIDIFIER_ENTITY, None) or None
        self._global_cond_sensor: str | None = getattr(config, CONF_CONDENSATION_SENSOR, None) or None
        self._rh_on: float = float(
            getattr(config, CONF_DEHUMIDIFIER_RH_ON, DEFAULT_DEHUMIDIFIER_RH_ON)
        )
        self._rh_off: float = float(
            getattr(config, CONF_DEHUMIDIFIER_RH_OFF, DEFAULT_DEHUMIDIFIER_RH_OFF)
        )
        self._min_run_s: float = max(
            0.0, float(getattr(config, CONF_DEHUMIDIFIER_MIN_RUN_S, DEFAULT_DEHUMIDIFIER_MIN_RUN_S))
        )

        self._dehum_running: dict[str, bool] = {}
        self._dehum_on_since_mono: dict[str, float] = {}
        self._mixer_locked: dict[str, bool] = {}
        self._global_locked: bool = False
        self._last_max_dp: float | None = None
        self._last_max_rh: float | None = None

    def is_global_condensation_locked(self) -> bool:
        """Return True if global condensation protection is active."""
        return self._global_locked

    def get_status(self) -> dict[str, Any]:
        """Return current watchdog telemetry for sensors/diagnostics."""
        return {
            "global_locked": self._global_locked,
            "locked_mixers": [m for m, locked in self._mixer_locked.items() if locked],
            "max_dew_point_c": self._last_max_dp,
            "max_rh_pct": self._last_max_rh,
            "dehumidifiers_active": [e for e, active in self._dehum_running.items() if active],
        }

    def _get_state(self, entity_id: str | None) -> Any | None:
        if not entity_id or not isinstance(entity_id, str):
            return None
        states = getattr(self.hass, "states", None)
        return states.get(entity_id) if states is not None else None

    def _is_sensor_on(self, sensor_id: str | None) -> bool:
        st = self._get_state(sensor_id)
        if st is None:
            return False
        raw = getattr(st, "state", None)
        return isinstance(raw, str) and raw.strip().lower() in ("on", "true", "1", "wet", "alarm")

    def _read_zone_temp_rh(self, zone: Mapping[str, Any]) -> tuple[float | None, float | None]:
        t_val: float | None = None
        h_val: float | None = None

        st_h = self._get_state(zone.get(CONF_ZONE_HUMIDITY_SENSOR) or zone.get("humidity_sensor"))
        if st_h is not None and str(getattr(st_h, "state", "")).lower() not in ("unavailable", "unknown", "none", ""):
            try:
                cand = float(st_h.state)
                if math.isfinite(cand) and 1.0 <= cand <= 100.0:
                    h_val = cand
            except (ValueError, TypeError):
                pass

        st_t = self._get_state(zone.get(CONF_ZONE_TEMP_SENSOR) or zone.get("temp_sensor"))
        if st_t is not None and str(getattr(st_t, "state", "")).lower() not in ("unavailable", "unknown", "none", ""):
            try:
                t_val = to_celsius(float(st_t.state), get_state_temp_unit(st_t), self.hass)
            except (ValueError, TypeError):
                t_val = None
            if h_val is None:
                attrs = getattr(st_t, "attributes", None)
                if isinstance(attrs, Mapping):
                    attr_rh = attrs.get("humidity") or attrs.get("current_humidity")
                    if isinstance(attr_rh, (int, float)) and not isinstance(attr_rh, bool):
                        h_val = float(attr_rh)

        if t_val is None or h_val is None:
            climates = getattr(self.coordinator, "_climate_entities", None) or {}
            zname = zone.get(CONF_ZONE_NAME) or zone.get("zone_name") or ""
            cid = zone.get("climate_id") or (make_zone_entity_id(zname) if zname else "")
            c_obj = climates.get(cid) if isinstance(climates, Mapping) else None
            if c_obj is not None:
                if t_val is None:
                    cur_t = get_climate_current_temperature(c_obj)
                    if isinstance(cur_t, (int, float)) and not isinstance(cur_t, bool):
                        t_val = float(cur_t)
                if h_val is None:
                    cur_h = getattr(c_obj, "current_humidity", None)
                    if isinstance(cur_h, (int, float)) and not isinstance(cur_h, bool):
                        h_val = float(cur_h)

        return t_val, h_val

    def _compute_metrics_for_zones(self, zones: list[dict[str, Any]]) -> tuple[float | None, float | None]:
        max_dp: float | None = None
        max_rh: float | None = None
        for z in zones:
            if not zone_calls_central_plant(z):
                continue
            t_c, rh = self._read_zone_temp_rh(z)
            if rh is not None and (max_rh is None or rh > max_rh):
                max_rh = rh
            if t_c is not None and rh is not None:
                dp = compute_dew_point(t_c, rh)
                if dp is not None and (max_dp is None or dp > max_dp):
                    max_dp = dp
        return max_dp, max_rh

    async def _set_dehumidifier(self, entity_id: str, turn_on: bool) -> None:
        st = self._get_state(entity_id)
        if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
            return
        domain = entity_id.split(".", 1)[0] if "." in entity_id else "switch"
        curr_state = str(getattr(st, "state", "")).lower()
        try:
            if domain == "humidifier":
                is_on = curr_state == "on"
                if is_on != turn_on:
                    await self.hass.services.async_call(
                        "humidifier",
                        "turn_on" if turn_on else "turn_off",
                        {"entity_id": entity_id},
                        blocking=False,
                    )
            elif domain == "climate":
                desired = "dry" if turn_on else "off"
                if curr_state != desired:
                    await self.hass.services.async_call(
                        "climate",
                        "set_hvac_mode",
                        {"entity_id": entity_id, "hvac_mode": desired},
                        blocking=False,
                    )
            else:
                is_on = curr_state == "on"
                if is_on != turn_on:
                    await self.hass.services.async_call(
                        "switch",
                        "turn_on" if turn_on else "turn_off",
                        {"entity_id": entity_id},
                        blocking=False,
                    )
        except Exception as err:
            _LOGGER.error("Failed controlling dehumidifier %s: %s", entity_id, err)

    async def _manage_dehumidifier(
        self,
        entity_id: str,
        hvac_mode: str,
        max_dp: float | None,
        max_rh: float | None,
        target_supply: float | None,
        now: float,
    ) -> None:
        currently_on = self._dehum_running.get(entity_id, False)
        on_since = self._dehum_on_since_mono.get(entity_id)

        want_on = False
        if hvac_mode == HVAC_MODE_COOL:
            dp_close = target_supply is not None and max_dp is not None and target_supply <= (max_dp + 3.0)
            rh_high = max_rh is not None and max_rh >= self._rh_on
            want_on = dp_close or rh_high

        if currently_on:
            elapsed = (now - on_since) if on_since is not None else self._min_run_s
            rh_safe = max_rh is None or max_rh < self._rh_off
            dp_safe = target_supply is None or max_dp is None or target_supply > (max_dp + 3.5)
            can_turn_off = (elapsed >= self._min_run_s) and ((hvac_mode != HVAC_MODE_COOL) or (rh_safe and dp_safe))
            if can_turn_off and not want_on:
                self._dehum_running[entity_id] = False
                self._dehum_on_since_mono.pop(entity_id, None)
                await self._set_dehumidifier(entity_id, False)
            elif hvac_mode != HVAC_MODE_COOL and elapsed >= self._min_run_s:
                self._dehum_running[entity_id] = False
                self._dehum_on_since_mono.pop(entity_id, None)
                await self._set_dehumidifier(entity_id, False)
        elif want_on:
            self._dehum_running[entity_id] = True
            self._dehum_on_since_mono[entity_id] = now
            await self._set_dehumidifier(entity_id, True)

    async def async_update(
        self,
        hvac_mode: str,
        mixing_valve_manager: Any = None,
        now_mono: float | None = None,
    ) -> tuple[dict[str, float], set[str]]:
        """Update dehumidifier states and return ``(dew_point_floor_by_mixer, condensation_blocked_mixers)``."""
        now = time.monotonic() if now_mono is None else float(now_mono)
        all_zones = [z for z in (getattr(self.coordinator, "zones", None) or []) if isinstance(z, dict)]

        global_dp, global_rh = self._compute_metrics_for_zones(all_zones)
        self._last_max_dp = global_dp
        self._last_max_rh = global_rh

        if hvac_mode != HVAC_MODE_COOL:
            self._global_locked = False
            self._mixer_locked.clear()
            if self._global_dehum:
                await self._manage_dehumidifier(self._global_dehum, hvac_mode, global_dp, global_rh, None, now)
            if mixing_valve_manager is not None and getattr(mixing_valve_manager, "has_mixing_valves", False) is True:
                for cfg in mixing_valve_manager.configs.values():
                    if cfg.dehumidifier_entity and cfg.dehumidifier_entity != self._global_dehum:
                        await self._manage_dehumidifier(
                            cfg.dehumidifier_entity, hvac_mode, None, None, None, now
                        )
            return {}, set()

        global_sensor_on = self._is_sensor_on(self._global_cond_sensor)
        self._global_locked = global_sensor_on

        if self._global_dehum:
            await self._manage_dehumidifier(self._global_dehum, hvac_mode, global_dp, global_rh, None, now)

        floors: dict[str, float] = {}
        blocked: set[str] = set()

        if mixing_valve_manager is not None and getattr(mixing_valve_manager, "has_mixing_valves", False) is True:
            for mid, cfg in mixing_valve_manager.configs.items():
                m_zones = [z for z in all_zones if z.get(CONF_ZONE_MIXING_VALVE_ID) == mid]
                m_dp, m_rh = self._compute_metrics_for_zones(m_zones)
                eff_dp = m_dp if m_dp is not None else global_dp
                eff_rh = m_rh if m_rh is not None else global_rh
                if eff_dp is not None:
                    floors[mid] = round(eff_dp + 2.0, 1)

                m_state = mixing_valve_manager.get_state(mid)
                actual_supply = m_state.actual_supply_temp if m_state is not None else None
                target_supply = m_state.target_flow_temp if m_state is not None else None

                if cfg.dehumidifier_entity:
                    await self._manage_dehumidifier(
                        cfg.dehumidifier_entity, hvac_mode, eff_dp, eff_rh, target_supply, now
                    )

                cond_sensor_on = global_sensor_on or self._is_sensor_on(cfg.condensation_sensor)
                was_locked = self._mixer_locked.get(mid, False)
                if cond_sensor_on:
                    locked = True
                elif actual_supply is not None and eff_dp is not None:
                    if was_locked:
                        locked = not (actual_supply > eff_dp + 2.5)
                    else:
                        locked = actual_supply <= (eff_dp + 1.0)
                else:
                    locked = False

                self._mixer_locked[mid] = locked
                if locked:
                    blocked.add(mid)

        return floors, blocked
