"""Pure pump PWM/0-10V profile catalog and ΔT variable-speed math (Phase 12).

Home-Assistant-independent module so curve mapping and control math can be
unit-tested directly and extended with new brands/models without touching
controller logic.
"""
from __future__ import annotations

from dataclasses import dataclass
import math


PROFILE_LINEAR = "linear_0_10v"
PROFILE_GRUNDFOS_A = "grundfos_profile_a"
PROFILE_GRUNDFOS_C = "grundfos_profile_c"
PROFILE_WILO_IPWM1 = "wilo_ipwm1_heating"
PROFILE_WILO_IPWM2 = "wilo_ipwm2_solar"
PROFILE_CUSTOM = "custom"


@dataclass(frozen=True)
class PumpProfile:
    """Mapping between logical speed (0=OFF, min..100=ON) and output duty (%)."""

    id: str
    name: str
    off_duty: float
    min_speed_duty: float
    max_speed_duty: float

    @property
    def is_inverted(self) -> bool:
        """Return True when higher speed maps to lower PWM duty cycle."""
        return self.min_speed_duty > self.max_speed_duty


PUMP_PROFILES: dict[str, PumpProfile] = {
    PROFILE_LINEAR: PumpProfile(
        id=PROFILE_LINEAR,
        name="Linear 0-10V / 0-100%",
        off_duty=0.0,
        min_speed_duty=25.0,
        max_speed_duty=100.0,
    ),
    PROFILE_GRUNDFOS_A: PumpProfile(
        id=PROFILE_GRUNDFOS_A,
        name="Grundfos Profile A (ALPHA1 L / ALPHA2 / UPM3 Heating, Inverted)",
        off_duty=98.0,
        min_speed_duty=84.0,
        max_speed_duty=10.0,
    ),
    PROFILE_GRUNDFOS_C: PumpProfile(
        id=PROFILE_GRUNDFOS_C,
        name="Grundfos Profile C (Solar / Direct)",
        off_duty=3.0,
        min_speed_duty=15.0,
        max_speed_duty=90.0,
    ),
    PROFILE_WILO_IPWM1: PumpProfile(
        id=PROFILE_WILO_IPWM1,
        name="Wilo iPWM1 (Heating, Inverted)",
        off_duty=98.0,
        min_speed_duty=85.0,
        max_speed_duty=10.0,
    ),
    PROFILE_WILO_IPWM2: PumpProfile(
        id=PROFILE_WILO_IPWM2,
        name="Wilo iPWM2 (Solar / Direct)",
        off_duty=3.0,
        min_speed_duty=15.0,
        max_speed_duty=95.0,
    ),
}


