"""Typed configuration for Multizone Thermostat heating plant."""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from typing import Any

from .const import (
    CONF_ZONE_NAME,
    CONF_ZONE_CLIMATES,
    CONF_ZONE_SWITCHES,
    CONF_ZONE_VALVES,
    CONF_ZONE_TEMP_SENSOR,
    CONF_ZONE_HUMIDITY_SENSOR,
    CONF_ZONE_WINDOW_SENSOR,
    CONF_ZONE_EMITTER_TYPE,
    CONF_ZONE_SPLIT_CLIMATE,
    CONF_ZONE_SPLIT_ROLE,
    CONF_ZONE_ROLE,
    DEFAULT_ZONE_ROLE,
    get_zone_role,
    EMITTER_TYPE_RADIATOR,
    EMITTER_TYPE_UNDERFLOOR,
    EMITTER_TYPE_FANCOIL,
    SPLIT_ROLE_COOLING_ONLY,
    DEFAULT_SPLIT_ROLE,
    make_zone_entity_id,
    CONF_BOILER_MODE,
    CONF_BOILER_SWITCH,
    CONF_OPENTHERM_ENTITY,
    CONF_OPENTHERM_MIN_TEMP,
    CONF_OPENTHERM_MAX_TEMP,
    CONF_OPENTHERM_CH_SWITCH,
    CONF_DHW_ACTIVE_SENSOR,
    CONF_OPENTHERM_FLOW_TEMP_SENSOR,
    CONF_OPENTHERM_RETURN_TEMP_SENSOR,
    CONF_OPENTHERM_PRESSURE_SENSOR,
    CONF_OPENTHERM_MODULATION_SENSOR,
    CONF_OPENTHERM_FLAME_SENSOR,
    CONF_OPENTHERM_FAULT_SENSOR,
    CONF_HAS_MIXING_VALVE,
    DEFAULT_HAS_MIXING_VALVE,
    CONF_ZONES,
    CONF_PRESENCE_SENSOR,
    CONF_WEATHER_SENSOR,
    CONF_GLOBAL_CALENDAR,
    CONF_ENABLE_GAS_HEATER,
    CONF_ENABLE_HEAT_PUMP,
    CONF_HEAT_PUMP_TYPE,
    HP_TYPE_CLIMATE,
    CONF_HEAT_PUMP_ENTITY,
    CONF_HEAT_PUMP_MIN_TEMP,
    CONF_HEAT_PUMP_MAX_TEMP,
    CONF_HEAT_PUMP_CH_SWITCH,
    CONF_HEAT_PUMP_COOLING,
    DEFAULT_HEAT_PUMP_COOLING,
    DEFAULT_HP_COOL_MIN_TEMP,
    DEFAULT_HP_COOL_MAX_TEMP,
    CONF_ENERGY_MANAGEMENT_ENABLED,
    CONF_SOLAR_POWER_SENSOR,
    CONF_GRID_EXPORT_SENSOR,
    CONF_BATTERY_SOC_SENSOR,
    CONF_EXTERNAL_SOLAR_OVERRIDE_ENTITY,
    CONF_SOLAR_EXPORT_THRESHOLD,
    DEFAULT_SOLAR_EXPORT_THRESHOLD,
    CONF_BATTERY_MIN_RESERVE_SOC,
    DEFAULT_BATTERY_MIN_RESERVE_SOC,
    CONF_MIN_CYCLE_ON,
    DEFAULT_MIN_CYCLE_ON,
    CONF_MIN_CYCLE_OFF,
    DEFAULT_MIN_CYCLE_OFF,
    CONF_VALVE_DELAY,
    DEFAULT_VALVE_DELAY,
    MODE_RELAY,
    DEFAULT_MASTER_OPERATION_MODE,
    CONF_CIRCULATORS,
    CONF_MIXING_VALVES,
    CONF_DEHUMIDIFIER_ENTITY,
    CONF_CONDENSATION_SENSOR,
    CONF_DEHUMIDIFIER_RH_ON,
    DEFAULT_DEHUMIDIFIER_RH_ON,
    CONF_DEHUMIDIFIER_RH_OFF,
    DEFAULT_DEHUMIDIFIER_RH_OFF,
    CONF_DEHUMIDIFIER_MIN_RUN_S,
    DEFAULT_DEHUMIDIFIER_MIN_RUN_S,
    CONF_ZONE_CIRCULATOR_ID,
    CONF_ZONE_MIXING_VALVE_ID,
)


def _float_or(val: Any, default: float) -> float:
    """Convert configuration numeric field safely, treating None or empty string as default."""
    if val is None or val == "" or isinstance(val, bool):
        return float(default)
    try:
        return float(val)
    except (ValueError, TypeError):
        return float(default)


