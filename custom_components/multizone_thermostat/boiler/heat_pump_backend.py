from __future__ import annotations
import math

from .flow_curve import (
    create_flow_curve_for_emitter,
    EMITTER_RADIATOR,
    EMITTER_UNDERFLOOR,
    EMITTER_FANCOIL,
    UNDERFLOOR_MAX_FLOW_TEMP,
)
"""Central Heat Pump (PDC) Backend for Multizone Thermostat (Phase 11).

Single Responsibility: Drives the centralized hydronic Heat Pump (via HA Climate entity,
Switch / SG-Ready relay, or OpenTherm/Number flow temperature modulation) in both
Heating and Reversible Cooling modes.
"""

from collections.abc import Mapping
import logging
import time
from typing import Any

from homeassistant.core import HomeAssistant
from .base import BoilerBackend
from .valve_readiness import evaluate_trvs_ready
from ..const import (
    HP_TYPE_CLIMATE,
    HP_TYPE_SWITCH,
    HP_TYPE_OPENTHERM,
    HVAC_MODE_HEAT,
    HVAC_MODE_COOL,
    HVAC_MODE_OFF,
    KEY_FROST_FLOW_TEMP,
    DEFAULT_FROST_FLOW_TEMP,
    to_celsius,
    zone_calls_central_plant,
    from_celsius,
    KEY_HP_MIN_CYCLE_ON,
    KEY_HP_MIN_CYCLE_OFF,
    DEFAULT_HP_MIN_CYCLE_ON,
    DEFAULT_HP_MIN_CYCLE_OFF,
    SPLIT_ROLE_COOLING_ONLY,
    get_climate_current_temperature,
    make_zone_entity_id,
)

HP_TYPE_WATER_HEATER = "water_heater"

_LOGGER = logging.getLogger(__name__)


