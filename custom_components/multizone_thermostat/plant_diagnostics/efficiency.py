"""Building Energy Efficiency & Thermal Metrics."""
from __future__ import annotations

import logging
from typing import Any
from homeassistant.core import HomeAssistant
from ..const import to_celsius

_LOGGER = logging.getLogger(__name__)

def get_zone_energy_class(coordinator: Any, hass: HomeAssistant, climate_id: str) -> str:
    """
    Estimate theoretical energy class (A4 to G) based on SAT dispersion metrics.
    """
    try:
        thermal = coordinator.zone_controller.get_thermal_model(climate_id)
        if not thermal:
            return "Learning..."

        k_loss = getattr(thermal, "k_loss", 0.0) or 0.0
        if isinstance(k_loss, (int, float)) and not isinstance(k_loss, bool) and k_loss >= 0.001:
            normalized_dispersion = k_loss * 20.0
        else:
            if thermal.cooling_rate < 0.02:
                return "Learning..."

            get_real = getattr(coordinator, "get_real_entity_id", None)
            resolved = get_real(climate_id) if callable(get_real) else None
            real_id = resolved if isinstance(resolved, str) and resolved else climate_id
            st = hass.states.get(real_id)
            raw_cur = st.attributes.get("current_temperature") if st else None
            cur_unit = st.attributes.get("temperature_unit") or st.attributes.get("unit_of_measurement") if (st and getattr(st, "attributes", None)) else None
            current_temp = to_celsius(float(raw_cur), cur_unit, hass) if raw_cur is not None else 20.0

            # Outdoor temperature lookup
            outdoor_temp = None
            if coordinator.weather_sensor_id:
                w_st = hass.states.get(coordinator.weather_sensor_id)
                if w_st and w_st.state not in ("unavailable", "unknown"):
                    try:
                        w_attrs = getattr(w_st, "attributes", None) or {}
                        raw_out = w_attrs.get("temperature") if hasattr(w_attrs, "get") else None
                        w_unit = (w_attrs.get("temperature_unit") or w_attrs.get("unit_of_measurement")) if hasattr(w_attrs, "get") else None
                        outdoor_temp = to_celsius(float(raw_out if raw_out is not None else w_st.state), w_unit, hass)
                    except (ValueError, TypeError):
                        pass

            # If weather is mild (inside - outside < 5.0°C), thermal gradient is too small for reliable calculation
            if outdoor_temp is None:
                return "Learning..."

            delta_t = current_temp - outdoor_temp
            if delta_t < 5.0:
                return "Learning..."
            normalized_dispersion = (thermal.cooling_rate / delta_t) * 20.0

        # Scale mapping: European Energy Efficiency Class
        if normalized_dispersion < 0.25:
            return "A4"
        elif normalized_dispersion < 0.40:
            return "A"
        elif normalized_dispersion < 0.60:
            return "B"
        elif normalized_dispersion < 0.85:
            return "C"
        elif normalized_dispersion < 1.15:
            return "D"
        elif normalized_dispersion < 1.50:
            return "E"
        elif normalized_dispersion < 1.90:
            return "F"
        else:
            return "G"

    except Exception as err:
        _LOGGER.debug("Error calculating energy class for %s: %s", climate_id, err)
        return "Unavailable"

def get_zone_thermal_retention_hours(coordinator: Any, climate_id: str) -> float | None:
    """Calculate how many hours the room takes to lose 1°C."""
    try:
        thermal = coordinator.zone_controller.get_thermal_model(climate_id)
        if not thermal or thermal.cooling_rate < 0.02:
            return None
        return round(1.0 / thermal.cooling_rate, 1)
    except Exception:
        return None

def get_zone_radiator_sizing(coordinator: Any, climate_id: str) -> str:
    """
    Evaluate if the radiator / heating emitter is undersized, optimal, or oversized
    relative to the room's heat loss rate.
    """
    try:
        is_cooling_only = False
        zones = getattr(coordinator, "zones", [])
        for z in zones:
            cid = z.get("climate_id")
            if not cid:
                from ..const import make_zone_entity_id, CONF_ZONE_NAME
                cid = make_zone_entity_id(z.get(CONF_ZONE_NAME, ""))
            if cid == climate_id:
                if z.get("split_role") == "cooling_only" or z.get("cooling_only"):
                    is_cooling_only = True
                break

        if not is_cooling_only:
            climates = getattr(coordinator, "_climate_entities", {})
            if isinstance(climates, dict) and climate_id in climates:
                ent = climates[climate_id]
                modes = getattr(ent, "hvac_modes", None) or getattr(ent, "_attr_hvac_modes", None)
                if modes and "cool" in modes and "heat" not in modes:
                    is_cooling_only = True

        master_mode = str(getattr(coordinator, "master_hvac_mode", "heat")).lower()

        thermal = coordinator.zone_controller.get_thermal_model(climate_id)
        if not thermal:
            return "Learning..."

        h_rate = getattr(thermal, "heating_rate", 0.0)
        c_rate = getattr(thermal, "cooling_rate", 0.0)

        if is_cooling_only or (master_mode == "cool" and h_rate <= 0.05):
            return "Optimal"

        if h_rate < 0.05 or c_rate < 0.02:
            return "Learning..."

        ratio = h_rate / c_rate
        if ratio < 1.3:
            return "Undersized"
        elif ratio <= 3.8:
            return "Optimal"
        else:
            return "Oversized"
    except Exception:
        return "Learning..."

calculate_radiator_sizing = get_zone_radiator_sizing
