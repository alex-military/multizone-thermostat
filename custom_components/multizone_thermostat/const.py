"""Constants for Multizone Thermostat integration."""
from __future__ import annotations
from collections.abc import Mapping
from typing import Any

try:
    from homeassistant.util import slugify
except ImportError:
    slugify = None  # type: ignore[assignment]

DOMAIN = "multizone_thermostat"

# Config keys
CONF_BOILER_MODE = "boiler_mode"
MODE_RELAY = "relay"
MODE_OPENTHERM = "opentherm"
MODE_CENTRAL = "central"
MODE_NONE = "none"
CONF_BOILER_SWITCH = "boiler_switch"
CONF_OPENTHERM_ENTITY = "opentherm_entity"
CONF_OPENTHERM_MIN_TEMP = "opentherm_min_temp"
CONF_OPENTHERM_MAX_TEMP = "opentherm_max_temp"
CONF_OPENTHERM_CH_SWITCH = "opentherm_ch_switch"
CONF_DHW_ACTIVE_SENSOR = "dhw_active_sensor"
CONF_OPENTHERM_FLOW_TEMP_SENSOR = "opentherm_flow_temp_sensor"
CONF_OPENTHERM_RETURN_TEMP_SENSOR = "opentherm_return_temp_sensor"
CONF_OPENTHERM_PRESSURE_SENSOR = "opentherm_pressure_sensor"
CONF_OPENTHERM_MODULATION_SENSOR = "opentherm_modulation_sensor"
CONF_OPENTHERM_FLAME_SENSOR = "opentherm_flame_sensor"
CONF_OPENTHERM_FAULT_SENSOR = "opentherm_fault_sensor"
CONF_HAS_MIXING_VALVE = "has_mixing_valve"
DEFAULT_HAS_MIXING_VALVE = False

# Emitter types
CONF_ZONE_EMITTER_TYPE = "emitter_type"
EMITTER_TYPE_RADIATOR = "radiator"
EMITTER_TYPE_UNDERFLOOR = "underfloor"
EMITTER_TYPE_FANCOIL = "fancoil"
EMITTER_TYPES = [
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    EMITTER_TYPE_FANCOIL,
]
DEFAULT_ZONE_EMITTER_TYPE = EMITTER_TYPE_RADIATOR

CONF_ZONES = "zones"
CONF_ZONE_NAME = "name"
CONF_ZONE_CLIMATES = "climate_entities"
CONF_ZONE_SWITCHES = "switch_entities"
CONF_ZONE_INVERT_SWITCH = "invert_switch"
DEFAULT_ZONE_INVERT_SWITCH = False
CONF_ZONE_TEMP_SENSOR = "temp_sensor"
CONF_ZONE_HUMIDITY_SENSOR = "humidity_sensor"
CONF_ZONE_TARGET_TEMP = "target_temperature"
CONF_ZONE_TEMP_STEP = "target_temp_step"
DEFAULT_ZONE_TEMP_STEP = 0.5
ZONE_TEMP_STEP_OPTIONS: tuple[float, ...] = (0.5, 0.1)


def normalize_zone_temp_step(value: Any) -> float:
    """Return a validated per-zone target temperature step (0.5 or 0.1)."""
    try:
        parsed = float(value)
    except (ValueError, TypeError):
        return DEFAULT_ZONE_TEMP_STEP
    if abs(parsed - 0.1) < 1e-6:
        return 0.1
    return DEFAULT_ZONE_TEMP_STEP