@dataclass
class PlantConfig:
    """Typed plant configuration container."""

    raw_config: dict[str, Any] = field(default_factory=dict)
    boiler_mode: str = MODE_RELAY
    boiler_switch: str | None = None
    opentherm_entity: str | None = None
    opentherm_min_temp: float = 35.0
    opentherm_max_temp: float = 75.0
    opentherm_ch_switch: str | None = None
    dhw_active_sensor: str | None = None
    opentherm_flow_temp_sensor: str | None = None
    opentherm_return_temp_sensor: str | None = None
    opentherm_pressure_sensor: str | None = None
    opentherm_modulation_sensor: str | None = None
    opentherm_flame_sensor: str | None = None
    opentherm_fault_sensor: str | None = None
    has_mixing_valve: bool = DEFAULT_HAS_MIXING_VALVE
    zones: list[dict[str, Any]] = field(default_factory=list)
    presence_sensor: str | None = None
    weather_sensor_id: str | None = None
    global_calendar_id: str | None = None

    # Multi-generator
    enable_gas_heater: bool = True
    enable_heat_pump: bool = False
    heat_pump_type: str = HP_TYPE_CLIMATE
    heat_pump_entity: str | None = None
    heat_pump_min_temp: float = 25.0
    heat_pump_max_temp: float = 55.0
    heat_pump_ch_switch: str | None = None
    heat_pump_cooling: bool = DEFAULT_HEAT_PUMP_COOLING
    hp_cool_min_temp: float = DEFAULT_HP_COOL_MIN_TEMP
    hp_cool_max_temp: float = DEFAULT_HP_COOL_MAX_TEMP
    master_hvac_mode: str = DEFAULT_MASTER_OPERATION_MODE

    # Energy management
    energy_management_enabled: bool = False
    solar_power_sensor: str | None = None
    grid_export_sensor: str | None = None
    battery_soc_sensor: str | None = None
    external_solar_override_entity: str | None = None
    solar_export_threshold: float = DEFAULT_SOLAR_EXPORT_THRESHOLD
    battery_min_reserve_soc: float = DEFAULT_BATTERY_MIN_RESERVE_SOC

    # Safety timings
    min_cycle_on: float = float(DEFAULT_MIN_CYCLE_ON)
    min_cycle_off: float = float(DEFAULT_MIN_CYCLE_OFF)
    valve_delay: float = float(DEFAULT_VALVE_DELAY)

    # Phase 12 — External circulators, mixing valves & dew-point watchdog
    circulators: list[dict[str, Any]] = field(default_factory=list)
    mixing_valves: list[dict[str, Any]] = field(default_factory=list)
    dehumidifier_entity: str | None = None
    condensation_sensor: str | None = None
    dehumidifier_rh_on: float = DEFAULT_DEHUMIDIFIER_RH_ON
    dehumidifier_rh_off: float = DEFAULT_DEHUMIDIFIER_RH_OFF
    dehumidifier_min_run_s: float = DEFAULT_DEHUMIDIFIER_MIN_RUN_S

    @property
    def zone_configs(self) -> list[ZoneConfig]:
        """Return normalized ZoneConfig objects for all configured zones."""
        return [ZoneConfig.from_dict(z) for z in self.zones]

    @classmethod
    def from_entry(cls, entry: Any) -> PlantConfig:
        """Construct PlantConfig from Home Assistant ConfigEntry data and options."""
        options = getattr(entry, "options", None) or {}
        raw = {**(getattr(entry, "data", None) or {}), **(options if isinstance(options, dict) else {})}

        return cls(
            raw_config=raw,
            boiler_mode=raw.get(CONF_BOILER_MODE, MODE_RELAY),
            boiler_switch=raw.get(CONF_BOILER_SWITCH),
            opentherm_entity=raw.get(CONF_OPENTHERM_ENTITY),
            opentherm_min_temp=_float_or(raw.get(CONF_OPENTHERM_MIN_TEMP), 35.0),
            opentherm_max_temp=_float_or(raw.get(CONF_OPENTHERM_MAX_TEMP), 75.0),
            opentherm_ch_switch=raw.get(CONF_OPENTHERM_CH_SWITCH),
            dhw_active_sensor=raw.get(CONF_DHW_ACTIVE_SENSOR),
            opentherm_flow_temp_sensor=raw.get(CONF_OPENTHERM_FLOW_TEMP_SENSOR),
            opentherm_return_temp_sensor=raw.get(CONF_OPENTHERM_RETURN_TEMP_SENSOR),
            opentherm_pressure_sensor=raw.get(CONF_OPENTHERM_PRESSURE_SENSOR),
            opentherm_modulation_sensor=raw.get(CONF_OPENTHERM_MODULATION_SENSOR),
            opentherm_flame_sensor=raw.get(CONF_OPENTHERM_FLAME_SENSOR),
            opentherm_fault_sensor=raw.get(CONF_OPENTHERM_FAULT_SENSOR),
            has_mixing_valve=bool(raw.get(CONF_HAS_MIXING_VALVE, DEFAULT_HAS_MIXING_VALVE)),
            zones=raw.get(CONF_ZONES, []),
            presence_sensor=raw.get(CONF_PRESENCE_SENSOR),
            weather_sensor_id=raw.get(CONF_WEATHER_SENSOR),
            global_calendar_id=raw.get(CONF_GLOBAL_CALENDAR),
            enable_gas_heater=bool(raw.get(CONF_ENABLE_GAS_HEATER, True)),
            enable_heat_pump=bool(raw.get(CONF_ENABLE_HEAT_PUMP, False)),
            heat_pump_type=raw.get(CONF_HEAT_PUMP_TYPE, HP_TYPE_CLIMATE),
            heat_pump_entity=raw.get(CONF_HEAT_PUMP_ENTITY),
            heat_pump_min_temp=_float_or(raw.get(CONF_HEAT_PUMP_MIN_TEMP), 25.0),
            heat_pump_max_temp=_float_or(raw.get(CONF_HEAT_PUMP_MAX_TEMP), 55.0),
            heat_pump_ch_switch=raw.get(CONF_HEAT_PUMP_CH_SWITCH),
            heat_pump_cooling=bool(raw.get(CONF_HEAT_PUMP_COOLING, DEFAULT_HEAT_PUMP_COOLING)),
            hp_cool_min_temp=_float_or(raw.get("hp_cool_min_temp", raw.get("heat_pump_cool_min_temp")), DEFAULT_HP_COOL_MIN_TEMP),
            hp_cool_max_temp=_float_or(raw.get("hp_cool_max_temp", raw.get("heat_pump_cool_max_temp")), DEFAULT_HP_COOL_MAX_TEMP),
            master_hvac_mode=raw.get("master_hvac_mode", DEFAULT_MASTER_OPERATION_MODE),
            energy_management_enabled=bool(raw.get(CONF_ENERGY_MANAGEMENT_ENABLED, False)),
            solar_power_sensor=raw.get(CONF_SOLAR_POWER_SENSOR),
            grid_export_sensor=raw.get(CONF_GRID_EXPORT_SENSOR),
            battery_soc_sensor=raw.get(CONF_BATTERY_SOC_SENSOR),
            external_solar_override_entity=raw.get(CONF_EXTERNAL_SOLAR_OVERRIDE_ENTITY),
            solar_export_threshold=_float_or(raw.get(CONF_SOLAR_EXPORT_THRESHOLD), DEFAULT_SOLAR_EXPORT_THRESHOLD),
            battery_min_reserve_soc=_float_or(raw.get(CONF_BATTERY_MIN_RESERVE_SOC), DEFAULT_BATTERY_MIN_RESERVE_SOC),
            min_cycle_on=_float_or(raw.get(CONF_MIN_CYCLE_ON), DEFAULT_MIN_CYCLE_ON),
            min_cycle_off=_float_or(raw.get(CONF_MIN_CYCLE_OFF), DEFAULT_MIN_CYCLE_OFF),
            valve_delay=_float_or(raw.get(CONF_VALVE_DELAY), DEFAULT_VALVE_DELAY),
            circulators=list(raw.get(CONF_CIRCULATORS) or []) if isinstance(raw.get(CONF_CIRCULATORS), list) else [],
            mixing_valves=list(raw.get(CONF_MIXING_VALVES) or []) if isinstance(raw.get(CONF_MIXING_VALVES), list) else [],
            dehumidifier_entity=raw.get(CONF_DEHUMIDIFIER_ENTITY) or None,
            condensation_sensor=raw.get(CONF_CONDENSATION_SENSOR) or None,
            dehumidifier_rh_on=_float_or(raw.get(CONF_DEHUMIDIFIER_RH_ON), DEFAULT_DEHUMIDIFIER_RH_ON),
            dehumidifier_rh_off=_float_or(raw.get(CONF_DEHUMIDIFIER_RH_OFF), DEFAULT_DEHUMIDIFIER_RH_OFF),
            dehumidifier_min_run_s=_float_or(raw.get(CONF_DEHUMIDIFIER_MIN_RUN_S), DEFAULT_DEHUMIDIFIER_MIN_RUN_S),
        )