def _clamp_finite(value: float | None, default: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Return value clamped to [lo, hi], falling back to default if None or non-finite."""
    if value is None or isinstance(value, bool):
        return default
    try:
        parsed = float(value)
    except (ValueError, TypeError):
        return default
    if not math.isfinite(parsed):
        return default
    return max(lo, min(hi, parsed))


def resolve_pump_profile(
    profile_id: str,
    custom_off: float | None = None,
    custom_min: float | None = None,
    custom_max: float | None = None,
) -> PumpProfile:
    """Resolve a built-in pump profile or construct a custom profile."""
    if profile_id == PROFILE_CUSTOM:
        return PumpProfile(
            id=PROFILE_CUSTOM,
            name="Custom PWM Profile",
            off_duty=_clamp_finite(custom_off, 0.0, 0.0, 100.0),
            min_speed_duty=_clamp_finite(custom_min, 25.0, 0.0, 100.0),
            max_speed_duty=_clamp_finite(custom_max, 100.0, 0.0, 100.0),
        )
    return PUMP_PROFILES.get(profile_id, PUMP_PROFILES[PROFILE_LINEAR])


def map_speed_to_duty(
    speed_pct: float,
    profile: PumpProfile,
    min_speed_pct: float = 0.0,
) -> float:
    """Map logical pump speed (0=OFF, >0=ON) to output PWM duty percentage."""
    if isinstance(speed_pct, bool):
        return round(profile.off_duty, 2)
    try:
        spd = float(speed_pct)
    except (ValueError, TypeError):
        return round(profile.off_duty, 2)
    if not math.isfinite(spd) or spd <= 0.0:
        return round(profile.off_duty, 2)

    eff_min = _clamp_finite(min_speed_pct, 0.0, 0.0, 99.0)
    clamped = max(eff_min, min(100.0, spd))
    frac = (clamped - eff_min) / max(1.0, 100.0 - eff_min)
    duty = profile.min_speed_duty + frac * (profile.max_speed_duty - profile.min_speed_duty)
    return round(duty, 2)


def duty_to_entity_value(
    duty_pct: float,
    output_scale: str = "percent",
    entity_min: float | None = None,
    entity_max: float | None = None,
    entity_step: float | None = None,
) -> float:
    """Convert PWM duty (%) to HA entity value (percent or 0-10V), clamped and step-quantized."""
    val = duty_pct / 10.0 if output_scale == "volt" else float(duty_pct)

    eff_min: float | None = None
    if entity_min is not None and not isinstance(entity_min, bool):
        try:
            cand = float(entity_min)
            if math.isfinite(cand):
                eff_min = cand
        except (ValueError, TypeError):
            eff_min = None

    eff_max: float | None = None
    if entity_max is not None and not isinstance(entity_max, bool):
        try:
            cand = float(entity_max)
            if math.isfinite(cand):
                eff_max = cand
        except (ValueError, TypeError):
            eff_max = None

    if eff_min is not None:
        val = max(eff_min, val)
    if eff_max is not None:
        val = min(eff_max, val)

    eff_step: float | None = None
    if entity_step is not None and not isinstance(entity_step, bool):
        try:
            cand = float(entity_step)
            if math.isfinite(cand) and cand > 0.0:
                eff_step = cand
        except (ValueError, TypeError):
            eff_step = None

    if eff_step is not None:
        if eff_min is not None:
            aligned = eff_min + round((val - eff_min) / eff_step) * eff_step
        else:
            aligned = round(val / eff_step) * eff_step
        if eff_min is not None:
            aligned = max(eff_min, aligned)
        if eff_max is not None:
            aligned = min(eff_max, aligned)
        val = aligned

    val = round(val, 4)
    if eff_step is not None and eff_step >= 1.0 and float(eff_step).is_integer() and (
        eff_min is None or float(eff_min).is_integer()
    ):
        val = float(int(round(val)))
    return val


def compute_delta_t_target_speed(
    current_speed_pct: float,
    supply_c: float | None,
    return_c: float | None,
    target_delta_t: float,
    min_speed_pct: float,
    demand_pct: float,
    hvac_mode: str = "heat",
    deadband_c: float = 0.5,
    kp_speed: float = 6.0,
    max_step_pct: float = 5.0,
) -> tuple[float, str, float | None]:
    """Compute next variable-speed pump command (%) from ΔT feedback or demand fallback.

    Returns ``(new_speed_pct, control_mode, measured_delta_t)``.
    """
    eff_min = _clamp_finite(min_speed_pct, 25.0, 0.0, 100.0)
    eff_demand = _clamp_finite(demand_pct, 0.0, 0.0, 100.0)
    eff_curr = _clamp_finite(current_speed_pct, 0.0, 0.0, 100.0)

    has_valid_sensors = (
        supply_c is not None
        and return_c is not None
        and not isinstance(supply_c, bool)
        and not isinstance(return_c, bool)
        and math.isfinite(float(supply_c))
        and math.isfinite(float(return_c))
    )
    measured_dt: float | None = None
    if has_valid_sensors:
        sup = float(supply_c)  # type: ignore[arg-type]
        ret = float(return_c)  # type: ignore[arg-type]
        raw_dt = (ret - sup) if str(hvac_mode).lower() == "cool" else (sup - ret)
        measured_dt = round(raw_dt, 2)

    if eff_demand <= 0.0:
        return 0.0, "off", measured_dt

    if not has_valid_sensors or measured_dt is None:
        fallback_speed = max(eff_min, min(100.0, eff_demand))
        return round(fallback_speed, 1), "demand_fallback", None

    err = measured_dt - float(target_delta_t)
    if abs(err) <= float(deadband_c):
        hold_speed = max(eff_min, min(100.0, eff_curr if eff_curr > 0.0 else eff_demand))
        return round(hold_speed, 1), "delta_t", measured_dt

    base = max(eff_min, eff_curr) if eff_curr > 0.0 else max(eff_min, min(100.0, eff_demand))
    step = max(-float(max_step_pct), min(float(max_step_pct), err * float(kp_speed)))
    new_speed = max(eff_min, min(100.0, base + step))
    return round(new_speed, 1), "delta_t", measured_dt