CONF_ZONE_TRV_SYNC = "trv_preset_sync"
CONF_ZONE_WINDOW_SENSOR = "window_sensor"
CONF_ZONE_ANTI_SEIZE = "anti_seize_zone_enable"
CONF_ZONE_CALIBRATIONS = "calibrations"
CONF_ZONE_TRV_CALIBRATION_MODE = "trv_calibration_mode"
TRV_CALIB_MODE_AUTO = "auto"
TRV_CALIB_MODE_OFFSET = "offset"
TRV_CALIB_MODE_EXTERNAL = "external_temperature"
TRV_CALIB_MODE_DISABLED = "disabled"
TRV_CALIB_MODES = (
    TRV_CALIB_MODE_AUTO,
    TRV_CALIB_MODE_OFFSET,
    TRV_CALIB_MODE_EXTERNAL,
    TRV_CALIB_MODE_DISABLED,
)
DEFAULT_TRV_CALIB_MODE = TRV_CALIB_MODE_AUTO
CONF_ZONE_TRV_SENSOR_SELECTS = "trv_sensor_selects"
DEFAULT_EXTERNAL_TEMP_HEARTBEAT_S = 1200.0  # 20 min anti-offline keep-alive
DEFAULT_EXTERNAL_TEMP_MIN_INTERVAL_S = 60.0  # 60 s min interval for small jitter
DEFAULT_OFFSET_MIN_INTERVAL_S = 180.0
DEFAULT_OFFSET_DEADBAND_C = 0.25
DEFAULT_OFFSET_SETTLE_S = 300.0
DEFAULT_OFFSET_MAX_UNRESPONSIVE = 2
CONF_ZONE_TRV_CONTROL_MODE = "trv_control_mode"
TRV_CONTROL_MODE_STANDARD = "standard"
TRV_CONTROL_MODE_DEMAND_DRIVEN = "demand_driven"
TRV_CONTROL_MODES = [TRV_CONTROL_MODE_STANDARD, TRV_CONTROL_MODE_DEMAND_DRIVEN]
DEFAULT_TRV_CONTROL_MODE = TRV_CONTROL_MODE_STANDARD
CONF_ZONE_TRV_OPEN_BOOST = "trv_open_boost"
DEFAULT_TRV_OPEN_BOOST = 1.5
CONF_ZONE_TRV_CLOSE_OFFSET = "trv_close_offset"
DEFAULT_TRV_CLOSE_OFFSET = 1.0
DEFAULT_TRV_DEMAND_OPEN_THRESHOLD = 5.0
DEFAULT_TRV_DEMAND_DEBOUNCE_S = 60.0
CONF_ZONE_VALVES = "valve_entities"
CONF_ZONE_INVERT_VALVE = "invert_valve"
DEFAULT_ZONE_INVERT_VALVE = False
CONF_VALVE_SCALE = "valve_scale"
VALVE_SCALE_PERCENT = "percent"
VALVE_SCALE_VOLT = "volt"
DEFAULT_VALVE_SCALE = VALVE_SCALE_PERCENT
CONF_ZONE_ALLOW_PASSIVE_HEAT = "allow_passive_heat"
CONF_ZONE_SENSOR_TIMEOUT = "sensor_timeout_min"
DEFAULT_SENSOR_TIMEOUT_MIN = 240
CONF_ZONE_WEIGHT = "weight"
DEFAULT_ZONE_WEIGHT = 1.0
CONF_ZONE_AUTHORITATIVE_SYNC = "authoritative_climate_sync"
DEFAULT_AUTHORITATIVE_SYNC = False
CONF_ZONE_ROLE = "zone_role"
ZONE_ROLE_HYDRONIC = "hydronic"
ZONE_ROLE_DIAGNOSTIC = "diagnostic_only"
ZONE_ROLE_INDEPENDENT = "independent"
ZONE_ROLES = [ZONE_ROLE_HYDRONIC, ZONE_ROLE_DIAGNOSTIC, ZONE_ROLE_INDEPENDENT]
DEFAULT_ZONE_ROLE = ZONE_ROLE_HYDRONIC
KEY_DEMAND_STRATEGY = "demand_strategy"
CONF_GLOBAL_CALENDAR = "global_calendar"

# Geofencing keys
CONF_GEOFENCING_ENABLED = "geofencing_enabled"
CONF_PRESENCE_SENSOR = "presence_sensor"

# Protection keys
CONF_MIN_CYCLE_ON = "min_cycle_on"
CONF_MIN_CYCLE_OFF = "min_cycle_off"
CONF_VALVE_DELAY = "valve_opening_delay"
KEY_MIN_CYCLE_ON = CONF_MIN_CYCLE_ON
KEY_MIN_CYCLE_OFF = CONF_MIN_CYCLE_OFF
KEY_VALVE_DELAY = CONF_VALVE_DELAY

# Anti-seize configuration constants
CONF_ANTI_SEIZE_ENABLED = "anti_seize_enabled"
CONF_ANTI_SEIZE_IDLE_DAYS = "anti_seize_idle_days"
CONF_ANTI_SEIZE_DURATION = "anti_seize_duration_mins"
CONF_ANTI_SEIZE_BOILER = "anti_seize_boiler_enable"

# Weather Compensation
CONF_WEATHER_SENSOR = "weather_sensor"
KEY_WEATHER_CURVE = "weather_curve"

# Phase 11 — Heating Plant & Multi-Generator Selection
CONF_ENABLE_GAS_HEATER = "enable_gas_heater"
CONF_ENABLE_HEAT_PUMP = "enable_heat_pump"

CONF_HEAT_PUMP_TYPE = "heat_pump_type"
HP_TYPE_CLIMATE = "climate"
HP_TYPE_SWITCH = "switch"
HP_TYPE_OPENTHERM = "opentherm"

