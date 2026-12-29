# Circolatori Esterni, Valvole Miscelatrici e Sicurezza Multi-Livello (Fase 12)

Multizone Thermostat (`v6.2.0-beta.1+`) modella direttamente i **due oggetti fisici reali** del locale tecnico, senza introdurre un livello astratto "Collettore":

1. **Circolatori / Pompe di rilancio esterne** (`switch.*` ON/OFF oppure `number.*` velocità variabile `0–10V` / PWM).
2. **Valvole miscelatrici** (testa termostatica meccanica, elettronica con controller locale ESPHome / PLC oppure **diretta `0–10V` / `0–100%` con loop PI secondario** gestito da Home Assistant).

Le zone non assegnate continuano a usare il circolatore interno della caldaia e la mandata diretta dal generatore.

---

## 1. Profili PWM per Pompe Variabili (`pump_profiles.py`)

Molti circolatori domestici usano una **curva PWM invertita**. Inviare `0%` a una pompa invertita la manda al **100% di velocità**, mentre `98%` la **spegne**.

| ID Profilo | Modelli / Standard | Logica | Duty OFF | Duty Min | Duty Max |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `linear_0_10v` | Standard `0–10V` / `0–100%` | Diretta | `0%` | `25%` | `100%` |
| `grundfos_profile_a` | **Grundfos ALPHA1 L / ALPHA2 / UPM3** (Riscaldamento) | **Invertita** | `98%` | `84%` | `10%` |
| `grundfos_profile_c` | **Grundfos** (Solare / Diretto) | Diretta | `3%` | `15%` | `90%` |
| `wilo_ipwm1_heating` | **Wilo Yonos / Para / Stratos** (`iPWM1` Riscaldamento) | **Invertita** | `98%` | `85%` | `10%` |
| `wilo_ipwm2_solar` | **Wilo** (`iPWM2` Solare / Diretto) | Diretta | `3%` | `15%` | `95%` |
| `custom` | Curva personalizzata | Auto | Configurabile | Configurabile | Configurabile |

Con entrambe le sonde di **mandata** e **ritorno**, la pompa modula dinamicamente sul $\Delta T$. Se la sonda di ritorno diventa `unavailable` o stale (`> 5 min`), la pompa passa automaticamente in **fallback proporzionale sulla domanda** senza fermarsi.

---

## 2. Architettura di Sicurezza Multi-Livello (Massetto, Parquet & Pompe)

> **Principio cardine:** Home Assistant **non** deve mai essere l'unica barriera di sicurezza contro il surriscaldamento del pavimento radiante (UFH) o il blocco idraulico di una pompa.

### Livello 0 — Sicurezza Hardware Obbligatoria (fuori da Home Assistant)
- Quasi tutti gli attuatori miscelatori a 3 vie domestici (ESBE ARA600, Belimo LM/NM, Caleffi) sono **senza ritorno a molla** (*non-spring-return*): in caso di blackout restano nell'ultima posizione (anche 100% aperta).
- Cablare sempre un **termostato meccanico di sicurezza a riarmo manuale (klixon 50–55 °C)** a valle della miscelatrice **in serie all'alimentazione del circolatore UFH**. Togliendo corrente alla pompa, il flusso nel massetto si arresta fisicamente anche con miscelatrice bloccata aperta.

### Livello 1 — Sicurezza nel Firmware Locale (ESPHome / PLC)
- **Watchdog di comunicazione HA (4 minuti):** se non arrivano keepalive da Multizone (inviati ogni 45 s mentre attivo), chiude la valvola a `0%` (ricircolo puro).
- **Fail-safe sonda mandata locale:** su lettura `NaN` o fuori range, forza la miscelatrice a `0%` e ferma il relè pompa.
- **Hard-limit locale non sovrascrivibile** (es. `45 °C`): limita ogni setpoint ricevuto da HA e taglia il relè pompa se superato.

### Livello 2 — Sicurezze Software in Multizone Thermostat
- Tetto UFH di default `40 °C` (`> 45 °C` richiede presa visione esplicita `hardware_safety_ack`).
- Sovratemperatura a 2 soglie: **Pre-allarme** (`max + 2 °C`) → **Emergency Trip** (`min(max + 4 °C, 48 °C)` per `30 s`) con chiusura miscelatrice e arresto immediato delle pompe collegate.
- Isteresi di riarmo sicuro (`< max - 3 °C`) e **Lockout manuale anti-bounce** dopo `3 trip in 60 min` (sbloccabile dal pulsante **`Reset Sicurezza Miscelatrice`**).
- Watchdog sonda mandata (`unavailable`, stale `> 5 min`, implausibile `< 5 °C` / `> 95 °C`, e **Frozen Sensor Guard** dopo `12 min` sotto carico).
- **Anti-Inversion / Stuck-Open Guard** (modalità diretta `0–10V`): se la valvola è comandata chiusa (`≤ 5%`) mentre `T_supply > max_flow_temp` e sale di `≥ +1.5 °C` in `180 s`, Multizone attiva il lockout persistente **`inversion_fault`**, ferma le pompe collegate e invita a verificare direzione/cablaggio (`invert_output`).
- **Soft-Start UFH** (`+4 °C / 15 min` default) e **Anti-deadheading** con valvole di zona tenute aperte durante l'overrun pompa.

---

## 2.1 Modalità Diretta `0–10V` / `0–100%` (Wiren Board 7 / I/O Modbus — `v6.2.0-beta.2`)

