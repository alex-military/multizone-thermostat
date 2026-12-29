"""TRV and Switch synchronization logic for Multizone Thermostat."""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
import logging
import math
import re
import time
from typing import Any

import homeassistant.util.dt as dt_util
from homeassistant.components.climate import HVACMode
from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_ON, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant, Context, State, Event

from .pwm_engine import PWMEngine
from .const import (
    KEY_PHYSICAL_SYNC_PREFIX,
    VALVE_SCALE_VOLT,
    DEFAULT_VALVE_SCALE,
    DEFAULT_MIN_CYCLE_ON,
    DEFAULT_MIN_CYCLE_OFF,
    CONF_ZONE_EMITTER_TYPE,
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    EMITTER_TYPE_FANCOIL,
    DEFAULT_ZONE_EMITTER_TYPE,
    TRV_CALIB_MODE_AUTO,
    TRV_CALIB_MODE_OFFSET,
    TRV_CALIB_MODE_EXTERNAL,
    TRV_CALIB_MODE_DISABLED,
    TRV_CALIB_MODES,
    DEFAULT_TRV_CALIB_MODE,
    DEFAULT_EXTERNAL_TEMP_HEARTBEAT_S,
    DEFAULT_EXTERNAL_TEMP_MIN_INTERVAL_S,
    DEFAULT_OFFSET_MIN_INTERVAL_S,
    DEFAULT_OFFSET_DEADBAND_C,
    DEFAULT_OFFSET_SETTLE_S,
    DEFAULT_OFFSET_MAX_UNRESPONSIVE,
    TRV_CONTROL_MODE_STANDARD,
    TRV_CONTROL_MODE_DEMAND_DRIVEN,
    TRV_CONTROL_MODES,
    DEFAULT_TRV_CONTROL_MODE,
    DEFAULT_TRV_OPEN_BOOST,
    DEFAULT_TRV_CLOSE_OFFSET,
    DEFAULT_TRV_DEMAND_OPEN_THRESHOLD,
    DEFAULT_TRV_DEMAND_DEBOUNCE_S,
    ZONE_ROLE_HYDRONIC,
    get_state_temp_unit,
    to_celsius,
    from_celsius,
)

_LOGGER = logging.getLogger(__name__)

EMITTER_PWM_INTERVALS: dict[str, float] = {
    EMITTER_TYPE_RADIATOR: 900.0,    # 15 min default for radiators
    EMITTER_TYPE_UNDERFLOOR: 1800.0, # 30 min default for underfloor
    EMITTER_TYPE_FANCOIL: 600.0,     # 10 min default for fan coils
}


from .sync import (
    ProportionalValveSyncMixin,
    SwitchPwmSyncMixin,
    TrvCalibrationMixin,
    TrvSyncMixin,
)


