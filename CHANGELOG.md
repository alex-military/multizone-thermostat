# Changelog

## [6.2.0-beta.4] - 2026-12-31
### Beta Pre-Release: Fix Concurrent Master OFF/ON & Mode Race Condition (#28)

- **Serialized Master Operations (`master_controller.py`)**:
  - Added a per-coordinator `asyncio.Lock` (`_master_op_lock`) serializing `async_apply_master_on()`, `async_apply_master_off()`, and `async_set_master_hvac_mode()` without cancelling in-flight device I/O.
  - Added a monotonic request token (`_master_op_seq`, incremented before acquiring the lock) so superseded sequences exit immediately before advancing to another zone, before applying a target setpoint (`_async_apply_zone_target`), and before invoking `boiler_backend.async_emergency_off()` / `heat_pump_backend.async_emergency_off()`. Intermediate queued toggles are skipped completely.
  - Added a dedicated monotonic mode token (`_master_mode_seq`) for `async_set_master_hvac_mode()` (`heat ↔ cool`) so rapid mode switches converge to the latest choice without aborting an in-flight `Master OFF` when the system is off.
  - Preserved `bypass` zone handling and active anti-frost protection (keeping central generators available when a zone is in frost emergency).
- **Regression Tests (`tests/test_master_controller_race_fix.py`)**:
  - Added 7 async regression tests covering exact Issue `#28` repro (`OFF → ON`), reverse (`ON → OFF`), repeated toggles (`OFF → ON → OFF`), `OFF` superseded on the last zone, `bypass` & frost emergency, mode change while `OFF`, and rapid `COOL → HEAT` (**750 passing tests** across `multizone_thermostat` + `multizone_lab`).

## [6.2.0-beta.3] - 2026-12-30
### Beta Pre-Release: Room-Compensated `FlowCurve` & Bounded Recovery Boost (#27)

- **Room-Compensated Weather Curve (`boiler/flow_curve.py`)**:
  - Fixed double attenuation in `FlowCurve.flow_for_demand()` where the EN 12831 climatic equilibrium temperature `ceiling(t_out)` was treated as a ceiling at `100%` demand and multiplied again by `demand %`, starving partial-load flow and low-temperature condensing setups.
  - Added `NOMINAL_DEMAND_PIVOT = 0.5`:
    - `0%` → `50%` demand modulates smoothly from `t_min` to steady-state climatic equilibrium `ceiling(t_out)` (`ceiling()` unchanged).
    - `50%` → `100%` demand adds a bounded, stateless recovery boost up to `min(t_max, ceiling(t_out) + boost_headroom)` (`+10 °C` radiators, `+8 °C` fancoil, `+5 °C` underfloor).
  - Preserved strict linear mapping (`t_min .. t_max`) when `weather_curve == 0.0` or when no outdoor temperature sensor is available.
  - Preserved physical safety limits: dedicated underfloor and mixed underfloor plants without a mixing valve stay strictly clamped to `t_max <= 40.0 °C` and `boost_headroom <= 5.0 °C`.
- **Tests & Validation (`tests/test_flow_curve_emitters.py`, `tests/test_phase8_9_10_features.py`)**:
  - **743 passing tests** (`multizone_thermostat` + `multizone_lab`), closed-loop A/B thermal simulation across condensing/radiators/UFH/heat pump scenarios, and **4,185 simulated days (~11.5 years) with 0 crashes & 0 violations**.

## [6.2.0-beta.2] - 2026-12-29
### Beta Pre-Release: Architecture Refactoring (Batches 1–5), Post-Refactor Audit Fixes & Phase 12 Hydraulics Safety Hardening

- **Architecture Refactoring (Batches 1–5)**:
  - Extracted shared helpers (`utils.py`, `boiler/plant_helpers.py`), service registration (`services.py`), Config/Options hydraulics modules (`config_flow/hydraulics_flow.py`, `config_flow/schemas_hydraulics.py`, `config_flow/registry_cleanup.py`), mixing valve safety/actuator modules (`boiler/mixer_safety.py`, `boiler/mixer_actuators.py`), sync domain mixins (`sync/trv_calibration.py`, `sync/trv_sync.py`, `sync/switch_pwm_sync.py`, `sync/proportional_valve_sync.py`), and zone control helpers (`zone_control/sensor_reader.py`, `zone_control/dhw_hold.py`).
  - Split `frontend/src/components/scheduler_card.js` into `scheduler_styles.js`, `scheduler_card.js`, `scheduler_timeline.js`, and `scheduler_modal.js` and rebuilt all 4 Lovelace production bundles (`multizone-thermostat-card.js`, `multizone-thermostat-card-v24.js`, `docs/`, `docs/wiki/`).
- **Phase 12 Hydraulics & Safety Hardening**:
  - Treated `ch_switch == "off"` as authoritative in bivalent cooling switchover, halted circulators/mixers during condensation lockouts and `COOL` safety gates, and excluded blocked circulators and mixers in `BLOCKING_SAFETY_STATES` from anti-seize routines.
  - Preserved `frozen_sensor` latches across idle demand drops and `async_emergency_close_all()`, preserved `emergency_trip` latches when the supply sensor goes `unavailable`, eliminated redundant `0.0%` direct-valve writes during idle/overrun/faults, and allowed `cooling_only` underfloor zones in dew-point floor evaluation.
- **Backend Audit Fixes**:
  - Hardened `async_unload_entry` teardown order (listeners → circulators/mixers → boiler/HP → storage), unconditionally popped `virtual_thermostats` from both data and options during migration, added finite-number / `bool` guards across diagnostics, energy, storage, autotune, sensor, and number entities, isolated per-timer cancellation in `EnergyManager`, resolved real entity IDs consistently across coordinator/frost/schedule/zone/master controllers, honored frost/anti-seize overrides in `ZoneSyncManager` and `climate.py`, tightened `save_schedule_profile` validation, and cleared TRV calibrations/selects when an external temperature sensor is removed.
- **Frontend Audit Fixes**:
  - Removed double °F conversion on `outdoor_temp` in `TelemetryCard`, added `_copiedTimer` cleanup on disconnect, formatted `smart_start_detail` objects and scaled inertia rates (`×1.8`) in °F across `SchedulerCard` and Smart Return modal, deep-cloned profiles before room copy/paste mutation in `scheduler_timeline.js`, added dynamic alert icon/title and `sensor_fault` reset support in `PlantCard`, recomputed clamped durations + replaced CSS selector interpolation + validated temporary expiry and duplicate/reserved profile IDs in `scheduler_modal.js`, added °F step/bounds fallbacks in `ButtonCard`/`DialCard`, and hardened XSS escaping across `ButtonCard`/`SummaryCards`/`SchedulerCard`.
- **Verification**:
  - **713 passing integration tests** (+43 new refactor/regression tests), **28 lab tests**, **695/695 YAML invariants**, **4,185 simulated days (~11.5 years, 1.34M closed-loop steps) with 0 crashes & 0 violations** on lab server CT 108, plus live Home Assistant Docker startup & ConfigEntry reload check.

## [6.2.0-beta.1] - 2026-12-29
### Beta Pre-Release: Phase 12 — External Circulators, Mixing Valves (incl. Direct 0–10V PI), Multi-Level UFH Safety & Dew-Point Watchdog (#22)

- **External Circulators & Inverted PWM Profiles (`boiler/pump_profiles.py`, `boiler/circulator_controller.py`, `boiler/valve_readiness.py`)**:
  - Added support for external ON/OFF (`switch.*`) and variable-speed (`number.*` / `input_number.*` / `0–10V` / PWM) circulator/booster pumps with extensible curve profiles: `linear_0_10v`, **inverted `grundfos_profile_a`** (`OFF=98%`, `min=84%`, `max=10%` for ALPHA1 L / ALPHA2 / UPM3), `grundfos_profile_c`, **inverted `wilo_ipwm1_heating`**, `wilo_ipwm2_solar`, and `custom` (auto-inferred inversion).
  - Dynamic ΔT speed modulation with automatic fallback to proportional demand when the return sensor goes unavailable/stale, `low_delta_t` / `high_delta_t` diagnostics, per-circulator TRV readiness (`HOLD_TRV_CLOSED`, 120s grace period), `valve_delay_s`, `overrun_s` with `SyncManager` anti-deadheading, emergency stop (sending `98%` safe OFF duty for inverted profiles), and safe summer anti-seize (generator OFF).
- **Mixing Valves, Direct 0–10V Secondary PI Loop & Level-2 UFH Safety (`boiler/mixing_valve_controller.py`, `safety/anti_seize.py`)**:
  - Supports **Mechanical**, **Electronic with Local Controller** (ESPHome / PLC with 45s keepalive & step quantization), and **Direct `0–10V` / `0–100%` secondary PI loop** (`number.*`, `input_number.*`, `valve.*`, `percent`/`volt` scale, `invert_output`, `±0.5 °C` deadband, `≥ 2%` min change, `±8%` rate-limit, conditional anti-windup, reversed sign in `COOL`, and summer anti-seize exercise `0% → 100% → 0%` with generator OFF).
  - Full Level-2 safety battery: default UFH `40 °C` cap (`> 45 °C` gated behind `hardware_safety_ack`), two-stage overtemperature trip (Pre-alarm `+2 °C`, Emergency Trip `min(max + 4 °C, 48 °C)` held `30 s` halting linked pumps), `< max - 3 °C` rearm hysteresis, Anti-Bounce Manual Lockout (`3 trips/60 min`), **Anti-Inversion / Stuck-Open Guard (`inversion_fault`)**, Supply Sensor Watchdog (`unavailable`, stale `> 5 min`, implausible, 12-min Frozen Sensor Guard), Actuator Unavailable Guard, Cold UFH Soft-Start Ramp (`+4 °C / 15 min`), and overrun recirculation.
- **Multi-Circuit Primary Generator Coordination (`boiler/opentherm_backend.py`, `boiler/heat_pump_backend.py`, `boiler/plant_orchestrator.py`)**:
  - Coordinates mixed high-T direct radiator circuits and low-T mixed UFH circuits simultaneously while strictly enforcing `generator_min_temp` (e.g. `50 °C` on Bosch Gaz 6000 OpenTherm).
- **Dew-Point & Dehumidifier Watchdog (`safety/dew_point_watchdog.py`)**:
  - Level A preventive dehumidification (`humidifier.*`, `switch.*`, `climate.*` `dry`, `720 s` min-run, `60%/54%` RH hysteresis) and Level B hard condensation lockout (`actual_supply <= dew_point + 1.0 °C` or physical `binary_sensor.*`).
- **Entities, Config/Options Flow, PlantCard, Diagnostics, 6-Language i18n & Wiki**:
  - Added 5 native localized entities (`circulator_speed`, `mixer_target_flow`, `circulator_anomaly`, `mixer_anomaly`, `mixer_reset_safety`), progressive-disclosure Config/Options Flow with cascade cleanup, conditional `PlantCard` Secondary Circuits panel (`frontend/src/components/plant_card.js`, rebuilt bundles), `diagnostics.py` hydraulics export, full 6-language parity (`EN`, `IT`, `RU`, `DE`, `FR`, `ES` — `619` keys including complete Russian wizard steps), and EN/IT wiki with copy-paste ESPHome templates (`0–10V` & `3-point`).
- **Verification**:
  - Added 30 new unit and simulation tests (`test_phase12_hydraulics.py`, `test_phase12_ui_and_entities.py`, `test_phase12_direct_mixer.py`, and 4-hour closed-loop physics simulation `tests/sim/test_phase12_hydraulics_sim.py` covering Bosch Gaz 6000 + Grundfos ALPHA1 L + direct `0–10V` UFH mixer, 70 °C boiler spike, and inverted-wiring lockout) (**670 passing tests**).

## [6.1.7] - 2026-12-29
### Bugfix Release: Fix Weekly Scheduler Away / Sleep Self-Lock

- **Prevent Scheduler Self-Lock on `Away` / `Sleep` Dominant Preset (`schedule/manager.py`, `zone_manager.py`, `calendar_manager.py`)**:
  - Tracked scheduler-synced global presets (`_scheduler_synced_preset`) separately from explicit external preset changes (UI, Geofencing, Auto-Night, Calendar, Smart Return) so that when a weekly schedule uses `away` (or `sleep` with Auto-Night enabled) as baseline or majority preset, the next 1-minute evaluation tick no longer mistakes its own synced preset for an external `Away`/`Sleep` lock and wipes all zones' `schedule_overrides`.
  - Allowed the weekly scheduler to transition `global_preset` back from scheduler-synced `away` to `comfort`/`eco` when later schedule blocks begin, and prevented `CalendarManager` from treating scheduler-synced `away` as a geofence lock.
  - Cleared `schedule_overrides` and active Smart Start entries immediately inside `ZoneManager.async_set_global_preset()` when `away` (or Auto-Night `sleep`) is explicitly activated, removing up to 60s of lag before external Away temperatures take effect.
- **Regression Tests (`tests/test_scheduler_away_self_lock_fix.py`)**:
  - Added 5 regression tests covering `away` majority across consecutive ticks, explicit `Away` override + `Manual`/reset recovery, Geofencing `not_home` priority, Auto-Night `sleep` majority vs explicit `Sleep`, and `CalendarManager` interaction (**640 passing tests**).

## [6.1.6] - 2026-12-28
### Bugfix & UI Release: Single-Row PresetCard Priority Pills, Hybrid Dedup & Separate Diagnostic Zones Section

- **`PresetCard` Single-Row Priority Pills & Clear Labels (`frontend/src/components/preset_card.js`, `frontend/src/01_translations.js`, `frontend/src/02_helpers.js`)**:
  - Enforced a strict single-row pill layout (`flex-wrap: nowrap`, `flex: 0 0 auto`, horizontal overflow scroll with hidden scrollbar on ultra-narrow viewports) in both Classic and Luxury styles, fixing wrapping and full-width button stretch (e.g. `Gas`).
  - Removed the redundant `hybrid` pill and clarified all 6 distinct priority labels (`Pref.` vs `Solo` / `First` vs `Only`) across all 6 languages (`EN`, `IT`, `RU`, `FR`, `DE`, `ES`), keeping `hybrid` defensively mapped to `auto` if encountered in legacy state.
  - Updated `findHeatSourcePriorityEntity()` auto-discovery so it no longer depends on the removed `hybrid` option and rebuilt all 4 Lovelace bundles (`multizone-thermostat-card.js`, `multizone-thermostat-card-v24.js`, `docs/`, and `docs/wiki/`).
- **Remove Redundant `hybrid` Heat Source Priority with Legacy Migration (`const.py`, `energy/energy_manager.py`, `select.py`, `strings.json`, `translations/*.json`)**:
  - Removed `hybrid` (functionally identical to `auto`) from `HEAT_SOURCE_PRIORITIES` and all 6 entity translation files (`strings.json` + `de`, `en`, `es`, `fr`, `it`, `ru`), leaving the 6 distinct arbitration modes.
  - Added transparent backward-compatible normalization/migration so any stored `"hybrid"` value or legacy automation calling `select.select_option("hybrid")` maps cleanly to `"auto"`.