@dataclass
class ZoneConfig(Mapping[str, Any]):
    """Typed zone configuration with backward-compatible Mapping interface."""

    name: str
    climate_id: str
    emitter_type: str = EMITTER_TYPE_RADIATOR
    temp_sensor: str | None = None
    humidity_sensor: str | None = None
    window_sensor: str | None = None
    climates: list[str] = field(default_factory=list)
    switches: list[str] = field(default_factory=list)
    valves: list[str] = field(default_factory=list)
    split_climate_entity: str | None = None
    split_role: str = DEFAULT_SPLIT_ROLE
    zone_role: str = DEFAULT_ZONE_ROLE
    circulator_id: str | None = None
    mixing_valve_id: str | None = None
    raw_config: dict[str, Any] = field(default_factory=dict)

    @property
    def is_underfloor(self) -> bool:
        return self.emitter_type == EMITTER_TYPE_UNDERFLOOR

    @property
    def is_fancoil(self) -> bool:
        return self.emitter_type == EMITTER_TYPE_FANCOIL

    @property
    def is_radiator(self) -> bool:
        return self.emitter_type == EMITTER_TYPE_RADIATOR

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | ZoneConfig) -> ZoneConfig:
        """Normalize legacy/alias zone configuration dicts into a ZoneConfig."""
        if isinstance(data, cls):
            return data
        name = str(data.get(CONF_ZONE_NAME) or data.get("zone_name") or "")
        climate_id = str(data.get("climate_id") or (make_zone_entity_id(name) if name else ""))
        raw_emitter = data.get(CONF_ZONE_EMITTER_TYPE) or data.get("emitter_type")
        if data.get("is_fancoil") or data.get("fancoil"):
            emitter = EMITTER_TYPE_FANCOIL
        elif raw_emitter in (EMITTER_TYPE_RADIATOR, EMITTER_TYPE_UNDERFLOOR, EMITTER_TYPE_FANCOIL):
            emitter = str(raw_emitter)
        else:
            emitter = EMITTER_TYPE_RADIATOR

        split_role = str(data.get(CONF_ZONE_SPLIT_ROLE) or data.get("split_role") or DEFAULT_SPLIT_ROLE)
        if data.get("cooling_only"):
            split_role = SPLIT_ROLE_COOLING_ONLY

        return cls(
            name=name,
            climate_id=climate_id,
            emitter_type=emitter,
            temp_sensor=data.get(CONF_ZONE_TEMP_SENSOR) or data.get("temp_sensor"),
            humidity_sensor=data.get(CONF_ZONE_HUMIDITY_SENSOR) or data.get("humidity_sensor"),
            window_sensor=data.get(CONF_ZONE_WINDOW_SENSOR) or data.get("window_sensor"),
            climates=get_zone_climates(data),
            switches=get_zone_switches(data),
            valves=get_zone_valves(data),
            split_climate_entity=data.get(CONF_ZONE_SPLIT_CLIMATE) or data.get("split_climate_entity"),
            split_role=split_role,
            zone_role=get_zone_role(data),
            circulator_id=data.get(CONF_ZONE_CIRCULATOR_ID) or None,
            mixing_valve_id=data.get(CONF_ZONE_MIXING_VALVE_ID) or None,
            raw_config=dict(data),
        )

    def __getitem__(self, key: str) -> Any:
        if key in self.raw_config:
            return self.raw_config[key]
        if hasattr(self, key):
            return getattr(self, key)
        raise KeyError(key)

    def __iter__(self) -> Iterator[str]:
        return iter(self.raw_config)

    def __len__(self) -> int:
        return len(self.raw_config)

    def get(self, key: str, default: Any = None) -> Any:
        if key in self.raw_config:
            return self.raw_config[key]
        if hasattr(self, key):
            return getattr(self, key)
        return default


