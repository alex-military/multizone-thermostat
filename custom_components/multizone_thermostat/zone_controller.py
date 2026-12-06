"""Zone Controller for Multizone Thermostat: orchestrates PID, autotuning, thermal model, and weather compensation."""
from __future__ import annotations

import inspect
import logging
import math
import time
from typing import Any

from homeassistant.core import HomeAssistant
from datetime import timezone
import homeassistant.util.dt as dt_util
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from .const import (
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_SENSOR_TIMEOUT,
    CONF_ZONE_WINDOW_SENSOR,
    DEFAULT_SENSOR_TIMEOUT_MIN,
    make_zone_entity_id,
    HVAC_MODE_HEAT,
    MODE_OPENTHERM,
    ZONE_MODE_BYPASS,
    KEY_WEATHER_CURVE,
    to_celsius,
)
from .pid_wrapper import MultizonePID
from .autotune import PassiveAutotuneObserver
from .thermal_model import ThermalObserver

_LOGGER = logging.getLogger(__name__)


class ZoneController:
    """Orchestrates PID controllers, autotuning, and thermal models for all zones."""

    DHW_INTEGRAL_HOLD_MAX_SECONDS = 900.0  # 15 min: hold integral across short DHW draws, reset on prolonged cycles

    def __init__(self, hass: HomeAssistant, coordinator: Any) -> None:
        """Initialize the Zone Controller."""
        self.hass = hass
        self.coordinator = coordinator
        self.zones = coordinator.zones

        self._pids: dict[str, MultizonePID] = {}
        self._autotuners: dict[str, PassiveAutotuneObserver] = {}
        self._thermal_models: dict[str, ThermalObserver] = {}
        self._last_seen_temps: dict[str, float] = {}
        self._last_sensor_reports: dict[str, Any] = {}

        for zone in self.zones:
            name = zone.get(CONF_ZONE_NAME)
            if not name:
                continue
            climate_id = make_zone_entity_id(name)
            raw_to = zone.get(CONF_ZONE_SENSOR_TIMEOUT, DEFAULT_SENSOR_TIMEOUT_MIN)
            try:
                to_min = float(DEFAULT_SENSOR_TIMEOUT_MIN if raw_to is None else raw_to)
            except (ValueError, TypeError):
                to_min = float(DEFAULT_SENSOR_TIMEOUT_MIN)
            sensor_timeout_s = max(0.0, to_min * 60.0)
            # Default Kp=100, Ki=0, Kd=0 (will be overridden by Autolearning later)
            self._pids[climate_id] = MultizonePID(
                kp=100.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, sensor_timeout=sensor_timeout_s, zone_id=climate_id
            )
            self._autotuners[climate_id] = PassiveAutotuneObserver(climate_id, required_cycles=3)
            self._thermal_models[climate_id] = ThermalObserver(climate_id)

        self._was_dhw_active: bool = False
        self._dhw_started_mono: float | None = None
        self._post_dhw_target_check: set[str] = set()
        self._smart_stop_bypass: set[str] = set()
        self._last_zone_telemetry: dict[str, dict[str, Any]] = {}
        self._last_inertia_event_ids: dict[str, int] = {}

    def _is_zone_window_open(self, entity_id: str) -> bool:
        """Return True if the zone currently has an open window (bypass state or sensor)."""
        zm = getattr(self.coordinator, "zone_manager", None)
        pre_win = getattr(zm, "_pre_window_state", None)
        if isinstance(pre_win, dict) and entity_id in pre_win:
            return True
        zone_conf = next(
            (
                z for z in (self.zones or [])
                if isinstance(z, dict)
                and (z.get("climate_id") == entity_id or make_zone_entity_id(z.get(CONF_ZONE_NAME, "")) == entity_id)
            ),
            None,
        )
        ws_id = zone_conf.get(CONF_ZONE_WINDOW_SENSOR) if zone_conf else None
        states_obj = getattr(self.hass, "states", None)
        if ws_id and ws_id != "none" and states_obj is not None:
            ws_state = states_obj.get(ws_id)
            raw_ws = getattr(ws_state, "state", None) if ws_state is not None else None
            if isinstance(raw_ws, str) and raw_ws.strip().lower() in ("on", "open"):
                return True
        return False

    def _get_outdoor_temp(self) -> float | None:
        """Safely read current outdoor temperature in Celsius if configured and available."""
        ws_id = getattr(self.coordinator, "weather_sensor_id", None)
        states_obj = getattr(self.hass, "states", None)
        if not isinstance(ws_id, str) or not ws_id or ws_id == "none" or states_obj is None:
            return None
        w_state = states_obj.get(ws_id)
        if not w_state or getattr(w_state, "state", None) in ("unavailable", "unknown", STATE_UNAVAILABLE, STATE_UNKNOWN):
            return None
        try:
            w_attrs = getattr(w_state, "attributes", None)
            is_weather = ws_id.startswith("weather.") or str(getattr(w_state, "entity_id", "")).startswith("weather.")
            if is_weather and hasattr(w_attrs, "get"):
                temp_attr = w_attrs.get("temperature")
                if temp_attr is None:
                    return None
                w_unit = w_attrs.get("temperature_unit") or w_attrs.get("unit_of_measurement")
                val = to_celsius(float(temp_attr), w_unit, self.hass)
            else:
                w_unit = w_attrs.get("unit_of_measurement") if hasattr(w_attrs, "get") else None
                val = to_celsius(float(w_state.state), w_unit, self.hass)
            return val if math.isfinite(val) else None
        except (ValueError, TypeError):
            return None

    def get_zone_demand_attributes(self, entity_id: str) -> dict[str, Any]:
        """Return live PID component breakdown and control telemetry for DemandSensor."""
        resolved_id = self._resolve_zone_id(entity_id)
        telemetry = dict(self._last_zone_telemetry.get(resolved_id, {}))
        attrs: dict[str, Any] = {
            "control_mode": telemetry.get("control_mode", "idle"),
            "weather_ff": telemetry.get("weather_ff", 0.0),
            "smart_stop_offset": telemetry.get("smart_stop_offset", 0.0),
            "window_open": telemetry.get("window_open", False),
        }
        pid = self._pids.get(resolved_id)
        diag_fn = getattr(pid, "get_diagnostics", None)
        if callable(diag_fn):
            diag = diag_fn()
            if isinstance(diag, dict):
                attrs.update(
                    {
                        "p_term": diag.get("p_contribution"),
                        "i_term": diag.get("i_contribution"),
                        "d_term": diag.get("d_contribution"),
                        "integral_accumulator": diag.get("integral_accumulator"),
                        "error": diag.get("pid_error"),
                        "set_point": diag.get("pid_target"),
                        "raw_output": diag.get("pid_raw_output"),
                        "clamped_output": diag.get("pid_clamped_output"),
                        "kp": diag.get("kp"),
                        "ki": diag.get("ki"),
                        "kd": diag.get("kd"),
                    }
                )
        return attrs

    @property
    def pids(self) -> dict[str, MultizonePID]:
        """Return dict of zone PIDs."""
        return self._pids

    @property
    def autotuners(self) -> dict[str, PassiveAutotuneObserver]:
        """Return dict of zone autotuners."""
        return self._autotuners

    @property
    def thermal_models(self) -> dict[str, ThermalObserver]:
        """Return dict of zone thermal models."""
        return self._thermal_models

    def _resolve_zone_id(self, climate_id: str) -> str:
        """Resolve an entity ID alias to the canonical zone ID used internally."""
        if climate_id in self._pids:
            return climate_id
        resolver = getattr(self.coordinator, "resolve_zone_id", None)
        if callable(resolver):
            resolved = resolver(climate_id)
            if isinstance(resolved, str) and resolved in self._pids:
                return resolved
        return climate_id

    def get_pid(self, climate_id: str) -> MultizonePID | None:
        """Get PID controller for a zone."""
        return self._pids.get(self._resolve_zone_id(climate_id))

    def get_autotuner(self, climate_id: str) -> PassiveAutotuneObserver | None:
        """Get autotuner for a zone."""
        return self._autotuners.get(self._resolve_zone_id(climate_id))

    def get_thermal_model(self, climate_id: str) -> ThermalObserver | None:
        """Get thermal model for a zone."""
        return self._thermal_models.get(self._resolve_zone_id(climate_id))

    def _apply_tuner_pid_to_controller(self, climate_id: str) -> None:
        """Push effective autotuner/manual PID gains to the active MultizonePID."""
        tuner = self._autotuners.get(climate_id)
        pid = self._pids.get(climate_id)
        if not tuner or not pid:
            return
        completed = tuner.state == tuner.STATE_COMPLETED
        overrides = getattr(tuner, "manual_overrides", {}) or {}
        kp = tuner.kp if (completed or "Kp" in overrides) else 100.0
        ki = tuner.ki if (completed or "Ki" in overrides) else 0.0
        kd = tuner.kd if (completed or "Kd" in overrides) else 0.0
        pid.set_pid_param(kp=kp, ki=ki, kd=kd)

    async def async_set_zone_pid(
        self,
        climate_id: str,
        kp: float | None = None,
        ki: float | None = None,
        kd: float | None = None,
        lock_param: str | None = None,
        seed_autotuner: bool = False,
    ) -> bool:
        """Update manual PID overrides, seed learned baseline, or restore autotuner control."""
        resolved_id = self._resolve_zone_id(climate_id)
        tuner = self._autotuners.get(resolved_id)
        if not tuner:
            return False
        if seed_autotuner:
            eff_kp = kp if kp is not None else (tuner.kp if tuner.kp > 0.0 else None)
            if eff_kp is None or not math.isfinite(float(eff_kp)) or float(eff_kp) <= 0.0:
                _LOGGER.warning(
                    "Cannot seed autotuner for %s without a positive Kp (got %s)",
                    climate_id,
                    eff_kp,
                )
                return False
            is_full_seed = kp is not None and ki is not None and kd is not None
            eff_ki = (
                ki
                if ki is not None
                else (tuner._learned_ki if not is_full_seed and tuner._learned_ki > 0 else tuner.ki)
            )
            eff_kd = (
                kd
                if kd is not None
                else (tuner._learned_kd if not is_full_seed and tuner._learned_kd > 0 else tuner.kd)
            )
            eff_ki_f = float(eff_ki)
            eff_kd_f = float(eff_kd)
            if (
                not math.isfinite(eff_ki_f)
                or eff_ki_f < 0.0
                or not math.isfinite(eff_kd_f)
                or eff_kd_f < 0.0
            ):
                _LOGGER.warning(
                    "Cannot seed autotuner for %s with invalid Ki=%s or Kd=%s",
                    climate_id,
                    eff_ki,
                    eff_kd,
                )
                return False
            tuner.seed_learned_pid(
                kp=float(eff_kp),
                ki=eff_ki_f,
                kd=eff_kd_f,
                clear_overrides=is_full_seed,
            )
            if not is_full_seed:
                if kp is not None:
                    tuner.manual_overrides.pop("Kp", None)
                if ki is not None:
                    tuner.manual_overrides.pop("Ki", None)
                if kd is not None:
                    tuner.manual_overrides.pop("Kd", None)
                tuner._sync_effective_pid()
        else:
            if lock_param is not None:
                tuner.lock_param(None if str(lock_param).lower() == "all" else str(lock_param))
            tuner.set_manual_pid(kp=kp, ki=ki, kd=kd)
        self._apply_tuner_pid_to_controller(resolved_id)
        await self.async_save_autotuner_states()
        return True

    async def async_reset_zone_autotuner(
        self,
        climate_id: str,
        keep_manual_overrides: bool = False,
    ) -> bool:
        """Reset autotuner cycles and learned PID parameters for a zone."""
        resolved_id = self._resolve_zone_id(climate_id)
        tuner = self._autotuners.get(resolved_id)
        pid = self._pids.get(resolved_id)
        if not tuner:
            return False
        tuner.reset(keep_manual_overrides=keep_manual_overrides)
        self._apply_tuner_pid_to_controller(resolved_id)
        if pid:
            pid.clear_samples()
        await self.async_save_autotuner_states()
        return True

    async def async_restore_zone_autotuner(
        self,
        climate_id: str,
        keep_manual_overrides: bool = False,
    ) -> bool:
        """Restore the pre-reset autotuner state and PID parameters for a zone."""
        resolved_id = self._resolve_zone_id(climate_id)
        tuner = self._autotuners.get(resolved_id)
        if not tuner:
            return False
        if not tuner.restore_pre_reset(keep_manual_overrides=keep_manual_overrides):
            return False
        self._apply_tuner_pid_to_controller(resolved_id)
        await self.async_save_autotuner_states()
        return True

    def load_state(self, autotune_data: dict[str, Any], thermal_data: dict[str, Any]) -> None:
        """Restore autotuner and thermal model states from persistent storage."""
        if autotune_data:
            for climate_id, tuner in self._autotuners.items():
                if climate_id in autotune_data:
                    tuner.load_state(autotune_data[climate_id])
                    overrides = getattr(tuner, "manual_overrides", {}) or {}
                    if tuner.state == tuner.STATE_COMPLETED or overrides:
                        self._apply_tuner_pid_to_controller(climate_id)
                        _LOGGER.info(
                            "Restored Smart PID for %s: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                            climate_id, tuner.kp, tuner.ki, tuner.kd,
                        )

        if thermal_data:
            for climate_id, model in self._thermal_models.items():
                if climate_id in thermal_data:
                    model.load_state(thermal_data[climate_id])
                    _LOGGER.info(
                        "Restored Thermal Model for %s: Heating=%.2f, Cooling=%.2f, Inertia=%.2f",
                        climate_id, model.heating_rate, model.cooling_rate, model.thermal_inertia,
                    )

    async def async_save_autotuner_states(self) -> None:
        """Save autotuner learning progress to storage."""
        if hasattr(self.coordinator, "storage"):
            await self.coordinator.storage.async_save_autotuner_states(self._autotuners)

    async def async_save_thermal_states(self) -> None:
        """Save thermal model learning progress to storage."""
        if hasattr(self.coordinator, "storage"):
            await self.coordinator.storage.async_save_thermal_states(self._thermal_models)

    async def async_update_zone(self, entity_id: str, new_state: Any) -> float:
        """Calculate and update PID demand, autotuner and thermal model for a zone."""
        entity_id = self._resolve_zone_id(entity_id)

        frost_mgr = getattr(self.coordinator, "frost_manager", None)
        zone_frost = False
        if frost_mgr is not None and callable(getattr(frost_mgr, "is_zone_in_frost_emergency", None)):
            zone_frost = frost_mgr.is_zone_in_frost_emergency(entity_id) is True
        anti_seize_mgr = getattr(self.coordinator, "anti_seize_manager", None)
        zone_anti_seize = bool(anti_seize_mgr is not None and getattr(anti_seize_mgr, "is_running", False) is True)

        def _handle_invalid_temp() -> float:
            if zone_frost:
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "frost_emergency",
                    "weather_ff": 0.0,
                    "smart_stop_offset": 0.0,
                    "window_open": self._is_zone_window_open(entity_id),
                }
                self.coordinator.demand_aggregator.set_zone_demand(entity_id, 100.0)
                return 100.0
            if zone_anti_seize:
                return self.coordinator.demand_aggregator.get_zone_demand(entity_id)
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 0.0)
            return 0.0

        attrs = getattr(new_state, "attributes", None) or {}
        current_temp = attrs.get("current_temperature") if hasattr(attrs, "get") else None
        target_temp = attrs.get("temperature") if hasattr(attrs, "get") else None
        st_unit = (attrs.get("temperature_unit") or attrs.get("unit_of_measurement")) if hasattr(attrs, "get") else None

        if current_temp is None or target_temp is None:
            return _handle_invalid_temp()

        try:
            current_temp = to_celsius(float(current_temp), st_unit, self.hass)
            target_temp = to_celsius(float(target_temp), st_unit, self.hass)
        except (ValueError, TypeError):
            return _handle_invalid_temp()

        if not math.isfinite(current_temp) or not math.isfinite(target_temp):
            return _handle_invalid_temp()

        if entity_id not in self._thermal_models or entity_id not in self._autotuners or entity_id not in self._pids:
            _LOGGER.warning(
                "Unknown zone entity '%s' not registered in thermal models, autotuners, or PIDs. Unable to calculate demand.",
                entity_id,
            )
            return 0.0

        # Update PID sensor timestamp when a new or fresh reading arrives
        sensor_fresh = False
        if self._last_seen_temps.get(entity_id) != current_temp:
            self._last_seen_temps[entity_id] = current_temp
            sensor_fresh = True
        else:
            # Numeric temperature unchanged: check actual report freshness
            zone_conf = next(
                (z for z in self.zones if (z.get("climate_id") == entity_id or make_zone_entity_id(z.get(CONF_ZONE_NAME, "")) == entity_id)),
                None,
            )
            sensor_id = zone_conf.get(CONF_ZONE_TEMP_SENSOR) if zone_conf else None
            climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(entity_id)
            if climate_ent and getattr(climate_ent, "_safety_fallback_active", False):
                sensor_fresh = True
            elif sensor_id and sensor_id != "none" and hasattr(self.hass, "states") and self.hass.states:
                s_state = self.hass.states.get(sensor_id)
                if s_state and s_state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN, "unavailable", "unknown"):
                    reported = getattr(s_state, "last_reported", None) or getattr(s_state, "last_updated", None)
                    if reported is not None:
                        if self._last_sensor_reports.get(entity_id) != reported:
                            self._last_sensor_reports[entity_id] = reported
                            sensor_fresh = True
                        else:
                            try:
                                now_dt = dt_util.utcnow()
                                rep_utc = reported if reported.tzinfo else reported.replace(tzinfo=timezone.utc)
                                if (now_dt - rep_utc).total_seconds() < 7200:
                                    sensor_fresh = True
                            except Exception:
                                pass
            else:
                reported = getattr(new_state, "last_reported", None) or getattr(new_state, "last_updated", None)
                if reported is not None and self._last_sensor_reports.get(entity_id) != reported:
                    self._last_sensor_reports[entity_id] = reported
                    sensor_fresh = True

        if sensor_fresh:
            self._pids[entity_id].update_sensor_timestamp()

        # Check mode (don't calculate if off/bypass, unless frost emergency or anti-seize override is active)
        hvac_mode = new_state.state
        zone_mode = self.coordinator.zone_manager.get_zone_mode(entity_id)
        window_open = self._is_zone_window_open(entity_id)

        control_mode = "off" if hvac_mode != HVAC_MODE_HEAT else ("bypass" if (zone_mode == ZONE_MODE_BYPASS and not zone_frost and not zone_anti_seize) else "hysteresis")
        ff_demand = 0.0
        smart_stop_offset = 0.0

        if hvac_mode == HVAC_MODE_HEAT and (zone_mode != ZONE_MODE_BYPASS or zone_frost or zone_anti_seize):
            is_faulty = (
                self.coordinator.plant_diagnostics.has_critical_sensor_fault(entity_id)
                if hasattr(self.coordinator, "plant_diagnostics")
                else False
            )
            if is_faulty and zone_frost:
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "frost_emergency",
                    "weather_ff": 0.0,
                    "smart_stop_offset": 0.0,
                    "window_open": window_open,
                }
                self.coordinator.demand_aggregator.set_zone_demand(entity_id, 100.0)
                return 100.0
            if is_faulty:
                demand = 0.0
                _LOGGER.warning(
                    "Zone %s: Heating demand forced to 0%% due to critical sensor fault/low battery",
                    entity_id,
                )
                self._post_dhw_target_check.discard(entity_id)
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "sensor_fault",
                    "weather_ff": 0.0,
                    "smart_stop_offset": 0.0,
                    "window_open": window_open,
                }
                self.coordinator.demand_aggregator.set_zone_demand(entity_id, demand)
                return 0.0

            is_dhw = bool(getattr(self.coordinator, "is_dhw_active", False))
            now_dhw = time.monotonic()
            if self._was_dhw_active and not is_dhw:
                dhw_duration = (
                    (now_dhw - self._dhw_started_mono)
                    if self._dhw_started_mono is not None
                    else float("inf")
                )
                self._dhw_started_mono = None
                preserve_integral = dhw_duration <= self.DHW_INTEGRAL_HOLD_MAX_SECONDS
                if preserve_integral:
                    _LOGGER.info(
                        "Domestic Hot Water (DHW) production ended after %.0fs: preserving PID integrals (bumpless hold) while resetting dt and derivative history.",
                        dhw_duration,
                    )
                    self._post_dhw_target_check.update(self._pids.keys())
                else:
                    _LOGGER.info(
                        "Domestic Hot Water (DHW) production ended after prolonged cycle: resetting PID integrals, dt and timestamps for all zones."
                    )
                    self._post_dhw_target_check.clear()
                for p in self._pids.values():
                    p.clear_samples(preserve_integral=preserve_integral)
            elif is_dhw and not self._was_dhw_active:
                self._dhw_started_mono = now_dhw
                self._post_dhw_target_check.clear()
            self._was_dhw_active = is_dhw

            if is_dhw and not zone_frost:
                preserve_integral = (
                    self._dhw_started_mono is not None
                    and (now_dhw - self._dhw_started_mono) <= self.DHW_INTEGRAL_HOLD_MAX_SECONDS
                )
                _LOGGER.debug(
                    "Zone %s: PID frozen, boiler is currently producing Domestic Hot Water (DHW Active, preserve_integral=%s).",
                    entity_id,
                    preserve_integral,
                )
                if entity_id in self._pids:
                    self._pids[entity_id].clear_samples(preserve_integral=preserve_integral)
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "dhw_paused",
                    "weather_ff": 0.0,
                    "smart_stop_offset": 0.0,
                    "window_open": window_open,
                }
                return self.coordinator.demand_aggregator.get_zone_demand(entity_id)

            # Smart Stop: Calculate Effective Target based on learned Inertia
            thermal_model = self._thermal_models[entity_id]
            effective_target = target_temp
            if thermal_model.thermal_inertia > 0.05:
                effective_target = target_temp - thermal_model.thermal_inertia
                # Limit to avoid lowering it too much if inertia is crazy high
                effective_target = max(target_temp - 1.0, effective_target)
            smart_stop_offset = round(target_temp - effective_target, 3)

            tuner = self._autotuners[entity_id]

            if tuner.state != tuner.STATE_COMPLETED and not getattr(tuner, "manual_overrides", None):
                control_mode = "hysteresis"
                # Hysteresis Fallback Mode (Learning phase)
                tolerance = 0.3
                current_demand = self.coordinator.demand_aggregator.get_zone_demand(entity_id)
                if current_temp <= target_temp - tolerance:
                    demand = 100.0
                elif current_temp >= target_temp:
                    demand = 0.0
                else:
                    demand = current_demand  # Keep previous demand inside the hysteresis band
            else:
                control_mode = "smart_pid"
                # Smart PID Mode with Dynamic Ramp-Scaled Smart Stop (0 offset in steady-state)
                pid_ctrl = self._pids[entity_id]
                if entity_id in self._post_dhw_target_check:
                    self._post_dhw_target_check.discard(entity_id)
                    if current_temp >= target_temp:
                        pid_ctrl._pid.integral = 0.0
                if current_temp >= target_temp or effective_target > current_temp:
                    self._smart_stop_bypass.discard(entity_id)
                elif pid_ctrl._pid.integral <= 0.0:
                    # Latch Smart Stop bypass when starting/resuming (e.g. post-DHW) with zero integral
                    # while still below target, preventing 10s chattering as integral turns positive.
                    self._smart_stop_bypass.add(entity_id)
                if entity_id in self._smart_stop_bypass:
                    pid_target = target_temp
                elif thermal_model.thermal_inertia > 0.05:
                    live_slope = getattr(pid_ctrl._pid, "last_slope", None)
                    if isinstance(live_slope, (int, float)) and not isinstance(live_slope, bool) and live_slope > 0.0:
                        ramp_ref = max(thermal_model.heating_rate / 3600.0, 0.5 / 3600.0) if thermal_model.heating_rate > 0.1 else (0.5 / 3600.0)
                        ramp_ratio = min(1.0, max(0.0, live_slope / ramp_ref))
                        dynamic_offset = min(1.0, thermal_model.thermal_inertia) * ramp_ratio
                        pid_target = target_temp - dynamic_offset
                    else:
                        pid_target = target_temp
                else:
                    pid_target = target_temp
                smart_stop_offset = round(target_temp - pid_target, 3)
                demand = pid_ctrl.calc(current_temp, pid_target)

                # Apply Weather Compensation (Feed Forward) ONLY for non-OpenTherm plants
                # For OpenTherm, backend applies weather_curve directly to flow temperature.
                if getattr(self.coordinator, "boiler_mode", None) != MODE_OPENTHERM:
                    try:
                        curve_val = float(self.coordinator.get_persistent_data(KEY_WEATHER_CURVE, 0.0) or 0.0)
                    except (ValueError, TypeError):
                        curve_val = 0.0
                    if curve_val > 0.0 and self.coordinator.weather_sensor_id:
                        weather_state = self.hass.states.get(self.coordinator.weather_sensor_id)
                        if weather_state and weather_state.state not in ("unavailable", "unknown"):
                            try:
                                outdoor_temp = None
                                is_weather_domain = (
                                    str(self.coordinator.weather_sensor_id).startswith("weather.")
                                    or getattr(weather_state, "entity_id", "").startswith("weather.")
                                )
                                if is_weather_domain:
                                    temp_attr = weather_state.attributes.get("temperature") if getattr(weather_state, "attributes", None) else None
                                    if temp_attr is not None:
                                        w_unit = weather_state.attributes.get("temperature_unit") or weather_state.attributes.get("unit_of_measurement")
                                        outdoor_temp = to_celsius(float(temp_attr), w_unit, self.hass)
                                else:
                                    w_unit = weather_state.attributes.get("unit_of_measurement") if getattr(weather_state, "attributes", None) else None
                                    outdoor_temp = to_celsius(float(weather_state.state), w_unit, self.hass)

                                if outdoor_temp is not None:
                                    # Adaptive Curve Calculation (SAT Math)
                                    curve_val = thermal_model.get_weather_multiplier(manual_base_curve=curve_val)

                                    # (Target - OutdoorTemp) * Ke
                                    delta_t = effective_target - outdoor_temp
                                    if delta_t > 0.0 and curve_val > 0.0:
                                        ff_demand = delta_t * curve_val
                                        # Clamp the weather bonus to a max of +40% to avoid it dominating the PID
                                        ff_demand = min(40.0, ff_demand)

                                        # Scale down FF as we approach or exceed effective_target to prevent ghost heating
                                        overheat = current_temp - effective_target
                                        if overheat >= 0:
                                            ff_demand = 0.0
                                        elif overheat > -0.5:
                                            ff_factor = max(0.0, -overheat / 0.5)
                                            ff_demand *= ff_factor

                                        demand = min(100.0, max(0.0, demand + ff_demand))
                                        _LOGGER.debug(
                                            "[%s] SAT Weather Comp: Target=%.1f, Outdoor=%.1f, Ke=%.2f, FF=+%.1f%%, Final=%.1f%%",
                                            entity_id,
                                            effective_target,
                                            outdoor_temp,
                                            curve_val,
                                            ff_demand,
                                            demand,
                                        )
                            except (ValueError, TypeError):
                                pass
        else:
            self._smart_stop_bypass.discard(entity_id)
            self._post_dhw_target_check.discard(entity_id)
            demand = 0.0

        if zone_frost:
            demand = 100.0
            control_mode = "frost_emergency"

        self._last_zone_telemetry[entity_id] = {
            "control_mode": control_mode,
            "weather_ff": round(float(ff_demand), 2),
            "smart_stop_offset": smart_stop_offset,
            "window_open": window_open,
        }
        self.coordinator.demand_aggregator.set_zone_demand(entity_id, demand)

        tuner = self._autotuners[entity_id]
        thermal_model = self._thermal_models[entity_id]
        was_completed = tuner.state == tuner.STATE_COMPLETED
        prev_cycles = len(tuner.completed_cycles)
        if window_open:
            if tuner.state in (tuner.STATE_HEATING, tuner.STATE_COOLING):
                tuner.state = tuner.STATE_IDLE
                tuner.history.clear()
                tuner.cycle_start_time = None
                tuner.cycle_start_temp = None
            if getattr(tuner, "_ramp_active", False) and callable(getattr(tuner, "_reset_ramp", None)):
                tuner._reset_ramp()
        else:
            tuner_update_fn = tuner.update
            try:
                t_params = inspect.signature(tuner_update_fn).parameters
                if "demand" in t_params or any(
                    p.kind == inspect.Parameter.VAR_KEYWORD for p in t_params.values()
                ):
                    tuner_update_fn(
                        current_temp,
                        demand > 0,
                        demand=demand,
                        cooling_rate=thermal_model.cooling_rate,
                    )
                else:
                    tuner_update_fn(current_temp, demand > 0)
            except (ValueError, TypeError):
                tuner_update_fn(current_temp, demand > 0)
        just_completed = not was_completed and tuner.state == tuner.STATE_COMPLETED
        if just_completed or getattr(tuner, "weekly_updated_last_tick", False):
            self._apply_tuner_pid_to_controller(entity_id)
            if callable(getattr(self.coordinator, "async_notify_pid_entities", None)):
                self.coordinator.async_notify_pid_entities()
            if just_completed:
                _LOGGER.info(
                    "Autotuning just completed for %s! Smart PID activated. Kp=%.1f, Ki=%.4f, Kd=%.1f",
                    entity_id,
                    tuner.kp,
                    tuner.ki,
                    tuner.kd,
                )
        if (
            len(tuner.completed_cycles) > prev_cycles
            or just_completed
            or getattr(tuner, "needs_save", False)
        ):
            if not just_completed and len(tuner.completed_cycles) > prev_cycles:
                _LOGGER.info(
                    "Autotuning cycle %d/%d recorded for %s. Saving progress.",
                    len(tuner.completed_cycles),
                    tuner.required_cycles,
                    entity_id,
                )
            await self.async_save_autotuner_states()

        # Feed Thermal Observer (with effective demand gating, open-window protection, and Newton k_loss)
        outdoor_for_thermal = self._get_outdoor_temp() if demand <= 0.0 else None
        model_update_fn = thermal_model.update
        try:
            m_params = inspect.signature(model_update_fn).parameters
            has_varkw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in m_params.values())
            update_kwargs: dict[str, Any] = {}
            if "demand" in m_params or has_varkw:
                update_kwargs["demand"] = demand
            if "window_open" in m_params or has_varkw:
                update_kwargs["window_open"] = window_open
            if "outdoor_temp" in m_params or has_varkw:
                update_kwargs["outdoor_temp"] = outdoor_for_thermal
            model_update_fn(current_temp, demand > 0, **update_kwargs)
        except (ValueError, TypeError):
            model_update_fn(current_temp, demand > 0)

        inertia_event_id = getattr(thermal_model, "last_inertia_event_id", 0)
        if isinstance(inertia_event_id, int) and inertia_event_id > self._last_inertia_event_ids.get(entity_id, 0):
            self._last_inertia_event_ids[entity_id] = inertia_event_id
            rec_fn = getattr(tuner, "record_overshoot", None)
            if callable(rec_fn) and rec_fn(getattr(thermal_model, "last_inertia_sample", 0.0)) is True:
                self._apply_tuner_pid_to_controller(entity_id)
                if callable(getattr(self.coordinator, "async_notify_pid_entities", None)):
                    self.coordinator.async_notify_pid_entities()
                await self.async_save_autotuner_states()

        # Debounced save: avoid writing to disk on every state change (SD card wear)
        if hasattr(self.coordinator, "storage"):
            self.coordinator.debounced_save_thermal_states(self._thermal_models)

        _LOGGER.debug(
            "Zone '%s' Demand updated: %.1f%% (Temp: %s, Target: %s, Mode: %s)",
            entity_id,
            demand,
            current_temp,
            target_temp,
            "PID" if tuner.state == tuner.STATE_COMPLETED else "Hysteresis",
        )
        return demand
