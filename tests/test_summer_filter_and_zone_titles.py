"""Tests for summer card filtering defaults and non-duplicated zone titles."""
from pathlib import Path
from unittest.mock import MagicMock

from custom_components.multizone_thermostat.climate import MultizoneVirtualThermostat
from custom_components.multizone_thermostat.const import (
    CONF_ZONE_CLIMATES,
    CONF_ZONE_NAME,
    DOMAIN,
)


def _make_thermostat(zone_name: str = "Camera Soppalco") -> MultizoneVirtualThermostat:
    hass = MagicMock()
    coord = MagicMock()
    coord.master_device_id = "master_1"
    coord.boiler_switch = "switch.boiler"
    coord.master_hvac_mode = "heat"
    coord.get_zone_mode.return_value = "primary"
    coord.demand_aggregator.get_zone_weight.return_value = 1.0
    coord.zone_manager.is_passive_heat_allowed.return_value = True
    coord.plant_diagnostics = None
    coord.schedule_manager = None
    coord.can_zone_cool.return_value = True
    coord.get_zone_cooling_rate.return_value = 0.0
    coord.get_autotuner.return_value = None
    coord.get_pid_manual_unlock.return_value = False
    hass.data = {DOMAIN: {"entry_1": {"coordinator": coord}}}

    zone_data = {
        CONF_ZONE_NAME: zone_name,
        CONF_ZONE_CLIMATES: ["climate.trv_soppalco"],
    }
    return MultizoneVirtualThermostat(hass=hass, entry_id="entry_1", zone_data=zone_data)


def test_climate_entity_uses_device_name_without_zone_duplication():
    """Verify MultizoneVirtualThermostat avoids 'Zona X Zone X' duplication."""
    thermostat = _make_thermostat("Camera Soppalco")
    assert MultizoneVirtualThermostat._attr_has_entity_name is True
    assert thermostat._attr_has_entity_name is True
    assert thermostat._attr_name is None
    assert thermostat.name is None
    assert thermostat.entity_id == "climate.multizone_thermostat_camera_soppalco"
    assert thermostat.extra_state_attributes["zone_name"] == "Camera Soppalco"


def test_frontend_bundle_summer_filter_and_title_helpers():
    """Verify built frontend bundle contains summer auto-hide defaults and cleanZoneTitle."""
    root = Path(__file__).resolve().parent.parent
    bundle_path = root / "custom_components" / "multizone_thermostat" / "www" / "multizone-thermostat-card.js"
    bundle = bundle_path.read_text(encoding="utf-8")

    assert "function cleanZoneTitle(rawTitle, stateObj)" in bundle
    assert "key.includes('modalita_operativa_master')" in bundle
    assert "hide_if_cannot_cool: hideNonCooling" in bundle
    assert "minimize_if_cannot_cool: minimizeNonCooling" in bundle
    # Both dial card and button card should hide non-cooling zones by default in summer mode
    assert bundle.count("if (this._config.hide_if_cannot_cool !== false)") >= 2
    # Split pill layout left untouched as requested
    assert ".header-center {" in bundle
    assert "position: absolute;" in bundle
