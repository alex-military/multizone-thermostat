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

CONF_ZONES = "zones"
CONF_ZONE_NAME = "name"
CONF_ZONE_CLIMATES = "climate_entities"
CONF_ZONE_SWITCHES = "switch_entities"
CONF_ZONE_INVERT_SWITCH = "invert_switch"
DEFAULT_ZONE_INVERT_SWITCH = False
CONF_ZONE_TEMP_SENSOR = "temp_sensor"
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
KEY_DEMAND_STRATEGY = "demand_strategy"
CONF_GLOBAL_CALENDAR = "global_calendar"

# Geofencing keys
CONF_GEOFENCING_ENABLED = "geofencing_enabled"
CONF_PRESENCE_SENSOR = "presence_sensor"

# Protection keys
CONF_MIN_CYCLE_ON = "min_cycle_on"
CONF_MIN_CYCLE_OFF = "min_cycle_off"
CONF_VALVE_DELAY = "valve_opening_delay"

# Anti-seize configuration constants
CONF_ANTI_SEIZE_ENABLED = "anti_seize_enabled"
CONF_ANTI_SEIZE_IDLE_DAYS = "anti_seize_idle_days"
CONF_ANTI_SEIZE_DURATION = "anti_seize_duration_mins"
CONF_ANTI_SEIZE_BOILER = "anti_seize_boiler_enable"

# Weather Compensation
CONF_WEATHER_SENSOR = "weather_sensor"
KEY_WEATHER_CURVE = "weather_curve"


# HVAC
HVAC_MODE_HEAT = "heat"
HVAC_MODE_OFF = "off"
HVAC_ACTION_HEATING = "heating"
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
    except Exception:
        pass
    return {"via_device": (DOMAIN, entry_id)}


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
