"""Zone Controller for Multizone Thermostat: orchestrates PID, autotuning, thermal model, and weather compensation."""
from __future__ import annotations

from collections.abc import Mapping
import logging
import inspect
import math
import time
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from .const import (
    CONF_ZONE_NAME,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_SENSOR_TIMEOUT,
    CONF_ZONE_EMITTER_TYPE,
    DEFAULT_ZONE_EMITTER_TYPE,
    DEFAULT_SENSOR_TIMEOUT_MIN,
    make_zone_entity_id,
    HVAC_MODE_HEAT,
    HVAC_MODE_COOL,
    ZONE_MODE_BYPASS,
    SOURCE_PRIORITY_ELECTRIC_ONLY,
    SOURCE_PRIORITY_GAS_ONLY,
    SOURCE_PRIORITY_GAS,
    get_climate_target_temperature,
    get_state_temp_unit,
    is_diagnostic_zone,
    to_celsius,
)
from .pid_wrapper import MultizonePID
from .autotune import PassiveAutotuneObserver
from .thermal_model import ThermalObserver
from .protocols import CoordinatorProtocol
from .zone_control import (
    DHW_INTEGRAL_HOLD_MAX_SECONDS,
    check_sensor_freshness,
    compute_heat_pid_target,
    compute_relay_weather_ff,
    detect_zone_actuator_type,
    find_zone_config,
    get_outdoor_temp_c,
    is_zone_window_open,
    update_dhw_hold_transition,
)

_LOGGER = logging.getLogger(__name__)


