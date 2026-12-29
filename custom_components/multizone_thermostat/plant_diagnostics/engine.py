"""HVAC Plant Diagnostics, Anomaly Detection & Building Energy Efficiency Engine."""
from __future__ import annotations

import logging
import time
from typing import Any
from collections import deque

from ..const import CONF_ZONE_NAME, MODE_CENTRAL, MODE_NONE, make_zone_entity_id, resolve_zone_id_safe
from ..boiler.circulator_controller import CirculatorManager
from ..boiler.mixing_valve_controller import MixingValveManager
from .const import (
    ANOMALY_NONE,
    ANOMALY_VALVE_STUCK_CLOSED,
    ANOMALY_GHOST_HEATING,
    ANOMALY_STALE_SENSOR,
    ANOMALY_BOILER_FAULT,
    ANOMALY_BOILER_LOW_PRESSURE,
    ANOMALY_LOW_BATTERY,
    ANOMALY_SENSOR_FAULT,
    ANOMALY_SENSOR_TIMEOUT,
)

from .anomalies import (
    get_battery_level,
    get_zone_battery_level,
    get_opentherm_diagnostics,
    evaluate_zone_anomalies,
)
from .efficiency import (
    get_zone_energy_class,
    get_zone_thermal_retention_hours,
    get_zone_radiator_sizing,
)

_LOGGER = logging.getLogger(__name__)


