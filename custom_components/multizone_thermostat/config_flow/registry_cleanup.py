"""Shared Home Assistant entity & device registry cleanup helpers for Config/Options Flow."""
from __future__ import annotations

from collections.abc import Callable
import logging
from typing import Any

from homeassistant.helpers import device_registry as dr, entity_registry as er

from ..const import (
    DOMAIN,
    ZONE_ROLE_DIAGNOSTIC,
    ZONE_ROLE_INDEPENDENT,
    async_get_device_by_identifier_compat,
    make_hydraulic_slug,
    make_zone_entity_id,
)
from .helpers import _remove_entity_from_registry

_LOGGER = logging.getLogger(__name__)


def _zone_safe_name(zone_name: str) -> str:
    safe_name = zone_name.lower().replace(" ", "_").replace("-", "_")
    return "".join(c for c in safe_name if c.isalnum() or c == "_")


def cleanup_zone_registry(
    hass: Any,
    entry_id: str,
    zone_name: str,
    remove_entity_fn: Callable[[Any, str], None] | None = None,
) -> None:
    """Remove all entities and the device associated with a removed zone."""
    rm_fn = remove_entity_fn or _remove_entity_from_registry
    ent_reg = er.async_get(hass)
    vt_id = make_zone_entity_id(zone_name)
    rm_fn(hass, vt_id)

    safe_name = _zone_safe_name(zone_name)
    climate_id_for_unique = make_zone_entity_id(zone_name)
    eid_prefix = f"{DOMAIN}_{entry_id}"

    zone_unique_ids = [
        ("climate", f"{eid_prefix}_zone_{safe_name}"),
        ("climate", f"{eid_prefix}_zone_{climate_id_for_unique}"),
        ("select", f"{eid_prefix}_zone_mode_{climate_id_for_unique.replace('.', '_')}"),
        ("select", f"{eid_prefix}_zone_mode_{safe_name}"),
        ("switch", f"{eid_prefix}_physical_sync_{safe_name}"),
        ("switch", f"{eid_prefix}_physical_sync_{climate_id_for_unique}"),
        ("switch", f"{eid_prefix}_passive_heat_{safe_name}"),
        ("switch", f"{eid_prefix}_passive_heat_{climate_id_for_unique}"),
        ("binary_sensor", f"{eid_prefix}_anomaly_{safe_name}"),
        ("binary_sensor", f"{eid_prefix}_anomaly_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_demand_{safe_name}"),
        ("sensor", f"{eid_prefix}_demand_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_autotune_{safe_name}"),
        ("sensor", f"{eid_prefix}_autotune_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_heating_rate_{safe_name}"),
        ("sensor", f"{eid_prefix}_heating_rate_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_cooling_rate_{safe_name}"),
        ("sensor", f"{eid_prefix}_cooling_rate_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_thermal_inertia_{safe_name}"),
        ("sensor", f"{eid_prefix}_thermal_inertia_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_energy_class_{safe_name}"),
        ("sensor", f"{eid_prefix}_energy_class_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_thermal_retention_{safe_name}"),
        ("sensor", f"{eid_prefix}_thermal_retention_{climate_id_for_unique}"),
        ("sensor", f"{eid_prefix}_radiator_sizing_{safe_name}"),
        ("sensor", f"{eid_prefix}_radiator_sizing_{climate_id_for_unique}"),
        ("switch", f"{eid_prefix}_pid_manual_unlock_{safe_name}"),
        ("switch", f"{eid_prefix}_pid_manual_unlock_{climate_id_for_unique}"),
        ("number", f"{eid_prefix}_pid_kp_{safe_name}"),
        ("number", f"{eid_prefix}_pid_kp_{climate_id_for_unique}"),
        ("number", f"{eid_prefix}_pid_ki_{safe_name}"),
        ("number", f"{eid_prefix}_pid_ki_{climate_id_for_unique}"),
        ("number", f"{eid_prefix}_pid_kd_{safe_name}"),
        ("number", f"{eid_prefix}_pid_kd_{climate_id_for_unique}"),
        ("button", f"{eid_prefix}_reset_autotune_{safe_name}"),
        ("button", f"{eid_prefix}_reset_autotune_{climate_id_for_unique}"),
    ]
    for domain_name, unique_id in zone_unique_ids:
        ent_id = ent_reg.async_get_entity_id(domain_name, DOMAIN, unique_id)
        if ent_id:
            ent_reg.async_remove(ent_id)
            _LOGGER.debug("Removed orphaned %s entity %s from registry", domain_name, ent_id)

    try:
        dev_reg = dr.async_get(hass)
        slug_name = climate_id_for_unique.replace(f"climate.{DOMAIN}_", "", 1)
        for zone_ident in dict.fromkeys((safe_name, slug_name)):
            device = async_get_device_by_identifier_compat(
                dev_reg,
                (DOMAIN, f"{entry_id}_zone_{zone_ident}"),
                entry_id,
            )
            if device is not None:
                try:
                    dev_entities = er.async_entries_for_device(ent_reg, device.id, include_disabled_entities=True)
                except TypeError:
                    dev_entities = er.async_entries_for_device(ent_reg, device.id)
                if isinstance(dev_entities, (list, tuple)):
                    for dev_ent in list(dev_entities):
                        if getattr(dev_ent, "entity_id", None):
                            ent_reg.async_remove(dev_ent.entity_id)
                dev_reg.async_remove_device(device.id)
                _LOGGER.debug("Removed zone device %s from device registry", device.id)
    except Exception as ex:
        _LOGGER.debug("Error removing device from registry: %s", ex)