CONF_HEAT_PUMP_ENTITY = "heat_pump_entity"
CONF_HEAT_PUMP_CH_SWITCH = "heat_pump_ch_switch"
CONF_HEAT_PUMP_MIN_TEMP = "heat_pump_min_temp"
CONF_HEAT_PUMP_MAX_TEMP = "heat_pump_max_temp"
CONF_HEAT_PUMP_COOL_MIN_TEMP = "hp_cool_min_temp"
CONF_HEAT_PUMP_COOL_MAX_TEMP = "hp_cool_max_temp"
DEFAULT_HP_COOL_MIN_TEMP = 7.0
DEFAULT_HP_COOL_MAX_TEMP = 18.0

# Phase 11 — Zone Split Climate Actuators
CONF_ZONE_SPLIT_CLIMATE = "split_climate_entity"
CONF_ZONE_SPLIT_ROLE = "split_role"
SPLIT_ROLE_HEATING_ONLY = "heating_only"
SPLIT_ROLE_COOLING_ONLY = "cooling_only"
SPLIT_ROLE_HEAT_COOL = "heat_cool"
DEFAULT_SPLIT_ROLE = SPLIT_ROLE_HEAT_COOL

CONF_ZONE_SPLIT_SOLAR_PRIORITY = "split_solar_priority"
DEFAULT_SPLIT_SOLAR_PRIORITY = True
CONF_ZONE_SPLIT_QUICK_BOOST = "split_quick_boost"
DEFAULT_SPLIT_QUICK_BOOST = False
CONF_ZONE_SPLIT_BOOST_DELTA = "split_boost_delta"
DEFAULT_SPLIT_BOOST_DELTA = 1.5
CONF_ZONE_SPLIT_SENSOR_INJECTION = "split_sensor_injection"
DEFAULT_SPLIT_SENSOR_INJECTION = True

# Phase 11 — Solar Self-Consumption & Energy Management
CONF_ENERGY_MANAGEMENT_ENABLED = "energy_management_enabled"
DEFAULT_ENERGY_MANAGEMENT_ENABLED = False
CONF_SOLAR_POWER_SENSOR = "solar_power_sensor"
CONF_GRID_EXPORT_SENSOR = "grid_export_sensor"
CONF_BATTERY_SOC_SENSOR = "battery_soc_sensor"
CONF_BATTERY_POWER_SENSOR = "battery_power_sensor"
CONF_EXTERNAL_SOLAR_OVERRIDE_ENTITY = "external_solar_override_entity"
CONF_SOLAR_EXPORT_THRESHOLD = "solar_export_threshold"
DEFAULT_SOLAR_EXPORT_THRESHOLD = 500.0
CONF_BATTERY_MIN_RESERVE_SOC = "battery_min_reserve_soc"
DEFAULT_BATTERY_MIN_RESERVE_SOC = 20.0
CONF_SOLAR_MIN_RUN_TIME = "solar_min_run_time"
DEFAULT_SOLAR_MIN_RUN_TIME = 10
CONF_SOLAR_OVERHEAT_OFFSET = "solar_overheat_offset"
DEFAULT_SOLAR_OVERHEAT_OFFSET = 0.0
CONF_SOLAR_FORECAST_SENSOR = "solar_forecast_sensor"
CONF_SOLAR_IRRADIANCE_SENSOR = "solar_irradiance_sensor"
CONF_BATTERY_MAX_DISCHARGE_TIME = "battery_max_discharge_time"
DEFAULT_BATTERY_MAX_DISCHARGE_TIME = 5
CONF_BATTERY_POWER_INVERTED = "battery_power_inverted"
DEFAULT_BATTERY_POWER_INVERTED = False
CONF_GRID_EXPORT_INVERTED = "grid_export_inverted"
DEFAULT_GRID_EXPORT_INVERTED = False

# Phase 11 — Runtime Master Keys & Priority
KEY_ALLOW_SPLIT_HEATING = "allow_split_heating"
KEY_ALLOW_SPLIT_COOLING = "allow_split_cooling"
KEY_HEAT_SOURCE_PRIORITY = "heat_source_priority"
SOURCE_PRIORITY_AUTO = "auto"
SOURCE_PRIORITY_HYBRID = "hybrid"  # Legacy alias normalized to SOURCE_PRIORITY_AUTO
SOURCE_PRIORITY_COMBINED = "combined"
SOURCE_PRIORITY_GAS_ONLY = "gas_only"
SOURCE_PRIORITY_ELECTRIC_ONLY = "electric_only"
SOURCE_PRIORITY_GAS = "gas_priority"
SOURCE_PRIORITY_ELECTRIC = "electric_priority"
HEAT_SOURCE_PRIORITIES = (
    SOURCE_PRIORITY_AUTO,
    SOURCE_PRIORITY_COMBINED,
    SOURCE_PRIORITY_GAS_ONLY,
    SOURCE_PRIORITY_ELECTRIC_ONLY,
    SOURCE_PRIORITY_GAS,
    SOURCE_PRIORITY_ELECTRIC,
)
DEFAULT_HEAT_SOURCE_PRIORITY = SOURCE_PRIORITY_AUTO

