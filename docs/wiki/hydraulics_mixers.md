# External Circulators, Mixing Valves & Multi-Level Safety (Phase 12)

Multizone Thermostat (`v6.2.0-beta.1+`) models the two real physical components inside your technical room without forcing an abstract "manifold" layer:

1. **External Circulators / Booster Pumps** (`switch.*` ON/OFF or `number.*` variable-speed `0–10V` / PWM).
2. **Mixing Valves** (mechanical thermostatic head, electronic valve with a local ESPHome / PLC controller, or **direct `0–10V` / `0–100%` secondary PI loop** driven by Home Assistant).

Zones left unassigned keep using the boiler's internal pump and direct generator flow.

---

## 1. Variable-Speed Pump PWM Profiles (`pump_profiles.py`)

Many hydronic heating circulators use an **inverted PWM control curve**. Sending `0%` duty cycle to an inverted pump runs it at **100% speed**, while sending `98%` turns it **OFF**.

| Profile ID | Models / Standard | Logic | OFF Duty | Min Speed Duty | Max Speed Duty |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `linear_0_10v` | Standard `0–10V` / `0–100%` | Direct | `0%` | `25%` | `100%` |
| `grundfos_profile_a` | **Grundfos ALPHA1 L / ALPHA2 / UPM3** (Heating) | **Inverted** | `98%` | `84%` | `10%` |
| `grundfos_profile_c` | **Grundfos** (Solar / Direct) | Direct | `3%` | `15%` | `90%` |
| `wilo_ipwm1_heating` | **Wilo Yonos / Para / Stratos** (`iPWM1` Heating) | **Inverted** | `98%` | `85%` | `10%` |
| `wilo_ipwm2_solar` | **Wilo** (`iPWM2` Solar / Direct) | Direct | `3%` | `15%` | `95%` |
| `custom` | User-defined duty points | Auto | Configurable | Configurable | Configurable |

When both **Supply** and **Return** temperature sensors are configured, speed modulates dynamically on $\Delta T$. If the return sensor goes `unavailable` or stale (`> 5 min`), the pump automatically falls back to proportional demand control without stalling.

---

## 2. Multi-Level Safety Architecture (Floor Heating & Scree/Parquet Protection)

> **Critical rule:** Home Assistant must **never** be the sole safety barrier against overheating an underfloor heating (UFH) slab or deadheading a pump.

### Level 0 — Mandatory Hardware Safety (outside Home Assistant)
- Most residential 3-way mixing valve actuators (ESBE ARA600, Belimo LM/NM, Caleffi) are **non-spring-return**: on power loss they stay frozen at their last position (even 100% open).
- Always wire a **manual-reset mechanical strap-on safety thermostat (klixon, 50–55 °C)** downstream of the mixing valve **in series with the UFH circulator power supply**. Cutting pump power stops hot water circulation physically even if the mixer is stuck wide open.

### Level 1 — Local Firmware Safety (ESPHome / PLC)
- **4-minute Home Assistant communication watchdog**: if no keepalive arrives from Multizone (sent every 45 s while active), the controller closes the valve to `0%` (recirculation).
- **Local supply probe fail-safe**: if the local NTC / DS18B20 / PT1000 sensor reads `NaN` or out of range, force valve to `0%` and stop the pump relay.
- **Non-overridable local hard limit** (e.g. `45 °C`): clamps any HA setpoint and cuts the pump relay if exceeded.

### Level 2 — Software Safety in Multizone Thermostat
- Default UFH max flow cap `40 °C` (`> 45 °C` requires explicit `hardware_safety_ack`).
- Two-stage overtemperature trip: **Pre-alarm** (`max + 2 °C`) → **Emergency Trip** (`min(max + 4 °C, 48 °C)` held for `30 s`) closing the mixer and halting linked circulators immediately.
- Safe rearm hysteresis (`< max - 3 °C`) and **Anti-Bounce Manual Lockout** after `3 trips in 60 min` (cleared via the **`Reset Mixing Valve Safety`** button).
- Supply sensor watchdog (`unavailable`, stale `> 5 min`, implausible `< 5 °C` / `> 95 °C`, and **Frozen Sensor Guard** after `12 min` under load).
- **Anti-Inversion / Stuck-Open Guard** (direct `0–10V` mode): if the valve is commanded closed (`≤ 5%`) while `T_supply > max_flow_temp` and rises `≥ +1.5 °C` within `180 s`, Multizone triggers a persistent **`inversion_fault` lockout**, stops linked circulators, and asks you to verify actuator direction (`invert_output`).
- Cold UFH **Soft-Start Ramp Limit** (`+4 °C / 15 min` default) and **Anti-Deadheading** holding zone valves open during pump overrun.

