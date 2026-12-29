import logging
import math
import statistics
import time
from collections import deque, namedtuple
from datetime import datetime
from typing import Any

from .utils import opt_float

_LOGGER = logging.getLogger(__name__)

class PassiveAutotuneObserver:
    """
    Observes natural ON/OFF cycles (Hysteresis) to calculate PID parameters
    using the Ziegler-Nichols Open-Loop / Reaction Curve method for integrating processes.
    Supports both heating (rising temp) and cooling (falling temp) modes,
    manual parameter overrides, and continuous weekly smoothed EMA tuning.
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
    WEEKLY_DEMAND_THRESHOLD = 85.0
    WEEKLY_MIN_DURATION = 300.0
    WEEKLY_MIN_DT = 0.4

    GUARDRAIL_MIN_CYCLES = 2
    GUARDRAIL_MAX_DAYS = 7.0
    GUARDRAIL_OVERSHOOT_DEGRADATION_C = 0.25
    GUARDRAIL_MAX_ABSOLUTE_OVERSHOOT_C = 0.45

    MAX_AUTOTUNE_KP = 500.0
    MIN_TI_SECONDS = 900.0
    MAX_AUTOTUNE_KI = 0.15
    MAX_TD_SECONDS = 60.0
    MAX_AUTOTUNE_KD = 500.0
    SIMC_TAU_C_FACTOR = 2.0
    SIMC_MIN_TAU_C = 600.0

    # Calm SIMC bounds for high-inertia Underfloor Heating (UFH) slabs
    UFH_MAX_AUTOTUNE_KP = 60.0
    UFH_MIN_TI_SECONDS = 2400.0
    UFH_MAX_AUTOTUNE_KI = 0.02
    UFH_MAX_AUTOTUNE_KD = 500.0
    UFH_SIMC_TAU_C_FACTOR = 3.5
    UFH_SIMC_MIN_TAU_C = 1200.0

    @classmethod
    def _derive_pid_from_fopdt(
        cls,
        L: float,
        effective_slope: float,
        emitter_type: str = "radiator",
    ) -> tuple[float, float, float]:
        """Derive calm SIMC (Skogestad IMC) PID gains from FOPDT parameters (L, effective_slope)."""
        is_ufh = str(emitter_type or "radiator").lower() == "underfloor"
        tau_c_factor = cls.UFH_SIMC_TAU_C_FACTOR if is_ufh else cls.SIMC_TAU_C_FACTOR
        min_tau_c = cls.UFH_SIMC_MIN_TAU_C if is_ufh else cls.SIMC_MIN_TAU_C
        max_kp = cls.UFH_MAX_AUTOTUNE_KP if is_ufh else cls.MAX_AUTOTUNE_KP
        min_ti = cls.UFH_MIN_TI_SECONDS if is_ufh else cls.MIN_TI_SECONDS
        max_ki = cls.UFH_MAX_AUTOTUNE_KI if is_ufh else cls.MAX_AUTOTUNE_KI
        max_kd = cls.UFH_MAX_AUTOTUNE_KD if is_ufh else cls.MAX_AUTOTUNE_KD

        tau_c = max(tau_c_factor * L, min_tau_c)
        kp_calc = 100.0 / (effective_slope * (tau_c + L))
        kp_calc = min(max(kp_calc, 10.0), max_kp)
        ti_calc = max(min_ti, 4.0 * (tau_c + L))
        td_calc = min(cls.MAX_TD_SECONDS, 0.25 * L)
        ki_calc = round(min(max_ki, kp_calc / ti_calc), 5) if ti_calc > 0 else 0.0
        kd_calc = round(min(max_kd, kp_calc * td_calc), 2)
        return kp_calc, ki_calc, kd_calc

    def __init__(
        self,
        zone_name: str,
        required_cycles: int = 3,
        mode: str = "heat",
        emitter_type: str = "radiator",
    ):
        self.zone_name = zone_name
        self.required_cycles = required_cycles
        self.mode = mode.lower()  # "heat" or "cool"
        self.emitter_type: str = str(emitter_type or "radiator").lower()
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
        self.best_kp = 0.0
        self.best_ki = 0.0
        self.best_kd = 0.0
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
        if "mode" in data:
            self.mode = str(data["mode"]).lower()
        self.weekly_candidates = list(data.get("weekly_candidates", []))
        parsed_weekly = opt_float(data.get("last_weekly_update"))
        self.last_weekly_update = parsed_weekly if parsed_weekly is not None else 0.0
        raw_bo = data.get("baseline_overshoots", [])
        self._baseline_overshoots = [
            float(x) for x in raw_bo
            if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x >= 0.0
        ][-10:] if isinstance(raw_bo, list) else []
        raw_pwc = data.get("pending_weekly_check")
        self._pending_weekly_check = dict(raw_pwc) if isinstance(raw_pwc, dict) else None
        self.last_weekly_guardrail_status = str(data.get("last_weekly_guardrail_status", "idle") or "idle")
        raw_overrides = data.get("manual_overrides", {})
        if not isinstance(raw_overrides, dict):
            raw_overrides = {}
        self.manual_overrides = {}
        for raw_key, raw_val in raw_overrides.items():
            norm = {"kp": "Kp", "ki": "Ki", "kd": "Kd"}.get(str(raw_key).lower())
            parsed_ov = opt_float(raw_val)
            if norm and parsed_ov is not None:
                self.manual_overrides[norm] = parsed_ov

        baseline = data.get("baseline_pid")
        if isinstance(baseline, dict):
            b_kp = opt_float(baseline.get("Kp"))
            if b_kp:
                self._baseline_kp = b_kp
                b_ki = opt_float(baseline.get("Ki"))
                b_kd = opt_float(baseline.get("Kd"))
                self._baseline_ki = b_ki if b_ki is not None else 0.0
                self._baseline_kd = b_kd if b_kd is not None else 0.0

        if len(self.completed_cycles) >= self.required_cycles:
            self.state = self.STATE_COMPLETED
            learned = data.get("learned_pid")
            l_kp = opt_float(learned.get("Kp")) if isinstance(learned, dict) else None
            if isinstance(learned, dict) and l_kp:
                l_ki = opt_float(learned.get("Ki"))
                l_kd = opt_float(learned.get("Kd"))
                self._learned_kp = l_kp
                self._learned_ki = l_ki if l_ki is not None else 0.0
                self._learned_kd = l_kd if l_kd is not None else 0.0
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
            "mode": self.mode,
            "manual_overrides": dict(self.manual_overrides),
            "weekly_candidates": list(self.weekly_candidates),
            "last_weekly_update": self.last_weekly_update,
            "seeded_pi_only": self._seeded_pi_only,
            "baseline_pid": {
                "Kp": self._baseline_kp,
                "Ki": self._baseline_ki,
                "Kd": self._baseline_kd,
            },
            "learned_pid": {
                "Kp": self._learned_kp,
                "Ki": self._learned_ki,
                "Kd": self._learned_kd,
            },
            "pre_reset_snapshot": dict(self._pre_reset_snapshot) if self._pre_reset_snapshot else None,
            "baseline_overshoots": list(self._baseline_overshoots),
            "pending_weekly_check": dict(self._pending_weekly_check) if self._pending_weekly_check else None,
            "last_weekly_guardrail_status": self.last_weekly_guardrail_status,
        }

    def _sync_effective_pid(self) -> None:
        """Synchronize kp/ki/kd from learned baseline and manual overrides."""
        self.kp = self.manual_overrides.get("Kp", self._learned_kp)
        self.ki = self.manual_overrides.get("Ki", self._learned_ki)
        self.kd = self.manual_overrides.get("Kd", self._learned_kd)
        self.best_kp = self.kp
        self.best_ki = self.ki
        self.best_kd = self.kd

    def rollback_to_baseline(self) -> None:
        """Restore learned gains (and effective gains if not manually overridden) to baseline."""
        if self._baseline_kp > 0.0:
            self._learned_kp = self._baseline_kp
            self._learned_ki = self._baseline_ki
            self._learned_kd = self._baseline_kd
            self._sync_effective_pid()
            self.weekly_candidates.clear()
            self.needs_save = True
            _LOGGER.info(
                "Autotune [%s - %s]: Rolled back gains to baseline: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                self.zone_name,
                self.mode,
                self._baseline_kp,
                self._baseline_ki,
                self._baseline_kd,
            )

    @property
    def baseline_kp(self) -> float:
        return self._baseline_kp

    @property
    def baseline_ki(self) -> float:
        return self._baseline_ki

    @property
    def baseline_kd(self) -> float:
        return self._baseline_kd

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
        """Seed learned/baseline PID values and switch tuner to completed Auto EMA mode."""
        self._learned_kp = float(kp)
        self._learned_ki = float(ki)
        self._learned_kd = float(kd)
        self._seeded_pi_only = (float(kd) == 0.0)
        self._baseline_kp = float(kp)
        self._baseline_ki = float(ki)
        self._baseline_kd = float(kd)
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
            or self._baseline_kp > 0.0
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
        self._was_idle_before_ramp = True
        self._last_sample_mono = None
        self._baseline_kp = 0.0
        self._baseline_ki = 0.0
        self._baseline_kd = 0.0
        self._learned_kp = 0.0
        self._learned_ki = 0.0
        self._learned_kd = 0.0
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
                "Autotune [%s - %s]: Weekly EMA update reverted due to overshoot degradation (baseline=%.2f°C, post=%.2f°C)",
                self.zone_name,
                self.mode,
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
            "Autotune [%s - %s]: Weekly EMA update confirmed (baseline=%.2f°C, post=%.2f°C)",
            self.zone_name,
            self.mode,
            base_os,
            post_mean,
        )
        return False

    def update(
        self,
        current_temp: float,
        is_heating: bool | None = None,
        now: float = None,
        is_active: bool | None = None,
        demand: float | None = None,
        cooling_rate: float = 0.0,
        allow_weekly_update: bool = True,
    ):
        """Called periodically or on state change."""
        self.weekly_updated_last_tick = False
        self.needs_save = False
        active = is_active if is_active is not None else bool(is_heating)
        if now is None:
            now_mono = time.monotonic()
            wall_time = time.time()
        else:
            now_mono = now
            wall_time = now if now > 1e8 else time.time()

        if self.state == self.STATE_COMPLETED:
            self._update_weekly_learning(
                current_temp,
                active,
                now_mono,
                wall_time,
                demand,
                cooling_rate,
                allow_weekly_update=allow_weekly_update,
            )
            return

        if self.state == self.STATE_IDLE:
            if active:
                self._start_cycle(now_mono, current_temp)

        elif self.state == self.STATE_HEATING:
            if not active:
                if not self.history or now_mono > self.history[-1][0]:
                    self.history.append((now_mono, current_temp))
                self._stop_cycle(now_mono, current_temp, wall_time=wall_time)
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
            if active:
                self._start_cycle(now_mono, current_temp)

    def _start_cycle(self, now: float, temp: float):
        action_name = "Heating" if self.mode == "heat" else "Cooling"
        _LOGGER.info("Autotune [%s - %s]: %s started. Recording cycle.", self.zone_name, self.mode, action_name)
        self.state = self.STATE_HEATING
        self.cycle_start_time = now
        self.cycle_start_temp = temp
        self.history.clear()
        self.history.append((now, temp))
        self._last_hist_time = now
        self._last_hist_temp = temp

    def _start_heating(self, now: float, temp: float):
        """Backward-compatible alias."""
        self._start_cycle(now, temp)

    def _analyze_reaction_curve(
        self,
        history_list: list[tuple[float, float]],
        start_time: float,
        start_temp: float,
        wall_time: float | None = None,
        u_avg: float = 1.0,
        cooling_rate_c_per_hr: float = 0.0,
    ) -> dict | None:
        """Analyze heating or cooling reaction curve samples and return ZN PID parameters or None."""
        if len(history_list) < 5:
            _LOGGER.warning("Autotune [%s - %s]: Not enough data points.", self.zone_name, self.mode)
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
                            raw_slope = sum((t - mean_t) * (v - mean_temp) for t, v in window) / den
                            slope = -raw_slope if self.mode == "cool" else raw_slope
                            anchor_t, anchor_temp = mean_t, mean_temp
                        else:
                            slope = ((temp1 - temp2) if self.mode == "cool" else (temp2 - temp1)) / dt
                            anchor_t = t1 + (dt / 2.0)
                            anchor_temp = temp1 + (temp2 - temp1) / 2.0
                    else:
                        slope = ((temp1 - temp2) if self.mode == "cool" else (temp2 - temp1)) / dt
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
                    "Autotune [%s - %s]: Fallback slope dt too short (%.1fs). Cycle discarded.",
                    self.zone_name,
                    self.mode,
                    dt,
                )
                return None
            if dt > 0:
                max_slope = ((temp1 - temp2) if self.mode == "cool" else (temp2 - temp1)) / dt
                max_slope_t = t1 + (dt / 2.0)
                max_slope_temp = temp1 + (temp2 - temp1) / 2.0

        if max_slope <= 0.0001:
            _LOGGER.warning(
                "Autotune [%s - %s]: Invalid slope %.4f. Cycle discarded.",
                self.zone_name,
                self.mode,
                max_slope,
            )
            return None

        # Find L (Dead Time) before duty/cooling compensation
        if self.mode == "cool":
            t0 = (max_slope_temp - start_temp) / max_slope + max_slope_t
        else:
            t0 = (start_temp - max_slope_temp) / max_slope + max_slope_t
        t0 = min(t0, max_slope_t)
        L = t0 - start_time

        if L < 60.0:
            _LOGGER.info("Autotune [%s - %s]: Dead time too short (%.1fs), clamping to 60s.", self.zone_name, self.mode, L)
            L = 60.0

        if L > 14400.0:
            _LOGGER.warning("Autotune [%s - %s]: Dead time too long (%.1fs). Cycle discarded.", self.zone_name, self.mode, L)
            return None

        # Compensate slope for effective duty ratio and ambient cooling loss (heating mode)
        ambient_loss = max(0.0, cooling_rate_c_per_hr / 3600.0) if self.mode != "cool" else 0.0
        effective_slope = (max_slope / max(0.7, min(1.0, u_avg))) + ambient_loss
        kp_calc, ki_calc, kd_calc = self._derive_pid_from_fopdt(
            L,
            effective_slope,
            emitter_type=self.emitter_type,
        )

        return {
            "L": L,
            "slope": effective_slope,
            "Kp": kp_calc,
            "Ki": ki_calc,
            "Kd": kd_calc,
            "timestamp": wall_time if wall_time is not None else time.time(),
        }

    def _stop_cycle(self, now: float, temp: float, wall_time: float | None = None):
        action_name = "Heating" if self.mode == "heat" else "Cooling"
        _LOGGER.info("Autotune [%s - %s]: %s stopped. Analyzing cycle...", self.zone_name, self.mode, action_name)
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
            "Autotune [%s - %s]: Cycle valid! L=%.1f s, slope=%.6f °C/s. Kp=%.1f, Ki=%.4f, Kd=%.1f",
            self.zone_name,
            self.mode,
            result["L"],
            result["slope"],
            result["Kp"],
            result["Ki"],
            result["Kd"],
        )

        self.completed_cycles.append(result)
        self.needs_save = True

        if len(self.completed_cycles) >= self.required_cycles:
            _LOGGER.info("Autotune [%s - %s]: Required cycles reached. Learning completed!", self.zone_name, self.mode)
            self.state = self.STATE_COMPLETED
            self.last_weekly_update = wall_time if wall_time is not None else time.time()
            self._compute_final_pid()

    def _stop_heating(self, now: float, temp: float, wall_time: float | None = None):
        """Backward-compatible alias."""
        self._stop_cycle(now, temp, wall_time=wall_time)

    def _finalize_weekly_ramp(
        self,
        now_mono: float,
        current_temp: float,
        wall_time: float,
        cooling_rate: float,
    ) -> dict | None:
        """Finalize an active high-demand weekly ramp candidate."""
        if not self._ramp_history or now_mono > self._ramp_history[-1][0]:
            self._ramp_history.append((now_mono, current_temp))
        duration = now_mono - self._ramp_start_mono if self._ramp_start_mono is not None else 0.0
        delta_t = (
            (self._ramp_start_temp - current_temp)
            if self.mode == "cool"
            else (current_temp - self._ramp_start_temp)
        ) if self._ramp_start_temp is not None else 0.0
        candidate = None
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
        return candidate

    def _update_weekly_learning(
        self,
        current_temp: float,
        is_active: bool,
        now_mono: float,
        wall_time: float,
        demand: float | None,
        cooling_rate: float,
        allow_weekly_update: bool = True,
    ) -> None:
        """Continuously observe high-demand ramps and refine PID weekly via smoothed EMA."""
        if self._last_sample_mono is not None and (now_mono - self._last_sample_mono) >= 1800.0:
            self._was_idle_before_ramp = True
        self._last_sample_mono = now_mono

        if demand is not None:
            if not is_active or demand < 20.0:
                self._was_idle_before_ramp = True
            elif is_active and demand < self.WEEKLY_DEMAND_THRESHOLD and not self._ramp_active:
                self._was_idle_before_ramp = False

            if is_active and demand >= self.WEEKLY_DEMAND_THRESHOLD:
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
                if is_active and demand >= 20.0:
                    self._was_idle_before_ramp = False
        else:
            if not is_active:
                self._was_idle_before_ramp = True
                if self._ramp_active:
                    self._finalize_weekly_ramp(now_mono, current_temp, wall_time, cooling_rate)

        if self.last_weekly_update <= 0.0:
            self.last_weekly_update = wall_time

        if not allow_weekly_update:
            return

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
                    kp_cap = self.UFH_MAX_AUTOTUNE_KP if self.emitter_type == "underfloor" else self.MAX_AUTOTUNE_KP
                    if baseline > 0.0:
                        kp_floor = max(0.1, min(10.0, 0.5 * baseline))
                    elif prev > 0.0:
                        kp_floor = max(0.1, min(10.0, 0.5 * prev))
                    else:
                        kp_floor = 10.0
                    new_val = min(max(new_val, kp_floor), kp_cap)
                if baseline > 0.0:
                    new_val = min(max(new_val, 0.5 * baseline), 2.0 * baseline)
                if attr == "_learned_kp":
                    kp_cap = self.UFH_MAX_AUTOTUNE_KP if self.emitter_type == "underfloor" else self.MAX_AUTOTUNE_KP
                    new_val = min(new_val, kp_cap)
                elif attr == "_learned_ki" and self.emitter_type == "underfloor":
                    new_val = min(new_val, self.UFH_MAX_AUTOTUNE_KI)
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
                "Autotune [%s - %s]: Weekly smoothed EMA update applied: Kp=%.1f, Ki=%.4f, Kd=%.1f",
                self.zone_name,
                self.mode,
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
                    derived_kp = self._derive_pid_from_fopdt(
                        float(raw_l),
                        float(raw_s),
                        emitter_type=self.emitter_type,
                    )[0]
                    if abs(float(raw_kp) - derived_kp) <= max(0.5, 0.02 * derived_kp):
                        valid_fopdt.append((float(raw_l), float(raw_s)))

            if len(valid_fopdt) == len(self.completed_cycles):
                med_l = statistics.median(l_val for l_val, _ in valid_fopdt)
                med_slope = statistics.median(s_val for _, s_val in valid_fopdt)
                final_kp, final_ki, final_kd = self._derive_pid_from_fopdt(
                    med_l,
                    med_slope,
                    emitter_type=self.emitter_type,
                )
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

        _LOGGER.info("Autotune [%s - %s]: FINAL PID: Kp=%.1f, Ki=%.4f, Kd=%.1f", self.zone_name, self.mode, self.kp, self.ki, self.kd)


# Based on a fork of Arduino PID AutoTune Library
# See https://github.com/t0mpr1c3/Arduino-PID-AutoTune-Library
class PIDAutotune:
    """Determines viable parameters for a PID controller.

    Args:
        setpoint (float): The target value.
        out_step (float): The value by which the output will be
            increased/decreased when stepping up/down.
        sampletime (float): The interval between run() calls.
        loockback (float): The reference period for local minima/maxima.
        out_min (float): Lower output limit.
        out_max (float): Upper output limit.
        noiseband (float): Determines by how much the input value must
            overshoot/undershoot the setpoint before the state changes.
        time (function): A function which returns the current time in seconds.
    """
    PIDParams = namedtuple('PIDParams', ['Kp', 'Ki', 'Kd'])

    PEAK_AMPLITUDE_TOLERANCE = 0.05
    STATE_OFF = 'off'
    STATE_RELAY_STEP_UP = 'relay step up'
    STATE_RELAY_STEP_DOWN = 'relay step down'
    STATE_SUCCEEDED = 'succeeded'
    STATE_FAILED = 'failed'

    _tuning_rules = {
        # rule: [Kp_divisor, Ki_divisor, Kd_divisor]
        "ziegler-nichols": [34, 40, 160],
        "tyreus-luyben": [44,  9, 126],
        "ciancone-marlin": [66, 88, 162],
        "pessen-integral": [28, 50, 133],
        "some-overshoot": [60, 40,  60],
        "no-overshoot": [100, 40,  60],
        "brewing": [2.5, 6, 380]
    }

    def __init__(self, out_step=10, lookback=60,
                 out_min=float('-inf'), out_max=float('inf'), noiseband=0.5, time_func=time.time):
        if out_step < 1:
            raise ValueError('out_step must be greater or equal to 1')
        if out_min >= out_max:
            raise ValueError('out_min must be less than out_max')

        self._time = time_func
        self._sampletime = None
        self._last_sample_time = None
        self._sample_time_calc = []
        self._lookback = lookback
        self._inputs = deque(maxlen=10)
        self._inputs_timestamps = deque(maxlen=10)
        self._setpoint = None
        self._outputstep = out_step
        self._noiseband = noiseband
        self._out_min = out_min
        self._out_max = out_max
        self._state = PIDAutotune.STATE_OFF
        self._peak_timestamps = deque(maxlen=5)
        self._peaks = deque(maxlen=5)
        self._output = 0
        self._last_run_timestamp = 0
        self._peak_type = 0
        self._peak_count = 0
        self._initial_output = 0
        self._induced_amplitude = 0
        self._Ku = 0
        self._Pu = 0

    @property
    def state(self):
        """Get the current state."""
        return self._state

    @property
    def output(self):
        """Get the last output value."""
        return self._output

    @property
    def tuning_rules(self):
        """Get a list of all available tuning rules."""
        return self._tuning_rules.keys()

    @property
    def set_point(self):
        """Get the reference set point"""
        return self._setpoint

    @property
    def sample_time(self):
        """Get the sample time considered"""
        return self._sampletime

    @property
    def peak_count(self):
        """Get the number of peaks found"""
        return self._peak_count

    @property
    def buffer_full(self):
        """Get the filling percentage of the buffer"""
        if self._inputs is None or float(self._inputs.maxlen) == 0:
            return 0
        return len(self._inputs) / float(self._inputs.maxlen)

    @property
    def buffer_length(self):
        """Get the total length of buffer"""
        if self._inputs is None:
            return 0
        return self._inputs.maxlen

    def get_pid_parameters(self, tuning_rule='ziegler-nichols'):
        """Get PID parameters.

        Args:
            tuning_rule (str): Sets the rule which should be used to calculate
                the parameters.
        """
        divisors = self._tuning_rules[tuning_rule]
        kp = self._Ku / divisors[0]
        ki = kp / (max(self._Pu, 0.001) / divisors[1])
        kd = kp * (max(self._Pu, 0.001) / divisors[2])
        return PIDAutotune.PIDParams(kp, ki, kd)

    def run(self, input_val, set_point, now=None):
        """To autotune a system, this method must be called periodically.

        Args:
            input_val (float): The input value.
            set_point (float): The target value to be considered.

        Returns:
            `true` if tuning is finished, otherwise `false`.
        """
        if now is None:
            now = self._time()
        if self._sampletime is None:
            # sample time is not defined, use first 5 temperature samples to measure it.
            if self._last_sample_time is None:
                self._last_sample_time = now
                return False
            self._sample_time_calc.append(now - self._last_sample_time)
            self._last_sample_time = now
            if len(self._sample_time_calc) <= 5 or len(self._sample_time_calc) < self._inputs.maxlen:
                return False
            self._sampletime = sum(self._sample_time_calc[5::]) / len(self._sample_time_calc[5::])
            if self._sampletime <= 0:
                return False
            buf_len = max(3, round(self._lookback / self._sampletime))
            self._setpoint = set_point
            self._inputs = deque(maxlen=buf_len)
            self._inputs_timestamps = deque(maxlen=buf_len)

        if self._state in [PIDAutotune.STATE_OFF, PIDAutotune.STATE_SUCCEEDED,
                           PIDAutotune.STATE_FAILED]:
            self._initTuner(input_val, now)
            if self._setpoint is None:
                self._setpoint = set_point
        elif (now - self._last_run_timestamp) < self._sampletime * 0.90:  # keep a 10% margin
            return False

        # check input and change relay state if necessary
        if (self._state == PIDAutotune.STATE_RELAY_STEP_UP
                and input_val > self._setpoint + self._noiseband):
            self._state = PIDAutotune.STATE_RELAY_STEP_DOWN
            _LOGGER.debug('switched state: %s', self._state)
            _LOGGER.debug('input: %.1f', input_val)
        elif (self._state == PIDAutotune.STATE_RELAY_STEP_DOWN
                and input_val < self._setpoint - self._noiseband):
            self._state = PIDAutotune.STATE_RELAY_STEP_UP
            _LOGGER.debug('switched state: %s', self._state)
            _LOGGER.debug('input: %.1f', input_val)

        # set output
        if (self._state == PIDAutotune.STATE_RELAY_STEP_UP):
            self._output = self._initial_output + self._outputstep
        elif self._state == PIDAutotune.STATE_RELAY_STEP_DOWN:
            self._output = self._initial_output - self._outputstep

        # respect output limits
        self._output = min(self._output, self._out_max)
        self._output = max(self._output, self._out_min)

        self._inputs.append(input_val)
        self._inputs_timestamps.append(now)
        self._last_run_timestamp = now

        # we don't want to trust the maxes or mins until the input array is full
        if self._inputs.maxlen is not None and len(self._inputs) < self._inputs.maxlen:
            return False

        return self.analysis()

    def _initTuner(self, inputValue, timestamp):
        self._peak_type = 0
        self._peak_count = 0
        self._output = 0
        self._initial_output = 0
        self._Ku = 0
        self._Pu = 0
        self._inputs.clear()
        self._inputs_timestamps.clear()
        self._peaks.clear()
        self._peak_timestamps.clear()
        self._state = PIDAutotune.STATE_RELAY_STEP_UP

    def analysis(self):
        if not self._inputs:
            return False

        input_val = self._inputs[-1]
        now = self._inputs_timestamps[-1]

        # Incrementally classify newest sample against the lookback window
        is_max = all(input_val >= val for val in self._inputs)
        is_min = all(input_val <= val for val in self._inputs)

        inflection = False
        # peak types: -1 = minimum, +1 = maximum
        if is_max:
            if self._peak_type == -1:
                inflection = True
            self._peak_type = 1
        elif is_min:
            if self._peak_type == 1:
                inflection = True
            self._peak_type = -1

        if inflection:
            self._peak_count += 1
            self._peaks.append(input_val)
            self._peak_timestamps.append(now)
            _LOGGER.debug('found peak: %.1f', input_val)
            _LOGGER.debug('peak count: %i', self._peak_count)
        elif self._peaks:
            # Refine current crest/trough while still moving in the same extremum direction
            if self._peak_type == 1 and is_max and input_val >= self._peaks[-1]:
                self._peaks[-1] = input_val
                self._peak_timestamps[-1] = now
            elif self._peak_type == -1 and is_min and input_val <= self._peaks[-1]:
                self._peaks[-1] = input_val
                self._peak_timestamps[-1] = now

        # check for convergence of induced oscillation on completed peaks
        self._induced_amplitude = 0

        if inflection and (self._peak_count > 4) and len(self._peaks) >= 5:
            abs_max = self._peaks[-2]
            abs_min = self._peaks[-2]
            for i in range(0, len(self._peaks) - 2):
                self._induced_amplitude += abs(self._peaks[i] - self._peaks[i+1])
                abs_max = max(self._peaks[i], abs_max)
                abs_min = min(self._peaks[i], abs_min)

            self._induced_amplitude /= 6.0

            if self._induced_amplitude < 0.0001:
                self._induced_amplitude = 0.0001

            amplitude_dev = ((0.5 * (abs_max - abs_min) - self._induced_amplitude)
                             / self._induced_amplitude)

            _LOGGER.debug('amplitude: %.2f', self._induced_amplitude)
            _LOGGER.debug('amplitude deviation: %.2f', amplitude_dev)

            if amplitude_dev < PIDAutotune.PEAK_AMPLITUDE_TOLERANCE:
                self._state = PIDAutotune.STATE_SUCCEEDED

        # terminate after 10 cycles if not converged
        if self._peak_count >= 20:
            self._output = 0
            self._state = PIDAutotune.STATE_FAILED
            return True

        if self._state == PIDAutotune.STATE_SUCCEEDED:
            self._output = 0

            # Effective half-amplitude of relay output (handles asymmetrical out_min/out_max clamping)
            step_high = min(self._out_max, max(self._out_min, self._initial_output + self._outputstep))
            step_low = min(self._out_max, max(self._out_min, self._initial_output - self._outputstep))
            effective_step = max(1e-6, 0.5 * (step_high - step_low))
            self._Ku = 4.0 * effective_step / (self._induced_amplitude * math.pi)

            # Calculate ultimate period in seconds across the 4 finalized peaks
            period1 = self._peak_timestamps[2] - self._peak_timestamps[0]
            period2 = self._peak_timestamps[3] - self._peak_timestamps[1]
            self._Pu = 0.5 * (period1 + period2)
            return True
        return False


PIDAutotuner = PIDAutotune
