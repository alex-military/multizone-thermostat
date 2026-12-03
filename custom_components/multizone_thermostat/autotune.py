import logging
import math
import statistics
import time
from collections import deque
from datetime import datetime
from typing import Any

_LOGGER = logging.getLogger(__name__)


class PassiveAutotuneObserver:
    """
    Observes natural ON/OFF cycles (Hysteresis) to calculate PID parameters
    using the Ziegler-Nichols Open-Loop / Reaction Curve method for integrating processes.
    """

    STATE_IDLE = "idle"
    STATE_HEATING = "heating"
    STATE_COOLING = "cooling"
    STATE_COMPLETED = "completed"

    HISTORY_MIN_INTERVAL = 30.0
    HISTORY_MIN_TEMP_DELTA = 0.05
    MIN_CYCLE_DURATION_SECONDS = 180.0
    WEEKLY_INTERVAL_SECONDS = 604800.0
    WEEKLY_EMA_ALPHA = 0.15
    WEEKLY_MAX_STEP_PCT = 0.10
    WEEKLY_MIN_CANDIDATES = 3
    WEEKLY_MIN_DEMAND = 85.0
    WEEKLY_MIN_DURATION = 300.0
    WEEKLY_MIN_DT = 0.4

    GUARDRAIL_MIN_CYCLES = 2
    GUARDRAIL_MAX_DAYS = 7.0
    GUARDRAIL_OVERSHOOT_DEGRADATION_C = 0.25
    GUARDRAIL_MAX_ABSOLUTE_OVERSHOOT_C = 0.45

    MIN_TI_SECONDS = 900.0
    MAX_AUTOTUNE_KI = 0.15
    MAX_TD_SECONDS = 60.0
    MAX_AUTOTUNE_KD = 500.0
    SIMC_TAU_C_FACTOR = 2.0
    SIMC_MIN_TAU_C = 600.0

    @classmethod
    def _derive_pid_from_fopdt(cls, L: float, effective_slope: float) -> tuple[float, float, float]:
        """Derive calm SIMC (Skogestad IMC) PID gains from FOPDT parameters (L, effective_slope)."""
        tau_c = max(cls.SIMC_TAU_C_FACTOR * L, cls.SIMC_MIN_TAU_C)
        kp_calc = 100.0 / (effective_slope * (tau_c + L))
        kp_calc = min(max(kp_calc, 10.0), 500.0)
        ti_calc = max(cls.MIN_TI_SECONDS, 4.0 * (tau_c + L))
        td_calc = min(cls.MAX_TD_SECONDS, 0.25 * L)
        ki_calc = round(min(cls.MAX_AUTOTUNE_KI, kp_calc / ti_calc), 5) if ti_calc > 0 else 0.0
        kd_calc = round(min(cls.MAX_AUTOTUNE_KD, kp_calc * td_calc), 2)
        return kp_calc, ki_calc, kd_calc

    def __init__(self, zone_name: str, required_cycles: int = 3):
        self.zone_name = zone_name
        self.required_cycles = required_cycles
        self.state = self.STATE_IDLE

        self.history = deque(maxlen=1000)  # Stores (timestamp, temperature)
        self.completed_cycles = []         # Stores dict of {L, slope, Kp, Ki, Kd}
        self.weekly_candidates = []        # Stores post-completion high-demand ramp candidates
        self.last_weekly_update = 0.0

        self.cycle_start_time = None
        self.cycle_start_temp = None
        self._last_hist_time = None
        self._last_hist_temp = None

        self._ramp_active = False
        self._ramp_start_mono = None
        self._ramp_start_temp = None
        self._ramp_history = deque(maxlen=1000)
        self._ramp_demand_sum = 0.0
        self._ramp_demand_count = 0
        self._last_ramp_hist_time = None
        self._last_ramp_hist_temp = None

        self._was_idle_before_ramp: bool = True
        self._last_sample_mono: float | None = None
        self._baseline_kp: float = 0.0
        self._baseline_ki: float = 0.0
        self._baseline_kd: float = 0.0

        self.kp = 0.0
        self.ki = 0.0
        self.kd = 0.0
        self._learned_kp = 0.0
        self._learned_ki = 0.0
        self._learned_kd = 0.0
        self.manual_overrides: dict[str, float] = {}
        self._pre_reset_snapshot: dict[str, Any] | None = None
        self._seeded_pi_only: bool = False
        self.weekly_updated_last_tick = False
        self.needs_save = False
        self._baseline_overshoots: list[float] = []
        self._pending_weekly_check: dict[str, Any] | None = None
        self.last_weekly_guardrail_status: str = "idle"

    def load_state(self, data: dict):
        """Restore state from storage."""
        if not data:
            return
        raw_snap = data.get("pre_reset_snapshot")
        self._pre_reset_snapshot = dict(raw_snap) if isinstance(raw_snap, dict) else None
        self.completed_cycles = list(data.get("completed_cycles", []))
        self.weekly_candidates = list(data.get("weekly_candidates", []))
        self.last_weekly_update = float(data.get("last_weekly_update", 0.0) or 0.0)
        raw_bo = data.get("baseline_overshoots", [])
        self._baseline_overshoots = [
            float(x) for x in raw_bo
            if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0.0
        ][-10:] if isinstance(raw_bo, list) else []
        raw_pwc = data.get("pending_weekly_check")
        self._pending_weekly_check = dict(raw_pwc) if isinstance(raw_pwc, dict) else None
        self.last_weekly_guardrail_status = str(data.get("last_weekly_guardrail_status", "idle") or "idle")
        raw_overrides = data.get("manual_overrides", {}) or {}
        self.manual_overrides = {}
        for raw_key, raw_val in raw_overrides.items():
            norm = {"kp": "Kp", "ki": "Ki", "kd": "Kd"}.get(str(raw_key).lower())
            if norm and raw_val is not None:
                self.manual_overrides[norm] = float(raw_val)

        baseline = data.get("baseline_pid")
        if isinstance(baseline, dict) and baseline.get("Kp"):
            self._baseline_kp = float(baseline.get("Kp", 0.0))
            self._baseline_ki = float(baseline.get("Ki", 0.0))
            self._baseline_kd = float(baseline.get("Kd", 0.0))

        if len(self.completed_cycles) >= self.required_cycles:
            self.state = self.STATE_COMPLETED
            learned = data.get("learned_pid")
            if isinstance(learned, dict) and learned.get("Kp"):
                self._learned_kp = float(learned.get("Kp", 0.0))
                self._learned_ki = float(learned.get("Ki", 0.0))
                self._learned_kd = float(learned.get("Kd", 0.0))
                if self._baseline_kp == 0.0:
                    self._baseline_kp = self._learned_kp
                    self._baseline_ki = self._learned_ki
                    self._baseline_kd = self._learned_kd
                self._sync_effective_pid()
            else:
                self._compute_final_pid()
            if "seeded_pi_only" in data:
                self._seeded_pi_only = bool(data["seeded_pi_only"])
            else:
                self._seeded_pi_only = bool(
                    self._learned_kp > 0.0
                    and self._learned_kd == 0.0
                    and any(isinstance(c, dict) and c.get("seeded") for c in self.completed_cycles)
                )
        else:
            self._seeded_pi_only = False
            self._sync_effective_pid()

    def dump_state(self) -> dict:
        """Dump state for storage."""
        return {
            "completed_cycles": [dict(c) if isinstance(c, dict) else c for c in self.completed_cycles],
            "manual_overrides": dict(self.manual_overrides),
            "weekly_candidates": list(self.weekly_candidates),
            "last_weekly_update": self.last_weekly_update,
            "seeded_pi_only": self._seeded_pi_only,
            "learned_pid": {
                "Kp": self._learned_kp,
                "Ki": self._learned_ki,
                "Kd": self._learned_kd,
            },
            "baseline_pid": {
                "Kp": self._baseline_kp,
                "Ki": self._baseline_ki,
                "Kd": self._baseline_kd,
            },
            "pre_reset_snapshot": dict(self._pre_reset_snapshot) if self._pre_reset_snapshot else None,
            "baseline_overshoots": list(self._baseline_overshoots),
            "pending_weekly_check": dict(self._pending_weekly_check) if self._pending_weekly_check else None,
            "last_weekly_guardrail_status": self.last_weekly_guardrail_status,
        }

    @property
    def baseline_kp(self) -> float:
        return self._baseline_kp

    @property
    def baseline_ki(self) -> float:
        return self._baseline_ki

    @property
    def baseline_kd(self) -> float:
        return self._baseline_kd

    def rollback_to_baseline(self) -> None:
        """Restore learned PID parameters back to the initial 3-cycle baseline."""
        if self._baseline_kp > 0.0:
            self._learned_kp = self._baseline_kp
            self._learned_ki = self._baseline_ki
            self._learned_kd = self._baseline_kd
            self._sync_effective_pid()
            self.needs_save = True

    def _sync_effective_pid(self) -> None:
        """Synchronize kp/ki/kd from learned baseline and manual overrides."""
        self.kp = self.manual_overrides.get("Kp", self._learned_kp)
        self.ki = self.manual_overrides.get("Ki", self._learned_ki)
        self.kd = self.manual_overrides.get("Kd", self._learned_kd)

    def set_manual_pid(
        self,
        kp: float | None = None,
        ki: float | None = None,
        kd: float | None = None,
    ) -> None:
        """Apply manual override values for one or more PID parameters."""
        if kp is not None:
            self.manual_overrides["Kp"] = float(kp)
        if ki is not None:
            self.manual_overrides["Ki"] = float(ki)
        if kd is not None:
            self.manual_overrides["Kd"] = float(kd)
        if self._pending_weekly_check is not None:
            self._pending_weekly_check = None
            self.last_weekly_guardrail_status = "cancelled_manual"
            self.needs_save = True
        self._sync_effective_pid()

    def seed_learned_pid(self, kp: float, ki: float, kd: float, clear_overrides: bool = True) -> None:
        """Seed learned PID values and switch tuner to completed Auto EMA mode."""
        self._learned_kp = float(kp)
        self._learned_ki = float(ki)
        self._learned_kd = float(kd)
        self._baseline_kp = float(kp)
        self._baseline_ki = float(ki)
        self._baseline_kd = float(kd)
        self._seeded_pi_only = (float(kd) == 0.0)
        self._baseline_overshoots.clear()
        self._pending_weekly_check = None
        self.last_weekly_guardrail_status = "idle"
        self.state = self.STATE_COMPLETED
        while len(self.completed_cycles) < self.required_cycles:
            self.completed_cycles.append(
                {
                    "Kp": float(kp),
                    "Ki": float(ki),
                    "Kd": float(kd),
                    "seeded": True,
                }
            )
        if self.last_weekly_update <= 0.0:
            self.last_weekly_update = time.time()
        if clear_overrides:
            self.manual_overrides.clear()
        self._sync_effective_pid()
        self.needs_save = True

    def lock_param(self, param: str | None = None) -> None:
        """Clear manual override(s) and return parameter(s) to autotuned baseline."""
        if param is None:
            self.manual_overrides.clear()
        else:
            norm = {"kp": "Kp", "ki": "Ki", "kd": "Kd"}.get(param.lower())
            if norm:
                self.manual_overrides.pop(norm, None)
        self._sync_effective_pid()

    def _reset_ramp(self) -> None:
        self._ramp_active = False
        self._ramp_start_mono = None
        self._ramp_start_temp = None
        self._ramp_history.clear()
        self._ramp_demand_sum = 0.0
        self._ramp_demand_count = 0
        self._last_ramp_hist_time = None
        self._last_ramp_hist_temp = None

    @property
    def can_restore_pre_reset(self) -> bool:
        """Return True if a pre-reset autotuner snapshot is available to restore."""
        return isinstance(self._pre_reset_snapshot, dict) and bool(self._pre_reset_snapshot)

    def _has_restorable_state(self) -> bool:
        """Return True when the tuner has learned or completed state worth backing up."""
        return bool(
            self._learned_kp > 0.0
            or self.state == self.STATE_COMPLETED
            or len(self.completed_cycles) >= self.required_cycles
        )

    def restore_pre_reset(self, keep_manual_overrides: bool = False) -> bool:
        """Restore the autotuner state saved right before the last reset."""
        if not self.can_restore_pre_reset:
            return False
        snap = dict(self._pre_reset_snapshot)  # type: ignore[arg-type]
        preserved_overrides = dict(self.manual_overrides) if keep_manual_overrides else {}
        self.load_state(snap)
        if keep_manual_overrides:
            self.manual_overrides = preserved_overrides
        else:
            self.manual_overrides.clear()
        self._pre_reset_snapshot = None
        self._reset_ramp()
        self.cycle_start_time = None
        self.cycle_start_temp = None
        self._last_hist_time = None
        self._last_hist_temp = None
        self._sync_effective_pid()
        self.needs_save = True
        return True

    def reset(self, keep_manual_overrides: bool = False) -> None:
        """Reset autotuner learning state cleanly, preserving a pre-reset backup."""
        if self._has_restorable_state():
            snap = self.dump_state()
            snap.pop("pre_reset_snapshot", None)
            self._pre_reset_snapshot = snap
        self.state = self.STATE_IDLE
        self.history.clear()
        self.completed_cycles.clear()
        self.weekly_candidates.clear()
        self.last_weekly_update = 0.0
        self.cycle_start_time = None
        self.cycle_start_temp = None
        self._last_hist_time = None
        self._last_hist_temp = None
        self._reset_ramp()
        self._learned_kp = 0.0
        self._learned_ki = 0.0
        self._learned_kd = 0.0
        self._baseline_kp = 0.0
        self._baseline_ki = 0.0
        self._baseline_kd = 0.0
        self._was_idle_before_ramp = True
        self._last_sample_mono = None
        self._seeded_pi_only = False
        self._baseline_overshoots.clear()
        self._pending_weekly_check = None
        self.last_weekly_guardrail_status = "idle"
        if not keep_manual_overrides:
            self.manual_overrides.clear()
        self._sync_effective_pid()

    def record_overshoot(self, overshoot_c: float, wall_time: float | None = None) -> bool:
        """Evaluate post-shutdown overshoot for the weekly EMA guardrail.

        Returns True if the pending weekly EMA change was auto-reverted due to
        degraded overshoot performance.
        """
        try:
            overshoot = float(overshoot_c)
        except (ValueError, TypeError):
            return False
        if not math.isfinite(overshoot):
            return False
        overshoot = max(0.0, overshoot)

        if self.state != self.STATE_COMPLETED:
            return False

        if self._pending_weekly_check is None:
            self._baseline_overshoots.append(overshoot)
            if len(self._baseline_overshoots) > 10:
                self._baseline_overshoots = self._baseline_overshoots[-10:]
            return False

        if self.manual_overrides:
            self._pending_weekly_check = None
            self.last_weekly_guardrail_status = "cancelled_manual"
            self.needs_save = True
            return False

        post = self._pending_weekly_check.setdefault("post_overshoots", [])
        post.append(overshoot)
        self.needs_save = True

        if len(post) < self.GUARDRAIL_MIN_CYCLES:
            return False

        post_mean = statistics.mean(post)
        base_os = float(self._pending_weekly_check.get("baseline_overshoot", 0.25))
        if (
            post_mean > self.GUARDRAIL_MAX_ABSOLUTE_OVERSHOOT_C
            and (post_mean - base_os) > self.GUARDRAIL_OVERSHOOT_DEGRADATION_C
        ):
            self._learned_kp = float(self._pending_weekly_check["pre_kp"])
            self._learned_ki = float(self._pending_weekly_check["pre_ki"])
            self._learned_kd = float(self._pending_weekly_check["pre_kd"])
            self._sync_effective_pid()
            self._pending_weekly_check = None
            self.last_weekly_guardrail_status = "reverted"
            self.weekly_updated_last_tick = True
            _LOGGER.warning(
                "Autotune [%s]: Weekly EMA update reverted due to overshoot degradation (baseline=%.2f°C, post=%.2f°C)",
                self.zone_name,
                base_os,
                post_mean,
            )
            return True

        self._baseline_overshoots.extend(post)
        if len(self._baseline_overshoots) > 10:
            self._baseline_overshoots = self._baseline_overshoots[-10:]
        self._pending_weekly_check = None
        self.last_weekly_guardrail_status = "confirmed"
        _LOGGER.info(
            "Autotune [%s]: Weekly EMA update confirmed (baseline=%.2f°C, post=%.2f°C)",
            self.zone_name,
            base_os,
            post_mean,
        )
        return False

    def update(
        self,
        current_temp: float,
        is_heating: bool,
        now: float = None,
        demand: float | None = None,
        cooling_rate: float = 0.0,
    ):
        """Called periodically or on state change."""
        self.weekly_updated_last_tick = False
        self.needs_save = False
        if now is None:
            now_mono = time.monotonic()
            wall_time = time.time()
        else:
            now_mono = now
            wall_time = now if now > 1e8 else time.time()

        if self.state == self.STATE_COMPLETED:
            self._update_weekly_learning(
                current_temp, is_heating, now_mono, wall_time, demand, cooling_rate
            )
            return

        if self.state == self.STATE_IDLE:
            if is_heating:
                self._start_heating(now_mono, current_temp)

        elif self.state == self.STATE_HEATING:
            if not is_heating:
                if not self.history or now_mono > self.history[-1][0]:
                    self.history.append((now_mono, current_temp))
                self._stop_heating(now_mono, current_temp, wall_time=wall_time)
            else:
                if (
                    self._last_hist_time is None
                    or (now_mono - self._last_hist_time) >= self.HISTORY_MIN_INTERVAL
                    or abs(current_temp - self._last_hist_temp) >= self.HISTORY_MIN_TEMP_DELTA
                ):
                    self.history.append((now_mono, current_temp))
                    self._last_hist_time = now_mono
                    self._last_hist_temp = current_temp

        elif self.state == self.STATE_COOLING:
            if is_heating:
                self._start_heating(now_mono, current_temp)

    def _start_heating(self, now: float, temp: float):
        _LOGGER.info("Autotune [%s]: Heating started. Recording cycle.", self.zone_name)
        self.state = self.STATE_HEATING
        self.cycle_start_time = now
        self.cycle_start_temp = temp
        self.history.clear()
        self.history.append((now, temp))
        self._last_hist_time = now
        self._last_hist_temp = temp

    def _analyze_reaction_curve(
        self,
        history_list: list[tuple[float, float]],
        start_time: float,
        start_temp: float,
        wall_time: float | None = None,
        u_avg: float = 1.0,
        cooling_rate_c_per_hr: float = 0.0,
    ) -> dict | None:
        """Analyze heating reaction curve samples and return ZN PID parameters or None."""
        if len(history_list) < 5:
            _LOGGER.warning("Autotune [%s]: Not enough data points.", self.zone_name)
            return None

        max_slope = -999.0
        max_slope_t = None
        max_slope_temp = None

        for i in range(len(history_list)):
            t1, temp1 = history_list[i]
            # Find a point roughly 3-5 minutes later and fit OLS over the window
            for j in range(i + 1, len(history_list)):
                t2, temp2 = history_list[j]
                dt = t2 - t1
                if dt >= 180:  # At least 3 minutes diff to avoid noise
                    window = history_list[i : j + 1]
                    if len(window) >= 3:
                        n = len(window)
                        mean_t = sum(t for t, _ in window) / n
                        mean_temp = sum(v for _, v in window) / n
                        den = sum((t - mean_t) ** 2 for t, _ in window)
                        if den > 0.0:
                            slope = sum((t - mean_t) * (v - mean_temp) for t, v in window) / den
                            anchor_t, anchor_temp = mean_t, mean_temp
                        else:
                            slope = (temp2 - temp1) / dt
                            anchor_t = t1 + (dt / 2.0)
                            anchor_temp = temp1 + (temp2 - temp1) / 2.0
                    else:
                        slope = (temp2 - temp1) / dt
                        anchor_t = t1 + (dt / 2.0)
                        anchor_temp = temp1 + (temp2 - temp1) / 2.0
                    if slope > max_slope:
                        max_slope = slope
                        max_slope_t = anchor_t
                        max_slope_temp = anchor_temp
                    break

        # Fallback to overall slope if no 3-min window found
        if max_slope_t is None:
            t1, temp1 = history_list[0]
            t2, temp2 = history_list[-1]
            dt = t2 - t1
            if dt < self.MIN_CYCLE_DURATION_SECONDS:
                _LOGGER.warning(
                    "Autotune [%s]: Fallback slope dt too short (%.1fs). Cycle discarded.",
                    self.zone_name,
                    dt,
                )
                return None
            if dt > 0:
                max_slope = (temp2 - temp1) / dt
                max_slope_t = t1 + (dt / 2.0)
                max_slope_temp = temp1 + (temp2 - temp1) / 2.0

        if not math.isfinite(max_slope) or max_slope <= 0.0001:
            _LOGGER.warning(
                "Autotune [%s]: Invalid slope %.4f. Cycle discarded.",
                self.zone_name,
                max_slope,
            )
            return None

        # Find L (Dead Time) before duty/cooling slope compensation
        t0 = (start_temp - max_slope_temp) / max_slope + max_slope_t
        t0 = min(t0, max_slope_t)
        L = t0 - start_time
        if not math.isfinite(L):
            return None

        if L < 60.0:
            _LOGGER.info("Autotune [%s]: Dead time too short (%.1fs), clamping to 60s.", self.zone_name, L)
            L = 60.0

        if L > 14400.0:
            _LOGGER.warning("Autotune [%s]: Dead time too long (%.1fs). Cycle discarded.", self.zone_name, L)
            return None

        # Compensate slope for effective duty ratio and ambient cooling loss
        effective_slope = (max_slope / max(0.7, min(1.0, u_avg))) + max(0.0, cooling_rate_c_per_hr / 3600.0)
        kp_calc, ki_calc, kd_calc = self._derive_pid_from_fopdt(L, effective_slope)

        return {
            "L": L,
            "slope": effective_slope,
            "Kp": kp_calc,
            "Ki": ki_calc,
            "Kd": kd_calc,
            "timestamp": wall_time if wall_time is not None else time.time(),
        }

    def _stop_heating(self, now: float, temp: float, wall_time: float | None = None):
        _LOGGER.info("Autotune [%s]: Heating stopped. Analyzing cycle...", self.zone_name)
        self.state = self.STATE_COOLING

        result = self._analyze_reaction_curve(
            list(self.history),
            self.cycle_start_time,
            self.cycle_start_temp,
            wall_time=wall_time,
        )
        if result is None:
            return

        _LOGGER.info(
            "Autotune [%s]: Cycle valid! L=%.1f s, slope=%.6f °C/s. Kp=%.1f, Ki=%.4f, Kd=%.1f",
            self.zone_name,
            result["L"],
            result["slope"],
            result["Kp"],
            result["Ki"],
            result["Kd"],
        )

        self.completed_cycles.append(result)
        self.needs_save = True

        if len(self.completed_cycles) >= self.required_cycles:
            _LOGGER.info("Autotune [%s]: Required cycles reached. Learning completed!", self.zone_name)
            self.state = self.STATE_COMPLETED
            self.last_weekly_update = wall_time if wall_time is not None else time.time()
            self._compute_final_pid()

    def _finalize_weekly_ramp(
        self,
        now_mono: float,
        current_temp: float,
        wall_time: float,
        cooling_rate: float,
    ) -> None:
        if not self._ramp_history or now_mono > self._ramp_history[-1][0]:
            self._ramp_history.append((now_mono, current_temp))
        duration = now_mono - self._ramp_start_mono
        delta_t = current_temp - self._ramp_start_temp
        if duration >= self.WEEKLY_MIN_DURATION and delta_t >= self.WEEKLY_MIN_DT:
            u_avg = (self._ramp_demand_sum / max(1, self._ramp_demand_count)) / 100.0
            candidate = self._analyze_reaction_curve(
                list(self._ramp_history),
                self._ramp_start_mono,
                self._ramp_start_temp,
                wall_time=wall_time,
                u_avg=u_avg,
                cooling_rate_c_per_hr=cooling_rate,
            )
            if candidate is not None:
                self.weekly_candidates.append(candidate)
                if len(self.weekly_candidates) > 50:
                    self.weekly_candidates = self.weekly_candidates[-50:]
                self.needs_save = True
        self._reset_ramp()

    def _update_weekly_learning(
        self,
        current_temp: float,
        is_heating: bool,
        now_mono: float,
        wall_time: float,
        demand: float | None,
        cooling_rate: float,
    ) -> None:
        """Continuously observe high-demand ramps and refine PID weekly via smoothed EMA."""
        if self._last_sample_mono is not None and (now_mono - self._last_sample_mono) >= 1800.0:
            self._was_idle_before_ramp = True
        self._last_sample_mono = now_mono

        if demand is not None:
            if not is_heating or demand < 20.0:
                self._was_idle_before_ramp = True
            elif is_heating and demand < self.WEEKLY_MIN_DEMAND and not self._ramp_active:
                self._was_idle_before_ramp = False

            if is_heating and demand >= self.WEEKLY_MIN_DEMAND:
                if not self._ramp_active:
                    if self._was_idle_before_ramp:
                        self._ramp_active = True
                        self._was_idle_before_ramp = False
                        self._ramp_start_mono = now_mono
                        self._ramp_start_temp = current_temp
                        self._ramp_history.clear()
                        self._ramp_history.append((now_mono, current_temp))
                        self._ramp_demand_sum = float(demand)
                        self._ramp_demand_count = 1
                        self._last_ramp_hist_time = now_mono
                        self._last_ramp_hist_temp = current_temp
                else:
                    self._ramp_demand_sum += float(demand)
                    self._ramp_demand_count += 1
                    if (
                        self._last_ramp_hist_time is None
                        or (now_mono - self._last_ramp_hist_time) >= self.HISTORY_MIN_INTERVAL
                        or abs(current_temp - self._last_ramp_hist_temp) >= self.HISTORY_MIN_TEMP_DELTA
                    ):
                        self._ramp_history.append((now_mono, current_temp))
                        self._last_ramp_hist_time = now_mono
                        self._last_ramp_hist_temp = current_temp
            elif self._ramp_active:
                self._finalize_weekly_ramp(now_mono, current_temp, wall_time, cooling_rate)
                if is_heating and demand >= 20.0:
                    self._was_idle_before_ramp = False
        elif not is_heating:
            self._was_idle_before_ramp = True
            if self._ramp_active:
                self._finalize_weekly_ramp(now_mono, current_temp, wall_time, cooling_rate)

        if self.last_weekly_update <= 0.0:
            self.last_weekly_update = wall_time

        if self._pending_weekly_check is not None:
            applied_at = float(self._pending_weekly_check.get("applied_at", wall_time) or wall_time)
            if (wall_time - applied_at) >= self.GUARDRAIL_MAX_DAYS * 86400.0:
                self._pending_weekly_check = None
                self.last_weekly_guardrail_status = "inconclusive_kept"
                self.needs_save = True

        if (
            self._pending_weekly_check is None
            and len(self.weekly_candidates) >= self.WEEKLY_MIN_CANDIDATES
            and (wall_time - self.last_weekly_update) >= self.WEEKLY_INTERVAL_SECONDS
        ):
            med_kp = statistics.median(c["Kp"] for c in self.weekly_candidates)
            med_ki = statistics.median(c["Ki"] for c in self.weekly_candidates)
            med_kd = statistics.median(c["Kd"] for c in self.weekly_candidates)

            pre_kp = self._learned_kp
            pre_ki = self._learned_ki
            pre_kd = self._learned_kd

            for attr, baseline_attr, target in (
                ("_learned_kp", "_baseline_kp", med_kp),
                ("_learned_ki", "_baseline_ki", med_ki),
                ("_learned_kd", "_baseline_kd", med_kd),
            ):
                prev = getattr(self, attr)
                baseline = getattr(self, baseline_attr, 0.0)
                if attr == "_learned_kd" and prev == 0.0 and self._seeded_pi_only:
                    new_val = 0.0
                elif prev > 0.0:
                    ema = (1.0 - self.WEEKLY_EMA_ALPHA) * prev + self.WEEKLY_EMA_ALPHA * target
                    min_allowed = prev * (1.0 - self.WEEKLY_MAX_STEP_PCT)
                    max_allowed = prev * (1.0 + self.WEEKLY_MAX_STEP_PCT)
                    new_val = min(max(ema, min_allowed), max_allowed)
                else:
                    new_val = target
                if attr == "_learned_kp":
                    if baseline > 0.0:
                        kp_floor = max(0.1, min(10.0, 0.5 * baseline))
                    elif prev > 0.0:
                        kp_floor = max(0.1, min(10.0, 0.5 * prev))
                    else:
                        kp_floor = 10.0
                    new_val = min(max(new_val, kp_floor), 500.0)
                if baseline > 0.0:
                    new_val = min(max(new_val, 0.5 * baseline), 2.0 * baseline)
                setattr(self, attr, new_val)

            self._sync_effective_pid()
            if pre_kp > 0.0 and (
                self._learned_kp != pre_kp or self._learned_ki != pre_ki or self._learned_kd != pre_kd
            ):
                base_os = statistics.median(self._baseline_overshoots) if self._baseline_overshoots else 0.25
                self._pending_weekly_check = {
                    "pre_kp": pre_kp,
                    "pre_ki": pre_ki,
                    "pre_kd": pre_kd,
                    "baseline_overshoot": base_os,
                    "post_overshoots": [],
                    "applied_at": wall_time,
                }
                self.last_weekly_guardrail_status = "monitoring"
            self.weekly_candidates.clear()
            self.last_weekly_update = wall_time
            self.weekly_updated_last_tick = True
            self.needs_save = True
            _LOGGER.info(
                "Autotune [%s]: Weekly smoothed EMA update applied: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                self.zone_name,
                self.kp,
                self.ki,
                self.kd,
            )

    def _compute_final_pid(self):
        """Derive coherent final PID parameters across valid completed cycles."""
        if not self.completed_cycles:
            return

        if len(self.completed_cycles) == 1:
            c0 = self.completed_cycles[0]
            final_kp = float(c0.get("Kp", c0.get("kp", 0.0)))
            final_ki = float(c0.get("Ki", c0.get("ki", 0.0)))
            final_kd = float(c0.get("Kd", c0.get("kd", 0.0)))
        else:
            valid_fopdt: list[tuple[float, float]] = []
            for c in self.completed_cycles:
                raw_l = c.get("L")
                raw_s = c.get("slope")
                raw_kp = c.get("Kp", c.get("kp"))
                if (
                    isinstance(raw_l, (int, float))
                    and not isinstance(raw_l, bool)
                    and math.isfinite(raw_l)
                    and raw_l > 0.0
                    and isinstance(raw_s, (int, float))
                    and not isinstance(raw_s, bool)
                    and math.isfinite(raw_s)
                    and raw_s > 0.0
                    and isinstance(raw_kp, (int, float))
                    and not isinstance(raw_kp, bool)
                    and math.isfinite(raw_kp)
                ):
                    derived_kp = self._derive_pid_from_fopdt(float(raw_l), float(raw_s))[0]
                    if abs(float(raw_kp) - derived_kp) <= max(0.5, 0.02 * derived_kp):
                        valid_fopdt.append((float(raw_l), float(raw_s)))

            if len(valid_fopdt) == len(self.completed_cycles):
                med_l = statistics.median(l_val for l_val, _ in valid_fopdt)
                med_slope = statistics.median(s_val for _, s_val in valid_fopdt)
                final_kp, final_ki, final_kd = self._derive_pid_from_fopdt(med_l, med_slope)
            else:
                final_kp = float(statistics.median(float(c.get("Kp", c.get("kp", 0.0))) for c in self.completed_cycles))
                final_ki = float(statistics.median(float(c.get("Ki", c.get("ki", 0.0))) for c in self.completed_cycles))
                final_kd = float(statistics.median(float(c.get("Kd", c.get("kd", 0.0))) for c in self.completed_cycles))

        self._learned_kp = final_kp
        self._learned_ki = final_ki
        self._learned_kd = final_kd
        self._seeded_pi_only = False
        if self._baseline_kp == 0.0:
            self._baseline_kp = final_kp
            self._baseline_ki = final_ki
            self._baseline_kd = final_kd
        self._sync_effective_pid()

        _LOGGER.info(
            "Autotune [%s]: FINAL PID: Kp=%.1f, Ki=%.4f, Kd=%.1f",
            self.zone_name,
            self.kp,
            self.ki,
            self.kd,
        )