---

## 2.1 Direct `0–10V` / `0–100%` Mode (Wiren Board 7 / Modbus I/O — `v6.2.0-beta.2`)

When your hardware controller (e.g. **Wiren Board 7** or Modbus analog output) acts purely as I/O without local control rules, choose **`direct_0_10v`**:
- Requires both `valve_entity` (`number.*` / `input_number.*` / `valve.*`) and a mandatory `supply_temp_sensor`.
- Runs a slow secondary PI loop (`pi_kp = 4.0`, `pi_ki = 0.02`) with anti-windup, `±0.5 °C` deadband, `≥ 2%` minimum change, and `±8%` max step per cycle to protect the actuator.
- Supports `valve_scale` (`percent` `0–100%` or `volt` `0.0–10.0 V`) and `invert_output` (`100% = closed`).
- In `COOL` mode, the PI error sign automatically reverses (warmer supply opens chilled primary flow) while respecting the dew-point floor and hard condensation lockout (`0%`).

---

## 3. Multi-Circuit Primary Generator Coordination

When one or more mixing valves are configured:
- Each active, healthy mixer publishes `required_primary_flow_temp = target_flow_temp + primary_offset_c`.
- Direct radiator zones + mixed UFH zones active simultaneously: generator targets the **higher** required flow temp while the mixer protects UFH.
- Only mixed UFH zones active: generator drops to `clamp(required_primary_flow_temp, generator_min_temp, generator_max_temp)`.
- Boilers requiring a higher minimum for stable modulation (e.g. *Bosch Gaz 6000* at `50 °C`) always respect `generator_min_temp`.

---

## 4. Dew-Point & Dehumidifier Watchdog (`COOL` Mode)

- **Level A (Preventive Dehumidification):** drives an optional `humidifier.*`, `switch.*`, or `climate.*` (`dry`) when `RH >= 60%` or `target_supply <= dew_point + 3.0 °C`, enforcing `min_run_s = 720 s` and `RH < 54%` hysteresis.
- **Level B (Hard Condensation Lockout):** halts linked UFH pumps when `actual_supply <= dew_point + 1.0 °C` or a physical condensation `binary_sensor.*` turns `on`, recovering only above `dew_point + 2.5 °C` and sensor `off`.

---

## 5. ESPHome Template A — 0–10V Modulating Mixing Valve

```yaml
# ESPHome local controller for a 0-10V mixing valve (UFH)
# Features: 4-minute HA watchdog, local hard-limit (45 C), NaN sensor fail-safe, pump cutoff relay.
substitutions:
  local_max_temp: "45.0"
  local_trip_temp: "48.0"
  watchdog_timeout_ms: "240000"  # 4 minutes

globals:
  - id: last_ha_update_ms
    type: uint32_t
    initial_value: "0"
  - id: integral_err
    type: float
    initial_value: "0.0"

sensor:
  - platform: dallas_temp
    id: supply_temp
    name: "Mixer Supply Temp"
    update_interval: 5s
    filters:
      - clamp:
          min_value: 5.0
          max_value: 95.0

number:
  - platform: template
    id: target_flow_setpoint
    name: "Mixer Target Flow Setpoint"
    min_value: 20
    max_value: 45
    step: 0.5
    unit_of_measurement: "°C"
    optimistic: true
    initial_value: 25
    set_action:
      - lambda: |-
          float clamped = std::min(x, float(${local_max_temp}));
          id(target_flow_setpoint).state = clamped;
          id(last_ha_update_ms) = millis();

output:
  - platform: ledc
    pin: GPIO25
    frequency: 1000 Hz
    id: mixer_0_10v_pwm  # feed through 0-10V PWM converter board

switch:
  - platform: gpio
    pin: GPIO26
    id: ufh_pump_safety_relay
    name: "UFH Pump Safety Relay"
    restore_mode: ALWAYS_OFF

interval:
  - interval: 10s
    then:
      - lambda: |-
          float t = id(supply_temp).state;
          uint32_t age = millis() - id(last_ha_update_ms);
          bool watchdog_expired = (id(last_ha_update_ms) == 0) || (age > ${watchdog_timeout_ms});

          // Fail-safe: invalid sensor, hard overtemp, or HA watchdog timeout
          if (std::isnan(t) || t >= ${local_trip_temp} || watchdog_expired) {
            id(mixer_0_10v_pwm).set_level(0.0f);
            id(integral_err) = 0.0f;
            if (std::isnan(t) || t >= ${local_trip_temp}) {
              id(ufh_pump_safety_relay).turn_off();
            }
            return;
          }

          float sp = std::min(id(target_flow_setpoint).state, float(${local_max_temp}));
          float err = sp - t;
          if (std::abs(err) < 0.5f) return;  // actuator anti-wear deadband

          id(integral_err) = std::max(0.0f, std::min(100.0f, id(integral_err) + err * 0.4f));
          float cmd = std::max(0.0f, std::min(100.0f, err * 6.0f + id(integral_err)));
          id(mixer_0_10v_pwm).set_level(cmd / 100.0f);
```

