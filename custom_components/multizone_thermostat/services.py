"""Service schemas, validators, and registration for Multizone Thermostat."""
from __future__ import annotations

from collections.abc import Mapping
import inspect
import logging
import math
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant

try:
    from homeassistant.exceptions import HomeAssistantError
except ImportError:
    HomeAssistantError = Exception  # type: ignore[misc,assignment]
try:
    from homeassistant.exceptions import ServiceValidationError
except ImportError:
    ServiceValidationError = HomeAssistantError  # type: ignore[misc,assignment]

from .const import (
    CONF_ZONE_NAME,
    DOMAIN,
    HVAC_MODE_COOL,
    HVAC_MODE_HEAT,
    from_celsius,
    make_zone_entity_id,
    resolve_zone_id_safe,
    to_celsius,
)

_LOGGER = logging.getLogger(__name__)


async def _async_refresh_orchestrator(orch: Any) -> None:
    """Refresh plant orchestrator using public async_refresh (with mock fallback)."""
    if orch is None:
        return
    refresh_fn = getattr(orch, "async_refresh", None)
    if inspect.iscoroutinefunction(refresh_fn):
        await refresh_fn()
        return
    legacy_fn = getattr(orch, "_async_update_boiler", None)
    if inspect.iscoroutinefunction(legacy_fn):
        await legacy_fn()


def _get_active_coordinators(hass: HomeAssistant) -> list[Any]:
    """Retrieve all active Multizone coordinator instances."""
    domain_data = hass.data.get(DOMAIN, {})
    coordinators: list[Any] = []
    if isinstance(domain_data, dict):
        for val in domain_data.values():
            if isinstance(val, dict) and "coordinator" in val:
                coordinators.append(val["coordinator"])
    return coordinators


def _extract_entity_ids(data: Mapping[str, Any]) -> list[str]:
    """Extract and validate a list of entity IDs from service call data."""
    raw = data.get("climate_entity")
    if raw is None:
        raw = data.get("entity_id")
    if raw is None:
        raise vol.Invalid("Missing required parameter: climate_entity or entity_id")
    if isinstance(raw, str):
        v = raw.strip()
        if not v:
            raise vol.Invalid("climate_entity or entity_id cannot be empty")
        return [v]
    if isinstance(raw, (list, tuple, set)):
        result = [str(x).strip() for x in raw if isinstance(x, str) and str(x).strip()]
        if not result:
            raise vol.Invalid("climate_entity or entity_id list contained no valid entity IDs")
        return result
    raise vol.Invalid(f"Invalid climate_entity or entity_id type: {type(raw)}")


def _validate_has_target_entity(data: Mapping[str, Any]) -> Mapping[str, Any]:
    """Validate that at least one of climate_entity or entity_id is specified."""
    if not data.get("climate_entity") and not data.get("entity_id"):
        raise vol.Invalid("Must specify either 'climate_entity' or 'entity_id'")
    return data


def _validate_has_profile_id(data: Mapping[str, Any]) -> Mapping[str, Any]:
    """Validate that profile_id is supplied either directly or inside a nested profile dict."""
    if data.get("profile_id"):
        return data
    profile = data.get("profile")
    if isinstance(profile, Mapping) and (profile.get("profile_id") or profile.get("id")):
        return data
    raise vol.Invalid("Must specify 'profile_id' directly or inside 'profile'")


def _validate_has_operation_mode(data: Mapping[str, Any]) -> Mapping[str, Any]:
    """Validate that at least one of operation_mode or hvac_mode is specified."""
    if not data.get("operation_mode") and not data.get("hvac_mode"):
        raise vol.Invalid("Must specify either 'operation_mode' or 'hvac_mode'")
    return data


def _finite_float(val: Any) -> float:
    """Validate that a value can be coerced to a finite float."""
    try:
        f = float(val)
    except (ValueError, TypeError):
        raise vol.Invalid(f"Value {val} cannot be converted to float")
    if not math.isfinite(f):
        raise vol.Invalid(f"Value {val} must be finite")
    return f


SERVICE_SAVE_SCHEDULE_PROFILE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional("profile_id"): str,
            vol.Optional("name"): str,
            vol.Optional("baseline_preset"): vol.In(["comfort", "eco", "sleep", "away"]),
            vol.Optional("days"): dict,
            vol.Optional("profile"): dict,
        }
    ),
    _validate_has_profile_id,
)

SERVICE_ACTIVATE_SCHEDULE_PROFILE_SCHEMA = vol.Schema(
    {
        vol.Required("profile_id"): str,
        vol.Optional("expires_at"): vol.Any(None, str),
        vol.Optional("fallback_profile", default="standard"): str,
    }
)

