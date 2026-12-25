# 🗺️ Multizone Thermostat — Public Project Roadmap

Welcome to the **Multizone Thermostat** project roadmap! This document outlines our completed milestones, current engineering focus, and upcoming functional enhancements.

---

## 🌟 Vision & Architecture

Multizone Thermostat transforms Home Assistant into an **autonomous, self-learning thermal orchestrator**. Following our **v5.0.0 Modular Architecture refactoring**, every subsystem (Plant Orchestrator, Zone Controllers, Safety Watchdogs, Diagnostics, and Storage) operates under the Single Responsibility Principle, backed by automated integration test suites.

---

## ✅ Completed Milestones

### Core Releases (v3.0 → v4.7)
- [x] **Dynamic Autotuning (Hysteresis → Silent PID)**: Automatically learns room thermal dispersion and transitions to self-tuned PID regulation.
- [x] **PWM Regulation & Hardware Hard Locks**: Proportional ON/OFF duty cycles with strict `min_cycle_on` and `min_cycle_off` physical boiler switch protection.
- [x] **Hierarchical Zone Modes**: Primary (boiler-igniting), Secondary (passive heat stealing), and Bypass zones.
- [x] **Valve Opening Delay & Safety Verification**: Protects circulator pumps from pumping against closed thermoelectric actuators; re-verifies safety conditions before ignition.
- [x] **Summer Anti-Seize & Anti-Frost Overrides**: Periodic valve exercising during idle months and emergency 100% frost heating.
- [x] **Dual Boiler Drive (Relay PWM & OpenTherm Modulating)**: Linear mapping of house Heat Demand (0–100%) to water flow temperature ($35^\circ\text{C} - 75^\circ\text{C}$).
- [x] **Advanced Boiler Supervision & Diagnostics**: Telemetry tracking (cycles/hour, 24h runtime), anomaly engine (stuck valves, ghost heating), and European energy class estimation.
- [x] **Sensor Timeout Watchdog & TRV Fallback**: Immediate fallback to TRV internal sensors when wireless sensors disconnect or deplete batteries.

### Modular Core & Refactored Foundation (v5.0.0 → v5.0.3)
- [x] **Modular SRP Architecture (v5.0.0)**: Decomposed monolithic coordinator into modular services (`zone_controller`, `demand_aggregator`, `zone_manager`, `calendar_manager`, `routine_manager`).
- [x] **Post-DHW Bumpless Recovery (v5.0.0)**: Automatic zero-demand suppression and bumpless PID integral reset upon domestic hot water tap closure.
- [x] **Monotonic Clock Discipline (v5.0.0)**: Internal timings migrated to `time.monotonic()` for total immunity against NTP jumps and DST changes.
- [x] **Proportional & 0–10V Valve Actuation (v5.0.1)**: Direct opening percentage (0–100%) and analog voltage (0.0–10.0 V) control for underfloor heating, fancoil valves, or direct-pin TRVs (`valve` & `number` entities) with command anti-jitter deadband.
- [x] **Collapsible Config Flow UI (v5.0.1)**: Accordion sections for clean setup of TRVs, Proportional valves, Relays, and Protections.
- [x] **Preset Manual Memory & Cooldown Hardening (v5.0.2)**: Dynamic retention of manual setpoint modifications and relay protection.
- [x] **Config Flow Robustness (v5.0.3)**: Fully resilient entity discovery and validation on Home Assistant's `EntityRegistry`.

### Plant Regulation, Climate Sync & Dual OpenTherm (v5.1.0 → v5.1.2)
- [x] **Guided Dual-Path Setup in Config Flow (Phase 8)**: Option 1 for climate-based OpenTherm gateways (auto attribute telemetry extraction); Option 2 for decoupled discrete gateways (`number` + `switch`).
- [x] **Authoritative Hardware Climate Sync (Phase 9)**: Opt-in authoritative mode source for physical wall thermostats (e.g., Vimar, Bticino) propagating manual OFF states without setpoint corruption.
- [x] **Configurable Demand Aggregator Strategies & Zone Weights (Phase 10)**: Selection of plant formulas (`MAX`, `WEIGHTED_AVERAGE`, `SUM_CAPPED`) with live entity selector and zone weight multipliers.
- [x] **Dynamic Feed-Forward Weather Curve ($T_{\text{ext}} \rightarrow T_{\text{flow}}$) (Phase 10)**: Continuously adapts boiler flow temperature based on real outdoor temperature and building thermal retention time.
- [x] **Hydraulic Anomaly Detection Engine (Phase 10)**: Automated supervision identifying stuck-closed valves (`> 75 min` at 99%+ demand), ghost heating, TRV non-opening (`trv_not_opening`), and plant/sensor faults (superseded legacy `ANOMALY_AIR_IN_RADIATOR` constant).
- [x] **Startup Availability Guards & Command De-Duplication (v5.1.2)**: Entity readiness verification during late Zigbee2MQTT startup and suppression of duplicate 10s OFF MQTT spam.