- **Dedicated Section for Diagnostic-Only Zones (`frontend/src/strategies/dashboard_strategy.js`, `frontend/src/components/nav_cards.js`, `frontend/src/components/telemetry_card.js`, `frontend/src/01_translations.js`)**:
  - Separated `diagnostic_only` zones in the Diagnostics view into a dedicated purple-accented section below controlled zones (with 6-language title/subtitle and item count badge), suppressing duplicate floating style-switcher FABs.
  - Updated `TelemetryCard` zone discovery sorting so controlled zones always appear before `diagnostic_only` zones in the selector bar.
- **Regression Tests (`tests/test_entity_localization_and_preset_pills.py`, `tests/test_zone_roles.py`)**:
  - Updated and expanded unit tests covering single-row CSS, 6-language priority labels, legacy `"hybrid"` → `"auto"` migration in `EnergyManager` and `MultizoneHeatSourcePrioritySelect`, and diagnostic-only section splitting (**635 passing tests**).

## [6.1.5] - 2026-12-28
### Feature & Localization Release: PresetCard Priority Pills, Native 6-Language Entity Localization & Wiki Cleanup

- **`PresetCard` Priority Pills (`frontend/src/components/preset_card.js`, `frontend/src/01_translations.js`)**:
  - Added the `electric_priority` and `gas_priority` pills alongside the existing 5 priority modes exposed by `select.master_control_heat_source_priority`, with dedicated active styling, responsive wrapping, and 6-language translations (`EN`, `IT`, `RU`, `FR`, `DE`, `ES`).
  - Rebuilt all production Lovelace card bundles (`multizone-thermostat-card.js`, `multizone-thermostat-card-v24.js`, `docs/`, and `docs/wiki/`).
  - Updated `ZoneEnergyCard` PID badge detection to recognize localized `AutotuneSensor` states and `heat_status` / `cool_status === 'completed'`.