SERVICE_DUPLICATE_SCHEDULE_PROFILE_SCHEMA = vol.Schema(
    {
        vol.Required("source_profile_id"): str,
        vol.Required("target_profile_id"): str,
        vol.Optional("target_name"): vol.Any(None, str),
    }
)

SERVICE_SET_SMART_RETURN_SCHEMA = vol.Schema(
    {
        vol.Required("arrival_time"): str,
        vol.Optional("preset", default="comfort"): vol.In(["comfort", "eco", "sleep", "away"]),
        vol.Optional("zones"): vol.Any(None, [str]),
    }
)

SERVICE_CANCEL_SMART_RETURN_SCHEMA = vol.Schema({})

SERVICE_CLEAR_ZONE_OVERRIDE_SCHEMA = vol.Schema(
    {
        vol.Optional("entity_id"): vol.Any(None, str),
    }
)

SERVICE_SET_PRESET_TEMPERATURE_SCHEMA = vol.Schema(
    {
        vol.Required("preset"): vol.In(["comfort", "eco", "sleep", "away", "manual"]),
        vol.Required("entity_id"): str,
        vol.Required("temperature"): vol.All(_finite_float, vol.Range(min=5.0, max=95.0)),
        vol.Optional("hvac_mode"): vol.Any(None, vol.In(["heat", "cool"])),
    }
)

SERVICE_SET_MASTER_OPERATION_MODE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional("operation_mode"): vol.In([HVAC_MODE_HEAT, HVAC_MODE_COOL]),
            vol.Optional("hvac_mode"): vol.In([HVAC_MODE_HEAT, HVAC_MODE_COOL]),
        }
    ),
    _validate_has_operation_mode,
)

SERVICE_SET_PID_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional("climate_entity"): vol.Any(str, [str]),
            vol.Optional("entity_id"): vol.Any(str, [str]),
            vol.Optional("kp"): vol.All(_finite_float, vol.Range(min=0.1, max=500.0)),
            vol.Optional("ki"): vol.All(_finite_float, vol.Range(min=0.0, max=10.0)),
            vol.Optional("kd"): vol.All(_finite_float, vol.Range(min=0.0, max=50000.0)),
            vol.Optional("lock_parameter"): vol.In(["Kp", "Ki", "Kd", "kp", "ki", "kd", "all", "ALL"]),
            vol.Optional("unlock"): bool,
            vol.Optional("seed_autotuner"): bool,
            vol.Optional("mode"): vol.In(["heat", "cool"]),
        }
    ),
    _validate_has_target_entity,
)

SERVICE_RESET_AUTOTUNE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional("climate_entity"): vol.Any(str, [str]),
            vol.Optional("entity_id"): vol.Any(str, [str]),
            vol.Optional("keep_manual_overrides"): bool,
            vol.Optional("mode"): vol.In(["heat", "cool"]),
        }
    ),
    _validate_has_target_entity,
)