def get_zone_name(zone: Mapping[str, Any] | None) -> str:
    """Extract zone name, supporting both 'name' and 'zone_name'."""
    if not isinstance(zone, Mapping):
        return ""
    return str(zone.get(CONF_ZONE_NAME) or zone.get("zone_name") or "")


def get_zone_climates(zone: Mapping[str, Any] | None) -> list[str]:
    """Extract list of climate entities (TRVs), supporting aliases."""
    if not isinstance(zone, Mapping):
        return []
    res = zone.get(CONF_ZONE_CLIMATES) or zone.get("zone_climates") or zone.get("climates") or []
    return list(res) if isinstance(res, (list, tuple, set)) else []


def get_zone_switches(zone: Mapping[str, Any] | None) -> list[str]:
    """Extract list of switch entities (relays), supporting aliases."""
    if not isinstance(zone, Mapping):
        return []
    res = zone.get(CONF_ZONE_SWITCHES) or zone.get("zone_switches") or zone.get("switches") or []
    return list(res) if isinstance(res, (list, tuple, set)) else []


def get_zone_valves(zone: Mapping[str, Any] | None) -> list[str]:
    """Extract list of proportional/analog valve entities, supporting aliases."""
    if not isinstance(zone, Mapping):
        return []
    res = zone.get(CONF_ZONE_VALVES) or zone.get("zone_valves") or zone.get("valves") or []
    return list(res) if isinstance(res, (list, tuple, set)) else []
