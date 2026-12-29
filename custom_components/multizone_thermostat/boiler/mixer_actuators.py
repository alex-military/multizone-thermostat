"""Actuator commands, notifications, and secondary PI loop for mixing valves."""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
import logging
import time
from typing import Any

from ..const import (
    DEFAULT_MIXER_DEADBAND_C,
    DEFAULT_MIXER_KEEPALIVE_S,
    DEFAULT_MIXER_MAX_STEP_PCT,
    DEFAULT_MIXER_MIN_CHANGE_PCT,
    HVAC_MODE_COOL,
    MIXER_TYPE_DIRECT_0_10V,
    MIXER_TYPE_LOCAL_CONTROLLER,
    VALVE_SCALE_VOLT,
    from_celsius,
    get_state_temp_unit,
)
from ..utils import quantize_number_value
from .mixer_safety import BLOCKING_SAFETY_STATES

_LOGGER = logging.getLogger(__name__)


def step_direct_pi(
    cfg: Any,
    state: Any,
    target_c: float,
    supply_c: float,
    dt_s: float,
    hvac_mode: str,
) -> float:
    """Compute next direct 0-10V / 0-100% valve position (%) with deadband, anti-windup, and rate limit."""
    err = (target_c - supply_c) if hvac_mode != HVAC_MODE_COOL else (supply_c - target_c)
    prev = float(state.valve_position_pct or 0.0)
    if abs(err) <= DEFAULT_MIXER_DEADBAND_C:
        return round(prev, 1)

    eff_dt = min(max(dt_s, 1.0), 60.0) if dt_s > 0.0 else 15.0
    if not ((prev >= 100.0 and err > 0.0) or (prev <= 0.0 and err < 0.0)):
        state._pi_integral = max(0.0, min(100.0, state._pi_integral + err * cfg.pi_ki * eff_dt))

    raw_pos = max(0.0, min(100.0, err * cfg.pi_kp + state._pi_integral))
    delta = max(-DEFAULT_MIXER_MAX_STEP_PCT, min(DEFAULT_MIXER_MAX_STEP_PCT, raw_pos - prev))
    return round(max(0.0, min(100.0, prev + delta)), 1)


async def async_notify_critical(
    hass: Any,
    cfg: Any,
    state: Any,
    tag: str,
    message: str,
) -> None:
    """Emit a persistent notification once per safety state tag."""
    if state._last_notified_state == tag:
        return
    state._last_notified_state = tag
    services = getattr(hass, "services", None)
    if services is None:
        return
    try:
        await services.async_call(
            "persistent_notification",
            "create",
            {
                "notification_id": f"multizone_mixer_{cfg.id}_{tag}",
                "title": f"Multizone Thermostat — Mixing Valve Safety ({cfg.name})",
                "message": message,
            },
            blocking=False,
        )
    except Exception as err:
        _LOGGER.debug("Failed creating notification for mixer %s: %s", cfg.id, err)


async def async_send_local_setpoint(
    hass: Any,
    cfg: Any,
    state: Any,
    target_c: float,
    now: float,
    force: bool = False,
) -> None:
    """Send quantized flow-temperature setpoint to a local ESPHome/PLC mixer controller."""
    if cfg.mixer_type != MIXER_TYPE_LOCAL_CONTROLLER or not cfg.setpoint_entity:
        return
    states = getattr(hass, "states", None)
    st = states.get(cfg.setpoint_entity) if states is not None else None
    if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
        return

    domain = cfg.setpoint_entity.split(".", 1)[0] if "." in cfg.setpoint_entity else "number"
    out_val = float(target_c)
    if domain in ("number", "input_number"):
        unit = get_state_temp_unit(st)
        if unit and str(unit).strip().lower() in ("°f", "f", "fahrenheit"):
            out_val = round(from_celsius(target_c, unit=unit), 1)
        out_val = quantize_number_value(out_val, st, clamp_bounds=True)
    else:
        out_val = round(from_celsius(target_c, hass), 1)

    value_changed = state.last_sent_setpoint is None or abs(out_val - state.last_sent_setpoint) >= 0.2
    keepalive_due = (
        state.last_setpoint_sent_mono is not None
        and (now - state.last_setpoint_sent_mono) >= DEFAULT_MIXER_KEEPALIVE_S
    )
    if not (force or value_changed or keepalive_due):
        return

    try:
        if domain in ("number", "input_number"):
            await hass.services.async_call(
                domain,
                "set_value",
                {"entity_id": cfg.setpoint_entity, "value": out_val},
                blocking=False,
            )
        elif domain == "climate":
            await hass.services.async_call(
                "climate",
                "set_temperature",
                {"entity_id": cfg.setpoint_entity, "temperature": out_val},
                blocking=False,
            )
        state.last_sent_setpoint = out_val
        state.last_setpoint_sent_mono = now
    except Exception as err:
        _LOGGER.error("Failed sending setpoint to mixer %s (%s): %s", cfg.id, cfg.setpoint_entity, err)


