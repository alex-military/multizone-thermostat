"""Shared numeric, timestamp, state-reading, and sensor helpers."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
import math
from typing import Any

from .const import get_state_temp_unit, to_celsius


def opt_float(val: Any) -> float | None:
    """Convert scalar value to a finite float, or return None."""
    if val is None or val == "" or isinstance(val, bool):
        return None
    if not isinstance(val, (int, float, str)):
        return None
    try:
        parsed = float(val)
    except (ValueError, TypeError):
        return None
    return parsed if math.isfinite(parsed) else None


def float_or(val: Any, default: float) -> float:
    """Convert value to a finite float safely, returning ``default`` otherwise."""
    parsed = opt_float(val)
    return parsed if parsed is not None else float(default)


def now_utc() -> datetime:
    """Return current UTC datetime via Home Assistant util if available."""
    try:
        import homeassistant.util.dt as dt_util

        return dt_util.utcnow()
    except Exception:
        return datetime.now(timezone.utc)


def get_state(hass: Any, entity_id: str | None) -> Any | None:
    """Safely retrieve an entity state object from Home Assistant."""
    if not entity_id or not isinstance(entity_id, str):
        return None
    states = getattr(hass, "states", None)
    if states is None:
        return None
    return states.get(entity_id)


def get_attrs(st: Any) -> Mapping[str, Any]:
    """Safely extract state attributes mapping."""
    if st is None:
        return {}
    try:
        attrs = st.attributes
        return attrs if isinstance(attrs, Mapping) else {}
    except AttributeError:
        return {}


def quantize_number_value(value: float, st: Any, clamp_bounds: bool = False) -> float:
    """Align a numeric setpoint to an entity's step (and optionally clamp min/max).

    When ``clamp_bounds=False`` (OpenTherm legacy behavior), values are aligned to
    ``step``/``min`` offset without clamping and returned unchanged if ``step`` is
    missing or invalid.

    When ``clamp_bounds=True`` (mixing valve behavior), values are clamped to
    ``[min, max]`` before and after step alignment and rounded to 1 decimal place
    if state attributes are unavailable.
    """
    attrs = getattr(st, "attributes", None) if st is not None else None
    if clamp_bounds:
        if not isinstance(attrs, Mapping):
            return round(value, 1)
        e_min = opt_float(attrs.get("min"))
        e_max = opt_float(attrs.get("max"))
        e_step = opt_float(attrs.get("step"))

        val = value
        if e_min is not None:
            val = max(e_min, val)
        if e_max is not None:
            val = min(e_max, val)
        if e_step is not None and e_step > 0.0:
            if e_min is not None:
                val = e_min + round((val - e_min) / e_step) * e_step
            else:
                val = round(val / e_step) * e_step
            if e_min is not None:
                val = max(e_min, val)
            if e_max is not None:
                val = min(e_max, val)

        val = round(val, 4)
        if (
            e_step is not None
            and e_step >= 1.0
            and float(e_step).is_integer()
            and (e_min is None or float(e_min).is_integer())
        ):
            val = float(int(round(val)))
        return val

    if attrs is None or not hasattr(attrs, "get"):
        return value
    step = opt_float(attrs.get("step"))
    if step is None or step <= 0.0:
        return value

    base_min = opt_float(attrs.get("min"))
    if base_min is not None:
        aligned = base_min + round((value - base_min) / step) * step
    else:
        aligned = round(value / step) * step
    aligned = round(aligned, 4)
    if step >= 1.0 and float(step).is_integer() and (base_min is None or float(base_min).is_integer()):
        aligned = float(int(round(aligned)))
    return aligned


def read_temp_sensor_c(
    hass: Any,
    entity_id: str | None,
    stale_s: float = 300.0,
) -> tuple[float | None, str | None]:
    """Read and validate a temperature sensor in Celsius.

    Returns ``(temp_c, error_reason)``. If ``entity_id`` is unset or not a string,
    returns ``(None, None)`` (no sensor configured).
    """
    if not entity_id or not isinstance(entity_id, str):
        return None, None
    states = getattr(hass, "states", None)
    if states is None:
        return None, "unavailable"
    st = states.get(entity_id)
    if st is None:
        return None, "unavailable"
    raw_state = getattr(st, "state", None)
    if raw_state is None or str(raw_state).strip().lower() in ("unavailable", "unknown", "none", ""):
        return None, str(raw_state or "unavailable")
    try:
        val = float(raw_state)
    except (ValueError, TypeError):
        return None, "non-numeric"
    if not math.isfinite(val):
        return None, "non-finite"

    last_updated = getattr(st, "last_updated", None)
    if isinstance(last_updated, datetime):
        ts = last_updated if last_updated.tzinfo is not None else last_updated.replace(tzinfo=timezone.utc)
        if (now_utc() - ts).total_seconds() > stale_s:
            return None, "stale"

    return to_celsius(val, get_state_temp_unit(st), hass), None