CONF_MASTER_HVAC_MODE = "master_hvac_mode"
CONF_MASTER_OPERATION_MODE = "master_operation_mode"
SEASON_MODE_WINTER = "winter"
SEASON_MODE_SUMMER = "summer"
CONF_HEAT_PUMP_COOLING = "heat_pump_cooling"
DEFAULT_HEAT_PUMP_COOLING = True
MASTER_OPERATION_MODES = ["heat", "cool"]
DEFAULT_MASTER_OPERATION_MODE = "heat"


# HVAC
HVAC_MODE_HEAT = "heat"
HVAC_MODE_COOL = "cool"
HVAC_MODE_OFF = "off"
HVAC_ACTION_HEATING = "heating"
HVAC_ACTION_COOLING = "cooling"
HVAC_ACTION_IDLE = "idle"

# Preset modes (for TRV sync)
PRESET_MANUAL = "manual"
PRESET_OFF = "off"

# Global Presets
GLOBAL_PRESET_MANUAL = "manual"
GLOBAL_PRESET_ECO = "eco"
GLOBAL_PRESET_COMFORT = "comfort"
GLOBAL_PRESET_SLEEP = "sleep"
GLOBAL_PRESET_AWAY = "away"

GLOBAL_PRESETS = [
    GLOBAL_PRESET_MANUAL,
    GLOBAL_PRESET_ECO,
    GLOBAL_PRESET_COMFORT,
    GLOBAL_PRESET_SLEEP,
    GLOBAL_PRESET_AWAY,
]

# Persistent State Keys (Geofencing)
KEY_NIGHT_TIME = "night_time"
KEY_MORNING_TIME = "morning_time"
KEY_PRE_NIGHT_PRESET = "pre_night_preset"

# Mode Selectors for Zones
ZONE_MODE_PRIMARY = "primary"
ZONE_MODE_SECONDARY = "secondary"
ZONE_MODE_BYPASS = "bypass"
ZONE_MODES = [ZONE_MODE_PRIMARY, ZONE_MODE_SECONDARY, ZONE_MODE_BYPASS]
KEY_AUTO_NIGHT_MODE = "auto_night_mode"
KEY_GEOFENCING_TOGGLE = "geofencing_toggle"
KEY_PRE_AWAY_PRESET = "pre_away_preset"

# Persistent State Keys (Anti-seize)
KEY_ANTI_SEIZE_ENABLED = "anti_seize_enabled"
KEY_ANTI_SEIZE_IDLE_DAYS = "anti_seize_idle_days"
KEY_ANTI_SEIZE_DURATION = "anti_seize_duration"

# Default values
DEFAULT_TRV_SYNC = False
DEFAULT_MIN_CYCLE_ON = 5
DEFAULT_MIN_CYCLE_OFF = 5
DEFAULT_VALVE_DELAY = 0

# Heat Pump dedicated cycle timings
KEY_HP_MIN_CYCLE_ON = "hp_min_cycle_on"
KEY_HP_MIN_CYCLE_OFF = "hp_min_cycle_off"
DEFAULT_HP_MIN_CYCLE_ON = 5
DEFAULT_HP_MIN_CYCLE_OFF = 5

# Virtual Thermostat keys
CONF_VIRTUAL_THERMOSTATS = "virtual_thermostats"
CONF_VT_TEMP_SENSOR = "temperature_sensor"
CONF_VT_HEATER_SWITCH = "heater_switch"
CONF_VT_NAME = "name"
CONF_VT_TARGET_TEMP = "target_temperature"
CONF_VT_TOLERANCE = "tolerance"
DEFAULT_VT_TARGET_TEMP = 20.0
DEFAULT_VT_TOLERANCE = 0.5

# Persistent State Keys (Anti-Frost)
KEY_ANTI_FROST_ENABLED = "anti_frost_enabled"
KEY_FROST_PROTECTION_TEMP = "frost_protection_temp"
DEFAULT_FROST_PROTECTION_TEMP = 12.0
KEY_FROST_FLOW_TEMP = "frost_flow_temp"
DEFAULT_FROST_FLOW_TEMP = 40.0
DEFAULT_ANTI_FROST_ENABLED = True

