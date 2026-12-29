"""Schedule Profile Manager for Multizone Thermostat (Phase 6)."""
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
import inspect
import logging
from typing import Any

from homeassistant.components.climate.const import HVACMode
import homeassistant.util.dt as dt_util

from ..const import (
    CONF_ZONE_NAME,
    DEFAULT_BASELINE_PRESET,
    DEFAULT_PRESET_TEMPS,
    DEFAULT_COOLING_PRESET_TEMPS,
    DEFAULT_SCHEDULE_PROFILE,
    DEFAULT_SMART_START_HEATING_RATE,
    GLOBAL_PRESET_AWAY,
    GLOBAL_PRESET_SLEEP,
    KEY_ACTIVE_PROFILE,
    KEY_AUTO_NIGHT_MODE,
    KEY_FALLBACK_PROFILE,
    KEY_GEOFENCING_TOGGLE,
    KEY_MANUAL_OVERRIDES,
    KEY_PRE_NIGHT_PRESET,
    KEY_PROFILE_EXPIRES_AT,
    KEY_SCHEDULE_PROFILES,
    KEY_SCHEDULER_ENABLED,
    KEY_SMART_RETURN,
    MAX_SMART_START_HOURS,
    SCHEDULE_DAYS,
    ZONE_MODE_BYPASS,
    is_diagnostic_zone,
    make_zone_entity_id,
    resolve_zone_id_safe,
)
from .smart_return import SmartReturnPlanner
from .storage import ScheduleProfileStorage, default_profiles_dict
from .slot_engine import ScheduleSlotEngine

_LOGGER = logging.getLogger(__name__)


def _default_profiles_dict() -> dict[str, dict[str, Any]]:
    """Return default dictionary of base profiles."""
    return default_profiles_dict()


