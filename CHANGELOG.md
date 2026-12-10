# Changelog

## [6.0.37] - 2026-12-10
### Fix: OpenTherm Valve Sync During Hold, Multi-Device Discovery Guard & UI Clarity (#22)
- **OpenTherm `HOLD_ON` / `HOLD_OFF` ↔ Zone Switch PWM Sync (`boiler/opentherm_backend.py`, `sync_manager.py`) (#22)**:
  - Exposed `is_in_hold_on` / `is_in_hold_off` on `OpenThermBoilerBackend` (and ensured `is_modulating = True` is set consistently).
  - Open zone switches now stay open while OpenTherm is locked in `HOLD_ON` (preventing boiler deadheading against closed manifold valves), and stay closed while OpenTherm is locked in `HOLD_OFF` (avoiding out-of-phase valve cycling while the boiler is off), while still honoring Frost / Anti-Seize safety overrides.
- **Multi-Device OpenTherm Auto-Discovery Guard (`plant_diagnostics/anomalies.py`) (#22)**:
  - Narrowed the `config_entry_id` fallback scan so sensors on other devices under the same gateway integration (e.g. Wiren Board domestic water pressure sensors) are ignored unless they carry a boiler/OpenTherm naming hint, while preserving same-device and EMS-ESP `boiler_*` discovery.
- **UI Clarity & `Min Cycle OFF` Range (`config_flow/options_flow.py`, `strings.json`, `translations/*.json`, `number.py`) (#22)**:
  - Renamed `edit_weather_comp` to *Configure Outdoor Temperature Sensor* across all 6 languages and noted that the heating curve slope is adjusted via `Weather Curve` on `Master Control`.
  - Extended `Min Cycle OFF` upper limit from `60` to `120` minutes for high-inertia / non-condensing setups.
- **Roadmap (`ROADMAP.md`)**:
  - Recorded Issue #22 requests (Manifolds / Hydraulic Nodes, 0–10V mixing valve cascade PID with supply/return sensors, and ΔT variable-speed pump modulation) under Phase 12 for post-v6.1.0 evaluation.
- **Automated Tests**:
  - Added `tests/test_issue22_opentherm_valve_sync_and_discovery.py` (`335 passed`).

## [6.0.36] - 2026-12-06
### Fix: Anti-Frost Infinite Event Loop (#25) & Warning Deduplication
- **Prevent Self-Triggered Climate State Event Loops (`coordinator.py`) (#25)**:
  - `_async_on_climate_state_changed()` now ignores `state_changed` events where neither `state` nor relevant control input attributes (`current_temperature`, `temperature`, `preset_mode`, `zone_mode`, `master_hvac_mode`, `safety_fallback_active`, temperature unit) changed, preventing output-only attribute updates (e.g. `hvac_action`) from re-triggering the control loop.
- **Anti-Frost Demand Priority in ZoneController (`zone_controller.py`) (#25)**:
  - `ZoneController.async_update_zone()` now checks `is_zone_in_frost_emergency()` before zeroing demand on missing/faulty temperature sensors, DHW pauses, OFF mode, or sub-100% PID output, keeping demand stably at `100%` (`control_mode = "frost_emergency"`) instead of oscillating `100% ↔ 0%` against `FrostManager`.
- **Frost Warning Deduplication (`safety/frost.py`) (#25)**:
  - `FrostManager` now logs the Anti-Frost emergency warning once on entry per zone and resets the latch when the zone exits frost emergency or Anti-Frost is disabled.
- **Automated Tests**:
  - Added `tests/test_issue25_frost_loop_fix.py` (`331 passed`).

## [6.0.35] - 2026-12-05
### Fix: Relay Boiler / Zone Valve PWM Sync & Overshoot Fast-Close
- **❤️ Special Thanks**:
  - A huge thank you to **macleanj** for being the very first supporter to donate to this project! Your support means a lot and helps keep Multizone Thermostat growing. ☕🙏
- **Relay Boiler & Zone Switch PWM Synchronization (`sync_manager.py`, `pwm_engine.py`)**:
  - Enabled `phase_locked=True` on `ZoneSyncManager._local_pwm` and synced its cycle period with `RelayBoilerBackend`'s adaptive `pwm_interval`, eliminating out-of-phase double-PWM chopping that could starve switch-controlled rooms below setpoint.
  - Peak / co-peak switch zones driving a relay boiler now remain continuously open while the relay boiler itself modulates at their demand (above the trickle floor), delivering the exact requested duty cycle and preventing pump deadheading.
  - Sub-peak switch zones defer opening during a relay boiler's OFF pause and align their ON window to the boiler's ON window.
- **Overshoot Fast-Close for Switch Zones (`sync_manager.py`, `climate.py`)**:
  - Switch zones that exceed setpoint (`>= +0.05 °C`) with low residual demand (`< 25%`) now close promptly after a `60s` anti-chatter floor instead of being held open for the full boiler `min_cycle_on` (while still protecting against deadheading if the zone is the sole peak zone on a locked firing boiler), and suppress re-opening while already over target.
- **Switch-Only `hvac_action` Consistency (`climate.py`)**:
  - Switch-only zones now report `idle` when their valve is closed on negligible trickle demand (below `PWMEngine.min_effective_demand()`) or residual low demand while overshooting.
- **Automated Tests**:
  - Added `tests/test_relay_pwm_sync_and_overshoot_fixes.py` (`328 passed`).

## [6.0.34] - 2026-12-05
### Fix: OpenTherm `unknown` Recovery (#23), TRV Disabled-Calibration Sync (#24), Anti-Short-Cycling (#22) & Scheduler i18n
- **OpenTherm Gateway `unknown` State Recovery (`boiler/opentherm_backend.py`) (#23)**:
  - Proceed with setpoint/mode updates (`number.set_value`, `climate.set_temperature`/`set_hvac_mode`, `water_heater.turn_on`) and `ch_switch` commands when the OpenTherm entity recovers in `"unknown"` state after a gateway restart, while still skipping truly `"unavailable"` entities.
- **OpenTherm Anti-Short-Cycling (`boiler/opentherm_backend.py`, `coordinator.py`) (#22)**:
  - Wired `Min Cycle ON` / `Min Cycle OFF` cycle dwell protection (`HOLD_ON` at minimum flow temperature, `HOLD_OFF` dwell) on `OFF <-> ON` transitions while keeping continuous modulation free while firing.
- **TRV Direct Setpoint Sync with Calibration Disabled (`sync_manager.py`) (#24)**:
  - Prevented virtual setpoint offset compensation (`trv_curr - master_curr`) from shifting TRV targets in `Standard (direct setpoint)` mode when `TRV Calibration Mode` is set to `Disabled`, while preserving bounded overdrive in `Demand-Driven` mode; recorded `_pending_trv_targets` before dispatching `climate.set_temperature`.
- **Frontend Card 6-Language i18n (`frontend/src/`, rebuilt bundles)**:
  - Replaced remaining hardcoded Italian strings across the Scheduler time-slot editor modal (`openSlotModal`), baseline/preset selectors, and Preset Card (`it`, `en`, `ru`, `fr`, `de`, `es`).
- **Automated Tests**:
  - Added `tests/test_issues_23_24_ot_unknown_and_trv_sync.py` and `tests/test_opentherm_anti_short_cycle.py` (`322 passed`).

## [6.0.33] - 2026-12-03
### Fix: Comprehensive Codebase, Safety, Diagnostics, Schedule & Frontend Audit
- **Control Loop, Thermal Math, PWM & Autotune (`thermal_model.py`, `pwm_engine.py`, `zone_controller.py`, `autotune.py`)**:
  - Expanded `_cooling_window_history` / `_cooling_outdoor_samples` retention (`maxlen=360` with 60s / 0.05 °C throttling) so 90-minute passive cooling windows no longer evict early samples and stall on `Learning...`; evaluated `k_loss` consistency before raw-rate outlier rejection and fixed `get_weather_multiplier` `/ 0.15` normalization.
  - Fixed `PWMEngine` `phase_locked=True` `min_on` violation on cold start and cycle rollover.
  - Wired `CONF_ZONE_SENSOR_TIMEOUT`, rejected non-finite sensor readings, honored `manual_overrides` prior to autotune completion, bypassed `bypass` mode during frost/anti-seize, aborted initial learning cycles on `window_open`, and added `math.isfinite` checks in `PassiveAutotuneObserver`.
- **Boiler Backends, Demand Aggregator, Safety & Sync (`boiler/opentherm_backend.py`, `boiler/relay_backend.py`, `boiler/plant_orchestrator.py`, `demand_aggregator.py`, `safety/`, `sync_manager.py`, `coordinator.py`, `climate.py`)**:
  - Added safe `number` OFF-clamping, offline `ch_switch` shutdown when OpenTherm entity is unavailable while `ch_switch` is `on`, split `entity_confirmed_on` from flame `burner_on`, and frost/anti-seize hold bypass in `RelayBoilerBackend`.
  - Enforced frost priority ahead of DHW, excluded faulted zones (`_is_zone_faulted`), and preserved monotonic `WEIGHTED_AVERAGE` demand (`0.70` peak floor).
  - Saved/restored `_pre_frost_targets` and `_pre_frost_modes` across frost protection (including when `anti_frost_enabled` turns OFF), preserved frost-active zones on Master OFF, guarded anti-seize against DHW/frost collisions, added `_is_safety_open_override()` in `ZoneSyncManager`, and clamped TRV offsets to `[-3.0, 3.0]` °C with `<= 0.55` ack tolerance.
- **HA Entities, Aliases & Diagnostics (`const.py`, `coordinator.py`, `select.py`, `number.py`, `switch.py`, `sensor.py`, `__init__.py`, `plant_diagnostics/`)**:
  - Added `get_real_entity_id`, `resolve_zone_id_safe`, and `get_state_temp_unit` across coordinator, diagnostics, safety, selects, and sensors.
  - Fixed `ANOMALY_OVERSHOOT` false positives via `last_heating_target`, enforced >24h silent-sensor fault detection (`fallback_ok` guard), backported °F `to_celsius` conversion in `efficiency.py` & TRV fallback, added StorageManager-first restoration & option validation on selects, `None` PID values below min, and switch removal cleanup hooks.
- **Schedule, Calendar, Routines, Storage, Config Flow & Services (`schedule/`, `calendar_manager.py`, `calendar_parser.py`, `routine_manager.py`, `storage/storage_manager.py`, `config_flow/`, `__init__.py`, `zone_manager.py`)**:
  - Fixed Smart Return `sr_zones` completion when `scheduler_enabled=False`, persisted `async_clear_manual_override`, ported UTC DST subtraction & malformed slot block safety, added `5.0..35.0` finite calendar temp bounds & `away`/overlap guards, updated presence tracking when geofencing is OFF plus overnight `sleep -> pre_night` return, added corrupt JSON fallback & deadline-aware save debouncing, cleaned orphaned `zone_unique_ids`, added canonical slug collision checks, and added Voluptuous service schemas + `ServiceValidationError` handling.
- **Frontend Cards & Translations (`frontend/src/`, rebuilt bundles)**:
  - Backported `escapeHtml`, `celsiusToDisplay`, `celsiusDeltaToDisplay`, and `isZoneEntityMatch`, escaped HTML interpolations, added `dial_card.js` zero-dimension `NaN` guards & dynamic unit formatting, added `scheduler_card.js` °F conversions, added `summary_cards.js` dynamic entity discovery & listener cleanup, enforced `zone_energy_card.js` PID upper bounds, and added missing `sched_duplicate` translation for `de`.
- **Automated Tests**:
  - Added `tests/test_audit_fixes_v6_0_33.py` (`313 passed`).

## [6.0.32] - 2026-12-02
### Feat: Optional Manual OpenTherm Telemetry Sensor Overrides (Preserving Auto-Discovery)
- **Manual OpenTherm Sensor Overrides (`const.py`, `coordinator.py`, `plant_diagnostics/anomalies.py`)**:
  - Added 6 optional explicit override fields alongside `dhw_active_sensor`:
    - `opentherm_flow_temp_sensor` (Flow / boiler temperature, with unit conversion to °C)
    - `opentherm_return_temp_sensor` (Return water temperature, with unit conversion to °C)
    - `opentherm_pressure_sensor` (Water pressure)
    - `opentherm_modulation_sensor` (Burner modulation %)
    - `opentherm_flame_sensor` (Burner flame active state)
    - `opentherm_fault_sensor` (Boiler fault/error state or code, respecting non-fault filtering)
  - Auto-discovery from OpenTherm attributes and Entity Registry companion entities remains the default whenever any field is left blank; configured overrides take highest priority per metric.
- **UI Config & Options Flow + 6-Language Translations (`config_flow/`, `strings.json`, `translations/*.json`)**:
  - Added a collapsible **Manual OpenTherm Telemetry Sensors (Optional)** (`opentherm_sensors`) section in both initial OpenTherm setup and Options → OpenTherm Setup across `en`, `it`, `de`, `es`, `fr`, and `ru`.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_0_32.py` (`304 passed`).

## [6.0.31] - 2026-12-02
### Fix: PID Integral Unwind on Slight Overshoot (#21) & OpenTherm Non-Fault State Filtering
- **PID Lower-Bound Anti-Windup Unwind (`pid.py`)**:
  - Updated lower-bound anti-windup condition from `pre_output <= out_min and delta_i < 0` to require `self._integral <= min_i`, allowing positive steady-state `integral > 0` to unwind cleanly back toward `0.0` during minor overshoots (e.g. `+0.1 °C` above target where `P + I <= 0`) without inducing negative windup.
- **OpenTherm Empty & Benign Fault State Filtering (`plant_diagnostics/anomalies.py`)**:
  - Normalized and filtered empty/whitespace strings (`""`, `"   "`) and benign status strings (`"0.0"`, `"no error"`, `"no_fault"`, `"normal"`, `"clear"`, `"healthy"`, etc.) on both direct attributes and discovered companion fault/error entities, preventing false `OpenTherm generator fault alarm (Code: )` alerts.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_0_31.py` covering both fixes (`299 passed`).

## [6.0.30] - 2026-12-01
### Fix: Relay Runtime Tracking on Master OFF, In-Flight Cycle Hold Guards & Autotuner Min Cycle Duration
- **Boiler 24h Runtime Tracking on Master OFF (`boiler/relay_backend.py`)**:
  - Updated `RelayBoilerBackend.async_emergency_off()` to close `diag.record_boiler_state(False)` (and reset `_last_known_boiler_on` / pending OFF command) once the boiler switch confirms `off`, preventing `Boiler Daily Runtime (24h)` from climbing to `24.0 h` when Master is turned OFF while firing.
- **Prevent False `HOLD_OFF` / `HOLD_ON` on Concurrent Zone Ticks (`boiler/relay_backend.py`)**:
  - Skipped redundant `min_cycle_off` / `min_cycle_on` hold transitions in `RelayBoilerBackend.async_update()` while a matching `"on"` or `"off"` command is already in flight awaiting HA switch confirmation.
- **Autotuner Minimum Cycle Duration (`autotune.py`)**:
  - Raised the fallback minimum cycle duration in `PassiveAutotuneObserver._analyze_reaction_curve()` from `60s` to `MIN_CYCLE_DURATION_SECONDS = 180s` so ultra-short runs truncated by manual shutoff do not pollute learned PID gains.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_0_30.py` covering all three fixes (`297 passed`).

## [6.0.29] - 2026-12-01
### Feat & Fix: DHW Bumpless Integrator Hold (#21)
- **DHW Bumpless Integrator Hold (`pid_wrapper.py`, `zone_controller.py`)**:
  - Short Domestic Hot Water (DHW / ACS) draws (`<= 15 min` / `900s`) now hold the zone PID's steady-state `integral` across the pause while still clearing `dt` and derivative history (`clear_samples(preserve_integral=True)`), preventing demand from collapsing down to `P`-only (`e.g. 41% -> 6%`) after a brief hot water tap.
  - Prolonged DHW cycles (`> 15 min`), unknown start durations, or zones whose room temperature reached or exceeded `target_temp` during the DHW pause still reset `integral = 0.0` cleanly on resumption, and out-of-range/non-finite integrals are clamped/reset safely.
- **Automated Tests**:
  - Updated `tests/test_dhw_pid_reset.py` with bumpless short-DHW hold and post-DHW target-reached integral reset tests (`294 passed`).

## [6.0.28] - 2026-12-01
### Fix: Hysteresis Learning Stop Target, TRV Drift Offset Sync, OpenTherm Discovery & Underfloor Learning Thresholds
- **Hysteresis Learning Stop Threshold (`zone_controller.py`)**:
  - Stopped active heating demand cleanly at `target_temp` during hysteresis/autotuning learning instead of `max(target_temp, effective_target + 0.3)`, eliminating active heating above setpoint.
- **TRV Offset Calibration on Thermal Drift (`sync_manager.py`, `climate.py`)**:
  - Re-evaluates TRV `offset` calibration in both `_async_on_trv_changed` (via `async_sync_trv_offset_on_drift`) when the TRV's internal `current_temperature` drifts and the periodic `async_external_temp_heartbeat`, respecting existing deadband (`0.25 °C`), cooldown (`180s`), settle window, and Matter anti-ratchet protections.
- **OpenTherm Companion Sensor Discovery with Explicit DHW Sensor (`plant_diagnostics/anomalies.py`)**:
  - Always runs companion device/config-entry sensor discovery (`water_pressure`, `return_temperature`, `modulation_level`, `flame_active`, `fault_code`) when `opentherm_entity` is set, even if an explicit `dhw_active_sensor` is configured or DHW is active, while keeping explicit `dhw_active_sensor` authoritative over auto-discovered DHW flags.
- **Underfloor & High-Insulation Slow Cooling Learning (`thermal_model.py`, `plant_diagnostics/efficiency.py`)**:
  - Added a slow-cooling window (`MIN_SLOW_COOLING_WINDOW_SECONDS = 5400s`, `MIN_SLOW_COOLING_DELTA_C = 0.15 °C`) in `ThermalObserver` and aligned diagnostic thresholds (`cooling_rate >= 0.02 °C/h`, `heating_rate >= 0.05 °C/h`, `delta_t >= 5.0 °C`) in `efficiency.py` so radiant floor and well-insulated zones exit `"Learning..."` reliably.
- **Automated Tests**:
  - Added `tests/test_fixes_v6_0_28.py` covering all four fixes (`292 passed`).

## [6.0.27] - 2026-11-30
### Fix: PID Overshoot Integral Bleed, Scheduler Save Feedback, PWM Cold-Start & Sensor Reporting Docs
- **PID Overshoot Integral Bleed (`pid.py`)**:
  - Added exponential integral bleed (`OVERSHOOT_BLEED_MIN_THRESHOLD = 0.15 °C`, `OVERSHOOT_BLEED_TAU = 120s`, `OVERSHOOT_BLEED_MIN_TAU = 30s`) when room temperature exceeds target beyond `hot_tolerance` (`error <= -bleed_threshold`) with positive integral, clearing windup cleanly without disturbing steady-state holding around the setpoint.
- **Scheduler Card Save Confirmation & Error Toast (`scheduler_card.js`, `01_translations.js`)**:
  - Made `_saveProfileToServer` await `multizone_thermostat.save_schedule_profile` with `try/catch`, showing localized green confirmation or red error toast banners across all 6 languages (`it`, `en`, `ru`, `fr`, `de`, `es`) and rolling back the optimistic local cache on error.
- **PWM Cold-Start ON-Window Fix (`pwm_engine.py`)**:
  - Backported the `PWMEngine(phase_locked=True)` cold-start fix (`0 -> >0` demand) so fresh heating calls arriving in the second half of a grid window start immediately at `now` instead of skipping the first ON pulse.
- **Service Schema & Documentation (`services.yaml`, `docs/wiki/*`)**:
  - Aligned `set_pid_parameters` `ki` upper bound in `services.yaml` to `10.0`.
  - Added FAQ #11, troubleshooting row, and Setup Wizard tip (EN/IT) explaining how to tune wireless/battery temperature sensor reporting intervals (`<= 0.2 °C`, `10–15 min` max interval).
- **Automated Tests**:
  - Added `tests/test_pid_overshoot_bleed.py` covering overshoot bleed, `dt`-invariance, steady-state preservation, and Scheduler Card bundle verification.

## [6.0.26] - 2026-11-28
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
  - Added weather-invariant Newton cooling coefficient `k_loss` (`1/h`, plausible `0.001–0.25`) used as the primary Energy Class metric in `get_zone_energy_class()`, plus automatic self-healing reset of corrupted/out-of-range stored rates on startup.
- **PID Precision, Dynamic Smart Stop & Live `DemandSensor` Telemetry (`pid.py`, `zone_controller.py`, `sensor.py`)**:
  - Upgraded integral accumulation to trapezoidal integration (`0.5 * (last_error + error) * dt`) with a `0.03 °C` error deadband (`INTEGRAL_DEADBAND`).
  - Scaled Smart PID Smart Stop offset dynamically by real-time heating slope (`last_slope`), yielding `0` offset at steady-state/cooling so zones hold exact setpoint while preserving active warm-up braking and hysteresis Smart Stop.
  - Exposed live PID terms directly in `DemandSensor` (`sensor.multizone_brain_<zone>_demand`) attributes: `control_mode`, `p_term`, `i_term`, `d_term`, `integral_accumulator`, `error`, `set_point`, `raw_output`, `clamped_output`, `kp`, `ki`, `kd`, `weather_ff`, `smart_stop_offset`, and `window_open`.
- **Anti-Chattering `PWMEngine` & Adaptive Relay Boiler Period (`pwm_engine.py`, `boiler/relay_backend.py`)**:
  - Backported trickle-demand zeroing, enforced a strict single-pulse-per-cycle OFF latch (preventing intra-cycle double-switching), raised `CONTINUOUS_ON_THRESHOLD` to `95%` (preventing artificial off-pulses under high demand), and added optional `phase_locked` support.
  - Updated `RelayBoilerBackend` to compute a phase-locked adaptive PWM interval `max(900s, 2 * (min_on + min_off))` (`20 min` default with `5 + 5 min` protection, max 3 cycles/hr).
- **Automated Tests**:
  - Added `tests/test_community_fixes_v6_26.py`, `tests/test_math_upgrades_v6_26.py`, and updated `tests/test_boiler_subsystem.py` (283 tests passing).

## [6.0.25] - 2026-11-26
### Feat: Per-Zone Configurable Setpoint Temperature Step (`0.5°` / `0.1°`) (#20)
- **Per-Zone Temperature Step (`target_temp_step`)**:
  - Added native per-zone `"Setpoint Temperature Step"` dropdown (`0.5° (Standard)` default vs `0.1° (Fine / High-Resolution Sensor)`) in Setup & Options Flow (`config_flow/schemas.py`, `config_flow/__init__.py`, `config_flow/options_flow.py`), plus `step=0.1` on the zone *Base Target Temperature* field.
  - Wired `MultizoneVirtualThermostat` (`climate.py`) to expose the configured `target_temperature_step` (`0.5` or `0.1`, backward-compatible default `0.5`), while `sync_manager.py` continues rounding outbound commands to each physical TRV's own hardware step.
  - Exposed `target_temp_step` per zone in Home Assistant diagnostics (`diagnostics.py`).
- **Frontend & Translations**:
  - Added dynamic `getStep()` support to `dial_card.js` (removing hardcoded `0.5` drag rounding) and rebuilt Lovelace bundles (`multizone-thermostat-card.js` and `multizone-thermostat-card-v24.js`).
  - Added translations and descriptions across `strings.json` and all 6 locales (`en`, `it`, `de`, `es`, `fr`, `ru`) with 100% key parity.
- **Automated Tests**:
  - Added `tests/test_target_temp_step.py` (268 tests passing).

## [6.0.24] - 2026-11-25
### Fix & Hardening: PID/Autotuner Hardening, PID Diagnostics & TRV Offset/Disabled Fixes (#18, #19)
- **TRV Calibration `Disabled` Mode & Offset Anti-Ratchet Fixes (#18)**:
  - Added `"disabled"` option (`Disabled (No Offset / External Temp Push)`) to per-zone `trv_calibration_mode` in Config/Options Flow (all 6 locales + `strings.json`), disabling all calibration writes and external-temp heartbeats while keeping `demand_driven` (Bounded Overdrive) active — ideal for TRVs using native Matter/Zigbee binding to external room sensors (e.g., Eve Thermo + IKEA Timmerflotte).
  - Fixed TRV offset ratchet and `0.0` write spam in `sync_manager.py`: removed `or current_calib_value == 0.0` forced writes, added `0.25 °C` error deadband, `180 s` minimum write cooldown, `300 s` settle window anti-ratchet, external manual reset detection (`_last_written_calib`), and unresponsive TRV stall protection (`offset_stalled` in `trv_health` after 2 unresponsive writes).
- **PID Controller, Autotuner Hardening & Diagnostics (#19 + Community PID Improvements)**:
  - Added coherent median `(L, slope)` FOPDT aggregation and physically bounded gain derivation in `autotune.py` (`MIN_TI_SECONDS = 900.0`, `MAX_AUTOTUNE_KI = 0.15`, `MAX_TD_SECONDS = 60.0`, `MAX_AUTOTUNE_KD = 500.0`), plus warm-start idle ramp guard (`1800 s` gap reset), `t0 = min(t0, max_slope_t)`, `L <= 14400 s` cap, and `[0.5x, 2.0x]` baseline weekly drift clamp with `rollback_to_baseline()`.
  - Upgraded `pid.py` and `pid_wrapper.py`: 15-minute least-squares derivative with `0.105 °C` quantization anti-flicker guard (`MIN_DERIVATIVE_TEMP_SPAN`), conditional integration + back-calculation anti-windup, smart setpoint-drop integral reset (`>= 1.5 °C` drop resets integral; warm-up raises preserve it), monotonic clock, `math.isfinite()` guard, sample-2 throttle fix, `max_dt = 600 s`, dead-sensor timeout reset, and `Ki` UI number upper bound raised to `10.0`.
  - Added live `pid_state` breakdown in Home Assistant diagnostics (`diagnostics.py` / `pid_wrapper.py`): `p_term`, `i_term`, `d_term`, `integral_accumulator`, `raw_output`, `clamped_output`, `last_error`, `set_point`, `derivative_window_s`, and `derivative_limit`.
  - Fixed weather feed-forward (`thermal_model.py`, `zone_controller.py`) so `weather_curve <= 0.0` yields `0.0` (no phantom `0.5` multiplier) and OpenTherm zones skip redundant zone-level weather FF (avoiding double compensation with `opentherm_backend.py`).
- **Resilient Zone Actuation**:
  - `async_sync_switches()` and `async_sync_proportional_valves()` now command `STATE_UNKNOWN` entities (skipping only `STATE_UNAVAILABLE`), and `async_pwm_tick()` uses level-triggered resync.
- **Automated Tests**:
  - Added `tests/test_issues_18_19_pid_trv_fixes.py` (262 tests passing, 100% translation key parity across 6 languages).

## [6.0.23] - 2026-11-24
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
  - Added dedicated test suite `tests/test_actuator_inversion.py` covering standard and inverted actuation, state filtering, and voltage/percentage scaling (254 tests passing).

## [6.0.22] - 2026-11-21
### Feat & Fix: 3-Layer TRV Architecture (Discussion #13) & Auto EMA PID Baseline Seeding (#54)
- **TRV Layer 1 — External Temperature Feed & Sensor Source Switching**:
  - Added per-zone `trv_calibration_mode` (`"auto"` default, `"offset"`, `"external"`) with automatic detection of `external_temperature_input` entities, °C/°F conversion, step rounding, min/max clamping, `1200 s` anti-offline heartbeat keep-alive, and `60 s` jitter rate-limit (`<= 0.1 °C`).
  - Added optional per-TRV `trv_sensor_selects` (`select.*`) in Setup/Options TRV Calibration flows to switch TRVs between remote/external and local/internal sensor sources (filtering out `"offline"` options) and revert safely when `safety_fallback_active` triggers.
- **TRV Layer 2 — Demand-Driven Valve Mode (`trv_control_mode: demand_driven`)**:
  - Added optional per-zone `trv_control_mode` (`"standard"` default vs `"demand_driven"`), `trv_open_boost` (default `+1.5 °C`), and `trv_close_offset` (default `1.0 °C`) with `>= 5%` open / `0%` close hysteresis, `60 s` anti-chatter debounce, `10 s` evaluation tick (including `check_sensor_staleness()`), and idle no-chatter guard.
  - Bounded overdrive `min(trv_max, eff_room + trv_open_boost, eff_target + trv_open_boost)` automatically reverts to `"standard"` mode on room sensor dropout/fallback while preserving relative `physical_sync` dial deltas.
- **TRV Layer 3 — Unified Hydraulic Guard & Active Diagnostics**:
  - Extracted shared `boiler/valve_readiness.py` supporting both valve position attributes (`> 10%`) and `hvac_action` fallback (`"heating"` vs `"idle"`/`"off"`/`"cooling"`), enforcing `HOLD_TRV_CLOSED` (up to `120 s` max) and `valve_delay` across Relay and OpenTherm cold-starts (without cutting an already-running burner).
  - Added non-blocking active diagnostic `trv_not_opening` (`ANOMALY_TRV_NOT_OPENING`) when zone heating demand `> 20%` and central generator is ON for `> 5` minutes while all zone TRVs report closed/idle.
- **PID Auto EMA Baseline Seed UI & Backend Hardening**:
  - Added a "Manual Override / Auto EMA Baseline" mode switcher, `0–100%` gain scaling hint, and 3-field `Kp / Ki / Kd` baseline seed form in `zone_energy_card.js` (with `#pid-modal-cancel` re-translation on every modal open across all 6 languages) and rebuilt `multizone-thermostat-card*.js`.
  - Preserved pure PI mode (`Kd = 0.0`) across `PassiveAutotuneObserver` weekly EMA updates and storage restarts (`_seeded_pi_only`), fixed `Kp < 10.0` weekly EMA step clamping, guarded `async_set_zone_pid` partial seeding against idle/empty `Kp` and untouched override loss, and fixed `set_pid_parameters` manual unlock switch ordering.
- **Bilingual Documentation**: Updated `README.md` and EN/IT wiki pages (`setup_wizard.md`, `diagnostics_safety.md`, `faq_troubleshooting.md`, `entities_services.md`).

## [6.0.15] - 2026-11-15
### Fix: Prevent Duplicated Zone Dial Cards & False "Zona Esclusa / Bypass" Cards on Dashboard
- **Root Cause**: `MultizonePIDManualUnlockSwitch` and `MultizoneZonePIDNumber` exposed a `climate_entity` state attribute; the Lovelace dashboard strategy (`dashboard_strategy.js`), `autoDiscoverSwitch` (`02_helpers.js`), and `scheduler_card.js` treated every `switch.*`/`select.*` with `climate_entity` as a zone mode controller, spawning a duplicate Dial Card per zone locked as "Zona Esclusa / Bypass" because PID Manual Unlock defaults to `OFF`.
- **Backend Fix**: Replaced `climate_entity` with `target_climate_entity` and added `multizone_type` (`pid_manual_unlock` / `pid_parameter`) on PID control entities (`switch.py`, `number.py`).
- **Frontend Fix**: Excluded `pid_*`/`split_*` and PID auxiliary entities across `dashboard_strategy.js`, `02_helpers.js`, and `scheduler_card.js`, deduplicated zone discovery in `generateView`, and prioritized `select.*` zone mode entities over legacy `switch.*` fallbacks.

## [6.0.14] - 2026-11-14
### Feat: Manual PID Controls on Master Control, Continuous Weekly EMA Autotuning, Master Demand 0% Fix & Scheduler Timeline/Preset Sync (#12)
- **Master Control PID Inspection, Manual Override with Safety Lock & Autotuner Reset**:
  - Added per-zone `Kp`, `Ki`, and `Kd` `number` entities (`MultizoneZonePIDNumber`), per-zone `PID Manual Unlock` safety `switch` (`MultizonePIDManualUnlockSwitch`, locked/OFF by default), and `Reset Autotuner` `button` (`MultizoneResetAutotuneButton`) on the Master Control device — keeping Config Flow and Options Flow clean without PID setup prompts.
  - Added Home Assistant services `multizone_thermostat.set_pid_parameters` and `multizone_thermostat.reset_autotune`.
  - Added PID inspection panel in the Frontend Zone/Energy card showing 3 read-only grey boxes (`Kp`, `Ki`, `Kd`) with live autotuner gains and a safety confirmation modal to unlock/override or reset parameters.
- **Continuous Weekly Smoothed EMA Autotuning**:
  - After completing the initial 3 learning cycles, `PassiveAutotuneObserver` collects high-demand heating ramps (`demand >= 85%`) during normal operation and applies a weekly median-filtered EMA refinement clamped to ±10% per week, while preserving any manually overridden PID gain (`Kp`, `Ki`, `Kd`).
  - `ThermalObserver` gates `heating_rate` EMA updates on high demand (`demand >= 70%`) with duty-cycle normalization.
- **Master Demand Sensor 0% Fix & Canonical Entity Resolution**:
  - Added proactive zone evaluation (`_async_refresh_zones_proactively()`) on `PlantOrchestrator` startup and periodic updates, fallback demand calculation in `MultizoneMasterDemandSensor`, and canonical zone ID resolution (`resolve_zone_id`) when Home Assistant climate entity IDs are renamed or aliased.
- **Weekly Scheduler Timeline & Global Preset Sync (#12)**:
  - Fixed `.time-ruler` 12-interval alignment (`leftPct = (i * 100) / 12`) in `scheduler_card.js` so hour labels, scheduled blocks, and the red current-time cursor align cleanly.
  - Added the `"🏠 Tutte le Zone (Generale)"` master summary row, dashed baseline gap blocks, and amber manual override blocks on the timeline.
  - Synchronized the `Global Preset` select entity with the active weekly schedule while respecting geofencing `away` and temporary manual overrides.

## [6.0.13] - 2026-11-12
### Feat: Master Demand sensor
- New `Master Demand` sensor (Master Control device, Sensors tab): aggregated demand (%) actually sent to the boiler. Attributes: `master_on`, `boiler_status` (reason), `peak_zone`, `strategy`, `dhw_active`, `frost_emergency`, per-zone primary/secondary demands. Shows 0 with reason `Master OFF` when the Master is off.

## [6.0.12] - 2026-11-12
### Fix: Master card stuck on 'Caricamento...' / 'Caldaia: OFF'
- Regression since 6.0.7: the frontend refactor called `findBoilerEntity()` but never defined it, so the Master card threw a ReferenceError and never updated. Helper restored (boiler_switch attribute on master, boiler_entity_id on zones, name fallback).
- Master card telemetry shows `Caldaia: OFF (richiesta calore)` when zones are heating but the boiler switch is off.

## [6.0.11] - 2026-11-12
### Diagnostics: boiler relay logging
- Boiler `status_reason` changes are now logged at INFO with switch state, demand, Master and DHW state.
- `Boiler forced ON/OFF` promoted from DEBUG to INFO (with reason).
- WARNING (once) when heat demand exists but the boiler switch is `unavailable`/`unknown`/missing.
- INFO (once) when the Master switch is OFF and forces the boiler OFF.

## [6.0.10] - 2026-11-11
### Feat: Centralized / Condo Heating Support without Local Boiler Hardware (#11)
- **Centralized Heating Mode (`MODE_CENTRAL`)**:
  - Added native support for apartment installations connected to centralized / condominium heating plants where no local boiler switch or OpenTherm entity exists.
  - Introduced `CentralizedBoilerBackend` providing transparent demand tracking and human-readable reason strings (`CENTRALIZED - Active (Demand: X%)` / `CENTRALIZED - Idle`) without triggering phantom switch calls.
- **Config Flow & Options Flow Streamlining**:
  - Selecting *Centralized / No Boiler (Condominiale)* in Step 1 skips the boiler relay / OpenTherm configuration steps and navigates directly to zone setup.
  - In Options Flow, users can seamlessly transition between Relay, OpenTherm, and Centralized modes without requiring dummy switch entities.
- **Fail-Safe Operation**:
  - Master OFF and emergency routines gracefully coordinate zone valves while safely idling the centralized backend.

## [6.0.9] - 2026-11-10
### Fix: EMS-ESP Multi-Device DHW Activity Detection & Custom DHW Entity (#10)
- **Multi-Device Integration Auto-Discovery**:
  - Traverses all entity registry entries across the integration's config_entry_id (resolving architectures where thermostat, boiler, and solar devices are split across separate Home Assistant device IDs, such as EMS-ESP).
  - Enhanced pattern matching for DHW active states (including dhw_charging, dhw_active, is_charging).
  - Strict filtering out of configuration / setting entities (e.g. _activated, _presence, etc.) to prevent false-positive DHW active status.
- **Configurable DHW Active Sensor in UI**:
  - Added optional dhw_active_sensor selector to both Config Flow and Options Flow in Relay and OpenTherm boiler modes.
  - Automatically suggests and pre-fills discovered DHW sensors while allowing full custom entity override (binary_sensor, sensor, input_boolean).
- **Relay Mode & Standalone EMS-ESP Fallback**:
  - Direct runtime fallback to check well-known EMS-ESP sensors (binary_sensor.boiler_dhw_charging, binary_sensor.dhw_charging) when operating in relay mode or without OpenTherm binding.

## [6.0.8] - 2026-11-09
### Fix: Persistent Autotuner State on Intermediate Cycles
- **Intermediate Learning Cycle Persistence**:
  - Saved autotuner progress to persistent `.storage` upon the completion of every valid cycle (1/3, 2/3, 3/3) rather than exclusively waiting for full completion (`STATE_COMPLETED`).
  - Guarantees learning progress is retained across Home Assistant restarts and integration reloads.

## [6.0.7] - 2026-11-07
- Bumped version for release.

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