# Persistent State Keys (Physical Sync Switch per Zone)
KEY_PHYSICAL_SYNC_PREFIX = "physical_sync_"

# Persistent State Keys (Passive Heat Switch per Zone)
KEY_PASSIVE_HEAT_PREFIX = "passive_heat_"

# Scheduler Multi-Profile (Phase 6)
KEY_SCHEDULER_ENABLED = "scheduler_enabled"
KEY_ACTIVE_PROFILE = "active_schedule_profile"
KEY_PROFILE_EXPIRES_AT = "schedule_profile_expires_at"
KEY_FALLBACK_PROFILE = "schedule_fallback_profile"
KEY_SCHEDULE_PROFILES = "schedule_profiles"
KEY_MANUAL_OVERRIDES = "schedule_manual_overrides"
DEFAULT_BASELINE_PRESET = "eco"
DEFAULT_SCHEDULE_PROFILE = "standard"
SCHEDULE_DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DEFAULT_PRESET_TEMPS = {"comfort": 20.5, "eco": 18.0, "sleep": 17.5, "away": 16.0}
DEFAULT_COOLING_PRESET_TEMPS = {"comfort": 24.5, "eco": 26.5, "sleep": 25.5, "away": 28.0}
KEY_SMART_RETURN = "smart_return_state"
DEFAULT_SMART_START_HEATING_RATE = 1.5
MAX_SMART_START_HOURS = 6.0


def make_zone_entity_id(name: str) -> str:
    """Generate a predictable entity_id for a zone master thermostat."""
    safe = ""
    if slugify is not None:
        try:
            safe = slugify(name or "")
        except Exception:
            safe = ""
    if not safe:
        # Fallback if slugify fails, is unavailable, or returns empty string
        raw = (name or "").lower().replace(" ", "_").replace("-", "_")
        safe = "".join(c for c in raw if (c.isalnum() and c.isascii()) or c == "_").strip("_")
        if not safe:
            safe = "zone"
    return f"climate.{DOMAIN}_{safe}"


def make_via_device_kwargs(entry_id: str, master_device_id: str | None = None) -> dict[str, Any]:
    """Return backward- and forward-compatible DeviceInfo via_device kwargs."""
    try:
        from homeassistant.helpers.device_registry import DeviceInfo as HADeviceInfo
        if hasattr(HADeviceInfo, "__annotations__") and "via_device_id" in HADeviceInfo.__annotations__ and master_device_id:
            return {"via_device_id": master_device_id}
    except (ImportError, AttributeError):
        pass
    return {"via_device": (DOMAIN, entry_id)}


def make_zone_device_info(entry_id: str, zone_name: str, master_device_id: str | None = None) -> Any:
    """Return DeviceInfo for a specific heating/cooling zone."""
    from homeassistant.helpers.entity import DeviceInfo
    safe_slug = ""
    if slugify is not None:
        try:
            safe_slug = slugify(zone_name or "")
        except Exception:
            safe_slug = ""
    if not safe_slug:
        raw = (zone_name or "").lower().replace(" ", "_").replace("-", "_")
        safe_slug = "".join(c for c in raw if (c.isalnum() and c.isascii()) or c == "_").strip("_")
        if not safe_slug:
            safe_slug = "zone"
    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_zone_{safe_slug}")},
        name=f"Zona {zone_name}",
        manufacturer="Multizone Thermostat",
        model="Zone Controller",
        **make_via_device_kwargs(entry_id, master_device_id),
    )


def make_hydraulic_slug(name: str) -> str:
    """Return a stable slug for external circulator or mixing valve identifiers."""
    safe_slug = ""
    if slugify is not None:
        try:
            safe_slug = slugify(name or "")
        except Exception:
            safe_slug = ""
    if not safe_slug:
        raw = (name or "").lower().replace(" ", "_").replace("-", "_")
        safe_slug = "".join(c for c in raw if (c.isalnum() and c.isascii()) or c == "_").strip("_")
        if not safe_slug:
            safe_slug = "hydraulic"
    return safe_slug


def make_circulator_device_info(
    entry_id: str,
    circulator_name: str,
    circulator_id: str,
    master_device_id: str | None = None,
) -> Any:
    """Return DeviceInfo for an external circulator / booster pump."""
    from homeassistant.helpers.entity import DeviceInfo

    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_circulator_{make_hydraulic_slug(circulator_id)}")},
        name=f"Circulator {circulator_name}",
        manufacturer="Multizone Thermostat",
        model="External Circulator",
        **make_via_device_kwargs(entry_id, master_device_id),
    )


