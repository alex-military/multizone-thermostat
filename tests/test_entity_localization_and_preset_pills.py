"""Tests for native entity localization (6 languages), AutotuneSensor i18n, and PresetCard priority pills."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
COMPONENT_DIR = REPO_ROOT / "custom_components" / "multizone_thermostat"
LANGS = ("en", "it", "es", "fr", "de", "ru")


def _load_translation_files() -> dict[str, dict]:
    files = {"strings": json.loads((COMPONENT_DIR / "strings.json").read_text(encoding="utf-8"))}
    for lang in LANGS:
        files[lang] = json.loads(
            (COMPONENT_DIR / "translations" / f"{lang}.json").read_text(encoding="utf-8")
        )
    return files


@pytest.mark.asyncio
async def test_all_entities_use_translation_keys_present_in_all_languages():
    """Every migrated entity exposes _attr_translation_key without hardcoded name and exists in all JSONs."""
    from custom_components.multizone_thermostat.binary_sensor import (
        MultizonePlantAnomalyBinarySensor,
        MultizoneZoneAnomalyBinarySensor,
    )
    from custom_components.multizone_thermostat.button import MultizoneResetAutotuneButton
    from custom_components.multizone_thermostat.number import (
        async_setup_entry as number_async_setup_entry,
    )
    from custom_components.multizone_thermostat.sensor import (
        AutotuneSensor,
        CoolingRateSensor,
        DemandSensor,
        HeatingRateSensor,
        MultizoneBoilerCyclesSensor,
        MultizoneBoilerDailyRuntimeSensor,
        MultizoneMasterDemandSensor,
        MultizonePlantHealthSensor,
        MultizoneZoneEnergyClassSensor,
        MultizoneZoneRadiatorSizingSensor,
        MultizoneZoneRetentionTimeSensor,
        ThermalInertiaSensor,
    )
    from custom_components.multizone_thermostat.switch import (
        MultizoneAntiFrostSwitch,
        MultizoneAntiSeizeSwitch,
        MultizoneAutoNightModeSwitch,
        MultizoneGeofencingSwitch,
        MultizoneMasterAllowSplitCoolingSwitch,
        MultizoneMasterAllowSplitHeatingSwitch,
        MultizoneMasterSwitch,
        MultizonePassiveHeatSwitch,
        MultizonePhysicalSyncSwitch,
        MultizonePIDManualUnlockSwitch,
        MultizoneSchedulerSwitch,
    )

    hass = MagicMock()
    hass.config = SimpleNamespace(language="en", units=SimpleNamespace(temperature_unit="°C"))
    coord = MagicMock()
    coord.master_device_id = "master"
    coord.is_modulating_plant = True
    coord.enable_heat_pump = True
    coord._min_cycle_on = 5.0
    coord._min_cycle_off = 5.0
    coord._valve_delay = 0
    coord.zones = [{"name": "Living"}]

    entry = SimpleNamespace(entry_id="e1")
    hass.data = {"multizone_thermostat": {"e1": {"coordinator": coord}}}

    sensors = [
        DemandSensor(hass, "e1", "Living", "climate.living", coord),
        AutotuneSensor(hass, "e1", "Living", "climate.living", coord),
        HeatingRateSensor(hass, "e1", "Living", "climate.living", coord),
        CoolingRateSensor(hass, "e1", "Living", "climate.living", coord),
        ThermalInertiaSensor(hass, "e1", "Living", "climate.living", coord),
        MultizonePlantHealthSensor(hass, "e1", coord),
        MultizoneMasterDemandSensor(hass, "e1", coord),
        MultizoneBoilerCyclesSensor(hass, "e1", coord),
        MultizoneBoilerDailyRuntimeSensor(hass, "e1", coord),
        MultizoneZoneEnergyClassSensor(hass, "e1", "Living", "climate.living", coord),
        MultizoneZoneRetentionTimeSensor(hass, "e1", "Living", "climate.living", coord),
        MultizoneZoneRadiatorSizingSensor(hass, "e1", "Living", "climate.living", coord),
    ]
    switches = [
        MultizoneMasterSwitch(coord, "e1"),
        MultizoneAutoNightModeSwitch(coord, "e1"),
        MultizoneGeofencingSwitch(coord, "e1"),
        MultizoneAntiSeizeSwitch(coord, "e1"),
        MultizoneAntiFrostSwitch(coord, "e1"),
        MultizonePhysicalSyncSwitch(coord, "e1", "Living"),
        MultizonePassiveHeatSwitch(coord, "e1", "Living"),
        MultizoneSchedulerSwitch(coord, "e1"),
        MultizoneMasterAllowSplitHeatingSwitch(coord, "e1"),
        MultizoneMasterAllowSplitCoolingSwitch(coord, "e1"),
        MultizonePIDManualUnlockSwitch(coord, "e1", "Living"),
    ]
    binary_sensors = [
        MultizonePlantAnomalyBinarySensor(coord, "e1"),
        MultizoneZoneAnomalyBinarySensor(coord, "e1", "Living", "climate.living"),
    ]
    buttons = [
        MultizoneResetAutotuneButton(coord, "e1", "Living"),
    ]
    numbers = []
    await number_async_setup_entry(hass, entry, numbers.extend)

    groups = {
        "sensor": sensors,
        "switch": switches,
        "binary_sensor": binary_sensors,
        "button": buttons,
        "number": numbers,
    }
    translations = _load_translation_files()

    # All JSON files share identical entity key trees
    strings_entity_tree = {
        dom: sorted(entries.keys())
        for dom, entries in translations["strings"]["entity"].items()
    }
    for lang in LANGS:
        lang_tree = {
            dom: sorted(entries.keys())
            for dom, entries in translations[lang]["entity"].items()
        }
        assert lang_tree == strings_entity_tree, f"Entity key mismatch in {lang}.json"

    for domain, entities in groups.items():
        for ent in entities:
            tkey = getattr(ent, "_attr_translation_key", None)
            assert isinstance(tkey, str) and tkey, f"{type(ent).__name__} missing translation_key"
            assert not hasattr(ent, "_attr_name"), f"{type(ent).__name__} still defines _attr_name"
            assert "name" not in type(ent).__dict__, f"{type(ent).__name__} still overrides def name"
            for label, data in translations.items():
                assert tkey in data["entity"][domain], f"Missing {domain}.{tkey} in {label}"


@pytest.mark.parametrize(
    ("lang", "expected_active", "expected_learning", "expected_manual"),
    [
        ("en", "Smart PID Active (Heat)", "Learning Cool (1/3)", "Manual Override (Heat)"),
        ("it", "Smart PID Attivo (Caldo)", "Apprendimento Freddo (1/3)", "Manual Override (Caldo)"),
        ("ru", "Smart PID Активен (Обогрев)", "Обучение Охлаждение (1/3)", "Ручной режим (Обогрев)"),
        ("de", "Smart PID Aktiv (Heizen)", "Lernphase Kühlen (1/3)", "Manueller Modus (Heizen)"),
        ("fr", "Smart PID Actif (Chauffage)", "Apprentissage Refroidissement (1/3)", "Mode Manuel (Chauffage)"),
        ("es", "Smart PID Activo (Calor)", "Aprendizaje Frío (1/3)", "Modo Manual (Calor)"),
    ],
)
def test_autotune_sensor_state_localized(lang, expected_active, expected_learning, expected_manual):
    from custom_components.multizone_thermostat.sensor import AutotuneSensor

    tuner = SimpleNamespace(
        STATE_COMPLETED="completed",
        state="completed",
        completed_cycles=[{}],
        required_cycles=3,
        manual_overrides={},
    )
    zc = MagicMock()
    zc.get_autotuner.return_value = tuner
    coord = SimpleNamespace(zone_controller=zc, master_hvac_mode="heat", master_device_id="m")
    hass = SimpleNamespace(config=SimpleNamespace(language=lang))
    sensor = AutotuneSensor(hass, "e1", "Living", "climate.living", coord)

    assert sensor.native_value == expected_active

    tuner.state = "learning"
    coord.master_hvac_mode = "cool"
    assert sensor.native_value == expected_learning

    tuner.manual_overrides = {"Kp": 100.0}
    coord.master_hvac_mode = "heat"
    assert sensor.native_value == expected_manual


def test_ru_edit_energy_management_translated():
    ru = json.loads((COMPONENT_DIR / "translations" / "ru.json").read_text(encoding="utf-8"))
    step = ru["options"]["step"]["edit_energy_management"]
    assert "Enable Solar Energy Management" not in json.dumps(step, ensure_ascii=False)
    assert step["data"]["energy_management_enabled"] == "Включить управление солнечной энергией"


def test_preset_card_has_gas_and_electric_priority_pills_and_translations():
    src_trans = (REPO_ROOT / "frontend" / "src" / "01_translations.js").read_text(encoding="utf-8")
    src_card = (REPO_ROOT / "frontend" / "src" / "components" / "preset_card.js").read_text(encoding="utf-8")
    bundle = (COMPONENT_DIR / "www" / "multizone-thermostat-card.js").read_text(encoding="utf-8")

    assert src_trans.count("prio_auto_title:") == 6
    assert src_trans.count("prio_gas:") == 6
    assert src_trans.count("prio_gas_title:") == 6
    assert src_trans.count("prio_gas_priority:") == 6
    assert src_trans.count("prio_gas_priority_title:") == 6
    assert src_trans.count("prio_electric_priority:") == 6
    assert src_trans.count("prio_electric_priority_title:") == 6
    assert "prio_hybrid:" not in src_trans

    for snippet in (
        'data-priority="electric_priority"',
        'data-priority="gas_priority"',
        'id="pbtn-electric-priority"',
        'id="pbtn-gas-priority"',
        'id="pbtn-gas"',
        'id="pbtn-auto"',
    ):
        assert snippet in src_card
        assert snippet in bundle

    assert "pbtn-hybrid" not in src_card
    assert "pbtn-hybrid" not in bundle
    assert src_card.count("flex-wrap: nowrap;") == 2
    assert src_card.count("flex: 0 0 auto;") == 2
    assert "width: fit-content;" in src_card
    assert 'prio_gas_priority: "Pref. Gas"' in src_trans
    assert 'prio_electric_priority: "Pref. Elettr."' in src_trans
    assert 'prio_gas: "Solo Gas"' in src_trans
    assert 'prio_electric: "Solo Elettr."' in src_trans
    assert 'prio_gas_priority: "Приор. газ"' in src_trans
    assert 'prio_electric_priority: "Приор. эл."' in src_trans


@pytest.mark.asyncio
async def test_hybrid_priority_removed_and_normalized_to_auto():
    from unittest.mock import AsyncMock

    from custom_components.multizone_thermostat.const import (
        HEAT_SOURCE_PRIORITIES,
        KEY_HEAT_SOURCE_PRIORITY,
        SOURCE_PRIORITY_AUTO,
        SOURCE_PRIORITY_HYBRID,
    )
    from custom_components.multizone_thermostat.energy.energy_manager import EnergyManager
    from custom_components.multizone_thermostat.select import MultizoneHeatSourcePrioritySelect

    assert SOURCE_PRIORITY_HYBRID not in HEAT_SOURCE_PRIORITIES
    assert SOURCE_PRIORITY_AUTO in HEAT_SOURCE_PRIORITIES
    assert len(HEAT_SOURCE_PRIORITIES) == 6

    store: dict[str, str] = {KEY_HEAT_SOURCE_PRIORITY: SOURCE_PRIORITY_HYBRID}
    hass = MagicMock()
    hass.async_create_task = MagicMock(side_effect=lambda c: c.close() if hasattr(c, "close") else None)
    coord = MagicMock()
    coord.get_persistent_data = lambda k, d=None: store.get(k, d)

    async def _set_data(k, v):
        store[k] = v

    coord.async_set_persistent_data = AsyncMock(side_effect=_set_data)

    mgr = EnergyManager(hass, coord, {})
    coord.energy_manager = mgr

    # Legacy stored "hybrid" reads as "auto"
    assert mgr.get_heat_source_priority() == SOURCE_PRIORITY_AUTO

    # Setting legacy "hybrid" normalizes and persists as "auto"
    store[KEY_HEAT_SOURCE_PRIORITY] = "gas_only"
    await mgr.async_set_heat_source_priority(SOURCE_PRIORITY_HYBRID)
    assert store[KEY_HEAT_SOURCE_PRIORITY] == SOURCE_PRIORITY_AUTO

    # Select migrates stored "hybrid" on async_added_to_hass and normalizes async_select_option("hybrid")
    store[KEY_HEAT_SOURCE_PRIORITY] = SOURCE_PRIORITY_HYBRID
    sel = MultizoneHeatSourcePrioritySelect(coord, "e1")
    sel.async_write_ha_state = MagicMock()
    sel.async_get_last_state = AsyncMock(return_value=None)
    await sel.async_added_to_hass()
    assert store[KEY_HEAT_SOURCE_PRIORITY] == SOURCE_PRIORITY_AUTO

    store[KEY_HEAT_SOURCE_PRIORITY] = "gas_only"
    await sel.async_select_option(SOURCE_PRIORITY_HYBRID)
    assert store[KEY_HEAT_SOURCE_PRIORITY] == SOURCE_PRIORITY_AUTO
    sel.async_write_ha_state.assert_called_once()