def cleanup_zone_role_entities(
    hass: Any,
    entry_id: str,
    zone_name: str,
    zone_role: str,
    remove_entity_fn: Callable[[Any, str], None] | None = None,
) -> None:
    """Remove control-only entities from registry when switching to diagnostic_only or independent."""
    if zone_role not in (ZONE_ROLE_DIAGNOSTIC, ZONE_ROLE_INDEPENDENT):
        return
    try:
        ent_reg = er.async_get(hass)
    except Exception:
        return
    if not ent_reg:
        return

    rm_fn = remove_entity_fn or _remove_entity_from_registry
    safe_name = _zone_safe_name(zone_name)
    cid = make_zone_entity_id(zone_name)
    eid_prefix = f"{DOMAIN}_{entry_id}"

    keys_to_remove: list[tuple[str, str]] = [
        ("select", f"{eid_prefix}_zone_mode_{cid.replace('.', '_')}"),
        ("select", f"{eid_prefix}_zone_mode_{safe_name}"),
    ]
    if zone_role == ZONE_ROLE_DIAGNOSTIC:
        rm_fn(hass, cid)
        for domain_name, stem in (
            ("climate", "zone"),
            ("switch", "physical_sync"),
            ("switch", "passive_heat"),
            ("switch", "pid_manual_unlock"),
            ("number", "pid_kp"),
            ("number", "pid_ki"),
            ("number", "pid_kd"),
            ("button", "reset_autotune"),
            ("sensor", "demand"),
            ("sensor", "autotune"),
            ("sensor", "heating_rate"),
            ("sensor", "thermal_inertia"),
            ("sensor", "radiator_sizing"),
        ):
            keys_to_remove.append((domain_name, f"{eid_prefix}_{stem}_{safe_name}"))
            keys_to_remove.append((domain_name, f"{eid_prefix}_{stem}_{cid}"))

    for domain_name, unique_id in keys_to_remove:
        ent_id = ent_reg.async_get_entity_id(domain_name, DOMAIN, unique_id)
        if ent_id:
            ent_reg.async_remove(ent_id)
            _LOGGER.debug("Removed %s entity %s after zone role change to %s", domain_name, ent_id, zone_role)


def cleanup_circulator_registry(hass: Any, entry_id: str, circulator_id: str) -> None:
    """Remove entities and device associated with a removed external circulator."""
    safe_cid = make_hydraulic_slug(circulator_id)
    try:
        ent_reg = er.async_get(hass)
        for domain_name, stem in (("sensor", "circulator_speed"), ("binary_sensor", "circulator_anomaly")):
            eid = ent_reg.async_get_entity_id(domain_name, DOMAIN, f"{DOMAIN}_{entry_id}_{stem}_{safe_cid}")
            if eid:
                ent_reg.async_remove(eid)
    except Exception as err:
        _LOGGER.debug("Failed removing circulator entities for %s: %s", circulator_id, err)
    try:
        dev_reg = dr.async_get(hass)
        dev = async_get_device_by_identifier_compat(
            dev_reg,
            (DOMAIN, f"{entry_id}_circulator_{safe_cid}"),
            entry_id,
        )
        if dev is not None:
            dev_reg.async_remove_device(dev.id)
    except Exception as err:
        _LOGGER.debug("Failed removing circulator device for %s: %s", circulator_id, err)


def cleanup_mixer_registry(hass: Any, entry_id: str, mixer_id: str) -> None:
    """Remove entities and device associated with a removed mixing valve."""
    safe_mid = make_hydraulic_slug(mixer_id)
    try:
        ent_reg = er.async_get(hass)
        for domain_name, stem in (
            ("sensor", "mixer_target_flow"),
            ("binary_sensor", "mixer_anomaly"),
            ("button", "mixer_reset_safety"),
        ):
            eid = ent_reg.async_get_entity_id(domain_name, DOMAIN, f"{DOMAIN}_{entry_id}_{stem}_{safe_mid}")
            if eid:
                ent_reg.async_remove(eid)
    except Exception as err:
        _LOGGER.debug("Failed removing mixer entities for %s: %s", mixer_id, err)
    try:
        dev_reg = dr.async_get(hass)
        dev = async_get_device_by_identifier_compat(
            dev_reg,
            (DOMAIN, f"{entry_id}_mixer_{safe_mid}"),
            entry_id,
        )
        if dev is not None:
            dev_reg.async_remove_device(dev.id)
    except Exception as err:
        _LOGGER.debug("Failed removing mixer device for %s: %s", mixer_id, err)