def make_mixer_device_info(
    entry_id: str,
    mixer_name: str,
    mixer_id: str,
    master_device_id: str | None = None,
) -> Any:
    """Return DeviceInfo for a mixing valve circuit."""
    from homeassistant.helpers.entity import DeviceInfo

    return DeviceInfo(
        identifiers={(DOMAIN, f"{entry_id}_mixer_{make_hydraulic_slug(mixer_id)}")},
        name=f"Mixing Valve {mixer_name}",
        manufacturer="Multizone Thermostat",
        model="Mixing Valve Circuit",
        **make_via_device_kwargs(entry_id, master_device_id),
    )


def to_celsius(value: float, unit: str | None = None, hass: Any = None) -> float:
    """Convert a temperature reading to Celsius when its unit (or HA unit system) is Fahrenheit or Kelvin."""
    raw_unit = unit
    if not raw_unit and hass is not None:
        cfg = getattr(hass, "config", None)
        units = getattr(cfg, "units", None) if cfg is not None else None
        raw_unit = getattr(units, "temperature_unit", None) if units is not None else None

    if raw_unit is not None:
        u = str(raw_unit).strip().lower()
        if u in ("°f", "f", "fahrenheit"):
            return (value - 32.0) * 5.0 / 9.0
        if u in ("k", "kelvin"):
            return value - 273.15
    return value


def from_celsius(value: float, hass: Any = None, unit: str | None = None) -> float:
    """Convert an internal Celsius temperature to the target unit (or HA system unit)."""
    raw_unit = unit
    if not raw_unit and hass is not None:
        cfg = getattr(hass, "config", None)
        units = getattr(cfg, "units", None) if cfg is not None else None
        raw_unit = getattr(units, "temperature_unit", None) if units is not None else None

    if raw_unit is not None:
        u = str(raw_unit).strip().lower()
        if u in ("°f", "f", "fahrenheit"):
            return value * 9.0 / 5.0 + 32.0
        if u in ("k", "kelvin"):
            return value + 273.15
    return value


def get_state_temp_unit(state: Any) -> str | None:
    """Extract temperature unit attribute from a Home Assistant State object safely."""
    attrs = getattr(state, "attributes", None)
    if isinstance(attrs, Mapping):
        unit = attrs.get("temperature_unit") or attrs.get("unit_of_measurement")
        return str(unit) if unit is not None else None
    return None


def resolve_zone_id_safe(coordinator: Any, climate_id: str) -> str:
    """Resolve an aliased or localized entity_id to canonical zone id safely (MagicMock-safe)."""
    if not isinstance(climate_id, str) or coordinator is None:
        return climate_id
    resolve_fn = getattr(coordinator, "resolve_zone_id", None)
    if callable(resolve_fn):
        resolved = resolve_fn(climate_id)
        if isinstance(resolved, str) and resolved:
            return resolved
    return climate_id


def get_zone_role(zone: Any) -> str:
    """Return normalized zone role ('hydronic', 'diagnostic_only', or 'independent')."""
    if isinstance(zone, Mapping):
        raw = zone.get(CONF_ZONE_ROLE)
        if isinstance(raw, str) and raw in ZONE_ROLES:
            return raw
    return DEFAULT_ZONE_ROLE


def is_diagnostic_zone(zone: Any) -> bool:
    """Return True if the zone is diagnostic-only (temperature sensor only, no climate/boiler)."""
    return get_zone_role(zone) == ZONE_ROLE_DIAGNOSTIC


def is_independent_zone(zone: Any) -> bool:
    """Return True if the zone is an independent standalone actuator excluded from central boiler."""
    return get_zone_role(zone) == ZONE_ROLE_INDEPENDENT


def zone_calls_central_plant(zone: Any) -> bool:
    """Return True if the zone participates in central boiler / heat pump demand routing."""
    return get_zone_role(zone) == ZONE_ROLE_HYDRONIC


_MISSING = object()


def _get_climate_native_or_legacy_temp(
    entity: Any, native_attr: str, legacy_attr: str, default: Any = None
) -> Any:
    """Read native_* temperature property first (HA 2026.12+) without triggering deprecated fallback."""
    if entity is None:
        return default
    try:
        val = getattr(entity, native_attr, _MISSING)
    except AttributeError:
        val = _MISSING
    if val is not _MISSING and (
        val is None or (isinstance(val, (int, float)) and not isinstance(val, bool))
    ):
        return val
    try:
        fallback = getattr(entity, legacy_attr, _MISSING)
    except AttributeError:
        fallback = _MISSING
    if fallback is _MISSING:
        return default
    if fallback is None or (
        isinstance(fallback, (int, float)) and not isinstance(fallback, bool)
    ):
        return fallback
    return default