class ZoneSyncManager(
    TrvCalibrationMixin,
    TrvSyncMixin,
    SwitchPwmSyncMixin,
    ProportionalValveSyncMixin,
):
    """Manages the synchronization of state from virtual zone to physical TRVs, Switches, and Proportional Valves."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: Any,
        zone_name: str,
        entity_id: str,
        climates: list[str],
        switches: list[str],
        calibrations: dict[str, str],
        valves: list[str] | None = None,
        valve_scale: str = DEFAULT_VALVE_SCALE,
        authoritative_sync: bool = False,
        emitter_type: str = DEFAULT_ZONE_EMITTER_TYPE,
        calibration_mode: str = DEFAULT_TRV_CALIB_MODE,
        trv_sensor_selects: dict[str, str] | None = None,
        ext_temp_heartbeat_s: float = DEFAULT_EXTERNAL_TEMP_HEARTBEAT_S,
        ext_temp_min_interval_s: float = DEFAULT_EXTERNAL_TEMP_MIN_INTERVAL_S,
        offset_min_interval_s: float = DEFAULT_OFFSET_MIN_INTERVAL_S,
        offset_deadband_c: float = DEFAULT_OFFSET_DEADBAND_C,
        offset_settle_s: float = DEFAULT_OFFSET_SETTLE_S,
        offset_max_unresponsive: int = DEFAULT_OFFSET_MAX_UNRESPONSIVE,
        trv_control_mode: str = DEFAULT_TRV_CONTROL_MODE,
        trv_open_boost: float = DEFAULT_TRV_OPEN_BOOST,
        trv_close_offset: float = DEFAULT_TRV_CLOSE_OFFSET,
        trv_demand_open_threshold: float = DEFAULT_TRV_DEMAND_OPEN_THRESHOLD,
        trv_demand_debounce_s: float = DEFAULT_TRV_DEMAND_DEBOUNCE_S,
        invert_switch: bool = False,
        invert_valve: bool = False,
    ) -> None:
        """Initialize the sync manager."""
        self.hass = hass
        self._coordinator = coordinator
        self._zone_name = zone_name
        self._entity_id = entity_id
        self._climates = climates
        self._switches = switches
        self._valves = valves or []
        self._valve_scale = valve_scale
        self._invert_switch = bool(invert_switch)
        self._invert_valve = bool(invert_valve)
        self._calibrations = calibrations
        self._authoritative_sync = bool(authoritative_sync)
        self._calibration_mode = (
            calibration_mode
            if calibration_mode in TRV_CALIB_MODES
            else DEFAULT_TRV_CALIB_MODE
        )
        self._trv_sensor_selects: dict[str, str] = dict(trv_sensor_selects or {})
        self._ext_temp_heartbeat_s = float(ext_temp_heartbeat_s)
        self._ext_temp_min_interval_s = float(ext_temp_min_interval_s)
        self._offset_min_interval_s = max(0.0, float(offset_min_interval_s))
        self._offset_deadband_c = max(0.0, float(offset_deadband_c))
        self._offset_settle_s = max(0.0, float(offset_settle_s))
        self._offset_max_unresponsive = max(1, int(offset_max_unresponsive))
        self._last_ext_temp_push: dict[str, tuple[float, float]] = {}
        self._last_offset_write_ts: dict[str, float] = {}
        self._last_written_calib: dict[str, float] = {}
        self._offset_unresponsive_count: dict[str, int] = {}
        self._offset_stalled: dict[str, bool] = {}
        self._last_valve_positions: dict[str, float] = {}

        self._trv_control_mode = (
            trv_control_mode if trv_control_mode in TRV_CONTROL_MODES else DEFAULT_TRV_CONTROL_MODE
        )
        try:
            self._trv_open_boost = max(0.0, min(5.0, float(trv_open_boost)))
        except (ValueError, TypeError):
            self._trv_open_boost = DEFAULT_TRV_OPEN_BOOST
        try:
            self._trv_close_offset = max(0.0, min(5.0, float(trv_close_offset)))
        except (ValueError, TypeError):
            self._trv_close_offset = DEFAULT_TRV_CLOSE_OFFSET
        try:
            self._trv_demand_open_threshold = max(0.0, min(100.0, float(trv_demand_open_threshold)))
        except (ValueError, TypeError):
            self._trv_demand_open_threshold = DEFAULT_TRV_DEMAND_OPEN_THRESHOLD
        try:
            self._trv_demand_debounce_s = max(0.0, float(trv_demand_debounce_s))
        except (ValueError, TypeError):
            self._trv_demand_debounce_s = DEFAULT_TRV_DEMAND_DEBOUNCE_S
        self._demand_valve_open: bool | None = None
        self._last_demand_switch_mono: float | None = None

        self._sync_lock = asyncio.Lock()
        self._trv_event_lock = self._sync_lock
        self._last_known_trv_targets: dict[str, float] = {}
        self._pending_trv_targets: dict[str, float] = {}
        self._pending_calib: dict[str, tuple[float, float, float]] = {}
        self._internal_context = Context()

        self._emitter_type = emitter_type
        min_on_s = float(getattr(coordinator, "_min_cycle_on", DEFAULT_MIN_CYCLE_ON)) * 60.0
        min_off_s = float(getattr(coordinator, "_min_cycle_off", DEFAULT_MIN_CYCLE_OFF)) * 60.0
        base_pwm_interval = EMITTER_PWM_INTERVALS.get(emitter_type, 900.0)
        self._base_pwm_interval = base_pwm_interval
        self._local_pwm = PWMEngine(
            pwm_interval=base_pwm_interval,
            min_on=min_on_s,
            min_off=min_off_s,
            phase_locked=True,
        )
        self._local_pwm_state = False
        self._last_pwm_change: float = time.monotonic()

        self.trv_health: dict[str, dict[str, Any]] = {
            trv: {
                "sync_status": "INITIALIZED",
                "last_command_target": None,
                "last_command_mode": None,
                "last_command_time": None,
                "last_ack_time": None,
                "last_reported_temp": None,
                "latency_s": None,
                "consecutive_timeouts": 0,
                "last_error": None,
            }
            for trv in self._climates
        }

    @property
    def internal_context(self) -> Context:
        """Return the internal context used to flag self-generated events."""
        return self._internal_context

    @property
    def _sync_switch_key(self) -> str:
        """Return the dynamic key for physical sync persistence."""
        safe_name = self._zone_name.lower().replace(" ", "_").replace("-", "_")
        safe_name = "".join(c for c in safe_name if c.isalnum() or c == "_")
        return f"{KEY_PHYSICAL_SYNC_PREFIX}{safe_name}"

    def get_trv_health(self) -> dict[str, Any]:
        """Return sanitized TRV health statistics."""
        sanitized = {}
        for trv, health in self.trv_health.items():
            entry = dict(health)
            entry.pop("last_command_time_monotonic", None)
            sanitized[trv] = entry
        return sanitized

    def init_known_targets(self) -> None:
        """Initialize known targets from HA states."""
        for trv in self._climates:
            st = self.hass.states.get(trv)
            if st and st.attributes.get(ATTR_TEMPERATURE) is not None:
                try:
                    self._last_known_trv_targets[trv] = to_celsius(
                        float(st.attributes[ATTR_TEMPERATURE]), get_state_temp_unit(st), self.hass
                    )
                except (ValueError, TypeError):
                    pass

    def _is_frost_emergency_override(self) -> bool:
        """Return True if frost emergency requires opening this zone's valves."""
        coord = getattr(self, "_coordinator", None)
        if coord is None:
            return False
        frost_mgr = getattr(coord, "frost_manager", None)
        if frost_mgr is not None and hasattr(frost_mgr, "is_zone_in_frost_emergency"):
            try:
                if frost_mgr.is_zone_in_frost_emergency(self._entity_id) is True:
                    return True
            except Exception:
                pass
        return False

    def _is_safety_open_override(self) -> bool:
        """Return True if frost emergency or anti-seize requires opening this zone's valves."""
        if self._is_frost_emergency_override():
            return True
        coord = getattr(self, "_coordinator", None)
        if coord is None:
            return False
        anti_seize_mgr = getattr(coord, "anti_seize_manager", None)
        if anti_seize_mgr is not None and (
            getattr(anti_seize_mgr, "is_running", None) is True
            or getattr(anti_seize_mgr, "_running", None) is True
        ):
            return True
        return False