class ScheduleProfileManager:
    """Manages multi-profile weekly scheduling, smart start and smart return per zone."""

    def __init__(self, coordinator: Any) -> None:
        """Initialize the schedule profile manager."""
        self.coordinator = coordinator
        self._storage = ScheduleProfileStorage(coordinator)
        self.schedule_overrides: dict[str, float] = {}
        self.smart_start_info: dict[str, dict[str, Any]] = {}
        self._active_smart_starts: dict[str, dict[str, Any]] = {}
        self._scheduler_synced_preset: str | None = None
        self._slot_engine = ScheduleSlotEngine(
            resolve_preset_temp_fn=self._resolve_preset_temp,
            as_local_fn=self._as_local,
        )
        self._smart_return_planner = SmartReturnPlanner(
            coordinator,
            getattr(coordinator, "hass", None),
            as_local_fn=self._as_local,
            resolve_preset_temp_fn=self._resolve_preset_temp,
        )

    @property
    def hass(self):
        """Get Home Assistant instance from coordinator."""
        return self.coordinator.hass

    @property
    def storage(self) -> ScheduleProfileStorage:
        """Return the schedule storage engine."""
        return self._storage

    @property
    def scheduler_enabled(self) -> bool:
        """Return whether scheduler is enabled."""
        return self._storage.scheduler_enabled

    @scheduler_enabled.setter
    def scheduler_enabled(self, val: bool) -> None:
        self._storage.scheduler_enabled = val

    @property
    def active_profile(self) -> str:
        """Return currently active schedule profile."""
        return self._storage.active_profile

    @active_profile.setter
    def active_profile(self, val: str) -> None:
        self._storage.active_profile = val

    @property
    def profile_expires_at(self) -> str | None:
        """Return expiration timestamp of temporary profile."""
        return self._storage.profile_expires_at

    @profile_expires_at.setter
    def profile_expires_at(self, val: str | None) -> None:
        self._storage.profile_expires_at = val

    @property
    def fallback_profile(self) -> str:
        """Return fallback profile to revert to when temporary expires."""
        return self._storage.fallback_profile

    @fallback_profile.setter
    def fallback_profile(self, val: str) -> None:
        self._storage.fallback_profile = val

    @property
    def profiles(self) -> dict[str, dict[str, Any]]:
        """Return all schedule profiles dictionary."""
        return self._storage.profiles

    @profiles.setter
    def profiles(self, val: dict[str, dict[str, Any]]) -> None:
        self._storage.profiles = val

    @property
    def manual_overrides(self) -> dict[str, dict[str, Any]]:
        """Return active manual overrides per zone."""
        return self._storage.manual_overrides

    @manual_overrides.setter
    def manual_overrides(self, val: dict[str, dict[str, Any]]) -> None:
        self._storage.manual_overrides = val

    @property
    def smart_return(self) -> dict[str, Any] | None:
        """Return active smart return settings."""
        return self._storage.smart_return

    @smart_return.setter
    def smart_return(self, val: dict[str, Any] | None) -> None:
        self._storage.smart_return = val

    def clear_scheduler_synced_preset(self) -> None:
        """Clear tracking of the global preset last synced by the weekly scheduler."""
        self._scheduler_synced_preset = None

    def is_preset_scheduler_synced(self, preset: str) -> bool:
        """Return True if the given global preset was set by the weekly scheduler."""
        return self.scheduler_enabled is True and self._scheduler_synced_preset == preset

    def _as_local(self, dt: datetime | None) -> datetime:
        """Convert datetime to configured local timezone."""
        if dt is None:
            dt = dt_util.now()
        tz_name = getattr(getattr(self.hass, "config", None), "time_zone", None)
        if tz_name:
            import zoneinfo
            try:
                tz = zoneinfo.ZoneInfo(tz_name)
                if dt.tzinfo is None:
                    return dt.replace(tzinfo=tz)
                return dt.astimezone(tz)
            except Exception:
                if hasattr(dt_util, "get_time_zone"):
                    try:
                        tz = dt_util.get_time_zone(tz_name)
                        if tz is not None:
                            if dt.tzinfo is None:
                                return dt.replace(tzinfo=tz)
                            return dt.astimezone(tz)
                    except (ValueError, TypeError, KeyError, AttributeError):
                        pass

        try:
            return dt_util.as_local(dt)
        except Exception:
            return dt

    def load_from_storage(self) -> None:
        """Load schedule state from storage."""
        self._storage.load_from_storage()

    async def async_save_to_storage(self) -> None:
        """Persist schedule state into storage."""
        await self._storage.async_save_to_storage()

    async def async_set_scheduler_enabled(
        self, enabled: bool, now: datetime | None = None
    ) -> None:
        """Enable or disable the scheduler."""
        self.scheduler_enabled = bool(enabled)
        if not self.scheduler_enabled:
            self.schedule_overrides.clear()
            self.manual_overrides.clear()
            self.smart_start_info.clear()
            self._active_smart_starts.clear()
            self._scheduler_synced_preset = None
            await self.async_save_to_storage()
            self._notify_climates()
        else:
            await self.async_save_to_storage()
            await self.async_evaluate_schedule(now)
            self._notify_climates()

    async def async_save_profile(
        self, profile_id: str, profile_data: dict[str, Any], now: datetime | None = None
    ) -> None:
        """Save or update a schedule profile."""
        self._storage.save_profile(profile_id, profile_data)
        if profile_id == self.active_profile:
            self._active_smart_starts.clear()

        await self.async_save_to_storage()

        if profile_id == self.active_profile and self.scheduler_enabled:
            await self.async_evaluate_schedule(now)
        self._notify_climates()

    async def async_duplicate_profile(
        self, source_id: str, target_id: str, target_name: str | None = None
    ) -> None:
        """Deep duplicate an existing profile into a new profile ID."""
        self._storage.duplicate_profile(source_id, target_id, target_name)
        await self.async_save_to_storage()
        self._notify_climates()

    async def async_activate_profile(
        self,
        profile_id: str,
        expires_at: str | datetime | None = None,
        fallback_profile: str = DEFAULT_SCHEDULE_PROFILE,
        now: datetime | None = None,
    ) -> None:
        """Activate a profile with optional expiration time."""
        self._storage.activate_profile(profile_id, expires_at, fallback_profile)
        self._active_smart_starts.clear()
        await self.async_save_to_storage()
        if self.scheduler_enabled:
            await self.async_evaluate_schedule(now)
        self._notify_climates()

    def _record_diag(self, event_type: str, details: dict[str, Any] | None = None) -> None:
        """Record a diagnostic event on the coordinator if available."""
        try:
            self.coordinator.record_diagnostic_event(event_type, details)
        except AttributeError:
            pass

    def check_profile_expiry(self, now: datetime) -> bool:
        """Check if active profile has expired and revert to fallback if so."""
        expired, old_profile, fallback = self._storage.check_profile_expiry(now)
        if expired:
            self._active_smart_starts.clear()
            self._record_diag(
                "SCHEDULE_PROFILE_EXPIRED",
                {
                    "expired_profile": old_profile,
                    "fallback_profile": fallback,
                    "expired_at": now.isoformat(),
                },
            )
            return True
        return False

    def _get_zone_current_temp(self, climate_id: str) -> float | None:
        """Get current temperature for zone from climate entity or HA state."""
        return self._smart_return_planner.get_zone_current_temp(climate_id)

    def get_zone_heating_rate(self, climate_id: str) -> float:
        """Get zone heating rate from thermal model or default fallback."""
        return self._smart_return_planner.get_zone_heating_rate(climate_id)

    def _get_zone_heating_rate(self, climate_id: str) -> float:
        """Backward-compatible alias for get_zone_heating_rate."""
        return self.get_zone_heating_rate(climate_id)

    def get_zone_cooling_rate(self, climate_id: str) -> float:
        """Get zone cooling rate from thermal model or default fallback."""
        try:
            return self._smart_return_planner.get_zone_cooling_rate(climate_id)
        except AttributeError:
            return 0.5

    def _get_zone_cooling_rate(self, climate_id: str) -> float:
        """Backward-compatible alias for get_zone_cooling_rate."""
        return self.get_zone_cooling_rate(climate_id)

    def _parse_arrival_time(self, arrival_time: str | datetime, now: datetime) -> datetime:
        """Parse arrival time string or datetime relative to now."""
        return self._smart_return_planner.parse_arrival_time(arrival_time, now)

    def calculate_smart_return_plan(
        self,
        arrival_time: str | datetime,
        preset: str = "comfort",
        zones: list[str] | None = None,
        now: datetime | None = None,
        hvac_mode: str | None = None,
    ) -> dict[str, dict[str, Any]]:
        """Calculate the Thermal Radar plan with staggered preheating or precooling start times."""
        return self._smart_return_planner.calculate_plan(arrival_time, preset, zones, now, hvac_mode=hvac_mode)

    async def async_set_smart_return(
        self,
        arrival_time: str | datetime,
        preset: str = "comfort",
        zones: list[str] | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Schedule Smart Return and trigger immediate plan calculation and ignition."""
        now = self._as_local(now)
        arrival_dt = self._parse_arrival_time(arrival_time, now)
        norm_zones = (
            [
                resolve_zone_id_safe(
                    self.coordinator,
                    z if z.startswith("climate.") else make_zone_entity_id(z),
                )
                for z in zones
            ]
            if zones
            else None
        )

        self.smart_return = {
            "arrival_time": arrival_dt.isoformat(),
            "preset": preset,
            "zones": norm_zones,
            "created_at": now.isoformat(),
        }
        await self.async_save_to_storage()
        self._record_diag(
            "SMART_RETURN_SCHEDULED",
            {
                "arrival_time": arrival_dt.isoformat(),
                "preset": preset,
                "zones": norm_zones,
            },
        )
        await self.async_evaluate_schedule(now)
        self._notify_climates()
        return self.calculate_smart_return_plan(arrival_dt, preset, norm_zones, now)

    async def async_cancel_smart_return(self, now: datetime | None = None) -> None:
        """Cancel active Smart Return."""
        self.smart_return = None
        await self.async_save_to_storage()
        self._record_diag("SMART_RETURN_CANCELLED")
        await self.async_evaluate_schedule(now)
        self._notify_climates()

    def _parse_block_times(
        self, block: dict[str, Any], ref_date: datetime
    ) -> tuple[datetime, datetime]:
        """Convert block start/end strings to datetime objects relative to ref_date."""
        return self._slot_engine.parse_block_times(block, ref_date)

    def _resolve_preset_temp(
        self, preset: str, climate_id: str, hvac_mode: str | None = None
    ) -> float:
        """Resolve preset temperature for a zone and mode."""
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        master_mode = str(
            hvac_mode if hvac_mode is not None else getattr(self.coordinator, "master_hvac_mode", "heat")
        ).lower()
        zone_mgr = getattr(self.coordinator, "zone_manager", None)
        if zone_mgr is not None:
            try:
                try:
                    t = zone_mgr.get_preset_temperature(preset, climate_id, hvac_mode=master_mode)
                except TypeError:
                    t = zone_mgr.get_preset_temperature(preset, climate_id)
                if t is not None:
                    return float(t)
            except AttributeError:
                pass
        if master_mode == "cool":
            return float(DEFAULT_COOLING_PRESET_TEMPS.get(preset, 24.5))
        return float(DEFAULT_PRESET_TEMPS.get(preset, 20.0))

    def evaluate_zone_slot(self, climate_id: str, now: datetime) -> dict[str, Any]:
        """Evaluate active schedule profile for a specific zone at time now."""
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        profile = self.profiles.get(self.active_profile, {})
        return self._slot_engine.evaluate_zone_slot(profile, climate_id, now)

    def get_upcoming_blocks(
        self, climate_id: str, now: datetime, horizon_hours: int = 24
    ) -> list[dict[str, Any]]:
        """Return chronological list of upcoming scheduled blocks within horizon_hours."""
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        profile = self.profiles.get(self.active_profile, {})
        return self._slot_engine.get_upcoming_blocks(profile, climate_id, now, horizon_hours)

    def record_manual_override(
        self, climate_id: str, target_temp: float, now: datetime | None = None
    ) -> None:
        """Record manual override for zone lasting until current slot changes/expires."""
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        master_mode = str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower()
        if master_mode == "cool" and hasattr(self.coordinator, "can_zone_cool") and not self.coordinator.can_zone_cool(climate_id):
            return
        now = self._as_local(now)
        slot = self.evaluate_zone_slot(climate_id, now)
        until_dt = slot["until"]
        until_str = until_dt.isoformat() if isinstance(until_dt, datetime) else str(until_dt)
        self.manual_overrides[climate_id] = {
            "target_temp": float(target_temp),
            "slot_id": slot["slot_id"],
            "until": until_str,
            "created_at": now.isoformat(),
        }
        self.schedule_overrides[climate_id] = float(target_temp)

    def clear_manual_override(
        self, climate_id: str | None = None, now: datetime | None = None
    ):
        """Clear manual override and re-evaluate schedule immediately."""
        if climate_id is None:
            self.manual_overrides.clear()
        else:
            climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
            self.manual_overrides.pop(climate_id, None)
        coro = self.async_evaluate_schedule(now)
        if hasattr(self.hass, "async_create_task"):
            return self.hass.async_create_task(coro)
        return coro

    async def async_clear_manual_override(
        self, climate_id: str | None = None, now: datetime | None = None
    ) -> None:
        """Async version to clear manual override and re-evaluate schedule."""
        if climate_id is None:
            self.manual_overrides.clear()
        else:
            climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
            self.manual_overrides.pop(climate_id, None)
        await self.async_save_to_storage()
        await self.async_evaluate_schedule(now)
        self._notify_climates()

    async def _async_wake_master(self) -> None:
        """Wake up master heating switch if disabled."""
        coord = self.coordinator
        try:
            is_master_on = bool(coord.get_master_state())
        except AttributeError:
            is_master_on = bool(getattr(coord, "master_enabled", True))

        if not is_master_on:
            _LOGGER.info("Smart Return: turning ON master heating switch")
            try:
                coord.master_enabled = True
            except AttributeError:
                pass
            try:
                coord.set_master_state(True)
            except AttributeError:
                pass
            master_sw = getattr(coord, "_master_switch", None)
            if master_sw is not None:
                try:
                    master_sw.async_write_ha_state()
                except Exception as ex:
                    _LOGGER.debug("Could not write state for master switch: %s", ex)

    async def _async_wake_zone(self, climate_id: str, climate_ent: Any | None = None) -> None:
        """Wake up a zone to target HVACMode based on master_hvac_mode if currently off."""
        coord = self.coordinator
        master_mode = str(getattr(coord, "master_hvac_mode", "heat")).lower()
        target_mode = HVACMode.COOL if master_mode == "cool" else HVACMode.HEAT

        if climate_ent is None:
            climate_ent = getattr(coord, "_climate_entities", {}).get(climate_id)

        if climate_ent is not None:
            supported = getattr(climate_ent, "hvac_modes", None) or getattr(climate_ent, "_attr_hvac_modes", None)
            if supported and target_mode not in supported:
                if HVACMode.HEAT in supported:
                    target_mode = HVACMode.HEAT
                else:
                    non_off = [m for m in supported if m != HVACMode.OFF]
                    if non_off:
                        target_mode = non_off[0]

        _LOGGER.info("Smart Return: waking up zone %s to %s", climate_id, target_mode)
        if climate_ent is not None:
            try:
                climate_ent._hvac_mode = target_mode
            except AttributeError:
                pass
            set_mode_fn = getattr(climate_ent, "async_set_hvac_mode", None)
            if set_mode_fn is not None:
                try:
                    res = set_mode_fn(target_mode)
                    if inspect.isawaitable(res):
                        await res
                except Exception as ex:
                    _LOGGER.debug("Error calling async_set_hvac_mode on %s: %s", climate_id, ex)
            else:
                try:
                    climate_ent.async_write_ha_state()
                except (ValueError, TypeError, AttributeError, RuntimeError):
                    pass
        try:
            res = coord._async_set_hvac_mode(climate_id, target_mode)
            if inspect.isawaitable(res):
                await res
        except Exception as ex:
            _LOGGER.debug("Error calling coordinator._async_set_hvac_mode for %s: %s", climate_id, ex)

    async def async_evaluate_schedule(self, now: datetime | None = None) -> None:
        """Evaluate active schedule profile, smart start, and smart return across all zones."""
        now = self._as_local(now)

        profile_expired = self.check_profile_expiry(now)
        if profile_expired:
            await self.async_save_to_storage()

        # Check Smart Return completion
        smart_return_completed = False
        if self.smart_return is not None:
            arrival_raw = self.smart_return.get("arrival_time")
            arrival_dt = dt_util.parse_datetime(arrival_raw) if arrival_raw else None
            if arrival_dt is None and arrival_raw:
                try:
                    arrival_dt = datetime.fromisoformat(arrival_raw)
                except (ValueError, TypeError):
                    pass
            if arrival_dt is not None:
                check_now = now
                if arrival_dt.tzinfo is not None and check_now.tzinfo is None:
                    check_now = check_now.replace(tzinfo=arrival_dt.tzinfo)
                elif arrival_dt.tzinfo is None and check_now.tzinfo is not None:
                    arrival_dt = arrival_dt.replace(tzinfo=check_now.tzinfo)

                if check_now >= arrival_dt:
                    smart_return_completed = True
                    sr_preset = self.smart_return.get("preset", "comfort")
                    sr_zones = self.smart_return.get("zones")

                    # Wake up master if disabled
                    await self._async_wake_master()

                    # Ensure plan zones are in target HVACMode (skip non-cooling zones in cool mode)
                    master_mode = str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower()
                    all_zones_list = getattr(self.coordinator, "zones", [])
                    configured_cids = {
                        z.get("climate_id") or make_zone_entity_id(z.get(CONF_ZONE_NAME, ""))
                        for z in all_zones_list
                        if isinstance(z, dict) and not is_diagnostic_zone(z)
                    }
                    sr_zone_set = (
                        {
                            resolve_zone_id_safe(
                                self.coordinator,
                                z if z.startswith("climate.") else make_zone_entity_id(z),
                            )
                            for z in sr_zones
                            if isinstance(z, str) and z
                        } & configured_cids
                        if isinstance(sr_zones, (list, tuple, set))
                        else None
                    )
                    for z in all_zones_list:
                        if is_diagnostic_zone(z):
                            continue
                        cid = z.get("climate_id") or make_zone_entity_id(z.get(CONF_ZONE_NAME, ""))
                        if sr_zone_set is None or cid in sr_zone_set:
                            if master_mode == "cool" and hasattr(self.coordinator, "can_zone_cool") and not self.coordinator.can_zone_cool(cid):
                                continue
                            z_mode = None
                            if hasattr(self.coordinator, "get_zone_mode"):
                                z_mode = self.coordinator.get_zone_mode(cid)
                            elif hasattr(self.coordinator, "zone_manager") and hasattr(self.coordinator.zone_manager, "get_zone_mode"):
                                z_mode = self.coordinator.zone_manager.get_zone_mode(cid)
                            if z_mode != ZONE_MODE_BYPASS:
                                await self._async_wake_zone(cid)

                    if not self.scheduler_enabled:
                        zone_mgr = getattr(self.coordinator, "zone_manager", None)
                        if zone_mgr is not None:
                            if sr_zone_set is None:
                                await zone_mgr.async_set_global_preset(sr_preset)
                            else:
                                from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN, SERVICE_SET_TEMPERATURE
                                from homeassistant.const import ATTR_ENTITY_ID, ATTR_TEMPERATURE
                                from ..const import from_celsius

                                for cid in sorted(sr_zone_set):
                                    if master_mode == "cool" and hasattr(self.coordinator, "can_zone_cool") and not self.coordinator.can_zone_cool(cid):
                                        continue
                                    z_mode = None
                                    if hasattr(self.coordinator, "get_zone_mode"):
                                        z_mode = self.coordinator.get_zone_mode(cid)
                                    elif hasattr(zone_mgr, "get_zone_mode"):
                                        z_mode = zone_mgr.get_zone_mode(cid)
                                    if z_mode == ZONE_MODE_BYPASS:
                                        continue
                                    sr_target = self._resolve_preset_temp(sr_preset, cid, hvac_mode=master_mode)
                                    if sr_target is None:
                                        continue
                                    t_val = float(sr_target)
                                    climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(cid)
                                    apply_fn = getattr(climate_ent, "async_apply_internal_target", None) if climate_ent is not None else None
                                    if inspect.iscoroutinefunction(apply_fn):
                                        await apply_fn(t_val)
                                    else:
                                        if climate_ent is not None and hasattr(climate_ent, "_target_temperature"):
                                            climate_ent._target_temperature = t_val
                                        get_real = getattr(self.coordinator, "get_real_entity_id", None)
                                        resolved = get_real(cid) if callable(get_real) else None
                                        real_cid = resolved if isinstance(resolved, str) and resolved else cid
                                        if hasattr(self.hass, "services") and self.hass.services:
                                            await self.hass.services.async_call(
                                                CLIMATE_DOMAIN,
                                                SERVICE_SET_TEMPERATURE,
                                                {ATTR_ENTITY_ID: real_cid, ATTR_TEMPERATURE: round(from_celsius(t_val, self.hass), 1)},
                                                blocking=False,
                                            )
                    self.smart_return = None
                    await self.async_save_to_storage()
                    self._record_diag(
                        "SMART_RETURN_COMPLETED",
                        {"preset": sr_preset, "completed_at": now.isoformat()},
                    )

        if not self.scheduler_enabled and self.smart_return is None:
            if self.schedule_overrides or self.smart_start_info:
                self.schedule_overrides.clear()
                self.smart_start_info.clear()
                self._notify_climates()
            return

        old_overrides = dict(self.schedule_overrides)
        old_smart_start = dict(self.smart_start_info)
        prev_manual_overrides = copy.deepcopy(self.manual_overrides)
        self.smart_start_info.clear()

        # Check external priority presets before weekly slot evaluation
        zone_manager = getattr(self.coordinator, "zone_manager", None)
        cur_gp = getattr(zone_manager, "current_global_preset", None) if zone_manager else None
        if cur_gp != self._scheduler_synced_preset:
            self._scheduler_synced_preset = None
        routine_mgr = getattr(self.coordinator, "routine_manager", None)
        cal_mgr = getattr(self.coordinator, "calendar_manager", None)
        try:
            raw_geo = self.coordinator.get_persistent_data(KEY_GEOFENCING_TOGGLE, True)
            geo_enabled = raw_geo if isinstance(raw_geo, bool) else True
        except AttributeError:
            geo_enabled = True
        last_presence = getattr(routine_mgr, "_last_known_presence", None) if routine_mgr else None
        is_geofence_away = bool(
            geo_enabled
            and routine_mgr is not None
            and getattr(routine_mgr, "presence_sensor", None)
            and isinstance(last_presence, str)
            and routine_mgr._is_state_away(last_presence)
        )
        is_scheduler_synced_away = (
            cur_gp == GLOBAL_PRESET_AWAY
            and self._scheduler_synced_preset == GLOBAL_PRESET_AWAY
        )
        is_scheduler_synced_sleep = (
            cur_gp == GLOBAL_PRESET_SLEEP
            and self._scheduler_synced_preset == GLOBAL_PRESET_SLEEP
        )
        external_away = is_geofence_away or (
            cur_gp == GLOBAL_PRESET_AWAY and not is_scheduler_synced_away
        )
        auto_night_raw = (
            self.coordinator.get_persistent_data(KEY_AUTO_NIGHT_MODE, False)
            if hasattr(self.coordinator, "get_persistent_data")
            else False
        )
        external_sleep = (
            (cur_gp == GLOBAL_PRESET_SLEEP)
            and (auto_night_raw is True)
            and not is_scheduler_synced_sleep
        )
        cal_active_preset = getattr(cal_mgr, "active_global_preset", None) if cal_mgr is not None else None
        has_cal_preset = isinstance(cal_active_preset, str) and bool(cal_active_preset)
        external_preset_active = external_away or external_sleep or has_cal_preset

        # Calculate Smart Return plan if active
        sr_plan = {}
        if self.smart_return is not None:
            sr_arrival = self.smart_return["arrival_time"]
            sr_preset = self.smart_return.get("preset", "comfort")
            sr_zones = self.smart_return.get("zones")
            sr_plan = self.calculate_smart_return_plan(sr_arrival, sr_preset, sr_zones, now)

        zones = getattr(self.coordinator, "zones", [])
        scheduled_zone_presets: list[str] = []

        for zone in zones:
            if is_diagnostic_zone(zone):
                continue
            climate_id = zone.get("climate_id") or make_zone_entity_id(
                zone.get(CONF_ZONE_NAME, "")
            )

            # In cooling mode, apply hourly/schedule override only to zones that support cooling
            master_mode = str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower()
            if master_mode == "cool" and hasattr(self.coordinator, "can_zone_cool") and not self.coordinator.can_zone_cool(climate_id):
                self.schedule_overrides.pop(climate_id, None)
                self.manual_overrides.pop(climate_id, None)
                self.smart_start_info.pop(climate_id, None)
                self._active_smart_starts.pop(climate_id, None)
                continue

            # Check if climate entity is in HVACMode.OFF
            is_off = False
            climate_ent = getattr(self.coordinator, "_climate_entities", {}).get(climate_id)
            if climate_ent is not None:
                if (
                    getattr(climate_ent, "hvac_mode", None) == HVACMode.OFF
                    or getattr(climate_ent, "_hvac_mode", None) == HVACMode.OFF
                ):
                    is_off = True
            states = self.hass.states if self.hass else None
            if not is_off and states:
                st = states.get(climate_id)
                if st is not None and st.state in (HVACMode.OFF, "off"):
                    is_off = True

            # 1. Smart Return check for zone:
            # If Smart Return ignition time has arrived, Smart Return wakes up Master and turns the zone to HEAT
            if climate_id in sr_plan:
                item = sr_plan[climate_id]
                ign_raw = item.get("ignition_time")
                ign_dt = dt_util.parse_datetime(ign_raw) if ign_raw else None
                if ign_dt is None and ign_raw:
                    try:
                        ign_dt = datetime.fromisoformat(ign_raw)
                    except (ValueError, TypeError):
                        pass
                if ign_dt is not None:
                    check_now = now
                    if ign_dt.tzinfo is not None and check_now.tzinfo is None:
                        check_now = check_now.replace(tzinfo=ign_dt.tzinfo)
                    elif ign_dt.tzinfo is None and check_now.tzinfo is not None:
                        ign_dt = ign_dt.replace(tzinfo=check_now.tzinfo)

                    if check_now >= ign_dt:
                        try:
                            z_mode = self.coordinator.get_zone_mode(climate_id)
                        except AttributeError:
                            try:
                                z_mode = self.coordinator.zone_manager.get_zone_mode(climate_id)
                            except AttributeError:
                                z_mode = None

                        if z_mode != ZONE_MODE_BYPASS:
                            # Wake up master and zone if off
                            await self._async_wake_master()
                            if is_off:
                                await self._async_wake_zone(climate_id, climate_ent)
                                is_off = False

                            sr_target = float(item["target_temp"])
                            self.schedule_overrides[climate_id] = sr_target
                            self.smart_start_info[climate_id] = {
                                "target_temp": sr_target,
                                "preset": self.smart_return.get("preset", "comfort"),
                                "block_start": item["arrival_time"],
                                "preheat_start": item["ignition_time"],
                                "heating_rate": item["heating_rate"],
                                "source": "smart_return",
                            }
                            scheduled_zone_presets.append(
                                str(self.smart_return.get("preset", "comfort")).lower()
                            )
                            continue

            # 2. Explicit OFF check:
            # If zone is in HVACMode.OFF (and not currently firing a Smart Return ignition),
            # strictly preserve Explicit OFF - do not force turning on and drop overrides.
            if is_off:
                self.manual_overrides.pop(climate_id, None)
                self.schedule_overrides.pop(climate_id, None)
                self._active_smart_starts.pop(climate_id, None)
                continue

            # 3. Manual override check (only when scheduler is enabled)
            slot = self.evaluate_zone_slot(climate_id, now)
            valid_override = (
                self.storage.get_valid_manual_override(climate_id, slot["slot_id"], now)
                if self.scheduler_enabled
                else None
            )
            if valid_override is not None:
                self.schedule_overrides[climate_id] = valid_override
                self._active_smart_starts.pop(climate_id, None)
                continue

            # 4. Smart Return waiting check:
            # If zone is in sr_plan but ignition time has not arrived yet, and scheduler is disabled, do not apply overrides
            if climate_id in sr_plan:
                if not self.scheduler_enabled:
                    self.schedule_overrides.pop(climate_id, None)
                    continue

            # 5. Weekly scheduler baseline & Predictive Smart Start
            if self.scheduler_enabled:
                if external_preset_active:
                    self.schedule_overrides.pop(climate_id, None)
                    self._active_smart_starts.pop(climate_id, None)
                    continue
                self.schedule_overrides[climate_id] = float(slot["target_temp"])

                # Check predictive smart start for upcoming block
                upcoming = self.get_upcoming_blocks(climate_id, now, horizon_hours=12)
                future_blocks = [b for b in upcoming if b["start_dt"] > now]
                if future_blocks:
                    master_mode = str(getattr(self.coordinator, "master_hvac_mode", "heat")).lower()
                    is_cool = (master_mode == "cool")
                    active_ss = self._active_smart_starts.get(climate_id)
                    ss_info = self._smart_return_planner.evaluate_predictive_smart_start(
                        climate_id,
                        slot,
                        future_blocks,
                        active_ss,
                        now,
                        is_cool=is_cool,
                        get_current_temp_fn=self._get_zone_current_temp,
                        get_heating_rate_fn=self._get_zone_heating_rate,
                        get_cooling_rate_fn=self._get_zone_cooling_rate,
                    )
                    if ss_info:
                        self.schedule_overrides[climate_id] = float(ss_info["target_temp"])
                        self.smart_start_info[climate_id] = ss_info
                        self._active_smart_starts[climate_id] = ss_info
                    else:
                        self._active_smart_starts.pop(climate_id, None)
                else:
                    self._active_smart_starts.pop(climate_id, None)

                active_ss_final = self.smart_start_info.get(climate_id)
                zone_preset_name = (
                    str(active_ss_final.get("preset", slot.get("preset", "eco"))).lower()
                    if isinstance(active_ss_final, dict)
                    else str(slot.get("preset", "eco")).lower()
                )
                scheduled_zone_presets.append(zone_preset_name)

        if self.manual_overrides != prev_manual_overrides:
            await self.async_save_to_storage()

        preset_synced = False
        if (
            self.scheduler_enabled
            and scheduled_zone_presets
            and zone_manager is not None
            and not is_geofence_away
            and not external_preset_active
        ):
            counts: dict[str, int] = {}
            for p in scheduled_zone_presets:
                counts[p] = counts.get(p, 0) + 1
            priority = {"comfort": 0, "eco": 1, "sleep": 2, "away": 3}
            dominant_preset = min(
                counts.keys(),
                key=lambda p: (-counts[p], priority.get(p, 99)),
            )
            cur_gp_now = getattr(zone_manager, "current_global_preset", None)
            try:
                if cur_gp_now != dominant_preset and (
                    cur_gp_now != GLOBAL_PRESET_AWAY or is_scheduler_synced_away
                ):
                    zone_manager.set_global_preset(dominant_preset)
                    self._scheduler_synced_preset = dominant_preset
                    preset_synced = True
                elif cur_gp_now == dominant_preset:
                    self._scheduler_synced_preset = dominant_preset
            except AttributeError:
                pass

        target_changed = old_overrides != self.schedule_overrides
        smart_start_changed = old_smart_start != self.smart_start_info
        if target_changed or smart_start_changed or profile_expired or smart_return_completed or preset_synced:
            self._notify_climates()

    def get_effective_target(self, climate_id: str) -> float | None:
        """Return currently scheduled effective target temperature for zone, or None."""
        if not self.scheduler_enabled and self.smart_return is None:
            return None
        climate_id = resolve_zone_id_safe(self.coordinator, climate_id)
        return self.schedule_overrides.get(climate_id)

    def get_state_summary(self, now: datetime | None = None) -> dict[str, Any]:
        """Return complete summary for Lovelace UI."""
        if now is None:
            now = dt_util.now()
        sr_plan = {}
        if self.smart_return:
            sr_plan = self.calculate_smart_return_plan(
                self.smart_return["arrival_time"],
                self.smart_return.get("preset", "comfort"),
                self.smart_return.get("zones"),
                now,
            )

        preset_matrix = {}
        all_zones = getattr(self.coordinator, "zones", [])
        for p in ("comfort", "eco", "sleep", "away"):
            preset_matrix[p] = {}
            for z in all_zones:
                if z.get(CONF_ZONE_NAME):
                    cid = z.get("climate_id") or make_zone_entity_id(z.get(CONF_ZONE_NAME, ""))
                    preset_matrix[p][cid] = self._resolve_preset_temp(p, cid)

        return {
            "scheduler_enabled": self.scheduler_enabled,
            "active_profile": self.active_profile,
            "profile_expires_at": self.profile_expires_at,
            "fallback_profile": self.fallback_profile,
            "profiles": self.profiles,
            "manual_overrides": self.manual_overrides,
            "smart_start_info": self.smart_start_info,
            "smart_return": self.smart_return,
            "smart_return_plan": sr_plan,
            "preset_matrix": preset_matrix,
        }

    def _notify_climates(self, climate_ids: set[str] | list[str] | None = None) -> None:
        """Notify climate entities, switches and selects."""
        coord = self.coordinator
        cal_mgr = getattr(coord, "calendar_manager", None)
        if cal_mgr is not None:
            try:
                cal_mgr._notify_climates_and_sync_trvs(climate_ids)
            except AttributeError:
                cal_mgr = None
        if cal_mgr is None:
            callbacks = getattr(coord, "_climate_callbacks", {})
            target_ids = climate_ids if climate_ids is not None else list(callbacks.keys())
            for cid in target_ids:
                cb = callbacks.get(cid)
                if cb:
                    cb()

        for attr in ("_master_switch", "_scheduler_switch", "_profile_select", "_schedule_select"):
            ent = getattr(coord, attr, None)
            if ent is not None:
                try:
                    ent.async_write_ha_state()
                except AttributeError:
                    pass

        selects = getattr(coord, "_select_entities", {})
        if isinstance(selects, dict):
            for key in ("schedule_profile", "global_preset"):
                sel_ent = selects.get(key)
                if sel_ent is not None:
                    try:
                        sel_ent.async_write_ha_state()
                    except AttributeError:
                        pass