def get_climate_current_temperature(entity: Any, default: Any = None) -> Any:
    """Return climate entity current temperature preferring native_current_temperature."""
    return _get_climate_native_or_legacy_temp(
        entity, "native_current_temperature", "current_temperature", default
    )


def get_climate_target_temperature(entity: Any, default: Any = None) -> Any:
    """Return climate entity target temperature preferring native_target_temperature."""
    return _get_climate_native_or_legacy_temp(
        entity, "native_target_temperature", "target_temperature", default
    )


def async_get_device_by_identifier_compat(
    device_registry: Any,
    identifier: tuple[str, str],
    config_entry_id: str | None = None,
) -> Any:
    """Look up a device by identifier using HA 2027.8+ API with legacy fallback."""
    if device_registry is None:
        return None
    get_by_id = getattr(device_registry, "async_get_device_by_identifier", None)
    if callable(get_by_id) and isinstance(config_entry_id, str) and config_entry_id:
        is_auto_mock = (
            type(device_registry).__name__ in ("MagicMock", "Mock", "NonCallableMagicMock")
            and "async_get_device_by_identifier" not in getattr(device_registry, "__dict__", {})
        )
        if not is_auto_mock:
            return get_by_id(identifier, config_entry_id)
    get_legacy = getattr(device_registry, "async_get_device", None)
    if callable(get_legacy):
        return get_legacy(identifiers={identifier})
    return None


# Phase 12 — External Circulators, Mixing Valves & Dew-Point Watchdog
CONF_CIRCULATORS = "circulators"
CONF_MIXING_VALVES = "mixing_valves"
CONF_DEHUMIDIFIER_ENTITY = "dehumidifier_entity"
CONF_CONDENSATION_SENSOR = "condensation_sensor"
CONF_DEHUMIDIFIER_RH_ON = "dehumidifier_rh_on"
DEFAULT_DEHUMIDIFIER_RH_ON = 60.0
CONF_DEHUMIDIFIER_RH_OFF = "dehumidifier_rh_off"
DEFAULT_DEHUMIDIFIER_RH_OFF = 54.0
CONF_DEHUMIDIFIER_MIN_RUN_S = "dehumidifier_min_run_s"
DEFAULT_DEHUMIDIFIER_MIN_RUN_S = 720.0

# Zone assignment keys (Phase 12)
CONF_ZONE_CIRCULATOR_ID = "circulator_id"
CONF_ZONE_MIXING_VALVE_ID = "mixing_valve_id"

# Circulator keys & defaults (Phase 12)
CONF_CIRCULATOR_ID = "id"
CONF_CIRCULATOR_NAME = "name"
CONF_CIRCULATOR_TYPE = "type"
CIRCULATOR_TYPE_ON_OFF = "on_off"
CIRCULATOR_TYPE_VARIABLE = "variable"
CIRCULATOR_TYPES = (CIRCULATOR_TYPE_ON_OFF, CIRCULATOR_TYPE_VARIABLE)
CONF_CIRCULATOR_ENTITY = "entity_id"
CONF_CIRCULATOR_VALVE_DELAY = "valve_delay_s"
DEFAULT_CIRCULATOR_VALVE_DELAY = 0
CONF_CIRCULATOR_OVERRUN = "overrun_s"
DEFAULT_CIRCULATOR_OVERRUN_S = 180
CONF_CIRCULATOR_PROFILE = "pump_profile"
DEFAULT_CIRCULATOR_PROFILE = "linear_0_10v"
CONF_CIRCULATOR_OUTPUT_SCALE = "output_scale"
DEFAULT_CIRCULATOR_OUTPUT_SCALE = VALVE_SCALE_PERCENT
CONF_CIRCULATOR_MIN_SPEED = "min_speed_pct"
DEFAULT_CIRCULATOR_MIN_SPEED = 25.0
CONF_CIRCULATOR_SUPPLY_SENSOR = "supply_temp_sensor"
CONF_CIRCULATOR_RETURN_SENSOR = "return_temp_sensor"
CONF_CIRCULATOR_TARGET_DELTA_T = "target_delta_t"
DEFAULT_CIRCULATOR_TARGET_DELTA_T = 5.0
CONF_CIRCULATOR_CUSTOM_OFF_DUTY = "custom_off_duty"
CONF_CIRCULATOR_CUSTOM_MIN_DUTY = "custom_min_duty"
CONF_CIRCULATOR_CUSTOM_MAX_DUTY = "custom_max_duty"
CONF_CIRCULATOR_ALLOW_COOLING = "allow_cooling"
DEFAULT_CIRCULATOR_ALLOW_COOLING = True
CONF_CIRCULATOR_ANTI_SEIZE = "anti_seize_enable"
DEFAULT_CIRCULATOR_ANTI_SEIZE = True

