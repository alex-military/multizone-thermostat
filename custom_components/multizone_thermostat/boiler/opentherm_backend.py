"""OpenTherm boiler backend."""
import logging
import time

from homeassistant.core import HomeAssistant
from .base import BoilerBackend
from .valve_readiness import evaluate_trvs_ready
from ..const import to_celsius, from_celsius

_LOGGER = logging.getLogger(__name__)

COMMAND_CONFIRM_TIMEOUT = 60.0  # seconds to wait for entity confirmation

class OpenThermBoilerBackend(BoilerBackend):
    """Handles OpenTherm modulating boilers."""

    is_modulating: bool = True

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator,
        opentherm_entity: str,
        min_temp: float,
        max_temp: float,
        ch_switch: str | None = None,
        valve_delay: int = 0,
        min_cycle_on: float = 0.0,
        min_cycle_off: float = 0.0,
    ) -> None:
        """Initialize OpenTherm backend."""
        self.hass = hass
        self.coordinator = coordinator
        self.opentherm_entity = opentherm_entity
        self.opentherm_min_temp = min_temp
        self.opentherm_max_temp = max_temp
        self.ch_switch = ch_switch
        self._valve_delay = int(valve_delay)
        self._min_cycle_on: float = max(0.0, float(min_cycle_on))
        self._min_cycle_off: float = max(0.0, float(min_cycle_off))
        self._current_running_state: bool = False
        self._running_state_synced: bool = False
        self._last_switch_time: float = 0.0
        self._trv_wait_start: float | None = None
        self._valve_delay_start: float | None = None
        self._status_reason = "INIT"
        self._pending_command: tuple[str, float] | None = None

    def set_valve_delay(self, value: int) -> None:
        """Set the valve delay time (seconds)."""
        self._valve_delay = int(value)

    def set_min_cycle_on(self, value: float) -> None:
        """Set minimum cycle ON time (minutes)."""
        self._min_cycle_on = max(0.0, float(value))

    def set_min_cycle_off(self, value: float) -> None:
        """Set minimum cycle OFF time (minutes)."""
        self._min_cycle_off = max(0.0, float(value))

    @property
    def status_reason(self) -> str:
        """Return the current status reason."""
        return self._status_reason

    @property
    def is_in_hold_on(self) -> bool:
        """Return True while OpenTherm anti-short-cycling is holding the boiler ON."""
        return str(getattr(self, "_status_reason", "")).startswith("HOLD_ON")

    @property
    def is_in_hold_off(self) -> bool:
        """Return True while OpenTherm anti-short-cycling is holding the boiler OFF."""
        return str(getattr(self, "_status_reason", "")).startswith("HOLD_OFF")

    async def async_update(self, demand: float, peak_zone: str | None, frost_emergency: bool) -> None:
        """Map demand to OpenTherm target temperature."""
        if not self.opentherm_entity:
            return

        # Normalize demand from 0-100 to 0.0-1.0 and clamp
        norm_demand = max(0.0, min(1.0, demand / 100.0))
        wanted_on = norm_demand > 0.0

        st = self.hass.states.get(self.opentherm_entity)
        if st is None or st.state == "unavailable":
            _LOGGER.debug("OpenTherm entity %s is not available yet, skipping update", self.opentherm_entity)
            if not wanted_on:
                await self._async_set_ch_enabled(False)
            return
        if st.state == "unknown":
            _LOGGER.debug(
                "OpenTherm entity %s is in 'unknown' state (e.g. after gateway restart); proceeding to send setpoint/state",
                self.opentherm_entity,
            )

        target_temp = self.opentherm_min_temp + (norm_demand * (self.opentherm_max_temp - self.opentherm_min_temp))

        if norm_demand > 0.0 and not frost_emergency:
            weather_sensor_id = getattr(self.coordinator, "weather_sensor_id", None)
            if isinstance(weather_sensor_id, str) and weather_sensor_id and hasattr(self.coordinator, "get_persistent_data"):
                raw_curve = self.coordinator.get_persistent_data("weather_curve", 0.0)
                try:
                    curve_val = float(raw_curve) if isinstance(raw_curve, (int, float, str)) and raw_curve != "" else 0.0
                except (ValueError, TypeError):
                    curve_val = 0.0
                if curve_val > 0.0:
                    w_state = self.hass.states.get(weather_sensor_id)
                    outdoor_temp = None
                    if w_state and getattr(w_state, "state", None) not in (None, "unavailable", "unknown"):
                        if getattr(w_state, "domain", None) == "weather" or str(weather_sensor_id).startswith("weather."):
                            raw_t = w_state.attributes.get("temperature") if getattr(w_state, "attributes", None) else None
                        else:
                            raw_t = w_state.state
                        if isinstance(raw_t, (int, float, str)):
                            try:
                                attrs = getattr(w_state, "attributes", None) or {}
                                w_unit = (attrs.get("temperature_unit") or attrs.get("unit_of_measurement")) if hasattr(attrs, "get") else None
                                outdoor_temp = to_celsius(float(raw_t), w_unit, self.hass)
                            except (ValueError, TypeError):
                                outdoor_temp = None
                    if outdoor_temp is not None and outdoor_temp < 15.0:
                        delta_ext = 15.0 - outdoor_temp
                        thermal_models = getattr(self.coordinator, "_thermal_models", {})
                        valid_rates = []
                        if isinstance(thermal_models, dict):
                            for m in thermal_models.values():
                                cr = getattr(m, "cooling_rate", None)
                                if isinstance(cr, (int, float)) and float(cr) > 0.05:
                                    valid_rates.append(float(cr))
                        if valid_rates:
                            avg_cooling_rate = sum(valid_rates) / len(valid_rates)
                            retention_factor = min(1.5, max(0.8, 1.0 + (avg_cooling_rate - 0.2)))
                        else:
                            retention_factor = 1.0
                        weather_flow_offset = min(15.0, max(0.0, delta_ext * curve_val * 0.5 * retention_factor))
                        target_temp = max(
                            self.opentherm_min_temp,
                            min(self.opentherm_max_temp, target_temp + weather_flow_offset),
                        )

        target_temp = round(target_temp, 1)

        domain = self.opentherm_entity.split(".")[0]

        _LOGGER.debug("OpenTherm: Demand %.1f%% -> Target Water Temp: %.1f°C", norm_demand * 100, target_temp)

        # Diagnostics track burner flame telemetry; command confirmation tracks entity/switch state
        diag = getattr(self.coordinator, "plant_diagnostics", None)
        if self.ch_switch:
            sw_st = self.hass.states.get(self.ch_switch)
            entity_confirmed_on = sw_st is not None and sw_st.state == "on"
        else:
            st_check = self.hass.states.get(self.opentherm_entity)
            if domain == "climate":
                entity_confirmed_on = st_check is not None and st_check.state == "heat"
            elif domain == "number":
                if st_check is not None and st_check.state not in ("unavailable", "unknown"):
                    try:
                        val = float(st_check.state)
                        m = float(st_check.attributes.get("min", 0.0)) if st_check.attributes.get("min") is not None else 0.0
                        entity_confirmed_on = val > m
                    except (ValueError, TypeError):
                        entity_confirmed_on = False
                else:
                    entity_confirmed_on = False
            else:
                entity_confirmed_on = st_check is not None and st_check.state not in ("unavailable", "unknown", "off")

        ot_diag = diag.get_opentherm_diagnostics() if diag else {}
        if isinstance(ot_diag, dict) and ot_diag.get("flame_active") is not None:
            burner_on = bool(ot_diag["flame_active"])
        else:
            burner_on = entity_confirmed_on

        if not self._running_state_synced:
            self._running_state_synced = True
            self._current_running_state = entity_confirmed_on

        # Anti-short-cycling guard on OFF <-> ON transitions (free modulation while ON)
        now_mono = time.monotonic()
        elapsed_cycle = (now_mono - self._last_switch_time) if self._last_switch_time > 0.0 else 99999.0
        hold_active = False
        is_emergency_off = self._status_reason == "OFF - Emergency/Master OFF"
        dhw_raw = getattr(self.coordinator, "is_dhw_active", False)
        dhw_override = (dhw_raw() if callable(dhw_raw) else dhw_raw) is True

        if wanted_on and not self._current_running_state:
            min_off_sec = self._min_cycle_off * 60.0
            if min_off_sec > 0.0 and elapsed_cycle < min_off_sec and not frost_emergency and peak_zone != "Anti-Seize":
                rem = round(min_off_sec - elapsed_cycle)
                self._status_reason = f"HOLD_OFF - OpenTherm anti-short-cycle ({rem}s remaining)"
                _LOGGER.debug("OpenTherm %s: %s", self.opentherm_entity, self._status_reason)
                wanted_on = False
                norm_demand = 0.0
                hold_active = True
        elif not wanted_on and self._current_running_state:
            min_on_sec = self._min_cycle_on * 60.0
            if min_on_sec > 0.0 and elapsed_cycle < min_on_sec and not dhw_override and not is_emergency_off:
                rem = round(min_on_sec - elapsed_cycle)
                self._status_reason = f"HOLD_ON - OpenTherm min run time ({rem}s remaining)"
                _LOGGER.debug("OpenTherm %s: %s", self.opentherm_entity, self._status_reason)
                wanted_on = True
                target_temp = round(self.opentherm_min_temp, 1)
                hold_active = True
            else:
                self._current_running_state = False
                self._last_switch_time = now_mono

        if (entity_confirmed_on or burner_on or wanted_on) and hasattr(self.coordinator, "reset_last_active_time"):
            self.coordinator.reset_last_active_time()

        if diag:
            if burner_on and diag._current_boiler_start is None:
                diag.record_boiler_state(True)
            elif not burner_on and diag._current_boiler_start is not None:
                diag.record_boiler_state(False)

        if self._pending_command is not None:
            cmd, ts = self._pending_command
            if (cmd == "on" and entity_confirmed_on) or (cmd == "off" and not entity_confirmed_on):
                self._pending_command = None
            elif time.monotonic() - ts > COMMAND_CONFIRM_TIMEOUT:
                _LOGGER.warning(
                    "OpenTherm entity %s did not confirm '%s' within %ss",
                    self.opentherm_entity,
                    cmd,
                    COMMAND_CONFIRM_TIMEOUT,
                )
                if hasattr(self.coordinator, "record_diagnostic_event"):
                    self.coordinator.record_diagnostic_event(
                        "BOILER_COMMAND_TIMEOUT",
                        {"entity": self.opentherm_entity, "command": cmd},
                    )
                self._pending_command = None

        if wanted_on:
            cold_start = (not entity_confirmed_on) and not hold_active
            if cold_start and not frost_emergency and peak_zone != "Anti-Seize":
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
                        _LOGGER.warning(
                            "OpenTherm %s: Boiler wants cold start, but demanding TRVs are closed. Waiting (%.0fs/120s)",
                            self.opentherm_entity,
                            elapsed,
                        )
                        return
                    _LOGGER.info(
                        "OpenTherm %s: TRV opening grace period (120s) elapsed. Proceeding with boiler ignition.",
                        self.opentherm_entity,
                    )
                self._trv_wait_start = None

                if self._valve_delay > 0:
                    now_mono = time.monotonic()
                    if self._valve_delay_start is None:
                        self._valve_delay_start = now_mono
                    vd_elapsed = now_mono - self._valve_delay_start
                    if vd_elapsed < self._valve_delay:
                        remaining = round(self._valve_delay - vd_elapsed)
                        self._status_reason = (
                            f"WAITING_VALVES - Valve delay active ({remaining}s remaining)"
                        )
                        _LOGGER.debug(
                            "OpenTherm %s: Waiting %ss for valves to open (%ss remaining)",
                            self.opentherm_entity,
                            self._valve_delay,
                            remaining,
                        )
                        return
                self._valve_delay_start = None
            else:
                self._trv_wait_start = None
                self._valve_delay_start = None

            if not self._current_running_state:
                self._current_running_state = True
                self._last_switch_time = time.monotonic()
            if not hold_active:
                self._status_reason = f"MODULATING - Target water: {target_temp}°C (Demand: {round(demand, 1)}% from {peak_zone or 'None'})"
        else:
            self._trv_wait_start = None
            self._valve_delay_start = None
            if not hold_active and self._status_reason != "OFF - Emergency/Master OFF":
                self._status_reason = "OFF - No Demand"

        try:
            st = self.hass.states.get(self.opentherm_entity)
            if domain in ["climate", "water_heater"]:
                out_target = round(from_celsius(target_temp, self.hass), 1)
                current_target = st.attributes.get("temperature") if st else None
                if current_target != out_target:
                    await self.hass.services.async_call(
                        domain,
                        "set_temperature",
                        {"entity_id": self.opentherm_entity, "temperature": out_target},
                        blocking=False,
                    )

                # Turn OFF if demand is 0, otherwise HEAT / ON
                if domain == "climate":
                    hvac_mode = "heat" if wanted_on else "off"
                    current_mode = st.state if st else None
                    if current_mode != hvac_mode:
                        self._pending_command = ("off" if hvac_mode == "off" else "on", time.monotonic())
                        await self.hass.services.async_call(
                            "climate",
                            "set_hvac_mode",
                            {"entity_id": self.opentherm_entity, "hvac_mode": hvac_mode},
                            blocking=False,
                        )
                elif domain == "water_heater":
                    current_state = st.state if st else None
                    if not wanted_on and current_state not in ("off", None):
                        self._pending_command = ("off", time.monotonic())
                        await self.hass.services.async_call(
                            "water_heater",
                            "turn_off",
                            {"entity_id": self.opentherm_entity},
                            blocking=False,
                        )
                    elif wanted_on and current_state in ("off", "unknown"):
                        self._pending_command = ("on", time.monotonic())
                        await self.hass.services.async_call(
                            "water_heater",
                            "turn_on",
                            {"entity_id": self.opentherm_entity},
                            blocking=False,
                        )
            elif domain == "number":
                heat_enabled = wanted_on
                num_unit = st.attributes.get("unit_of_measurement") if (st and getattr(st, "attributes", None)) else None
                value = target_temp
                if num_unit is not None and str(num_unit).strip().lower() in ("°f", "f", "fahrenheit"):
                    value = round(from_celsius(target_temp, unit=num_unit), 1)
                out_target = value
                if not heat_enabled and not self.ch_switch:
                    # A bare number entity has no OFF command: write the lowest value the
                    # entity accepts (normally 0 = CH disabled) instead of the min flow temp.
                    entity_min = st.attributes.get("min") if st else None
                    try:
                        value = float(entity_min) if entity_min is not None else 0.0
                    except (ValueError, TypeError):
                        value = 0.0
                    value = min(value, out_target)
                    if not hold_active and self._status_reason != "OFF - Emergency/Master OFF":
                        self._status_reason = f"OFF - Heating request disabled (setpoint {value}°)"
                try:
                    current_val = float(st.state) if st and st.state not in ("unknown", "unavailable") else None
                except (ValueError, TypeError):
                    current_val = None
                target_temp = value
                if current_val != target_temp:
                    self._pending_command = ("on" if heat_enabled else "off", time.monotonic())
                    await self.hass.services.async_call(
                        "number",
                        "set_value",
                        {"entity_id": self.opentherm_entity, "value": target_temp},
                        blocking=False,
                    )

            await self._async_set_ch_enabled(wanted_on)
        except Exception as err:
            _LOGGER.error("Failed to update OpenTherm entity %s: %s", self.opentherm_entity, err)

    async def _async_set_ch_enabled(self, enabled: bool) -> None:
        """Drive the optional CH-enable switch (true OFF), only when its state differs."""
        if not self.ch_switch:
            return
        st = self.hass.states.get(self.ch_switch)
        st_val = getattr(st, "state", None) if st is not None else None
        if st is None or st_val in (None, "unavailable"):
            _LOGGER.debug("CH switch %s is not available yet, skipping command", self.ch_switch)
            return
        current_on = (st_val == "on") if st_val != "unknown" else None
        if current_on == enabled:
            return
        self._pending_command = ("on" if enabled else "off", time.monotonic())
        await self.hass.services.async_call(
            "switch",
            "turn_on" if enabled else "turn_off",
            {"entity_id": self.ch_switch},
            blocking=False,
        )
        if not enabled and not str(self._status_reason).startswith("HOLD_OFF") and self._status_reason != "OFF - Emergency/Master OFF":
            self._status_reason = "OFF - Heating request disabled (CH switch off)"

    async def async_emergency_off(self) -> None:
        """Force OpenTherm boiler off immediately."""
        self._trv_wait_start = None
        self._valve_delay_start = None
        if self._current_running_state:
            self._current_running_state = False
            self._last_switch_time = time.monotonic()
        self._status_reason = "OFF - Emergency/Master OFF"
        await self._async_set_ch_enabled(False)
        await self.async_update(0.0, None, False)
