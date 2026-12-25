"""Relay boiler backend with PWM control."""
import logging
import time
import asyncio

from homeassistant.core import HomeAssistant
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_ON,
    SERVICE_TURN_OFF,
    STATE_ON,
    STATE_OFF,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)

from .base import BoilerBackend
from .valve_readiness import evaluate_trvs_ready
from ..pwm_engine import PWMEngine
from ..const import CONF_ZONE_NAME, CONF_ZONE_CLIMATES, HVAC_MODE_COOL, ZONE_MODE_PRIMARY, ZONE_MODE_SECONDARY, make_zone_entity_id

_LOGGER = logging.getLogger(__name__)

COMMAND_CONFIRM_TIMEOUT = 60.0  # seconds to wait for the switch entity to confirm a command

class RelayBoilerBackend(BoilerBackend):
    """Handles Relay/On-Off boilers via PWM."""

    is_modulating: bool = False

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator,
        boiler_switch: str,
        min_cycle_on: float,
        min_cycle_off: float,
        valve_delay: float,
    ) -> None:
        """Initialize Relay backend."""
        self.hass = hass
        self.coordinator = coordinator
        self.boiler_switch = boiler_switch
        self._min_cycle_on = min_cycle_on
        self._min_cycle_off = min_cycle_off
        self._valve_delay = valve_delay

        self._boiler_pwm = PWMEngine(
            pwm_interval=self._compute_pwm_interval(),
            min_on=self._min_cycle_on * 60,
            min_off=self._min_cycle_off * 60,
            phase_locked=True,
        )
        self._last_boiler_change = 0.0
        self._pending_boiler_task: asyncio.Task | None = None
        self._status_reason_value = "INIT"
        self._last_logged_reason_key: str = "INIT"
        self._unavailable_warned: bool = False
        self._last_demand = 0.0
        self._last_peak_zone: str | None = None
        self._last_frost_emergency = False
        # Command confirmation tracking: None | ("on"/"off", monotonic_ts)
        self._pending_command: tuple[str, float] | None = None
        self._last_known_boiler_on: bool = False
        self._trv_wait_start: float | None = None

    @property
    def _status_reason(self) -> str:
        """Internal status reason property."""
        return self._status_reason_value

    @_status_reason.setter
    def _status_reason(self, reason: str) -> None:
        if reason != getattr(self, "_status_reason_value", None):
            reason_key = reason.split("(")[0].split("Demand")[0].strip() if reason else ""
            if reason_key != getattr(self, "_last_logged_reason_key", "INIT"):
                _LOGGER.info(
                    "Boiler status reason changed: %s -> %s",
                    getattr(self, "_status_reason_value", "INIT"),
                    reason,
                )
                self._last_logged_reason_key = reason_key
            else:
                _LOGGER.debug(
                    "Boiler status reason changed (minor tick): %s -> %s",
                    getattr(self, "_status_reason_value", "INIT"),
                    reason,
                )
            self._status_reason_value = reason

    @property
    def status_reason(self) -> str:
        """Return the current status reason."""
        return self._status_reason_value

    @property
    def is_in_hold_on(self) -> bool:
        """Return True while relay boiler anti-short-cycling is holding the boiler ON."""
        return str(getattr(self, "_status_reason_value", "")).startswith("HOLD_ON")

    @property
    def is_in_hold_off(self) -> bool:
        """Return True while relay boiler anti-short-cycling is holding the boiler OFF."""
        return str(getattr(self, "_status_reason_value", "")).startswith("HOLD_OFF")

    async def _async_sync_switch_zones_before_ignition(self) -> None:
        """Immediately tick switch-controlled zones so valves open before relay boiler ignition."""
        climate_entities = getattr(self.coordinator, "_climate_entities", None)
        if not isinstance(climate_entities, dict):
            return
        for ent in list(climate_entities.values()):
            switches = getattr(ent, "_switches", None)
            if not switches or not isinstance(switches, (list, tuple)):
                continue
            try:
                tick_fn = getattr(ent, "_async_pwm_tick", None)
                if callable(tick_fn):
                    res = tick_fn(None)
                    if asyncio.iscoroutine(res):
                        await res
                else:
                    sync_mgr = getattr(ent, "_sync_manager", None)
                    sm_tick = getattr(sync_mgr, "async_pwm_tick", None) if sync_mgr is not None else None
                    if callable(sm_tick):
                        res = sm_tick(getattr(ent, "hvac_mode", "heat"))
                        if asyncio.iscoroutine(res):
                            await res
            except Exception as err:
                _LOGGER.debug(
                    "Pre-ignition switch zone sync failed for %s: %s",
                    getattr(ent, "entity_id", ent),
                    err,
                )

    def _compute_pwm_interval(self) -> float:
        """Compute adaptive PWM cycle period based on boiler min cycle ON/OFF."""
        min_on_s = max(0.0, float(self._min_cycle_on) * 60.0)
        min_off_s = max(0.0, float(self._min_cycle_off) * 60.0)
        return max(900.0, 2.0 * (min_on_s + min_off_s))

    def set_min_cycle_on(self, value: int) -> None:
        """Set the min cycle on time (minutes)."""
        self._min_cycle_on = value
        self._boiler_pwm.set_params(pwm_interval=self._compute_pwm_interval(), min_on=value * 60)

    def set_min_cycle_off(self, value: int) -> None:
        """Set the min cycle off time (minutes)."""
        self._min_cycle_off = value
        self._boiler_pwm.set_params(pwm_interval=self._compute_pwm_interval(), min_off=value * 60)

    def set_valve_delay(self, value: int) -> None:
        """Set the valve delay time (seconds)."""
        self._valve_delay = value

    def cancel_pending_tasks(self) -> None:
        """Cancel any pending delayed boiler activation task."""
        if self._pending_boiler_task and not self._pending_boiler_task.done():
            self._pending_boiler_task.cancel()
        self._pending_boiler_task = None

    def _schedule_boiler_check(self, delay_seconds: float, turn_on: bool) -> None:
        """Schedule a delayed boiler update (used for valve delay)."""
        if self._pending_boiler_task:
            self._pending_boiler_task.cancel()

        async def _delayed_check():
            try:
                await asyncio.sleep(delay_seconds)
                if turn_on:
                    if not self._conditions_still_valid():
                        _LOGGER.debug("Valve delay expired but heat request no longer valid. Boiler stays OFF.")
                        self._status_reason = "OFF - Heat request ended during valve delay"
                        return
                    self._status_reason = f"ON - Demand {round(self._last_demand, 1)}% (after valve delay)"
                    await self._force_boiler_on()
                else:
                    await self._force_boiler_off()
            except asyncio.CancelledError:
                pass
            finally:
                if self._pending_boiler_task is asyncio.current_task():
                    self._pending_boiler_task = None

        self._pending_boiler_task = self.hass.async_create_task(_delayed_check())

    def _conditions_still_valid(self) -> bool:
        """Re-check Master, DHW and demand before igniting after valve delay."""
        if self._last_frost_emergency:
            return True
        if self._last_peak_zone == "Anti-Seize":
            return self._last_demand > 0.0
        anti_seize = getattr(self.coordinator, "anti_seize_manager", None)
        if anti_seize is not None and getattr(anti_seize, "is_running", False) is True:
            return self._last_demand > 0.0
        if not self.coordinator.get_master_state():
            return False
        if self.coordinator.is_dhw_active:
            return False
        return self._last_demand > 0.0

    async def _force_boiler_on(self) -> None:
        """Actually turn the boiler on and set locks."""
        if not self.boiler_switch:
            return

        boiler_state = self.hass.states.get(self.boiler_switch)
        if boiler_state is None or boiler_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            _LOGGER.debug("Boiler switch %s is not available yet, skipping command", self.boiler_switch)
            return

        was_off = boiler_state.state != STATE_ON
        has_pending_off = self._pending_command is not None and self._pending_command[0] == "off"

        if not was_off and not has_pending_off:
            _LOGGER.debug("Boiler switch %s is already ON, skipping redundant turn_on command", self.boiler_switch)
            return

        kwargs = {"blocking": False}

        await self.hass.services.async_call(
            "switch",
            SERVICE_TURN_ON,
            {ATTR_ENTITY_ID: self.boiler_switch},
            **kwargs,
        )
        if was_off or has_pending_off:
            self._last_boiler_change = time.monotonic()
            self._pending_command = ("on", time.monotonic())

            if hasattr(self.coordinator, "reset_last_active_time"):
                self.coordinator.reset_last_active_time()
            self.coordinator.record_diagnostic_event("BOILER_SWITCH_ON", {"switch": self.boiler_switch, "reason": self._status_reason})
            _LOGGER.info("Boiler forced ON (reason: %s)", self._status_reason)

    async def _force_boiler_off(self) -> None:
        """Actually turn the boiler off and set locks."""
        if not self.boiler_switch:
            return

        boiler_state = self.hass.states.get(self.boiler_switch)
        if boiler_state is None or boiler_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            _LOGGER.debug("Boiler switch %s is not available yet, skipping command", self.boiler_switch)
            return

        was_on = boiler_state.state == STATE_ON
        has_pending_on = self._pending_command is not None and self._pending_command[0] == "on"

        if not was_on and not has_pending_on:
            _LOGGER.debug("Boiler switch %s is already OFF, skipping redundant turn_off command", self.boiler_switch)
            return

        kwargs = {"blocking": False}

        await self.hass.services.async_call(
            "switch",
            SERVICE_TURN_OFF,
            {ATTR_ENTITY_ID: self.boiler_switch},
            **kwargs,
        )
        if was_on or has_pending_on:
            self._last_boiler_change = time.monotonic()
            self._pending_command = ("off", time.monotonic())

            self.coordinator.record_diagnostic_event("BOILER_SWITCH_OFF", {"switch": self.boiler_switch, "reason": self._status_reason})
            _LOGGER.info("Boiler forced OFF (reason: %s)", self._status_reason)

    async def async_emergency_off(self) -> None:
        """Fallback for emergency off and anti-seize."""
        if self._pending_boiler_task:
            self._pending_boiler_task.cancel()
            self._pending_boiler_task = None
        self._trv_wait_start = None
        if hasattr(self._boiler_pwm, "reset"):
            self._boiler_pwm.reset()
        self._status_reason = "OFF - Emergency/Master OFF"
        boiler_state = self.hass.states.get(self.boiler_switch) if self.boiler_switch else None
        if boiler_state is None or boiler_state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
            _LOGGER.debug("Boiler switch %s is not available yet, skipping emergency off", self.boiler_switch)
            return
        if boiler_state.state == STATE_OFF:
            self._last_known_boiler_on = False
            if self._pending_command is not None and self._pending_command[0] == "off":
                self._pending_command = None
            diag = getattr(self.coordinator, "plant_diagnostics", None)
            if diag and hasattr(diag, "record_boiler_state") and getattr(diag, "_current_boiler_start", None) is not None:
                diag.record_boiler_state(False)
        has_pending_on = self._pending_command is not None and self._pending_command[0] == "on"
        if boiler_state.state == STATE_ON or has_pending_on:
            await self._force_boiler_off()

    async def async_update(self, demand: float, peak_zone: str | None, frost_emergency: bool) -> None:
        """Feed Peak Load to PWM Engine and control the relay."""
        self._last_demand = demand
        self._last_peak_zone = peak_zone
        self._last_frost_emergency = frost_emergency
        wanted_state = self._boiler_pwm.calculate(demand)

        boiler_state = self.hass.states.get(self.boiler_switch) if self.boiler_switch else None
        if self.boiler_switch:
            if boiler_state is None or boiler_state.state in ("unavailable", "unknown"):
                if demand > 0 and not self._unavailable_warned:
                    _LOGGER.warning(
                        "Configured boiler_switch %s is %s (demand=%.1f%%)",
                        self.boiler_switch,
                        "missing" if boiler_state is None else boiler_state.state,
                        demand,
                    )
                    self._unavailable_warned = True
            else:
                self._unavailable_warned = False
        current_boiler_on = boiler_state is not None and boiler_state.state == STATE_ON
        is_valid_state = boiler_state is not None and boiler_state.state in (STATE_ON, STATE_OFF)

        if current_boiler_on and hasattr(self.coordinator, "reset_last_active_time"):
            self.coordinator.reset_last_active_time()

        if is_valid_state:
            if current_boiler_on and not self._last_known_boiler_on:
                if self._pending_command is None or self._pending_command[0] != "on":
                    self._last_boiler_change = time.monotonic()
            elif not current_boiler_on and self._last_known_boiler_on:
                if self._pending_command is None or self._pending_command[0] != "off":
                    self._last_boiler_change = time.monotonic()
            self._last_known_boiler_on = current_boiler_on

        # Diagnostics follow the CONFIRMED entity state, not the command sent
        diag = getattr(self.coordinator, "plant_diagnostics", None)
        if diag and hasattr(diag, "record_boiler_state"):
            if current_boiler_on and diag._current_boiler_start is None:
                diag.record_boiler_state(True)
            elif boiler_state is not None and boiler_state.state == STATE_OFF and diag._current_boiler_start is not None:
                diag.record_boiler_state(False)
        if self._pending_command is not None:
            cmd, ts = self._pending_command
            if (cmd == "on" and current_boiler_on) or (
                cmd == "off" and boiler_state is not None and boiler_state.state == STATE_OFF
            ):
                self._pending_command = None
            elif time.monotonic() - ts > COMMAND_CONFIRM_TIMEOUT:
                _LOGGER.warning("Boiler switch %s did not confirm '%s' within %ss", self.boiler_switch, cmd, COMMAND_CONFIRM_TIMEOUT)
                self.coordinator.record_diagnostic_event("BOILER_COMMAND_TIMEOUT", {"switch": self.boiler_switch, "command": cmd})
                self._pending_command = None

        # DHW & Cooling priorities: heating request is suppressed, so release the relay even if min_cycle_on is active
        dhw_override = bool(getattr(self.coordinator, "is_dhw_active", False)) and not frost_emergency
        cooling_override = getattr(self.coordinator, "master_hvac_mode", None) == HVAC_MODE_COOL and not frost_emergency
        has_pending_on = self._pending_command is not None and self._pending_command[0] == "on"
        has_pending_off = self._pending_command is not None and self._pending_command[0] == "off"

        if wanted_state and not current_boiler_on:
            if has_pending_on:
                self._status_reason = f"ON - Demand {round(demand, 1)}% from {peak_zone or 'Zone'}"
                return
            time_since_change = time.monotonic() - self._last_boiler_change
            min_off_sec = self._min_cycle_off * 60
            if time_since_change < min_off_sec and not frost_emergency:
                self.cancel_pending_tasks()
                self._status_reason = f"HOLD_OFF - min_cycle_off active ({round(min_off_sec - time_since_change)}s remaining)"
                _LOGGER.debug("PWM Tick: Boiler wants to turn ON, but min_cycle_off (%.0fs) hasn't elapsed. Waiting...", min_off_sec)
                return

            _LOGGER.debug("PWM Tick: Boiler -> ON (Peak Demand: %.1f%%)", demand)

            trvs_ready, has_any_trvs = evaluate_trvs_ready(self.hass, self.coordinator)
            if not trvs_ready and has_any_trvs and not frost_emergency and peak_zone != "Anti-Seize":
                if self._trv_wait_start is None:
                    self._trv_wait_start = time.monotonic()
                elapsed = time.monotonic() - self._trv_wait_start
                if elapsed < 120.0:
                    self.cancel_pending_tasks()
                    self._status_reason = f"HOLD_TRV_CLOSED - Waiting for TRVs to open ({round(120.0 - elapsed)}s remaining)"
                    _LOGGER.warning("PWM Tick: Boiler wants to turn ON, but no TRVs are open > 10%%. Waiting for TRVs to open (%.0fs/120s)", elapsed)
                    return
                _LOGGER.info("PWM Tick: TRV opening grace period (120s) elapsed. Proceeding with boiler ignition.")
                trvs_ready = True

            self._trv_wait_start = None

            if self._valve_delay > 0 and peak_zone != "Anti-Seize":
                if not self._pending_boiler_task:
                    await self._async_sync_switch_zones_before_ignition()
                    self._status_reason = f"WAITING_VALVES - Valve delay active ({self._valve_delay}s)"
                    _LOGGER.debug("Waiting %s seconds for valves to open...", self._valve_delay)
                    self._schedule_boiler_check(self._valve_delay, True)
            else:
                await self._async_sync_switch_zones_before_ignition()
                self._status_reason = f"ON - Demand {round(demand, 1)}% from {peak_zone or 'Zone'}"
                await self._force_boiler_on()
        elif not wanted_state:
            self._trv_wait_start = None
            if current_boiler_on and has_pending_off:
                self._status_reason = f"OFF - Cycle ended (Peak Demand: {round(demand, 1)}%)"
                return
            time_since_change = time.monotonic() - self._last_boiler_change
            min_on_sec = self._min_cycle_on * 60
            if current_boiler_on and time_since_change < min_on_sec and not dhw_override and not cooling_override:
                self._status_reason = f"HOLD_ON - min_cycle_on active ({round(min_on_sec - time_since_change)}s remaining)"
                _LOGGER.debug("PWM Tick: Boiler wants to turn OFF, but min_cycle_on (%.0fs) hasn't elapsed. Waiting...", min_on_sec)
                return

            if self._pending_boiler_task:
                _LOGGER.debug("PWM Tick: Cancelling pending valve-delay task (Peak Demand: %.1f%%)", demand)
                self._pending_boiler_task.cancel()
                self._pending_boiler_task = None
            if current_boiler_on:
                self._status_reason = f"OFF - Cycle ended (Peak Demand: {round(demand, 1)}%)"
                _LOGGER.debug("PWM Tick: Boiler -> OFF (Peak Demand: %.1f%%)", demand)
                await self._force_boiler_off()
            else:
                self._status_reason = f"OFF - Idle (Peak Demand: {round(demand, 1)}%)"
        else:
            self._status_reason = f"ON - Heating (Peak Demand: {round(demand, 1)}% from {peak_zone or 'Zone'})"