# Mixing valve keys & safety defaults (Phase 12)
CONF_MIXER_ID = "id"
CONF_MIXER_NAME = "name"
CONF_MIXER_TYPE = "type"
MIXER_TYPE_MECHANICAL = "mechanical"
MIXER_TYPE_LOCAL_CONTROLLER = "local_controller"
MIXER_TYPE_DIRECT_0_10V = "direct_0_10v"
MIXER_TYPES = (
    MIXER_TYPE_MECHANICAL,
    MIXER_TYPE_LOCAL_CONTROLLER,
    MIXER_TYPE_DIRECT_0_10V,
)
CONF_MIXER_SETPOINT_ENTITY = "setpoint_entity"
CONF_MIXER_VALVE_ENTITY = "valve_entity"
CONF_MIXER_SUPPLY_SENSOR = "supply_temp_sensor"
CONF_MIXER_RETURN_SENSOR = "return_temp_sensor"
CONF_MIXER_MAX_FLOW_TEMP = "max_flow_temp"
DEFAULT_MIXER_UFH_MAX_FLOW_C = 40.0
DEFAULT_MIXER_UFH_WARN_MAX_FLOW_C = 45.0
CONF_MIXER_MIN_FLOW_TEMP = "min_flow_temp"
DEFAULT_MIXER_MIN_FLOW_C = 25.0
CONF_MIXER_PRIMARY_OFFSET = "primary_offset_c"
DEFAULT_MIXER_PRIMARY_OFFSET_C = 5.0
CONF_MIXER_EMITTER_TYPE = "emitter_type"
CONF_MIXER_WEATHER_CURVE = "weather_curve"
CONF_MIXER_SOFT_START_RATE = "soft_start_rate_c_per_15m"
DEFAULT_MIXER_SOFT_START_RATE_C = 4.0
CONF_MIXER_EMERGENCY_OFFSET = "emergency_trip_offset_c"
DEFAULT_MIXER_PRE_ALARM_OFFSET_C = 2.0
DEFAULT_MIXER_EMERGENCY_OFFSET_C = 4.0
CONF_MIXER_UFH_ABS_TRIP_TEMP = "ufh_abs_trip_temp"
DEFAULT_MIXER_UFH_ABS_TRIP_C = 48.0
CONF_MIXER_EMERGENCY_HOLD_S = "emergency_trip_hold_s"
DEFAULT_MIXER_EMERGENCY_HOLD_S = 30.0
DEFAULT_MIXER_REARM_OFFSET_C = 3.0
DEFAULT_MIXER_MAX_TRIPS_PER_HOUR = 3
DEFAULT_MIXER_SENSOR_STALE_S = 300.0
DEFAULT_MIXER_FROZEN_CHECK_S = 720.0
DEFAULT_MIXER_FROZEN_MIN_DELTA_C = 0.1
DEFAULT_MIXER_KEEPALIVE_S = 45.0
CONF_MIXER_HARDWARE_SAFETY_ACK = "hardware_safety_ack"
CONF_MIXER_DEHUMIDIFIER_ENTITY = "dehumidifier_entity"
CONF_MIXER_CONDENSATION_SENSOR = "condensation_sensor"

# Phase 12.2 — Direct 0-10V / 0-100% Mixing Valve (Secondary PI & Anti-Inversion)
CONF_MIXER_INVERT_OUTPUT = "invert_output"
DEFAULT_MIXER_INVERT_OUTPUT = False
CONF_MIXER_VALVE_SCALE = "valve_scale"
DEFAULT_MIXER_VALVE_SCALE = VALVE_SCALE_PERCENT
CONF_MIXER_PI_KP = "pi_kp"
DEFAULT_MIXER_PI_KP = 4.0
CONF_MIXER_PI_KI = "pi_ki"
DEFAULT_MIXER_PI_KI = 0.02
DEFAULT_MIXER_DEADBAND_C = 0.5
DEFAULT_MIXER_MIN_CHANGE_PCT = 2.0
DEFAULT_MIXER_MAX_STEP_PCT = 8.0
DEFAULT_MIXER_INVERSION_RISE_C = 1.5
DEFAULT_MIXER_INVERSION_WINDOW_S = 180.0