Quando il controller hardware (es. **Wiren Board 7** o uscita analogica Modbus) fa solo da layer I/O senza regole locali, seleziona **`direct_0_10v`**:
- Richiede sia `valve_entity` (`number.*` / `input_number.*` / `valve.*`) sia **`supply_temp_sensor` obbligatorio**.
- Esegue un loop PI secondario lento (`pi_kp = 4.0`, `pi_ki = 0.02`) con anti-windup, banda morta `±0.5 °C`, variazione minima `≥ 2%` e rate-limit `±8%` per ciclo.
- Supporta `valve_scale` (`percent` `0–100%` o `volt` `0.0–10.0 V`) e `invert_output` (`100% = chiusa`).
- In modalità `COOL`, il segno dell'errore PI si inverte automaticamente (mandata più calda apre il primario freddo) rispettando il pavimento di rugiada e il lockout condensa (`0%`).

---

## 3. Coordinamento Primario Multi-Circuito

Quando sono configurate una o più valvole miscelatrici:
- Ogni circuito attivo e sano espone `required_primary_flow_temp = target_flow_temp + primary_offset_c`.
- Con zone radiatori dirette + pavimento miscelato attivi insieme: il generatore punta alla mandata più alta richiesta mentre la miscelatrice abbatte la temperatura verso il pavimento.
- Con attive solo zone miscelate UFH: il generatore scende a `clamp(required_primary_flow_temp, generator_min_temp, generator_max_temp)`.
- Caldaie con minimo alto (es. *Bosch Gaz 6000* a `50 °C`) rispettano sempre il proprio `generator_min_temp`.

---

## 4. Watchdog Punto di Rugiada & Deumidificatore (`COOL`)

- **Livello A (Deumidificazione preventiva):** pilota `humidifier.*`, `switch.*` o `climate.*` (`dry`) quando `RH >= 60%` oppure `target_supply <= dew_point + 3.0 °C`, con `min_run_s = 720 s` e isteresi `RH < 54%`.
- **Livello B (Lockout condensa hard):** arresta le pompe UFH se `actual_supply <= dew_point + 1.0 °C` o se il `binary_sensor.*` fisico di condensa è `on`; riarmo solo sopra `dew_point + 2.5 °C` con sensore `off`.

---

## 5. Template ESPHome A — Miscelatrice Modulante `0–10V`

```yaml
# Controller locale ESPHome per valvola miscelatrice 0-10V (UFH)
# Watchdog HA 4 minuti, hard-limit locale 45 C, fail-safe sonda NaN, relè pompa.
substitutions:
  local_max_temp: "45.0"
  local_trip_temp: "48.0"
  watchdog_timeout_ms: "240000"  # 4 minuti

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
    name: "Temperatura Mandata Miscelatrice"
    update_interval: 5s
    filters:
      - clamp:
          min_value: 5.0
          max_value: 95.0

number:
  - platform: template
    id: target_flow_setpoint
    name: "Setpoint Mandata Miscelatrice"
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
    id: mixer_0_10v_pwm  # uscita verso convertitore PWM -> 0-10V

switch:
  - platform: gpio
    pin: GPIO26
    id: ufh_pump_safety_relay
    name: "Relè Sicurezza Pompa UFH"
    restore_mode: ALWAYS_OFF

interval:
  - interval: 10s
    then:
      - lambda: |-
          float t = id(supply_temp).state;
          uint32_t age = millis() - id(last_ha_update_ms);
          bool watchdog_expired = (id(last_ha_update_ms) == 0) || (age > ${watchdog_timeout_ms});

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
          if (std::abs(err) < 0.5f) return;

          id(integral_err) = std::max(0.0f, std::min(100.0f, id(integral_err) + err * 0.4f));
          float cmd = std::max(0.0f, std::min(100.0f, err * 6.0f + id(integral_err)));
          id(mixer_0_10v_pwm).set_level(cmd / 100.0f);
```

---

## 6. Template ESPHome B — Attuatore 3-Punti Apri/Chiudi (es. ESBE ARA600)

```yaml
# Controller locale ESPHome per attuatore 3-punti (relè Apri / Chiudi interbloccati)
# Watchdog HA 4 minuti, hard-limit locale 45 C, fail-safe sonda NaN, relè pompa.
substitutions:
  actuator_full_stroke_s: "120.0"
  local_max_temp: "45.0"
  local_trip_temp: "48.0"
  watchdog_timeout_ms: "240000"  # 4 minuti

globals:
  - id: last_ha_update_ms
    type: uint32_t
    initial_value: "0"

sensor:
  - platform: dallas_temp
    id: supply_temp
    name: "Temperatura Mandata Miscelatrice"
    update_interval: 5s

number:
  - platform: template
    id: target_flow_setpoint
    name: "Setpoint Mandata Miscelatrice"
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
    name: "Apri Miscelatrice"
    interlock: [relay_close]
    interlock_wait_time: 500ms
    restore_mode: ALWAYS_OFF
  - platform: gpio
    pin: GPIO19
    id: relay_close
    name: "Chiudi Miscelatrice"
    interlock: [relay_open]
    interlock_wait_time: 500ms
    restore_mode: ALWAYS_OFF
  - platform: gpio
    pin: GPIO26
    id: ufh_pump_safety_relay
    name: "Relè Sicurezza Pompa UFH"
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