class ZoneController:
    """Orchestrates PID controllers, autotuning, and thermal models for all zones in heating and cooling modes."""

    DHW_INTEGRAL_HOLD_MAX_SECONDS = DHW_INTEGRAL_HOLD_MAX_SECONDS

    def __init__(self, hass: HomeAssistant, coordinator: CoordinatorProtocol) -> None:
        """Initialize the Zone Controller."""
        self.hass = hass
        self.coordinator = coordinator
        self.zones = coordinator.zones

        # Dual-track PIDs and Autotuners for seasonal optimization (heat vs cool)
        self._pids_heat: dict[str, MultizonePID] = {}
        self._pids_cool: dict[str, MultizonePID] = {}
        self._autotuners_heat: dict[str, PassiveAutotuneObserver] = {}
        self._autotuners_cool: dict[str, PassiveAutotuneObserver] = {}

        self._thermal_models: dict[str, ThermalObserver] = {}
        self._last_seen_temps: dict[str, float] = {}
        self._last_sensor_reports: dict[str, Any] = {}

        for zone in self.zones:
            name = zone.get(CONF_ZONE_NAME)
            if not name:
                continue
            climate_id = make_zone_entity_id(name)
            self._thermal_models[climate_id] = ThermalObserver(climate_id)
            if is_diagnostic_zone(zone):
                continue
            raw_timeout = zone.get(CONF_ZONE_SENSOR_TIMEOUT, DEFAULT_SENSOR_TIMEOUT_MIN)
            timeout_min = float(DEFAULT_SENSOR_TIMEOUT_MIN if raw_timeout is None else raw_timeout)
            sensor_timeout_s = max(0.0, timeout_min * 60.0)
            emitter_type = str(zone.get(CONF_ZONE_EMITTER_TYPE, DEFAULT_ZONE_EMITTER_TYPE) or DEFAULT_ZONE_EMITTER_TYPE).lower()
            # Heating PID & Autotuner
            self._pids_heat[climate_id] = MultizonePID(
                kp=100.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, sensor_timeout=sensor_timeout_s, zone_id=climate_id, action="heat"
            )
            self._autotuners_heat[climate_id] = PassiveAutotuneObserver(
                climate_id, required_cycles=3, mode="heat", emitter_type=emitter_type
            )

            # Cooling PID & Autotuner
            self._pids_cool[climate_id] = MultizonePID(
                kp=100.0, ki=0.0, kd=0.0, out_min=0.0, out_max=100.0, sensor_timeout=sensor_timeout_s, zone_id=climate_id, action="cool"
            )
            self._autotuners_cool[climate_id] = PassiveAutotuneObserver(
                climate_id, required_cycles=3, mode="cool", emitter_type=emitter_type
            )

        # Backward compatibility aliases
        self._pids = self._pids_heat
        self._autotuners = self._autotuners_heat
        self._was_dhw_active: bool = False
        self._dhw_started_mono: float | None = None
        self._post_dhw_target_check: set[str] = set()
        self._smart_stop_bypass: set[str] = set()
        self._last_zone_telemetry: dict[str, dict[str, Any]] = {}
        self._last_inertia_event_ids: dict[str, int] = {}

    def _is_zone_window_open(self, entity_id: str) -> bool:
        """Return True if the zone currently has an open window (bypass state or sensor)."""
        return is_zone_window_open(self.hass, self.coordinator, self.zones, entity_id)

    def _get_outdoor_temp(self) -> float | None:
        """Safely read current outdoor temperature in Celsius if configured and available."""
        return get_outdoor_temp_c(self.hass, self.coordinator)

    def _detect_zone_actuator_type(self, resolved_id: str, active_track: str = "heat") -> str:
        """Infer primary actuator class for telemetry visualization."""
        return detect_zone_actuator_type(self.zones, resolved_id, active_track=active_track)

    def get_zone_demand_attributes(self, entity_id: str) -> dict[str, Any]:
        """Return live PID component breakdown and control telemetry for DemandSensor."""
        resolved_id = self._resolve_zone_id(entity_id)
        telemetry = dict(self._last_zone_telemetry.get(resolved_id, {}))
        active_track = telemetry.get("active_track", "heat")
        control_mode = telemetry.get("control_mode", "idle")
        actuator_type = self._detect_zone_actuator_type(resolved_id, active_track)

        attrs: dict[str, Any] = {
            "control_mode": control_mode,
            "active_track": active_track,
            "actuator_type": actuator_type,
            "weather_ff": telemetry.get("weather_ff", 0.0),
            "smart_stop_offset": telemetry.get("smart_stop_offset", 0.0),
            "window_open": telemetry.get("window_open", False),
        }

        climates_map = getattr(self.coordinator, "_climate_entities", None)
        climate_ent = climates_map.get(resolved_id) if isinstance(climates_map, dict) else None
        pwm_state = getattr(climate_ent, "_local_pwm_state", None) if climate_ent is not None else None
        if not isinstance(pwm_state, bool) and climate_ent is not None:
            sync_mgr = getattr(climate_ent, "_sync_manager", None)
            pwm_state = getattr(sync_mgr, "local_pwm_state", None) if sync_mgr is not None else None
        if isinstance(pwm_state, bool):
            attrs["pwm_output_on"] = pwm_state

        model = self.get_thermal_model(resolved_id) if hasattr(self, "get_thermal_model") else None
        raw_kloss = getattr(model, "k_loss", 0.0) if model is not None else 0.0
        attrs["k_loss"] = round(float(raw_kloss), 5) if isinstance(raw_kloss, (int, float)) and raw_kloss > 0 else 0.0

        if control_mode == "hysteresis":
            attrs["hysteresis_cold_tol"] = 0.3
            attrs["hysteresis_hot_tol"] = 0.3

        pid = self._pids_cool.get(resolved_id) if active_track == "cool" else self._pids_heat.get(resolved_id)
        diag_fn = getattr(pid, "get_diagnostics", None)
        if callable(diag_fn):
            diag = diag_fn()
            if isinstance(diag, dict):
                if control_mode in ("off", "bypass", "sensor_fault"):
                    set_pt = diag.get("pid_target")
                    if climate_ent is not None:
                        tgt = get_climate_target_temperature(climate_ent)
                        if isinstance(tgt, (int, float)) and not isinstance(tgt, bool):
                            set_pt = tgt
                    attrs.update(
                        {
                            "p_term": 0.0,
                            "i_term": 0.0,
                            "d_term": 0.0,
                            "integral_accumulator": 0.0,
                            "error": 0.0,
                            "set_point": set_pt,
                            "raw_output": 0.0,
                            "clamped_output": 0.0,
                            "kp": diag.get("kp"),
                            "ki": diag.get("ki"),
                            "kd": diag.get("kd"),
                        }
                    )
                else:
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
        """Return dict of zone heating PIDs (backward-compatible)."""
        return self._pids_heat

    @property
    def pids_cool(self) -> dict[str, MultizonePID]:
        """Return dict of zone cooling PIDs."""
        return self._pids_cool

    @property
    def autotuners(self) -> dict[str, PassiveAutotuneObserver]:
        """Return dict of zone heating autotuners (backward-compatible)."""
        return self._autotuners_heat

    @property
    def autotuners_cool(self) -> dict[str, PassiveAutotuneObserver]:
        """Return dict of zone cooling autotuners."""
        return self._autotuners_cool

    @property
    def thermal_models(self) -> dict[str, ThermalObserver]:
        """Return dict of zone thermal models."""
        return self._thermal_models

    def _resolve_zone_id(self, climate_id: str) -> str:
        """Resolve an entity ID alias to the canonical zone ID used internally."""
        if climate_id in self._pids_heat:
            return climate_id
        resolver = getattr(self.coordinator, "resolve_zone_id", None)
        if callable(resolver):
            resolved = resolver(climate_id)
            if isinstance(resolved, str) and resolved in self._pids_heat:
                return resolved
        return climate_id

    def get_pid(self, climate_id: str, mode: str = "heat") -> MultizonePID | None:
        """Get PID controller for a zone in specified mode."""
        resolved = self._resolve_zone_id(climate_id)
        if mode == "cool":
            return self._pids_cool.get(resolved)
        return self._pids_heat.get(resolved)

    def get_autotuner(self, climate_id: str, mode: str = "heat") -> PassiveAutotuneObserver | None:
        """Get autotuner for a zone in specified mode."""
        resolved = self._resolve_zone_id(climate_id)
        if mode == "cool":
            return self._autotuners_cool.get(resolved)
        return self._autotuners_heat.get(resolved)

    def get_thermal_model(self, climate_id: str) -> ThermalObserver | None:
        """Get thermal model for a zone."""
        return self._thermal_models.get(self._resolve_zone_id(climate_id))

    def _apply_tuner_pid_to_controller(self, climate_id: str, mode: str = "heat") -> None:
        """Push effective autotuner/manual PID gains to the active MultizonePID."""
        resolved_id = self._resolve_zone_id(climate_id)
        tuner = self._autotuners_cool.get(resolved_id) if mode == "cool" else self._autotuners_heat.get(resolved_id)
        pid = self._pids_cool.get(resolved_id) if mode == "cool" else self._pids_heat.get(resolved_id)
        if not tuner or not pid:
            return
        completed = tuner.state == tuner.STATE_COMPLETED
        overrides = tuner.manual_overrides or {}
        default_kp = 100.0
        kp = tuner.kp if (completed or "Kp" in overrides) else default_kp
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
        mode: str | None = None,
        seed_autotuner: bool = False,
    ) -> bool:
        """Update manual PID overrides, seed learned baseline, or restore autotuner control."""
        resolved_id = self._resolve_zone_id(climate_id)
        track = mode or (
            "cool"
            if str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower() == "cool"
            else "heat"
        )
        tuner = self._autotuners_cool.get(resolved_id) if track == "cool" else self._autotuners_heat.get(resolved_id)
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
        self._apply_tuner_pid_to_controller(resolved_id, mode=track)
        await self.async_save_autotuner_states()
        return True

    async def async_reset_zone_autotuner(
        self,
        climate_id: str,
        keep_manual_overrides: bool = False,
        mode: str | None = None,
    ) -> bool:
        """Reset autotuner cycles and learned PID parameters for a zone."""
        resolved_id = self._resolve_zone_id(climate_id)
        track = mode or (
            "cool"
            if str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower() == "cool"
            else "heat"
        )
        tuner = self._autotuners_cool.get(resolved_id) if track == "cool" else self._autotuners_heat.get(resolved_id)
        pid = self._pids_cool.get(resolved_id) if track == "cool" else self._pids_heat.get(resolved_id)
        if not tuner:
            return False
        tuner.reset(keep_manual_overrides=keep_manual_overrides)
        self._apply_tuner_pid_to_controller(resolved_id, mode=track)
        if pid:
            pid.clear_samples()
        await self.async_save_autotuner_states()
        return True

    async def async_restore_zone_autotuner(
        self,
        climate_id: str,
        keep_manual_overrides: bool = False,
        mode: str | None = None,
    ) -> bool:
        """Restore the pre-reset autotuner state and PID parameters for a zone."""
        resolved_id = self._resolve_zone_id(climate_id)
        track = mode or (
            "cool"
            if str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower() == "cool"
            else "heat"
        )
        tuner = self._autotuners_cool.get(resolved_id) if track == "cool" else self._autotuners_heat.get(resolved_id)
        if not tuner:
            return False
        if not tuner.restore_pre_reset(keep_manual_overrides=keep_manual_overrides):
            return False
        self._apply_tuner_pid_to_controller(resolved_id, mode=track)
        await self.async_save_autotuner_states()
        return True

    def load_state(self, autotune_data: dict[str, Any], thermal_data: dict[str, Any]) -> None:
        """Restore autotuner and thermal model states from persistent storage."""
        if autotune_data and isinstance(autotune_data, dict):
            # Check for dual-track seasonal format {"heat": {...}, "cool": {...}} vs legacy flat dict
            if "heat" in autotune_data or "cool" in autotune_data:
                heat_data = autotune_data.get("heat", {})
                cool_data = autotune_data.get("cool", {})
            else:
                heat_data = autotune_data
                cool_data = {}

            # Restore heating autotuners
            if isinstance(heat_data, dict):
                for climate_id, tuner in self._autotuners_heat.items():
                    if climate_id in heat_data:
                        tuner.load_state(heat_data[climate_id])
                        if tuner.state == tuner.STATE_COMPLETED or tuner.manual_overrides:
                            self._apply_tuner_pid_to_controller(climate_id, mode="heat")
                            _LOGGER.info(
                                "Restored Smart Heating PID for %s: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                                climate_id, tuner.kp, tuner.ki, tuner.kd,
                            )

            # Restore cooling autotuners
            if isinstance(cool_data, dict):
                for climate_id, tuner in self._autotuners_cool.items():
                    if climate_id in cool_data:
                        tuner.load_state(cool_data[climate_id])
                        if tuner.state == tuner.STATE_COMPLETED or tuner.manual_overrides:
                            self._apply_tuner_pid_to_controller(climate_id, mode="cool")
                            _LOGGER.info(
                                "Restored Smart Cooling PID for %s: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                                climate_id, tuner.kp, tuner.ki, tuner.kd,
                            )

        if thermal_data and isinstance(thermal_data, dict):
            for climate_id, model in self._thermal_models.items():
                if climate_id in thermal_data:
                    model.load_state(thermal_data[climate_id])
                    _LOGGER.info(
                        "Restored Thermal Model for %s: Heating=%.2f, Cooling=%.2f, Inertia=%.2f",
                        climate_id, model.heating_rate, model.cooling_rate, model.thermal_inertia,
                    )

    async def async_save_autotuner_states(self) -> None:
        """Save autotuner learning progress to storage."""
        storage = getattr(self.coordinator, "storage", None)
        if storage is not None:
            await storage.async_save_autotuner_states(self._autotuners_heat, self._autotuners_cool)

    async def async_save_thermal_states(self) -> None:
        """Save thermal model learning progress to storage."""
        storage = getattr(self.coordinator, "storage", None)
        if storage is not None:
            await storage.async_save_thermal_states(self._thermal_models)

    def _get_solar_offset(self) -> float:
        """Return solar overheat offset in °C when solar surplus & energy management are active."""
        c = self.coordinator
        energy_mgr = getattr(c, "energy_manager", None)
        is_solar_surplus = getattr(c, "solar_surplus", False) is True
        if not is_solar_surplus and energy_mgr is not None:
            surplus_fn = getattr(energy_mgr, "is_solar_surplus", None)
            is_solar_surplus = callable(surplus_fn) and surplus_fn() is True
        energy_mgmt = (
            getattr(c, "enable_energy_management", False) is True
            or getattr(c, "energy_management_enabled", False) is True
        )
        if not (is_solar_surplus and energy_mgmt):
            return 0.0
        if energy_mgr is not None and callable(getattr(energy_mgr, "get_heat_source_priority", None)):
            try:
                prio = energy_mgr.get_heat_source_priority()
                if prio in (SOURCE_PRIORITY_GAS_ONLY, SOURCE_PRIORITY_GAS):
                    return 0.0
            except AttributeError:
                pass
        raw_offset = getattr(c, "solar_overheat_offset", None)
        if (not isinstance(raw_offset, (int, float)) or isinstance(raw_offset, bool)) and energy_mgr is not None:
            raw_offset = getattr(energy_mgr, "solar_overheat_offset", None)
        if isinstance(raw_offset, (int, float)) and not isinstance(raw_offset, bool):
            return float(raw_offset)
        return 0.0

    def update_diagnostic_zone(self, entity_id: str) -> None:
        """Update ThermalObserver passively from temp_sensor for a diagnostic_only zone."""
        entity_id = self._resolve_zone_id(entity_id)
        zone_conf = next(
            (
                z for z in (self.zones or [])
                if isinstance(z, dict)
                and (z.get("climate_id") == entity_id or make_zone_entity_id(z.get(CONF_ZONE_NAME, "")) == entity_id)
            ),
            None,
        )
        if not zone_conf or not is_diagnostic_zone(zone_conf):
            return
        thermal = self._thermal_models.get(entity_id)
        if thermal is None:
            return
        sensor_id = zone_conf.get(CONF_ZONE_TEMP_SENSOR)
        states_obj = getattr(self.hass, "states", None)
        if not sensor_id or sensor_id == "none" or states_obj is None:
            return
        s_state = states_obj.get(sensor_id)
        raw_val = getattr(s_state, "state", None) if s_state is not None else None
        if raw_val in (None, STATE_UNAVAILABLE, STATE_UNKNOWN, "unavailable", "unknown"):
            return
        try:
            temp_c = to_celsius(float(raw_val), get_state_temp_unit(s_state), self.hass)
        except (ValueError, TypeError):
            return
        if not math.isfinite(temp_c):
            return
        self._last_seen_temps[entity_id] = temp_c
        reported = getattr(s_state, "last_reported", None) or getattr(s_state, "last_updated", None)
        if reported is not None:
            self._last_sensor_reports[entity_id] = reported
        thermal.update(
            current_temp=temp_c,
            is_heating=False,
            demand=0.0,
            outdoor_temp=self._get_outdoor_temp(),
            window_open=self._is_zone_window_open(entity_id),
        )

    async def _async_evaluate_heat_demand(
        self,
        entity_id: str,
        current_temp: float,
        target_temp: float,
        hvac_mode: str,
        window_open: bool,
        zone_frost: bool,
        diag: Any,
    ) -> tuple[float, str, float, float, float | None]:
        """Stage 1 (HEAT): fault/DHW gates, Smart Stop PID target, and relay weather feed-forward."""
        is_faulty = diag.has_critical_sensor_fault(entity_id) if diag is not None else False
        if is_faulty and zone_frost:
            self._last_zone_telemetry[entity_id] = {
                "control_mode": "frost_emergency",
                "active_track": "heat",
                "weather_ff": 0.0,
                "smart_stop_offset": 0.0,
                "window_open": window_open,
            }
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 100.0)
            return 100.0, "frost_emergency", 0.0, 0.0, 100.0
        if is_faulty:
            _LOGGER.warning(
                "Zone %s: Heating demand forced to 0%% due to critical sensor fault/low battery",
                entity_id,
            )
            self._smart_stop_bypass.discard(entity_id)
            self._post_dhw_target_check.discard(entity_id)
            self._pids_heat[entity_id].clear_samples()
            self._pids_cool[entity_id].clear_samples()
            tm = self._thermal_models[entity_id]
            tm._is_heating = False
            tm._is_cooling_active = False
            tm._shutdown_time = None
            ht = self._autotuners_heat[entity_id]
            if ht.state != ht.STATE_COMPLETED:
                ht.state = ht.STATE_IDLE
            self._last_zone_telemetry[entity_id] = {
                "control_mode": "sensor_fault",
                "active_track": "heat",
                "weather_ff": 0.0,
                "smart_stop_offset": 0.0,
                "window_open": window_open,
            }
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 0.0)
            return 0.0, "sensor_fault", 0.0, 0.0, 0.0

        is_dhw = bool(getattr(self.coordinator, "is_dhw_active", False))
        now_dhw = time.monotonic()
        self._was_dhw_active, self._dhw_started_mono = update_dhw_hold_transition(
            self._was_dhw_active,
            is_dhw,
            self._dhw_started_mono,
            now_dhw,
            self._pids_heat,
            self._post_dhw_target_check,
            max_hold_s=self.DHW_INTEGRAL_HOLD_MAX_SECONDS,
        )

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
            if entity_id in self._pids_heat:
                self._pids_heat[entity_id].clear_samples(preserve_integral=preserve_integral)
            # Electric Split AC units remain operational during boiler DHW production
            split_mgr_dhw = getattr(self.coordinator, "split_manager", None)
            if split_mgr_dhw is not None and split_mgr_dhw.has_split(entity_id) is True:
                energy_mgr_dhw = getattr(self.coordinator, "energy_manager", None)
                surplus_dhw = False
                if energy_mgr_dhw is not None:
                    surplus_fn_dhw = getattr(energy_mgr_dhw, "is_solar_surplus", None)
                    surplus_dhw = bool(surplus_fn_dhw()) if callable(surplus_fn_dhw) else (surplus_fn_dhw is True)
                try:
                    coro_dhw = split_mgr_dhw.async_update_zone_split(
                        climate_id=entity_id,
                        current_temp=current_temp,
                        target_temp=target_temp,
                        zone_hvac_mode=hvac_mode,
                        solar_surplus=surplus_dhw,
                    )
                    if inspect.iscoroutine(coro_dhw):
                        await coro_dhw
                except AttributeError:
                    pass
            tm = self._thermal_models[entity_id]
            ht = self._autotuners_heat[entity_id]
            if not window_open and ht.state == ht.STATE_COMPLETED and getattr(ht, "_ramp_active", False):
                ht._reset_ramp()
            split_heating_dhw = bool(
                split_mgr_dhw is not None
                and split_mgr_dhw.has_split(entity_id) is True
                and split_mgr_dhw.is_split_active(entity_id) is True
            )
            tm.update(current_temp, split_heating_dhw, hvac_mode=hvac_mode, demand=0.0, window_open=window_open)
            self._last_zone_telemetry[entity_id] = {
                "control_mode": "dhw_paused",
                "active_track": "heat",
                "weather_ff": 0.0,
                "smart_stop_offset": 0.0,
                "window_open": window_open,
            }
            cur_dem = self.coordinator.demand_aggregator.get_zone_demand(entity_id)
            return cur_dem, "dhw_paused", 0.0, 0.0, cur_dem

        # Smart Stop: Calculate Effective Target based on learned Inertia
        thermal_model = self._thermal_models[entity_id]
        target = target_temp
        if getattr(self.coordinator, "enable_heat_pump", False) is True:
            target += self._get_solar_offset()

        effective_target = target
        if thermal_model.thermal_inertia > 0.05:
            effective_target = max(target - 1.0, target - thermal_model.thermal_inertia)
        smart_stop_offset = round(target - effective_target, 3)
        ff_demand = 0.0

        tuner = self._autotuners_heat[entity_id]
        if tuner.state != tuner.STATE_COMPLETED and not getattr(tuner, "manual_overrides", None):
            control_mode = "hysteresis"
            tolerance = 0.3
            current_demand = self.coordinator.demand_aggregator.get_zone_demand(entity_id)
            if current_temp <= target - tolerance:
                demand = 100.0
            elif current_temp >= target:
                demand = 0.0
            else:
                demand = current_demand
        else:
            control_mode = "smart_pid"
            pid_ctrl = self._pids_heat[entity_id]
            pid_target, smart_stop_offset = compute_heat_pid_target(
                entity_id,
                target,
                effective_target,
                current_temp,
                thermal_model,
                pid_ctrl,
                self._post_dhw_target_check,
                self._smart_stop_bypass,
            )
            demand = pid_ctrl.calc(current_temp, pid_target)
            ff_demand = compute_relay_weather_ff(
                self.hass,
                self.coordinator,
                thermal_model,
                current_temp,
                effective_target,
            )
            if ff_demand > 0.0:
                demand = min(100.0, max(0.0, demand + ff_demand))

        return demand, control_mode, ff_demand, smart_stop_offset, None

    def _evaluate_cool_demand(
        self,
        entity_id: str,
        current_temp: float,
        target_temp: float,
        window_open: bool,
        zone_frost: bool,
        diag: Any,
    ) -> tuple[float, str, float | None]:
        """Stage 1 (COOL): fault gates and hysteresis/PID cooling demand."""
        is_faulty = diag.has_critical_sensor_fault(entity_id) if diag is not None else False
        if is_faulty and zone_frost:
            self._last_zone_telemetry[entity_id] = {
                "control_mode": "frost_emergency",
                "active_track": "heat",
                "weather_ff": 0.0,
                "smart_stop_offset": 0.0,
                "window_open": window_open,
            }
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 100.0)
            return 100.0, "frost_emergency", 100.0
        if is_faulty:
            _LOGGER.warning(
                "Zone %s: Cooling demand forced to 0%% due to critical sensor fault/low battery",
                entity_id,
            )
            self._smart_stop_bypass.discard(entity_id)
            self._pids_heat[entity_id].clear_samples()
            self._pids_cool[entity_id].clear_samples()
            tm = self._thermal_models[entity_id]
            tm._is_heating = False
            tm._is_cooling_active = False
            tm._shutdown_time = None
            ct = self._autotuners_cool[entity_id]
            if ct.state != ct.STATE_COMPLETED:
                ct.state = ct.STATE_IDLE
            self._last_zone_telemetry[entity_id] = {
                "control_mode": "sensor_fault",
                "active_track": "cool",
                "weather_ff": 0.0,
                "smart_stop_offset": 0.0,
                "window_open": window_open,
            }
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 0.0)
            return 0.0, "sensor_fault", 0.0

        target = target_temp
        c = self.coordinator
        if (
            getattr(c, "enable_heat_pump", False) is True
            and getattr(c, "heat_pump_cooling", False) is True
        ):
            target -= self._get_solar_offset()

        effective_target = target
        tuner = self._autotuners_cool[entity_id]
        if tuner.state != tuner.STATE_COMPLETED and not getattr(tuner, "manual_overrides", None):
            control_mode = "hysteresis"
            tolerance = 0.3
            current_demand = self.coordinator.demand_aggregator.get_zone_demand(entity_id)
            if current_temp >= effective_target + tolerance:
                demand = 100.0
            elif current_temp <= effective_target:
                demand = 0.0
            else:
                demand = current_demand
        else:
            control_mode = "smart_pid"
            demand = self._pids_cool[entity_id].calc(current_temp, effective_target)
        return demand, control_mode, None

    async def _async_apply_post_demand_gates(
        self,
        entity_id: str,
        demand: float,
        current_temp: float,
        target_temp: float,
        hvac_mode: str,
        zone_frost: bool,
    ) -> tuple[float, float, Any]:
        """Stage 2: room split coordination, electric-only priority, and cross-mode/cooling guards."""
        split_mgr = getattr(self.coordinator, "split_manager", None)
        if split_mgr is not None and split_mgr.has_split(entity_id) is True:
            energy_mgr = getattr(self.coordinator, "energy_manager", None)
            solar_surplus = False
            if energy_mgr is not None:
                surplus_fn = getattr(energy_mgr, "is_solar_surplus", None)
                solar_surplus = bool(surplus_fn()) if callable(surplus_fn) else (surplus_fn is True)

            try:
                coro = split_mgr.async_update_zone_split(
                    climate_id=entity_id,
                    current_temp=current_temp,
                    target_temp=target_temp,
                    zone_hvac_mode=hvac_mode,
                    solar_surplus=solar_surplus,
                )
                if inspect.iscoroutine(coro):
                    await coro
            except AttributeError:
                pass

            try:
                if split_mgr.should_suppress_hydronic_demand(entity_id) is True:
                    demand = 0.0
                    _LOGGER.debug(
                        "[%s] Hydronic demand suppressed to 0.0%% (split is actively conditioning zone)",
                        entity_id,
                    )
            except AttributeError:
                pass

        if hvac_mode == HVAC_MODE_HEAT:
            energy_mgr = getattr(self.coordinator, "energy_manager", None)
            if energy_mgr is not None:
                try:
                    if energy_mgr.get_heat_source_priority() == SOURCE_PRIORITY_ELECTRIC_ONLY:
                        if not bool(getattr(self.coordinator, "enable_heat_pump", False)):
                            demand = 0.0
                            _LOGGER.debug(
                                "[%s] Hydronic boiler demand forced to 0.0%% (Heat source priority is electric_only and no central heat pump)",
                                entity_id,
                            )
                except AttributeError:
                    pass

        master_mode_raw = getattr(self.coordinator, "master_hvac_mode", None)
        master_mode_str = master_mode_raw.lower() if isinstance(master_mode_raw, str) else None

        if hvac_mode == HVAC_MODE_HEAT and master_mode_str == HVAC_MODE_COOL and not zone_frost:
            demand = 0.0

        raw_zone_demand = demand
        if hvac_mode == HVAC_MODE_COOL:
            hp_cooling = bool(
                getattr(self.coordinator, "enable_heat_pump", False)
                and getattr(self.coordinator, "heat_pump_cooling", True)
            )
            policy = getattr(self.coordinator, "cooling_policy", None)
            hyd_cool_allowed = True
            if policy is not None and callable(getattr(policy, "can_zone_hydronic_cool", None)):
                res_hc = policy.can_zone_hydronic_cool(entity_id)
                if isinstance(res_hc, bool):
                    hyd_cool_allowed = res_hc
            if (
                not hp_cooling
                or not hyd_cool_allowed
                or (master_mode_str is not None and master_mode_str != HVAC_MODE_COOL)
            ):
                demand = 0.0

        return demand, raw_zone_demand, split_mgr

    async def _async_update_learning_and_thermal(
        self,
        entity_id: str,
        current_temp: float,
        demand: float,
        raw_zone_demand: float,
        hvac_mode: str,
        zone_mode: str,
        window_open: bool,
        zone_frost: bool,
        split_mgr: Any,
    ) -> None:
        """Stage 3: autotuner learning, ThermalObserver update, inertia overshoot, and persistence."""
        thermal_model = self._thermal_models[entity_id]
        split_active_now = False
        if split_mgr is not None and split_mgr.has_split(entity_id) is True:
            sp_act = split_mgr.is_split_active(entity_id)
            split_active_now = sp_act if isinstance(sp_act, bool) else (raw_zone_demand > 0.0)
        effective_conditioning = (demand > 0) or split_active_now

        if hvac_mode in (HVAC_MODE_HEAT, HVAC_MODE_COOL) and (zone_mode != ZONE_MODE_BYPASS or zone_frost):
            track_mode = "cool" if hvac_mode == HVAC_MODE_COOL else "heat"
            tuner = self._autotuners_cool[entity_id] if track_mode == "cool" else self._autotuners_heat[entity_id]
            other_tuner = self._autotuners_heat[entity_id] if track_mode == "cool" else self._autotuners_cool[entity_id]
            if other_tuner.state in (other_tuner.STATE_HEATING, other_tuner.STATE_COOLING):
                other_tuner.state = other_tuner.STATE_IDLE
                other_tuner.history.clear()
                other_tuner.cycle_start_time = None
                other_tuner.cycle_start_temp = None
            if getattr(other_tuner, "_ramp_active", False) and callable(getattr(other_tuner, "_reset_ramp", None)):
                other_tuner._reset_ramp()

            was_completed = tuner.state == tuner.STATE_COMPLETED
            prev_cycles = len(tuner.completed_cycles)
            cooling_rate_val = thermal_model.cooling_rate if thermal_model else 0.0
            if window_open:
                if tuner.state in (tuner.STATE_HEATING, tuner.STATE_COOLING):
                    tuner.state = tuner.STATE_IDLE
                    tuner.history.clear()
                    tuner.cycle_start_time = None
                    tuner.cycle_start_temp = None
                if getattr(tuner, "_ramp_active", False) and callable(getattr(tuner, "_reset_ramp", None)):
                    tuner._reset_ramp()
            else:
                tuner.update(
                    current_temp,
                    demand > 0,
                    demand=demand,
                    cooling_rate=cooling_rate_val,
                )
            just_completed = not was_completed and tuner.state == tuner.STATE_COMPLETED
            if just_completed or tuner.weekly_updated_last_tick:
                self._apply_tuner_pid_to_controller(entity_id, mode=track_mode)
                try:
                    self.coordinator.async_notify_pid_entities()
                except AttributeError:
                    pass
                if just_completed:
                    _LOGGER.info(
                        "%s Autotuning completed for %s! Smart PID activated. Kp=%.1f, Ki=%.4f, Kd=%.1f",
                        "Cooling" if track_mode == "cool" else "Heating",
                        entity_id,
                        tuner.kp,
                        tuner.ki,
                        tuner.kd,
                    )
            if len(tuner.completed_cycles) > prev_cycles or just_completed or tuner.needs_save:
                if not just_completed and len(tuner.completed_cycles) > prev_cycles:
                    _LOGGER.info(
                        "%s Autotuning cycle %d/%d recorded for %s. Saving progress.",
                        "Cooling" if track_mode == "cool" else "Heating",
                        len(tuner.completed_cycles),
                        tuner.required_cycles,
                        entity_id,
                    )
                await self.async_save_autotuner_states()
        else:
            any_saved = False
            for t in (self._autotuners_heat[entity_id], self._autotuners_cool[entity_id]):
                if window_open:
                    if t.state in (t.STATE_HEATING, t.STATE_COOLING):
                        t.state = t.STATE_IDLE
                        t.history.clear()
                        t.cycle_start_time = None
                        t.cycle_start_temp = None
                    if getattr(t, "_ramp_active", False) and callable(getattr(t, "_reset_ramp", None)):
                        t._reset_ramp()
                elif t.state != t.STATE_IDLE:
                    t.update(
                        current_temp,
                        False,
                        demand=0.0,
                        cooling_rate=thermal_model.cooling_rate if thermal_model else 0.0,
                        allow_weekly_update=False,
                    )
                    if getattr(t, "needs_save", False):
                        any_saved = True
            if any_saved:
                await self.async_save_autotuner_states()

        outdoor_for_thermal = self._get_outdoor_temp() if not effective_conditioning else None
        thermal_model.update(
            current_temp,
            effective_conditioning,
            hvac_mode=hvac_mode,
            demand=demand if demand > 0 else (100.0 if split_active_now else 0.0),
            window_open=window_open,
            outdoor_temp=outdoor_for_thermal,
        )

        inertia_event_id = getattr(thermal_model, "last_inertia_event_id", 0)
        if isinstance(inertia_event_id, int) and inertia_event_id > self._last_inertia_event_ids.get(entity_id, 0):
            self._last_inertia_event_ids[entity_id] = inertia_event_id
            heat_tuner = self._autotuners_heat.get(entity_id)
            rec_fn = getattr(heat_tuner, "record_overshoot", None)
            if callable(rec_fn) and rec_fn(getattr(thermal_model, "last_inertia_sample", 0.0)) is True:
                self._apply_tuner_pid_to_controller(entity_id, mode="heat")
                try:
                    self.coordinator.async_notify_pid_entities()
                except AttributeError:
                    pass
                await self.async_save_autotuner_states()

        if getattr(self.coordinator, "storage", None) is not None:
            self.coordinator.debounced_save_thermal_states(self._thermal_models)

    async def async_update_zone(self, entity_id: str, new_state: Any) -> float:
        """Calculate and update PID demand, autotuner and thermal model for a zone in HEAT or COOL mode."""
        entity_id = self._resolve_zone_id(entity_id)
        zone_conf = find_zone_config(self.zones, entity_id)
        if zone_conf is not None and is_diagnostic_zone(zone_conf):
            self.update_diagnostic_zone(entity_id)
            self.coordinator.demand_aggregator.set_zone_demand(entity_id, 0.0)
            return 0.0

        diag = getattr(self.coordinator, "plant_diagnostics", None)
        frost_mgr = getattr(self.coordinator, "frost_manager", None)
        zone_frost = bool(
            frost_mgr is not None
            and callable(getattr(frost_mgr, "is_zone_in_frost_emergency", None))
            and frost_mgr.is_zone_in_frost_emergency(entity_id) is True
        )
        anti_seize_mgr = getattr(self.coordinator, "anti_seize_manager", None)
        zone_anti_seize = bool(anti_seize_mgr is not None and getattr(anti_seize_mgr, "is_running", False) is True)

        if zone_anti_seize and not zone_frost:
            zone_conf_as = find_zone_config(self.zones, entity_id)
            if zone_conf_as is None or (
                not is_diagnostic_zone(zone_conf_as)
                and zone_conf_as.get("split_role") not in ("cooling_only",)
                and not zone_conf_as.get("cooling_only")
            ):
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "anti_seize",
                    "active_track": "heat",
                    "weather_ff": 0.0,
                    "smart_stop_offset": 0.0,
                    "window_open": self._is_zone_window_open(entity_id),
                }
                self.coordinator.demand_aggregator.set_zone_demand(entity_id, 100.0)
                return 100.0

        def _handle_invalid_temp() -> float:
            if zone_frost:
                self._last_zone_telemetry[entity_id] = {
                    "control_mode": "frost_emergency",
                    "active_track": "heat",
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
        is_map = isinstance(attrs, Mapping)
        current_temp = attrs.get("current_temperature") if is_map else None
        target_temp = attrs.get("temperature") if is_map else None
        st_unit = (attrs.get("temperature_unit") or attrs.get("unit_of_measurement")) if is_map else None

        if current_temp is None or target_temp is None:
            return _handle_invalid_temp()
        try:
            current_temp = to_celsius(float(current_temp), st_unit, self.hass)
            target_temp = to_celsius(float(target_temp), st_unit, self.hass)
        except (ValueError, TypeError):
            return _handle_invalid_temp()
        if not math.isfinite(current_temp) or not math.isfinite(target_temp):
            return _handle_invalid_temp()

        if entity_id not in self._thermal_models or entity_id not in self._pids_heat:
            _LOGGER.warning(
                "Unknown zone entity '%s' not registered in thermal models or PIDs. Unable to calculate demand.",
                entity_id,
            )
            return 0.0

        if check_sensor_freshness(
            self.hass,
            self.coordinator,
            self.zones,
            entity_id,
            current_temp,
            new_state,
            self._last_seen_temps,
            self._last_sensor_reports,
        ):
            self._pids_heat[entity_id].update_sensor_timestamp()
            self._pids_cool[entity_id].update_sensor_timestamp()

        hvac_mode = new_state.state
        zone_mode = self.coordinator.zone_manager.get_zone_mode(entity_id)
        window_open = self._is_zone_window_open(entity_id)
        active_track = "cool" if hvac_mode == HVAC_MODE_COOL else "heat"
        control_mode = (
            "bypass"
            if zone_mode == ZONE_MODE_BYPASS
            else ("off" if hvac_mode not in (HVAC_MODE_HEAT, HVAC_MODE_COOL) else "hysteresis")
        )
        ff_demand = 0.0
        smart_stop_offset = 0.0
        demand = 0.0

        if (zone_mode == ZONE_MODE_BYPASS and not zone_frost and not zone_anti_seize) or hvac_mode not in (
            HVAC_MODE_HEAT,
            HVAC_MODE_COOL,
        ):
            self._smart_stop_bypass.discard(entity_id)
            self._post_dhw_target_check.discard(entity_id)
            self._pids_heat[entity_id].clear_samples()
            self._pids_cool[entity_id].clear_samples()
            demand = 0.0
        elif hvac_mode == HVAC_MODE_HEAT:
            demand, control_mode, ff_demand, smart_stop_offset, early = await self._async_evaluate_heat_demand(
                entity_id, current_temp, target_temp, hvac_mode, window_open, zone_frost, diag
            )
            if early is not None:
                return early
        elif hvac_mode == HVAC_MODE_COOL:
            demand, control_mode, early = self._evaluate_cool_demand(
                entity_id, current_temp, target_temp, window_open, zone_frost, diag
            )
            if early is not None:
                return early

        demand, raw_zone_demand, split_mgr = await self._async_apply_post_demand_gates(
            entity_id, demand, current_temp, target_temp, hvac_mode, zone_frost
        )

        if zone_frost:
            demand = 100.0
            control_mode = "frost_emergency"
            active_track = "heat"

        self._last_zone_telemetry[entity_id] = {
            "control_mode": control_mode,
            "active_track": active_track,
            "weather_ff": round(float(ff_demand), 2),
            "smart_stop_offset": smart_stop_offset,
            "window_open": window_open,
        }
        self.coordinator.demand_aggregator.set_zone_demand(entity_id, demand)

        await self._async_update_learning_and_thermal(
            entity_id,
            current_temp,
            demand,
            raw_zone_demand,
            hvac_mode,
            zone_mode,
            window_open,
            zone_frost,
            split_mgr,
        )

        active_tuner = self._autotuners_cool[entity_id] if hvac_mode == HVAC_MODE_COOL else self._autotuners_heat[entity_id]
        _LOGGER.debug(
            "Zone '%s' Demand updated: %.1f%% (Temp: %s, Target: %s, Mode: %s, Track: %s)",
            entity_id,
            demand,
            current_temp,
            target_temp,
            "PID" if active_tuner.state == active_tuner.STATE_COMPLETED else "Hysteresis",
            hvac_mode,
        )
        return demand
