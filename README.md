# Multizone Thermostat — Home Assistant Custom Integration

[![GitHub Release](https://img.shields.io/github/v/release/alex-military/multizone-thermostat?color=cyan&style=flat-square)](https://github.com/alex-military/multizone-thermostat/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)
[![HACS](https://img.shields.io/badge/HACS-Custom_Integration-orange.svg?style=flat-square)](https://hacs.xyz/)
[![Official Wiki](https://img.shields.io/badge/Official%20Wiki-EN%20%2F%20IT-0ea5e9?style=flat-square&logo=googlechrome&logoColor=white)](https://alex-military.github.io/multizone-thermostat/)
[![Support on Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20Me-FF5E5B?style=flat-square&logo=ko-fi&logoColor=white)](https://ko-fi.com/Z8L52A8URQ)
[![GitHub Sponsors](https://img.shields.io/badge/Sponsor-%2430%2Fmo%20Goal-EA4AAA?style=flat-square&logo=GitHub-Sponsors&logoColor=white)](https://github.com/sponsors/alex-military)

A comprehensive, 100% UI-configured custom integration for Home Assistant providing **multi-zone climate control**, **central plant supervision**, **adaptive PID autotuning**, and **building energy diagnostics** — with zero YAML automations required.

<table>
  <tr>
    <td align="center" width="50%">
      <b>🔥 Winter Heating (Gas Boiler &amp; Split Heat)</b><br><br>
      <img src="docs/wiki/images/dashboard_winter.jpg" alt="Winter Heating Dashboard" width="100%">
    </td>
    <td align="center" width="50%">
      <b>❄️ Summer Cooling (Electric Split &amp; Dual-Track)</b><br><br>
      <img src="docs/wiki/images/dashboard_summer.jpg" alt="Summer Cooling Dashboard" width="100%">
    </td>
  </tr>
</table>

---

## 📚 Official Documentation Wiki & Live Simulator

All detailed guides, configuration references, services, YAML examples, and troubleshooting live in our **Official Bilingual Wiki**:

[![Launch Official Wiki & Simulator](https://img.shields.io/badge/Official%20Wiki%20%26%20Simulator-GitHub%20Pages-0ea5e9?style=for-the-badge&logo=googlechrome&logoColor=white)](https://alex-military.github.io/multizone-thermostat/)

- 📖 **Official Wiki (English)**: [https://alex-military.github.io/multizone-thermostat/](https://alex-military.github.io/multizone-thermostat/)
- 📖 **Wiki Ufficiale (Italiano)**: [https://alex-military.github.io/multizone-thermostat/wiki/index.html#/it/home](https://alex-military.github.io/multizone-thermostat/wiki/index.html#/it/home)
- 🎮 **Interactive Live Simulator**: [https://alex-military.github.io/multizone-thermostat/wiki/simulator.html](https://alex-military.github.io/multizone-thermostat/wiki/simulator.html) (6 languages)
- 🚀 **[Project Roadmap](ROADMAP.md)** &nbsp;|&nbsp; 📋 **[Changelog](CHANGELOG.md)**

---

## ✨ Key Features

### Core Climate & Zone Management
- 🖥️ **100% UI Config & Options Flow**: Guided setup wizard with per-zone **`0.5°` / `0.1°`** setpoint precision — zero YAML required.
- 🔥 **Flexible Boiler & Plant Control**: Supports **ON/OFF Relay (PWM)** with anti-chattering protection, **Modulating OpenTherm**, and **Centralized / District Heating**.
- 🧠 **Adaptive SIMC Autotuning & Thermal Model**: Passively learns room response via OLS regression to tune **SIMC PID** gains, with dynamic Smart Stop, overshoot auto-rollback, and a sensorless thermal observer.
- 🏠 **Hierarchical Zone Modes**: Switch each zone between `Primary`, `Secondary` (passive heat sharing), and `Bypass` directly from Lovelace cards.
- 🎛️ **Broad Actuator Support**: Smart TRVs (multi-TRV aggregation, dial sync, external temp feed, bounded overdrive), **0–100% / 0–10V proportional valves**, and **PWM relays** (including Normally Open / inverted logic).
- 📅 **Scheduling, Geofencing & Smart Return**: Visual 24h schedule matrix, Local Calendar integration, presence presets, and predictive pre-heating.

### Hybrid Plant, Cooling & Solar
- 🔄 **Bivalent Central Plant**: Arbitrates between Gas Boiler and Hydronic Heat Pump across **7 priority modes** (`auto`, `hybrid`, `combined`, `electric_only`, `gas_only`, `gas_priority`, `electric_priority`).
- ❄️ **Room Split AC Integration**: Per-zone split units with ceiling sensor offset compensation, Quick Heat Boost, and automatic hydronic decoupling.
- ☀️ **Off-Grid & Solar Self-Consumption**: Inverter anti-clipping, battery discharge protection, night SoC reserve, and **EMHASS / Predbat** bridge.
- 🌡️ **Four-Season Dual-Track Engine**: Independent winter/summer preset memories, dual-track PID loops, and indoor dew-point anti-condensation.

### Safety, Diagnostics & Lovelace UI
- 🛡️ **Plant & Pipe Safeguards**: Anti-short-cycle timers, motorized valve & TRV hydraulic readiness guards, summer anti-seize exercise, anti-frost protection, and window-open cutouts.
- 🚨 **Hydraulic & Energy Diagnostics**: Live P/I/D telemetry, stuck-valve and ghost-heating detection, wireless sensor watchdog with TRV fallback, DHW priority, and European Energy Class (`A4`–`G`) estimation.
- 🎨 **Visual Twin Lovelace Cards & Auto-Dashboards**: Native-style custom cards and auto-generated dashboards in **6 languages** (`EN`, `IT`, `ES`, `FR`, `DE`, `RU`).

---


## 📥 Installation

### Via HACS (Recommended)

[![Open your Home Assistant instance and open HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=alex-military&repository=multizone-thermostat&category=integration)

1. Open **HACS** → **Custom repositories** → add `https://github.com/alex-military/multizone-thermostat` as **Integration**.
2. Search for **"Multizone Thermostat"**, click **Download**, and restart Home Assistant.

### Manual Installation
1. Copy `custom_components/multizone_thermostat` into your Home Assistant `custom_components/` directory.
2. Restart Home Assistant.

---

## 💖 Support & Donations

If you find this integration helpful, consider supporting its ongoing development! My current goal is **$30/month** to cover the recurring subscriptions for the AI coding assistants and development tools used to build, debug, and maintain this project.

<p align="left">
  <a href="https://github.com/sponsors/alex-military" target="_blank">
    <img src="https://img.shields.io/badge/Sponsor-GitHub-30363D?style=for-the-badge&logo=GitHub-Sponsors&logoColor=EA4AAA" alt="Sponsor on GitHub" height="38">
  </a>
  &nbsp;&nbsp;
  <a href="https://github.com/sponsors/alex-military" target="_blank">
    <img src="https://img.shields.io/badge/Monthly%20Goal-%2430%2Fmo-EA4AAA?style=for-the-badge&logo=github&logoColor=white" alt="Monthly Goal $30/mo" height="38">
  </a>
  &nbsp;&nbsp;
  <a href="https://ko-fi.com/Z8L52A8URQ" target="_blank">
    <img src="https://storage.ko-fi.com/cdn/kofi2.png?v=3" alt="Support on Ko-fi" height="38">
  </a>
</p>

> ❤️ **Special Thanks**: A huge thank you to **macleanj** for being the very first supporter of this project!

---

## 🙏 Acknowledgments

A special thanks to the creators of [SmartThermostat](https://github.com/ScratMan/HASmartThermostat) and [vindaalex/multizone-thermostat](https://github.com/vindaalex/multizone-thermostat) for inspiring the core PID and autotuning logic.

---

## 📄 License
This project is licensed under the MIT License.