- **Native 6-Language Entity Localization (`sensor.py`, `switch.py`, `binary_sensor.py`, `button.py`, `number.py`, `strings.json`, `translations/*.json`) (#22)**:
  - Migrated all remaining hardcoded entity names across `sensor`, `switch`, `binary_sensor`, `button`, and `number` platforms to `_attr_translation_key`, preserving identical English default names in `strings.json` / `en.json` and full key parity (44 entity keys across all 6 languages: `EN`, `IT`, `ES`, `FR`, `DE`, `RU`).
  - Localized `AutotuneSensor.native_value` based on `hass.config.language` across all 6 languages.
  - Completed the remaining Russian translations for `edit_energy_management` in `translations/ru.json`.
- **Documentation & Wiki Promotion to `v6.1` Stable (`docs/wiki/`, `ROADMAP.md`)**:
  - Removed obsolete `BETA` badges, beta callouts, beta installation instructions, and `v6.1.0-beta.*` labels across the English and Italian wiki pages (introducing `.callout-info` in `docs/wiki/index.html`) and updated `ROADMAP.md` to mark Phase 11 completed in `v6.1.0`.
- **Regression Tests (`tests/test_entity_localization_and_preset_pills.py`)**:
  - Added unit tests verifying `_attr_translation_key` coverage and 6-language JSON parity, localized `AutotuneSensor` states, completed Russian `edit_energy_management` strings, and `PresetCard` priority pills (**634 passing tests**).

## [6.1.4] - 2026-12-28
### Bugfix Release: OpenTherm / EMS-ESP Setpoint Keepalive & Step Quantization (#26)

- **Periodic Setpoint Keepalive for OpenTherm `number` Entities (`boiler/opentherm_backend.py`) (#26)**:
  - Added a `45s` periodic keepalive refresh (`SETPOINT_KEEPALIVE_INTERVAL = 45.0`) while heating (`wanted_on`) is active on OpenTherm `number` entities (e.g. EMS-ESP `boiler/selflowtemp`), preventing the boiler's internal bus watchdog (typically 1–5 minutes) from timing out and reverting to its maximum boiler flow temperature when the computed target setpoint stays steady.
  - Keepalive-only refreshes do not overwrite `_pending_command` (preventing false `BOILER_COMMAND_TIMEOUT` warnings), never fire while `OFF` or in `HOLD_OFF`, arm cleanly after a Home Assistant restart when state already matches target, and immediately re-push the setpoint upon re-ignition via `ch_switch` after a pause longer than `45s`.
- **Entity `step` Quantization (`boiler/opentherm_backend.py`)**:
  - Added `_quantize_number_value()` to align outgoing numeric flow setpoints to the entity's reported `step` (and `min` offset, e.g. `step: 1` on EMS-ESP), eliminating redundant 10-second `number.set_value` writes on fractional targets while keeping 1-decimal precision when `step` is absent or invalid.
- **Regression Tests (`tests/test_issue26_opentherm_keepalive_and_step.py`)**:
  - Added 6 unit tests covering 45s keepalive on steady integer setpoints, post-restart arming, `step` quantization edge cases, OFF/HOLD_OFF silence, and `ch_switch` re-ignition (**625 passing tests**).

## [6.1.3] - 2026-12-26
### Maintenance Release: Fix Home Assistant 2026.12 / 2027.x Deprecation Warnings

- **Device Registry Lookup Migration (`const.py`, `__init__.py`, `config_flow/options_flow.py`)**:
  - Added `async_get_device_by_identifier_compat()` using `device_registry.async_get_device_by_identifier(identifier, config_entry_id)` (HA 2027.8+ API) with backward-compatible fallback for older Home Assistant cores and legacy test mocks.
  - Replaced both remaining `device_registry.async_get_device()` calls (legacy empty device cleanup on setup and zone device cleanup on removal).
- **Climate Native Temperature Property Migration (`const.py`, `boiler/plant_orchestrator.py`, `boiler/heat_pump_backend.py`, `calendar_manager.py`, `diagnostics.py`, `zone_controller.py`, `zone_manager.py`, `schedule/smart_return.py`)**:
  - Added `get_climate_current_temperature()` and `get_climate_target_temperature()` helpers reading `native_current_temperature` / `native_target_temperature` first (returning `None` immediately when the native property is `None`, without falling back to the deprecated properties on HA 2026.12+ / 2027.11) while preserving legacy fallback compatibility.
  - Replaced all direct reads of `.current_temperature` / `.target_temperature` on climate entity objects across plant arbitration, cooling dew-point calculation, calendar smart start, diagnostics, zone controller/manager, and smart return planner.
- **Regression Tests (`tests/test_ha_2027_deprecation_fixes.py`)**:
  - Added 4 regression tests using strict HA 2026.12+ / 2027.8+ stubs that raise if any deprecated API is accessed (619 passing tests).

## [6.1.2] - 2026-12-25
### Bugfix Release: Eliminate Redundant Split AC IR & HVAC Commands

- **Prevent Redundant `OFF` Commands on Split AC Units (`split/split_controller.py`)**:
  - Cold starts and integration reloads no longer send `climate.set_hvac_mode("off")` when the split entity in Home Assistant is already `"off"`; internal command cache is silently synchronized instead (fixes unwanted IR/buzzer beeps on SmartIR/Broadlink and Wi-Fi splits).
  - `evaluate_split_state()` now returns `(off, None, False)` when off, and `async_sync_split()` ignores target temperature changes while in `OFF` mode.
  - `set_local_manual_on(False)` skips sending `OFF` if the split is already `"off"` and shares the `COMMAND_MIN_INTERVAL_SEC` cooldown with `async_sync_split()` to prevent duplicate `OFF` calls while Home Assistant updates state.
- **Minimal Active Split Commands & Step Respect (`split/split_controller.py`)**:
  - Respects `target_temp_step` when present in the split entity's attributes and skips calls when both the real mode and rounded setpoint already match Home Assistant state.
  - Calls `climate.set_hvac_mode` only on actual mode transitions (avoiding double beeps on setpoint-only updates) and suppresses rapid duplicate active commands within `COMMAND_MIN_INTERVAL_SEC`.
- **Regression Tests (`tests/test_split_failsafe.py`)**:
  - Added 5 unit tests covering cold-start already-`off`, target changes while `off`, deduplicated `set_local_manual_on(False)`, `target_temp_step` rounding + setpoint-only updates, and cooldown suppression (615 passing tests).

## [6.1.1] - 2026-12-25
### Bugfix Release: Automatic Summer Card Filtering & Clean Zone Titles

- **Automatic Summer Card Filtering (`dashboard_strategy.js`, `dial_card.js`, `button_card.js`, `02_helpers.js`)**:
  - Enabled `hide_if_cannot_cool` by default in both the auto-generated dashboard strategy (`custom:multizone-thermostat-dashboard`) and standalone Dial/Button cards, so rooms without cooling capabilities (`can_cool: false`, e.g. heating-only radiator zones) automatically hide when switching Master to Cooling (`cool`) mode.
  - Users who prefer to keep all rooms visible or minimized in summer can still explicitly set `hide_if_cannot_cool: false` or `minimize_if_cannot_cool: true` (in card YAML, visual editor, or dashboard strategy config).
  - Added localized Italian entity-id matching (`modalita_operativa_master`) to `findMasterOperationModeEntity()` for faster seasonal mode discovery.
- **Fixed Duplicated Zone Titles on Home Assistant 2026.12 (`climate.py`, `02_helpers.js`, cards & strategy)**:
  - Migrated `MultizoneVirtualThermostat` to `_attr_has_entity_name = True` with `_attr_name = None` (preserving existing `unique_id` and `entity_id`), eliminating `"Zona <Room> Zone <Room>"` name duplication caused by combining the zone device name (`Zona <Room>`) with the legacy `"Zone <Room>"` entity name.
  - Exposed clean `"zone_name"` in climate `extra_state_attributes` and added a shared `cleanZoneTitle()` helper across Dial, Button, Zone Energy, Scheduler, Telemetry, and Auto-Dashboard cards.

## [6.1.0] - 2026-12-25
### Major Stable Release: Hybrid Plant, Cooling, Solar, Dual-Track PID & New Official Logo

Promotes the full `v6.1.0-beta` cycle (through `v6.1.0-beta.36`) to stable `v6.1.0`, including pre-release real-world production audit fixes and the new official brand logo.

- **Hybrid Bivalent Central Plant (`boiler/plant_orchestrator.py`, `boiler/heat_pump_backend.py`)**:
  - Arbitrates between Gas Boiler and Central Hydronic Heat Pump across 7 priority modes (`auto`, `hybrid`, `combined`, `electric_only`, `gas_only`, `gas_priority`, `electric_priority`).
- **Four-Season Dual-Track Cooling & Heating Engine (`zone_controller.py`, `autotune.py`, `climate.py`)**:
  - Independent winter/summer preset memories, dual-track PID & autotuning loops, indoor dew-point anti-condensation protection, and automatic summer card filtering.
- **Room Split AC Integration (`split/split_controller.py`)**:
  - Per-zone split units with ceiling sensor offset compensation, Quick Heat Boost, solar priority, and automatic hydronic decoupling.
- **Off-Grid & Solar Self-Consumption (`energy/energy_manager.py`)**:
  - Inverter anti-clipping, battery discharge safeguard, night SoC reserve, and EMHASS / Predbat bridge.
- **Flexible Zone Roles & UFH Smart PID Profile**:
  - Support for `hydronic`, `diagnostic_only`, and `independent` zone roles alongside the dedicated Underfloor Heating (UFH) Smart PID autotuning profile.
- **Valve Hold Sync, PWM Anti-Chattering & Pre-Stable Real-World Audit Fixes**:
  - Unified `HOLD_ON` / `HOLD_OFF` valve synchronization across Relay, OpenTherm, and Heat Pump backends to prevent hydraulic deadheading, plus immediate pre-ignition switch-zone opening.
  - Peak-zone hysteresis, relay cold-open guard, and PWM OFF-phase cooldown retention across transient `0%` overshoot dips.
  - Window bypass resilience across temporary `unavailable` / `unknown` sensor states.
  - Weekly autotuning & guardrail monitoring paused while zones/Master are `OFF` (with full state persistence).
  - TRV-only overshoot `idle` reporting, stale large offset (`>= 1.0 °C`) recentering while `OFF`, `90s` startup boot grace period before TRV safety fallback, and zeroed stale PID diagnostics when `OFF`.
- **Home Assistant 2026.12 Compatibility & New Official Brand Logo**:
  - Migrated `MultizoneVirtualThermostat` to `_attr_native_temperature_unit`, `native_current_temperature`, and `native_target_temperature` with automatic backwards-compatible fallback for older HA releases.
  - Installed the new official brand logo and icons locally under `custom_components/multizone_thermostat/brand/`.
- **UI, Telemetry Studio & Automated Tests**:
  - 6-language UI & auto-dashboards (`EN`, `IT`, `ES`, `FR`, `DE`, `RU`), zero-dependency SVG Telemetry Studio, and **608 passing automated tests**.

## [6.1.0-beta.36] - 2026-12-24
### Fix: Pre-Stable Real-World Audit — Relay/HP Valve Hold Sync, PWM Cooldown, Window Guard & HA 2026.12 Compatibility
- **Relay Boiler & Central Heat Pump `HOLD_ON` / `HOLD_OFF` Valve Sync + Pre-Ignition Opening (`boiler/relay_backend.py`, `boiler/heat_pump_backend.py`, `sync_manager.py`)**:
  - Exposed `is_in_hold_on` and `is_in_hold_off` on `RelayBoilerBackend` and `CentralHeatPumpBackend` and generalized `ZoneSyncManager` via `_get_central_plant_hold_state()` so open hydronic zone switches remain open during `min_cycle_on` holds (eliminating deadheading on Relay and Heat Pump plants as well as OpenTherm) and stay closed during `HOLD_OFF`.
  - `RelayBoilerBackend` now triggers an immediate switch-zone PWM tick before turning on the boiler relay, eliminating the up-to-10s boiler-before-valve startup lag, and resets the boiler PWM cooldown cleanly in `async_emergency_off()`.
- **Anti-Flapping Valve Hysteresis & PWM OFF-Phase Cooldown Retention (`sync_manager.py`, `pwm_engine.py`)**:
  - Added hysteresis (`5%` exit / `2%` entry) and a cold-open guard while the relay boiler is in its OFF pause, eliminating short 10s valve flaps when two zones have similar demand.
  - `PWMEngine` now retains its proportional OFF-phase cooldown across transient `0%` overshoot dips (preventing repeated short cycles on low ~5% residual demand), with a dedicated `reset()` method for clean Master OFF resets.
- **Window Sensor `unavailable` / `unknown` Resilience (`zone_manager.py`)**:
  - Temporary `unavailable` / `unknown` states on window contact sensors (e.g. Zigbee2MQTT/HA restarts) no longer cancel active window bypass; only confirmed `"off"` restores the zone.
- **Home Assistant 2026.12 / 2027.11 Deprecation Compatibility (`climate.py`, `boiler/plant_orchestrator.py`)**:
  - Migrated `MultizoneVirtualThermostat` to `_attr_native_temperature_unit`, `native_current_temperature`, and `native_target_temperature` with automatic backwards-compatible fallback for older HA versions, removing HA 2026.12 startup deprecation warnings.
- **Weekly Autotuning & Guardrail Paused While OFF (`autotune.py`, `zone_controller.py`)**:
  - Weekly EMA updates and guardrail monitoring expiration no longer trigger while the zone/Master is `OFF` or bypassed (`allow_weekly_update=False`), and the beta `else:` branch now persists autotuner state whenever `needs_save` is set.
- **TRV `hvac_action` Overshoot, Stale Offset Recentering & Startup Grace (`climate.py`, `sync_manager.py`)**:
  - TRV-only zones above target with tiny residual integral demand (`< 5%`) and idle physical TRVs now report `idle` instead of `heating`.
  - Periodic offset calibration heartbeat now re-centers large leftover offsets (`>= 1.0 °C`) even when the TRV is `OFF`, preventing cold-room temperature skew after radiator shutdown.
  - Added a `90s` startup boot grace period before activating external-sensor TRV safety fallback when HA/MQTT entities are still coming online.
- **Clean Demand Telemetry While OFF (`zone_controller.py`)**:
  - Zeroed stale PID diagnostic terms (`p_term`, `i_term`, `d_term`, `integral_accumulator`, `error`, `raw_output`, `clamped_output`) on zone demand sensors when `control_mode` is `off`, `bypass`, or `sensor_fault`.
- **Automated Tests**:
  - Added `tests/test_pre_release_audit_fixes_beta36.py` (`608 passed`).

## [6.1.0-beta.35] - 2026-12-10
### Fix: OpenTherm Valve Sync During Hold, Multi-Device Discovery Guard & UI Clarity (#22)
- **OpenTherm `HOLD_ON` / `HOLD_OFF` ↔ Zone Switch PWM Sync (`boiler/opentherm_backend.py`, `sync_manager.py`) (#22)**:
  - Exposed `is_in_hold_on` and `is_in_hold_off` properties on `OpenThermBoilerBackend`.
  - Hydronic zone switches now stay open while OpenTherm is locked in `HOLD_ON` (preventing boiler deadheading against closed manifold valves), and stay closed while OpenTherm is locked in `HOLD_OFF` (avoiding out-of-phase valve cycling while the boiler is off), while still honoring Frost / Anti-Seize overrides and leaving `independent` zone roles unaffected.
- **Multi-Device OpenTherm Auto-Discovery Guard (`plant_diagnostics/anomalies.py`) (#22)**:
  - Narrowed the `config_entry_id` fallback scan so sensors on other devices under the same gateway integration (e.g. Wiren Board domestic water pressure sensors) are ignored unless they carry a boiler/OpenTherm naming hint, while preserving same-device and EMS-ESP `boiler_*` discovery.
- **UI Clarity & `Min Cycle OFF` Range (`config_flow/options_flow.py`, `strings.json`, `translations/*.json`, `number.py`) (#22)**:
  - Renamed `edit_weather_comp` to *Configure Outdoor Temperature Sensor* across all 6 languages and noted that the heating curve slope is adjusted via `Weather Curve` on `Master Control`.
  - Added an `emitter_type` hint across all 6 languages reminding users with Underfloor Heating + mixing valve (boiler > 40 °C) to enable *Mixing valve present* under Boiler / OpenTherm settings.
  - Extended `Min Cycle OFF` upper limit from `60` to `120` minutes for high-inertia / non-condensing setups.
- **Roadmap (`ROADMAP.md`)**:
  - Recorded Issue #22 requests (Manifolds / Hydraulic Nodes, 0–10V mixing valve cascade PID with supply/return sensors, and ΔT variable-speed pump modulation) under Phase 12 for post-v6.1.0 evaluation.
- **Automated Tests**:
  - Added `tests/test_issue22_opentherm_valve_sync_and_discovery.py` (`599 passed`).

## [6.1.0-beta.34] - 2026-12-06
### Fix: Anti-Frost Infinite Event Loop (#25) & Warning Deduplication
- **Prevent Self-Triggered Climate State Event Loops (`listener_manager.py`) (#25)**:
  - `async_on_climate_state_changed()` now ignores `state_changed` events where neither `state` nor relevant control input attributes (`current_temperature`, `temperature`, `preset_mode`, `zone_mode`, `master_hvac_mode`, `safety_fallback_active`, temperature unit) changed, preventing output-only attribute updates (e.g. `hvac_action`) from re-triggering the control loop.
- **Anti-Frost Demand Priority in ZoneController (`zone_controller.py`) (#25)**:
  - `ZoneController.async_update_zone()` now checks `is_zone_in_frost_emergency()` before zeroing demand on missing/faulty temperature sensors, DHW pauses, OFF mode, or sub-100% PID output, keeping demand stably at `100%` (`control_mode = "frost_emergency"`) instead of oscillating `100% ↔ 0%` against `FrostManager`.
- **Frost Warning Deduplication (`safety/frost.py`) (#25)**:
  - `FrostManager` now logs both the outdoor-fallback frost warning and the Anti-Frost emergency warning once on entry per zone, resetting the latches when the zone exits frost emergency or Anti-Frost is disabled.
- **Automated Tests**:
  - Added `tests/test_issue25_frost_loop_fix.py` (`594 passed`).

## [6.1.0-beta.33] - 2026-12-05
### Fix: Relay Boiler / Zone Valve PWM Sync & Overshoot Fast-Close
- **❤️ Special Thanks**:
  - A huge thank you to **macleanj** for being the very first supporter to donate to this project! Your support means a lot and helps keep Multizone Thermostat growing. ☕🙏
- **Relay Boiler & Zone Switch PWM Synchronization (`sync_manager.py`, `pwm_engine.py`)**:
  - Enabled `phase_locked=True` on `ZoneSyncManager._local_pwm` and synced its cycle period with `RelayBoilerBackend`'s adaptive `pwm_interval`, eliminating out-of-phase double-PWM chopping that could starve switch-controlled rooms below setpoint (leaving modulating plants and `independent` zone roles uncoupled).
  - Peak / co-peak switch zones driving a relay boiler now remain continuously open while the relay boiler itself modulates at their demand (above the trickle floor), delivering the exact requested duty cycle and preventing pump deadheading.
  - Sub-peak switch zones defer opening during a relay boiler's OFF pause and align their ON window to the boiler's ON window.
- **Overshoot Fast-Close for Switch Zones (`sync_manager.py`, `climate.py`)**:
  - Switch zones that exceed setpoint (`±0.05 °C` in heat/cool) with low residual demand (`< 25%`) now close promptly after a `60s` anti-chatter floor instead of being held open for the full boiler `min_cycle_on` (while still protecting against deadheading if the zone is the sole peak zone on a locked firing boiler), and suppress re-opening while already over target.
- **Switch-Only `hvac_action` & Demand Telemetry Fixes (`climate.py`, `zone_controller.py`)**:
  - Switch-only zones now report `idle` when their valve is closed on negligible trickle demand (below `PWMEngine.min_effective_demand()`) or residual low demand while overshooting.
  - Fixed `ZoneController.get_zone_demand_attributes()` to read `pwm_output_on` from `_sync_manager.local_pwm_state`.
- **Automated Tests**:
  - Added `tests/test_relay_pwm_sync_and_overshoot_fixes.py` (`591 passed`).

## [6.1.0-beta.32] - 2026-12-05
### Fix: OpenTherm `unknown` Recovery (#23), TRV Disabled-Calibration Sync (#24) & Scheduler Card i18n
- **OpenTherm Gateway `unknown` State Recovery (`boiler/opentherm_backend.py`) (#23)**:
  - Proceed with setpoint/mode updates (`number.set_value`, `climate.set_temperature`/`set_hvac_mode`, `water_heater.turn_on`) and `ch_switch` commands when the OpenTherm entity recovers in `"unknown"` state after a gateway restart, while still skipping truly `"unavailable"` entities.
- **TRV Direct Setpoint Sync with Calibration Disabled (`sync_manager.py`) (#24)**:
  - Prevented virtual setpoint offset compensation (`trv_curr - master_curr`) from shifting TRV targets in `Standard (direct setpoint)` mode when `TRV Calibration Mode` is set to `Disabled`, while preserving bounded overdrive in `Demand-Driven` mode; recorded `_pending_trv_targets` before dispatching `climate.set_temperature`.
- **Frontend Card 6-Language i18n (`frontend/src/`, rebuilt bundles & `docs/`)**:
  - Replaced remaining hardcoded Italian strings across the Scheduler time-slot editor modal (`openSlotModal`), baseline selector, and preset matrix badges (`it`, `en`, `ru`, `fr`, `de`, `es`).
- **Automated Tests**:
  - Added `tests/test_issues_23_24_ot_unknown_and_trv_sync.py` (`583 passed`).

## [6.1.0-beta.31] - 2026-12-03
### Feat & Fix: OpenTherm Anti-Short-Cycling & Underfloor Heating (UFH) Smart PID Autotuner Profile (#22)
- **OpenTherm Anti-Short-Cycling (`boiler/opentherm_backend.py`, `plant_factory.py`)**:
  - Wired `Min Cycle ON` / `Min Cycle OFF` cycle dwell protection (`HOLD_ON` at minimum flow temperature, `HOLD_OFF` dwell) on `OFF <-> ON` transitions while keeping continuous water temperature modulation unrestricted while firing.
  - Preserved immediate overrides for `frost_emergency`, `Anti-Seize`, `is_dhw_active`, and `async_emergency_off()`.
- **Underfloor Heating (UFH) Smart PID Autotuner Profile (`autotune.py`, `zone_controller.py`)**:
  - Added a dedicated calm SIMC profile for zones configured with `emitter_type: underfloor` (`tau_c = 3.5×L` min `1200s`, `Kp ≤ 60.0`, `Ti ≥ 2400s`, `Ki ≤ 0.02`, including weekly EMA cap enforcement), preventing radiator-like gain spikes and integral windup on high-inertia concrete slabs.
  - Radiators and fan coils continue using their standard SIMC bounds alongside the existing 30-minute UFH valve PWM (`sync_manager.py`) and 25–40 °C `FlowCurve` (`boiler/flow_curve.py`).
- **Automated Tests**:
  - Added `tests/test_opentherm_anti_short_cycle.py` and `tests/test_ufh_autotune_profile.py` (`576 passed`).

## [6.1.0-beta.30] - 2026-12-03
### Fix: Comprehensive Codebase, Heat Pump, Safety, Diagnostics, Schedule & Frontend Audit
- **Control Loop, Thermal Math, PWM, CoolingPolicy & ZoneController (`thermal_model.py`, `pwm_engine.py`, `cooling_policy.py`, `zone_controller.py`, `coordinator.py`)**:
  - Expanded `_cooling_window_history` / `_cooling_outdoor_samples` retention (`maxlen=360` with 60s / 0.05 °C throttling) so 90-minute passive cooling windows no longer evict early samples and stall on `Learning...`; evaluated `k_loss` consistency before raw-rate outlier rejection.
  - Fixed `PWMEngine` `phase_locked=True` `min_on` violation on cold start and cycle rollover.
  - Added `CoolingPolicy.can_zone_hydronic_cool()`, prioritized `ThermalObserver` in `get_zone_cooling_rate()`, guarded `_get_solar_offset()` under `GAS_ONLY`/`GAS`, bypassed `bypass` during frost/anti-seize, kept Split AC active during DHW, isolated cross-mode `HEAT`/`COOL` & non-hydronic cooling demand, aborted initial learning on `window_open`/OFF/season change, and fed `effective_conditioning` to `ThermalObserver`.
- **Backends, PlantDecision, Aggregator, Safety, Energy, Split & Sync (`boiler/`, `demand_aggregator.py`, `safety/`, `energy/`, `split/`, `master_controller.py`, `sync_manager.py`, `climate.py`)**:
  - Fixed OpenTherm safe `number` OFF-clamping in °F and offline `ch_switch` turn-off when OpenTherm entity is unavailable while `ch_switch` is `on`.
  - Added `CentralHeatPumpBackend` `_current_running_mode` / `_running_state_synced` tracking (preventing numeric `number` states from faking `heat`), `HEAT <-> COOL` compressor reversal dwell, frost/anti-seize `valve_delay` bypass, and unavailable HP handling.
  - Enforced strict `GAS_ONLY` and `ELECTRIC_ONLY` rules in `PlantDecision`, refreshed zones on DHW `True -> False` transitions & `async_tick`, fixed `_is_gas_boiler_confirmed_on`, and removed unguarded `solar_boost` in cooling.
  - Filtered central-plant zones in `DemandAggregator`, saved/restored frost targets & modes, excluded central-plant zones from frost/hydronic anomalies, added `EnergyManager` SoC blip caching + `async_call_later` expiry timers with unload cleanup, validated live state in `SplitZoneManager.async_sync_split`, preserved frost zones on Master OFF, and added `_is_safety_open_override()` + COOL OFF-echo guard in `ZoneSyncManager`.
- **HA Entities, Aliases & Diagnostics (`coordinator.py`, `sensor.py`, `select.py`, `__init__.py`, `zone_manager.py`, `plant_diagnostics/`)**:
  - Added `get_real_entity_id()`, fixed `MultizoneMasterDemandSensor` (`weather_sensor_id`, °F conversion, `energy_manager.get_battery_soc()`) and `ThermalSensorBase` listener for `diagnostic_only` `temp_sensor`.
  - Fixed `ANOMALY_OVERSHOOT` via `last_heating_target`, skipped hydronic anomalies for `independent` zones, skipped `diagnostic_only` zones in global preset / schedule evaluation, and restored StorageManager-first / scheduler-first selects.
- **Schedule, Routines, Storage, Options Flow & Services (`schedule/`, `routine_manager.py`, `storage/storage_manager.py`, `config_flow/options_flow.py`, `__init__.py`)**:
  - Fixed Smart Return `sr_zones` completion when `scheduler_enabled=False` without mutating presets, persisted `async_clear_manual_override`, validated Predictive Smart Start cached targets/modes, updated `_last_known_presence` when geofencing is OFF + added overnight `sleep -> pre_night` return, added corrupt JSON load recovery + deadline-aware save debouncing, validated `CONF_HEAT_PUMP_ENTITY` & cleaned role entities in `trv_calibration_edit`, applied live targets on `set_preset_temperature`, and raised `ServiceValidationError` on invalid `arrival_time`/profile duplication.
- **Frontend Cards & 6-Language i18n (`frontend/src/`, rebuilt bundles & `docs/`)**:
  - Fixed `chart_engine.js` null config guard and `telemetry_card.js` 2-panel `diagnostic_only` support + Fahrenheit conversion accuracy; added `dial_card.js` zero-rect `NaN` guard & dynamic `getTempUnit`; escaped `button_card.js` errors; fixed `scheduler_card.js` `openPresetModal` CSS classes; enforced `zone_energy_card.js` PID upper bounds & error display; added all 9 missing translation keys across all 6 languages (`en`, `it`, `de`, `es`, `fr`, `ru`).
- **Automated Tests**:
  - Added `tests/test_audit_fixes_v6_1_0_beta30.py` (`571 passed`).

## [6.1.0-beta.29] - 2026-12-02
### Feat: Optional Manual OpenTherm Telemetry Sensor Overrides (Preserving Auto-Discovery)
- **Manual OpenTherm Sensor Overrides (`const.py`, `plant_config.py`, `coordinator.py`, `plant_diagnostics/anomalies.py`)**:
  - Added 6 optional explicit override fields alongside `dhw_active_sensor`:
    - `opentherm_flow_temp_sensor` (Flow / boiler temperature, with unit conversion to °C)
    - `opentherm_return_temp_sensor` (Return water temperature, with unit conversion to °C)
    - `opentherm_pressure_sensor` (Water pressure, normalized to bar)
    - `opentherm_modulation_sensor` (Burner modulation %)
    - `opentherm_flame_sensor` (Burner flame active state)
    - `opentherm_fault_sensor` (Boiler fault/error state or code, respecting non-fault filtering)
  - Auto-discovery from OpenTherm attributes and Entity Registry companion entities remains the default whenever any field is left blank; configured overrides take highest priority per metric.
- **UI Config & Options Flow + 6-Language Translations (`config_flow/`, `strings.json`, `translations/*.json`)**:
  - Added a collapsible **Manual OpenTherm Telemetry Sensors (Optional)** (`opentherm_sensors`) section in both initial OpenTherm setup and Options → OpenTherm Setup across `en`, `it`, `de`, `es`, `fr`, and `ru`.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_1_0_beta29.py` (`555 passed`).

## [6.1.0-beta.28] - 2026-12-02
### Fix: PID Integral Unwind on Slight Overshoot (#21) & OpenTherm Non-Fault State Filtering
- **PID Lower-Bound Anti-Windup Unwind (`pid.py`)**:
  - Updated lower-bound anti-windup condition from `pre_output <= out_min and delta_i < 0` to require `self._integral <= min_i`, allowing positive steady-state `integral > 0` to unwind cleanly back toward `0.0` during minor overshoots (e.g. `+0.1 °C` above target where `P + I <= 0`) without inducing negative windup.
- **OpenTherm Empty & Benign Fault State Filtering (`plant_diagnostics/anomalies.py`)**:
  - Normalized and filtered empty/whitespace strings (`""`, `"   "`) and benign status strings (`"0.0"`, `"no error"`, `"no_fault"`, `"normal"`, `"clear"`, `"healthy"`, etc.) on both direct attributes and discovered companion fault/error entities, preventing false `OpenTherm generator fault alarm (Code: )` alerts.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_1_0_beta28.py` covering both fixes (`550 passed`).

## [6.1.0-beta.27] - 2026-12-01
### Fix: Relay Runtime Tracking on Master OFF, In-Flight Cycle Hold Guards & Autotuner Min Cycle Duration
- **Boiler 24h Runtime Tracking on Master OFF (`boiler/relay_backend.py`)**:
  - Updated `RelayBoilerBackend.async_emergency_off()` to close `diag.record_boiler_state(False)` (and reset `_last_known_boiler_on` / pending OFF command) once the boiler switch confirms `off`, preventing `Boiler Daily Runtime (24h)` from climbing to `24.0 h` when Master is turned OFF while firing.
- **Prevent False `HOLD_OFF` / `HOLD_ON` on Concurrent Zone Ticks (`boiler/relay_backend.py`)**:
  - Skipped redundant `min_cycle_off` / `min_cycle_on` hold transitions in `RelayBoilerBackend.async_update()` while a matching `"on"` or `"off"` command is already in flight awaiting HA switch confirmation.
- **Autotuner Minimum Cycle Duration (`autotune.py`)**:
  - Raised the fallback minimum cycle duration in `PassiveAutotuneObserver._analyze_reaction_curve()` from `60s` to `MIN_CYCLE_DURATION_SECONDS = 180s` so ultra-short runs truncated by manual shutoff do not pollute learned PID gains.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_1_0_beta27.py` covering all three fixes (`548 passed`).

## [6.1.0-beta.26] - 2026-12-01
### Feat & Fix: DHW Bumpless Integrator Hold (#21)
- **DHW Bumpless Integrator Hold (`pid_wrapper.py`, `zone_controller.py`)**:
  - Short Domestic Hot Water (DHW / ACS) draws (`<= 15 min` / `900s`) now hold the zone PID's steady-state `integral` across the pause while still clearing `dt` and derivative history (`clear_samples(preserve_integral=True)`), preventing demand from collapsing down to `P`-only (`e.g. 41% -> 6%`) after a brief hot water tap.
  - Prolonged DHW cycles (`> 15 min`), unknown start durations, or zones whose room temperature reached or exceeded `target` during the DHW pause still reset `integral = 0.0` cleanly on resumption, and out-of-range/non-finite integrals are clamped/reset safely.
- **Automated Tests**:
  - Updated `tests/test_dhw_pid_reset.py` with bumpless short-DHW hold and post-DHW target-reached integral reset tests (`545 passed`).

## [6.1.0-beta.25] - 2026-12-01
### Fix: Hysteresis Learning Stop Target, TRV Drift Offset Sync, OpenTherm Discovery & Underfloor Learning Thresholds
- **Hysteresis Learning Stop Threshold (`zone_controller.py`)**:
  - Stopped active heating demand cleanly at `target` (and cooling demand at `effective_target`) during hysteresis/autotuning learning instead of `max(target, effective_target + 0.3)` (`effective_target - 0.3` in cooling), eliminating active heating above setpoint.
- **TRV Offset Calibration on Thermal Drift (`sync_manager.py`, `climate.py`)**:
  - Re-evaluates TRV `offset` calibration in both `_async_on_trv_changed` (via `async_sync_trv_offset_on_drift`) when the TRV's internal `current_temperature` drifts and the periodic `async_external_temp_heartbeat`, respecting existing deadband (`0.25 °C`), cooldown (`180s`), settle window, and Matter anti-ratchet protections.
- **OpenTherm Companion Sensor Discovery with Explicit DHW Sensor (`plant_diagnostics/anomalies.py`)**:
  - Always runs companion device/config-entry sensor discovery (`water_pressure`, `return_temperature`, `modulation_level`, `flame_active`, `fault_code`) when `opentherm_entity` is set, even if an explicit `dhw_active_sensor` is configured or DHW is active, while keeping explicit `dhw_active_sensor` authoritative over auto-discovered DHW flags.
- **Underfloor & High-Insulation Slow Cooling Learning (`thermal_model.py`, `plant_diagnostics/efficiency.py`)**:
  - Added a slow-cooling window (`MIN_SLOW_COOLING_WINDOW_SECONDS = 5400s`, `MIN_SLOW_COOLING_DELTA_C = 0.15 °C`) in `ThermalObserver` and aligned diagnostic thresholds (`cooling_rate >= 0.02 °C/h`, `heating_rate >= 0.05 °C/h`, `delta_t >= 5.0 °C`) in `efficiency.py` so radiant floor and well-insulated zones exit `"Learning..."` reliably.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_1_0_beta25.py` covering all four fixes (`543 passed`).

## [6.1.0-beta.24] - 2026-11-30
### Feat: Flexible Zone Roles (`hydronic`, `diagnostic_only`, `independent`) & Bilingual Documentation
- **Per-Zone `zone_role` Support (`hydronic` | `diagnostic_only` | `independent`)**:
  - **`hydronic`** *(default)*: Standard central boiler / heat pump zone.
  - **`diagnostic_only`**: Sensor-only passive diagnostic rooms (requires `temp_sensor`, allows 0 actuators, skips TRV calibration step). Creates no `climate.*`, `select`, `switch`, `number`, `button`, or `demand`/`autotune` entities and is excluded from central plant aggregation and scheduling, while running `ThermalObserver` (`cooling_rate`, Newton `k_loss`, Energy Class, Thermal Retention Time) via `ZoneController.update_diagnostic_zone()` and sensor/battery/timeout supervision via `evaluate_zone_anomalies()`. Upgradable anytime in Options Flow while preserving learned `thermal_models` (with automatic registry cleanup on downgrade).
  - **`independent`**: Standalone zones with full `climate.*`, PID, and Weekly Scheduler support, excluded from `select.*_mode` and central plant `DemandAggregator` / boiler backends.
- **Config Flow, Options Flow & 6-Language Parity**:
  - Added `CONF_ZONE_ROLE` schema/validator handling and localized keys across `strings.json` and all 6 translation files (`en`, `it`, `ru`, `fr`, `de`, `es`).
- **Frontend Lovelace Cards & Auto-Dashboards (`zone_energy_card.js`, `telemetry_card.js`, `dashboard_strategy.js`, `01_translations.js`)**:
  - Updated `ZoneEnergyCard`, `TelemetryCard`, and `generateDiagnosticView` to auto-discover `diagnostic_only` zones from `sensor.*` (`zone_role`, `zone_id`, `temp_sensor`), show read-only role badges, adapt charts to a 2-panel sensor/cooling layout, and display non-clickable Independent badges for `independent` zones; rebuilt production bundles (`544.3 KB`).
- **Bilingual Wiki (`EN`/`IT`), `README.md` & `ROADMAP.md`**:
  - Documented Zone Roles across `setup_wizard`, `entities_services`, `cards_guide`, `diagnostics_safety`, `README.md`, and `ROADMAP.md`, plus PID Overshoot Integral Bleed in `algorithms_tuning`.
- **Automated Tests**:
  - Added `tests/test_zone_roles.py` covering validation, Config/Options Flow lifecycle & registry cleanup, platform entity filtering, `DemandAggregator` isolation, `update_diagnostic_zone()`, anomaly evaluation, and frontend bundle markers (`538 passed`).

## [6.1.0-beta.23] - 2026-11-30
### Fix: PID Overshoot Integral Bleed, Scheduler Save Feedback & Sensor Reporting Docs
- **PID Overshoot Integral Bleed (`pid.py`)**:
  - Added exponential integral bleed (`OVERSHOOT_BLEED_MIN_THRESHOLD = 0.15 °C`, `OVERSHOOT_BLEED_TAU = 120s`, `OVERSHOOT_BLEED_MIN_TAU = 30s`) when room temperature exceeds target beyond `hot_tolerance` (`error <= -bleed_threshold`) with positive integral, clearing windup cleanly in both heating and cooling modes without disturbing steady-state holding around the setpoint.
- **Scheduler Card Save Confirmation & Error Toast (`scheduler_card.js`, `01_translations.js`)**:
  - Added `try/catch` error handling and localized save confirmation/error toast banners (`sched_save_ok` / `sched_save_err`) across all 6 languages (`it`, `en`, `ru`, `fr`, `de`, `es`), with optimistic local cache rollback if `save_schedule_profile` fails.
- **Documentation (`docs/wiki/*`)**:
  - Added FAQ #11, troubleshooting row, and Setup Wizard tip (EN/IT) explaining how to tune wireless/battery temperature sensor reporting intervals (`<= 0.2 °C`, `10–15 min` max interval).
- **Automated Tests**:
  - Added `tests/test_pid_overshoot_bleed.py` covering overshoot bleed, cooling symmetry, `dt`-invariance, steady-state preservation, and Scheduler Card bundle verification.

## [6.1.0-beta.22] - 2026-11-28
### Feat: Dedicated Adaptive Telemetry & Charts Subview, Support Snapshot & 4-Dashboard Live Simulator
- **Dedicated `telemetria` Subview & Auto-Discovered `multizone-thermostat-telemetry-card` (`chart_engine.js`, `telemetry_card.js`, `dashboard_strategy.js`)**:
  - Added a dedicated full-screen **2×2 interactive SVG Charts & Telemetry** subview (`path: "telemetria"`) and standalone view strategy (`ll-strategy-view-multizone-thermostat-telemetry`) with **100% auto-discovery** and zero external HACS/ApexCharts dependencies.
  - Queries Home Assistant's native Recorder history (`history/history_during_period` across `6h`, `24h`, `48h`, `7d`) with 60-second caching, smooth downsampling, hover/touch crosshair tooltips, and automatic `°C`/`°F` conversion.
  - **Adaptive Plant Charts**: Automatically switches graphs based on `boiler_type` (`opentherm` Flow/Return/Condensing `55 °C`/Modulation/DHW + Boiler `ΔT`; `relay` `Master Demand` + single-pulse PWM ON/OFF + `cycles/h`; `heat_pump` Demand/Outdoor + Battery SoC/Solar Boost; `centralized` Demand + runtime) paired with a **Zone Contributions vs Master Demand** chart.
  - **Adaptive Zone Charts**: Shows Temperature/Setpoint/Actuator (plus `window_open` shaded bands and PWM ON/OFF steps), 7-day physical thermal model (`Heating Rate`, `Cooling Rate`, `Thermal Inertia`, `k_loss`), live **`P / I / D / Weather FF`** breakdown (or `Error ΔT` vs `±0.3 °C` Hysteresis band), and live output-balance horizontal bars.
  - **One-Click `📋 Copy Support Snapshot`**: Copies a clean diagnostic summary of plant and zone telemetry, PID gains, P/I/D terms, guardrail status, and thermal rates directly to clipboard for fast troubleshooting.
- **Navigation, Fallback Modal & 6-Language Parity (`plant_card.js`, `zone_energy_card.js`, `summary_cards.js`, `01_translations.js`)**:
  - Added **Charts & Telemetry** action button on `PlantCard` and quick **Charts** button on every `ZoneEnergyCard` (pre-selecting that zone), with seamless modal fallback for users running custom dashboards.
  - Added 34 new translation keys (`tel_*`) across all 6 locales (`it`, `en`, `ru`, `fr`, `de`, `es`) with 100% key parity and rebuilt Lovelace bundles (`532.8 KB`).
- **Lightweight Backend Telemetry Attributes (`sensor.py`, `zone_controller.py`)**:
  - Exposed `boiler_type`, `boiler_active`, `is_bivalent`, `flow_temp`, `return_temp`, `modulation_level`, `water_pressure`, `condensing_optimal`, `flame_active`, `outdoor_temp`, `solar_boost_active`, and `battery_soc` on `MultizoneMasterDemandSensor`.
  - Exposed `actuator_type`, `pwm_output_on`, `k_loss`, and `hysteresis_cold_tol` / `hysteresis_hot_tol` on `DemandSensor`.
- **4-Dashboard Live Simulator & Documentation (`docs/simulator.html`, `docs/wiki/*`)**:
  - Upgraded the official interactive simulator to 4 dashboards with simulated WS Recorder history and a backend switcher (`OpenTherm`, `Relay PWM`, `Heat Pump + PV`, `Centralized`), and updated all bilingual Wiki pages, `README.md`, and `ROADMAP.md`.
- **Automated Tests**:
  - Added `tests/test_telemetry_card_and_attrs.py` (524 tests passing, bundle `--check` passing).
- **PWM Cold-Start Fix (`pwm_engine.py`)**:
  - Fixed `PWMEngine(phase_locked=True)` cold-start transitions (`0 -> >0` demand) so fresh heating requests occurring in the second half of a grid window start immediately instead of skipping the first ON pulse.

## [6.1.0-beta.21] - 2026-11-28
### Fix & Upgrade: SIMC Autotuner, Sensorless Thermal Model, Anti-Chattering PWM & Live PID Demand Telemetry
- **SIMC Autotuner, OLS Reaction Curve & Weekly EMA Guardrail (`autotune.py`, `zone_controller.py`, `sensor.py`)**:
  - Upgraded FOPDT gain synthesis from aggressive Ziegler-Nichols (`120 / (R * L)`) to comfort-tuned **SIMC (Skogestad IMC)** (`tau_c = max(2 * L, 600s)`, bounded `Kp` `[10, 500]`, `Ti = max(900s, 4 * (tau_c + L))`, `Td = min(60s, 0.25 * L)`).
  - Upgraded reaction-curve slope extraction to Ordinary Least Squares (OLS) linear regression over sliding `>= 180s` windows (`>= 3` samples), falling back cleanly on sparse windows.
  - Added automatic weekly EMA overshoot guardrail & rollback: snapshots `pre_kp/ki/kd` before weekly drift updates, tracks the next `GUARDRAIL_MIN_CYCLES = 2` post-shutdown overshoot peaks via `record_overshoot()`, and automatically reverts gains (`weekly_guardrail_status = "reverted"` on `AutotuneSensor`) if post-update overshoot exceeds `0.45 °C` and degrades by `> +0.25 °C` vs baseline (expires after `7` days; cancels on manual override).
- **Sensorless `ThermalObserver` Hardening & Weather-Invariant Newton `k_loss` (`thermal_model.py`, `zone_controller.py`, `plant_diagnostics/efficiency.py`)**:
  - Excluded open-window periods (both window manager state and configured `CONF_ZONE_WINDOW_SENSOR`) from thermal learning and autotuner ramps, and prevented active heating from touching `weather_sensor_id` when `weather_curve == 0.0`.
  - Enforced quiet passive cooling windows (`MIN_COOLING_WINDOW_SECONDS = 1800s`, `MIN_COOLING_DELTA_C = 0.25 °C`) strictly outside post-shutdown thermal inertia tails.
  - Added sensorless window/draft protections: 10-minute wall thermal rebound confirmation (`COOLING_REBOUND_CONFIRM_SECONDS = 600s`, `COOLING_REBOUND_DELTA_C = 0.1 °C`), fast-draft detector (`> 2.0 °C/h`), and 40-minute re-equilibration lockout (`DRAFT_LOCKOUT_SECONDS = 2400s`).
  - Added OLS linearity verification (`MIN_COOLING_R2 = 0.65`), asymmetric outlier rejection (`> 2.5x` median rejected), and a 35th-percentile robust estimator over a 10-sample rolling buffer (`cooling_samples`).
  - Added weather-invariant Newton cooling coefficient `k_loss` (`1/h`, plausible `0.001–0.25`) used as the primary Energy Class metric in `get_zone_energy_class()`, plus automatic self-healing reset of corrupted/out-of-range stored rates (including `active_cooling_rate`) on startup.
- **PID Precision, Dynamic Smart Stop & Live `DemandSensor` Telemetry (`pid.py`, `zone_controller.py`, `sensor.py`)**:
  - Upgraded integral accumulation to trapezoidal integration (`0.5 * (last_error + error) * dt`) with a `0.03 °C` error deadband (`INTEGRAL_DEADBAND`).
  - Scaled Smart PID Smart Stop offset dynamically by real-time heating slope (`last_slope`), yielding `0` offset at steady-state/cooling so zones hold exact setpoint while preserving active warm-up braking and hysteresis Smart Stop.
  - Exposed live PID terms directly in `DemandSensor` (`sensor.multizone_brain_<zone>_demand`) attributes: `control_mode`, `p_term`, `i_term`, `d_term`, `integral_accumulator`, `error`, `set_point`, `raw_output`, `clamped_output`, `kp`, `ki`, `kd`, `weather_ff`, `smart_stop_offset`, `window_open`, and `active_track`.
- **Anti-Chattering `PWMEngine` & Adaptive Relay Boiler Period (`pwm_engine.py`, `boiler/relay_backend.py`)**:
  - Enforced a strict single-pulse-per-cycle OFF latch (preventing intra-cycle double-switching), raised `CONTINUOUS_ON_THRESHOLD` to `95%` (preventing artificial off-pulses under high demand), and added optional `phase_locked` support alongside existing trickle-demand zeroing.
  - Updated `RelayBoilerBackend` to compute a phase-locked adaptive PWM interval `max(900s, 2 * (min_on + min_off))` (`20 min` default with `5 + 5 min` protection, max 3 cycles/hr).
- **Automated Tests**:
  - Added `tests/test_community_fixes_v6_26.py`, `tests/test_math_upgrades_v6_26.py`, and updated `tests/test_boiler_subsystem.py` (520 tests passing).

## [6.1.0-beta.20] - 2026-11-26
### Feat: Per-Zone Configurable Setpoint Temperature Step (`0.5°` / `0.1°`) (#20)
- **Per-Zone Temperature Step (`target_temp_step`)**:
  - Added native per-zone `"Setpoint Temperature Step"` dropdown (`0.5° (Standard)` default vs `0.1° (Fine / High-Resolution Sensor)`) in Setup & Options Flow (`config_flow/schemas.py`, `config_flow/__init__.py`, `config_flow/options_flow.py`), plus `step=0.1` on the zone *Base Target Temperature* field.
  - Wired `MultizoneVirtualThermostat` (`climate.py`) to expose the configured `target_temperature_step` (`0.5` or `0.1`, backward-compatible default `0.5`), while `sync_manager.py` continues rounding outbound commands to each physical TRV's own hardware step.
  - Exposed `target_temp_step` per zone in Home Assistant diagnostics (`diagnostics.py`).
- **Frontend & Translations**:
  - Updated `scheduler_card.js` (`openPresetModal`) so `#input-preset-temp` inherits the zone's `target_temp_step`, updated `dial_card.js` `+/-` button tooltips dynamically, and rebuilt synchronized Lovelace + simulator bundles.
  - Added translations and descriptions across `strings.json` and all 6 locales (`en`, `it`, `de`, `es`, `fr`, `ru`) with 100% key parity.
- **Automated Tests**:
  - Added `tests/test_target_temp_step.py` (505 tests passing).

## [6.1.0-beta.19] - 2026-11-25
### Fix & Hardening: PID/Autotuner Hardening, PID Diagnostics & TRV Offset/Disabled Fixes (#18, #19)
- **TRV Calibration `Disabled` Mode & Offset Anti-Ratchet Fixes (#18)**:
  - Added `"disabled"` option (`Disabled (No Offset / External Temp Push)`) to per-zone `trv_calibration_mode` in Config/Options Flow (all 6 locales + `strings.json`), disabling all calibration writes and external-temp heartbeats while keeping `demand_driven` (Bounded Overdrive) active — ideal for TRVs using native Matter/Zigbee binding to external room sensors (e.g., Eve Thermo + IKEA Timmerflotte).
  - Fixed TRV offset ratchet and `0.0` write spam in `sync_manager.py`: removed `or current_calib_value == 0.0` forced writes, added `0.25 °C` error deadband, `180 s` minimum write cooldown, `300 s` settle window anti-ratchet, external manual reset detection (`_last_written_calib`), and unresponsive TRV stall protection (`offset_stalled` in `trv_health` after 2 unresponsive writes).
- **PID Controller, Autotuner Hardening & Diagnostics (#19 + Community PID Improvements)**:
  - Upgraded `pid.py` and `pid_wrapper.py`: 15-minute least-squares derivative with `0.105 °C` quantization anti-flicker guard (`MIN_DERIVATIVE_TEMP_SPAN`), smart setpoint-drop integral reset (`>= 1.5 °C` drop resets integral; warm-up raises preserve it), `_raw_output` pre-back-calculation capture, and derivative/output getters.
  - Added coherent median `(L, slope)` FOPDT aggregation and physically bounded gain derivation in `autotune.py` (`MIN_TI_SECONDS = 900.0`, `MAX_AUTOTUNE_KI = 0.15`, `MAX_TD_SECONDS = 60.0`, `MAX_AUTOTUNE_KD = 500.0`).
  - Added live `pid_state` and `pid_state_cool` breakdowns in Home Assistant diagnostics (`diagnostics.py` / `pid_wrapper.py`): `p_term`, `i_term`, `d_term`, `integral_accumulator`, `raw_output`, `clamped_output`, `last_error`, `set_point`, `derivative_window_s`, and `derivative_limit`.
- **Resilient Zone Actuation**:
  - `async_sync_switches()` and `async_sync_proportional_valves()` now command `STATE_UNKNOWN` entities (skipping only `STATE_UNAVAILABLE`), and `async_pwm_tick()` performs level-triggered resync.
- **Automated Tests**:
  - Added `tests/test_issues_18_19_pid_trv_fixes.py` and updated legacy assertions (499 tests passing, 100% translation key parity across 6 languages).

## [6.1.0-beta.18] - 2026-11-24
### Feat: Output Inversion (Normally Open / Normally Closed) for Zone Actuators (#17)
- **Normally Open (NO) Relay Actuator Support (`invert_switch`)**:
  - Added native UI toggle `"Invert switch logic (Normally Open / NO actuator)"` in Setup & Options Flow under *Relay Actuators (PWM)* (`relay_settings`).
  - Inverted hardware actuation logic in `ZoneSyncManager.async_sync_switches()`: when demand is active (`_local_pwm_state = True`), sends `switch.turn_off` (de-energizes to open NO electrothermal valve); when demand is idle or zone is `OFF`, sends `switch.turn_on` (energizes to close NO valve).
  - Preserved command de-duplication to prevent redundant state writes on Home Assistant event bus.
- **Proportional & 0–10V Inverted Valve Support (`invert_valve`)**:
  - Added native UI toggle `"Invert valve position (Normally Open / Inverted action)"` under *Proportional & 0-10V Valves* (`valve_settings`).
  - Inverts demand percentage calculation: `effective_pct = (100.0 - target_pct)` across percentage (0–100%) and voltage (0.0–10.0 V) scales.
- **Diagnostics & Translations**:
  - Exposed `invert_switch` and `invert_valve` per zone in diagnostics dumps (`diagnostics.py`).
  - Added complete translations and descriptions across all 6 supported languages (`en`, `it`, `de`, `es`, `fr`, `ru`).
- **Automated Tests**:
  - Added dedicated test suite `tests/test_actuator_inversion.py` covering standard and inverted actuation, state filtering, and voltage/percentage scaling (491 tests passing).

## [6.1.0-beta.17] - 2026-11-21
### TRV Architecture, PID Baseline Seeding, 360° Audit Hardening & UI Fixes
- **TRV Architecture (Phases 1–3, GitHub Discussion #13):**
  - Native `external_temperature_input` feed (`auto` / `offset` / `external` calibration modes), 20-minute anti-offline heartbeat + 60s rate limit, and automatic `temperature_sensor_select` fallback (`remote` <-> `local`).
  - `demand_driven` TRV Control Mode with Smart Bounded Overdrive (`trv_open_boost`), limited idle closing (`trv_close_offset`), idle anti-chatter guard, and automatic revert to `standard` mode under `safety_fallback_active`.
  - Unified cold-start hydraulic valve readiness guard (`HOLD_TRV_CLOSED`, 120s max wait across Relay, OpenTherm, and Heat Pump backends) plus `trv_not_opening` active anomaly detection and updated EN/IT documentation.
- **PID Autotuner & Seed Baseline (`@serv2002` Post #54):** Added a `"Baseline Auto EMA"` tab with scaling notes (`0–100%`, `dt` in seconds) in the Diagnostics card PID modal, pure-PI (`Kd = 0.0`) preservation across weekly EMA updates (`_seeded_pi_only`), low-`Kp` clamp floor fix, and partial-seed override handling.
- **360° Audit Sprints 1–3 Hardening:**
  - Plant & generator safety, anti-seize, PID/autotune, calendar, startup select restore, energy/solar, scheduler, PWM, frost protection (`to_celsius`), and watchdog (`datetime` naive/`1e9`) fixes.
  - Full Fahrenheit (`°C <-> °F`) end-to-end conversions across orchestrator proactive refresh, OpenTherm diagnostics (plus `kPa`/`psi` -> `bar` pressure normalization and atmospheric pressure filtering), services, thermal rate/inertia sensors, and Lovelace cards.
  - Alias-safe `resolve_zone_id()` lookups, `TURN_ON`/`TURN_OFF` climate entity features, `COOL` `hvac_action` accuracy, `window_close` restore keeping zones `OFF` when `was_off=True`, non-blocking file checks & listener teardown, `CONF_ZONE_HUMIDITY_SENSOR` config/options persistence with `_save_options` clearing stale `options={}`, Voluptuous validation schemas on all 11 services (including `lock_parameter: "all"`), and 100% key parity (338 keys) across all 6 translations.
- **Frontend Security & UI Polish (`@serv2002` Post #52):** Added `escapeHtml()` DOM XSS sanitization, °F preset/rate/override conversions, `"null°C"` guard, timer/`keydown` cleanup, `ha-card { display: block; }` removing left-side pill CSS artifacts in Diagnostics, dynamic Home Assistant language re-localization (including Russian `"Отмена"`), and synchronized Lovelace + simulator bundles.
- **Simulation & Chaos Verification (Sprint 4):** Hardened `tests/sim/` (`OpenThermBoilerBackend` closed-loop actuation, frozen sensor dropouts, mid-cycle HA restart PID/state assertion, residual radiator inertia, entity-specific °F and overheating oracles), verified across 485 tests locally & remotely and a 140-day / 201,600-step chaos campaign (0 violations, 4/4 mutation checks).

## [6.1.0-beta.9] - 2026-11-16
### Bug Fixes & Full Pre-Release Hardening
- **Anti-Seize (`safety/anti_seize.py`):** Fixed `AttributeError` when `anti_seize_boiler=True` by invoking `boiler_backend` / `heat_pump_backend` directly instead of non-existent `PlantOrchestrator.async_update()` / `async_emergency_off()`.
- **Energy Config & Options Flow (`config_flow/`):** Exposed and persisted `CONF_GRID_EXPORT_INVERTED` in Config Flow, Options Flow, and all UI translations (`strings.json` + `en`/`it`/`de`/`es`/`fr`/`ru`).
- **Cooling Diagnostics & Master Demand (`boiler/plant_orchestrator.py`, `plant_diagnostics/engine.py`):**
  - Updated `last_aggregate` in `HVAC_MODE_COOL` so `Master Demand` accurately reflects cooling demand.
  - Added heat-pump-only plant support in `get_boiler_cycles_per_hour()` and `get_boiler_daily_runtime_hours()`.
- **Combined Boost, Frost, Split & Window Safety:**
  - Excluded `OFF` and `BYPASS` zones from `max_zone_delta` in `COMBINED` heating boost.
  - Added numeric `sensor.*` outdoor temperature support to L5 Frost Emergency fallback (`safety/frost.py`).
  - Scaled split sensor injection proportionally when ceiling probe is not stratified (`split/split_controller.py`).
  - Skipped non-cooling zones on Smart Return completion in `cool` mode (`schedule/manager.py`).
  - Cleared zone demand and local split manual override on window open (`zone_manager.py`).
  - Synced persisted `KEY_HP_MIN_CYCLE_ON/OFF` to coordinator on startup (`number.py`) and guarded `MasterController.async_apply_master_off()` against missing backends.

## [6.1.0-beta.8] - 2026-11-16
### Heat Pump Cycle Wiring, Exact Cooling Candidate Match & Architectural Cleanup
- **Heat Pump Min Cycle Wiring (`coordinator.py`):** `set_min_cycle_on/off` no longer overwrites dedicated `hp_min_cycle_on/off` values once explicitly configured.
- **Dew Point Candidate Filtering (`boiler/heat_pump_backend.py`):** Replaced substring matching (`z_name in c_key`) with exact zone ID resolution and unified `_compute_dew_point()`.
- **Centralized Underfloor Flow Cap (`boiler/flow_curve.py`, `boiler/opentherm_backend.py`):** Shared `UNDERFLOOR_MAX_FLOW_TEMP = 40.0`.
- **Architectural Cleanup:** Added `protocols.py`, public coordinator/subsystem APIs, `ZoneConfig(Mapping)` in `plant_config.py`, and targeted exception handling.

## [6.1.0-beta.7] - 2026-11-16
### Scheduler Card Layout Fix
- **Scheduler Card (`frontend/src/components/scheduler_card.js`):** Fixed narrow desktop column squishing (`min-width: 680px`), sticky `z-index`, `box-sizing: border-box` alignment, and mobile label width (`120px`).

## [6.1.0-beta.6] - 2026-11-15
### Safety, PID/Autotune, Plant Coordination & Energy Hardening
- **Plant & Heat Pump Backend Safety**:
  - OpenTherm: Strict 40°C floor max water temp protection in mixed radiator/underfloor systems without mixing valves when peak zone is radiator.
  - Heat Pump: Safe cooling dew point protection only considers zones actively demanding cooling (`hvac_mode == cool` and target <= current); ignores zones in `heat` or `off` even with high humidity.
  - Demand Aggregator: `WEIGHTED_AVERAGE` algorithm applies a minimum 70% peak floor guarantee and monotonic responsiveness.
  - Anti-Seize: Task guard to prevent concurrent/duplicate anti-seize tasks.
- **PID Controller, Autotune & Thermal Observer**:
  - PID: Monotonic time source (`time.monotonic`), strict rejection of non-finite inputs (`NaN`/`inf`), anti-windup clamping `max_dt = 600.0s`, derivative reset when `dt < 1.0s`, and Kd step output filtering & clamping (`<= 15.0`).
  - Autotune: Extended dead time support up to 4 hours (`L <= 14400s`), integral time lower bound `Ti >= 600s`, `Kd <= 500`, ramp detection blocked when already active at intermediate demand, cumulative drift bounded to `[0.5x, 2.0x]` baseline, and rollback to baseline capability (`rollback_to_baseline()`).
  - Thermal Observer: Learning heating rate at intermediate demand (`demand >= 40%`).
  - Relay Boiler Backend: Clean logging with numeric fluctuations silenced inside parentheses/percentages, state category transitions logged at INFO.
- **Energy Management & Solar Surplus**:
  - Inverted solar grid export sensor support (`grid_export_inverted=True`).
  - Solar minimum run time hysteresis and hold in `is_solar_surplus()`.
- **Coordinator, Orchestrator & Services Hardening**:
  - Coordinator & Number: Live updates for heat pump min cycle on/off (`KEY_HP_MIN_CYCLE_ON`, `KEY_HP_MIN_CYCLE_OFF`) and synchronized valve delay updates across both boiler and heat pump backends; debug logging on entity notification errors.
  - Plant Orchestrator: Eliminated O(N^2) duplicate zone evaluation on climate state events by proactively updating only unevaluated zones unless forced.
  - Services: `set_pid_parameters` and `reset_autotune` handle entity lists (`list[str]`) and reject non-finite/out-of-range parameters (`NaN`, `inf`).
- **Comprehensive Test Coverage**:
  - Full suite verified with 0 failures and 0 warnings across all test suites (`multizone_thermostat` and `multizone_lab`).

## [6.1.0-beta.5] - 2026-11-15
### Feature & Architecture: Per-Zone Device Organization & Entity Categories, Dual-PID Sync & Zero Warnings
- **Per-Zone Device Organization & Entity Categories**:
  - Moved per-zone PID tuning controls (`MultizoneZonePIDNumber` for `PID Kp/Ki/Kd`, `MultizonePIDManualUnlockSwitch` for `PID Manual Unlock`, and `MultizoneResetAutotuneButton` for `Reset Autotuner`) from the generic "Master Control" device to their respective zone device (`Zona <Nome>` via `make_zone_device_info`).
  - Preserved existing `unique_id` strings across all entities, ensuring seamless migration without orphaned entities or duplicates.
  - Simplified entity names by removing redundant zone name prefixes (e.g. `PID Kp`, `PID Manual Unlock`, `Reset Autotuner` with `_attr_has_entity_name = True`).
  - Standardized entity categories across all zone entities:
    - **Controls** (`None`): `MultizoneVirtualThermostat` (`climate.*`) and `MultizoneZoneModeSelect` (`select.*`).
    - **Configuration** (`EntityCategory.CONFIG`): `MultizonePIDManualUnlockSwitch`, `MultizoneZonePIDNumber`, `MultizoneResetAutotuneButton`, `MultizonePhysicalSyncSwitch`, and `MultizonePassiveHeatSwitch`.
    - **Diagnostics** (`EntityCategory.DIAGNOSTIC`): `DemandSensor`, `AutotuneSensor`, `HeatingRateSensor`, `CoolingRateSensor`, `ThermalInertiaSensor`, `MultizoneZoneEnergyClassSensor`, `MultizoneZoneRetentionTimeSensor`, `MultizoneZoneRadiatorSizingSensor`, and `MultizoneZoneAnomalyBinarySensor`.
  - Removed unused legacy `zone_modes` device branch in `switch.py`.
- **Dual-Season PID (`heat` / `cool`) Synchronization & Reset Hardening**:
  - Extended `coordinator.async_notify_pid_entities()` to also notify registered climate entities (`_climate_callbacks`), updating PID parameters (`pid_kp`, `pid_ki`, `pid_kd`, `pid_active_mode`) in real-time on `zone_energy_card.js`.
  - Added fallback to `master_hvac_mode` in `climate.extra_state_attributes` when the zone is `HVACMode.OFF`, properly exposing `pid_active_mode` according to the active season.
  - Linked `MasterController.async_set_master_hvac_mode()` to `async_notify_pid_entities()` to propagate season switches immediately; exposed `season_mode` in `MultizoneZonePIDNumber.extra_state_attributes`.
  - Hardened `MultizoneResetAutotuneButton.async_press()` to automatically relock `pid_manual_unlock` to `False` (matching service behavior) and reset only the active seasonal PID track.
- **Tests & Quality Assurance**:
  - Eliminated all 4 unawaited coroutine `RuntimeWarning`s in unit tests by introducing safe coroutine cleanup side-effects in mock task creators.
  - Added regression test `test_dual_season_pid_switch_and_button_relock` covering dual-season PID switching, climate callback propagation, and button safety relock.
  - Added test `test_zone_entities_device_info_and_category_mapping` validating zone device attribution, entity categories, and clean entity naming.

## [6.1.0-beta.4] - 2026-11-15
### Fix: Prevent Duplicated Zone Dial Cards & False "Zona Esclusa / Bypass" Cards on Dashboard
- **Root Cause**: `MultizonePIDManualUnlockSwitch` and `MultizoneZonePIDNumber` exposed a `climate_entity` state attribute; frontend discovery in `dashboard_strategy.js`, `autoDiscoverSwitch` (`02_helpers.js`), and `scheduler_card.js` treated `switch.*`/`select.*` entities carrying `climate_entity` as zone mode controllers, risking false "Zona Esclusa / Bypass" bindings or duplicate cards because PID Manual Unlock defaults to `OFF`.
- **Backend Fix**: Replaced `climate_entity` with `target_climate_entity` and added `multizone_type` (`pid_manual_unlock` / `pid_parameter`) on PID control entities (`switch.py`, `number.py`).
- **Frontend Fix**: Excluded `pid_*`, `split_*`, and PID auxiliary entities across `dashboard_strategy.js`, `02_helpers.js`, and `scheduler_card.js`, and prioritized `select.*` zone mode entities over legacy `switch.*` fallbacks.

## [6.1.0-beta.3] - 2026-11-14
### Feature & Alignment: Dual-Season Manual PID & Weekly EMA, Master Demand Sensor Fix, Boiler Diagnostics & Scheduler Sync (#12)
*(Full alignment of `v6.0.11`–`v6.0.14` fixes while preserving all Phase 11 dual-hydronic `heat`/`cool`, bivalent Heat Pump + Boiler, Room Split AC, and Solar Self-Consumption features.)*
- **Dual-Season PID Manual Control, Safety Lock, Reset Autotuner & Weekly Smoothed EMA (`heat` & `cool`)**:
  - Exposed per-zone season-aware `Kp`, `Ki`, `Kd` `number` entities (`MultizoneZonePIDNumber`), `PID Manual Unlock` safety `switch` (`MultizonePIDManualUnlockSwitch`), and `Reset Autotuner` `button` (`MultizoneResetAutotuneButton`) on the Master Control device (without adding PID fields to Config/Options Flow).
  - Registered `multizone_thermostat.set_pid_parameters` and `multizone_thermostat.reset_autotune` services with optional `mode` (`heat`/`cool`) targeting the respective seasonal PID/autotuner track (`ZoneController`, `PassiveAutotuneObserver`, keeping `PIDAutotune` intact).
  - Added weekly median-filtered smoothed EMA continuous autotuning (±10%/week clamp) after the initial 3 learning cycles, respecting any manually overridden PID parameters (`manual_overrides`), plus duty-normalized `ThermalObserver` learning (`demand >= 70%`).
  - Added Frontend Zone/Energy card PID panel (3 read-only grey boxes + safety unlock/reset modals).
- **Master Demand Sensor (`MultizoneMasterDemandSensor`), Proactive Zone Refresh & Canonical Entity Alias Resolution (`v6.0.13`–`v6.0.14`)**:
  - Added `MultizoneMasterDemandSensor` on Master Control, proactive zone evaluation in `PlantOrchestrator` (preserving Phase 11 cooling, HP, split, and solar logic), and canonical zone ID resolution (`resolve_zone_id`) in `MultizoneCoordinator`, `ListenerManager`, and `ZoneController`.
- **Boiler Relay Diagnostic Logging (`v6.0.11`)**:
  - Promoted `Boiler forced ON/OFF (reason: ...)` and `_status_reason` transitions to `INFO`, added one-time `WARNING` when `boiler_switch` is missing/unavailable with demand > 0, and `_master_off_logged` tracking.
- **Weekly Scheduler Timeline Alignment, General Master Row & Global Preset Sync without Preset Pollution (#12)**:
  - Fixed `.time-ruler` 12-interval alignment (`leftPct = (i * 100) / 12`), added `"🏠 Tutte le Zone (Generale)"` master summary row, dashed baseline gap blocks, and amber manual override blocks in `scheduler_card.js` (preserving Phase 11 cooling badges).
  - Synchronized `Global Preset` select with the active weekly schedule while respecting geofencing `away` and preventing manual slot temperature overrides (`async_set_temperature`) from overwriting scheduled base presets.

## [6.1.0-beta.2] - 2026-11-11
### Feature & Refactor: Centralized Condo Heating (#11), Complete SRP Decomposition & Physics/Safety Hardening
- **Centralized / Condo Heating Support (`CentralizedBoilerBackend`, #11)**:
  - Native support for centralized condominium / district heating plants not directly controlled by Home Assistant (`boiler_mode: central` or `enable_gas_heater: False` without central heat pump).
  - Full Config Flow & Options Flow integration (`Centralized / No Boiler (Condominiale)`) driving TRVs and zone actuators without requiring a local boiler switch.
- **Complete SRP Modular Architecture & Zero Mock/Assert Leaks**:
  - Decomposed `MultizoneCoordinator` (~459 lines) into dedicated single-responsibility subsystems (`PlantConfig`, `build_plant_subsystems`, `MasterController`, `ListenerManager`, `CoolingPolicy`).
  - Removed all `MagicMock` / `unittest.mock` references and `assert` statements from production code.
  - Deduplicated `PIDAutotuner` into `autotune.py`, wired `SensorWatchdog` across `frost.py` and `climate.py`, and extracted predictive Smart Start / manual override expiry into `schedule/smart_return.py` and `schedule/storage.py`.
- **Physics & Plant Safety Hardening**:
  - **Monotonic Weighted Demand (`L1`)**: `weighted_average` strategy divides by total configured primary zone weights, guaranteeing strictly monotonic non-decreasing plant demand ($\frac{\partial D}{\partial D_i} \ge 0$).
  - **Underfloor Hard Thermal Ceiling**: Enforces a strict $40.0^\circ\text{C}$ safety ceiling on unmixed underfloor radiant systems regardless of generic backend defaults.
  - **Indoor Dew-Point Anti-Condensation**: Calculates worst-case indoor dew point from room temperature and humidity sensors (`humidity_sensor` per zone) to maintain chilled water at least $+2.0^\circ\text{C}$ above condensation point.
  - **Heat Pump Valve Delay & Independent Compressor Cycles**: Prevents spurious `HOLD_ON` locks when demand drops during `valve_delay` and introduces independent compressor minimum cycle parameters (`hp_min_cycle_on`, `hp_min_cycle_off`).
  - **Persistent Frost Recovery & Configurable Frost Flow Temp**: Persists pre-frost user setpoints (`pre_frost_targets`) across Home Assistant restarts, adds configurable `frost_flow_temp` number entity, and engages conservative frost protection when both room sensor and TRVs are unavailable below $2.0^\circ\text{C}$ outdoor temperature.

## [6.1.0-beta.1] - 2026-11-09
### Feature: Phase 11 — Hybrid Multi-Generator, Room Split Climate & Solar Self-Consumption
- **Bivalent Central Plant Architecture (`PlantOrchestrator` & `HeatPumpBackend`)**:
  - Independent or concurrent orchestration of Gas Boiler (Relay PWM or OpenTherm) and Central Hydronic Heat Pump (`climate`, `switch`, or `number`).
  - Staged arbitration between 5 priority modes (`auto`, `hybrid`, `combined`, `electric_only`, `gas_only`).
  - Reversible hydronic cooling (`heat_pump_cooling`) with strict gas boiler lockout in summer.
  - Full-electric support for homes without a gas boiler.
- **Per-Zone Room Split AC Integration (`split_controller.py`)**:
  - Assign individual room air conditioners (`climate.*`) with configurable operational roles (`heat_cool`, `heating_only`, `cooling_only`).
  - Ceiling sensor bypass (Dynamic Real Room Sensor Injection) to eliminate premature throttling from hot ceiling air.
  - Quick Heat Boost (Thermal Shock): Dual-heat boost at $\Delta T \ge 1.5^\circ\text{C}$ with automatic disengagement at $\Delta T \le 0.3^\circ\text{C}$.
  - Automatic hydronic decoupling: Suppresses hydronic gas demand to 0.0% for rooms heated by electric split.
  - Independent Room Split Manual Run: Header button on Dial card allows single-room electric split run when Master is OFF, with automated safety lockout when Master is active.
- **Off-Grid Solar Self-Consumption & Battery Protection (`energy_manager.py`)**:
  - Inverter clipping & zero-export solar surplus detection without requiring grid export sensors.
  - Battery anti-discharge safeguard: Reverts to gas baseline if battery discharges (>150W) continuously for >5 minutes.
  - Night battery reserve protection (configurable SoC threshold e.g. 80-85%).
  - Seamless bridge for external AI optimizers (EMHASS deferred load sensor `p_deferrable0 > 0 W` & Predbat).
  - Free solar thermal over-heating offset ($0.0^\circ\text{C} \dots +3.0^\circ\text{C}$) to bank heat into walls and floors.
  - Anti-chatter protection enforcing 10-minute minimum compressor run times.
- **Dual-Track Seasonal Engine & Passive Cooling Autotuner**:
  - Dual-track PID loops (`_pids_heat` vs `_pids_cool`) tailored to asymmetric heating vs cooling dynamics.
  - Passive Ziegler-Nichols autotuner with dedicated cooling reaction curve observer (`mode="cool"`).
  - Dual-track preset storage (`presets_heat` and `presets_cool`) maintaining independent setpoints across seasons.
- **Lovelace Cards 1-to-1 Visual Twins & Parity**:
  - 14px dial stroke width matching native HA climate card.
  - Direct arc touch/click target temperature setting.
  - Symmetrical floating 42px circular `[-]` and `[+]` step buttons.
  - Comma decimal formatting (`21,5 °C`) and clean title case status labels.
  - Active source badges: `🔥 GAS`, `⚡ ELETTRICO`, `🔥⚡ GAS + ELETTRICO`.
  - Constant-height seasonal preset card with segmented priority pill selector and Caldo 🔥 / Freddo ❄️ master slider.
  - Automatic summer card filtering (`hide_if_cannot_cool`).

## [6.0.6] - 2026-11-07
### Fix: Bulletproof Dashboard Navigation & Instant Fallback Modal
- **Home Assistant Native Navigation Fix**:
  - Eliminated premature `window.history.pushState` call prior to `hass-navigate`, which caused Home Assistant's internal router (`navigate()`) to detect `window.location.pathname === path` and abort view transitions.
  - Directly dispatches bubbling & composed `hass-navigate` to smoothly transition to `programmazione` and `diagnostica` subviews.
- **Fail-Safe Standalone Modal Overlay**:
  - Implemented automatic fallback overlay (`openMzStandaloneModal`) for dashboards lacking subviews or when clicked outside the full strategy view.
  - Seamlessly opens the Scheduler (`multizone-thermostat-scheduler-card`) or Plant Diagnostics (`multizone-thermostat-plant-card`) in an interactive modal with ESC key and backdrop dismissal.
- **Panel View Multi-Card Conflict Resolution**:
  - Removed strict `panel: true` constraint from auto-generated strategy views to prevent Home Assistant's `Questa vista contiene più di una scheda, ma una vista a pannello può mostrare solo una scheda` error when adding or rearranging dashboard cards.
- **Card Synchronization**:
  - Maintained 100% byte-for-byte SHA256 parity between `multizone-thermostat-card.js` and `multizone-thermostat-card-v24.js`.

## [6.0.5] - 2026-11-07
### Refactor: Modular Schedule Subsystem (SRP Architecture) & Timezone Hardening
- **Modular Schedule Package (`custom_components/multizone_thermostat/schedule/`)**:
  - Decomposed the monolithic schedule manager into specialized, single-responsibility components:
    - `storage.py`: Dedicated HA `.storage` persistence, profile CRUD, block normalization, and profile expiration tracking.
    - `slot_engine.py`: Weekly timeline evaluation, block time parsing, midnight crossing resolution, baseline fallback, and lookahead windows.
    - `smart_return.py`: "Thermal Radar" preheating planner, room heating rate estimation, and arrival plan calculation.
    - `manager.py`: Runtime orchestrator dedicated strictly to zone/master entity wake-up and live event coordination.
  - Kept `schedule_manager.py` as an ultra-compact, 100% backward-compatible facade.
- **Timezone Fallback Fix**:
  - Fixed a latent `NameError: timezone` bug in `_as_local` when handling static timezone offsets.
- **Unit Test Coverage**:
  - Added dedicated unit test suites for `ScheduleProfileStorage`, `ScheduleSlotEngine`, and `SmartReturnPlanner` (181 test cases passing).


## [6.0.2] - 2026-11-05
### Fix: Dashboard Columns Wrapping & Strategy View Compatibility
- **Lovelace Dashboard Strategy Config Resolution**:
  - Added support for loading strategy configuration from `info.view?.strategy` when defined directly inside Lovelace views, preventing strategy initialization failures.
- **Top Row Responsive Column Wrapping**:
  - Dynamically wrapped header cards (`topRowCards` such as Global Presets and Master Switch) according to the configured `columns` parameter.
  - Stacks top cards vertically on mobile and single-column views (`columns: 1`) instead of spilling over horizontally into other elements.
- *Special thanks to contributor @AlkisTsapanidis for submitting this fix (PR #8).*

## [6.0.1] - 2026-11-01
### Fix: UI Layout Polishing & Scheduler Navigation Robustness
- **UI Overflow & Overlap Polishing**:
  - Prevented zone name truncation by expanding label boxes and enabling responsive text wrapping.
  - Increased live zone grid minimum width to 320px with flexible item wrapping to eliminate vertical text collisions between target controls, status badges, and entity footers.
  - Widened 24h timeline room label tracks from 130px to 170px for full visibility of multi-word zone names.
  - Stripped `climate.` prefix and added clean status indicators in the zone card footer.
- **Robust Navigation & Standalone Fallback**:
  - Replaced relative navigation paths with absolute Lovelace URL resolution (`history.pushState` + `location-changed`), fixing the summary button when accessing dashboards without explicit sub-paths.
  - Added standalone modal overlay fallback: if a user clicks "Programmazione" on a dashboard without the scheduler view declared in YAML, the full scheduler opens cleanly in an overlay with a close button.

## [6.0.0] - 2026-10-31
### Release: Phase 6 & 7 — Multi-Profile Weekly Scheduling, Per-Zone Presets, Predictive Smart Start, Smart Return Thermal Radar & Modern Lovelace UI

- **Multi-Profile Weekly Scheduling Engine (Phase 6 / Issue #5)**:
  - Native multi-profile weekly scheduler built directly into Multizone Thermostat (`ScheduleProfileManager`).
  - Pre-configured standard profiles: **Standard**, **Smart Working**, **Festivo (Holiday)**, plus unlimited custom profiles.
  - Profile duplication, background editing of inactive profiles without disrupting live heating, and temporary profile activation with automated expiry and fallback to baseline profile.
  - Fully persistent across Home Assistant restarts and reboots via native `.storage`.

- **Per-Zone Presets & Unified Time Slot Modal (Phase 7 / Issue #5)**:
  - Resolves target temperatures dynamically from Multizone's existing preset matrix (`comfort`, `eco`, `sleep`, `away`) per zone without disk pollution or preset table duplication.
  - Unified **Add / Edit Time Slot Modal** (`openSlotModal`):
    - Synchronized Start Time, Duration, and End Time inputs with instant two-way calculation.
    - Quick duration selection pills (`30m`, `1h`, `2h`, `3h`, `4h`, `6h`).
    - Multi-day selector (`L`, `M`, `M`, `G`, `V`, `S`, `D`) for batch day assignments.
    - Baseline preset selection + per-zone exception overrides with dynamic temperature preview badges.
    - Robust interval splitting and merging (`_applySlotToZone`) preventing invalid time overlaps.
  - Compact read-only preset summary (`preset-summary-card`) displaying real-time target temperature badges per room.

- **Predictive Smart Start (Thermal Model Driven)**:
  - Continuous forward-looking thermal horizon (12 hours) inspecting upcoming target increases.
  - Calculates exact lead-time required per room using the learned thermal model `heating_rate` (°C/h):
    $$\text{Lead Time} = \min\left(4\text{h}, \frac{T_{\text{target}} - T_{\text{current}}}{\text{heating\_rate}}\right)$$
  - Staggers pre-heating automatically so each room reaches its target comfort temperature at the exact start of the scheduled block.

- **Pianifica Rientro (Smart Return) with Thermal Radar & Plant Auto-Wake**:
  - One-shot arrival planner calculating staggered per-zone ignition times based on thermal inertia.
  - **Auto-Wake Feature**: If the heating system was off (`master_enabled == False` or zone in `HVACMode.OFF`), Smart Return automatically turns the Master heating switch ON and wakes participating zones to `HVACMode.HEAT` when ignition time arrives, guaranteeing you return to a warm home.
  - Real-time thermal radar breakdown in the UI showing minutes needed, ignition time, and live status.

- **Smart Manual Overrides vs. Explicit OFF**:
  - Manual adjustments via physical TRV knobs, wall thermostats, or UI apply temporary overrides valid strictly until the current slot transitions, automatically restoring scheduled programming without polluting permanent preset configuration.
  - **Explicit OFF Protection**: Manually turning a zone to `HVACMode.OFF` (Spento Esplicito) is honored as an intentional priority (e.g. open window, vacant room); normal weekly schedules will never force it back on until explicitly turned on by the user.

- **Lovelace Card & Dynamic Browser Cache-Busting**:
  - Dynamic cache busting in `__init__.py` appending file modification timestamp (`?v={version}.{mtime}`) to Lovelace resource registration, eliminating persistent browser and Service Worker caching issues.
  - Automated detection and cleanup of duplicate/legacy Lovelace resources from HA storage.
  - Real-time UI reactivity listening to state changes via raw JSON evaluation without requiring page refreshes.
  - Complete multilingual localization across English (`en`), Italian (`it`), Russian (`ru`), French (`fr`), German (`de`), and Spanish (`es`).

- **Services & Full Test Suite**:
  - Exposes HA services in `services.yaml`: `save_schedule_profile`, `activate_schedule_profile`, `delete_schedule_profile`, `set_smart_return`, `cancel_smart_return`, `set_zone_override`, `clear_zone_override`.
  - Comprehensive automated test suite in `tests/test_phase6_schedule_engine.py`: **191 passed in 1.77s (100% pass rate)**.

## [5.1.2] - 2026-10-31
### Fix: Boot Availability Check for Boiler Switch (Fix A) & Elimination of Redundant 10s OFF Commands (Fix B)
- **Fix A (Startup Entity Availability Guard)**:
  - In `boiler/relay_backend.py`, `_force_boiler_on()`, `_force_boiler_off()`, and `async_emergency_off()` now check if the boiler switch entity exists and is not `unavailable` or `unknown` before invoking `hass.services.async_call`.
  - Eliminates the `Referenced entities switch.caldaia are missing or not currently available` warnings logged by Home Assistant during startup when Zigbee2MQTT / Z2M takes longer to discover devices than HA core initialization.
  - Extended entity availability guards to `boiler/opentherm_backend.py` (OpenTherm climate/number entity and optional CH switch), `sync_manager.py` (zone relays and proportional valves), and `zone_manager.py` (TRVs).
- **Fix B (Redundant 10s OFF Command Suppression & Diagnostic Noise Elimination)**:
  - In `boiler/relay_backend.py`, `async_emergency_off()` and `_force_boiler_off()` verify if the boiler switch is already `STATE_OFF` (and no pending `"on"` command exists). If already OFF, redundant `switch.turn_off` service calls to Home Assistant and Zigbee2MQTT are skipped.
  - Completely eliminates continuous 10-second MQTT `OFF` publish spam to Zigbee2MQTT (`zigbee2mqtt/Caldaia`) when the Master heating switch is off.
  - Moved diagnostic event logging (`BOILER_SWITCH_OFF`, `BOILER_SWITCH_ON`) and `reset_last_active_time()` inside the state-change condition, preventing the diagnostics history ring buffer from filling up with duplicate events every 10 seconds.
- **Tests**:
  - Added dedicated regression test cases in `tests/test_boiler_subsystem.py` verifying unavailable/unknown state handling and duplicate command suppression. All 178 tests pass.

## [5.1.1] - 2026-10-29
### Fix: Non-ASCII Zone Entity ID Transliteration (Issue #7), OpenTherm Flow Temperature & Full Lovelace Localization
- **Fix (Core / Issue #7)**:
  - Risolto bug critico per zone con nomi non-ASCII (cirillico, accenti). Integrazione di `slugify` in `make_zone_entity_id()` per allineare le chiavi interne con l'Entity Registry di Home Assistant, prevenendo il blocco del riscaldamento e garantendo la piena attivazione di autotuning, sensori demand e supervisioni di sicurezza. Aggiunto log di warning esplicito in caso di entità non censite.
- **Fix (Frontend Lovelace Card)**:
  - Aggiunta della visualizzazione della **Temperatura di Mandata (Supply / Flow Temp)** nella griglia telemetrica OpenTherm.
  - Localizzazione multilingua completa per tutte le etichette e badge OpenTherm (`ru`, `en`, `it`, `de`, `fr`, `es`), eliminando tutte le stringhe fisse in italiano.
  - Supporto dinamico per precisione setpoint `0.1°C` / `0.5°C`.

## [5.1.0] - 2026-10-24
### Feat: Demand Aggregation Strategies, Zone Weights, Authoritative Hardware Sync & OpenTherm Weather Curve (Phases 8, 9 & 10)
- **Demand Aggregation Strategies & Zone Weights (Phase 10)**:
  - Added configurable plant-wide heat demand aggregation formulas in `DemandAggregator`:
    - `MAX`: Highest-demand zone dictates boiler power (classic behavior).
    - `WEIGHTED_AVERAGE`: Demand weighted by room emitter wattage, thermal volume, or configured zone weight.
    - `SUM_CAPPED`: Cumulative sum of zone demands with a 100% saturation ceiling.
  - Dynamic frontend selector entity (`select.multizone_thermostat_demand_aggregation_strategy`) allowing real-time switching between aggregation strategies without restarting Home Assistant.
  - Per-zone weight multiplier (`CONF_ZONE_WEIGHT`, default `1.0`, range `0.1`–`10.0`) configurable in zone options flow and schemas.
- **Authoritative Hardware Climate Sync (Phase 9)**:
  - Opt-in authoritative mode source (`authoritative_mode_source`) for zones driven by physical wall thermostats (e.g., Vimar, Bticino).
  - Physical `OFF` switch actions propagate cleanly to the virtual climate zone without being misinterpreted as knob setpoint adjustments to 5 °C.
  - Preserves virtual zone preset target across physical `OFF` transitions.
  - Filters out transient `idle` or network reconnection states to prevent state flutter.
- **Guided Dual-Path OpenTherm Setup & Dynamic Weather Compensation (Phases 8 & 10)**:
  - Guided dual-path OpenTherm setup in config and options flow: Climate-based OpenTherm Gateway vs Number/Sensor-based OpenTherm Gateway.
  - Dynamic Feed-Forward Weather Curve ($T_{\text{ext}} \rightarrow T_{\text{flow}}$) in OpenTherm backend: continuously modulates boiler flow temperature setpoint according to outdoor temperature readings and building thermal retention time, proactively matching heat loss before indoor temperatures drop.
- **Air-in-Radiator Anomaly Detection (Phase 10)**:
  - Automated supervision (`ANOMALY_AIR_IN_RADIATOR`) identifying valves opened at 100% with abnormally slow heat-up rates compared to historic baseline, alerting users to trapped air or restricted flow.
- **Full Localization Synchronization**:
  - Added translations for all Phase 8, 9, and 10 config options, strategy selectors, and anomaly messages across English (`en`), Italian (`it`), German (`de`), Spanish (`es`), French (`fr`), and Russian (`ru`).
- **Comprehensive Test Coverage**:
  - Added full test coverage in `tests/test_phase8_9_10_features.py` and `tests/test_config_flow_phase9_10.py` (169 total tests passing).

## [5.0.5] - 2026-10-24
### Release: Critical Sensor Fail-Safe, Battery Sensor Anomaly Fixes, Anti-Seize & Unload Safety, Translations Sync
- **Critical Sensor Fail-Safe & Plant Orchestrator Hardening**:
  - Zero-demand fail-safe: if a zone's primary temperature sensor drops out (becomes `unavailable`, `unknown`, or exceeds timeout) without an active TRV fallback, the zone demand is immediately forced to 0% and virtual thermostat sets `current_temperature = None`, preventing heating runaway on stale readings.
  - Guarded `PlantOrchestrator.async_tick` against unhandled inner exceptions to ensure continuous evaluation loops without freezing plant state.
  - Plant orchestrator enforces 0% zone demand whenever critical sensor faults are diagnosed.
- **Anti-Seize & Cycle Protection Safety**:
  - If the boiler is in a `HOLD_ON` minimum cycle lock when summer anti-seize routine completes, forces `async_emergency_off` immediately to prevent runaway heating cycles.
  - Full exception handling in `AntiSeizeManager.async_execute()` guarantees all zone valves and boiler demand are restored to previous states (`HVAC_MODE_OFF` / 0% demand) even if an unexpected communication fault occurs.
  - Persists `last_active_wall_time` to storage and restores monotonic idle offset across Home Assistant restarts, avoiding spurious anti-seize triggers after reboot.
- **Integration Unload Safety & Clean Storage Flushes**:
  - `async_unload_entry` now triggers `boiler_backend.async_emergency_off()` immediately upon unload/reload, preventing orphaned boiler activation during integration updates.
  - Explicitly flushes window, preset, and coordinator settings stores to disk prior to platform teardown.
  - Guaranteed cleanup of all active event listeners on config entry unload.
- **Diagnostics & Battery Sensor Anomaly Filtering**:
  - Relaxed staleness checks for sleeping zigbee/z-wave battery temperature sensors (< 24h) unless the zone is actively calling for heat.
  - Eliminated false-positive `STALE_SENSOR` warnings for rooms with steady temperatures when no heating is being requested.
  - Properly handles OpenTherm fault sensors reporting `unknown` state to avoid false `fault_active` warnings.
- **Full Localization Synchronization**:
  - Synchronized translation keys across English (`en`), Italian (`it`), German (`de`), Spanish (`es`), French (`fr`), and Russian (`ru`).

## [5.0.1] - 2026-10-13
### Feat: Proportional & 0-10V Valve Control and Collapsible UI Sections
- **Proportional & 0-10V Valve Support**:
  - Direct opening percentage (0–100%) and analog voltage (0.0–10.0 V) control for underfloor heating, fancoil valves, or direct-pin TRVs.
  - Automatic entity domain detection (`valve` with `set_valve_position` and `number` / `input_number` with `set_value`).
  - Integrated command deadband (>=0.5% or 0.05V) to protect Zigbee/Z-Wave/Wi-Fi buses from high-frequency micro-jitter.
  - Automatic safety shutdown: valves are immediately forced to 0% / 0V when the zone is set to `OFF` or placed in `bypass` (e.g. open window).
- **Collapsible UI Sections in Config & Options Flow**:
  - Reorganized zone configuration into intuitive collapsible accordion sections:
    - *Thermostatic Radiator Valves (TRV)*
    - *Proportional & 0-10V Valves*
    - *Relay Actuators (PWM)*
    - *Protections & Advanced Settings*
- **Test Suite Expansion**:
  - Added full test coverage in `tests/test_proportional_valves.py` (all 109 integration tests passing).

## [5.0.0] - 2026-10-11
### Major Release: Modular Architecture, End-to-End Hardening & Comprehensive Testing Suite
- **Monolith Decomposition & Modular Architecture**:
  - coordinator.py refactored into Single Responsibility Principle services (zone_controller, demand_aggregator, zone_manager, calendar_manager, 
outine_manager).
  - Specialized subsystem packages: oiler/ (Relay & OpenTherm backends, Plant Orchestrator), safety/ (Watchdog, Frost Manager, Anti-Seize), plant_diagnostics/, storage/, and config_flow/.
- **OpenTherm CH Switch Support**: Dedicated opentherm_ch_switch configuration option to cleanly toggle central heating on/off without disturbing flow temperature setpoints; safe fallback to entity min attribute or zero.
- **Immediate TRV Fallback**: Sensor offline/unavailable transitions trigger immediate onboard TRV averaging (_update_current_temp), preventing heating dropouts during network transitions.
- **Bumpless Post-DHW Recovery**: Automatic detection of DHW falling edge resets PID samples, timestamps, and integrals (clear_samples()), eliminating thermal surges after prolonged DHW usage.
- **Boiler Command Confirmation & Hardware Watchdog**: Diagnostics track confirmed hardware switch state; unconfirmed commands raise BOILER_COMMAND_TIMEOUT after 60s and retry intelligently if demand persists.
- **Safe Valve Delay & State Re-Verification**: Re-evaluates Master switch, DHW status, and heat demand after valve opening delays before igniting the boiler.
- **Storage Isolation & Clean Lifecycle**: Storage isolated per entry ID ({DOMAIN}_{entry_id}_*) with automatic migration from legacy structures; clean setup, options reload, and unload without dangling callbacks.
- **Monotonic Clock Discipline**: In-process durations in PWM, PID, thermal model, and diagnostics use 	ime.monotonic(), making regulation immune to NTP time jumps and DST transitions.
- **Comprehensive Quality Assurance**:
  - Full automated suite of 105 integration unit tests running under -W error.
  - Deterministic Virtual Testing Lab (multizone_lab) covering priority scenarios P1–P10, full 7-day minute-by-minute simulation, and invariant validation.

## [4.7.3] - 2026-10-07
### ?? Bug Fixes & Code Cleanup
- **Physical Sync Switch**: Improved entity identity handling to prevent orphaned sync switches when renaming zones.
- **Anti-Frost Emergency**: Fixed race condition during frost-protection forced heating by appropriately awaiting mode switch before injecting targets.
- **TRV Command Robustness**: Fixed issue where failed API calls to unresponsive TRVs would permanently wedge the sync status as pending.
- **Calendar Parsing**: Replaced unsafe datetime operations, enforcing localized timezone conversion for naive events retrieved via Home Assistant calendar integrations.
- **Codebase Audit**: Evaluated and removed legacy bug markers confirming the implementation logic is structurally intact.

## [4.7.2] - 2026-10-06
### 🛠️ Bug Fixes
- **Frontend Strategy Registration**: Fixed a JavaScript syntax escape error in card translations that prevented custom element and dashboard strategy registration.

## [4.7.1] - 2026-10-06
### 🌍 Internationalization
- **New Languages Added**: Full support for French, German, and Spanish added for the UI Cards and Config Flow.

## [4.7.0] - 2026-10-06
### 🚀 Major Features & Boiler Supervision
- **Sensor Timeout Watchdog & TRV Fallback**: Added configurable per-zone timeout watchdog (`sensor_timeout_min`, default 60 min). If an external wireless temperature sensor disconnects or runs out of battery, the zone automatically falls back to the TRV's internal temperature probe, keeping the room heated and recording a diagnostic event. Automatically resumes normal precision control when the external sensor recovers.
- **OpenTherm Advanced Telemetry & Fault Code Bus**: Automatically discovers and monitors OpenTherm gateway registers: Water Pressure (Bar, alert < 0.8 Bar), Flow and Return Temperatures (°C), Burner Flame ignition status, Burner Modulation percentage (0-100%), and OEM Boiler Error Codes.
- **DHW Priority PID Freeze**: Automatically detects Domestic Hot Water (DHW) production on combination boilers. Freezes zone PID demands and pauses heating calls while showers/taps are running, preventing false integral windup overshoot and spurious anomaly alerts.
- **Universal Battery Surveillance**: Multi-step battery resolver automatically locates battery charge percentages for all wireless room thermometers and radiator valves across Zigbee2MQTT, ZHA, and Tuya/Avatto.
- **Battery Health in Cards & Thermostats**: Live battery percentage is exposed directly in zone thermostat `extra_state_attributes` (`battery_level`) and visually integrated into the `ZoneEnergyCard` with color-coded health icons.

## [4.6.0] - 2026-10-05
### 🚀 Features
- **OpenTherm Modulating Dual-Drive**: Complete dual-drive architecture supporting both classic ON/OFF relay boilers (PWM duty cycles) and modulating OpenTherm gateways. Linearly maps house Heat Demand % (0-100%) to boiler water flow temperature (35°C - 75°C).
- **Setup Flow Wizard for OpenTherm**: Dedicated configuration steps to select OpenTherm gateway entities and set minimum/maximum water temperature limits without YAML.

## [4.5.0] - 2026-10-01
### 🚀 Features
- **Central Plant Health Monitoring**: Real-time tracking of burner ignition cycles per hour (<5 c/h optimal, >5 c/h wear warning) and cumulative 24h runtime hours.
- **Mechanical Anomaly Engine**: Automatic surveillance detecting stuck closed valves (heat called >45m with falling temperature) and ghost heating leakage (closed valve with rising temperature).
- **Passive Heat Intake (Apporto Passivo)**: Dedicated toggle per zone (`allow_passive_heat`) for open lofts and unvalved fan coils to suppress false ghost-heating alerts.
- **European Building Energy Metrics**: Real-time calculation of room theoretical energy class (A4 through G), thermal retention time (hours to drop 1.0°C), and radiator power sizing evaluation.
- **Interactive Lovelace Cards**: Central Plant Health card, Zone Energy Efficiency card, and automated diagnostics dashboard strategy view.

## [4.4.0] - 2026-09-25
### 🛠️ Diagnostics & Reliability
- **Home Assistant Native Diagnostics**: Downloadable device diagnostic dumps directly from Home Assistant settings.
- **Event Trace Ring Buffer**: Rolling history buffer recording state changes, TRV syncs, and boiler triggers for fail-safe debugging.

## [4.3.0] - 2026-09-15
### 🚀 Safety & TRV Hardware Sync
- **Anti-Frost Protection Safety Override**: Dedicated switch (`switch.multizone_thermostat_anti_frost_protection`) and threshold control (`number.frost_protection_temp`). Forces emergency heating at 100% demand when room temperature drops below frost threshold, ignoring open window and master off blocks.
- **Bidirectional TRV Hardware Sync**: Dynamic switches allowing physical setpoint and mode adjustments made on the TRV knob to reflect back into the virtual thermostat without echo loops.
- **Calendar Parsing Engine**: Enhanced parser supporting multi-command events, individual zone overrides, and persistent preset updates via the `SET` keyword.

## [3.1.0] - 2026-07-28
### 🚀 Features
- **Weather Compensation (Feed-Forward)**: Added dynamic adjustment of heating demand based on outdoor temperature sensor. This allows the system to proactively adjust boiler PWM cycles when it gets colder outside, preventing the house from losing temperature before the PID reacts. Configurable natively from the integration's Options Flow via a dedicated `Number` entity (Weather Curve).
## [3.0.1] - 2026-07-26
### 🛠️ Improvements
- **UI Config Flow**: Upgraded all dropdown menus in the configuration and options flow to use the native Home Assistant `EntitySelector`. This introduces a search bar, entity icons, and area grouping for much easier device selection (resolving community feedback).

## [3.0.0] - 2026-07-25
### 🚀 Major Features & Full Rewrite
- **Dynamic Autotuning (Hysteresis → PID)**: Starts in Hysteresis mode to learn the room's thermal behavior, then seamlessly switches to a highly precise PID algorithm for zero-swing temperature control.
- **PWM Engine**: Converts PID output percentage into mathematically perfect proportional ON/OFF cycles.
- **Ironclad Hardware Protection (Hard Locks)**: Strict enforcement of min_cycle_on and min_cycle_off directly on the boiler switch state changes, completely eliminating short-cycling risks.
- **Summer Anti-Seize**: Prevents mechanical seizing of valves and pumps during long summer inactivity (e.g. opens valves periodically after 7 days without triggering the boiler).
- **AutoNight / Sleep Mode**: Automatic scheduler integrated directly with Geofencing.
- **Global Presets Memory**: The system now dynamically memorizes the state (temperature & bypass) of every single room per preset (Comfort, Eco, Sleep, Away) without any YAML automation.
- **Primary vs Secondary Zones**: Secondary zones (like bathrooms or closets) can passively open their valves to steal heat, but can no longer trigger the boiler on their own.

### 🛠️ Refactoring & Optimizations
- **100% Async Event-Driven**: Polling loops have been eliminated. The coordinator only awakens upon real state changes, dramatically reducing CPU footprint.
- **Pylint & Flake8 Perfect Score**: Codebase fully audited and modernized, achieving 10.00/10 PEP8 compliance.