---

## 6. ESPHome Template B — 3-Point Open/Close Actuator (e.g. ESBE ARA600)

```yaml
# ESPHome local controller for a 3-point floating mixing valve actuator (Open / Close relays)
# Includes interlocked relays, 4-minute HA watchdog, local hard-limit (45 C), and NaN fail-safe.
substitutions:
  actuator_full_stroke_s: "120.0"
  local_max_temp: "45.0"
  local_trip_temp: "48.0"
  watchdog_timeout_ms: "240000"  # 4 minutes

globals:
  - id: last_ha_update_ms
    type: uint32_t
    initial_value: "0"

sensor:
  - platform: dallas_temp
    id: supply_temp
    name: "Mixer Supply Temp"
    update_interval: 5s

number:
  - platform: template
    id: target_flow_setpoint
    name: "Mixer Target Flow Setpoint"
    min_value: 20
    max_value: 45
    step: 0.5
    unit_of_measurement: "°C"
    optimistic: true
    initial_value: 25
    set_action:
      - lambda: |-
          float clamped = std::min(x, float(${local_max_temp}));
          id(target_flow_setpoint).state = clamped;
          id(last_ha_update_ms) = millis();

switch:
  - platform: gpio
    pin: GPIO18
    id: relay_open
    name: "Mixer Open"
    interlock: [relay_close]
    interlock_wait_time: 500ms
    restore_mode: ALWAYS_OFF
  - platform: gpio
    pin: GPIO19
    id: relay_close
    name: "Mixer Close"
    interlock: [relay_open]
    interlock_wait_time: 500ms
    restore_mode: ALWAYS_OFF
  - platform: gpio
    pin: GPIO26
    id: ufh_pump_safety_relay
    name: "UFH Pump Safety Relay"
    restore_mode: ALWAYS_OFF

interval:
  - interval: 15s
    then:
      - script.execute: control_3point

script:
  - id: control_3point
    mode: single
    then:
      - lambda: |-
          float t = id(supply_temp).state;
          uint32_t age = millis() - id(last_ha_update_ms);
          bool watchdog_expired = (id(last_ha_update_ms) == 0) || (age > ${watchdog_timeout_ms});

          if (std::isnan(t) || t >= ${local_trip_temp} || watchdog_expired) {
            id(relay_open).turn_off();
            id(relay_close).turn_on();
            if (std::isnan(t) || t >= ${local_trip_temp}) {
              id(ufh_pump_safety_relay).turn_off();
            }
            return;
          }

          float sp = std::min(id(target_flow_setpoint).state, float(${local_max_temp}));
          float err = sp - t;
          if (std::abs(err) <= 0.6f) {
            id(relay_open).turn_off();
            id(relay_close).turn_off();
            return;
          }

          if (err > 0.6f) {
            id(relay_open).turn_on();
          } else {
            id(relay_close).turn_on();
          }
      - delay: 2s
      - switch.turn_off: relay_open
      - switch.turn_off: relay_close
```