async def async_send_direct_valve_position(
    hass: Any,
    cfg: Any,
    state: Any,
    position_pct: float,
    force: bool = False,
) -> None:
    """Actuate a direct 0-10V / 0-100% mixing valve with inversion, scale, and anti-wear deadband."""
    if cfg.mixer_type != MIXER_TYPE_DIRECT_0_10V or not cfg.valve_entity:
        return
    pos = round(max(0.0, min(100.0, float(position_pct))), 1)
    state.valve_position_pct = pos

    if (
        not force
        and state._last_sent_valve_pct is not None
        and (
            state._last_sent_valve_pct == pos
            or (
                abs(pos - state._last_sent_valve_pct) < DEFAULT_MIXER_MIN_CHANGE_PCT
                and pos not in (0.0, 100.0)
            )
        )
    ):
        return

    states = getattr(hass, "states", None)
    st = states.get(cfg.valve_entity) if states is not None else None
    if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
        return

    effective_pct = (100.0 - pos) if cfg.invert_output else pos
    domain = cfg.valve_entity.split(".", 1)[0] if "." in cfg.valve_entity else "number"
    try:
        if domain == "valve":
            await hass.services.async_call(
                "valve",
                "set_valve_position",
                {"entity_id": cfg.valve_entity, "position": int(round(effective_pct))},
                blocking=False,
            )
        else:
            target_domain = domain if domain in ("number", "input_number") else "number"
            out_val = (effective_pct / 10.0) if cfg.valve_scale == VALVE_SCALE_VOLT else effective_pct
            out_val = quantize_number_value(out_val, st, clamp_bounds=True)
            if not force:
                try:
                    curr_live = float(getattr(st, "state", ""))
                    if abs(curr_live - out_val) < 1e-4:
                        state._last_sent_valve_pct = pos
                        return
                except (ValueError, TypeError):
                    pass
            await hass.services.async_call(
                target_domain,
                "set_value",
                {"entity_id": cfg.valve_entity, "value": out_val},
                blocking=False,
            )
        state._last_sent_valve_pct = pos
    except Exception as err:
        _LOGGER.error("Failed setting direct mixing valve %s (%s): %s", cfg.id, cfg.valve_entity, err)


async def async_emergency_close_all(
    hass: Any,
    configs: Mapping[str, Any],
    states: Mapping[str, Any],
    now: float | None = None,
) -> None:
    """Command all electronic mixing valves to their safe closed/minimum position."""
    eff_now = time.monotonic() if now is None else float(now)
    for mid, cfg in configs.items():
        state = states[mid]
        state.required_primary_flow_temp = None
        state.target_flow_temp = cfg.min_flow_temp
        state.soft_start_cap = None
        if not state._frozen_tripped:
            state._frozen_start_mono = None
            state._frozen_ref_temp = None
        state._pi_integral = 0.0
        if cfg.mixer_type == MIXER_TYPE_LOCAL_CONTROLLER:
            await async_send_local_setpoint(hass, cfg, state, cfg.min_flow_temp, eff_now, force=True)
        elif cfg.mixer_type == MIXER_TYPE_DIRECT_0_10V:
            await async_send_direct_valve_position(hass, cfg, state, 0.0, force=True)


async def async_exercise_anti_seize(
    hass: Any,
    configs: Mapping[str, Any],
    states: Mapping[str, Any],
    duration_s: float = 60.0,
) -> None:
    """Exercise direct 0-10V mixing valves 0% -> 100% -> 0% (ONLY when generator is OFF)."""
    if not configs:
        return
    hass_states = getattr(hass, "states", None)
    activated: list[tuple[Any, Any]] = []
    try:
        for mid, cfg in configs.items():
            if cfg.mixer_type != MIXER_TYPE_DIRECT_0_10V or not cfg.valve_entity:
                continue
            state = states[mid]
            if state.safety_state in BLOCKING_SAFETY_STATES:
                continue
            st = hass_states.get(cfg.valve_entity) if hass_states is not None else None
            if st is None or str(getattr(st, "state", "")).lower() in ("unavailable", "unknown", "none", ""):
                continue
            await async_send_direct_valve_position(hass, cfg, state, 100.0, force=True)
            state.status_reason = "ANTI_SEIZE - Exercising mixing valve"
            activated.append((cfg, state))
        if activated and duration_s > 0.0:
            await asyncio.sleep(float(duration_s))
    finally:
        for cfg, state in activated:
            try:
                state._pi_integral = 0.0
                await async_send_direct_valve_position(hass, cfg, state, 0.0, force=True)
                state.status_reason = "IDLE - Anti-seize complete"
            except Exception as err:
                _LOGGER.error("Failed closing mixing valve %s after anti-seize: %s", cfg.id, err)