async def async_register_services(hass: HomeAssistant) -> None:
    """Register all Multizone Thermostat integration services."""
    if hass.data[DOMAIN].get("_services_registered"):
        return

    from homeassistant.core import ServiceCall

    async def handle_save_schedule_profile(call: ServiceCall) -> None:
        profile_dict = call.data.get("profile") or {}
        if not isinstance(profile_dict, dict):
            profile_dict = {}
        profile_id = call.data.get("profile_id") or profile_dict.get("profile_id") or profile_dict.get("id")
        if not isinstance(profile_id, str) or not profile_id.strip():
            raise ServiceValidationError("profile_id must be a non-empty string")
        profile_id = profile_id.strip()
        raw_name = call.data.get("name") or profile_dict.get("name")
        if raw_name is not None and not isinstance(raw_name, str):
            raise ServiceValidationError("name must be a string")
        profile_data = {
            "name": raw_name or profile_id.capitalize(),
            "baseline_preset": call.data.get("baseline_preset") or profile_dict.get("baseline_preset") or "eco",
            "days": call.data.get("days") if call.data.get("days") is not None else profile_dict.get("days", {}),
        }
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                await coord.schedule_manager.async_save_profile(profile_id, profile_data)

    async def handle_activate_schedule_profile(call: ServiceCall) -> None:
        profile_id = call.data["profile_id"]
        expires_at = call.data.get("expires_at")
        fallback_profile = call.data.get("fallback_profile", "standard")
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                await coord.schedule_manager.async_activate_profile(
                    profile_id=profile_id,
                    expires_at=expires_at,
                    fallback_profile=fallback_profile,
                )

    async def handle_duplicate_schedule_profile(call: ServiceCall) -> None:
        source_id = call.data["source_profile_id"]
        target_id = call.data["target_profile_id"]
        target_name = call.data.get("target_name")
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                try:
                    await coord.schedule_manager.async_duplicate_profile(
                        source_id=source_id,
                        target_id=target_id,
                        target_name=target_name,
                    )
                except ValueError as err:
                    raise ServiceValidationError(str(err)) from err

    async def handle_set_smart_return(call: ServiceCall) -> None:
        arrival_time = call.data["arrival_time"]
        preset = call.data.get("preset", "comfort")
        zones = call.data.get("zones")
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                try:
                    await coord.schedule_manager.async_set_smart_return(
                        arrival_time=arrival_time,
                        preset=preset,
                        zones=zones,
                    )
                except ValueError as err:
                    raise ServiceValidationError(str(err)) from err

    async def handle_cancel_smart_return(call: ServiceCall) -> None:
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                await coord.schedule_manager.async_cancel_smart_return()

    async def handle_clear_zone_override(call: ServiceCall) -> None:
        entity_id = call.data.get("entity_id")
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "schedule_manager"):
                await coord.schedule_manager.async_clear_manual_override(entity_id)

    async def handle_set_preset_temperature(call: ServiceCall) -> None:
        preset = call.data["preset"]
        entity_id = call.data["entity_id"]
        temperature = to_celsius(float(call.data["temperature"]), None, hass)
        hvac_mode = call.data.get("hvac_mode")
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "zone_manager"):
                coord.zone_manager.update_preset_temperature(preset, entity_id, temperature, hvac_mode=hvac_mode)
                sched_mgr = getattr(coord, "schedule_manager", None)
                sched_enabled = bool(sched_mgr and getattr(sched_mgr, "scheduler_enabled", False) is True)
                cur_gp = getattr(coord.zone_manager, "current_global_preset", None)
                master_mode = str(getattr(coord, "master_hvac_mode", "heat")).lower()
                mode_matches = hvac_mode is None or str(hvac_mode).lower() == master_mode
                if not sched_enabled and preset == cur_gp and mode_matches:
                    canon = resolve_zone_id_safe(coord, entity_id)
                    climate_ent = getattr(coord, "_climate_entities", {}).get(canon)
                    apply_fn = getattr(climate_ent, "async_apply_internal_target", None) if climate_ent is not None else None
                    if inspect.iscoroutinefunction(apply_fn):
                        await apply_fn(temperature)
                    else:
                        if climate_ent is not None and hasattr(climate_ent, "_target_temperature"):
                            climate_ent._target_temperature = temperature
                        get_real = getattr(coord, "get_real_entity_id", None)
                        resolved = get_real(canon) if callable(get_real) else None
                        real_cid = resolved if isinstance(resolved, str) and resolved else canon
                        if hasattr(hass, "services") and hass.services:
                            from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN, SERVICE_SET_TEMPERATURE
                            from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE

                            await hass.services.async_call(
                                CLIMATE_DOMAIN,
                                SERVICE_SET_TEMPERATURE,
                                {ATTR_ENTITY_ID: real_cid, ATTR_TEMPERATURE: round(from_celsius(temperature, hass), 1)},
                                blocking=False,
                            )
            if hasattr(coord, "schedule_manager"):
                active_ss = getattr(coord.schedule_manager, "_active_smart_starts", None)
                if isinstance(active_ss, dict):
                    active_ss.clear()
                await coord.schedule_manager.async_evaluate_schedule()

    async def handle_set_master_operation_mode(call: ServiceCall) -> None:
        mode = call.data.get("operation_mode") or call.data.get("hvac_mode")
        if mode not in (HVAC_MODE_HEAT, HVAC_MODE_COOL):
            _LOGGER.warning("Invalid master operation mode: %s", mode)
            return
        for coord in _get_active_coordinators(hass):
            if hasattr(coord, "async_set_master_hvac_mode"):
                await coord.async_set_master_hvac_mode(mode)

    def _find_zone_name_for_entity(coord: Any, climate_entity: str) -> str | None:
        canon = coord.resolve_zone_id(climate_entity) if hasattr(coord, "resolve_zone_id") else climate_entity
        for zone in getattr(coord, "zones", []) or []:
            zname = zone.get(CONF_ZONE_NAME) if isinstance(zone, dict) else None
            if zname and make_zone_entity_id(zname) == canon:
                return zname
        return None

    async def handle_set_pid_parameters(call: ServiceCall) -> None:
        data = dict(call.data) if hasattr(call, "data") and isinstance(call.data, Mapping) else {}
        entity_ids = _extract_entity_ids(data)

        def _val_finite_range(v: Any, name: str, min_v: float, max_v: float) -> float | None:
            if v is None:
                return None
            try:
                f = float(v)
            except (ValueError, TypeError):
                raise vol.Invalid(f"Parameter '{name}' must be a float, got {v!r}")
            if not math.isfinite(f):
                raise vol.Invalid(f"Parameter '{name}' must be finite, got {f}")
            if not (min_v <= f <= max_v):
                raise vol.Invalid(f"Parameter '{name}' must be between {min_v} and {max_v}, got {f}")
            return f

        kp = _val_finite_range(data.get("kp"), "kp", 0.1, 500.0)
        ki = _val_finite_range(data.get("ki"), "ki", 0.0, 10.0)
        kd = _val_finite_range(data.get("kd"), "kd", 0.0, 50000.0)

        lock_param = data.get("lock_parameter")
        if lock_param is not None and lock_param not in ("Kp", "Ki", "Kd", "kp", "ki", "kd", "all", "ALL"):
            raise vol.Invalid(f"Invalid lock_parameter: {lock_param}")

        unlock_arg = data.get("unlock")
        if unlock_arg is not None and not isinstance(unlock_arg, bool):
            raise vol.Invalid(f"Parameter 'unlock' must be a boolean, got {unlock_arg!r}")

        raw_seed = data.get("seed_autotuner")
        if raw_seed is not None and not isinstance(raw_seed, bool):
            raise vol.Invalid(f"Parameter 'seed_autotuner' must be a boolean, got {raw_seed!r}")
        seed_autotuner = bool(raw_seed) if raw_seed is not None else False

        mode_arg = data.get("mode")
        if mode_arg is not None and mode_arg not in ("heat", "cool"):
            raise vol.Invalid(f"Invalid mode: {mode_arg}")

        for coord in _get_active_coordinators(hass):
            zc = getattr(coord, "zone_controller", None)
            if not zc or not hasattr(zc, "async_set_zone_pid"):
                continue
            for climate_entity in entity_ids:
                zname = _find_zone_name_for_entity(coord, climate_entity)
                if not seed_autotuner and unlock_arg is not None and zname and hasattr(coord, "async_set_pid_manual_unlock"):
                    await coord.async_set_pid_manual_unlock(zname, bool(unlock_arg))
                kwargs: dict[str, object] = {
                    "kp": kp,
                    "ki": ki,
                    "kd": kd,
                    "lock_param": lock_param,
                }
                if seed_autotuner:
                    kwargs["seed_autotuner"] = True
                if mode_arg is not None:
                    kwargs["mode"] = mode_arg
                updated = await zc.async_set_zone_pid(climate_entity, **kwargs)
                if updated:
                    if seed_autotuner and zname and hasattr(coord, "async_set_pid_manual_unlock"):
                        eff_track = mode_arg or (
                            "cool"
                            if str(getattr(coord, "master_hvac_mode", "heat")).lower() == "cool"
                            else "heat"
                        )
                        resolved_id = (
                            zc._resolve_zone_id(climate_entity)
                            if hasattr(zc, "_resolve_zone_id")
                            else climate_entity
                        )
                        if eff_track == "cool" and hasattr(zc, "_autotuners_cool"):
                            tuner = zc._autotuners_cool.get(resolved_id)
                        elif hasattr(zc, "_autotuners_heat"):
                            tuner = zc._autotuners_heat.get(resolved_id)
                        elif hasattr(zc, "get_autotuner"):
                            tuner = zc.get_autotuner(climate_entity)
                        else:
                            tuner = None
                        if not getattr(tuner, "manual_overrides", None):
                            await coord.async_set_pid_manual_unlock(zname, False)
                    if hasattr(coord, "async_notify_pid_entities"):
                        coord.async_notify_pid_entities()
                    await _async_refresh_orchestrator(getattr(coord, "plant_orchestrator", None))

    async def handle_reset_autotune(call: ServiceCall) -> None:
        data = dict(call.data) if hasattr(call, "data") and isinstance(call.data, Mapping) else {}
        entity_ids = _extract_entity_ids(data)
        raw_keep = data.get("keep_manual_overrides")
        if raw_keep is not None and not isinstance(raw_keep, bool):
            raise vol.Invalid(f"Parameter 'keep_manual_overrides' must be a boolean, got {raw_keep!r}")
        keep_manual = bool(raw_keep) if raw_keep is not None else False

        mode_arg = data.get("mode")
        if mode_arg is not None and mode_arg not in ("heat", "cool"):
            raise vol.Invalid(f"Invalid mode: {mode_arg}")

        for coord in _get_active_coordinators(hass):
            zc = getattr(coord, "zone_controller", None)
            if not zc or not hasattr(zc, "async_reset_zone_autotuner"):
                continue
            for climate_entity in entity_ids:
                kwargs: dict[str, object] = {"keep_manual_overrides": keep_manual}
                if mode_arg is not None:
                    kwargs["mode"] = mode_arg
                ok = await zc.async_reset_zone_autotuner(climate_entity, **kwargs)
                if ok:
                    zname = _find_zone_name_for_entity(coord, climate_entity)
                    if not keep_manual and zname and hasattr(coord, "async_set_pid_manual_unlock"):
                        await coord.async_set_pid_manual_unlock(zname, False)
                    if hasattr(coord, "async_notify_pid_entities"):
                        coord.async_notify_pid_entities()
                    await _async_refresh_orchestrator(getattr(coord, "plant_orchestrator", None))

    async def handle_restore_autotune(call: ServiceCall) -> None:
        data = dict(call.data) if hasattr(call, "data") and isinstance(call.data, Mapping) else {}
        entity_ids = _extract_entity_ids(data)
        raw_keep = data.get("keep_manual_overrides")
        if raw_keep is not None and not isinstance(raw_keep, bool):
            raise vol.Invalid(f"Parameter 'keep_manual_overrides' must be a boolean, got {raw_keep!r}")
        keep_manual = bool(raw_keep) if raw_keep is not None else False

        mode_arg = data.get("mode")
        if mode_arg is not None and mode_arg not in ("heat", "cool"):
            raise vol.Invalid(f"Invalid mode: {mode_arg}")

        for coord in _get_active_coordinators(hass):
            zc = getattr(coord, "zone_controller", None)
            if not zc or not hasattr(zc, "async_restore_zone_autotuner"):
                continue
            for climate_entity in entity_ids:
                kwargs: dict[str, object] = {"keep_manual_overrides": keep_manual}
                if mode_arg is not None:
                    kwargs["mode"] = mode_arg
                ok = await zc.async_restore_zone_autotuner(climate_entity, **kwargs)
                if ok:
                    zname = _find_zone_name_for_entity(coord, climate_entity)
                    if not keep_manual and zname and hasattr(coord, "async_set_pid_manual_unlock"):
                        await coord.async_set_pid_manual_unlock(zname, False)
                    if hasattr(coord, "async_notify_pid_entities"):
                        coord.async_notify_pid_entities()
                    await _async_refresh_orchestrator(getattr(coord, "plant_orchestrator", None))

    services = {
        "save_schedule_profile": (handle_save_schedule_profile, SERVICE_SAVE_SCHEDULE_PROFILE_SCHEMA),
        "activate_schedule_profile": (handle_activate_schedule_profile, SERVICE_ACTIVATE_SCHEDULE_PROFILE_SCHEMA),
        "duplicate_schedule_profile": (handle_duplicate_schedule_profile, SERVICE_DUPLICATE_SCHEDULE_PROFILE_SCHEMA),
        "set_smart_return": (handle_set_smart_return, SERVICE_SET_SMART_RETURN_SCHEMA),
        "cancel_smart_return": (handle_cancel_smart_return, SERVICE_CANCEL_SMART_RETURN_SCHEMA),
        "clear_zone_override": (handle_clear_zone_override, SERVICE_CLEAR_ZONE_OVERRIDE_SCHEMA),
        "set_preset_temperature": (handle_set_preset_temperature, SERVICE_SET_PRESET_TEMPERATURE_SCHEMA),
        "set_master_operation_mode": (handle_set_master_operation_mode, SERVICE_SET_MASTER_OPERATION_MODE_SCHEMA),
        "set_pid_parameters": (handle_set_pid_parameters, SERVICE_SET_PID_SCHEMA),
        "reset_autotune": (handle_reset_autotune, SERVICE_RESET_AUTOTUNE_SCHEMA),
        "restore_autotune": (handle_restore_autotune, SERVICE_RESET_AUTOTUNE_SCHEMA),
    }

    if hasattr(hass, "services") and hasattr(hass.services, "async_register"):
        for svc_name, (handler, schema) in services.items():
            if schema is not None:
                try:
                    hass.services.async_register(DOMAIN, svc_name, handler, schema=schema)
                except TypeError:
                    hass.services.async_register(DOMAIN, svc_name, handler)
            else:
                hass.services.async_register(DOMAIN, svc_name, handler)

    hass.data[DOMAIN]["_services_registered"] = True


_async_register_services = async_register_services