class PlantDiagnosticsEngine:
    """Evaluates physical heating plant health, detects anomalies and computes building efficiency."""

    def __init__(self, coordinator: Any) -> None:
        """Initialize the plant diagnostics engine."""
        self.coordinator = coordinator
        self.hass = coordinator.hass

        # Multi-generator tracking (L2 fix: isolated per generator)
        self._generator_on_events: dict[str, deque[float]] = {}
        self._generator_run_intervals: dict[str, deque[tuple[float, float]]] = {}
        self._current_generator_start: dict[str, float | None] = {}
        self._boiler_on_events: deque[float] = deque(maxlen=200) # Timestamps when boiler turned ON
        self._boiler_run_intervals: deque[tuple[float, float]] = deque(maxlen=1000) # (start, end)
        self._current_boiler_start: float | None = None

        # Zone tracking state for anomalies
        self._zone_anomaly_state: dict[str, dict[str, Any]] = {}
        for zone in coordinator.zones:
            climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
            self._zone_anomaly_state[climate_id] = {
                "active_anomaly": ANOMALY_NONE,
                "anomaly_details": "No anomaly detected",
                "high_demand_start_time": None,
                "high_demand_start_temp": None,
                "ghost_heat_start_temp": None,
                "last_temp_seen": None,
                "last_temp_time": None,
                "last_heating_time": None,
            }

    # ------------------------------------------------------------------
    # Boiler Metrics
    # ------------------------------------------------------------------

    def record_generator_state(self, generator_id: str, is_on: bool) -> None:
        """Record an individual generator switch ON or OFF transition (L2 fix)."""
        now = time.monotonic()
        try:
            if generator_id not in self._generator_on_events:
                self._generator_on_events[generator_id] = deque(maxlen=200)
                self._generator_run_intervals[generator_id] = deque(maxlen=1000)
                self._current_generator_start[generator_id] = None

            cur_start = self._current_generator_start[generator_id]
            if is_on:
                if cur_start is None:
                    self._generator_on_events[generator_id].append(now)
                    self._current_generator_start[generator_id] = now
                    if generator_id in ("gas", "boiler"):
                        self._boiler_on_events.append(now)
                        self._current_boiler_start = now
            else:
                if cur_start is not None:
                    self._generator_run_intervals[generator_id].append((cur_start, now))
                    self._current_generator_start[generator_id] = None
                    if generator_id in ("gas", "boiler"):
                        self._boiler_run_intervals.append((cur_start, now))
                        self._current_boiler_start = None
        except Exception as err:
            _LOGGER.debug("Error recording generator state (%s): %s", generator_id, err)

    def record_boiler_state(self, is_on: bool) -> None:
        """Record a boiler switch ON or OFF transition (backward compatible)."""
        self.record_generator_state("gas", is_on)

    def is_any_generator_running(self) -> bool:
        """Return True if at least one generator is actively running."""
        if any(v is not None for v in self._current_generator_start.values()) or (self._current_boiler_start is not None):
            return True
        boiler_mode = getattr(self.coordinator, "boiler_mode", None)
        enable_hp = getattr(self.coordinator, "enable_heat_pump", False) is True
        if boiler_mode in (MODE_CENTRAL, MODE_NONE) and not enable_hp:
            orch = getattr(self.coordinator, "plant_orchestrator", None)
            last_agg = getattr(orch, "last_aggregate", None) if orch is not None else None
            agg_demand = getattr(last_agg, "demand", None)
            if isinstance(agg_demand, (int, float)) and not isinstance(agg_demand, bool) and float(agg_demand) > 0.0:
                return True
            zone_demands = getattr(self.coordinator, "zone_demands", None)
            if isinstance(zone_demands, dict) and any(
                isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) > 0.0
                for v in zone_demands.values()
            ):
                return True
        return False

    def _resolve_default_generator_id(self, generator_id: str | None) -> str:
        """Resolve which generator track to inspect when generator_id is omitted."""
        if generator_id:
            return generator_id
        gas_enabled = getattr(self.coordinator, "enable_gas_heater", True) is not False
        hp_enabled = getattr(self.coordinator, "enable_heat_pump", False) is True
        if not gas_enabled and hp_enabled:
            return "heat_pump"
        if (
            "gas" not in self._generator_on_events
            and "heat_pump" in self._generator_on_events
            and not self._boiler_on_events
        ):
            return "heat_pump"
        return "gas"

    def get_boiler_cycles_per_hour(self, generator_id: str | None = None) -> int:
        """Calculate generator ignition cycles in the past 60 minutes."""
        now = time.monotonic()
        one_hour_ago = now - 3600.0
        eff_gen = self._resolve_default_generator_id(generator_id)
        if eff_gen in self._generator_on_events:
            return sum(1 for t in self._generator_on_events[eff_gen] if t >= one_hour_ago)
        if generator_id is None and "gas" in self._generator_on_events:
            return sum(1 for t in self._generator_on_events["gas"] if t >= one_hour_ago)
        if generator_id is not None:
            return 0
        return sum(1 for t in self._boiler_on_events if t >= one_hour_ago)

    def get_boiler_daily_runtime_hours(self, generator_id: str | None = None) -> float:
        """Calculate total running hours in the past 24 hours."""
        now = time.monotonic()
        twenty_four_hours_ago = now - 86400.0
        total_seconds = 0.0
        eff_gen = self._resolve_default_generator_id(generator_id)

        if eff_gen in self._generator_run_intervals:
            target_intervals = list(self._generator_run_intervals[eff_gen])
            cur_start = self._current_generator_start.get(eff_gen)
        elif generator_id is None and "gas" in self._generator_run_intervals:
            target_intervals = list(self._generator_run_intervals["gas"])
            cur_start = self._current_generator_start.get("gas")
        elif generator_id is not None:
            return 0.0
        else:
            target_intervals = list(self._boiler_run_intervals)
            cur_start = self._current_boiler_start

        for start, end in target_intervals:
            if end >= twenty_four_hours_ago:
                actual_start = max(start, twenty_four_hours_ago)
                total_seconds += max(0.0, end - actual_start)

        if cur_start is not None:
            actual_start = max(cur_start, twenty_four_hours_ago)
            total_seconds += max(0.0, now - actual_start)

        return round(total_seconds / 3600.0, 1)

    # ------------------------------------------------------------------
    # Delegation to Modules
    # ------------------------------------------------------------------

    def get_battery_level(self, entity_id: str) -> int | None:
        return get_battery_level(self.hass, entity_id)

    def get_zone_battery_level(self, climate_id: str) -> int | None:
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        return get_zone_battery_level(self.coordinator, self.hass, climate_id)

    def get_opentherm_diagnostics(self) -> dict[str, Any]:
        return get_opentherm_diagnostics(self.coordinator, self.hass)

    def evaluate_zone_anomalies(self, climate_id: str) -> tuple[str, str]:
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        state = self._zone_anomaly_state.setdefault(climate_id, {
            "active_anomaly": ANOMALY_NONE,
            "anomaly_details": "No anomaly detected",
            "high_demand_start_time": None,
            "high_demand_start_temp": None,
            "ghost_heat_start_temp": None,
            "last_temp_seen": None,
            "last_temp_time": None,
            "last_heating_time": None,
            "trv_closed_start_time": None,
        })
        boiler_on = self.coordinator.get_master_state() and self.is_any_generator_running()
        return evaluate_zone_anomalies(self.coordinator, self.hass, climate_id, state, boiler_on)

    def get_zone_energy_class(self, climate_id: str) -> str:
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        return get_zone_energy_class(self.coordinator, self.hass, climate_id)

    def get_zone_thermal_retention_hours(self, climate_id: str) -> float | None:
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        return get_zone_thermal_retention_hours(self.coordinator, climate_id)

    def get_zone_radiator_sizing(self, climate_id: str) -> str:
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        return get_zone_radiator_sizing(self.coordinator, climate_id)

    def has_critical_sensor_fault(self, climate_id: str) -> bool:
        """Return True if the zone sensor has an implausible reading or critical watchdog timeout."""
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        state = self._zone_anomaly_state.get(climate_id)
        if not state:
            return False
        anomaly = state.get("active_anomaly")
        if anomaly == ANOMALY_SENSOR_TIMEOUT and state.get("fallback_ok"):
            # Degraded: a valid TRV fallback measurement exists, keep heating.
            return False
        return anomaly in (ANOMALY_SENSOR_FAULT, ANOMALY_SENSOR_TIMEOUT)

    def get_plant_health_summary(self) -> dict[str, Any]:
        """
        Return the overall plant health rating, active anomaly count, and status details.
        """
        anomalies_found = []
        for zone in self.coordinator.zones:
            climate_id = make_zone_entity_id(zone[CONF_ZONE_NAME])
            anomaly_type, desc = self.evaluate_zone_anomalies(climate_id)
            if anomaly_type != ANOMALY_NONE:
                anomalies_found.append({
                    "zone": zone["name"],
                    "climate_id": climate_id,
                    "type": anomaly_type,
                    "description": desc,
                })

        # Check boiler short-cycling (> 5 cycles / hour)
        cycles = self.get_boiler_cycles_per_hour()
        if cycles > 5:
            anomalies_found.append({
                "zone": "Boiler",
                "climate_id": "boiler",
                "type": "short_cycling",
                "description": f"High cycle frequency: {cycles} cycles/hour (possible wear or oversizing)",
            })

        # OpenTherm Diagnostics & Anomalies
        ot_diag = self.get_opentherm_diagnostics()
        if ot_diag.get("enabled"):
            # Check Low Pressure
            press = ot_diag.get("water_pressure")
            if press is not None and press < 0.8:
                anomalies_found.append({
                    "zone": "Boiler Plant",
                    "climate_id": "boiler_pressure",
                    "type": ANOMALY_BOILER_LOW_PRESSURE,
                    "description": f"Low circuit pressure ({press:.1f} bar). Refill circuit to 1.2 - 1.5 bar",
                })
            # Check Boiler Fault
            if ot_diag.get("fault_active"):
                code = ot_diag.get("fault_code", "Active")
                anomalies_found.append({
                    "zone": "Boiler Plant",
                    "climate_id": "boiler_fault",
                    "type": ANOMALY_BOILER_FAULT,
                    "description": f"OpenTherm generator fault alarm (Code: {code})",
                })

        # Phase 12 — External circulators & mixing valves health checks
        circ_mgr = getattr(self.coordinator, "circulator_manager", None)
        if isinstance(circ_mgr, CirculatorManager) and circ_mgr.has_circulators:
            for cid, cfg in circ_mgr.configs.items():
                st = circ_mgr.get_state(cid)
                if st is None:
                    continue
                if st.fault == "entity_unavailable":
                    anomalies_found.append({
                        "zone": cfg.name,
                        "climate_id": f"circulator_{cid}",
                        "type": "circulator_fault",
                        "description": st.status_reason,
                    })
                elif st.fault == "return_sensor_fallback":
                    anomalies_found.append({
                        "zone": cfg.name,
                        "climate_id": f"circulator_{cid}",
                        "type": "circulator_return_fallback",
                        "description": "Return sensor unavailable; running in demand fallback mode",
                    })
                if st.delta_t_anomaly in ("low_delta_t", "high_delta_t"):
                    anomalies_found.append({
                        "zone": cfg.name,
                        "climate_id": f"circulator_{cid}",
                        "type": f"circulator_{st.delta_t_anomaly}",
                        "description": f"Abnormal ΔT ({st.measured_delta_t}°C)",
                    })

        mixer_mgr = getattr(self.coordinator, "mixing_valve_manager", None)
        if isinstance(mixer_mgr, MixingValveManager) and mixer_mgr.has_mixing_valves:
            for mid, cfg in mixer_mgr.configs.items():
                st = mixer_mgr.get_state(mid)
                if st is not None and st.is_anomaly:
                    anomalies_found.append({
                        "zone": cfg.name,
                        "climate_id": f"mixer_{mid}",
                        "type": f"mixer_{st.safety_state}",
                        "description": st.status_reason,
                    })

        if not anomalies_found:
            status = "optimal"
            label = "Optimal"
        elif any(
            a["type"] in (
                ANOMALY_VALVE_STUCK_CLOSED,
                ANOMALY_GHOST_HEATING,
                ANOMALY_STALE_SENSOR,
                ANOMALY_BOILER_FAULT,
                "circulator_fault",
                "mixer_emergency_trip",
                "mixer_manual_lockout",
                "mixer_actuator_fault",
                "mixer_sensor_fault",
                "mixer_condensation_lockout",
                "mixer_inversion_fault",
            )
            for a in anomalies_found
        ):
            status = "critical"
            label = "Critical"
        else:
            status = "warning"
            label = "Warning"

        return {
            "status": status,
            "label": label,
            "anomalies_count": len(anomalies_found),
            "anomalies": anomalies_found,
            "cycles_per_hour": cycles,
            "daily_runtime_hours": self.get_boiler_daily_runtime_hours(),
            "opentherm": ot_diag,
        }
