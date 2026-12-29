"""Multizone Thermostat integration setup."""
from __future__ import annotations

from collections.abc import Mapping
import inspect
import logging
from typing import Any

from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

try:
    from homeassistant.const import EVENT_HOMEASSISTANT_STARTED
except ImportError:
    EVENT_HOMEASSISTANT_STARTED = "homeassistant_started"

from .const import (
    CONF_BOILER_SWITCH,
    CONF_BOILER_MODE,
    CONF_OPENTHERM_ENTITY,
    MODE_RELAY,
    MODE_OPENTHERM,
    CONF_ZONES,
    CONF_ZONE_NAME,
    DOMAIN,
    CONF_ENABLE_GAS_HEATER,
    CONF_ENABLE_HEAT_PUMP,
    CONF_HEAT_PUMP_ENTITY,
    CONF_ZONE_ANTI_SEIZE,
    CONF_ZONE_EMITTER_TYPE,
    DEFAULT_ZONE_EMITTER_TYPE,
    async_get_device_by_identifier_compat,
    make_zone_entity_id,
)
from .coordinator import MultizoneCoordinator
from .services import (
    SERVICE_ACTIVATE_SCHEDULE_PROFILE_SCHEMA,
    SERVICE_CANCEL_SMART_RETURN_SCHEMA,
    SERVICE_CLEAR_ZONE_OVERRIDE_SCHEMA,
    SERVICE_DUPLICATE_SCHEDULE_PROFILE_SCHEMA,
    SERVICE_RESET_AUTOTUNE_SCHEMA,
    SERVICE_SAVE_SCHEDULE_PROFILE_SCHEMA,
    SERVICE_SET_MASTER_OPERATION_MODE_SCHEMA,
    SERVICE_SET_PID_SCHEMA,
    SERVICE_SET_PRESET_TEMPERATURE_SCHEMA,
    SERVICE_SET_SMART_RETURN_SCHEMA,
    _async_refresh_orchestrator,
    _async_register_services,
    _extract_entity_ids,
    _finite_float,
    _get_active_coordinators,
    async_register_services,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["climate", "switch", "number", "select", "time", "sensor", "binary_sensor", "button"]


def _migrate_config_data(
    data: Mapping[str, Any], options: Mapping[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], bool]:
    """Normalize legacy config entry schemas and populate new release defaults."""
    migrated = False
    new_data = dict(data)
    new_options = dict(options) if options else {}
    config = {**new_data, **new_options}
    zones = [dict(z) for z in list(config.get(CONF_ZONES, []))]

    # 1. Migrate old virtual thermostats to new zones (deduplicated by canonical slug)
    old_vts_data = new_data.pop("virtual_thermostats", None)
    old_vts_opts = new_options.pop("virtual_thermostats", None)
    if old_vts_data is not None or old_vts_opts is not None:
        migrated = True
    old_vts = []
    if isinstance(old_vts_data, list):
        old_vts.extend(old_vts_data)
    if isinstance(old_vts_opts, list):
        old_vts.extend(old_vts_opts)
    if old_vts:
        existing_zone_ids = {
            make_zone_entity_id(z.get(CONF_ZONE_NAME, ""))
            for z in zones
            if isinstance(z, Mapping) and z.get(CONF_ZONE_NAME)
        }
        for vt in old_vts:
            vt_name = vt.get("name", "Unknown VT")
            vt_cid = make_zone_entity_id(vt_name)
            if vt_cid in existing_zone_ids:
                continue
            existing_zone_ids.add(vt_cid)
            vt_zone = {
                "name": vt_name,
                "climate_entities": [],
                "switch_entities": [vt.get("heater_switch")] if vt.get("heater_switch") else [],
                "temp_sensor": vt.get("temperature_sensor"),
                "target_temperature": vt.get("target_temperature", 20.0),
                "trv_preset_sync": False,
                CONF_ZONE_ANTI_SEIZE: True,
            }
            zones.append(vt_zone)

    # 2. Migrate old zones and populate per-zone defaults
    for zone in zones:
        if "climate_entity" in zone:
            migrated = True
            climate = zone.pop("climate_entity")
            zone["climate_entities"] = [climate] if isinstance(climate, str) and climate else []
            zone["switch_entities"] = []
            zone["target_temperature"] = 20.0
        if CONF_ZONE_ANTI_SEIZE not in zone:
            zone[CONF_ZONE_ANTI_SEIZE] = True
            migrated = True
        if CONF_ZONE_EMITTER_TYPE not in zone:
            zone[CONF_ZONE_EMITTER_TYPE] = "fancoil" if zone.get("is_fancoil") else DEFAULT_ZONE_EMITTER_TYPE
            migrated = True

    # 3. Migrate top-level defaults for pre-OpenTherm / pre-Hybrid installations
    if CONF_BOILER_MODE not in new_data and CONF_BOILER_MODE not in new_options:
        new_data[CONF_BOILER_MODE] = MODE_RELAY
        migrated = True
    if CONF_ENABLE_GAS_HEATER not in new_data and CONF_ENABLE_GAS_HEATER not in new_options:
        new_data[CONF_ENABLE_GAS_HEATER] = True
        migrated = True
    if CONF_ENABLE_HEAT_PUMP not in new_data and CONF_ENABLE_HEAT_PUMP not in new_options:
        new_data[CONF_ENABLE_HEAT_PUMP] = False
        migrated = True

    if migrated:
        new_data[CONF_ZONES] = zones
        if CONF_ZONES in new_options:
            new_options[CONF_ZONES] = zones

    return new_data, new_options, migrated


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate old config entries to version 2."""
    version = getattr(config_entry, "version", 1)
    if isinstance(version, int) and version >= 2:
        return True
    _LOGGER.info("Migrating Multizone Thermostat config entry from version %s to 2", version)
    new_data, new_options, _ = _migrate_config_data(config_entry.data, config_entry.options or {})
    try:
        hass.config_entries.async_update_entry(
            config_entry, data=new_data, options=new_options, version=2
        )
    except TypeError:
        config_entry.version = 2
        hass.config_entries.async_update_entry(
            config_entry, data=new_data, options=new_options
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Multizone Thermostat from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    config = {**entry.data, **entry.options}
    enable_gas = config.get(CONF_ENABLE_GAS_HEATER, True)
    enable_hp = config.get(CONF_ENABLE_HEAT_PUMP, False)
    boiler_mode = config.get(CONF_BOILER_MODE, MODE_RELAY)
    boiler_switch = config.get(CONF_BOILER_SWITCH)
    opentherm_entity = config.get(CONF_OPENTHERM_ENTITY)
    hp_entity = config.get(CONF_HEAT_PUMP_ENTITY)
    zones = [dict(z) for z in list(config.get(CONF_ZONES, []))]

    # Validate primary entity exists
    if enable_gas and boiler_mode == MODE_RELAY and boiler_switch:
        boiler_state = hass.states.get(boiler_switch)
        if boiler_state is None:
            if getattr(hass, "is_running", True):
                _LOGGER.warning(
                    "Boiler switch '%s' not found. The integration will load but boiler "
                    "control may not work until the entity is available.",
                    boiler_switch,
                )
            else:
                _LOGGER.debug(
                    "Boiler switch '%s' not yet available during Home Assistant startup; "
                    "will recheck once Home Assistant starts.",
                    boiler_switch,
                )
                if hasattr(hass, "bus") and hasattr(hass.bus, "async_listen_once"):
                    async def _check_boiler_started(_event) -> None:
                        if hass.states.get(boiler_switch) is None:
                            _LOGGER.warning(
                                "Boiler switch '%s' not found. The integration will load but boiler "
                                "control may not work until the entity is available.",
                                boiler_switch,
                            )
                    unsub = hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _check_boiler_started)
                    if callable(unsub) and callable(getattr(entry, "async_on_unload", None)):
                        entry.async_on_unload(unsub)
    elif enable_gas and boiler_mode == MODE_OPENTHERM and opentherm_entity:
        ot_state = hass.states.get(opentherm_entity)
        if ot_state is None:
            if getattr(hass, "is_running", True):
                _LOGGER.warning(
                    "OpenTherm entity '%s' not found. The integration will load but modulating "
                    "control may not work until the entity is available.",
                    opentherm_entity,
                )
            else:
                _LOGGER.debug(
                    "OpenTherm entity '%s' not yet available during Home Assistant startup; "
                    "will recheck once Home Assistant starts.",
                    opentherm_entity,
                )
                if hasattr(hass, "bus") and hasattr(hass.bus, "async_listen_once"):
                    async def _check_ot_started(_event) -> None:
                        if hass.states.get(opentherm_entity) is None:
                            _LOGGER.warning(
                                "OpenTherm entity '%s' not found. The integration will load but modulating "
                                "control may not work until the entity is available.",
                                opentherm_entity,
                            )
                    unsub = hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _check_ot_started)
                    if callable(unsub) and callable(getattr(entry, "async_on_unload", None)):
                        entry.async_on_unload(unsub)
    if enable_hp and hp_entity:
        hp_state = hass.states.get(hp_entity)
        if hp_state is None:
            _LOGGER.debug("Heat pump entity '%s' not yet available during startup.", hp_entity)

    # Migrate old config format to new Hybrid Zones format
    new_data, new_options, migrated = _migrate_config_data(entry.data, entry.options or {})
    if migrated:
        _LOGGER.info("Migrating Multizone Thermostat config to new Hybrid Zones format.")
        if CONF_ZONES in new_options or new_options != dict(entry.options or {}):
            hass.config_entries.async_update_entry(entry, data=new_data, options=new_options)
        else:
            hass.config_entries.async_update_entry(entry, data=new_data)


    from homeassistant.helpers import device_registry as dr
    device_registry = dr.async_get(hass)
    master_device = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="Master Control",
        manufacturer="Custom Integration",
        model="Master Control",
    )

    # Create coordinator
    coordinator = MultizoneCoordinator(
        hass=hass,
        entry=entry,
    )
    coordinator.master_device_id = master_device.id

    # Load persistent data
    await coordinator.async_load_storage()

    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
    }

    # Set up platforms first so entities are registered before listeners/calendar fire
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Safely clean up legacy empty devices (_zones, _virtual_thermostats, _zone_modes)
    try:
        from homeassistant.helpers import entity_registry as er
        entity_registry = er.async_get(hass)
        legacy_suffixes = ["_zones", "_virtual_thermostats", "_zone_modes"]
        for suffix in legacy_suffixes:
            dev = async_get_device_by_identifier_compat(
                device_registry,
                (DOMAIN, f"{entry.entry_id}{suffix}"),
                entry.entry_id,
            )
            if dev is not None:
                entries = er.async_entries_for_device(entity_registry, dev.id)
                if not entries:
                    _LOGGER.info("Cleaning up legacy empty device: %s (%s)", dev.name, dev.id)
                    device_registry.async_remove_device(dev.id)
    except Exception as cleanup_err:
        _LOGGER.debug("Legacy device cleanup skipped: %s", cleanup_err)

    # Set up state listeners
    coordinator.async_setup_listeners()

    # Evaluate weekly schedule once after platforms restore state so scheduled preset/temps win
    sched_mgr = getattr(coordinator, "schedule_manager", None)
    if sched_mgr is not None and getattr(sched_mgr, "scheduler_enabled", False) is True:
        eval_fn = getattr(sched_mgr, "async_evaluate_schedule", None)
        if inspect.iscoroutinefunction(eval_fn):
            try:
                await eval_fn()
            except Exception as sched_err:
                _LOGGER.debug("Initial schedule evaluation skipped: %s", sched_err)

    # Proactively evaluate zone PID demands and aggregate immediately after setup
    # so Master Demand does not remain at 0% until the first manual change or periodic tick.
    orch = getattr(coordinator, "plant_orchestrator", None)
    if orch is not None:
        try:
            await _async_refresh_orchestrator(orch)
        except Exception as init_err:
            _LOGGER.debug("Initial boiler demand sync skipped: %s", init_err)

    # Register static path for Lovelace custom card once per HA instance
    import os
    www_path = hass.config.path("custom_components/multizone_thermostat/www")
    if not hass.data[DOMAIN].get("_static_path_registered") and await hass.async_add_executor_job(os.path.isdir, www_path):
        await hass.http.async_register_static_paths([
            StaticPathConfig(
                url_path="/multizone_thermostat_card",
                path=www_path,
                cache_headers=False,
            )
        ])
        hass.data[DOMAIN]["_static_path_registered"] = True

    # Register Lovelace custom card resource automatically
    try:
        if "lovelace" in hass.data:
            resources = hass.data["lovelace"].resources
            if hasattr(resources, "async_get_info") and hasattr(resources, "async_create_item"):
                await resources.async_get_info()
                
                from homeassistant.loader import async_get_integration
                integration = await async_get_integration(hass, DOMAIN)
                version = integration.version if integration else "unknown"
                
                js_path = os.path.join(www_path, "multizone-thermostat-card-v24.js")
                def _get_js_mtime(path: str) -> int:
                    return int(os.path.getmtime(path)) if os.path.exists(path) else 0
                mtime = await hass.async_add_executor_job(_get_js_mtime, js_path)
                base_url = "/multizone_thermostat_card/multizone-thermostat-card-v24.js"
                url = f"{base_url}?v={version}.{mtime}"
                
                existing_item = None
                for item in list(resources.async_items()):
                    item_url = item.get("url", "")
                    if "multizone-thermostat-card" in item_url:
                        if existing_item is None and item_url.startswith(base_url):
                            existing_item = item
                        else:
                            # Remove duplicate or legacy resources
                            if hasattr(resources, "async_delete_item"):
                                await resources.async_delete_item(item.get("id"))
                        
                if not existing_item:
                    await resources.async_create_item({
                        "res_type": "module",
                        "url": url,
                    })
                elif existing_item.get("url") != url:
                    await resources.async_update_item(existing_item.get("id"), {
                        "url": url,
                    })
    except Exception as err:
        _LOGGER.warning("Could not register or update Lovelace resource: %s", err)

    # Register update listener for options changes
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    # Register integration services
    await _async_register_services(hass)

    _LOGGER.info(
        "Multizone Thermostat loaded: mode=%s, entity=%s, zones=%d",
        boiler_mode,
        boiler_switch or opentherm_entity,
        len(zones),
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # Unload platforms
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator: MultizoneCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
        coordinator.async_teardown_listeners()
        try:
            circ_mgr = getattr(coordinator, "circulator_manager", None)
            if circ_mgr is not None and hasattr(circ_mgr, "async_emergency_stop_all"):
                await circ_mgr.async_emergency_stop_all("Unload")
        except Exception as err:
            _LOGGER.warning("Could not stop circulators on unload: %s", err)
        try:
            mixer_mgr = getattr(coordinator, "mixer_manager", None)
            if mixer_mgr is not None and hasattr(mixer_mgr, "async_emergency_close_all"):
                await mixer_mgr.async_emergency_close_all()
        except Exception as err:
            _LOGGER.warning("Could not close mixing valves on unload: %s", err)
        try:
            if hasattr(coordinator, "boiler_backend") and coordinator.boiler_backend:
                await coordinator.boiler_backend.async_emergency_off()
        except Exception as err:
            _LOGGER.warning("Could not turn off boiler on unload: %s", err)
        try:
            if hasattr(coordinator, "heat_pump_backend") and coordinator.heat_pump_backend:
                await coordinator.heat_pump_backend.async_emergency_off()
        except Exception as err:
            _LOGGER.warning("Could not turn off heat pump on unload: %s", err)
        try:
            await coordinator.async_save_storage()
        except Exception as err:
            _LOGGER.warning("Could not save storage on unload: %s", err)
        hass.data[DOMAIN].pop(entry.entry_id)
        _LOGGER.info("Multizone Thermostat unloaded.")

    return unload_ok


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update — config_flow already triggers reload via async_reload,
    but this listener acts as a safety net to ensure any direct option changes are applied."""
    _LOGGER.info("Options updated for Multizone Thermostat, reloading integration...")
    await hass.config_entries.async_reload(entry.entry_id)