### Advanced Weekly Scheduling & Next-Gen Lovelace UI (v6.0.0 → v6.0.2)
- [x] **Independent Per-Zone Presets per Time Block (Phase 6)**: Ability to assign distinct presets to different rooms within the same scheduled block without duplicated temperature matrices.
- [x] **Deterministic Baseline Preset for Schedule Gaps (Phase 6)**: Configurable default preset (e.g. `Eco`) automatically applied outside scheduled time blocks.
- [x] **Multi-Profile Management (Phase 6)**: Native storage-backed engine supporting *Standard*, *Holiday/Festivo*, *Smart Working*, and custom profiles with background editing.
- [x] **Temporary Profile Activation with Auto-Reversion (Phase 6)**: Activate alternate profiles with expiration timestamps and automated fallback to baseline.
- [x] **Predictive Smart Start Schedule Synchronization (Phase 6)**: 12h thermal horizon calculating staggered pre-heating times per room to reach target comfort at the exact scheduled minute.
- [x] **Smart Override vs. Explicit OFF Rules (Phase 6)**: Temporary overrides expire at next slot transition, while intentional manual OFF (`HVACMode.OFF`) is permanently protected from unwanted re-activation.
- [x] **Dedicated Mobile-Optimized Weekly Timeline Card (Phase 7)**: Synchronized 24h matrix view, quick duration pills, batch multi-day slot modal, and full multi-language localization.
- [x] **"Smart Return" (Pianifica Rientro) Arrival Planner & Auto-Wake (Phase 7)**: Arrival planner with thermal radar and automatic plant wake-up from master OFF.
- [x] **UI Polish, Single-Column Wrapping & Strategy View Compatibility (v6.0.1 / v6.0.2 - PR #8)**: Responsive layout stacking for top header cards, robust navigation fallback, and seamless support for Lovelace strategy views.

### Hardening, Actuator Precision & SIMC/Sensorless Upgrade (v6.0.23 → v6.0.26)
- [x] **Normally Open (NO) Output Inversion (`v6.0.23` - #17)**: Added `invert_switch` for NO PWM relays and `invert_valve` for reverse-acting proportional / 0–10V valves.
- [x] **TRV `Disabled` Mode, Offset Anti-Ratchet & PID Diagnostics (`v6.0.24` - #18, #19)**: Added `disabled` TRV calibration mode (for native Matter/Zigbee binding), offset deadband/cooldown/`offset_stalled` protection, 15-minute least-squares derivative with anti-flicker guard, coherent median FOPDT, and live JSON `pid_state`.
- [x] **Per-Zone Setpoint Step `0.5° / 0.1°` (`v6.0.25` - #20)**: Configurable high-resolution `target_temp_step` across backend, Config/Options Flow, Lovelace Dial/Scheduler cards, and 6-language translations.
- [x] **SIMC Autotuner, Sensorless `ThermalObserver`, Anti-Chattering PWM & Live `DemandSensor` Telemetry (`v6.0.26`)**: Comfort-tuned SIMC gain derivation with OLS slope regression, weekly EMA overshoot guardrail & auto-rollback, trapezoidal PID with `0.03 °C` deadband and dynamic zero-offset Smart Stop, sensorless draft/rebound detection + weather-invariant Newton `k_loss`, single-pulse anti-chattering PWM with `95%` continuous-ON threshold, and live `p_term`/`i_term`/`d_term` attributes directly on `DemandSensor`.

---

## 🚀 Active Roadmap & Upcoming Features

### Phase 11 — Hybrid Multi-Generator, Room Split Climate & Solar Self-Consumption (v6.1.0-beta)
*Complete documentation and guide available in [`hybrid_energy.md`](docs/wiki/hybrid_energy.md).*

- [x] **Dual-Level Heating Architecture (Central Hydronic + Room Air Splits)**:
  - **Central Hydronic Drive**: Coordinated bivalent staging between primary Heat Pump (PDC) and auxiliary/peak Gas Boiler on the shared water loop with **7 priority modes** (`auto`, `hybrid`, `combined`, `electric_only`, `gas_only`, `gas_priority`, `electric_priority`).
  - **Room Direct Expansion Actuators**: Integration of room-level AC/heat pump split units (`climate.*` entities) as secondary/auxiliary climate actuators with automatic hydronic decoupling.
- [x] **Configurable Split Operational Roles & Runtime Master Controls**:
  - Per-zone role configuration: *Heating Only*, *Cooling Only*, or *Both (Heat & Cool)*.
  - Global Dashboard Master Switches for immediate runtime control without re-configuration:
    - `switch.master_control_allow_split_heating` (Toggle Split Heating ON/OFF globally).
    - `switch.master_control_allow_split_cooling` (Toggle Split Cooling ON/OFF globally).
  - Per-zone runtime behaviors: *Solar Priority*, *Thermal Shock / Quick Heat Boost* ($\Delta T \ge 1.5^\circ\text{C}$), and *Real Room Sensor Injection* (bypassing the ceiling probe).
  - Single-room independent split run button with safety lockout when Master is active.
- [x] **Solar Self-Consumption & Off-Grid Inverter Clipping Engine**:
  - Runtime priority selector (`select.master_control_heat_source_priority`).
  - Multiple solar surplus detection methods: Inverter Clipping / Curtailment detection without export, Grid Export threshold, and EMHASS / Predbat predictive optimizers.
  - Active battery anti-discharge safeguard (timeout after 5 min of continuous discharge >150W reverts to gas) and minimum SoC night reserve.
  - Free solar thermal over-heating offset ($0.0^\circ\text{C} \dots +3.0^\circ\text{C}$) and 10-minute anti-chatter compressor protection.
- [x] **Summer Cooling & Dual-Track Climate Engine**:
  - Seasonal Master Mode Switch (`HVACMode.HEAT` / `HVACMode.COOL`).
  - Dual-track PID loops (`_pids_heat` vs `_pids_cool`) and passive SIMC cooling autotuner.
  - Dual-track isolated preset memory (`presets_heat` and `presets_cool`).
  - Visual Twin Lovelace cards with 14px dial stroke, direct arc touch, and active heat source badges.
- [x] **Native Adaptive Telemetry & PID/Plant Charts Card (`v6.1.0-beta.22`)**: Dedicated `telemetria` subview (`multizone-thermostat-telemetry-card`) with 100% auto-discovery, zero-dependency interactive SVG charts adapting automatically to control mode (Smart PID vs Hysteresis), actuator class, and central generator (`opentherm`, `relay`, `heat_pump`, `centralized`), plus one-click **`📋 Copy Support Snapshot`** and modal fallback for custom dashboards.
- [x] **Flexible Zone Roles (`hydronic`, `diagnostic_only`, `independent` — `v6.1.0-beta.24`)**: Per-zone role selection allowing sensor-only passive diagnostic zones (`cooling_rate`, `k_loss`, Energy Class, anomaly monitoring without actuators or boiler calls, upgradable later while preserving `thermal_models`) and standalone `independent` climate/PID/scheduler zones isolated from central heating generators.

---

### Phase 12 — Long-Term Research & System Evolutions
- [ ] **Hydraulic Nodes / Manifolds (`Master → Manifold → Zones`) & Secondary Loop Control** *(requested in #22, post-v6.1.0)*:
  - **Hydraulic Zone Clustering**: Optional intermediate manifold/floor grouping aggregating room heat demand to the central generator while independently managing manifold hydraulics and minimum loop flow to prevent overpressure on circuits without differential bypass.
  - **0–10V Mixing Valve Cascade PID & Manifold Supply/Return Sensors**: Secondary closed-loop PID controller regulating a 0–10V mixing valve against a downstream manifold supply temperature sensor and UFH curve, with fail-safe sensor-loss clamping (always paired with an independent mechanical safety thermostat on the manifold).
  - **Variable-Speed Circulation Pump Modulation ($\Delta T$ & Overrun)**: Optional PWM / 0–10V pump speed control (e.g. Grundfos Alpha1) driven by manifold supply/return $\Delta T$ and active demand, enforcing minimum flow floors and boiler post-circulation overrun.
- [ ] **Dynamic Hourly Energy Tariffs (Nord Pool / PUN)**: Automated thermal storage shifting based on variable day-ahead electricity prices.

---

## 💬 Community Feedback & Contributions

We actively encourage feedback, real-world hardware test reports, and feature proposals!
- Submit bug reports and architectural discussions on [GitHub Issues](https://github.com/alex-military/multizone-thermostat/issues).
- Join the project discussion thread on the [Home Assistant Community Forum](https://community.home-assistant.io/t/multizone-thermostat-v3-smart-pid-pwm-geofencing-100-ui-no-yaml/1018712).