class CentralHeatPumpBackend(BoilerBackend):
    """Handles centralized hydronic Heat Pump (PDC) actuation."""

    is_modulating: bool = True

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: Any,
        hp_type: str,
        hp_entity: str | None,
        min_temp: float = 25.0,
        max_temp: float = 55.0,
        ch_switch: str | None = None,
        reversible_cooling: bool = True,
        cool_min_temp: float = 7.0,
        cool_max_temp: float = 18.0,
        valve_delay: int = 0,
    ) -> None:
        """Initialize Central Heat Pump backend."""
        self.hass = hass
        self.coordinator = coordinator
        self.hp_type = hp_type or HP_TYPE_CLIMATE
        self.hp_entity = hp_entity
        self.min_temp = float(min_temp if min_temp is not None else 25.0)
        self.max_temp = float(max_temp if max_temp is not None else 55.0)
        self.cool_min_temp = float(cool_min_temp if cool_min_temp is not None else 7.0)
        self.cool_max_temp = float(cool_max_temp if cool_max_temp is not None else 18.0)
        self.valve_delay = int(valve_delay)
        self.ch_switch = ch_switch
        self.reversible_cooling = bool(reversible_cooling)
        self._status_reason = "INIT"
        self._last_state_on: bool | None = None
        self._trv_wait_start: float | None = None
        self._valve_delay_start: float | None = None
        # Anti-short-cycle guards (L3 / ORACLE-3)
        raw_on = (
            self.coordinator.get_persistent_data(KEY_HP_MIN_CYCLE_ON, None)
            if hasattr(self.coordinator, "get_persistent_data")
            else None
        )
        if raw_on is None or not isinstance(raw_on, (int, float, str)) or isinstance(raw_on, bool):
            raw_on = getattr(self.coordinator, "hp_min_cycle_on", None)
        if raw_on is None or not isinstance(raw_on, (int, float, str)) or isinstance(raw_on, bool):
            raw_on = getattr(self.coordinator, "_min_cycle_on", 0.0)
        self.min_cycle_on: float = self._to_seconds(raw_on)

        raw_off = (
            self.coordinator.get_persistent_data(KEY_HP_MIN_CYCLE_OFF, None)
            if hasattr(self.coordinator, "get_persistent_data")
            else None
        )
        if raw_off is None or not isinstance(raw_off, (int, float, str)) or isinstance(raw_off, bool):
            raw_off = getattr(self.coordinator, "hp_min_cycle_off", None)
        if raw_off is None or not isinstance(raw_off, (int, float, str)) or isinstance(raw_off, bool):
            raw_off = getattr(self.coordinator, "_min_cycle_off", 0.0)
        self.min_cycle_off: float = self._to_seconds(raw_off)
        self._last_switch_time: float = 0.0
        self._current_running_state: bool = False
        self._current_running_mode: str | None = None
        self._running_state_synced: bool = False

    @staticmethod
    def _to_seconds(val: Any) -> float:
        """Convert minutes to seconds if > 0 and <= 60.0, else return seconds clamped to >= 0."""
        if isinstance(val, bool) or val is None:
            return 0.0
        if not isinstance(val, (int, float, str)):
            return 0.0
        try:
            f_val = float(val)
        except (ValueError, TypeError):
            return 0.0
        if math.isnan(f_val) or math.isinf(f_val):
            return 0.0
        if 0.0 < f_val <= 60.0:
            return f_val * 60.0
        return max(0.0, f_val)

    def _get_state(self, entity_id: str | None) -> Any | None:
        """Safely retrieve an entity state from Home Assistant."""
        if not entity_id or not self.hass or not self.hass.states:
            return None
        return self.hass.states.get(entity_id)

    @staticmethod
    def _get_attrs(st: Any) -> Mapping[str, Any]:
        """Safely extract state attributes mapping."""
        if st is None:
            return {}
        try:
            attrs = st.attributes
            return attrs if isinstance(attrs, Mapping) else {}
        except AttributeError:
            return {}

    def _is_currently_on(self, entity_id: str | None = None) -> bool:
        """Check if target entity is currently considered ON."""
        ent = entity_id or self.hp_entity
        st = self._get_state(ent)
        if not st or st.state in ("unavailable", "unknown", "off", None):
            return False
        domain = ent.split(".")[0] if "." in ent else self.hp_type
        if domain == "switch":
            return st.state == "on"
        if domain in ("number", "input_number"):
            try:
                val = float(st.state)
                min_attr = self._get_attrs(st).get("min")
                min_val = float(min_attr) if min_attr is not None else 0.0
                return val > min_val
            except (ValueError, TypeError):
                return False
        if domain == "climate":
            return st.state not in (HVAC_MODE_OFF, "off")
        if domain == "water_heater":
            return st.state != "off"
        return st.state not in ("off", "0", "0.0")

    def set_valve_delay(self, value: int | float) -> None:
        """Set valve delay in seconds."""
        self.valve_delay = int(value)

    def set_min_cycle_on(self, minutes: float) -> None:
        """Set min cycle ON time for heat pump compressor."""
        self.min_cycle_on = self._to_seconds(minutes)

    def set_min_cycle_off(self, minutes: float) -> None:
        """Set min cycle OFF time for heat pump compressor."""
        self.min_cycle_off = self._to_seconds(minutes)

    @property
    def status_reason(self) -> str:
        """Return the current status reason."""
        return self._status_reason

    @property
    def is_in_hold_on(self) -> bool:
        """Return True while heat pump anti-short-cycling is holding the compressor ON."""
        return str(getattr(self, "_status_reason", "")).startswith("HOLD_ON")

    @property
    def is_in_hold_off(self) -> bool:
        """Return True while heat pump anti-short-cycling is holding the compressor OFF."""
        return str(getattr(self, "_status_reason", "")).startswith("HOLD_OFF")

    async def _async_set_number(self, st: Any, wanted_on: bool, target_temp: float) -> None:
        """Actuate number or input_number entity with min-value protection on turn off."""
        domain = self.hp_entity.split(".")[0] if "." in (self.hp_entity or "") else "number"
        target_domain = domain if domain in ("number", "input_number") else "number"
        attrs = self._get_attrs(st)
        if wanted_on:
            num_unit = attrs.get("unit_of_measurement")
            if num_unit is not None and str(num_unit).strip().lower() in ("°f", "f", "fahrenheit"):
                val = round(from_celsius(target_temp, unit=num_unit), 1)
            else:
                val = target_temp
        else:
            val = 0.0
            min_attr = attrs.get("min")
            if min_attr is not None:
                try:
                    min_val = float(min_attr)
                    if min_val > 0.0:
                        val = min_val
                except (ValueError, TypeError):
                    pass

        current_val = None
        if st and st.state not in ("unavailable", "unknown", None):
            try:
                current_val = float(st.state)
            except (ValueError, TypeError):
                current_val = None
        if current_val != val:
            await self.hass.services.async_call(
                target_domain,
                "set_value",
                {"entity_id": self.hp_entity, "value": val},
                blocking=False,
            )

    async def _async_set_climate_power(
        self, st: Any, wanted_on: bool, target_temp: float, hvac_mode: str
    ) -> None:
        """Actuate climate or water_heater entity with power and setpoint logic."""
        domain = self.hp_entity.split(".")[0] if "." in (self.hp_entity or "") else self.hp_type
        is_water_heater = (domain == "water_heater" or self.hp_type == HP_TYPE_WATER_HEATER)
        attrs = self._get_attrs(st)

        if is_water_heater:
            if wanted_on:
                out_target = round(from_celsius(target_temp, self.hass), 1)
                current_target = attrs.get("temperature")
                if current_target != out_target:
                    await self.hass.services.async_call(
                        "water_heater",
                        "set_temperature",
                        {"entity_id": self.hp_entity, "temperature": out_target},
                        blocking=False,
                    )
                operation_modes = attrs.get("operation_list", [])
                current_op = st.state if st else None
                if current_op == "off" and operation_modes:
                    for target_mode in ("heat_pump", "eco", "electric", "performance"):
                        if target_mode in operation_modes:
                            await self.hass.services.async_call(
                                "water_heater",
                                "set_operation_mode",
                                {"entity_id": self.hp_entity, "operation_mode": target_mode},
                                blocking=False,
                            )
                            break
                    else:
                        non_off = [m for m in operation_modes if m != "off"]
                        if non_off:
                            await self.hass.services.async_call(
                                "water_heater",
                                "set_operation_mode",
                                {"entity_id": self.hp_entity, "operation_mode": non_off[0]},
                                blocking=False,
                            )
            else:
                # wanted_on == False: turn off or reduce setpoint
                operation_modes = attrs.get("operation_list", [])
                if "off" in operation_modes:
                    if st and st.state != "off":
                        await self.hass.services.async_call(
                            "water_heater",
                            "set_operation_mode",
                            {"entity_id": self.hp_entity, "operation_mode": "off"},
                            blocking=False,
                        )
                else:
                    min_t = round(from_celsius(self.min_temp, self.hass), 1)
                    if attrs.get("min_temp") is not None:
                        try:
                            min_t = float(attrs["min_temp"])
                        except (ValueError, TypeError):
                            pass
                    current_target = attrs.get("temperature")
                    if current_target != min_t:
                        await self.hass.services.async_call(
                            "water_heater",
                            "set_temperature",
                            {"entity_id": self.hp_entity, "temperature": min_t},
                            blocking=False,
                        )
            return

        # Climate domain
        if wanted_on:
            out_target = round(from_celsius(target_temp, self.hass), 1)
            current_target = attrs.get("temperature")
            if current_target != out_target:
                await self.hass.services.async_call(
                    "climate",
                    "set_temperature",
                    {"entity_id": self.hp_entity, "temperature": out_target},
                    blocking=False,
                )
        desired_hvac = (
            HVAC_MODE_OFF
            if not wanted_on
            else (HVAC_MODE_COOL if hvac_mode in (HVAC_MODE_COOL, "cool") else HVAC_MODE_HEAT)
        )
        current_mode = st.state if st else None
        if current_mode != desired_hvac:
            await self.hass.services.async_call(
                "climate",
                "set_hvac_mode",
                {"entity_id": self.hp_entity, "hvac_mode": desired_hvac},
                blocking=False,
            )

    def _get_outdoor_temperature(self) -> float | None:
        """Extract outdoor temperature from configured weather sensor."""
        weather_sensor_id = getattr(self.coordinator, "weather_sensor_id", None)
        if not isinstance(weather_sensor_id, str) or not weather_sensor_id:
            return None
        w_state = self._get_state(weather_sensor_id)
        if not w_state or getattr(w_state, "state", None) in (None, "unavailable", "unknown"):
            return None
        attrs = self._get_attrs(w_state)
        if getattr(w_state, "domain", None) == "weather" or weather_sensor_id.startswith("weather."):
            raw_t = attrs.get("temperature")
        else:
            raw_t = w_state.state
        if isinstance(raw_t, (int, float, str)):
            try:
                w_unit = attrs.get("temperature_unit") or attrs.get("unit_of_measurement")
                return to_celsius(float(raw_t), w_unit, self.hass)
            except (ValueError, TypeError):
                return None
        return None

    def _get_plant_emitter_type(self, peak_zone: str | None = None) -> str:
        """Determine dominant emitter type."""
        zones = [
            z for z in (getattr(self.coordinator, "zones", []) or [])
            if isinstance(z, dict) and zone_calls_central_plant(z)
        ]
        if peak_zone:
            for z in zones:
                if z.get("name") == peak_zone or z.get("zone_name") == peak_zone:
                    if z.get("emitter_type"):
                        return str(z.get("emitter_type"))
                    if z.get("is_fancoil"):
                        return EMITTER_FANCOIL
        for z in zones:
            if z.get("emitter_type") == EMITTER_UNDERFLOOR:
                return EMITTER_UNDERFLOOR
        for z in zones:
            if z.get("emitter_type") == EMITTER_FANCOIL or z.get("is_fancoil"):
                return EMITTER_FANCOIL
        return EMITTER_RADIATOR

    def _has_mixed_underfloor(self) -> bool:
        """Check if plant has mixed underfloor and high-temp emitters."""
        zones = [
            z for z in (getattr(self.coordinator, "zones", []) or [])
            if isinstance(z, dict) and zone_calls_central_plant(z)
        ]
        has_underfloor = any(z.get("emitter_type") == EMITTER_UNDERFLOOR for z in zones)
        has_high_temp = any(
            z.get("emitter_type") in (EMITTER_RADIATOR, EMITTER_FANCOIL) or z.get("is_fancoil")
            for z in zones
        )
        return has_underfloor and has_high_temp

    def _is_zone_cooling_candidate(self, z: dict[str, Any]) -> bool:
        """Return True if zone is an active hydronic cooling candidate for dew point floor calculation."""
        if not isinstance(z, dict) or not zone_calls_central_plant(z):
            return False

        if z.get("split_role") == SPLIT_ROLE_COOLING_ONLY or z.get("split_role") == "cooling_only" or z.get("cooling_only"):
            return False

        cid = z.get("climate_id") or make_zone_entity_id(z.get("name") or z.get("zone_name") or "")
        resolve_fn = getattr(self.coordinator, "resolve_zone_id", None)
        if callable(resolve_fn) and cid:
            try:
                resolved = resolve_fn(cid)
                if isinstance(resolved, str) and resolved:
                    cid = resolved
            except (KeyError, TypeError, ValueError, AttributeError) as err:
                _LOGGER.debug("Failed to resolve zone id %s: %s", cid, err)

        get_zone_mode_fn = getattr(self.coordinator, "get_zone_mode", None)
        if callable(get_zone_mode_fn):
            try:
                z_mode = get_zone_mode_fn(cid)
                if isinstance(z_mode, str) and z_mode == "bypass":
                    return False
            except (KeyError, TypeError, ValueError, AttributeError) as err:
                _LOGGER.debug("Failed to read zone mode for %s: %s", cid, err)

        climates = getattr(self.coordinator, "climate_entities", None)
        if not isinstance(climates, dict):
            climates = getattr(self.coordinator, "_climate_entities", None)
        if isinstance(climates, dict) and climates:
            c_obj = climates.get(cid)
            if c_obj is None and z.get("name"):
                c_obj = climates.get(make_zone_entity_id(str(z["name"])))
            if c_obj is not None:
                raw_hvac = getattr(c_obj, "hvac_mode", None)
                if hasattr(raw_hvac, "value"):
                    raw_hvac = raw_hvac.value
                if isinstance(raw_hvac, str):
                    raw_hvac = raw_hvac.lower()
                if raw_hvac in ("off", "heat"):
                    return False

        split_mgr = getattr(self.coordinator, "split_manager", None)
        if split_mgr is not None and hasattr(split_mgr, "has_split") and hasattr(split_mgr, "is_split_active"):
            try:
                if (
                    split_mgr.has_split(cid) is True
                    and split_mgr.is_split_active(cid) is True
                    and z.get("emitter_type") != EMITTER_UNDERFLOOR
                ):
                    return False
            except (KeyError, TypeError, ValueError, AttributeError) as err:
                _LOGGER.debug("Failed to evaluate split status for %s: %s", cid, err)

        return True

    @staticmethod
    def _compute_dew_point(temp_c: float, rh_pct: float) -> float | None:
        """Compute Magnus-formula dew point in °C safely."""
        try:
            a, b = 17.27, 237.7
            alpha = ((a * temp_c) / (b + temp_c)) + math.log(max(1.0, min(100.0, rh_pct)) / 100.0)
            return (b * alpha) / (a - alpha)
        except (ValueError, TypeError, ZeroDivisionError) as err:
            _LOGGER.debug("Dew point calculation failed (T=%s, RH=%s): %s", temp_c, rh_pct, err)
            return None

    def _calculate_safe_cooling_min_temp(self) -> float:
        """Calculate safe minimum cooling water temperature to prevent internal condensation (L4).
        
        Calculates dew point from internal zone sensors (temperature + humidity) across active
        cooling/underfloor zones. Safe floor is kept at least +2.0°C above highest room dew point.
        """
        safe_floor = self.cool_min_temp

        # If plant includes underfloor cooling, never drop below 17°C by default
        if self._has_mixed_underfloor() or self._get_plant_emitter_type() == EMITTER_UNDERFLOOR:
            safe_floor = max(safe_floor, 17.0)

        highest_dew_point = -999.0
        zones = [
            z for z in (getattr(self.coordinator, "zones", []) or [])
            if isinstance(z, dict) and zone_calls_central_plant(z)
        ] or []

        for z in zones:
            if not self._is_zone_cooling_candidate(z):
                continue
            t_val: float | None = None
            h_val: float | None = None

            # 1. Check configured internal humidity sensor for the zone
            h_sensor = z.get("humidity_sensor")
            st_h = self._get_state(h_sensor)
            if st_h and st_h.state not in ("unavailable", "unknown", None):
                try:
                    h_val = float(st_h.state)
                except (ValueError, TypeError):
                    pass

            # 2. Check temperature sensor for the zone
            t_sensor = z.get("temp_sensor")
            st = self._get_state(t_sensor)
            if st and st.state not in ("unavailable", "unknown", None):
                t_attrs = self._get_attrs(st)
                try:
                    t_val = to_celsius(float(st.state), t_attrs.get("unit_of_measurement"), self.hass)
                except (ValueError, TypeError):
                    pass
                # Also check state attributes if humidity was reported directly on the temp sensor entity
                if h_val is None:
                    attr_rh = t_attrs.get("humidity") or t_attrs.get("current_humidity")
                    if isinstance(attr_rh, (int, float)):
                        h_val = float(attr_rh)

            # 3. If temperature not resolved from sensor, check associated climate entity
            if t_val is None:
                climates = getattr(self.coordinator, "_climate_entities", {}) or {}
                z_name = z.get("name") or z.get("zone_name") or ""
                target_cid = z.get("climate_id") or (make_zone_entity_id(z_name) if z_name else "")
                c_obj = climates.get(target_cid) if target_cid else None
                if c_obj is None and z_name:
                    for cid, candidate in climates.items():
                        if z_name in cid:
                            c_obj = candidate
                            break
                if c_obj is not None:
                    cur_t = get_climate_current_temperature(c_obj)
                    if isinstance(cur_t, (int, float)):
                        t_val = float(cur_t)
                    cur_h = getattr(c_obj, "current_humidity", None)
                    if h_val is None and isinstance(cur_h, (int, float)):
                        h_val = float(cur_h)

            if t_val is not None and h_val is not None and 5.0 <= h_val <= 100.0:
                dp = self._compute_dew_point(t_val, h_val)
                if dp is not None and dp > highest_dew_point:
                    highest_dew_point = dp

        if highest_dew_point > -900.0:
            # Water temperature must remain at least 2.0°C above worst-case indoor dew point
            safe_floor = max(safe_floor, round(highest_dew_point + 2.0, 1))
        else:
            # Fallback to weather sensor if no internal zone humidity sensor is configured
            weather_sensor_id = getattr(self.coordinator, "weather_sensor_id", None)
            w_st = self._get_state(weather_sensor_id) if isinstance(weather_sensor_id, str) else None
            w_attrs = self._get_attrs(w_st)
            if w_attrs:
                rh = w_attrs.get("humidity")
                temp = w_attrs.get("temperature")
                if isinstance(rh, (int, float)) and isinstance(temp, (int, float)) and float(rh) > 10.0:
                    w_unit = w_attrs.get("temperature_unit") or w_attrs.get("unit_of_measurement")
                    temp_c = to_celsius(float(temp), w_unit, self.hass)
                    dew_point = self._compute_dew_point(temp_c, float(rh))
                    if dew_point is not None:
                        safe_floor = max(safe_floor, round(dew_point + 2.0, 1))

        return safe_floor

    async def async_update(
        self,
        demand: float,
        peak_zone: str | None,
        frost_emergency: bool,
        hvac_mode: str = HVAC_MODE_HEAT,
    ) -> None:
        """Actuate the central Heat Pump according to aggregate demand and HVAC mode."""
        if not self.hp_entity:
            return

        if (hvac_mode in (HVAC_MODE_COOL, "cool")) and not self.reversible_cooling:
            demand = 0.0

        norm_demand = max(0.0, min(1.0, float(demand) / 100.0))
        wanted_on = norm_demand > 0.0 or frost_emergency

        domain = self.hp_entity.split(".")[0] if "." in self.hp_entity else self.hp_type
        st = self._get_state(self.hp_entity)
        st_raw_state = getattr(st, "state", None) if st is not None else None
        if st is not None and isinstance(st_raw_state, str) and st_raw_state in ("unavailable", "unknown"):
            _LOGGER.debug("HeatPump %s is %s, skipping state machine update", self.hp_entity, st_raw_state)
            self._status_reason = f"OFF - Entity {self.hp_entity} {st_raw_state}"
            if not wanted_on and self.ch_switch:
                sw_st = self._get_state(self.ch_switch)
                if sw_st is not None and getattr(sw_st, "state", None) == "on":
                    try:
                        await self.hass.services.async_call(
                            "switch",
                            "turn_off",
                            {"entity_id": self.ch_switch},
                            blocking=False,
                        )
                    except Exception as err:
                        _LOGGER.error("Failed to turn off HP CH switch %s: %s", self.ch_switch, err)
            return

        if not getattr(self, "_running_state_synced", False) and st is not None and isinstance(st_raw_state, str):
            self._running_state_synced = True
            if not self._current_running_state and self._is_currently_on(self.hp_entity):
                self._current_running_state = True
                if st_raw_state in (HVAC_MODE_COOL, "cool", HVAC_MODE_HEAT, "heat"):
                    self._current_running_mode = HVAC_MODE_COOL if st_raw_state in (HVAC_MODE_COOL, "cool") else HVAC_MODE_HEAT
                else:
                    self._current_running_mode = None

        # Anti-short-cycling guard & safe mode-reversal dwell for heat pump compressor (L3 / ORACLE-3)
        now = time.monotonic()
        elapsed = now - self._last_switch_time if self._last_switch_time > 0 else 99999.0
        hold_active = False
        target_mode_norm = HVAC_MODE_COOL if hvac_mode in (HVAC_MODE_COOL, "cool") else HVAC_MODE_HEAT
        curr_mode_norm = getattr(self, "_current_running_mode", None)
        mode_reversal = (
            self._current_running_state
            and curr_mode_norm is not None
            and hvac_mode in (HVAC_MODE_HEAT, HVAC_MODE_COOL, "heat", "cool")
            and curr_mode_norm != target_mode_norm
        )

        if mode_reversal:
            # Never reverse 4-way valve during HOLD_ON or without min_cycle_off dwell
            self._last_switch_time = now
            self._current_running_state = False
            self._current_running_mode = None
            wanted_on = False
            hold_active = True
            self._status_reason = f"HOLD_OFF - PDC mode reversal ({curr_mode_norm}->{target_mode_norm}) dwell"
        elif wanted_on and not self._current_running_state:
            if elapsed < self.min_cycle_off and not frost_emergency:
                rem = self.min_cycle_off - elapsed
                self._status_reason = f"HOLD_OFF - PDC anti-short-cycle: {rem:.0f}s"
                wanted_on = False
                hold_active = True
        elif not wanted_on and self._current_running_state:
            if elapsed < self.min_cycle_on and not frost_emergency:
                rem = self.min_cycle_on - elapsed
                self._status_reason = f"HOLD_ON - PDC min run time: {rem:.0f}s"
                wanted_on = True
                hold_active = True
            else:
                self._last_switch_time = now
                self._current_running_state = False
                self._current_running_mode = None

        if hvac_mode in (HVAC_MODE_COOL, "cool"):
            # In cooling mode: apply dew point condensation protection (L4)
            safe_cool_min = self._calculate_safe_cooling_min_temp()
            target_temp = round(self.cool_max_temp - norm_demand * (self.cool_max_temp - safe_cool_min), 1)
            target_temp = max(target_temp, safe_cool_min)
        else:
            # In heating mode, use FlowCurve with emitter calibration
            raw_curve = (
                self.coordinator.get_persistent_data("weather_curve", 1.0)
                if hasattr(self.coordinator, "get_persistent_data")
                else 1.0
            )
            try:
                curve_val = float(raw_curve) if raw_curve not in (None, "") else 1.0
            except (ValueError, TypeError):
                curve_val = 1.0

            outdoor_temp = self._get_outdoor_temperature()
            emitter = self._get_plant_emitter_type(peak_zone)
            has_mixing = bool(getattr(self.coordinator, "has_mixing_valve", False))

            # Phase 12 — Multi-circuit mixing valve primary setpoint coordination
            mixer_mgr = getattr(self.coordinator, "mixing_valve_manager", None)
            has_phase12_mixers = getattr(mixer_mgr, "has_mixing_valves", False) is True
            effective_has_mixing = has_mixing
            if has_phase12_mixers:
                cp_ufh_zones = [
                    z
                    for z in (getattr(self.coordinator, "zones", None) or [])
                    if isinstance(z, dict)
                    and zone_calls_central_plant(z)
                    and z.get("emitter_type") == EMITTER_UNDERFLOOR
                ]
                if cp_ufh_zones and all(
                    mixer_mgr.get_zone_mixer_id(
                        z.get("climate_id") or make_zone_entity_id(z.get("name") or "")
                    )
                    is not None
                    for z in cp_ufh_zones
                ):
                    effective_has_mixing = True

            curve = create_flow_curve_for_emitter(
                emitter_type=emitter,
                t_min=self.min_temp,
                t_max=self.max_temp,
                curve_multiplier=curve_val,
                has_mixing_valve=effective_has_mixing,
                is_mixed_underfloor=self._has_mixed_underfloor(),
            )

            if frost_emergency:
                p_val = self.coordinator.get_persistent_data(KEY_FROST_FLOW_TEMP, None) if hasattr(self.coordinator, "get_persistent_data") else None
                if isinstance(p_val, (int, float)) and not isinstance(p_val, bool):
                    frost_flow = float(p_val)
                else:
                    raw_ff = getattr(self.coordinator, "frost_flow_temp", None)
                    frost_flow = (
                        float(raw_ff)
                        if isinstance(raw_ff, (int, float)) and not isinstance(raw_ff, bool)
                        else DEFAULT_FROST_FLOW_TEMP
                    )
                target_temp = max(self.min_temp, min(curve.t_max, frost_flow))
            elif outdoor_temp is not None:
                target_temp = curve.flow_for_demand(demand, outdoor_temp)
            else:
                target_temp = self.min_temp + norm_demand * (curve.t_max - self.min_temp)

            if has_phase12_mixers and not frost_emergency and norm_demand > 0.0:
                req_primary = getattr(self.coordinator, "required_primary_flow_temp", None)
                if isinstance(req_primary, (int, float)) and not isinstance(req_primary, bool):
                    has_direct = getattr(self.coordinator, "_has_active_direct_zones", False) is True
                    if has_direct:
                        target_temp = max(target_temp, float(req_primary))
                    else:
                        target_temp = float(req_primary)
                    target_temp = max(self.min_temp, min(self.max_temp, target_temp))

            if (emitter == EMITTER_UNDERFLOOR or self._has_mixed_underfloor()) and not effective_has_mixing:
                target_temp = min(target_temp, UNDERFLOOR_MAX_FLOW_TEMP)
            target_temp = round(target_temp, 1)

        if wanted_on:
            is_cold_start = not self._is_currently_on(self.hp_entity)
            if (
                is_cold_start
                and hvac_mode in (HVAC_MODE_HEAT, "heat")
                and not frost_emergency
                and peak_zone != "Anti-Seize"
            ):
                trvs_ready, has_any_trvs = evaluate_trvs_ready(self.hass, self.coordinator)
                if not trvs_ready and has_any_trvs:
                    self._valve_delay_start = None
                    now_mono = time.monotonic()
                    if self._trv_wait_start is None:
                        self._trv_wait_start = now_mono
                    elapsed = now_mono - self._trv_wait_start
                    if elapsed < 120.0:
                        self._status_reason = (
                            f"HOLD_TRV_CLOSED - Waiting for TRVs to open ({round(120.0 - elapsed)}s remaining)"
                        )
                        _LOGGER.debug(
                            "HeatPump %s: Waiting for TRVs to open before cold start (%.1fs/120s)",
                            self.hp_entity,
                            elapsed,
                        )
                        return
                    _LOGGER.info(
                        "HeatPump %s: TRV opening grace period (120s) elapsed. Proceeding.",
                        self.hp_entity,
                    )
                self._trv_wait_start = None
            else:
                self._trv_wait_start = None

            if self.valve_delay > 0 and is_cold_start and not frost_emergency and peak_zone != "Anti-Seize":
                now_mono = time.monotonic()
                if self._valve_delay_start is None:
                    self._valve_delay_start = now_mono
                elapsed = now_mono - self._valve_delay_start
                if elapsed < self.valve_delay:
                    remaining = round(self.valve_delay - elapsed)
                    self._status_reason = f"WAITING_VALVES - Valve delay active ({remaining}s remaining)"
                    _LOGGER.debug(
                        "HeatPump %s: Waiting %ss for valves to open (%.1fs/%ss elapsed)",
                        self.hp_entity,
                        self.valve_delay,
                        elapsed,
                        self.valve_delay,
                    )
                    return
            self._valve_delay_start = None
            if not self._current_running_state:
                self._last_switch_time = time.monotonic()
                self._current_running_state = True
            self._current_running_mode = target_mode_norm

            if not hold_active:
                self._status_reason = (
                    f"HP_{hvac_mode.upper()} - Target: {target_temp}°C "
                    f"(Demand: {round(demand, 1)}% from {peak_zone or 'None'})"
                )
        else:
            self._trv_wait_start = None
            self._valve_delay_start = None
            if not hold_active and self._status_reason != "OFF - Emergency/Master OFF":
                self._status_reason = "OFF - No Demand"

        diag = getattr(self.coordinator, "plant_diagnostics", None)
        confirmed_hp_on = bool(self._current_running_state)
        if (confirmed_hp_on or wanted_on) and hasattr(self.coordinator, "reset_last_active_time"):
            self.coordinator.reset_last_active_time()
        if diag:
            try:
                diag.record_generator_state("heat_pump", confirmed_hp_on)
            except AttributeError:
                if not getattr(self.coordinator, "enable_gas_heater", False):
                    try:
                        diag.record_boiler_state(confirmed_hp_on)
                    except AttributeError:
                        pass

        try:
            if domain == "switch" or self.hp_type == HP_TYPE_SWITCH:
                current_on = (st.state == "on") if st else None
                if current_on != wanted_on:
                    await self.hass.services.async_call(
                        "switch",
                        "turn_on" if wanted_on else "turn_off",
                        {"entity_id": self.hp_entity},
                        blocking=False,
                    )
            elif domain in ("climate", "water_heater") or self.hp_type in (HP_TYPE_CLIMATE, HP_TYPE_WATER_HEATER):
                await self._async_set_climate_power(st, wanted_on, target_temp, hvac_mode)
            elif domain in ("number", "input_number") or self.hp_type == HP_TYPE_OPENTHERM:
                await self._async_set_number(st, wanted_on, target_temp)

            if self.ch_switch:
                sw_st = self._get_state(self.ch_switch)
                sw_on = (sw_st.state == "on") if sw_st else None
                if sw_on != wanted_on:
                    await self.hass.services.async_call(
                        "switch",
                        "turn_on" if wanted_on else "turn_off",
                        {"entity_id": self.ch_switch},
                        blocking=False,
                    )
        except Exception as err:
            _LOGGER.error("Failed to update Central Heat Pump entity %s: %s", self.hp_entity, err)

    async def async_emergency_off(self) -> None:
        """Force Central Heat Pump off immediately."""
        if self._current_running_state:
            self._last_switch_time = time.monotonic()
        self._current_running_state = False
        self._current_running_mode = None
        self._trv_wait_start = None
        self._valve_delay_start = None
        self._status_reason = "OFF - Emergency/Master OFF"
        await self.async_update(0.0, None, False, HVAC_MODE_OFF)
