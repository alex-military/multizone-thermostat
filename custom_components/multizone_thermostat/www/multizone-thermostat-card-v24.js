// window.customCards definition to register the cards in Lovelace UI card picker
window.customCards = window.customCards || [];
window.customCards.push({
  type: "multizone-thermostat-style-switcher",
  name: "Multizone Thermostat Style Switcher (Floating Button)",
  description: "Floating action button that opens an interactive modal to switch between Luxury and Classic styles.",
  preview: true,
});

window.customCards.push({
  type: "multizone-thermostat-button-card",
  name: "Multizone Thermostat Card (Buttons)",
  description: "A card to control a heating zone using simple buttons and a bypass switch.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-dial-card",
  name: "Multizone Thermostat Card (Dial)",
  description: "A card wrapping the native Home Assistant thermostat dial with an integrated zone bypass switch.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-status-card",
  name: "Multizone Thermostat Master Card",
  description: "A zero-config button card that controls the Heating Master switch and displays system status (Gray = Off, Yellow = Standby, Orange = Heating).",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-preset-card",
  name: "Multizone Thermostat Preset Card",
  description: "A quick selection card for Global Presets (Comfort, Eco, Sleep, Away).",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-plant-card",
  name: "Multizone Thermostat Plant Health Card",
  description: "A modern card displaying boiler telemetry, short-cycling frequency and physical plant health.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-zone-energy-card",
  name: "Multizone Thermostat Zone Energy Card",
  description: "A modern card displaying room energy efficiency class (A4-G), thermal retention time and radiator sizing.",
  preview: true,
});

window.customCards.push({
  type: "multizone-thermostat-scheduler-card",
  name: "Multizone Thermostat Scheduler & Smart Return",
  description: "Interactive 24h multi-zone weekly scheduler, multi-profile manager and Smart Return planner.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-schedule-summary-card",
  name: "Multizone Thermostat Schedule Summary Button",
  description: "Navigation button card displaying active schedule profile and linking to the Scheduler view.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-health-summary-card",
  name: "Multizone Thermostat Health Summary Button",
  description: "Navigation button card displaying system health/anomaly status and linking to Diagnostics view.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-nav-card",
  name: "Multizone Thermostat Navigation Card",
  description: "Navigation button card with icon, title, subtitle and badge linking to views.",
  preview: true,
});
window.customCards.push({
  type: "multizone-thermostat-responsive-grid",
  name: "Multizone Thermostat Responsive Grid",
  description: "Responsive auto-fitting grid container for multizone cards.",
  preview: true,
});

const TRANSLATIONS = {
  it: {
    active_zones: "Zone attive",
    standby_idle: "In attesa / Standby",
    cool_mode: "Raffrescamento",
    fault_detected: "Allarme",
    target_temp: "Temperatura Target",
    sched_delete: "Elimina",
    preset: "Preset",
    sched_smart_return: "Smart Return",
    valve_label: "Valvola",
    heat_source_gas: "Gas",
    heat_priority: "Priorità Calore",
    heat_source_electric: "Elettrico",
    heat_source_dual: "Gas + Elettrico",
    enabled: "Abilitata",
    heating: "Riscaldamento",
    heating_active: "Riscaldamento Attivo",
    idle: "Standby (In Attesa)",
    off: "Spento",
    excluded: "Zona Esclusa",
    bypass_msg: "Zona Esclusa / Bypassata",
    caldaia_circ: "Caldaia/Circolatore",
    system_active: "Sistema Attivo",
    system_off: "Sistema Spento",
    searching: "Ricerca...",
    master_not_found: "Master non trovato",
    temp_detected: "Rilevata",
    custom_error: "Errore scheda Multizone Thermostat",
    heat_mode: "Caldo",
    primary: "Prioritaria",
    secondary: "Secondaria",
    primary_tooltip: "Primaria (Accende Caldaia)",
    secondary_tooltip: "Secondaria (Passiva)",
    passive_heat_active_tooltip: "Apporto Passivo ATTIVO (Clicca per disattivare)",
    passive_heat_inactive_tooltip: "Apporto Passivo non attivo (Clicca per attivare)",
    anomaly_detected: "Anomalia Rilevata",
    card_error_title: "Errore scheda Multizone Thermostat",
    bypass_tooltip: "Bypass (Esclusa)",
    master_title: "Riscaldamento Centrale",
    thermostat: "Termostato",
    edit_title: "Titolo Personalizzato (Opzionale)",
    edit_climate: "Termostato (Climate Entity)",
    edit_switch: "Switch di Zona (Abilita/Escludi)",
    preset_manual: "Manuale",
    preset_eco: "Eco",
    preset_comfort: "Comfort",
    preset_sleep: "Notte",
    preset_away: "Fuori Casa",
    preset_card_title: "Preset Globale",
    master_mode_heat: "Caldo",
    master_mode_cool: "Freddo",
    cooling_active: "In Raffrescamento",
    hide_non_cooling: "Nascondi se non climatizzata (Estate)",
    minimize_non_cooling: "Minimizza se non climatizzata (Estate)",
    winter_only: "Solo Inverno",
    edit_preset: "Entità Preset (Opzionale)",
    // Diagnostic translations
    plant_health_title: "Salute Impianto & Caldaia",
    plant_health_sub: "Supervisione idraulica e usura relè",
    cycles_label: "Frequenza Accensioni (Short-Cycle)",
    cycles_unit: "cicli/h",
    wear_low: "Usura Bassa (< 3.5 c/h)",
    wear_moderate: "Usura Moderata (3.5 - 5 c/h)",
    wear_high: "⚠️ Short-Cycling Elevato (> 5 c/h)",
    runtime_24h: "Funzionamento Ultime 24h",
    runtime_sub: "Attività cumulativa relè / mandata",
    all_circuits_ok: "Tutti i circuiti operativi",
    no_anomalies: "Nessun blocco valvola, trafilamento o short-cycling rilevato.",
    attention_cycles: "Attenzione: frequenza di accensioni caldaia elevata o parametri da ottimizzare.",
    retention_label: "Ritenzione (-1°C)",
    hours: "ore",
    learning: "In apprendimento...",
    opt_insulation: "Ottimo isolamento",
    med_insulation: "Isolamento medio",
    fast_dispersion: "Dispersione rapida",
    sizing_label: "Resa Termoarredo",
    sizing_opt: "Rapporto potenza/perdite OK",
    sizing_under: "Richiede tempo per salire",
    sizing_over: "Potenza elevata",
    sizing_waiting: "In attesa dati termici",
    valve_status: "Stato Valvola:",
    valve_ok: "Nessuna anomalia",
    valve_closed_bypass: "Valvola Chiusa (Bypass)",
    passive_heat_active: "Apporto passivo attivo",
    bypassed_tag: "BYPASSATA",
    primary_tag: "PRIMARIA",
    secondary_tag: "SECONDARIA",
    target: "target",
    optimal: "OTTIMALE",
    warning: "ATTENZIONE",
    critical: "CRITICO",
    ot_telemetry: "Telemetria OpenTherm",
    ot_dhw_active: "🚿 Acqua Calda (ACS)",
    ot_pressure: "Pressione",
    ot_flow_temp: "Mandata Acqua",
    ot_return_temp: "Ritorno Acqua",
    ot_modulation: "Modulazione",
    ot_flame_status: "Stato Fiamma",
    ot_flame_on: "🔥 Accesa",
    ot_flame_off: "Spenta",
    ot_condensing_ok: "Condensazione OK",
    ot_return_hot: "Ritorno caldo (>54°C)",
sched_nav_title: "Programmazione",
    sched_title: "Multizone Scheduler",
    sched_active: "Attivo",
    sched_paused: "In Pausa",
    sched_in_use: "In uso",
    sched_baseline: "Baseline fuori fascia",
    sched_activate_btn: "Attiva Profilo / Scadenza",
    sched_smart_return_btn: "Pianifica Rientro (Smart Return)",
    sched_reset_overrides: "Ripristina tutte le deroghe",
    sched_override_until: "Deroga fino alle",
    sched_restore: "Ripristina",
    sched_explicit_off: "Spento Esplicito",
    sched_turn_on: "Riaccendi",
    sched_editor_profile: "Editor Profilo",
    sched_duplicate: "Duplica Profilo",
    sched_bg_edit_notice: "Modifica in background (Non altera il profilo attivo)",
    sched_new_block: "+ Nuova Fascia Oraria",
    sched_brush: "Pennello 24h",
    sched_erase: "Gomma",
    sched_copy_weekdays: "Copia giorno su Lun–Ven",
    sched_copy_weekend: "Copia giorno su Sab–Dom",
    sched_preset_matrix_title: "Matrice Preset Multizone (Temperature di riferimento per stanza)",
    day_mon: "Lunedì",
    day_tue: "Martedì",
    day_wed: "Mercoledì",
    day_thu: "Giovedì",
    day_fri: "Venerdì",
    day_sat: "Sabato",
    day_sun: "Domenica",
    prof_standard: "Standard",
    prof_smart_working: "Smart Working",
    prof_holiday: "Festivo",
    pid_section_title: "PID & Autotuner",
    pid_auto_badge: "Auto EMA",
    pid_manual_badge: "Manuale",
    pid_reset_btn: "Reset Autotuner",
    pid_click_to_edit: "Clicca per sbloccare e modificare",
    pid_modal_title: "Avviso di Sicurezza PID",
    pid_modal_warn: "I guadagni Kp, Ki e Kd sono gestiti dall'autotuner adattivo settimanale. Sbloccare questo parametro sospende la calibrazione automatica su quel coefficiente e può causare oscillazioni se errato.",
    pid_modal_value: "Nuovo valore",
    pid_modal_save: "Sblocca e Salva",
    pid_modal_restore: "Ripristina Automatico",
    pid_modal_cancel: "Annulla",
    pid_reset_title: "Conferma Reset Autotuner",
    pid_reset_confirm_msg: "Azzerare i cicli appresi e riavviare la calibrazione iniziale (3 cicli) per questa zona?",
    pid_reset_confirm_btn: "Resetta Autotuner",
    pid_restore_backup_btn: "Ripristina PID",
    pid_restore_backup_title: "Ripristina PID Autotuner",
    pid_restore_backup_confirm_msg: "Ripristinare i parametri PID calcolati dall'autotuner prima dell'ultimo reset?",
    pid_restore_backup_confirm_btn: "Ripristina PID",
    pid_learning_status: "Apprendimento",
    pid_mode_manual: "Override Manuale",
    pid_mode_seed: "Baseline Auto EMA",
    pid_modal_seed_info: "Imposta Kp, Ki e Kd come baseline appresa di partenza: l'autotuner continua ad ottimizzare settimanalmente via Auto EMA. Usa Kd = 0 per controllo PI puro.",
    pid_modal_scale_note: "Scala uscita 0–100% con dt in secondi (es. Kp = 100 → 100% di richiesta con 1 °C di errore; Kd = 0 per solo PI).",
    pid_modal_seed_save: "Imposta Baseline",
    sched_all_zones_row: "Tutte le Zone (Generale)",
    sched_base_tag: "Base",
    sched_edit_slot: "Modifica Fascia Oraria",
    sched_new_slot: "Nuova Fascia Oraria",
    sched_time_duration: "Orario e Durata:",
    sched_duration: "Durata:",
    sched_start_time: "Orario Inizio",
    sched_end_time: "Orario Fine",
    sched_quick_duration: "Durata rapida:",
    sched_days_apply: "Giorni di Applicazione:",
    sched_weekdays_short: "Lun-Ven",
    sched_weekend_short: "Sab-Dom",
    sched_all_days: "Tutti",
    sched_general_preset_label: "Preset Generale della Fascia:",
    sched_general_preset_desc: "Preset principale applicato a tutte le stanze per questa fascia:",
    sched_zone_exceptions_label: "Eccezioni per Singole Zone (Opzionale):",
    sched_zone_exceptions_desc: "Personalizza o escludi specifiche stanze mantenendo il resto dell'impianto sul Preset Generale:",
    sched_follow_general: "Segui Preset Generale",
    sched_err_start_before_end: "L'orario di inizio deve precedere quello di fine!",
    sched_err_select_day: "Seleziona almeno un giorno della settimana!",
    day_mon_short: "Lun",
    day_tue_short: "Mar",
    day_wed_short: "Mer",
    day_thu_short: "Gio",
    day_fri_short: "Ven",
    day_sat_short: "Sab",
    day_sun_short: "Dom",
    prio_auto_title: "Automatico (Surplus solare → Elettrico, altrimenti Gas)",
    prio_combined: "Combinato",
    prio_combined_title: "Combinato (Caldaia + Split insieme)",
    prio_electric: "Solo Elettr.",
    prio_electric_title: "Solo Elettrico (Blocca Caldaia)",
    prio_gas: "Solo Gas",
    prio_gas_title: "Solo Gas (Blocca Split e PdC)",
    prio_gas_priority: "Pref. Gas",
    prio_gas_priority_title: "Preferenza Gas (Caldaia primaria, fallback PdC/Split)",
    prio_electric_priority: "Pref. Elettr.",
    prio_electric_priority_title: "Preferenza Elettrica (PdC/Split primari, fallback Caldaia)",
    electric_cooling: "Raffrescamento Elettrico",
    toggle_season_title: "Commuta Riscaldamento / Raffrescamento",
    central_plant: "Impianto Centrale",
    heating_label: "Riscaldamento",
    cooling_label: "Raffrescamento",
    boiler_label: "Caldaia",
    hp_label: "PDC",
    boiler_hp_label: "Caldaia + PDC",
    boiler_or_hp_label: "Caldaia / PDC",
    split_electric_label: "Split Elettrico",
    state_off_upper: "SPENTO",
    state_standby_upper: "STANDBY (ACCESO)",
    sched_nav_title: "Programmazione",
    diag_nav_title: "Diagnostica",
    system_ok: "Sistema OK",
    sched_modal_title: "Programmazione Fasce Orarie",
    diag_modal_title: "Diagnostica & Impianto",
    close_btn: "Chiudi",
    split_master_locked_title: "Gestito da Impianto Master (Controllo manuale disabilitato)",
    split_cool_on_title: "Accendi Split Climatizzazione",
    split_heat_on_title: "Accendi Split Riscaldamento",
    cooling_subtext: "In Raffrescamento",
    heating_subtext: "Riscaldamento",
    cooling_valve: "Raffrescamento",
    sched_cancel_expiry: "Annulla scadenza",
    sched_cancel_sr: "Annulla Smart Return",
    sched_return_at: "Rientro ore",
    sched_no_zones: "Nessuna zona termostato configurata.",
    sched_copy_room_title: "Copia/Incolla programmazione stanza",
    sched_confirm_clear_override: "Rimuovere l'override manuale temporaneo per questa stanza?",
    sched_copied_alert: "Programmazione stanza copiata! Clicca di nuovo 📋 su un'altra stanza per incollare.",
    sched_preset_sync_note: "Valori di riferimento sincronizzati dai Preset Standard dell'impianto",
    sched_plant_mode: "Modalità Impianto:",
    sched_cool_mode_label: "❄️ Raffrescamento (Cool)",
    sched_heat_mode_label: "🔥 Riscaldamento (Heat)",
    btn_cancel: "Annulla",
    btn_save: "Salva",
    sched_no_change_baseline: "⏸️ Nessuna modifica / Baseline",
    sched_save_slot: "💾 Salva Fascia",
    sched_save_ok: "✅ Programmazione salvata",
    sched_save_err: "❌ Errore nel salvataggio della programmazione",
    sched_permanent: "Permanente (Nessuna scadenza)",
    sched_arrival_label: "Orario di Rientro Previsto:",
    sched_plan_return: "Pianifica Rientro",
    tel_open_charts_btn: "Grafici & Telemetria",
    tel_zone_charts_btn: "Grafici",
    tel_back_diag: "Torna a Diagnostica",
    tel_copy_snapshot: "Copia Snapshot Supporto",
    tel_copied: "Copiato!",
    tel_title: "Grafici & Telemetria Impianto",
    zone_role_diagnostic: "Solo Diagnostica",
    zone_role_independent: "Indipendente",
    diag_section_diagnostic_zones: "Zone Solo Diagnostica",
    diag_section_diagnostic_zones_sub: "Monitoraggio termico passivo (senza attuatore di zona)",
    tel_sub: "Motore grafico SVG nativo con autodiscovery — adattivo per impianto, attuatore e modalità",
    tel_dhw_band: "ACS Attiva",
    tel_ot_chart: "Bus OpenTherm: Mandata, Ritorno & Modulazione",
    tel_outdoor: "Temp. Esterna",
    tel_waiting_history: "In attesa dati storici dal Recorder...",
    tel_ot_dt_chart: "Salto Termico Caldaia (ΔT) & Master Demand",
    tel_solar_boost: "Boost Solare",
    tel_hp_chart: "Pompa di Calore & Esterna",
    tel_generator_on: "Generatore ON/OFF",
    tel_hp_sec_chart: "Batteria SoC & Cicli Orari",
    tel_central_chart: "Impianto Centralizzato (Demand)",
    tel_relay_chart: "Caldaia a Relè (PWM Anti-Chattering)",
    tel_cycles_chart: "Cicli Orari & Ore di Funzionamento",
    tel_zone_contrib_chart: "Contributo Zone vs Master Demand",
    tel_kpi_backend: "Tipo Generatore",
    tel_kpi_plant_title: "Centrale Termica Live",
    tel_kpi_zone_title: "Diagnostica PID & Stanza Live",
    tel_window_open: "Finestra Aperta",
    tel_temp_demand_chart: "Temperatura, Setpoint & Attuatore",
    tel_phys_chart: "Modello Termico Fisico (7 Giorni)",
    tel_heat_rate: "Velocità Salita",
    tel_cool_rate: "Dispersione / Raffresc.",
    tel_inertia: "Inerzia Termica",
    tel_hyst_chart: "Errore ΔT vs Banda Isteresi & Demand",
    tel_hyst_banner: "Fase Isteresi (±0.3 °C) — Visualizzazione Errore/Demand al posto di P/I/D",
    tel_pid_chart: "Scomposizione Termini PID Live",
    tel_energy_ret: "Classe / Ritenzione",
    tel_pid_balance: "Bilancio Live Termini Output",
    hydraulics_title: "Circuiti Secondari & Valvole Miscelatrici",
    hyd_pump_speed: "Velocità",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Target",
    hyd_mixer_supply: "Mandata",
    hyd_mixer_valve: "Valvola",
    hyd_overrun: "Overrun",
    hyd_reset_safety: "Reset Sicurezza",
    hyd_state_ok: "OK",
    hyd_state_fault: "Blocco Sicurezza"
  },
  en: {
    active_zones: "Active Zones",
    standby_idle: "Standby / Idle",
    cool_mode: "Cooling",
    fault_detected: "Alert",
    target_temp: "Target Temperature",
    sched_delete: "Delete",
    preset: "Preset",
    sched_smart_return: "Smart Return",
    valve_label: "Valve",
    heat_source_gas: "Gas",
    heat_priority: "Heat Priority",
    heat_source_electric: "Electric",
    heat_source_dual: "Gas + Electric",
    enabled: "Enabled",
    heating: "Heating",
    heating_active: "Active Heating",
    idle: "Standby (Idle)",
    off: "Off",
    excluded: "Zone Excluded",
    bypass_msg: "Zone Excluded / Bypassed",
    caldaia_circ: "Boiler/Circulator",
    system_active: "System Active",
    system_off: "System Off",
    searching: "Searching...",
    master_not_found: "Master not found",
    temp_detected: "Detected",
    custom_error: "Multizone Thermostat Card Error",
    heat_mode: "Heat",
    primary: "Primary",
    secondary: "Secondary",
    primary_tooltip: "Primary (Calls for Heat)",
    secondary_tooltip: "Secondary (Passive)",
    bypass_tooltip: "Bypass (Excluded)",
    master_title: "Central Heating",
    thermostat: "Thermostat",
    edit_title: "Custom Title (Optional)",
    edit_climate: "Thermostat (Climate Entity)",
    edit_switch: "Zone Switch (Enable/Exclude)",
    preset_manual: "Manual",
    preset_eco: "Eco",
    preset_comfort: "Comfort",
    preset_sleep: "Sleep",
    preset_away: "Away",
    preset_card_title: "Global Preset",
    master_mode_heat: "Heat",
    master_mode_cool: "Cool",
    cooling_active: "Cooling",
    hide_non_cooling: "Hide non-cooled room in summer",
    minimize_non_cooling: "Minimize non-cooled room in summer",
    winter_only: "Winter only",
    edit_preset: "Preset Entity (Optional)",
    // Diagnostic translations
    plant_health_title: "Plant Health & Boiler",
    plant_health_sub: "Hydraulic supervision and relay wear",
    cycles_label: "Ignition Frequency (Short-Cycle)",
    cycles_unit: "cycles/h",
    wear_low: "Low Wear (< 3.5 c/h)",
    wear_moderate: "Moderate Wear (3.5 - 5 c/h)",
    wear_high: "⚠️ High Short-Cycling (> 5 c/h)",
    runtime_24h: "Runtime Past 24h",
    runtime_sub: "Cumulative relay / burner activity",
    all_circuits_ok: "All circuits operational",
    no_anomalies: "No valve lock, leakage or short-cycling detected.",
    attention_cycles: "Warning: high boiler cycling frequency or parameters need tuning.",
    retention_label: "Retention (-1°C)",
    hours: "hours",
    learning: "Learning...",
    opt_insulation: "Great insulation",
    med_insulation: "Average insulation",
    fast_dispersion: "Fast heat loss",
    sizing_label: "Radiator Sizing",
    sizing_opt: "Heat output ratio OK",
    sizing_under: "Slow warm-up (undersized)",
    sizing_over: "High power (oversized)",
    sizing_waiting: "Waiting for thermal data",
    valve_status: "Valve Status:",
    valve_ok: "No anomalies",
    valve_closed_bypass: "Valve Closed (Bypass)",
    passive_heat_active: "Passive heat active",
    bypassed_tag: "BYPASSED",
    primary_tag: "PRIMARY",
    secondary_tag: "SECONDARY",
    target: "target",
    optimal: "OPTIMAL",
    warning: "WARNING",
    critical: "CRITICAL",
    passive_heat_active_tooltip: "Passive Heat ACTIVE (Click to disable)",
    passive_heat_inactive_tooltip: "Passive Heat inactive (Click to enable)",
    anomaly_detected: "Anomaly Detected",
    card_error_title: "Multizone Thermostat Card Error",
    ot_telemetry: "OpenTherm Telemetry",
    ot_dhw_active: "🚿 Hot Water (DHW)",
    ot_pressure: "Pressure",
    ot_flow_temp: "Supply Temp",
    ot_return_temp: "Return Temp",
    ot_modulation: "Modulation",
    ot_flame_status: "Flame Status",
    ot_flame_on: "🔥 Active",
    ot_flame_off: "Off",
    ot_condensing_ok: "Condensing OK",
    ot_return_hot: "High return (>54°C)",
sched_nav_title: "Schedule",
    sched_title: "Multizone Scheduler",
    sched_active: "Active",
    sched_paused: "Paused",
    sched_in_use: "Active Profile",
    sched_baseline: "Gap Baseline",
    sched_activate_btn: "Activate Profile / Expiry",
    sched_smart_return_btn: "Smart Return Planner",
    sched_reset_overrides: "Reset all overrides",
    sched_override_until: "Override until",
    sched_restore: "Restore",
    sched_explicit_off: "Explicit OFF",
    sched_turn_on: "Turn ON",
    sched_editor_profile: "Edit Profile",
    sched_duplicate: "Duplicate Profile",
    sched_bg_edit_notice: "Editing in background (Does not affect active profile)",
    sched_new_block: "+ New Time Block",
    sched_brush: "24h Brush",
    sched_erase: "Eraser",
    sched_copy_weekdays: "Copy day to Mon–Fri",
    sched_copy_weekend: "Copy day to Sat–Sun",
    sched_preset_matrix_title: "Multizone Preset Matrix (Room reference temperatures)",
    day_mon: "Monday",
    day_tue: "Tuesday",
    day_wed: "Wednesday",
    day_thu: "Thursday",
    day_fri: "Friday",
    day_sat: "Saturday",
    day_sun: "Sunday",
    prof_standard: "Standard",
    prof_smart_working: "Smart Working",
    prof_holiday: "Holiday",
    pid_section_title: "PID & Autotuner",
    pid_auto_badge: "Auto EMA",
    pid_manual_badge: "Manual",
    pid_reset_btn: "Reset Autotuner",
    pid_click_to_edit: "Click to unlock and edit",
    pid_modal_title: "PID Safety Warning",
    pid_modal_warn: "Kp, Ki, and Kd gains are continuously tuned by the weekly adaptive autotuner. Unlocking a parameter pauses automatic tuning on it and may cause temperature oscillations if misconfigured.",
    pid_modal_value: "New value",
    pid_modal_save: "Unlock & Save",
    pid_modal_restore: "Restore Automatic",
    pid_modal_cancel: "Cancel",
    pid_reset_title: "Confirm Autotuner Reset",
    pid_reset_confirm_msg: "Clear learned cycles and restart the 3-cycle initial calibration for this zone?",
    pid_reset_confirm_btn: "Reset Autotuner",
    pid_restore_backup_btn: "Restore PID",
    pid_restore_backup_title: "Restore Autotuner PID",
    pid_restore_backup_confirm_msg: "Restore the PID parameters learned by the autotuner before the last reset?",
    pid_restore_backup_confirm_btn: "Restore PID",
    pid_learning_status: "Learning",
    pid_mode_manual: "Manual Override",
    pid_mode_seed: "Auto EMA Baseline",
    pid_modal_seed_info: "Sets Kp, Ki, and Kd as the learned starting baseline so weekly Auto EMA optimization keeps refining from these values. Use Kd = 0 for pure PI control.",
    pid_modal_scale_note: "0–100% demand scale with dt in seconds (e.g. Kp = 100 → 100% demand per 1 °C error; Kd = 0 for PI-only).",
    pid_modal_seed_save: "Seed Baseline",
    sched_all_zones_row: "All Zones (General)",
    sched_base_tag: "Base",
    sched_edit_slot: "Edit Time Slot",
    sched_new_slot: "New Time Slot",
    sched_time_duration: "Time & Duration:",
    sched_duration: "Duration:",
    sched_start_time: "Start Time",
    sched_end_time: "End Time",
    sched_quick_duration: "Quick duration:",
    sched_days_apply: "Days of Week:",
    sched_weekdays_short: "Mon-Fri",
    sched_weekend_short: "Sat-Sun",
    sched_all_days: "All",
    sched_general_preset_label: "General Slot Preset:",
    sched_general_preset_desc: "Main preset applied to all rooms during this time slot:",
    sched_zone_exceptions_label: "Per-Zone Exceptions (Optional):",
    sched_zone_exceptions_desc: "Customize or exclude specific rooms while keeping the rest of the system on the General Preset:",
    sched_follow_general: "Follow General Preset",
    sched_err_start_before_end: "Start time must be earlier than end time!",
    sched_err_select_day: "Please select at least one day of the week!",
    day_mon_short: "Mon",
    day_tue_short: "Tue",
    day_wed_short: "Wed",
    day_thu_short: "Thu",
    day_fri_short: "Fri",
    day_sat_short: "Sat",
    day_sun_short: "Sun",
    prio_auto_title: "Automatic (Solar surplus → Electric, otherwise Gas)",
    prio_combined: "Combined",
    prio_combined_title: "Combined (Boiler + Split together)",
    prio_electric: "Elec. Only",
    prio_electric_title: "Electric Only (Blocks Boiler)",
    prio_gas: "Gas Only",
    prio_gas_title: "Gas Only (Blocks Split & Heat Pump)",
    prio_gas_priority: "Gas First",
    prio_gas_priority_title: "Gas Priority (Boiler primary, Heat Pump/Split fallback)",
    prio_electric_priority: "Elec. First",
    prio_electric_priority_title: "Electric Priority (Heat Pump/Split primary, Boiler fallback)",
    electric_cooling: "Electric Cooling",
    toggle_season_title: "Switch Heating / Cooling",
    central_plant: "Central Plant",
    heating_label: "Heating",
    cooling_label: "Cooling",
    boiler_label: "Boiler",
    hp_label: "HP",
    boiler_hp_label: "Boiler + HP",
    boiler_or_hp_label: "Boiler / HP",
    split_electric_label: "Electric Split",
    state_off_upper: "OFF",
    state_standby_upper: "STANDBY (ON)",
    sched_nav_title: "Scheduling",
    diag_nav_title: "Diagnostics",
    system_ok: "System OK",
    sched_modal_title: "Weekly Schedule",
    diag_modal_title: "Plant & Diagnostics",
    close_btn: "Close",
    split_master_locked_title: "Managed by Master Plant (Manual control disabled)",
    split_cool_on_title: "Turn ON Split Cooling",
    split_heat_on_title: "Turn ON Split Heating",
    cooling_subtext: "Cooling",
    heating_subtext: "Heating",
    cooling_valve: "Cooling",
    sched_cancel_expiry: "Cancel expiration",
    sched_cancel_sr: "Cancel Smart Return",
    sched_return_at: "Return at",
    sched_no_zones: "No thermostat zones configured.",
    sched_copy_room_title: "Copy/Paste room schedule",
    sched_confirm_clear_override: "Remove temporary manual override for this room?",
    sched_copied_alert: "Room schedule copied! Click 📋 again on another room to paste.",
    sched_preset_sync_note: "Reference values synced from Plant Standard Presets",
    sched_plant_mode: "Plant Mode:",
    sched_cool_mode_label: "❄️ Cooling (Cool)",
    sched_heat_mode_label: "🔥 Heating (Heat)",
    btn_cancel: "Cancel",
    btn_save: "Save",
    sched_no_change_baseline: "⏸️ No change / Baseline",
    sched_save_slot: "💾 Save Slot",
    sched_save_ok: "✅ Schedule saved",
    sched_save_err: "❌ Failed to save schedule",
    sched_permanent: "Permanent (No expiration)",
    sched_arrival_label: "Expected Arrival Time:",
    sched_plan_return: "Plan Return",
    tel_open_charts_btn: "Charts & Telemetry",
    tel_zone_charts_btn: "Charts",
    tel_back_diag: "Back to Diagnostics",
    tel_copy_snapshot: "Copy Support Snapshot",
    tel_copied: "Copied!",
    tel_title: "Plant & Zone Telemetry Charts",
    zone_role_diagnostic: "Diagnostic Only",
    zone_role_independent: "Independent",
    diag_section_diagnostic_zones: "Diagnostic-Only Zones",
    diag_section_diagnostic_zones_sub: "Passive thermal monitoring (no zone actuator)",
    tel_sub: "Auto-discovered native SVG chart engine — adapts to control mode, actuator & boiler backend",
    tel_dhw_band: "DHW Active",
    tel_ot_chart: "OpenTherm Bus: Flow, Return & Modulation",
    tel_outdoor: "Outdoor Temp",
    tel_waiting_history: "Waiting for Recorder history data...",
    tel_ot_dt_chart: "Boiler Delta (ΔT) & Master Demand",
    tel_solar_boost: "Solar Boost",
    tel_hp_chart: "Heat Pump Demand & Outdoor",
    tel_generator_on: "Generator ON/OFF",
    tel_hp_sec_chart: "Battery SoC & Hourly Cycles",
    tel_central_chart: "Centralized Plant Demand",
    tel_relay_chart: "Relay Boiler (Anti-Chattering PWM)",
    tel_cycles_chart: "Hourly Cycles & Cumulative Runtime",
    tel_zone_contrib_chart: "Zone Demands vs Master Demand",
    tel_kpi_backend: "Generator Backend",
    tel_kpi_plant_title: "Live Central Plant",
    tel_kpi_zone_title: "Live PID & Zone Diagnostics",
    tel_window_open: "Window Open",
    tel_temp_demand_chart: "Temperature, Setpoint & Actuator",
    tel_phys_chart: "Physical Thermal Model (7 Days)",
    tel_heat_rate: "Heating Rate",
    tel_cool_rate: "Cooling / Loss Rate",
    tel_inertia: "Thermal Inertia",
    tel_hyst_chart: "Error ΔT vs Hysteresis Band & Demand",
    tel_hyst_banner: "Hysteresis Phase (±0.3 °C) — Showing Error/Demand instead of P/I/D",
    tel_pid_chart: "Live PID Terms Breakdown",
    tel_energy_ret: "Class / Retention",
    tel_pid_balance: "Live Output Terms Balance",
    hydraulics_title: "Secondary Circuits & Mixing Valves",
    hyd_pump_speed: "Speed",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Target",
    hyd_mixer_supply: "Supply",
    hyd_mixer_valve: "Valve",
    hyd_overrun: "Overrun",
    hyd_reset_safety: "Reset Safety",
    hyd_state_ok: "OK",
    hyd_state_fault: "Safety Trip"
  },
  ru: {
    active_zones: "Активные зоны",
    standby_idle: "Ожидание",
    cool_mode: "Охлаждение",
    fault_detected: "Тревога",
    target_temp: "Целевая температура",
    sched_delete: "Удалить",
    preset: "Пресет",
    sched_smart_return: "Умное возвращение",
    valve_label: "Клапан",
    heat_source_gas: "Газ",
    heat_priority: "Приоритет тепла",
    heat_source_electric: "Электро",
    heat_source_dual: "Газ + Электро",
    enabled: "Включено",
    heating: "Отопление",
    heating_active: "Активный нагрев",
    idle: "Ожидание (Idle)",
    off: "Выкл",
    excluded: "Зона исключена",
    bypass_msg: "Зона исключена / Байпас",
    caldaia_circ: "Котел/Насос",
    system_active: "Система активна",
    system_off: "Система выключена",
    searching: "Поиск...",
    master_not_found: "Мастер не найден",
    temp_detected: "Текущая",
    custom_error: "Ошибка карточки Multizone Thermostat",
    heat_mode: "Нагрев",
    primary: "Основная",
    secondary: "Вторичная",
    primary_tooltip: "Основная (запускает котел)",
    secondary_tooltip: "Вторичная (пассивная)",
    bypass_tooltip: "Байпас (исключена)",
    master_title: "Центральное отопление",
    thermostat: "Термостат",
    edit_title: "Пользовательское имя (опционально)",
    edit_climate: "Термостат (Climate Entity)",
    edit_switch: "Переключатель зоны",
    preset_manual: "Ручной",
    preset_eco: "Эко",
    preset_comfort: "Комфорт",
    preset_sleep: "Сон",
    preset_away: "Вне дома",
    preset_card_title: "Глобальный пресет",
    master_mode_heat: "Отопление",
    master_mode_cool: "Охлаждение",
    cooling_active: "Охлаждение",
    hide_non_cooling: "Скрыть неохлаждаемые комнаты летом",
    minimize_non_cooling: "Свернуть неохлаждаемые комнаты летом",
    winter_only: "Только зимой",
    edit_preset: "Сущность пресета",
    // Diagnostic translations
    plant_health_title: "Здоровье системы и котла",
    plant_health_sub: "Гидравлический контроль и износ реле",
    cycles_label: "Частота розжига (Short-Cycle)",
    cycles_unit: "циклов/ч",
    wear_low: "Низкий износ (< 3.5 ц/ч)",
    wear_moderate: "Умеренный износ (3.5 - 5 ц/ч)",
    wear_high: "⚠️ Частые циклы (> 5 ц/ч)",
    runtime_24h: "Время работы за 24ч",
    runtime_sub: "Суммарная активность реле",
    all_circuits_ok: "Все контуры в норме",
    no_anomalies: "Заеданий, утечек и частых циклов не обнаружено.",
    attention_cycles: "Внимание: частый розжиг котла, требуется настройка параметров.",
    retention_label: "Удержание (-1°C)",
    hours: "ч",
    learning: "Обучение...",
    opt_insulation: "Отличная изоляция",
    med_insulation: "Средняя изоляция",
    fast_dispersion: "Быстрая потеря тепла",
    sizing_label: "Размер радиатора",
    sizing_opt: "Баланс мощности в норме",
    sizing_under: "Медленный прогрев",
    sizing_over: "Высокая мощность",
    sizing_waiting: "Ожидание данных",
    valve_status: "Статус клапана:",
    valve_ok: "Без аномалий",
    valve_closed_bypass: "Клапан закрыт (Байпас)",
    passive_heat_active: "Пассивное тепло активно",
    bypassed_tag: "БАЙПАС",
    primary_tag: "ОСНОВНАЯ",
    secondary_tag: "ВТОРИЧНАЯ",
    target: "цель",
    optimal: "ОПТИМАЛЬНО",
    warning: "ВНИМАНИЕ",
    critical: "КРИТИЧНО",
    passive_heat_active_tooltip: "Пассивный нагрев АКТИВЕН (Нажмите для отключения)",
    passive_heat_inactive_tooltip: "Пассивный нагрев неактивен (Нажмите для включения)",
    anomaly_detected: "Обнаружена аномалия",
    card_error_title: "Ошибка карточки Multizone Thermostat",
    ot_telemetry: "Телеметрия OpenTherm",
    ot_dhw_active: "🚿 Горячая вода (ГВС)",
    ot_pressure: "Давление",
    ot_flow_temp: "Подача воды",
    ot_return_temp: "Обратка воды",
    ot_modulation: "Модуляция",
    ot_flame_status: "Состояние пламени",
    ot_flame_on: "🔥 Горит",
    ot_flame_off: "Выкл",
    ot_condensing_ok: "Конденсация в норме",
    ot_return_hot: "Горячая обратка (>54°C)",
sched_nav_title: "Расписание",
    sched_title: "Multizone Планировщик",
    sched_active: "Активно",
    sched_paused: "На паузе",
    sched_in_use: "Используется",
    sched_baseline: "Базовый уровень вне интервалов",
    sched_activate_btn: "Активировать профиль / Срок",
    sched_smart_return_btn: "Умное возвращение (Smart Return)",
    sched_reset_overrides: "Сбросить все переопределения",
    sched_override_until: "Переопределение до",
    sched_restore: "Сбросить",
    sched_explicit_off: "Выключено вручную",
    sched_turn_on: "Включить",
    sched_editor_profile: "Редактор профиля",
    sched_duplicate: "Дублировать профиль",
    sched_bg_edit_notice: "Фоновое редактирование (не влияет на активный профиль)",
    sched_new_block: "+ Новый интервал",
    sched_brush: "Кисть 24ч",
    sched_erase: "Ластик",
    sched_copy_weekdays: "Копировать на Пн–Пт",
    sched_copy_weekend: "Копировать на Сб–Вс",
    sched_preset_matrix_title: "Матрица предустановок (Целевые температуры)",
    day_mon: "Понедельник",
    day_tue: "Вторник",
    day_wed: "Среда",
    day_thu: "Четверг",
    day_fri: "Пятница",
    day_sat: "Суббота",
    day_sun: "Воскресенье",
    prof_standard: "Стандарт",
    prof_smart_working: "Удалённая работа",
    prof_holiday: "Выходной",
    pid_section_title: "PID и Автонастройка",
    pid_auto_badge: "Авто EMA",
    pid_manual_badge: "Вручную",
    pid_reset_btn: "Сброс автонастройки",
    pid_click_to_edit: "Нажмите для разблокировки",
    pid_modal_title: "Предупреждение безопасности PID",
    pid_modal_warn: "Параметры Kp, Ki и Kd автоматически калибруются каждую неделю. Ручное изменение отключает автонастройку для параметра и может вызвать колебания температуры.",
    pid_modal_value: "Новое значение",
    pid_modal_save: "Разблокировать и сохранить",
    pid_modal_restore: "Вернуть авто",
    pid_modal_cancel: "Отмена",
    pid_reset_title: "Сброс автонастройки зоны",
    pid_reset_confirm_msg: "Сбросить обученные циклы и перезапустить начальную калибровку (3 цикла)?",
    pid_reset_confirm_btn: "Сбросить",
    pid_restore_backup_btn: "Восстановить PID",
    pid_restore_backup_title: "Восстановить PID автонастройки",
    pid_restore_backup_confirm_msg: "Восстановить параметры PID, вычисленные автонастройкой до последнего сброса?",
    pid_restore_backup_confirm_btn: "Восстановить PID",
    pid_learning_status: "Обучение",
    pid_mode_manual: "Ручной режим",
    pid_mode_seed: "База Авто EMA",
    pid_modal_seed_info: "Задает Kp, Ki и Kd как обученную стартовую базу: еженедельный Auto EMA продолжит адаптацию от этих значений. Укажите Kd = 0 для чистого PI.",
    pid_modal_scale_note: "Шкала 0–100% запроса, dt в секундах (напр. Kp = 100 → 100% при ошибке 1 °C; Kd = 0 для PI).",
    pid_modal_seed_save: "Задать базу",
    sched_all_zones_row: "Все зоны (Общее)",
    sched_base_tag: "База",
    sched_edit_slot: "Изменить интервал",
    sched_new_slot: "Новый интервал",
    sched_time_duration: "Время и длительность:",
    sched_duration: "Длительность:",
    sched_start_time: "Время начала",
    sched_end_time: "Время окончания",
    sched_quick_duration: "Быстрая длительность:",
    sched_days_apply: "Дни недели:",
    sched_weekdays_short: "Пн-Пт",
    sched_weekend_short: "Сб-Вс",
    sched_all_days: "Все",
    sched_general_preset_label: "Общий пресет интервала:",
    sched_general_preset_desc: "Основной пресет для всех комнат в этом интервале:",
    sched_zone_exceptions_label: "Исключения для отдельных зон (необязательно):",
    sched_zone_exceptions_desc: "Настройте или исключите отдельные комнаты, оставив остальные на общем пресете:",
    sched_follow_general: "Следовать общему пресету",
    sched_err_start_before_end: "Время начала должно быть раньше времени окончания!",
    sched_err_select_day: "Выберите хотя бы один день недели!",
    day_mon_short: "Пн",
    day_tue_short: "Вт",
    day_wed_short: "Ср",
    day_thu_short: "Чт",
    day_fri_short: "Пт",
    day_sat_short: "Сб",
    day_sun_short: "Вс",
    prio_auto_title: "Авто (Излишки солнца → Электро, иначе Газ)",
    prio_combined: "Комби",
    prio_combined_title: "Комбинированный (Котёл + Сплит вместе)",
    prio_electric: "Только эл.",
    prio_electric_title: "Только электро (Блокировать котёл)",
    prio_gas: "Только газ",
    prio_gas_title: "Только газ (Блокировать сплит и ТН)",
    prio_gas_priority: "Приор. газ",
    prio_gas_priority_title: "Приоритет газа (Котёл основной, резерв ТН/Сплит)",
    prio_electric_priority: "Приор. эл.",
    prio_electric_priority_title: "Приоритет электричества (ТН/Сплит основной, резерв котёл)",
    electric_cooling: "Электроохлаждение",
    toggle_season_title: "Переключить Нагрев / Охлаждение",
    central_plant: "Котельная",
    heating_label: "Отопление",
    cooling_label: "Охлаждение",
    boiler_label: "Котёл",
    hp_label: "ТН",
    boiler_hp_label: "Котёл + ТН",
    boiler_or_hp_label: "Котёл / ТН",
    split_electric_label: "Электро-сплит",
    state_off_upper: "ВЫКЛ",
    state_standby_upper: "ОЖИДАНИЕ (ВКЛ)",
    sched_nav_title: "Расписание",
    diag_nav_title: "Диагностика",
    system_ok: "Система ОК",
    sched_modal_title: "Недельное расписание",
    diag_modal_title: "Диагностика системы",
    close_btn: "Закрыть",
    split_master_locked_title: "Управляется главным контроллером (Ручное управление отключено)",
    split_cool_on_title: "Включить сплит на охлаждение",
    split_heat_on_title: "Включить сплит на обогрев",
    cooling_subtext: "Охлаждение",
    heating_subtext: "Отопление",
    cooling_valve: "Охлаждение",
    sched_cancel_expiry: "Отменить срок",
    sched_cancel_sr: "Отменить Smart Return",
    sched_return_at: "Возврат в",
    sched_no_zones: "Зоны термостата не настроены.",
    sched_copy_room_title: "Копировать/Вставить расписание комнаты",
    sched_confirm_clear_override: "Удалить временное ручное переопределение для этой комнаты?",
    sched_copied_alert: "Расписание скопировано! Нажмите 📋 на другой комнате для вставки.",
    sched_preset_sync_note: "Эталонные значения синхронизированы с пресетами системы",
    sched_plant_mode: "Режим системы:",
    sched_cool_mode_label: "❄️ Охлаждение (Cool)",
    sched_heat_mode_label: "🔥 Нагрев (Heat)",
    btn_cancel: "Отмена",
    btn_save: "Сохранить",
    sched_no_change_baseline: "⏸️ Без изменений / База",
    sched_save_slot: "💾 Сохранить слот",
    sched_save_ok: "✅ Расписание сохранено",
    sched_save_err: "❌ Ошибка сохранения расписания",
    sched_permanent: "Постоянно (Без срока)",
    sched_arrival_label: "Ожидаемое время возврата:",
    sched_plan_return: "Запланировать возврат",
    tel_open_charts_btn: "Графики и телеметрия",
    tel_zone_charts_btn: "Графики",
    tel_back_diag: "Назад к диагностике",
    tel_copy_snapshot: "Копировать снимок отладки",
    tel_copied: "Скопировано!",
    tel_title: "Графики и телеметрия системы",
    zone_role_diagnostic: "Только диагностика",
    zone_role_independent: "Независимая",
    diag_section_diagnostic_zones: "Зоны только диагностики",
    diag_section_diagnostic_zones_sub: "Пассивный тепловой мониторинг (без привода зоны)",
    tel_sub: "Встроенный SVG-движок с автообнаружением — адаптируется к зоне, приводу и типу котла",
    tel_dhw_band: "ГВС активно",
    tel_ot_chart: "Шина OpenTherm: подача, обратка и модуляция",
    tel_outdoor: "Наружная темп.",
    tel_waiting_history: "Ожидание данных истории Recorder...",
    tel_ot_dt_chart: "Перепад котла (ΔT) и общий запрос",
    tel_solar_boost: "Солнечный буст",
    tel_hp_chart: "Тепловой насос и наружная темп.",
    tel_generator_on: "Генератор ВКЛ/ВЫКЛ",
    tel_hp_sec_chart: "Заряд АКБ и циклы в час",
    tel_central_chart: "Центральное отопление (запрос)",
    tel_relay_chart: "Релейный котёл (ШИМ антидребезг)",
    tel_cycles_chart: "Циклы в час и наработка 24ч",
    tel_zone_contrib_chart: "Вклад зон в Master Demand",
    tel_kpi_backend: "Тип генератора",
    tel_kpi_plant_title: "Котельная (Live)",
    tel_kpi_zone_title: "Диагностика PID и зоны (Live)",
    tel_window_open: "Окно открыто",
    tel_temp_demand_chart: "Температура, уставка и привод",
    tel_phys_chart: "Физическая модель помещения (7 дней)",
    tel_heat_rate: "Скорость нагрева",
    tel_cool_rate: "Скорость остывания",
    tel_inertia: "Тепловая инерция",
    tel_hyst_chart: "Ошибка ΔT и зона гистерезиса",
    tel_hyst_banner: "Режим гистерезиса (±0.3 °C) — график ошибки/запроса вместо P/I/D",
    tel_pid_chart: "Составляющие PID в реальном времени",
    tel_energy_ret: "Класс / Удержание",
    tel_pid_balance: "Баланс составляющих выхода",
    hydraulics_title: "Вторичные контуры и смесители",
    hyd_pump_speed: "Скорость",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Цель",
    hyd_mixer_supply: "Подача",
    hyd_mixer_valve: "Клапан",
    hyd_overrun: "Выбег",
    hyd_reset_safety: "Сброс защиты",
    hyd_state_ok: "OK",
    hyd_state_fault: "Авария"
  },
  fr: {
    active_zones: "Zones actives",
    standby_idle: "Veille / Inactif",
    cool_mode: "Climatisation",
    fault_detected: "Alerte",
    target_temp: "Température cible",
    sched_delete: "Supprimer",
    preset: "Préréglage",
    sched_smart_return: "Retour intelligent",
    valve_label: "Vanne",
    heat_source_gas: "Gaz",
    heat_priority: "Priorité Chaleur",
    heat_source_electric: "Électrique",
    heat_source_dual: "Gaz + Électrique",
    enabled: "Activé",
    heating: "Chauffage",
    heating_active: "Chauffage Actif",
    idle: "En attente",
    off: "Désactivé",
    excluded: "Zone Exclue",
    bypass_msg: "Zone Exclue / Contournée",
    caldaia_circ: "Chaudière/Circulateur",
    system_active: "Système Actif",
    system_off: "Système Désactivé",
    searching: "Recherche...",
    master_not_found: "Maître non trouvé",
    temp_detected: "Détectée",
    custom_error: "Erreur de carte Multizone Thermostat",
    heat_mode: "Chauffer",
    primary: "Principale",
    secondary: "Secondaire",
    primary_tooltip: "Principale (Allume la chaudière)",
    secondary_tooltip: "Secondaire (Passive)",
    bypass_tooltip: "Contournement (Exclue)",
    master_title: "Chauffage Central",
    thermostat: "Thermostat",
    edit_title: "Titre Personnalisé (Optionnel)",
    edit_climate: "Thermostat (Entité Climate)",
    edit_switch: "Interrupteur de Zone",
    preset_manual: "Manuel",
    preset_eco: "Éco",
    preset_comfort: "Confort",
    preset_sleep: "Nuit",
    preset_away: "Absent",
    preset_card_title: "Préréglage Global",
    master_mode_heat: "Chaud",
    master_mode_cool: "Froid",
    cooling_active: "Refroidissement",
    hide_non_cooling: "Masquer les pièces non climatisées en été",
    minimize_non_cooling: "Réduire les pièces non climatisées en été",
    winter_only: "Hiver uniquement",
    edit_preset: "Entité Préréglage",
    plant_health_title: "Santé de l'installation et Chaudière",
    plant_health_sub: "Supervision hydraulique et usure des relais",
    cycles_label: "Fréquence d'allumage (Court-cycle)",
    cycles_unit: "cycles/h",
    wear_low: "Usure Faible (< 3.5 c/h)",
    wear_moderate: "Usure Modérée (3.5 - 5 c/h)",
    wear_high: "⚠️ Court-cycle Élevé (> 5 c/h)",
    runtime_24h: "Fonctionnement dernières 24h",
    runtime_sub: "Activité cumulative du relais",
    all_circuits_ok: "Tous les circuits sont opérationnels",
    no_anomalies: "Aucun blocage de vanne, fuite ou court-cycle détecté.",
    attention_cycles: "Attention : fréquence d'allumage élevée, paramètres à optimiser.",
    retention_label: "Rétention (-1°C)",
    hours: "heures",
    learning: "Apprentissage...",
    opt_insulation: "Excellente isolation",
    med_insulation: "Isolation moyenne",
    fast_dispersion: "Dispersion rapide",
    sizing_label: "Dimensionnement Radiateur",
    sizing_opt: "Ratio de puissance OK",
    sizing_under: "Chauffe lente (sous-dimensionné)",
    sizing_over: "Puissance élevée (surdimensionné)",
    sizing_waiting: "En attente de données thermiques",
    valve_status: "État de la vanne :",
    valve_ok: "Aucune anomalie",
    valve_closed_bypass: "Vanne Fermée (Bypass)",
    passive_heat_active: "Chaleur passive active",
    bypassed_tag: "CONTOURNÉ",
    primary_tag: "PRINCIPALE",
    secondary_tag: "SECONDAIRE",
    target: "cible",
    optimal: "OPTIMAL",
    warning: "ATTENTION",
    critical: "CRITIQUE",
    passive_heat_active_tooltip: "Chaleur passive ACTIVE (Cliquez pour désactiver)",
    passive_heat_inactive_tooltip: "Chaleur passive inactive (Cliquez pour activer)",
    anomaly_detected: "Anomalie Détectée",
    card_error_title: "Erreur de carte Multizone Thermostat",
    ot_telemetry: "Télémétrie OpenTherm",
    ot_dhw_active: "🚿 Eau Chaude (ECS)",
    ot_pressure: "Pression",
    ot_flow_temp: "Départ eau",
    ot_return_temp: "Retour eau",
    ot_modulation: "Modulation",
    ot_flame_status: "État flamme",
    ot_flame_on: "🔥 Allumée",
    ot_flame_off: "Éteinte",
    ot_condensing_ok: "Condensation OK",
    ot_return_hot: "Retour chaud (>54°C)",
sched_nav_title: "Programmation",
    sched_title: "Planificateur Multizone",
    sched_active: "Actif",
    sched_paused: "En pause",
    sched_in_use: "En cours",
    sched_baseline: "Ligne de base hors créneau",
    sched_activate_btn: "Activer Profil / Expiration",
    sched_smart_return_btn: "Retour Intelligent (Smart Return)",
    sched_reset_overrides: "Réinitialiser toutes les dérogations",
    sched_override_until: "Dérogation jusqu'à",
    sched_restore: "Rétablir",
    sched_explicit_off: "Éteint Explicite",
    sched_turn_on: "Rallumer",
    sched_editor_profile: "Modifier le profil",
    sched_duplicate: "Dupliquer profil",
    sched_bg_edit_notice: "Modification en arrière-plan (n'affecte pas le profil actif)",
    sched_new_block: "+ Nouveau créneau",
    sched_brush: "Pinceau 24h",
    sched_erase: "Gomme",
    sched_copy_weekdays: "Copier le jour sur Lun–Ven",
    sched_copy_weekend: "Copier le jour sur Sam–Dim",
    sched_preset_matrix_title: "Matrice de Préréglages Multizone",
    day_mon: "Lundi",
    day_tue: "Mardi",
    day_wed: "Mercredi",
    day_thu: "Jeudi",
    day_fri: "Vendredi",
    day_sat: "Samedi",
    day_sun: "Dimanche",
    prof_standard: "Standard",
    prof_smart_working: "Télétravail",
    prof_holiday: "Vacances",
    pid_section_title: "PID & Autotuner",
    pid_auto_badge: "Auto EMA",
    pid_manual_badge: "Manuel",
    pid_reset_btn: "Reset Autotuner",
    pid_click_to_edit: "Cliquer pour déverrouiller",
    pid_modal_title: "Avertissement de sécurité PID",
    pid_modal_warn: "Les gains Kp, Ki et Kd sont ajustés par l'autotuner adaptatif hebdomadaire. Le déverrouillage manuel suspend la calibration automatique sur ce paramètre.",
    pid_modal_value: "Nouvelle valeur",
    pid_modal_save: "Déverrouiller et enregistrer",
    pid_modal_restore: "Rétablir Auto",
    pid_modal_cancel: "Annuler",
    pid_reset_title: "Réinitialiser l'Autotuner",
    pid_reset_confirm_msg: "Effacer les cycles appris et relancer la calibration initiale (3 cycles) ?",
    pid_reset_confirm_btn: "Réinitialiser",
    pid_restore_backup_btn: "Restaurer PID",
    pid_restore_backup_title: "Restaurer le PID Autotuner",
    pid_restore_backup_confirm_msg: "Restaurer les paramètres PID calculés par l'autotuner avant la dernière réinitialisation ?",
    pid_restore_backup_confirm_btn: "Restaurer PID",
    pid_learning_status: "Apprentissage",
    pid_mode_manual: "Forçage Manuel",
    pid_mode_seed: "Base Auto EMA",
    pid_modal_seed_info: "Définit Kp, Ki et Kd comme base apprise initiale : l'Auto EMA hebdomadaire continue d'optimiser depuis ces valeurs. Mettez Kd = 0 pour un mode PI pur.",
    pid_modal_scale_note: "Échelle de demande 0–100% avec dt en secondes (ex. Kp = 100 → 100% par 1 °C d'erreur ; Kd = 0 pour PI seul).",
    pid_modal_seed_save: "Définir la base",
    sched_all_zones_row: "Toutes les Zones (Général)",
    sched_base_tag: "Base",
    sched_edit_slot: "Modifier le créneau",
    sched_new_slot: "Nouveau créneau",
    sched_time_duration: "Horaire et durée :",
    sched_duration: "Durée :",
    sched_start_time: "Heure de début",
    sched_end_time: "Heure de fin",
    sched_quick_duration: "Durée rapide :",
    sched_days_apply: "Jours d'application :",
    sched_weekdays_short: "Lun-Ven",
    sched_weekend_short: "Sam-Dim",
    sched_all_days: "Tous",
    sched_general_preset_label: "Préréglage général du créneau :",
    sched_general_preset_desc: "Préréglage principal appliqué à toutes les pièces sur ce créneau :",
    sched_zone_exceptions_label: "Exceptions par zone (optionnel) :",
    sched_zone_exceptions_desc: "Personnalisez ou excluez des pièces spécifiques tout en gardant le reste sur le préréglage général :",
    sched_follow_general: "Suivre le préréglage général",
    sched_err_start_before_end: "L'heure de début doit précéder l'heure de fin !",
    sched_err_select_day: "Veuillez sélectionner au moins un jour de la semaine !",
    day_mon_short: "Lun",
    day_tue_short: "Mar",
    day_wed_short: "Mer",
    day_thu_short: "Jeu",
    day_fri_short: "Ven",
    day_sat_short: "Sam",
    day_sun_short: "Dim",
    prio_auto_title: "Automatique (Surplus solaire → Électrique, sinon Gaz)",
    prio_combined: "Combiné",
    prio_combined_title: "Combiné (Chaudière + Split ensemble)",
    prio_electric: "Élec. Seul",
    prio_electric_title: "Électrique seul (Bloque chaudière)",
    prio_gas: "Gaz Seul",
    prio_gas_title: "Gaz seul (Bloque PAC et Split)",
    prio_gas_priority: "Préf. Gaz",
    prio_gas_priority_title: "Priorité Gaz (Chaudière principale, secours PAC/Split)",
    prio_electric_priority: "Préf. Élec.",
    prio_electric_priority_title: "Priorité Électrique (PAC/Split principal, secours Chaudière)",
    electric_cooling: "Refroidissement électrique",
    toggle_season_title: "Basculer Chauffage / Climatisation",
    central_plant: "Centrale Thermique",
    heating_label: "Chauffage",
    cooling_label: "Climatisation",
    boiler_label: "Chaudière",
    hp_label: "PAC",
    boiler_hp_label: "Chaudière + PAC",
    boiler_or_hp_label: "Chaudière / PAC",
    split_electric_label: "Split Électrique",
    state_off_upper: "ARRÊT",
    state_standby_upper: "VEILLE (ACTIF)",
    sched_nav_title: "Programmation",
    diag_nav_title: "Diagnostic",
    system_ok: "Système OK",
    sched_modal_title: "Programmation Hebdomadaire",
    diag_modal_title: "Diagnostic & Installation",
    close_btn: "Fermer",
    split_master_locked_title: "Géré par le système Master (Contrôle manuel désactivé)",
    split_cool_on_title: "Allumer Split Climatisation",
    split_heat_on_title: "Allumer Split Chauffage",
    cooling_subtext: "Climatisation",
    heating_subtext: "Chauffage",
    cooling_valve: "Climatisation",
    sched_cancel_expiry: "Annuler expiration",
    sched_cancel_sr: "Annuler Smart Return",
    sched_return_at: "Retour à",
    sched_no_zones: "Aucune zone configurée.",
    sched_copy_room_title: "Copier/Coller programmation pièce",
    sched_confirm_clear_override: "Supprimer la dérogation manuelle temporaire pour cette pièce ?",
    sched_copied_alert: "Programmation copiée ! Cliquez sur 📋 sur une autre pièce pour coller.",
    sched_preset_sync_note: "Valeurs de référence synchronisées avec les préréglages système",
    sched_plant_mode: "Mode Système :",
    sched_cool_mode_label: "❄️ Climatisation (Cool)",
    sched_heat_mode_label: "🔥 Chauffage (Heat)",
    btn_cancel: "Annuler",
    btn_save: "Enregistrer",
    sched_no_change_baseline: "⏸️ Aucun changement / Base",
    sched_save_slot: "💾 Enregistrer créneau",
    sched_save_ok: "✅ Programmation enregistrée",
    sched_save_err: "❌ Échec de l'enregistrement de la programmation",
    sched_permanent: "Permanent (Sans expiration)",
    sched_arrival_label: "Heure de retour prévue :",
    sched_plan_return: "Planifier le retour",
    tel_open_charts_btn: "Graphiques & Télémétrie",
    tel_zone_charts_btn: "Graphiques",
    tel_back_diag: "Retour au Diagnostic",
    tel_copy_snapshot: "Copier le Snapshot Support",
    tel_copied: "Copié !",
    tel_title: "Graphiques & Télémétrie Système",
    zone_role_diagnostic: "Diagnostic seul",
    zone_role_independent: "Indépendante",
    diag_section_diagnostic_zones: "Zones Diagnostic Seul",
    diag_section_diagnostic_zones_sub: "Suivi thermique passif (sans actionneur de zone)",
    tel_sub: "Moteur SVG natif auto-découvert — s'adapte au mode, à l'actionneur et au générateur",
    tel_dhw_band: "ECS Active",
    tel_ot_chart: "Bus OpenTherm : Départ, Retour & Modulation",
    tel_outdoor: "Temp. Extérieure",
    tel_waiting_history: "En attente de l'historique Recorder...",
    tel_ot_dt_chart: "Delta Chaudière (ΔT) & Demande Globale",
    tel_solar_boost: "Boost Solaire",
    tel_hp_chart: "Pompe à Chaleur & Extérieur",
    tel_generator_on: "Générateur ON/OFF",
    tel_hp_sec_chart: "Batterie SoC & Cycles/h",
    tel_central_chart: "Chauffage Central Collectif",
    tel_relay_chart: "Chaudière Relais (PWM Anti-Chattering)",
    tel_cycles_chart: "Cycles/h & Durée Cumulée",
    tel_zone_contrib_chart: "Contribution Zones vs Master Demand",
    tel_kpi_backend: "Type de Générateur",
    tel_kpi_plant_title: "Chaufferie en Direct",
    tel_kpi_zone_title: "Diagnostic PID & Pièce Live",
    tel_window_open: "Fenêtre Ouverte",
    tel_temp_demand_chart: "Température, Consigne & Actionneur",
    tel_phys_chart: "Modèle Thermique Physique (7 Jours)",
    tel_heat_rate: "Vitesse de Chauffe",
    tel_cool_rate: "Déperdition / Refroid.",
    tel_inertia: "Inertie Thermique",
    tel_hyst_chart: "Erreur ΔT vs Hystérésis & Demande",
    tel_hyst_banner: "Phase Hystérésis (±0.3 °C) — Erreur/Demande affichée au lieu de P/I/D",
    tel_pid_chart: "Décomposition Live des Termes PID",
    tel_energy_ret: "Classe / Rétention",
    tel_pid_balance: "Balance Live des Termes PID",
    hydraulics_title: "Circuits Secondaires & Vannes Mélangeuses",
    hyd_pump_speed: "Vitesse",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Cible",
    hyd_mixer_supply: "Départ",
    hyd_mixer_valve: "Vanne",
    hyd_overrun: "Post-circ.",
    hyd_reset_safety: "Réinit. Sécurité",
    hyd_state_ok: "OK",
    hyd_state_fault: "Arrêt Sécurité"
  },
  de: {
    active_zones: "Aktive Zonen",
    standby_idle: "Standby / Inaktiv",
    cool_mode: "Kühlen",
    fault_detected: "Alarm",
    target_temp: "Zieltemperatur",
    sched_delete: "Löschen",
    preset: "Voreinstellung",
    sched_smart_return: "Smart Return",
    valve_label: "Ventil",
    heat_source_gas: "Gas",
    heat_priority: "Wärmepriorität",
    heat_source_electric: "Elektrisch",
    heat_source_dual: "Gas + Elektrisch",
    enabled: "Aktiviert",
    heating: "Heizen",
    heating_active: "Heizung Aktiv",
    idle: "Standby",
    off: "Aus",
    excluded: "Zone Ausgeschlossen",
    bypass_msg: "Zone Ausgeschlossen / Umgangen",
    caldaia_circ: "Kessel/Umwälzpumpe",
    system_active: "System Aktiv",
    system_off: "System Aus",
    searching: "Suchen...",
    master_not_found: "Master nicht gefunden",
    temp_detected: "Erkannt",
    custom_error: "Multizone Thermostat Karte Fehler",
    heat_mode: "Heizen",
    primary: "Primär",
    secondary: "Sekundär",
    primary_tooltip: "Primär (Schaltet Kessel ein)",
    secondary_tooltip: "Sekundär (Passiv)",
    bypass_tooltip: "Bypass (Ausgeschlossen)",
    master_title: "Zentralheizung",
    thermostat: "Thermostat",
    edit_title: "Benutzerdefinierter Titel (Optional)",
    edit_climate: "Thermostat (Climate-Entität)",
    edit_switch: "Zonenschalter",
    preset_manual: "Manuell",
    preset_eco: "Eco",
    preset_comfort: "Komfort",
    preset_sleep: "Nacht",
    preset_away: "Abwesend",
    preset_card_title: "Globales Preset",
    master_mode_heat: "Heizen",
    master_mode_cool: "Kühlen",
    cooling_active: "Kühlen aktiv",
    hide_non_cooling: "Nicht gekühlte Räume im Sommer ausblenden",
    minimize_non_cooling: "Nicht gekühlte Räume im Sommer minimieren",
    winter_only: "Nur Winter",
    edit_preset: "Preset-Entität",
    plant_health_title: "Anlagenzustand & Kessel",
    plant_health_sub: "Hydrauliküberwachung und Relaisverschleiß",
    cycles_label: "Zündhäufigkeit (Kurztakten)",
    cycles_unit: "Zyklen/h",
    wear_low: "Geringer Verschleiß (< 3.5 Z/h)",
    wear_moderate: "Mittlerer Verschleiß (3.5 - 5 Z/h)",
    wear_high: "⚠️ Hohes Kurztakten (> 5 Z/h)",
    runtime_24h: "Laufzeit letzte 24h",
    runtime_sub: "Kumulierte Relaisaktivität",
    all_circuits_ok: "Alle Kreise betriebsbereit",
    no_anomalies: "Keine Ventilblockierung, Leckage oder Kurztakten erkannt.",
    attention_cycles: "Achtung: Hohe Zündhäufigkeit, Parameter optimieren.",
    retention_label: "Wärmespeicherung (-1°C)",
    hours: "Stunden",
    learning: "Lernen...",
    opt_insulation: "Hervorragende Isolierung",
    med_insulation: "Mittlere Isolierung",
    fast_dispersion: "Schneller Wärmeverlust",
    sizing_label: "Heizkörperdimensionierung",
    sizing_opt: "Leistungsverhältnis OK",
    sizing_under: "Langsames Aufheizen (unterdimensioniert)",
    sizing_over: "Hohe Leistung (überdimensioniert)",
    sizing_waiting: "Warten auf thermische Daten",
    valve_status: "Ventilstatus:",
    valve_ok: "Keine Anomalien",
    valve_closed_bypass: "Ventil Geschlossen (Bypass)",
    passive_heat_active: "Passive Wärme aktiv",
    bypassed_tag: "UMGANGEN",
    primary_tag: "PRIMÄR",
    secondary_tag: "SEKUNDÄR",
    target: "ziel",
    optimal: "OPTIMAL",
    warning: "WARNUNG",
    critical: "KRITISCH",
    passive_heat_active_tooltip: "Passive Heizung AKTIV (Klicken zum Deaktivieren)",
    passive_heat_inactive_tooltip: "Passive Heizung inaktiv (Klicken zum Aktivieren)",
    anomaly_detected: "Anomalie Erkannt",
    card_error_title: "Multizone Thermostat Karte Fehler",
    ot_telemetry: "OpenTherm-Telemetrie",
    ot_dhw_active: "🚿 Warmwasser (WW)",
    ot_pressure: "Druck",
    ot_flow_temp: "Vorlauftemp.",
    ot_return_temp: "Rücklauftemp.",
    ot_modulation: "Modulation",
    ot_flame_status: "Flammenstatus",
    ot_flame_on: "🔥 An",
    ot_flame_off: "Aus",
    ot_condensing_ok: "Brennwert OK",
    ot_return_hot: "Hoher Rücklauf (>54°C)",
sched_nav_title: "Zeitplan",
    sched_title: "Multizone Zeitplan",
    sched_active: "Aktiv",
    sched_paused: "Pausiert",
    sched_in_use: "In Benutzung",
    sched_baseline: "Basiswert außerhalb",
    sched_activate_btn: "Profil aktivieren / Ablauf",
    sched_smart_return_btn: "Intelligente Rückkehr (Smart Return)",
    sched_reset_overrides: "Alle Übersteuerungen zurücksetzen",
    sched_override_until: "Übersteuerung bis",
    sched_restore: "Zurücksetzen",
    sched_explicit_off: "Explizit AUS",
    sched_turn_on: "Einschalten",
    sched_editor_profile: "Profil bearbeiten",
    sched_duplicate: "Profil duplizieren",
    sched_bg_edit_notice: "Hintergrundbearbeitung (beeinflusst aktives Profil nicht)",
    sched_new_block: "+ Neuer Zeitblock",
    sched_brush: "24h Pinsel",
    sched_erase: "Radierer",
    sched_copy_weekdays: "Tag auf Mo–Fr kopieren",
    sched_copy_weekend: "Tag auf Sa–So kopieren",
    sched_preset_matrix_title: "Multizone Preset-Matrix",
    day_mon: "Montag",
    day_tue: "Dienstag",
    day_wed: "Mittwoch",
    day_thu: "Donnerstag",
    day_fri: "Freitag",
    day_sat: "Samstag",
    day_sun: "Sonntag",
    prof_standard: "Standard",
    prof_smart_working: "Homeoffice",
    prof_holiday: "Feiertag",
    pid_section_title: "PID & Autotuner",
    pid_auto_badge: "Auto EMA",
    pid_manual_badge: "Manuell",
    pid_reset_btn: "Autotuner Zurücksetzen",
    pid_click_to_edit: "Zum Entsperren klicken",
    pid_modal_title: "PID-Sicherheitswarnung",
    pid_modal_warn: "Kp, Ki und Kd werden wöchentlich automatisch angepasst. Manuelles Entsperren pausiert das Auto-Tuning für diesen Wert.",
    pid_modal_value: "Neuer Wert",
    pid_modal_save: "Entsperren & Speichern",
    pid_modal_restore: "Automatik wiederherstellen",
    pid_modal_cancel: "Abbrechen",
    pid_reset_title: "Autotuner Zurücksetzen",
    pid_reset_confirm_msg: "Gelernte Zyklen löschen und 3-Zyklus-Kalibrierung neu starten?",
    pid_reset_confirm_btn: "Zurücksetzen",
    pid_restore_backup_btn: "PID Wiederherstellen",
    pid_restore_backup_title: "Autotuner-PID wiederherstellen",
    pid_restore_backup_confirm_msg: "Die vor dem letzten Zurücksetzen vom Autotuner gelernten PID-Parameter wiederherstellen?",
    pid_restore_backup_confirm_btn: "PID Wiederherstellen",
    pid_learning_status: "Lernen",
    pid_mode_manual: "Manueller Override",
    pid_mode_seed: "Auto-EMA-Basis",
    pid_modal_seed_info: "Setzt Kp, Ki und Kd als gelernte Startbasis, sodass die wöchentliche Auto-EMA-Optimierung darauf aufbaut. Kd = 0 für reinen PI-Betrieb.",
    pid_modal_scale_note: "0–100% Bedarfsskala mit dt in Sekunden (z. B. Kp = 100 → 100% pro 1 °C Fehler; Kd = 0 für reinen PI).",
    pid_modal_seed_save: "Basis setzen",
    sched_all_zones_row: "Alle Zonen (Allgemein)",
    sched_base_tag: "Basis",
    sched_edit_slot: "Zeitfenster bearbeiten",
    sched_new_slot: "Neues Zeitfenster",
    sched_time_duration: "Zeit & Dauer:",
    sched_duration: "Dauer:",
    sched_start_time: "Startzeit",
    sched_end_time: "Endzeit",
    sched_quick_duration: "Schnellauswahl:",
    sched_days_apply: "Wochentage:",
    sched_weekdays_short: "Mo-Fr",
    sched_weekend_short: "Sa-So",
    sched_all_days: "Alle",
    sched_general_preset_label: "Allgemeines Zeitfenster-Preset:",
    sched_general_preset_desc: "Haupt-Preset für alle Räume in diesem Zeitfenster:",
    sched_zone_exceptions_label: "Ausnahmen pro Zone (Optional):",
    sched_zone_exceptions_desc: "Einzelne Räume anpassen oder ausschließen, während der Rest dem allgemeinen Preset folgt:",
    sched_follow_general: "Allgemeinem Preset folgen",
    sched_err_start_before_end: "Die Startzeit muss vor der Endzeit liegen!",
    sched_err_select_day: "Bitte wählen Sie mindestens einen Wochentag aus!",
    day_mon_short: "Mo",
    day_tue_short: "Di",
    day_wed_short: "Mi",
    day_thu_short: "Do",
    day_fri_short: "Fr",
    day_sat_short: "Sa",
    day_sun_short: "So",
    prio_auto_title: "Automatisch (Solarüberschuss → Strom, sonst Gas)",
    prio_combined: "Kombi",
    prio_combined_title: "Kombiniert (Kessel + Split zusammen)",
    prio_electric: "Nur Strom",
    prio_electric_title: "Nur Elektrisch (Kessel sperren)",
    prio_gas: "Nur Gas",
    prio_gas_title: "Nur Gas (WP & Split sperren)",
    prio_gas_priority: "Gas Prio",
    prio_gas_priority_title: "Gas-Priorität (Kessel primär, WP/Split-Backup)",
    prio_electric_priority: "Strom Prio",
    prio_electric_priority_title: "Strom-Priorität (WP/Split primär, Kessel-Backup)",
    electric_cooling: "Elektrische Kühlung",
    toggle_season_title: "Heizen / Kühlen umschalten",
    central_plant: "Heizzentrale",
    heating_label: "Heizen",
    cooling_label: "Kühlen",
    boiler_label: "Kessel",
    hp_label: "WP",
    boiler_hp_label: "Kessel + WP",
    boiler_or_hp_label: "Kessel / WP",
    split_electric_label: "Elektro-Split",
    state_off_upper: "AUS",
    state_standby_upper: "BEREITSCHAFT (EIN)",
    sched_nav_title: "Zeitplan",
    diag_nav_title: "Diagnose",
    system_ok: "System OK",
    sched_modal_title: "Wochenzeitplan",
    diag_modal_title: "Anlage & Diagnose",
    close_btn: "Schließen",
    split_master_locked_title: "Von Master-Anlage gesteuert (Manuelle Steuerung deaktiviert)",
    split_cool_on_title: "Split Kühlung einschalten",
    split_heat_on_title: "Split Heizen einschalten",
    cooling_subtext: "Kühlen",
    heating_subtext: "Heizen",
    cooling_valve: "Kühlen",
    sched_cancel_expiry: "Ablauf abbrechen",
    sched_cancel_sr: "Smart Return abbrechen",
    sched_return_at: "Rückkehr um",
    sched_no_zones: "Keine Thermostat-Zonen konfiguriert.",
    sched_copy_room_title: "Raumzeitplan kopieren/einfügen",
    sched_confirm_clear_override: "Temporäre manuelle Übersteuerung für diesen Raum entfernen?",
    sched_copied_alert: "Raumzeitplan kopiert! Klicken Sie auf 📋 in einem anderen Raum zum Einfügen.",
    sched_preset_sync_note: "Referenzwerte mit Standard-Voreinstellungen synchronisiert",
    sched_plant_mode: "Anlagenmodus:",
    sched_cool_mode_label: "❄️ Kühlen (Cool)",
    sched_heat_mode_label: "🔥 Heizen (Heat)",
    btn_cancel: "Abbrechen",
    btn_save: "Speichern",
    sched_no_change_baseline: "⏸️ Keine Änderung / Basis",
    sched_save_slot: "💾 Zeitfenster speichern",
    sched_save_ok: "✅ Zeitplan gespeichert",
    sched_save_err: "❌ Fehler beim Speichern des Zeitplans",
    sched_permanent: "Dauerhaft (Kein Ablauf)",
    sched_arrival_label: "Erwartete Rückkehrzeit:",
    sched_plan_return: "Rückkehr planen",
    tel_open_charts_btn: "Diagramme & Telemetrie",
    tel_zone_charts_btn: "Diagramme",
    tel_back_diag: "Zurück zur Diagnose",
    tel_copy_snapshot: "Support-Snapshot kopieren",
    tel_copied: "Kopiert!",
    tel_title: "Anlagen- & Raum-Telemetriediagramme",
    zone_role_diagnostic: "Nur Diagnose",
    zone_role_independent: "Unabhängig",
    diag_section_diagnostic_zones: "Nur-Diagnose-Zonen",
    diag_section_diagnostic_zones_sub: "Passives thermisches Monitoring (ohne Zonenaktor)",
    tel_sub: "Auto-Discovery SVG-Engine — passt sich Regelung, Aktor und Wärmeerzeuger an",
    tel_dhw_band: "Warmwasser aktiv",
    tel_ot_chart: "OpenTherm-Bus: Vorlauf, Rücklauf & Modulation",
    tel_outdoor: "Außentemperatur",
    tel_waiting_history: "Warte auf Recorder-Verlaufsdaten...",
    tel_ot_dt_chart: "Kessel-Spreizung (ΔT) & Master-Bedarf",
    tel_solar_boost: "Solar-Boost",
    tel_hp_chart: "Wärmepumpe & Außentemperatur",
    tel_generator_on: "Erzeuger EIN/AUS",
    tel_hp_sec_chart: "Batterie-SoC & Zyklen/h",
    tel_central_chart: "Zentralheizung (Bedarf)",
    tel_relay_chart: "Relais-Kessel (Anti-Chattering PWM)",
    tel_cycles_chart: "Zyklen/h & Laufzeit 24h",
    tel_zone_contrib_chart: "Zonenbeiträge vs. Master-Bedarf",
    tel_kpi_backend: "Wärmeerzeuger",
    tel_kpi_plant_title: "Zentrale Anlage Live",
    tel_kpi_zone_title: "Live-PID & Raumdiagnose",
    tel_window_open: "Fenster offen",
    tel_temp_demand_chart: "Temperatur, Sollwert & Aktor",
    tel_phys_chart: "Thermisches Raummodell (7 Tage)",
    tel_heat_rate: "Aufheizrate",
    tel_cool_rate: "Abkühlrate",
    tel_inertia: "Wärmeträgheit",
    tel_hyst_chart: "Fehler ΔT vs. Hysterese & Bedarf",
    tel_hyst_banner: "Hysterese-Phase (±0.3 °C) — Fehler/Bedarf statt P/I/D",
    tel_pid_chart: "Live-Aufschlüsselung der PID-Anteile",
    tel_energy_ret: "Klasse / Speicherung",
    tel_pid_balance: "Live-Verteilung der PID-Anteile",
    hydraulics_title: "Sekundärkreise & Mischventile",
    hyd_pump_speed: "Drehzahl",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Soll",
    hyd_mixer_supply: "Vorlauf",
    hyd_mixer_valve: "Ventil",
    hyd_overrun: "Nachlauf",
    hyd_reset_safety: "Sicherheit Reset",
    hyd_state_ok: "OK",
    hyd_state_fault: "Störung"
  },
  es: {
    active_zones: "Zonas activas",
    standby_idle: "En espera",
    cool_mode: "Refrigeración",
    fault_detected: "Alerta",
    target_temp: "Temperatura objetivo",
    sched_delete: "Eliminar",
    preset: "Preajuste",
    sched_smart_return: "Retorno inteligente",
    valve_label: "Válvula",
    heat_source_gas: "Gas",
    heat_priority: "Prioridad de Calor",
    heat_source_electric: "Eléctrico",
    heat_source_dual: "Gas + Eléctrico",
    enabled: "Activado",
    heating: "Calefacción",
    heating_active: "Calefacción Activa",
    idle: "En espera",
    off: "Apagado",
    excluded: "Zona Excluida",
    bypass_msg: "Zona Excluida / Ignorada",
    caldaia_circ: "Caldera/Bomba",
    system_active: "Sistema Activo",
    system_off: "Sistema Apagado",
    searching: "Buscando...",
    master_not_found: "Maestro no encontrado",
    temp_detected: "Detectada",
    custom_error: "Error en tarjeta Multizone Thermostat",
    heat_mode: "Calor",
    primary: "Principal",
    secondary: "Secundaria",
    primary_tooltip: "Principal (Enciende la caldera)",
    secondary_tooltip: "Secundaria (Pasiva)",
    bypass_tooltip: "Ignorar (Excluida)",
    master_title: "Calefacción Central",
    thermostat: "Termostato",
    edit_title: "Título Personalizado (Opcional)",
    edit_climate: "Termostato (Entidad Climate)",
    edit_switch: "Interruptor de Zona",
    preset_manual: "Manual",
    preset_eco: "Eco",
    preset_comfort: "Confort",
    preset_sleep: "Noche",
    preset_away: "Ausente",
    preset_card_title: "Preajuste Global",
    master_mode_heat: "Calor",
    master_mode_cool: "Frío",
    cooling_active: "Refrigerando",
    hide_non_cooling: "Ocultar habitaciones no climatizadas en verano",
    minimize_non_cooling: "Minimizar habitaciones no climatizadas en verano",
    winter_only: "Solo invierno",
    edit_preset: "Entidad de Preajuste",
    plant_health_title: "Salud de la Planta y Caldera",
    plant_health_sub: "Supervisión hidráulica y desgaste de relés",
    cycles_label: "Frecuencia de encendido (Ciclo corto)",
    cycles_unit: "ciclos/h",
    wear_low: "Desgaste Bajo (< 3.5 c/h)",
    wear_moderate: "Desgaste Moderado (3.5 - 5 c/h)",
    wear_high: "⚠️ Ciclo corto elevado (> 5 c/h)",
    runtime_24h: "Funcionamiento últimas 24h",
    runtime_sub: "Actividad acumulativa del relé",
    all_circuits_ok: "Todos los circuitos operativos",
    no_anomalies: "No se detectaron bloqueos de válvulas, fugas ni ciclos cortos.",
    attention_cycles: "Atención: alta frecuencia de encendido, optimizar parámetros.",
    retention_label: "Retención (-1°C)",
    hours: "horas",
    learning: "Aprendiendo...",
    opt_insulation: "Excelente aislamiento",
    med_insulation: "Aislamiento medio",
    fast_dispersion: "Pérdida de calor rápida",
    sizing_label: "Tamaño del radiador",
    sizing_opt: "Relación de potencia OK",
    sizing_under: "Calentamiento lento (infradimensionado)",
    sizing_over: "Potencia elevada (sobredimensionado)",
    sizing_waiting: "Esperando datos térmicos",
    valve_status: "Estado de la válvula:",
    valve_ok: "Sin anomalías",
    valve_closed_bypass: "Válvula Cerrada (Bypass)",
    passive_heat_active: "Calor pasivo activo",
    bypassed_tag: "IGNORADA",
    primary_tag: "PRINCIPAL",
    secondary_tag: "SECUNDARIA",
    target: "objetivo",
    optimal: "ÓPTIMO",
    warning: "ADVERTENCIA",
    critical: "CRÍTICO",
    passive_heat_active_tooltip: "Calor Pasivo ACTIVO (Clic para desactivar)",
    passive_heat_inactive_tooltip: "Calor Pasivo inactivo (Clic para activar)",
    anomaly_detected: "Anomalía Detectada",
    card_error_title: "Error en tarjeta Multizone Thermostat",
    ot_telemetry: "Telemetría OpenTherm",
    ot_dhw_active: "🚿 Agua Caliente (ACS)",
    ot_pressure: "Presión",
    ot_flow_temp: "Impulsión agua",
    ot_return_temp: "Retorno agua",
    ot_modulation: "Modulación",
    ot_flame_status: "Estado llama",
    ot_flame_on: "🔥 Encendida",
    ot_flame_off: "Apagada",
    ot_condensing_ok: "Condensación OK",
    ot_return_hot: "Retorno caliente (>54°C)",
sched_nav_title: "Programación",
    sched_title: "Planificador Multizona",
    sched_active: "Activo",
    sched_paused: "En pausa",
    sched_in_use: "En uso",
    sched_baseline: "Línea base fuera de bloque",
    sched_activate_btn: "Activar Perfil / Caducidad",
    sched_smart_return_btn: "Retorno Inteligente (Smart Return)",
    sched_reset_overrides: "Restablecer todas las anulaciones",
    sched_override_until: "Anulación hasta",
    sched_restore: "Restablecer",
    sched_explicit_off: "Apagado Explícito",
    sched_turn_on: "Encender",
    sched_editor_profile: "Editar perfil",
    sched_duplicate: "Duplicar perfil",
    sched_bg_edit_notice: "Edición en segundo plano (no afecta al perfil activo)",
    sched_new_block: "+ Nuevo bloque de tiempo",
    sched_brush: "Pincel 24h",
    sched_erase: "Borrador",
    sched_copy_weekdays: "Copiar día a Lun–Vie",
    sched_copy_weekend: "Copiar día a Sáb–Dom",
    sched_preset_matrix_title: "Matriz de Ajustes Multizona",
    day_mon: "Lunes",
    day_tue: "Martes",
    day_wed: "Miércoles",
    day_thu: "Jueves",
    day_fri: "Viernes",
    day_sat: "Sábado",
    day_sun: "Domingo",
    prof_standard: "Estándar",
    prof_smart_working: "Teletrabajo",
    prof_holiday: "Festivo",
    pid_section_title: "PID y Autotuner",
    pid_auto_badge: "Auto EMA",
    pid_manual_badge: "Manual",
    pid_reset_btn: "Reiniciar Autotuner",
    pid_click_to_edit: "Clic para desbloquear",
    pid_modal_title: "Aviso de Seguridad PID",
    pid_modal_warn: "Los valores Kp, Ki y Kd se calibran automáticamente cada semana. Desbloquearlos pausa el ajuste automático y puede causar oscilaciones.",
    pid_modal_value: "Nuevo valor",
    pid_modal_save: "Desbloquear y Guardar",
    pid_modal_restore: "Restaurar Automático",
    pid_modal_cancel: "Cancelar",
    pid_reset_title: "Confirmar Reinicio Autotuner",
    pid_reset_confirm_msg: "¿Borrar los ciclos aprendidos y reiniciar la calibración inicial de 3 ciclos?",
    pid_reset_confirm_btn: "Reiniciar",
    pid_restore_backup_btn: "Restaurar PID",
    pid_restore_backup_title: "Restaurar PID del Autotuner",
    pid_restore_backup_confirm_msg: "¿Restaurar los parámetros PID calculados por el autotuner antes del último reinicio?",
    pid_restore_backup_confirm_btn: "Restaurar PID",
    pid_learning_status: "Aprendiendo",
    pid_mode_manual: "Anulación Manual",
    pid_mode_seed: "Base Auto EMA",
    pid_modal_seed_info: "Establece Kp, Ki y Kd como base aprendida inicial para que Auto EMA semanal siga optimizando desde estos valores. Usa Kd = 0 para PI puro.",
    pid_modal_scale_note: "Escala 0–100% de demanda con dt en segundos (ej. Kp = 100 → 100% por 1 °C de error; Kd = 0 para solo PI).",
    pid_modal_seed_save: "Fijar Base",
    sched_all_zones_row: "Todas las Zonas (General)",
    sched_base_tag: "Base",
    sched_edit_slot: "Editar franja horaria",
    sched_new_slot: "Nueva franja horaria",
    sched_time_duration: "Horario y duración:",
    sched_duration: "Duración:",
    sched_start_time: "Hora de inicio",
    sched_end_time: "Hora de fin",
    sched_quick_duration: "Duración rápida:",
    sched_days_apply: "Días de aplicación:",
    sched_weekdays_short: "Lun-Vie",
    sched_weekend_short: "Sáb-Dom",
    sched_all_days: "Todos",
    sched_general_preset_label: "Preajuste general de la franja:",
    sched_general_preset_desc: "Preajuste principal aplicado a todas las habitaciones en esta franja:",
    sched_zone_exceptions_label: "Excepciones por zona (opcional):",
    sched_zone_exceptions_desc: "Personaliza o excluye habitaciones manteniendo el resto en el preajuste general:",
    sched_follow_general: "Seguir preajuste general",
    sched_err_start_before_end: "¡La hora de inicio debe ser anterior a la hora de fin!",
    sched_err_select_day: "¡Selecciona al menos un día de la semana!",
    day_mon_short: "Lun",
    day_tue_short: "Mar",
    day_wed_short: "Mié",
    day_thu_short: "Jue",
    day_fri_short: "Vie",
    day_sat_short: "Sáb",
    day_sun_short: "Dom",
    prio_auto_title: "Automático (Excedente solar → Eléctrico, si no Gas)",
    prio_combined: "Combinado",
    prio_combined_title: "Combinado (Caldera + Split juntos)",
    prio_electric: "Solo Eléc.",
    prio_electric_title: "Solo Eléctrico (Bloquea Caldera)",
    prio_gas: "Solo Gas",
    prio_gas_title: "Solo Gas (Bloquea Split y Bomba Calor)",
    prio_gas_priority: "Pref. Gas",
    prio_gas_priority_title: "Prioridad Gas (Caldera primaria, respaldo Bomba Calor/Split)",
    prio_electric_priority: "Pref. Eléc.",
    prio_electric_priority_title: "Prioridad Eléctrica (Bomba Calor/Split primario, respaldo Caldera)",
    electric_cooling: "Refrigeración Eléctrica",
    toggle_season_title: "Cambiar Calefacción / Refrigeración",
    central_plant: "Planta Central",
    heating_label: "Calefacción",
    cooling_label: "Refrigeración",
    boiler_label: "Caldera",
    hp_label: "BC",
    boiler_hp_label: "Caldera + BC",
    boiler_or_hp_label: "Caldera / BC",
    split_electric_label: "Split Eléctrico",
    state_off_upper: "APAGADO",
    state_standby_upper: "EN ESPERA (ACTIVO)",
    sched_nav_title: "Programación",
    diag_nav_title: "Diagnóstico",
    system_ok: "Sistema OK",
    sched_modal_title: "Programación Semanal",
    diag_modal_title: "Diagnóstico y Planta",
    close_btn: "Cerrar",
    split_master_locked_title: "Gestionado por Planta Master (Control manual desactivado)",
    split_cool_on_title: "Encender Split Refrigeración",
    split_heat_on_title: "Encender Split Calefacción",
    cooling_subtext: "Refrigeración",
    heating_subtext: "Calefacción",
    cooling_valve: "Refrigeración",
    sched_cancel_expiry: "Cancelar caducidad",
    sched_cancel_sr: "Cancelar Smart Return",
    sched_return_at: "Regreso a las",
    sched_no_zones: "No hay zonas configuradas.",
    sched_copy_room_title: "Copiar/Pegar programación de habitación",
    sched_confirm_clear_override: "¿Eliminar la anulación manual temporal de esta habitación?",
    sched_copied_alert: "¡Programación copiada! Pulsa 📋 en otra habitación para pegar.",
    sched_preset_sync_note: "Valores de referencia sincronizados con los preajustes de planta",
    sched_plant_mode: "Modo de Planta:",
    sched_cool_mode_label: "❄️ Refrigeración (Cool)",
    sched_heat_mode_label: "🔥 Calefacción (Heat)",
    btn_cancel: "Cancelar",
    btn_save: "Guardar",
    sched_no_change_baseline: "⏸️ Sin cambios / Base",
    sched_save_slot: "💾 Guardar Franja",
    sched_save_ok: "✅ Programación guardada",
    sched_save_err: "❌ Error al guardar la programación",
    sched_permanent: "Permanente (Sin caducidad)",
    sched_arrival_label: "Hora prevista de llegada:",
    sched_plan_return: "Planificar Regreso",
    tel_open_charts_btn: "Gráficos y Telemetría",
    tel_zone_charts_btn: "Gráficos",
    tel_back_diag: "Volver a Diagnóstico",
    tel_copy_snapshot: "Copiar Snapshot de Soporte",
    tel_copied: "¡Copiado!",
    tel_title: "Gráficos y Telemetría de Planta",
    zone_role_diagnostic: "Solo Diagnóstico",
    zone_role_independent: "Independiente",
    diag_section_diagnostic_zones: "Zonas Solo Diagnóstico",
    diag_section_diagnostic_zones_sub: "Monitorización térmica pasiva (sin actuador de zona)",
    tel_sub: "Motor SVG nativo con autodescubrimiento — adaptable a modo, actuador y generador",
    tel_dhw_band: "ACS Activa",
    tel_ot_chart: "Bus OpenTherm: Impulsión, Retorno y Modulación",
    tel_outdoor: "Temp. Exterior",
    tel_waiting_history: "Esperando datos históricos del Recorder...",
    tel_ot_dt_chart: "Salto Térmico (ΔT) y Demanda Maestra",
    tel_solar_boost: "Boost Solar",
    tel_hp_chart: "Bomba de Calor y Exterior",
    tel_generator_on: "Generador ON/OFF",
    tel_hp_sec_chart: "Batería SoC y Ciclos/h",
    tel_central_chart: "Planta Centralizada (Demanda)",
    tel_relay_chart: "Caldera de Relé (PWM Anti-Chattering)",
    tel_cycles_chart: "Ciclos/h y Horas Acumuladas",
    tel_zone_contrib_chart: "Contribución de Zonas vs Master Demand",
    tel_kpi_backend: "Tipo de Generador",
    tel_kpi_plant_title: "Planta Central en Vivo",
    tel_kpi_zone_title: "Diagnóstico PID y Zona en Vivo",
    tel_window_open: "Ventana Abierta",
    tel_temp_demand_chart: "Temperatura, Consigna y Actuador",
    tel_phys_chart: "Modelo Térmico Físico (7 Días)",
    tel_heat_rate: "Tasa de Calentamiento",
    tel_cool_rate: "Pérdida / Enfriamiento",
    tel_inertia: "Inercia Térmica",
    tel_hyst_chart: "Error ΔT vs Histéresis y Demanda",
    tel_hyst_banner: "Fase Histéresis (±0.3 °C) — Mostrando Error/Demanda en lugar de P/I/D",
    tel_pid_chart: "Desglose Live de Términos PID",
    tel_energy_ret: "Clase / Retención",
    tel_pid_balance: "Balance Live de Términos PID",
    hydraulics_title: "Circuitos Secundarios y Mezcladoras",
    hyd_pump_speed: "Velocidad",
    hyd_delta_t: "ΔT",
    hyd_mixer_target: "Objetivo",
    hyd_mixer_supply: "Impulsión",
    hyd_mixer_valve: "Válvula",
    hyd_overrun: "Post-circ.",
    hyd_reset_safety: "Reset Seguridad",
    hyd_state_ok: "OK",
    hyd_state_fault: "Fallo Seguridad"
  }
};

function getTranslation(hass, key) {
  const rawLang = (hass && (hass.language || (hass.locale && hass.locale.language))) || 'en';
  const lang = String(rawLang).split('-')[0].toLowerCase();
  const translations = TRANSLATIONS[lang] || TRANSLATIONS['en'];
  return translations[key] || TRANSLATIONS['en'][key] || key;
}

function getTempUnit(hass) { return (hass && hass.config && hass.config.unit_system && hass.config.unit_system.temperature) || '°C'; }
function isFahrenheit(hass) { return getTempUnit(hass) === '°F'; }
function celsiusToDisplay(val, hass) {
  if (typeof val !== 'number' || isNaN(val)) return val;
  return isFahrenheit(hass) ? (val * 9 / 5 + 32) : val;
}
function celsiusDeltaToDisplay(val, hass) {
  if (typeof val !== 'number' || isNaN(val)) return val;
  return isFahrenheit(hass) ? (val * 1.8) : val;
}
function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}
function cleanZoneTitle(rawTitle, stateObj) {
  const attrs = stateObj && stateObj.attributes ? stateObj.attributes : null;
  const explicitName = attrs && typeof attrs.zone_name === 'string' ? attrs.zone_name.trim() : '';
  if (!rawTitle && explicitName) return explicitName;
  let t = String(rawTitle || explicitName || '').trim();
  if (!t) return '';
  t = t
    .replace(/^Virtual Thermostats VT /i, '')
    .replace(/^Heating Zones(?: Zone)? /i, '')
    .replace(/\s+(?:Energy Class|Classe Energetica)$/i, '')
    .trim();
  const dupMatch = t.match(/^(?:Zona|Zone)\s+(.+?)\s+(?:Zona|Zone)\s+(.+)$/i);
  if (dupMatch && dupMatch[1].trim().toLowerCase() === dupMatch[2].trim().toLowerCase()) {
    return dupMatch[1].trim();
  }
  if (explicitName) {
    const lower = t.toLowerCase();
    const expLower = explicitName.toLowerCase();
    if (
      lower === expLower ||
      lower === `zona ${expLower}` ||
      lower === `zone ${expLower}`
    ) {
      return explicitName;
    }
  }
  return t.replace(/^(?:Zona|Zone)\s+/i, '').trim() || t;
}
// Helper function to match entity_id to zone slug accurately without false positives
function isZoneEntityMatch(id, slug) {
  if (!id || !slug) return false;
  const objId = (id.includes('.') ? id.split('.')[1] : id).toLowerCase();
  const cleanSlug = String(slug).toLowerCase().replace(/^(multizone_thermostat_|zona_|zone_)/, '');

  let stripped = objId.replace(/^(multizone_thermostat_|zona_|zone_)/, '');
  if (stripped === cleanSlug) return true;

  const suffixes = [
    '_energy_class', '_classe_energetica',
    '_thermal_retention', '_tempo_ritenzione_termica', '_tempo_di_ritenzione_termica',
    '_radiator_sizing', '_dimensionamento_radiatore',
    '_anomaly', '_anomalia',
    '_passive_heat', '_apporto_passivo',
    '_battery', '_batteria',
    '_heating_rate', '_velocita_riscaldamento',
    '_cooling_rate', '_velocita_raffrescamento',
    '_thermal_loss', '_dispersione_termica',
    '_thermal_inertia', '_inerzia_termica',
    '_duty_cycle', '_ciclo_di_lavoro',
    '_demand', '_fabbisogno',
    '_autotune',
    '_window_open', '_finestra_aperta',
    '_split_boost', '_boost_split',
    '_physical_sync',
    '_zone_mode', '_modalita_zona', '_modalita', '_mode', '_preset',
    '_status', '_stato'
  ];

  for (const sfx of suffixes) {
    if (stripped.endsWith(sfx)) {
      if (stripped.slice(0, -sfx.length) === cleanSlug) return true;
    }
  }

  // Legacy patterns where entity ends with _<cleanSlug> or _zona_<cleanSlug>
  // e.g. ciclo_di_lavoro_zona_salotto or modalita_zona_salotto
  if (objId.endsWith('_' + cleanSlug) || objId.endsWith('_zona_' + cleanSlug) || objId.endsWith('_zone_' + cleanSlug)) {
    return true;
  }

  return false;
}

// Helper function to check whether an auxiliary switch/select should never be treated as zone mode
function _isAuxiliaryZoneEntity(entityId, stateObj) {
  if (!entityId) return false;
  if (entityId.includes("pid_") || entityId.includes("split_")) return true;
  const mType = stateObj && stateObj.attributes && stateObj.attributes.multizone_type;
  return mType === "pid_manual_unlock" || mType === "pid_parameter" || mType === "master";
}

// Helper function to auto-discover the bypass switch / zone_mode select for a climate entity
function autoDiscoverSwitch(hass, climateId) {
  if (!hass || !hass.states || !climateId) return "";
  // Prefer select.* zone_mode entities before legacy switch.* entities
  let legacySwitchFallback = "";
  for (const entityId of Object.keys(hass.states)) {
    const stateObj = hass.states[entityId];
    if (_isAuxiliaryZoneEntity(entityId, stateObj)) continue;
    if ((entityId.startsWith("select.") || entityId.startsWith("switch.")) &&
        stateObj && stateObj.attributes &&
        stateObj.attributes.climate_entity === climateId) {
      if (entityId.startsWith("select.")) return entityId;
      if (!legacySwitchFallback) legacySwitchFallback = entityId;
    }
  }
  if (legacySwitchFallback) return legacySwitchFallback;

  // Fallback: check if the entityId contains the climate device name AND is a zone_mode entity
  const rawName = climateId.split('.')[1] || "";
  const slug = rawName.replace(/^multizone_thermostat_/, "");
  const cleanSlug = slug.replace(/^zona_/, "");
  const isSlugMatch = (id) => isZoneEntityMatch(id, cleanSlug);

  let legacySlugSwitchFallback = "";
  for (const entityId of Object.keys(hass.states)) {
    const stateObj = hass.states[entityId];
    if (_isAuxiliaryZoneEntity(entityId, stateObj)) continue;
    if (!isSlugMatch(entityId)) continue;
    if (entityId.startsWith("select.") &&
        (entityId.includes("mode") || entityId.includes("zone") || entityId.includes("modalita"))) {
      return entityId;
    }
    if (entityId.startsWith("switch.") &&
        (entityId.includes("mode") || entityId.includes("modalita") || entityId.includes("bypass")) &&
        !legacySlugSwitchFallback) {
      legacySlugSwitchFallback = entityId;
    }
  }
  if (legacySlugSwitchFallback) return legacySlugSwitchFallback;

  return "";
}

// Helper function to auto-discover the master switch entity
function findMasterEntity(hass) {
  if (!hass || !hass.states) return null;
  
  // Search for switch with multizone_type: master attribute
  const found = Object.keys(hass.states).find(key => {
    const state = hass.states[key];
    return state && state.attributes && state.attributes.multizone_type === "master";
  });
  if (found) return found;

  // Fallback to name search
  return Object.keys(hass.states).find(key => {
    return key.startsWith('switch.') && (key.includes('heating_master') || key.includes('master_control'));
  }) || null;
}

// Helper function to auto-discover the boiler switch/sensor entity
function findBoilerEntity(hass) {
  if (!hass || !hass.states) return null;

  // 1. Check master switch attribute boiler_switch
  const masterId = findMasterEntity(hass);
  if (masterId && hass.states[masterId] && hass.states[masterId].attributes) {
    const bSwitch = hass.states[masterId].attributes.boiler_switch;
    if (bSwitch && hass.states[bSwitch]) return bSwitch;
  }

  // 2. Check climate entity attributes for boiler_entity_id
  for (const key of Object.keys(hass.states)) {
    if (key.startsWith('climate.')) {
      const attrs = hass.states[key].attributes || {};
      if (attrs.boiler_entity_id && hass.states[attrs.boiler_entity_id]) {
        return attrs.boiler_entity_id;
      }
    }
  }

  // 3. Fallback name search
  return Object.keys(hass.states).find(key => {
    return key.startsWith('switch.') && (key.includes('boiler') || key.includes('caldaia'));
  }) || null;
}

// Helper function to auto-discover the preset select entity
function findPresetEntity(hass) {
  if (!hass || !hass.states) return null;
  
  // Robust method: find the select entity that has our specific global presets
  const found = Object.keys(hass.states).find(key => {
    if (!key.startsWith('select.')) return false;
    const state = hass.states[key];
    if (state && state.attributes && state.attributes.options) {
      const opts = state.attributes.options;
      if (opts.includes('manual') && opts.includes('comfort') && opts.includes('sleep')) {
        return true;
      }
    }
    return false;
  });
  if (found) return found;

  // Fallback
  return Object.keys(hass.states).find(key => {
    return key.startsWith('select.') && key.includes('global_preset');
  }) || null;
}


// Helper function to auto-discover Heat Source Priority entity (select)
function findHeatSourcePriorityEntity(hass) {
  if (!hass || !hass.states) return null;
  const found = Object.keys(hass.states).find(key => {
    return key.startsWith('select.') && key.includes('heat_source_priority');
  });
  if (found) return found;

  return Object.keys(hass.states).find(key => {
    if (!key.startsWith('select.')) return false;
    const st = hass.states[key];
    if (st && st.attributes && Array.isArray(st.attributes.options)) {
      const opts = st.attributes.options;
      return opts.includes('auto') && opts.includes('combined') && (opts.includes('gas_only') || opts.includes('electric_only'));
    }
    return false;
  }) || null;
}

// Helper function to auto-discover Master Operation Mode entity (select)
function findMasterOperationModeEntity(hass) {
  if (!hass || !hass.states) return null;
  // 1. Exact match on select name
  const found = Object.keys(hass.states).find(key => {
    return key.startsWith('select.') && (
      key.includes('master_operation_mode') ||
      key.includes('master_hvac_mode') ||
      key.includes('modalita_operativa_master')
    );
  });
  if (found) return found;

  // 2. Select with options ['heat', 'cool']
  return Object.keys(hass.states).find(key => {
    if (!key.startsWith('select.')) return false;
    const st = hass.states[key];
    if (st && st.attributes && Array.isArray(st.attributes.options)) {
      const opts = st.attributes.options;
      return opts.includes('heat') && opts.includes('cool') && opts.length === 2;
    }
    return false;
  }) || null;
}

// Helper function to get current master HVAC mode ('heat' or 'cool')
function getMasterHVACMode(hass) {
  if (!hass || !hass.states) return 'heat';
  const opSelect = findMasterOperationModeEntity(hass);
  if (opSelect && hass.states[opSelect]) {
    const s = hass.states[opSelect].state;
    if (s === 'heat' || s === 'cool') return s;
  }
  const masterSwitch = findMasterEntity(hass);
  if (masterSwitch && hass.states[masterSwitch]) {
    const attrs = hass.states[masterSwitch].attributes || {};
    if (attrs.master_hvac_mode) return attrs.master_hvac_mode;
  }
  return 'heat';
}

/* ==================== BUTTON CARD CLASS ==================== */
class MultizoneThermostatButtonCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._rendered = false;
  }

  set hass(hass) {
    this._hass = hass;
    this.updateCard();
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Specificare un termostato (climate entity)");
    }
    this._config = config;
  }

  getCardSize() {
    return 3;
  }

  static getConfigElement() {
    return document.createElement("multizone-thermostat-card-editor");
  }

  static getStubConfig() {
    return {
      entity: "",
      switch: "",
      title: ""
    };
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;
    if (!this._hass || !this._config) return;

    const climateEntity = this._config.entity;
    let switchEntity = this._config.switch;

    // Auto-migrate legacy zone_enable switch configs
    if (switchEntity && switchEntity.endsWith('_zone_enable')) {
      switchEntity = null;
    }

    if (!switchEntity || !this._hass.states[switchEntity]) {
      const discovered = autoDiscoverSwitch(this._hass, climateEntity);
      if (discovered) switchEntity = discovered;
      // Only update config if we discovered something new so we don't keep searching
      if (discovered && this._config.switch !== discovered) {
        this._config = {...this._config, switch: discovered};
      }
    }

    const climateState = this._hass.states[climateEntity];
    const switchState = switchEntity ? this._hass.states[switchEntity] : null;

    if (!climateState) {
      this.renderError(getTranslation(this._hass, 'custom_error') + `: ${climateEntity} not found.`);
      return;
    }

    const currentTemp = climateState.attributes.current_temperature;
    const targetTemp = climateState.attributes.temperature;
    const hvacMode = climateState.state;
    const hvacAction = climateState.attributes.hvac_action;
    const canCool = (climateState.attributes.can_cool !== false);
    const masterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    const isSummer = (masterMode === 'cool');
    let title;
    if (this._config.title) {
      title = String(this._config.title)
        .replace(/^Virtual Thermostats VT /i, '')
        .replace(/^Heating Zones(?: Zone)? /i, '');
      const dupMatch = title.match(/^(?:Zona|Zone)\s+(.+?)\s+(?:Zona|Zone)\s+(.+)$/i);
      if (dupMatch && dupMatch[1].trim().toLowerCase() === dupMatch[2].trim().toLowerCase()) {
        title = dupMatch[1].trim();
      }
    } else {
      title = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || getTranslation(this._hass, 'thermostat'), climateState);
    }

    // Conditional visibility in summer mode if room cannot cool
    if (isSummer && !canCool) {
      if (this._config.minimize_if_cannot_cool) {
        this.style.display = '';
        this.renderMinimized(title, currentTemp);
        return;
      }
      if (this._config.hide_if_cannot_cool !== false) {
        this.style.display = 'none';
        return;
      }
    }
    this.style.display = '';

    if (!this._rendered) {
      this.renderStructure();
    }
    
    // Use temporary switch state if toggled locally to avoid flickering
    const actualSwitchState = this._tempSwitchState !== undefined 
      ? this._tempSwitchState 
      : (switchState ? switchState.state : "primary");

    // Update title
    this.shadowRoot.querySelector('.title').textContent = title;

    // Update segmented buttons state
    const segContainer = this.shadowRoot.querySelector('#zone-modes-container');
    const segPrimary = this.shadowRoot.querySelector('#seg-primary');
    const segSecondary = this.shadowRoot.querySelector('#seg-secondary');
    const segBypass = this.shadowRoot.querySelector('#seg-bypass');
    
    if (switchEntity) {
      if (segContainer) segContainer.style.display = 'flex';
      if (segPrimary) segPrimary.classList.toggle('active', actualSwitchState === "primary" || actualSwitchState === "on");
      if (segSecondary) segSecondary.classList.toggle('active', actualSwitchState === "secondary");
      if (segBypass) segBypass.classList.toggle('active', actualSwitchState === "bypass" || actualSwitchState === "off");
    } else {
      if (segContainer) segContainer.style.display = 'none';
    }

    // Apply active/disabled styling
    const controlsArea = this.shadowRoot.querySelector('.thermostat-body');
    const wrapper = this.shadowRoot.querySelector('#wrapper');
    const disabledOverlay = this.shadowRoot.querySelector('.disabled-msg');
    const disabledMsgBox = this.shadowRoot.querySelector('.disabled-msg-box');
    if (disabledMsgBox) {
      disabledMsgBox.innerHTML = `<ha-icon icon="mdi:alert-circle-outline" style="margin-right: 6px;"></ha-icon>${getTranslation(this._hass, 'bypass_msg')}`;
    }
    // Update HVAC mode buttons
    const btnHeat = this.shadowRoot.querySelector('#btn-hvac-heat');
    const btnCool = this.shadowRoot.querySelector('#btn-hvac-cool');
    const btnOff = this.shadowRoot.querySelector('#btn-hvac-off');
    if (btnHeat) btnHeat.className = (hvacMode === 'heat') ? 'hvac-mode-btn active heat' : 'hvac-mode-btn';
    if (btnCool) {
      if (!canCool) {
        btnCool.style.display = 'none';
      } else {
        btnCool.style.display = '';
        btnCool.className = (hvacMode === 'cool') ? 'hvac-mode-btn active cool' : 'hvac-mode-btn';
      }
    }
    if (btnOff) btnOff.className = (hvacMode === 'off') ? 'hvac-mode-btn active off' : 'hvac-mode-btn';

    const isCooling = (hvacAction === 'cooling' || hvacMode === 'cool');
    const isHeating = (hvacAction === 'heating');

    if (actualSwitchState !== "bypass" && actualSwitchState !== "off") {
      controlsArea.classList.remove('disabled');
      wrapper.classList.remove('disabled');
      if (disabledOverlay) disabledOverlay.style.display = 'none';
      controlsArea.classList.remove('heating', 'cooling');
      if (isCooling) {
        controlsArea.classList.add('cooling');
      } else if (isHeating) {
        controlsArea.classList.add('heating');
      }
    } else {
      controlsArea.classList.add('disabled');
      wrapper.classList.add('disabled');
      if (disabledOverlay) disabledOverlay.style.display = 'block';
    }

    // Update temperatures
    const tempCurrentEl = this.shadowRoot.querySelector('.temp-current');
    if (tempCurrentEl) {
      const curStr = (currentTemp !== undefined && currentTemp !== null) ? `${currentTemp}${getTempUnit(this._hass)}` : '--' + getTempUnit(this._hass);
      tempCurrentEl.innerHTML = `<span class="temp-current-val">${escapeHtml(String(curStr))}</span>`;
    }
    const step = this.getStep(climateState);
    const decimals = step.toString().includes('.') ? (step.toString().split('.')[1] || '').length : 0;
    let targetDisplay = '--';
    if (targetTemp !== undefined && targetTemp !== null) {
      const num = parseFloat(targetTemp);
      targetDisplay = !isNaN(num) ? (decimals > 0 && !Number.isInteger(num) ? num.toFixed(decimals) : num) : targetTemp;
    }
    this.shadowRoot.querySelector('.temp-target-val').textContent = `${targetDisplay}${getTempUnit(this._hass)}`;
    
    const tempTargetEl = this.shadowRoot.querySelector('.temp-target');
    if (tempTargetEl) {
      tempTargetEl.classList.remove('heating', 'cooling');
      if (isCooling) {
        tempTargetEl.classList.add('cooling');
      } else if (isHeating) {
        tempTargetEl.classList.add('heating');
      }
    }

    const badge = this.shadowRoot.querySelector('.status-badge');
    badge.className = 'status-badge';
    if (actualSwitchState === "bypass" || actualSwitchState === "off") {
      badge.innerHTML = "";
    } else if (isCooling) {
      badge.style.color = '#38bdf8';
      badge.innerHTML = `<ha-icon icon="mdi:snowflake" style="margin-right: 4px; --mdc-icon-size: 16px;"></ha-icon>${getTranslation(this._hass, 'cooling_active') || 'In Raffrescamento'}`;
    } else if (actualSwitchState === "secondary") {
      badge.style.color = '#607d8b';
      badge.innerHTML = `<ha-icon icon="mdi:link-variant" style="margin-right: 4px; --mdc-icon-size: 16px;"></ha-icon>${getTranslation(this._hass, 'secondary')}`;
    } else {
      badge.style.color = 'var(--primary-color, #03a9f4)';
      badge.innerHTML = `<ha-icon icon="mdi:star-circle-outline" style="margin-right: 4px; --mdc-icon-size: 16px;"></ha-icon>${getTranslation(this._hass, 'primary')}`;
    }

    const sourceBadge = this.shadowRoot.querySelector('.heat-source-badge');
    if (sourceBadge) {
      let heatSource = climateState.attributes.active_heating_source;
      const isHeatingActive = (hvacAction === 'heating' || Boolean(climateState.attributes.split_active));
      if (!heatSource && isHeatingActive) {
        const splitActive = Boolean(climateState.attributes.split_active);
        const hydronicSuppressed = Boolean(climateState.attributes.split_hydronic_suppressed);
        if (splitActive && !hydronicSuppressed) {
          heatSource = "dual";
        } else if (splitActive) {
          heatSource = "electric";
        } else if (hvacAction === 'heating') {
          heatSource = "gas";
        } else {
          heatSource = "none";
        }
      }

      if (isHeatingActive && actualSwitchState !== "bypass" && actualSwitchState !== "off" && heatSource && heatSource !== "none") {
        sourceBadge.style.display = "inline-flex";
        sourceBadge.className = "heat-source-badge";
        if (heatSource === "electric") {
          sourceBadge.classList.add("badge-source-electric");
          sourceBadge.innerHTML = `<ha-icon icon="mdi:lightning-bolt" style="--mdc-icon-size: 14px; color: #38bdf8;"></ha-icon><span>${getTranslation(this._hass, 'heat_source_electric')}</span>`;
        } else if (heatSource === "dual") {
          sourceBadge.classList.add("badge-source-dual");
          sourceBadge.innerHTML = `<ha-icon icon="mdi:fire" style="--mdc-icon-size: 14px; color: #fb923c;"></ha-icon><ha-icon icon="mdi:lightning-bolt" style="--mdc-icon-size: 14px; color: #38bdf8;"></ha-icon><span>${getTranslation(this._hass, 'heat_source_dual')}</span>`;
        } else {
          sourceBadge.classList.add("badge-source-gas");
          sourceBadge.innerHTML = `<ha-icon icon="mdi:fire" style="--mdc-icon-size: 14px; color: #fb923c;"></ha-icon><span>${getTranslation(this._hass, 'heat_source_gas')}</span>`;
        }
      } else {
        sourceBadge.style.display = "none";
      }
    }
  }


  renderStructure() {
    this.shadowRoot.innerHTML = '';
    const card = document.createElement('ha-card');
    const style = document.createElement('style');

    style.textContent = `
      ha-card {
        display: block;
        padding: 16px;
        position: relative;
        overflow: hidden;
        border-radius: var(--ha-card-border-radius, 20px);
        border: 1px solid var(--ha-card-border-color, rgba(255, 255, 255, 0.08));
        box-shadow: var(--ha-card-box-shadow, 0 4px 12px rgba(0, 0, 0, 0.15));
      }
      .wrapper {
        position: relative;
        display: block;
      }
      .header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 12px;
      }
      .title {
        font-size: 18px;
        font-weight: 500;
        color: var(--primary-text-color);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        max-width: 70%;
      }
      .switch-container {
        display: flex;
        align-items: center;
        z-index: 10;
      }
      .switch-container label {
        margin-right: 8px;
        font-size: 12px;
        color: var(--secondary-text-color);
      }
      /* Segmented Control Styles */
      .segmented-control {
        display: flex;
        align-items: center;
        background-color: var(--secondary-background-color, #e0e0e0);
        border-radius: 8px;
        padding: 2px;
        position: relative;
      }
      .seg-btn {
        background: transparent;
        border: none;
        color: var(--secondary-text-color);
        padding: 6px 12px;
        cursor: pointer;
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.3s, color 0.3s;
      }
      .seg-btn.active {
        background-color: var(--primary-color, #03a9f4);
        color: white;
        box-shadow: 0 1px 3px rgba(0,0,0,0.2);
      }
      .seg-btn ha-icon {
        --mdc-icon-size: 18px;
      }

      .thermostat-body {
        transition: opacity 0.3s ease;
        border-radius: var(--ha-card-border-radius, 12px);
        position: relative;
      }
      .thermostat-body.disabled {
        opacity: 0.25;
        pointer-events: none;
      }

      .disabled-msg {
        display: none;
        position: absolute;
        top: 40px; left: 0; right: 0; bottom: 0;
        background: rgba(0,0,0,0.15);
        z-index: 10;
        border-radius: 0 0 var(--ha-card-border-radius, 12px) var(--ha-card-border-radius, 12px);
        backdrop-filter: blur(2px);
      }
      .disabled-msg-box {
        position: absolute;
        top: 50%; left: 50%;
        transform: translate(-50%, -50%);
        background: var(--card-background-color);
        padding: 8px 16px;
        border-radius: 20px;
        font-weight: 500;
        color: var(--secondary-text-color);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        white-space: nowrap;
      }

      .controls-container {
        display: flex;
        justify-content: space-around;
        align-items: center;
        margin: 16px 0;
      }
      .btn-temp {
        width: 50px;
        height: 50px;
        border-radius: 50%;
        border: 1px solid var(--divider-color);
        background-color: var(--secondary-background-color);
        color: var(--primary-text-color);
        font-size: 24px;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background-color 0.2s, transform 0.1s;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
      }
      .btn-temp:hover {
        background-color: var(--divider-color);
      }
      .btn-temp:active {
        transform: scale(0.95);
      }

      .temp-display {
        display: flex;
        flex-direction: column;
        align-items: center;
        position: relative;
        z-index: 0;
      }
      .thermostat-body.heating .temp-display::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 440px;
        height: 440px;
        border-radius: 50%;
        background: radial-gradient(closest-side, rgba(255, 111, 0, 0.35) 0%, rgba(255, 111, 0, 0.15) 30%, rgba(255, 111, 0, 0.02) 75%, transparent 100%);
        z-index: -1;
        pointer-events: none;
        animation: pulse-halo 2s infinite alternate;
      }
      @keyframes pulse-halo {
        0% { opacity: 0.8; transform: translate(-50%, -50%) scale(0.95); }
        100% { opacity: 1; transform: translate(-50%, -50%) scale(1.05); }
      }
      .temp-target-val {
        font-size: 42px;
        font-weight: 300;
        color: var(--primary-text-color);
        line-height: 1.1;
        transition: text-shadow 0.3s, color 0.3s;
      }
      .temp-target.heating .temp-target-val {
        color: rgb(255, 152, 0);
        text-shadow: 0 0 10px rgba(255, 152, 0, 0.5), 0 0 20px rgba(255, 152, 0, 0.3);
        animation: pulse-glow 1.5s infinite alternate;
      }
      @keyframes pulse-glow {
        0% { text-shadow: 0 0 10px rgba(255, 152, 0, 0.5), 0 0 20px rgba(255, 152, 0, 0.3); }
        100% { text-shadow: 0 0 15px rgba(255, 111, 0, 0.9), 0 0 30px rgba(255, 111, 0, 0.6); }
      }
      .thermostat-body.cooling .temp-display::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 440px;
        height: 440px;
        border-radius: 50%;
        background: radial-gradient(closest-side, rgba(56, 189, 248, 0.35) 0%, rgba(56, 189, 248, 0.15) 30%, rgba(56, 189, 248, 0.02) 75%, transparent 100%);
        z-index: -1;
        pointer-events: none;
        animation: pulse-halo-cool 2s infinite alternate;
      }
      @keyframes pulse-halo-cool {
        0% { opacity: 0.8; transform: translate(-50%, -50%) scale(0.95); }
        100% { opacity: 1; transform: translate(-50%, -50%) scale(1.05); }
      }
      .temp-target.cooling .temp-target-val {
        color: #38bdf8;
        text-shadow: 0 0 10px rgba(56, 189, 248, 0.5), 0 0 20px rgba(56, 189, 248, 0.3);
        animation: pulse-glow-cool 1.5s infinite alternate;
      }
      @keyframes pulse-glow-cool {
        0% { text-shadow: 0 0 10px rgba(56, 189, 248, 0.5), 0 0 20px rgba(56, 189, 248, 0.3); }
        100% { text-shadow: 0 0 15px rgba(14, 165, 233, 0.9), 0 0 30px rgba(14, 165, 233, 0.6); }
      }
      .header-controls {
        display: flex;
        align-items: center;
        gap: 6px;
      }
      .hvac-mode-bar {
        display: flex;
        align-items: center;
        background: var(--secondary-background-color, rgba(255, 255, 255, 0.05));
        border-radius: 8px;
        padding: 2px;
        gap: 2px;
      }
      .hvac-mode-btn {
        background: transparent;
        border: none;
        color: var(--secondary-text-color, #94a3b8);
        padding: 4px 7px;
        cursor: pointer;
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: background 0.2s, color 0.2s;
      }
      .hvac-mode-btn:hover { color: var(--primary-text-color, #ffffff); background: rgba(255, 255, 255, 0.08); }
      .hvac-mode-btn.active.heat { background-color: rgba(249, 115, 22, 0.25); color: #fb923c; }
      .hvac-mode-btn.active.cool { background-color: rgba(56, 189, 248, 0.25); color: #38bdf8; }
      .hvac-mode-btn.active.off { background-color: rgba(255, 255, 255, 0.15); color: #ffffff; }
      .hvac-mode-btn ha-icon { --mdc-icon-size: 16px; }
      .temp-current {
        font-size: 14px;
        color: var(--secondary-text-color);
        margin-top: 4px;
      }

      .status-bar {
        display: flex;
        justify-content: center;
        align-items: center;
        gap: 8px;
        margin-bottom: 16px;
      }
      .status-badge {
        display: inline-flex;
        align-items: center;
        font-size: 14px;
        font-weight: 400;
        color: var(--secondary-text-color);
      }
      .heat-source-badge {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-size: 11px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 9999px;
        text-transform: uppercase;
        letter-spacing: 0.3px;
      }
      .badge-source-gas {
        background: rgba(249, 115, 22, 0.15);
        color: #fb923c;
        border: 1px solid rgba(249, 115, 22, 0.35);
      }
      .badge-source-electric {
        background: rgba(56, 189, 248, 0.15);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.35);
      }
      .badge-source-dual {
        background: linear-gradient(135deg, rgba(249, 115, 22, 0.2), rgba(56, 189, 248, 0.2));
        color: #fcd34d;
        border: 1px solid rgba(251, 191, 36, 0.4);
      }
      .status-badge.heating { color: rgb(255, 111, 0); }
      .status-badge.idle { color: rgb(0, 150, 136); }
      .status-badge.disabled { color: rgb(244, 67, 54); }

      .glow-flame {
        animation: pulse-flame 1.5s infinite alternate;
      }
      @keyframes pulse-flame {
        0% { transform: scale(1); filter: drop-shadow(0 0 1px rgba(255,111,0,0.5)); }
        100% { transform: scale(1.1); filter: drop-shadow(0 0 5px rgba(255,111,0,0.8)); }
      }

    `;

    card.innerHTML = `
      <div class="wrapper" id="wrapper">
        <div class="header">
          <div class="title">Termostato</div>
          <div class="header-controls">
            <div class="segmented-control" id="zone-modes-container">
              <button class="seg-btn primary" id="seg-primary"><ha-icon icon="mdi:star-circle-outline"></ha-icon></button>
              <button class="seg-btn secondary" id="seg-secondary"><ha-icon icon="mdi:link-variant"></ha-icon></button>
              <button class="seg-btn bypass" id="seg-bypass"><ha-icon icon="mdi:cancel"></ha-icon></button>
            </div>
          </div>
        </div>

        <div class="disabled-msg">
          <div class="disabled-msg-box">
            <ha-icon icon="mdi:alert-circle-outline" style="margin-right: 6px;"></ha-icon>Zona Esclusa / Bypassata
          </div>
        </div>

        <div class="thermostat-body">
          <div class="controls-container">
            <button class="btn-temp" id="temp-down">-</button>
            <div class="temp-display">
              <div class="temp-target">
                <span class="temp-target-val">--°C</span>
              </div>
              <div class="temp-current"><span class="temp-current-val">--°C</span></div>
            </div>
            <button class="btn-temp" id="temp-up">+</button>
          </div>

          <div class="status-bar">
            <div class="status-badge"></div>
            <div class="heat-source-badge" style="display: none;"></div>
          </div>

          <div class="bottom-hvac-row" style="display: flex; justify-content: center; margin-top: 6px;">
            <div class="hvac-mode-bar" id="hvac-mode-bar">
              <button type="button" class="hvac-mode-btn" id="btn-hvac-heat" title="Caldo"><ha-icon icon="mdi:fire"></ha-icon></button>
              <button type="button" class="hvac-mode-btn" id="btn-hvac-cool" title="Freddo"><ha-icon icon="mdi:snowflake"></ha-icon></button>
              <button type="button" class="hvac-mode-btn" id="btn-hvac-off" title="Spento"><ha-icon icon="mdi:power"></ha-icon></button>
            </div>
          </div>
        </div>
      </div>
    `;

    // Hook events
    card.querySelector('#btn-hvac-heat').addEventListener('click', () => this.setHvacMode("heat"));
    card.querySelector('#btn-hvac-cool').addEventListener('click', () => this.setHvacMode("cool"));
    card.querySelector('#btn-hvac-off').addEventListener('click', () => this.setHvacMode("off"));
    card.querySelector('#seg-primary').addEventListener('click', () => this.setZoneMode("primary"));
    card.querySelector('#seg-secondary').addEventListener('click', () => this.setZoneMode("secondary"));
    card.querySelector('#seg-bypass').addEventListener('click', () => this.setZoneMode("bypass"));

    card.querySelector('#temp-down').addEventListener('click', () => this.changeTemp(-1));
    card.querySelector('#temp-up').addEventListener('click', () => this.changeTemp(1));



    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(card);
    this._rendered = true;
  }

  toggleLocalSplit() {
    if (!this._hass || !this._config) return;
    const climateEntity = this._config.entity;
    const climateState = this._hass.states[climateEntity];
    if (!climateState) return;
    const splitEntity = climateState.attributes.split_climate_entity;
    if (!splitEntity) return;

    const masterEntity = typeof findMasterEntity === 'function' ? findMasterEntity(this._hass) : null;
    const isMasterOn = Boolean(masterEntity && this._hass.states[masterEntity] && this._hass.states[masterEntity].state === 'on');
    if (isMasterOn) {
      // Guard: when master is active, individual manual split override is disabled
      return;
    }

    const masterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    const splitState = this._hass.states[splitEntity];
    const isSplitOn = (splitState && splitState.state !== 'off') || Boolean(climateState.attributes.split_active) || Boolean(climateState.attributes.split_manual_on);
    const targetHvac = isSplitOn ? 'off' : (masterMode === 'cool' ? 'cool' : 'heat');

    // Turn both the virtual thermostat zone and the split entity to target HVAC mode
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: climateEntity,
      hvac_mode: targetHvac
    });
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: splitEntity,
      hvac_mode: targetHvac
    });
  }

  setHvacMode(mode) {
    if (!this._hass) return;
    const climateEntity = this._config.entity;
    if (!climateEntity) return;
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: climateEntity,
      hvac_mode: mode
    });
  }

  renderMinimized(title, currentTemp) {
    const curStr = (currentTemp !== undefined && currentTemp !== null) ? `${currentTemp}${getTempUnit(this._hass)}` : '--' + getTempUnit(this._hass);
    this.shadowRoot.innerHTML = `
      <style>
        ha-card {
          padding: 12px 16px;
          border-radius: var(--ha-card-border-radius, 14px);
          background: rgba(30, 41, 59, 0.6);
          border: 1px dashed rgba(255, 255, 255, 0.12);
          display: flex;
          align-items: center;
          justify-content: space-between;
          color: #94a3b8;
          font-size: 12px;
          box-sizing: border-box;
        }
        .min-left { display: flex; align-items: center; gap: 8px; }
        .min-tag {
          font-size: 10px;
          text-transform: uppercase;
          background: rgba(148, 163, 184, 0.15);
          color: #94a3b8;
          padding: 2px 6px;
          border-radius: 4px;
          font-weight: 700;
        }
        .min-temp { font-size: 14px; font-weight: 700; color: #cbd5e1; }
      </style>
      <ha-card>
        <div class="min-left">
          <ha-icon icon="mdi:snowflake-off" style="--mdc-icon-size: 18px; color: #64748b;"></ha-icon>
          <span style="font-weight: 600;">${escapeHtml(title)}</span>
          <span class="min-tag">${escapeHtml(getTranslation(this._hass, 'winter_only') || 'Solo Inverno')}</span>
        </div>
        <div class="min-temp">${escapeHtml(String(curStr))}</div>
      </ha-card>
    `;
    this._rendered = false;
  }

  setZoneMode(mode) {
    const switchEntity = this._config.switch;
    if (!switchEntity) return;

    this._tempSwitchState = mode;
    this.updateCard(); // immediate local UI update
    
    // If it's a switch entity (legacy), map back to on/off
    if (switchEntity.startsWith("switch.")) {
      const enable = mode !== "bypass";
      this._hass.callService("switch", enable ? "turn_on" : "turn_off", {
        entity_id: switchEntity
      });
    } else {
      // It's a select entity
      this._hass.callService("select", "select_option", {
        entity_id: switchEntity,
        option: mode
      });
    }

    if (this._tempTimer) clearTimeout(this._tempTimer);
    this._tempTimer = setTimeout(() => {
      this._tempSwitchState = undefined;
      this.updateCard();
    }, 1000);
  }

  getStep(climateState) {
    if (this._config && (this._config.step !== undefined || this._config.target_temp_step !== undefined)) {
      const cfgStep = parseFloat(this._config.step ?? this._config.target_temp_step);
      if (!isNaN(cfgStep) && cfgStep > 0) return cfgStep;
    }
    const state = climateState || (this._hass && this._config && this._config.entity ? this._hass.states[this._config.entity] : null);
    if (state && state.attributes && state.attributes.target_temp_step !== undefined && state.attributes.target_temp_step !== null) {
      const attrStep = parseFloat(state.attributes.target_temp_step);
      if (!isNaN(attrStep) && attrStep > 0) return attrStep;
    }
    return getTempUnit(this._hass) === '°F' ? 1.0 : 0.5;
  }

  changeTemp(stepOrDirection) {
    const climateEntity = this._config.entity;
    const state = this._hass.states[climateEntity];
    if (!state) return;

    const currentTarget = state.attributes.temperature;
    if (currentTarget === undefined || currentTarget === null) return;

    const step = this.getStep(state);

    let delta = 0;
    if (typeof stepOrDirection === 'number') {
      if (stepOrDirection > 0) {
        delta = step;
      } else if (stepOrDirection < 0) {
        delta = -step;
      }
    } else {
      delta = step;
    }

    const stepStr = step.toString();
    const decimals = stepStr.includes('.') ? (stepStr.split('.')[1] || '').length : 0;
    const rawTarget = Math.round((currentTarget + delta) / step) * step;
    const newTarget = parseFloat(rawTarget.toFixed(decimals));

    const minTemp = state.attributes.min_temp !== undefined ? parseFloat(state.attributes.min_temp) : undefined;
    const maxTemp = state.attributes.max_temp !== undefined ? parseFloat(state.attributes.max_temp) : undefined;
    let clampedTarget = newTarget;
    if (minTemp !== undefined && !isNaN(minTemp)) clampedTarget = Math.max(clampedTarget, minTemp);
    if (maxTemp !== undefined && !isNaN(maxTemp)) clampedTarget = Math.min(clampedTarget, maxTemp);

    this._hass.callService("climate", "set_temperature", {
      entity_id: climateEntity,
      temperature: clampedTarget
    });
  }

  disconnectedCallback() {
    // HTMLElement has no disconnectedCallback, so do NOT call super
    if (this._tempTimer) {
        clearTimeout(this._tempTimer);
        this._tempTimer = null;
    }
  }

  renderError(msg) {
    this.shadowRoot.innerHTML = `
      <ha-card style="padding: 16px; color: red;">
        <h3>${this._hass ? getTranslation(this._hass, 'card_error_title') : 'Multizone Thermostat Card Error'}</h3>
        <p>${escapeHtml(msg)}</p>
      </ha-card>
    `;
    this._rendered = false;
  }
}


/* ==================== DIAL (NATIVE WRAPPER) CARD CLASS ==================== */
/* ==================== DIAL CARD (BESPOKE VECTOR ARC & DRAG SLIDER) ==================== */
/* ==================== DIAL CARD (BESPOKE VECTOR ARC & DRAG SLIDER) ==================== */
class MultizoneThermostatDialCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._rendered = false;
    this._isDragging = false;
    this._dragTargetTemp = undefined;
    this._minTemp = 10;
    this._maxTemp = 30;
    this._targetTemp = 20;
    this._currentTemp = 20;
    this._isHeating = false;
    this._isCooling = false;
    this._isStandby = false;
    this._isOff = false;
    this._switchEntity = null;
    this._switchTimeout = null;
  }

  formatTemperature(val) {
    if (typeof val !== 'number' || isNaN(val)) return '--';
    return val.toFixed(1).replace('.', ',');
  }

  updateTargetTempDisplay(val) {
    const formatted = this.formatTemperature(val);
    const parts = formatted.split(',');
    const intPart = parts[0] || '--';
    const decPart = parts.length > 1 ? ',' + parts[1] : '';
    const intEl = this.shadowRoot.querySelector('#target-temp-int');
    const decEl = this.shadowRoot.querySelector('#target-temp-dec');
    if (intEl) intEl.textContent = intPart;
    if (decEl) decEl.textContent = decPart;
    const legacyEl = this.shadowRoot.querySelector('#target-temp');
    if (legacyEl) legacyEl.textContent = formatted;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._rendered) {
      this.renderStructure();
    }
    this.updateCard();
  }

  connectedCallback() {
    this._styleListener = (e) => {
      const newStyle = e.detail?.style || 'luxury';
      this._effectiveStyle = newStyle;
      if (this._config) this._config.card_style = newStyle;
      this.renderStructure();
      this.updateCard();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
  }

  disconnectedCallback() {
    this._isDragging = false;
    if (this._onWindowPointerUp) {
      window.removeEventListener('pointerup', this._onWindowPointerUp);
      window.removeEventListener('pointercancel', this._onWindowPointerUp);
      this._onWindowPointerUp = null;
    }
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
    if (this._switchTimeout) {
      clearTimeout(this._switchTimeout);
      this._switchTimeout = null;
    }
  }

  getEffectiveStyle() {
    if (this._effectiveStyle) return this._effectiveStyle;
    const saved = localStorage.getItem('mz_card_style');
    if (saved) return saved;
    if (this._config && (this._config.card_style || this._config.style)) {
      return this._config.card_style || this._config.style;
    }
    return 'luxury';
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Specificare un termostato (climate entity)");
    }
    const prevStyle = this.getEffectiveStyle();
    this._config = Object.assign({}, config);
    const newStyle = this.getEffectiveStyle();

    if (!this._rendered || prevStyle !== newStyle) {
      this.renderStructure();
    }
    this.updateCard();
  }

  getStep() {
    if (this._config && (this._config.step !== undefined || this._config.target_temp_step !== undefined)) {
      const cfgStep = parseFloat(this._config.step ?? this._config.target_temp_step);
      if (!isNaN(cfgStep) && cfgStep > 0) return cfgStep;
    }
    const climateState = this._hass && this._config && this._config.entity ? this._hass.states[this._config.entity] : null;
    if (climateState && climateState.attributes && climateState.attributes.target_temp_step !== undefined && climateState.attributes.target_temp_step !== null) {
      const attrStep = parseFloat(climateState.attributes.target_temp_step);
      if (!isNaN(attrStep) && attrStep > 0) return attrStep;
    }
    return getTempUnit(this._hass) === '°F' ? 1.0 : 0.5;
  }

  getCardSize() {
    return 3;
  }

  static getConfigElement() {
    return document.createElement("multizone-thermostat-card-editor");
  }

  static getStubConfig() {
    return {
      entity: "",
      switch: "",
      title: "",
      card_style: "luxury"
    };
  }

  renderStructure() {
    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    const isClassic = (this.getEffectiveStyle() === "classic");
    this.renderUnifiedStructure(radius, isClassic);
    this._rendered = true;
  }

  renderClassicStructure(radius) {
    this.renderUnifiedStructure(radius, true);
  }

  renderLuxuryStructure(radius) {
    this.renderUnifiedStructure(radius, false);
  }

  renderUnifiedStructure(radius, isClassic) {
    const initStep = this.getStep();
    const initUnit = this._hass ? getTempUnit(this._hass) : '°C';
    const cardBgStyle = isClassic ? `
        ha-card {
          padding: 16px 16px 14px 16px;
          position: relative;
          overflow: hidden !important;
          border-radius: ${radius} !important;
          background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
          border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(255, 255, 255, 0.12))) !important;
          box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.2)) !important;
          backdrop-filter: none !important;
          -webkit-backdrop-filter: none !important;
          transition: all 0.3s ease;
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          box-sizing: border-box;
          user-select: none;
          touch-action: pan-y;
        }
        .dial-track {
          stroke: rgba(255, 255, 255, 0.12);
          stroke-width: 24;
          stroke-linecap: round;
          fill: none;
        }
        .step-btn {
          pointer-events: auto;
          width: 48px;
          height: 48px;
          border-radius: 50%;
          background: transparent;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.22));
          color: var(--primary-text-color, #ffffff);
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          transition: all 0.2s ease;
        }
        .step-btn:hover {
          background: rgba(255, 255, 255, 0.08);
          border-color: rgba(255, 255, 255, 0.35);
        }
        .segmented-control {
          display: flex;
          align-items: center;
          background: var(--card-background-color, #202b38);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.15));
          border-radius: 9999px;
          padding: 2px;
          gap: 2px;
          z-index: 21;
        }
        .split-pill-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          background: var(--card-background-color, #202b38);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.15));
          color: var(--secondary-text-color, #94a3b8);
          padding: 4px 12px;
          border-radius: 9999px;
          font-size: 11px;
          font-weight: 600;
          cursor: pointer;
          transition: all 0.2s ease;
          white-space: nowrap;
        }
    ` : `
        ha-card {
          padding: 16px 16px 14px 16px;
          position: relative;
          overflow: hidden !important;
          border-radius: ${radius} !important;
          background: linear-gradient(135deg, rgba(20, 27, 41, 0.88) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
          backdrop-filter: blur(20px) !important;
          -webkit-backdrop-filter: blur(20px) !important;
          border: 1px solid rgba(255, 255, 255, 0.08) !important;
          box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
          transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
          display: flex;
          flex-direction: column;
          justify-content: space-between;
          box-sizing: border-box;
          user-select: none;
          touch-action: pan-y;
        }
        ha-card:hover {
          border-color: rgba(255, 255, 255, 0.16) !important;
          transform: translateY(-2px);
          box-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
        }
        .heating-aura {
          background: radial-gradient(circle at 50% 120%, rgba(249, 115, 22, 0.22) 0%, rgba(239, 68, 68, 0.06) 45%, rgba(20, 27, 41, 0.92) 75%) !important;
        }
        .cooling-aura {
          background: radial-gradient(circle at 50% 120%, rgba(56, 189, 248, 0.22) 0%, rgba(14, 165, 233, 0.06) 45%, rgba(20, 27, 41, 0.92) 75%) !important;
        }
        .idle-aura {
          background: radial-gradient(circle at 50% 120%, rgba(255, 255, 255, 0.06) 0%, rgba(20, 27, 41, 0.92) 75%) !important;
        }
        .dial-track {
          stroke: rgba(255, 255, 255, 0.08);
          stroke-width: 24;
          stroke-linecap: round;
          fill: none;
        }
        .step-btn {
          pointer-events: auto;
          width: 48px;
          height: 48px;
          border-radius: 50%;
          background: rgba(255, 255, 255, 0.06);
          border: 1px solid rgba(255, 255, 255, 0.16);
          color: #ffffff;
          display: flex;
          align-items: center;
          justify-content: center;
          cursor: pointer;
          transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
        }
        .step-btn:hover {
          background: rgba(255, 255, 255, 0.14);
          border-color: rgba(255, 255, 255, 0.28);
          transform: scale(1.04);
        }
        .segmented-control {
          display: flex;
          align-items: center;
          background: rgba(15, 23, 42, 0.85);
          border: 1px solid rgba(255, 255, 255, 0.1);
          border-radius: 9999px;
          padding: 2px;
          gap: 2px;
          z-index: 21;
        }
        .split-pill-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          background: rgba(15, 23, 42, 0.85);
          border: 1px solid rgba(255, 255, 255, 0.12);
          color: #cbd5e1;
          padding: 4px 12px;
          border-radius: 9999px;
          font-size: 11px;
          font-weight: 700;
          cursor: pointer;
          transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
          white-space: nowrap;
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
        }
    `;

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          box-sizing: border-box;
        }
        ${cardBgStyle}
        .header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          min-height: 44px;
          margin-bottom: 4px;
          position: relative;
          z-index: 20;
        }
        .title-box {
          display: flex;
          flex-direction: column;
          align-items: flex-start;
          gap: 4px;
        }
        .title {
          font-size: 16px;
          font-weight: 700;
          color: var(--primary-text-color, #ffffff);
          line-height: 1.2;
        }
        .pills-row {
          display: flex;
          align-items: center;
          gap: 6px;
          flex-wrap: wrap;
        }
        .header-center {
          position: absolute;
          left: 50%;
          top: 4px;
          transform: translateX(-50%);
          display: flex;
          align-items: center;
          justify-content: center;
          pointer-events: auto;
          z-index: 22;
        }
        .split-pill-btn:hover {
          color: #ffffff;
          border-color: rgba(255, 255, 255, 0.25);
          background: rgba(255, 255, 255, 0.12);
        }
        .split-pill-btn.active.heat {
          background: linear-gradient(135deg, #f97316, #ea580c);
          border-color: #fb923c;
          color: #ffffff;
          box-shadow: 0 2px 10px rgba(249, 115, 22, 0.5);
        }
        .split-pill-btn.active.cool {
          background: linear-gradient(135deg, #38bdf8, #0284c7);
          border-color: #7dd3fc;
          color: #ffffff;
          box-shadow: 0 2px 10px rgba(56, 189, 248, 0.5);
        }
        .split-pill-btn ha-icon {
          --mdc-icon-size: 14px;
        }
        .luxury-pill {
          display: inline-flex;
          align-items: center;
          gap: 5px;
          padding: 2px 8px;
          border-radius: 9999px;
          font-size: 10px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.4px;
        }
        .pulse-dot {
          width: 5px;
          height: 5px;
          border-radius: 50%;
          background: currentColor;
          box-shadow: 0 0 6px currentColor;
        }
        .pill-cyan {
          background: rgba(56, 189, 248, 0.15);
          color: #38bdf8;
          border: 1px solid rgba(56, 189, 248, 0.3);
        }
        .pill-amber {
          background: rgba(251, 191, 36, 0.15);
          color: #fbbf24;
          border: 1px solid rgba(251, 191, 36, 0.3);
        }
        .pill-gray {
          background: rgba(148, 163, 184, 0.15);
          color: #94a3b8;
          border: 1px solid rgba(148, 163, 184, 0.3);
        }
        .pill-gas {
          background: rgba(249, 115, 22, 0.15);
          color: #fb923c;
          border: 1px solid rgba(249, 115, 22, 0.35);
        }
        .pill-electric {
          background: rgba(56, 189, 248, 0.15);
          color: #38bdf8;
          border: 1px solid rgba(56, 189, 248, 0.35);
        }
        .pill-dual {
          background: linear-gradient(135deg, rgba(249, 115, 22, 0.2), rgba(56, 189, 248, 0.2));
          color: #fcd34d;
          border: 1px solid rgba(251, 191, 36, 0.4);
        }
        .header-controls {
          display: flex;
          align-items: center;
          gap: 6px;
          z-index: 21;
        }
        .seg-btn {
          background: transparent;
          border: none;
          color: #94a3b8;
          padding: 4px 8px;
          cursor: pointer;
          border-radius: 9999px;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          transition: all 0.2s ease;
        }
        .seg-btn:hover { color: white; background: rgba(255, 255, 255, 0.08); }
        .seg-btn.active { background-color: #0284c7; color: white; box-shadow: 0 2px 6px rgba(0, 0, 0, 0.3); }
        .seg-btn ha-icon { --mdc-icon-size: 16px; }
        
        /* 1-to-1 HA Native Circular Slider & Info Geometry (320x320, r=145, stroke=24) */
        .gauge-container {
          position: relative;
          width: 100%;
          max-width: 280px;
          aspect-ratio: 1 / 1;
          margin: 2px auto 0 auto;
          display: flex;
          align-items: center;
          justify-content: center;
          user-select: none;
          touch-action: pan-y;
        }
        .dial-svg {
          width: 100%;
          height: 100%;
          display: block;
          touch-action: pan-y;
          overflow: visible;
          cursor: pointer;
        }
        .dial-meter {
          stroke-width: 24;
          stroke-linecap: round;
          fill: none;
          transition: stroke-dashoffset 0.12s ease, stroke 0.3s ease;
        }
        .dial-knob {
          fill: #ffffff;
          cursor: grab;
          filter: drop-shadow(0 1px 4px rgba(0, 0, 0, 0.5));
          transition: transform 0.1s ease;
        }
        /* Centered Info Block (Matches HA .info) */
        .gauge-center {
          position: absolute;
          top: 0;
          left: 0;
          right: 0;
          bottom: 0;
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          pointer-events: none;
          gap: 6px;
        }
        .dial-sub-text {
          font-size: 15px;
          font-weight: 500;
          line-height: 1.4;
          letter-spacing: 0.1px;
          text-transform: none;
          margin: 0;
          text-align: center;
        }
        .heating-text { color: #fb923c; }
        .cooling-text { color: #38bdf8; }
        .standby-text { color: var(--primary-text-color, #ffffff); }
        .off-text { color: var(--secondary-text-color, #94a3b8); }

        /* HA Native ha-big-number Layout (57px with stacked unit & decimal) */
        .target-temp-val {
          font-size: 57px;
          font-weight: 400;
          line-height: 1.12;
          letter-spacing: -0.25px;
          color: var(--primary-text-color, #ffffff);
          display: flex;
          margin: 0;
          direction: ltr;
        }
        .displayed-value {
          display: inline-flex;
          flex-direction: row;
          align-items: flex-end;
        }
        .addon {
          display: flex;
          flex-direction: column-reverse;
          padding: 4px 0;
          margin-left: 2px;
        }
        .decimal {
          font-size: 0.42em;
          line-height: 1.33;
          min-height: 1.33em;
        }
        .unit {
          font-size: 0.33em;
          line-height: 1.15;
        }
        .current-temp-badge {
          font-size: 15px;
          font-weight: 400;
          line-height: 1.4;
          color: var(--primary-text-color, #e2e8f0);
          background: transparent;
          border: none;
          padding: 0;
          margin: 0;
          display: flex;
          align-items: center;
          gap: 3px;
        }

        /* Bottom Arc Opening Step Buttons (Matches HA .buttons) */
        .step-buttons {
          position: absolute;
          bottom: 8px;
          left: 0;
          right: 0;
          margin: 0 auto;
          gap: 24px;
          display: flex;
          flex-direction: row;
          align-items: center;
          justify-content: center;
          pointer-events: none;
        }
        .step-btn ha-icon {
          --mdc-icon-size: 24px;
        }
        .step-btn:active {
          transform: scale(0.94);
          background: rgba(255, 255, 255, 0.2);
        }

        .disabled-overlay {
          position: absolute;
          inset: 0;
          z-index: 30;
          background: rgba(11, 15, 23, 0.85);
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
          display: none;
          align-items: center;
          justify-content: center;
          flex-direction: column;
          gap: 8px;
          color: #f87171;
          font-weight: 700;
          font-size: 13px;
        }
      </style>

      <ha-card id="zone-card">
        <div class="disabled-overlay" id="disabled-overlay">
          <ha-icon icon="mdi:close-circle-outline" style="--mdc-icon-size: 32px;"></ha-icon>
          <span>Zona Esclusa / Bypass</span>
          <button id="re-enable-btn" style="background: rgba(255,255,255,0.1); border: 1px solid rgba(255,255,255,0.2); color: white; padding: 4px 12px; border-radius: 8px; font-size: 11px; font-weight: 600; cursor: pointer; margin-top: 4px;">Riattiva</button>
        </div>

        <div class="header">
          <div class="title-box">
            <div class="title" id="zone-title">Termostato</div>
            <div class="pills-row">
              <div class="luxury-pill pill-cyan" id="mode-pill">
                <span class="pulse-dot"></span>
                <span id="mode-text">Prioritaria</span>
              </div>
              <div class="luxury-pill pill-gas" id="heat-source-pill" style="display: none;">
                <ha-icon id="heat-source-icon" icon="mdi:fire" style="--mdc-icon-size: 13px;"></ha-icon>
                <span id="heat-source-text">Gas</span>
              </div>
            </div>
          </div>

          <div class="header-center">
            <button class="split-pill-btn" id="btn-split-toggle" style="display: none;" title="Split Locale">
              <ha-icon id="split-toggle-icon" icon="mdi:fire"></ha-icon>
              <span id="split-toggle-text">Split</span>
            </button>
          </div>

          <div class="header-controls">
            <div class="segmented-control">
              <button class="seg-btn active" id="seg-primary" title="Prioritaria"><ha-icon icon="mdi:target"></ha-icon></button>
              <button class="seg-btn" id="seg-secondary" title="Secondaria"><ha-icon icon="mdi:link-variant"></ha-icon></button>
              <button class="seg-btn" id="seg-bypass" title="Bypass"><ha-icon icon="mdi:close-circle-outline"></ha-icon></button>
            </div>
          </div>
        </div>

        <!-- 1-to-1 HA Native Circular Slider Geometry (320x320, cx=160, cy=160, r=145, stroke=24) -->
        <div class="gauge-container" id="gauge-container">
          <svg class="dial-svg" id="dial-svg" viewBox="0 0 320 320">
            <defs>
              <filter id="heating-glow" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#f97316" flood-opacity="0.7"/>
              </filter>
              <filter id="cooling-glow" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="0" dy="0" stdDeviation="4" flood-color="#38bdf8" flood-opacity="0.7"/>
              </filter>
              <filter id="standby-glow" x="-20%" y="-20%" width="140%" height="140%">
                <feDropShadow dx="0" dy="0" stdDeviation="3" flood-color="#e2e8f0" flood-opacity="0.35"/>
              </filter>
            </defs>
            <!-- 270deg background track: cx=160, cy=160, r=145, stroke-width=24 -->
            <path class="dial-track" id="dial-track" d="M 57.47 262.53 A 145 145 0 1 1 262.53 262.53"></path>
            <!-- Active arc -->
            <path class="dial-meter" id="dial-meter" d="M 57.47 262.53 A 145 145 0 0 1 160 15"></path>
            <!-- Current temperature marker dot on track -->
            <circle id="curr-temp-dot" cx="160" cy="15" r="4" fill="#cbd5e1" opacity="0.85"></circle>
            <!-- Visible Knob inside 24px track -->
            <circle class="dial-knob" id="dial-knob" cx="160" cy="15" r="9" stroke="#ffffff" stroke-width="3"></circle>
            <!-- Transparent Enlarged Hit Area for Touch & Click -->
            <circle id="dial-knob-hit" cx="160" cy="15" r="28" fill="transparent" style="cursor: grab; touch-action: none;"></circle>
          </svg>

          <div class="gauge-center">
            <div class="dial-sub-text standby-text" id="dial-sub-text">Spento</div>
            <div class="target-temp-val">
              <span class="displayed-value">
                <span id="target-temp-int">20</span>
                <span class="addon">
                  <span class="decimal" id="target-temp-dec">,0</span>
                  <span class="unit">${initUnit}</span>
                </span>
              </span>
            </div>
            <div class="current-temp-badge">
              <ha-icon icon="mdi:thermometer" style="--mdc-icon-size: 16px; color: ${isClassic ? 'currentColor' : '#38bdf8'};"></ha-icon>
              <span id="current-temp">20,0 °C</span>
            </div>
          </div>

          <div class="step-buttons">
            <button class="step-btn" id="btn-temp-down" title="Diminuisci target (-${initStep}${initUnit})">
              <ha-icon icon="mdi:minus"></ha-icon>
            </button>
            <button class="step-btn" id="btn-temp-up" title="Aumenta target (+${initStep}${initUnit})">
              <ha-icon icon="mdi:plus"></ha-icon>
            </button>
          </div>
        </div>
      </ha-card>
    `;

    this.setupLuxuryEventListeners();
  }

  setupClassicEventListeners() {
    const segPrimary = this.shadowRoot.querySelector('#seg-primary');
    const segSecondary = this.shadowRoot.querySelector('#seg-secondary');
    const segBypass = this.shadowRoot.querySelector('#seg-bypass');
    const reEnableBtn = this.shadowRoot.querySelector('#re-enable-btn');

    if (segPrimary) segPrimary.addEventListener('click', (e) => { e.stopPropagation(); this.setZoneMode('primary'); });
    if (segSecondary) segSecondary.addEventListener('click', (e) => { e.stopPropagation(); this.setZoneMode('secondary'); });
    if (segBypass) segBypass.addEventListener('click', (e) => { e.stopPropagation(); this.setZoneMode('bypass'); });
    if (reEnableBtn) reEnableBtn.addEventListener('click', (e) => { e.stopPropagation(); this.setZoneMode('primary'); });

    const btnSplitToggle = this.shadowRoot.querySelector('#btn-split-toggle');
    if (btnSplitToggle) {
      btnSplitToggle.addEventListener('click', (e) => {
        e.stopPropagation();
        this.toggleLocalSplit();
      });
    }
    const btnSplitClassic = this.shadowRoot.querySelector('#btn-split-toggle-classic');
    if (btnSplitClassic) {
      btnSplitClassic.addEventListener('click', (e) => {
        e.stopPropagation();
        this.toggleLocalSplit();
      });
    }
  }

  setupLuxuryEventListeners() {
    this.setupClassicEventListeners();

    // Step buttons [-] and [+]
    const btnDown = this.shadowRoot.querySelector('#btn-temp-down');
    const btnUp = this.shadowRoot.querySelector('#btn-temp-up');
    if (btnDown) btnDown.addEventListener('click', (e) => { e.stopPropagation(); this.stepTemperature(-this.getStep()); });
    if (btnUp) btnUp.addEventListener('click', (e) => { e.stopPropagation(); this.stepTemperature(this.getStep()); });

    // Click/tap directly on SVG track
    const svgDial = this.shadowRoot.querySelector('#dial-svg');
    if (svgDial) {
      svgDial.addEventListener('click', (e) => {
        if (e.target && (e.target.id === 'btn-temp-down' || e.target.id === 'btn-temp-up')) return;
        this.setTempFromPointer(e);
      });
    }

    const knobHit = this.shadowRoot.querySelector('#dial-knob-hit');
    if (knobHit) {
      let startX = 0, startY = 0;
      let isPointerDown = false;

      const onWindowPointerUp = (e) => {
        if (this._onWindowPointerUp) {
          window.removeEventListener('pointerup', this._onWindowPointerUp);
          window.removeEventListener('pointercancel', this._onWindowPointerUp);
          this._onWindowPointerUp = null;
        }
        onPointerEnd(e);
      };

      const onPointerEnd = (e) => {
        if (this._onWindowPointerUp) {
          window.removeEventListener('pointerup', this._onWindowPointerUp);
          window.removeEventListener('pointercancel', this._onWindowPointerUp);
          this._onWindowPointerUp = null;
        }
        if (!isPointerDown && !this._isDragging) return;
        isPointerDown = false;
        if (this._isDragging) {
          this._isDragging = false;
          try { knobHit.releasePointerCapture(e.pointerId); } catch(err) {}
          if (this._dragTargetTemp !== undefined && this._hass && this._config.entity) {
            this._hass.callService("climate", "set_temperature", {
              entity_id: this._config.entity,
              temperature: this._dragTargetTemp
            });
          }
        }
      };

      knobHit.addEventListener('pointerdown', (e) => {
        isPointerDown = true;
        startX = e.clientX;
        startY = e.clientY;
        this._isDragging = false;
      });

      knobHit.addEventListener('pointermove', (e) => {
        if (!isPointerDown) return;
        const dx = e.clientX - startX;
        const dy = e.clientY - startY;
        const dist = Math.sqrt(dx * dx + dy * dy);

        if (!this._isDragging) {
          // If vertical gesture exceeds threshold, abort drag so mobile page scrolls freely
          if (Math.abs(dy) > 8 && Math.abs(dy) > Math.abs(dx)) {
            isPointerDown = false;
            return;
          }
          if (dist > 5) {
            this._isDragging = true;
            try { knobHit.setPointerCapture(e.pointerId); } catch(err) {}
            this._onWindowPointerUp = onWindowPointerUp;
            window.addEventListener('pointerup', onWindowPointerUp);
            window.addEventListener('pointercancel', onWindowPointerUp);
          }
        }

        if (this._isDragging) {
          e.preventDefault();
          this.handlePointerDrag(e);
        }
      });

      knobHit.addEventListener('pointerup', onPointerEnd);
      knobHit.addEventListener('pointercancel', onPointerEnd);
      knobHit.addEventListener('lostpointercapture', onPointerEnd);
    }
  }

  stepTemperature(delta) {
    if (!this._hass || !this._config) return;
    const climateEntity = this._config.entity;
    const climateState = this._hass.states[climateEntity];
    if (!climateState) return;

    const step = this.getStep();
    const decimals = (step.toString().split('.')[1] || '').length;
    const effectiveDelta = (delta === 1 || delta === -1) ? delta * step : (delta || step);
    const minTemp = this._minTemp || 10;
    const maxTemp = this._maxTemp || 30;
    const currentTarget = typeof climateState.attributes.temperature === 'number'
      ? climateState.attributes.temperature
      : (this._targetTemp || 20.0);
    const stepped = parseFloat((Math.round((currentTarget + effectiveDelta) / step) * step).toFixed(decimals));
    const newTarget = Math.min(maxTemp, Math.max(minTemp, stepped));

    this._targetTemp = newTarget;
    this.updateTargetTempDisplay(newTarget);
    this.renderDialArc(newTarget);

    this._hass.callService("climate", "set_temperature", {
      entity_id: climateEntity,
      temperature: newTarget
    });
  }

  setTempFromPointer(e) {
    if (!this._hass || !this._config) return;
    const climateEntity = this._config.entity;
    const svg = this.shadowRoot.querySelector('#dial-svg');
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    if (!rect || rect.width <= 0 || rect.height <= 0) return;
    const scaleX = 320 / rect.width;
    const scaleY = 320 / rect.height;
    const px = (e.clientX - rect.left) * scaleX;
    const py = (e.clientY - rect.top) * scaleY;
    const dx = px - 160.0;
    const dy = py - 160.0;

    let angle = Math.atan2(dx, -dy) * (180 / Math.PI);
    if (angle > 135) {
      if (angle > 157.5) angle = -135;
      else angle = 135;
    } else if (angle < -135) {
      if (angle < -157.5) angle = 135;
      else angle = -135;
    }

    const minTemp = this._minTemp || 10;
    const maxTemp = this._maxTemp || 30;
    const step = this.getStep();
    const decimals = (step.toString().split('.')[1] || '').length;
    const pct = Math.max(0, Math.min(1, (angle + 135) / 270));
    let temp = minTemp + pct * (maxTemp - minTemp);
    const stepped = parseFloat((Math.round(temp / step) * step).toFixed(decimals));
    temp = Math.max(minTemp, Math.min(maxTemp, stepped));

    this._targetTemp = temp;
    this.renderDialArc(temp);
    this.updateTargetTempDisplay(temp);

    this._hass.callService("climate", "set_temperature", {
      entity_id: climateEntity,
      temperature: temp
    });
  }

  handlePointerDrag(e) {
    const svg = this.shadowRoot.querySelector('#dial-svg');
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    if (!rect || rect.width <= 0 || rect.height <= 0) return;
    const scaleX = 320 / rect.width;
    const scaleY = 320 / rect.height;
    const px = (e.clientX - rect.left) * scaleX;
    const py = (e.clientY - rect.top) * scaleY;

    const dx = px - 160.0;
    const dy = py - 160.0;

    // Clockwise angle where 0 = 12 o'clock (dy < 0)
    let angle = Math.atan2(dx, -dy) * (180 / Math.PI);

    // Bottom gap is from +135 to +180 and -180 to -135
    if (angle > 135) {
      if (angle > 157.5) angle = -135;
      else angle = 135;
    } else if (angle < -135) {
      if (angle < -157.5) angle = 135;
      else angle = -135;
    }

    const minTemp = this._minTemp || 10;
    const maxTemp = this._maxTemp || 30;
    const step = this.getStep();
    const decimals = (step.toString().split('.')[1] || '').length;
    const pct = Math.max(0, Math.min(1, (angle + 135) / 270));
    let temp = minTemp + pct * (maxTemp - minTemp);
    const stepped = parseFloat((Math.round(temp / step) * step).toFixed(decimals));
    temp = Math.max(minTemp, Math.min(maxTemp, stepped));

    this._dragTargetTemp = temp;
    this.renderDialArc(temp);

    this.updateTargetTempDisplay(temp);
  }

  renderDialArc(targetTemp) {
    const minTemp = this._minTemp || 10;
    const maxTemp = this._maxTemp || 30;
    const range = Math.max(maxTemp - minTemp, 1);
    const pct = Math.max(0, Math.min(1, (targetTemp - minTemp) / range));
    const delta = pct * 270.0;
    const alpha = -135.0 + delta;
    const rad = alpha * (Math.PI / 180);

    const cx = 160.0;
    const cy = 160.0;
    const r = 145.0;

    const xt = cx + r * Math.sin(rad);
    const yt = cy - r * Math.cos(rad);

    const meter = this.shadowRoot.querySelector('#dial-meter');
    const knob = this.shadowRoot.querySelector('#dial-knob');
    const knobHit = this.shadowRoot.querySelector('#dial-knob-hit');

    let activeColor = '#e2e8f0'; // Default Standby warm white
    let filterId = 'url(#standby-glow)';

    if (this._isOff) {
      activeColor = '#475569';
      filterId = 'none';
    } else if (this._isCooling) {
      activeColor = '#38bdf8'; // Cooling ice blue
      filterId = 'url(#cooling-glow)';
    } else if (this._isHeating) {
      activeColor = '#f97316'; // Heating flame orange
      filterId = 'url(#heating-glow)';
    }

    if (meter) {
      if (this._isOff) {
        meter.setAttribute('d', '');
      } else if (this._isCooling) {
        // In cooling: sweep counter-clockwise from right (+135deg) to target
        const sweepAngle = (1.0 - pct) * 270.0;
        if (sweepAngle <= 0.5) {
          meter.setAttribute('d', '');
        } else {
          const largeArc = sweepAngle > 180 ? 1 : 0;
          meter.setAttribute('d', `M 262.53 262.53 A 145 145 0 ${largeArc} 0 ${xt.toFixed(2)} ${yt.toFixed(2)}`);
        }
      } else {
        // In heating/standby: sweep clockwise from left (-135deg) to target
        if (delta <= 0.5) {
          meter.setAttribute('d', '');
        } else {
          const largeArc = delta > 180 ? 1 : 0;
          meter.setAttribute('d', `M 57.47 262.53 A 145 145 0 ${largeArc} 1 ${xt.toFixed(2)} ${yt.toFixed(2)}`);
        }
      }
      meter.setAttribute('stroke', activeColor);
      meter.style.filter = (this.getEffectiveStyle() === 'classic') ? 'none' : filterId;
    }

    if (knob) {
      knob.setAttribute('cx', xt.toFixed(2));
      knob.setAttribute('cy', yt.toFixed(2));
      knob.setAttribute('stroke', activeColor);
      if (this._isOff) {
        knob.setAttribute('fill', '#1e293b');
      } else {
        knob.setAttribute('fill', '#ffffff');
      }
    }

    if (knobHit) {
      knobHit.setAttribute('cx', xt.toFixed(2));
      knobHit.setAttribute('cy', yt.toFixed(2));
    }
  }

  renderCurrentTempMarker(currentTemp) {
    const minTemp = this._minTemp || 10;
    const maxTemp = this._maxTemp || 30;
    const range = Math.max(maxTemp - minTemp, 1);
    const pct = Math.max(0, Math.min(1, (currentTemp - minTemp) / range));
    const delta = pct * 270.0;
    const alpha = -135.0 + delta;
    const rad = alpha * (Math.PI / 180);

    const cx = 160.0;
    const cy = 160.0;
    const r = 145.0;

    const xc = cx + r * Math.sin(rad);
    const yc = cy - r * Math.cos(rad);

    const dot = this.shadowRoot.querySelector('#curr-temp-dot');
    if (dot) {
      dot.setAttribute('cx', xc.toFixed(2));
      dot.setAttribute('cy', yc.toFixed(2));
    }
  }

  toggleLocalSplit() {
    if (!this._hass || !this._config) return;
    const climateEntity = this._config.entity;
    const climateState = this._hass.states[climateEntity];
    if (!climateState) return;
    const splitEntity = climateState.attributes.split_climate_entity;
    if (!splitEntity) return;

    const masterEntity = typeof findMasterEntity === 'function' ? findMasterEntity(this._hass) : null;
    const isMasterOn = Boolean(masterEntity && this._hass.states[masterEntity] && this._hass.states[masterEntity].state === 'on');
    if (isMasterOn) {
      // Guard: when master is active, individual manual split override is disabled
      return;
    }

    const masterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    const splitState = this._hass.states[splitEntity];
    const isSplitOn = (splitState && splitState.state !== 'off') || Boolean(climateState.attributes.split_active) || Boolean(climateState.attributes.split_manual_on);
    const targetHvac = isSplitOn ? 'off' : (masterMode === 'cool' ? 'cool' : 'heat');

    // Turn both the virtual thermostat zone and the split entity to target HVAC mode
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: climateEntity,
      hvac_mode: targetHvac
    });
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: splitEntity,
      hvac_mode: targetHvac
    });
  }

  setHvacMode(mode) {
    if (!this._hass) return;
    const climateEntity = this._config.entity;
    if (!climateEntity) return;
    this._hass.callService("climate", "set_hvac_mode", {
      entity_id: climateEntity,
      hvac_mode: mode
    });
  }

  renderMinimizedView(title, currentTemp) {
    const curStr = (typeof currentTemp === 'number') ? `${this.formatTemperature(currentTemp)} ${getTempUnit(this._hass)}` : '--' + getTempUnit(this._hass);
    this.shadowRoot.innerHTML = `
      <style>
        ha-card {
          padding: 12px 16px;
          border-radius: var(--ha-card-border-radius, 14px);
          background: rgba(30, 41, 59, 0.6);
          border: 1px dashed rgba(255, 255, 255, 0.12);
          display: flex;
          align-items: center;
          justify-content: space-between;
          color: #94a3b8;
          font-size: 12px;
          box-sizing: border-box;
        }
        .min-left { display: flex; align-items: center; gap: 8px; }
        .min-tag {
          font-size: 10px;
          text-transform: uppercase;
          background: rgba(148, 163, 184, 0.15);
          color: #94a3b8;
          padding: 2px 6px;
          border-radius: 4px;
          font-weight: 700;
        }
        .min-temp { font-size: 14px; font-weight: 700; color: #cbd5e1; }
      </style>
      <ha-card>
        <div class="min-left">
          <ha-icon icon="mdi:snowflake-off" style="--mdc-icon-size: 18px; color: #64748b;"></ha-icon>
          <span style="font-weight: 600;">${escapeHtml(title)}</span>
          <span class="min-tag">${getTranslation(this._hass, 'winter_only') || 'Solo Inverno'}</span>
        </div>
        <div class="min-temp">${curStr}</div>
      </ha-card>
    `;
    this._rendered = false;
  }

  setZoneMode(mode) {
    if (!this._hass) return;
    const climateEntity = this._config.entity;
    let switchEntity = this._config.switch;
    if (!switchEntity || !this._hass.states[switchEntity]) {
      const discovered = autoDiscoverSwitch(this._hass, climateEntity);
      if (discovered) switchEntity = discovered;
    }
    if (!switchEntity || !this._hass.states[switchEntity]) return;

    this._tempSwitchState = mode;
    this.updateCard();

    if (this._switchTimeout) clearTimeout(this._switchTimeout);
    this._switchTimeout = setTimeout(() => {
      this._tempSwitchState = undefined;
      this.updateCard();
    }, 1000);

    if (switchEntity.startsWith('select.')) {
      this._hass.callService("select", "select_option", {
        entity_id: switchEntity,
        option: mode
      });
    } else if (switchEntity.startsWith('switch.')) {
      if (mode === "bypass" || mode === "off") {
        this._hass.callService("switch", "turn_off", { entity_id: switchEntity });
      } else {
        this._hass.callService("switch", "turn_on", { entity_id: switchEntity });
      }
    }
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;
    if (!this._config) return;

    const climateEntity = this._config.entity;
    let switchEntity = this._config.switch;

    if (switchEntity && switchEntity.endsWith('_zone_enable')) {
      switchEntity = null;
    }

    if (!switchEntity || !this._hass.states[switchEntity]) {
      const discovered = autoDiscoverSwitch(this._hass, climateEntity);
      if (discovered) switchEntity = discovered;
      if (discovered && this._config.switch !== discovered) {
        this._config = {...this._config, switch: discovered};
      }
    }

    const climateState = this._hass.states[climateEntity];
    const switchState = switchEntity ? this._hass.states[switchEntity] : null;

    if (!climateState) {
      return;
    }

    let displayTitle;
    if (this._config.title) {
      displayTitle = String(this._config.title)
        .replace(/^Virtual Thermostats VT /i, '')
        .replace(/^Heating Zones(?: Zone)? /i, '');
      const dupMatch = displayTitle.match(/^(?:Zona|Zone)\s+(.+?)\s+(?:Zona|Zone)\s+(.+)$/i);
      if (dupMatch && dupMatch[1].trim().toLowerCase() === dupMatch[2].trim().toLowerCase()) {
        displayTitle = dupMatch[1].trim();
      }
    } else {
      displayTitle = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || climateEntity, climateState);
    }

    const canCool = (climateState.attributes.can_cool !== false);
    const masterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    const isSummer = (masterMode === 'cool');
    const curTempVal = typeof climateState.attributes.current_temperature === 'number' ? climateState.attributes.current_temperature : climateState.attributes.temperature;

    // Conditional visibility in summer mode if room cannot cool
    if (isSummer && !canCool) {
      if (this._config.minimize_if_cannot_cool) {
        this.style.display = '';
        this.renderMinimizedView(displayTitle, curTempVal);
        return;
      }
      if (this._config.hide_if_cannot_cool !== false) {
        this.style.display = 'none';
        return;
      }
    }
    this.style.display = '';

    if (!this._rendered) {
      this.renderStructure();
    }

    const titleEl = this.shadowRoot.querySelector('#zone-title');
    if (titleEl) {
      titleEl.textContent = displayTitle;
    }

    let actualSwitchState = "primary";
    if (this._tempSwitchState !== undefined) {
      actualSwitchState = this._tempSwitchState;
    } else if (switchState && switchState.state) {
      actualSwitchState = switchState.state;
    } else if (climateState.attributes && climateState.attributes.zone_mode) {
      actualSwitchState = climateState.attributes.zone_mode;
    }

    // Local Split Toggle Button (In Header next to Title)
    const btnSplitToggle = this.shadowRoot.querySelector('#btn-split-toggle');
    const splitToggleIcon = this.shadowRoot.querySelector('#split-toggle-icon');
    const splitEntity = climateState.attributes.split_climate_entity;

    const masterEntity = typeof findMasterEntity === 'function' ? findMasterEntity(this._hass) : null;
    const isMasterOn = Boolean(masterEntity && this._hass.states[masterEntity] && this._hass.states[masterEntity].state === 'on');

    if (btnSplitToggle) {
      if (!splitEntity) {
        btnSplitToggle.style.display = 'none';
      } else {
        btnSplitToggle.style.display = 'inline-flex';
        const splitState = this._hass.states[splitEntity];
        const isSplitOn = (splitState && splitState.state !== 'off') || Boolean(climateState.attributes.split_active) || Boolean(climateState.attributes.split_manual_on);
        const iconName = isSummer ? 'mdi:snowflake' : 'mdi:fire';
        if (splitToggleIcon) splitToggleIcon.setAttribute('icon', iconName);

        if (isMasterOn) {
          btnSplitToggle.disabled = true;
          btnSplitToggle.style.pointerEvents = 'none';
          btnSplitToggle.style.opacity = '0.45';
          btnSplitToggle.style.cursor = 'not-allowed';
          btnSplitToggle.setAttribute('title', getTranslation(this._hass, 'split_master_locked_title') || 'Managed by Master Plant (Manual control disabled)');
          btnSplitToggle.className = isSplitOn ? (isSummer ? 'split-pill-btn active cool disabled' : 'split-pill-btn active heat disabled') : 'split-pill-btn disabled';
        } else {
          btnSplitToggle.disabled = false;
          btnSplitToggle.style.pointerEvents = 'auto';
          btnSplitToggle.style.opacity = '1';
          btnSplitToggle.style.cursor = 'pointer';
          if (isSplitOn) {
            btnSplitToggle.className = isSummer ? 'split-pill-btn active cool' : 'split-pill-btn active heat';
            btnSplitToggle.setAttribute('title', 'Split ON');
          } else {
            btnSplitToggle.className = 'split-pill-btn';
            btnSplitToggle.setAttribute('title', isSummer ? (getTranslation(this._hass, 'split_cool_on_title') || 'Turn ON Split Cooling') : (getTranslation(this._hass, 'split_heat_on_title') || 'Turn ON Split Heating'));
          }
        }
      }
    }

    // Classic Header Split Toggle
    const btnSplitClassic = this.shadowRoot.querySelector('#btn-split-toggle-classic');
    const splitIconClassic = this.shadowRoot.querySelector('#split-toggle-icon-classic');
    if (btnSplitClassic) {
      if (!splitEntity) {
        btnSplitClassic.style.display = 'none';
      } else {
        btnSplitClassic.style.display = 'inline-flex';
        const splitState = this._hass.states[splitEntity];
        const isSplitOn = (splitState && splitState.state !== 'off') || Boolean(climateState.attributes.split_active) || Boolean(climateState.attributes.split_manual_on);
        const iconName = isSummer ? 'mdi:snowflake' : 'mdi:fire';
        if (splitIconClassic) splitIconClassic.setAttribute('icon', iconName);

        if (isMasterOn) {
          btnSplitClassic.disabled = true;
          btnSplitClassic.style.pointerEvents = 'none';
          btnSplitClassic.style.opacity = '0.45';
          btnSplitClassic.style.cursor = 'not-allowed';
          btnSplitClassic.setAttribute('title', getTranslation(this._hass, 'split_master_locked_title') || 'Managed by Master Plant (Manual control disabled)');
          btnSplitClassic.className = isSplitOn ? (isSummer ? 'split-pill-btn active cool disabled' : 'split-pill-btn active heat disabled') : 'split-pill-btn disabled';
        } else {
          btnSplitClassic.disabled = false;
          btnSplitClassic.style.pointerEvents = 'auto';
          btnSplitClassic.style.opacity = '1';
          btnSplitClassic.style.cursor = 'pointer';
          if (isSplitOn) {
            btnSplitClassic.className = isSummer ? 'split-pill-btn active cool' : 'split-pill-btn active heat';
            btnSplitClassic.setAttribute('title', 'Split ON');
          } else {
            btnSplitClassic.className = 'split-pill-btn';
            btnSplitClassic.setAttribute('title', isSummer ? (getTranslation(this._hass, 'split_cool_on_title') || 'Turn ON Split Cooling') : (getTranslation(this._hass, 'split_heat_on_title') || 'Turn ON Split Heating'));
          }
        }
      }
    }

    // Segmented buttons
    const segPrimary = this.shadowRoot.querySelector('#seg-primary');
    const segSecondary = this.shadowRoot.querySelector('#seg-secondary');
    const segBypass = this.shadowRoot.querySelector('#seg-bypass');
    if (segPrimary) segPrimary.className = (actualSwitchState === "primary" || actualSwitchState === "on") ? "seg-btn active" : "seg-btn";
    if (segSecondary) segSecondary.className = (actualSwitchState === "secondary") ? "seg-btn active" : "seg-btn";
    if (segBypass) segBypass.className = (actualSwitchState === "bypass" || actualSwitchState === "off") ? "seg-btn active" : "seg-btn";

    // Mode Pill
    const modePill = this.shadowRoot.querySelector('#mode-pill');
    const modeText = this.shadowRoot.querySelector('#mode-text');
    if (modePill && modeText) {
      if (actualSwitchState === "secondary") {
        modePill.className = "luxury-pill pill-gray";
        modeText.textContent = getTranslation(this._hass, 'secondary');
      } else if (actualSwitchState === "bypass" || actualSwitchState === "off") {
        modePill.className = "luxury-pill pill-gray";
        modeText.textContent = "Bypass";
      } else {
        modePill.className = "luxury-pill pill-cyan";
        modeText.textContent = getTranslation(this._hass, 'primary');
      }
    }

    // Disabled overlay
    const overlay = this.shadowRoot.querySelector('#disabled-overlay');
    if (overlay) {
      overlay.style.display = (actualSwitchState === "bypass" || actualSwitchState === "off") ? "flex" : "none";
    }

    // Evaluate active heating source for both Classic and Luxury styles
    let heatSource = climateState.attributes.active_heating_source;
    const isHeatingActive = (climateState.attributes.hvac_action === "heating" || Boolean(climateState.attributes.split_active));
    if (!heatSource && isHeatingActive) {
      const splitActive = Boolean(climateState.attributes.split_active);
      const hydronicSuppressed = Boolean(climateState.attributes.split_hydronic_suppressed);
      if (splitActive && !hydronicSuppressed) {
        heatSource = "dual";
      } else if (splitActive) {
        heatSource = "electric";
      } else if (climateState.attributes.hvac_action === "heating") {
        heatSource = "gas";
      } else {
        heatSource = "none";
      }
    }

    const sourcePill = this.shadowRoot.querySelector('#heat-source-pill');
    const sourceIcon = this.shadowRoot.querySelector('#heat-source-icon');
    const sourceText = this.shadowRoot.querySelector('#heat-source-text');

    if (sourcePill && sourceIcon && sourceText) {
      const isCardDisabled = (actualSwitchState === "bypass" || actualSwitchState === "off" || climateState.state === "off");
      if (!isCardDisabled && isHeatingActive && heatSource && heatSource !== "none") {
        sourcePill.style.display = "inline-flex";
        sourcePill.classList.remove('pill-gas', 'pill-electric', 'pill-dual');
        if (heatSource === "electric") {
          sourcePill.classList.add('pill-electric');
          sourceIcon.icon = "mdi:lightning-bolt";
          sourceIcon.style.color = "#38bdf8";
          sourceText.textContent = getTranslation(this._hass, 'heat_source_electric');
        } else if (heatSource === "dual") {
          sourcePill.classList.add('pill-dual');
          sourceIcon.icon = "mdi:lightning-bolt-circle";
          sourceIcon.style.color = "#fcd34d";
          sourceText.textContent = getTranslation(this._hass, 'heat_source_dual');
        } else {
          sourcePill.classList.add('pill-gas');
          sourceIcon.icon = "mdi:fire";
          sourceIcon.style.color = "#fb923c";
          sourceText.textContent = getTranslation(this._hass, 'heat_source_gas');
        }
      } else {
        sourcePill.style.display = "none";
      }
    }

    const isClassic = (this.getEffectiveStyle() === 'classic');

    // Luxury Mode: State Evaluations
    const hvacAction = climateState.attributes.hvac_action;
    const hvacMode = climateState.state;

    this._isOff = (actualSwitchState === "bypass" || actualSwitchState === "off" || hvacMode === "off");
    this._isCooling = !this._isOff && (hvacAction === "cooling" || hvacMode === "cool");
    this._isHeating = !this._isOff && !this._isCooling && (hvacAction === "heating");
    this._isStandby = !this._isOff && !this._isHeating && !this._isCooling;

    this._minTemp = climateState.attributes.min_temp !== undefined ? climateState.attributes.min_temp : celsiusToDisplay(10, this._hass);
    this._maxTemp = climateState.attributes.max_temp !== undefined ? climateState.attributes.max_temp : celsiusToDisplay(30, this._hass);

    const targetTemp = typeof climateState.attributes.temperature === 'number' ? climateState.attributes.temperature : celsiusToDisplay(20.0, this._hass);
    const currentTemp = typeof climateState.attributes.current_temperature === 'number' ? climateState.attributes.current_temperature : targetTemp;

    this._targetTemp = targetTemp;
    this._currentTemp = currentTemp;

    // Only update dial visually from HA state if user is NOT currently dragging
    if (!this._isDragging) {
      this.updateTargetTempDisplay(targetTemp);
      this.renderDialArc(targetTemp);
    }

    const unitStr = getTempUnit(this._hass);
    const currentEl = this.shadowRoot.querySelector('#current-temp');
    if (currentEl) currentEl.textContent = this.formatTemperature(currentTemp) + " " + unitStr;
    const unitEl = this.shadowRoot.querySelector('.target-temp-val .unit');
    if (unitEl) unitEl.textContent = unitStr;

    this.renderCurrentTempMarker(currentTemp);

    const card = this.shadowRoot.querySelector('#zone-card');
    if (card) {
      card.classList.remove('heating-aura', 'cooling-aura', 'idle-aura');
      if (this._isHeating) {
        card.classList.add('heating-aura');
      } else if (this._isCooling) {
        card.classList.add('cooling-aura');
      } else if (this._isStandby) {
        card.classList.add('idle-aura');
      }
    }

    const subText = this.shadowRoot.querySelector('#dial-sub-text');
    if (subText) {
      if (this._isOff) {
        subText.className = "dial-sub-text off-text";
        subText.textContent = getTranslation(this._hass, 'off') || "Spento";
      } else if (this._isCooling) {
        subText.className = "dial-sub-text cooling-text";
        subText.textContent = getTranslation(this._hass, 'cooling_subtext') || "Cooling";
      } else if (this._isHeating) {
        subText.className = "dial-sub-text heating-text";
        const tHeating = getTranslation(this._hass, 'heating_subtext') || "Heating";
        if (heatSource === "electric") {
          subText.textContent = tHeating + " (" + (getTranslation(this._hass, 'heat_source_electric') || "Split") + ")";
        } else if (heatSource === "dual") {
          subText.textContent = tHeating + " (" + (getTranslation(this._hass, 'heat_source_dual') || "Gas + Split") + ")";
        } else {
          subText.textContent = tHeating + " (" + (getTranslation(this._hass, 'heat_source_gas') || "Gas") + ")";
        }
      } else {
        subText.className = "dial-sub-text standby-text";
        subText.textContent = getTranslation(this._hass, 'idle') || "In attesa";
      }
    }

    // Humidity
    const humEl = this.shadowRoot.querySelector('#humidity-val');
    const humBox = this.shadowRoot.querySelector('#humidity-metric');
    if (typeof climateState.attributes.current_humidity === 'number') {
      if (humEl) humEl.textContent = climateState.attributes.current_humidity + "%";
      if (humBox) humBox.style.display = "inline-flex";
    }

    // Valve Telemetry
    const valveEl = this.shadowRoot.querySelector('#valve-val');
    if (valveEl) {
      if (typeof climateState.attributes.valve_position === 'number') {
        valveEl.textContent = (getTranslation(this._hass, 'valve_label') || "Valve") + " " + Math.round(climateState.attributes.valve_position) + "%";
        valveEl.style.color = "#38bdf8";
      } else if (this._isHeating) {
        if (heatSource === "electric") {
          valveEl.textContent = "ON (Split/HP)";
          valveEl.style.color = "#38bdf8";
        } else if (heatSource === "dual") {
          valveEl.textContent = "ON (Gas + Split)";
          valveEl.style.color = "#fcd34d";
        } else {
          valveEl.textContent = "ON (Gas)";
          valveEl.style.color = "#f97316";
        }
      } else if (this._isCooling) {
        valveEl.textContent = getTranslation(this._hass, 'cooling_valve') || "Cooling";
        valveEl.style.color = "#38bdf8";
      } else {
        valveEl.textContent = "Standby";
        valveEl.style.color = "#94a3b8";
      }
    }

    const dynStep = this.getStep();
    const dynUnit = getTempUnit(this._hass);
    const btnDown = this.shadowRoot.querySelector('#btn-temp-down');
    const btnUp = this.shadowRoot.querySelector('#btn-temp-up');
    if (btnDown) btnDown.setAttribute('title', `Diminuisci target (-${dynStep}${dynUnit})`);
    if (btnUp) btnUp.setAttribute('title', `Aumenta target (+${dynStep}${dynUnit})`);
  }
}

/* ==================== UNIFIED CARD CONFIGURATION EDITOR ==================== */
class MultizoneThermostatCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  set hass(hass) {
    this._hass = hass;
    if (this._climatePicker) this._climatePicker.hass = hass;
    if (this._switchPicker) this._switchPicker.hass = hass;
    this.translateLabels();
  }

  setConfig(config) {
    this._config = config;
    this.render();
  }

  translateLabels() {
    if (!this._hass) return;
    const titleLabel = this.shadowRoot.querySelector('#title-label');
    if (titleLabel) titleLabel.textContent = getTranslation(this._hass, 'edit_title');
    const mainLabel = this.shadowRoot.querySelector('#main-label');
    if (mainLabel) mainLabel.textContent = getTranslation(this._hass, 'edit_climate');
    const switchLabel = this.shadowRoot.querySelector('#switch-label');
    if (switchLabel) switchLabel.textContent = getTranslation(this._hass, 'edit_switch');
  }

  render() {
    if (!this._config) return;
    
    // Only build DOM once — prevent focus loss on every keystroke
    if (this.shadowRoot && this.shadowRoot.querySelector('.card-editor-container')) {
        // Just update values if already built
        const titleInput = this.shadowRoot.querySelector('#card-title-input');
        if (titleInput && document.activeElement !== titleInput && this.shadowRoot.activeElement !== titleInput) {
            titleInput.value = this._config.title || '';
        }
        if (this._climatePicker) this._climatePicker.value = this._config.entity || '';
        if (this._switchPicker) this._switchPicker.value = this._config.switch || '';
        this.translateLabels();
        return;
    }

    const style = document.createElement('style');
    style.textContent = `
      .form-row {
        margin-bottom: 16px;
        display: flex;
        flex-direction: column;
      }
      label {
        font-weight: 500;
        margin-bottom: 8px;
        color: var(--primary-text-color);
      }
      input[type="text"] {
        padding: 10px;
        border-radius: 4px;
        border: 1px solid var(--divider-color);
        background: var(--card-background-color);
        color: var(--primary-text-color);
        font-size: 14px;
      }
    `;

    const container = document.createElement('div');
    container.className = 'card-editor-container';

    // Title Row
    const titleRow = document.createElement('div');
    titleRow.className = 'form-row';
    const titleLabel = document.createElement('label');
    titleLabel.id = 'title-label';
    titleLabel.textContent = 'Titolo Personalizzato (Opzionale)';
    const titleInput = document.createElement('input');
    titleInput.type = 'text';
    titleInput.id = 'card-title-input';
    titleInput.value = this._config.title || '';
    titleInput.addEventListener('input', (e) => this._updateConfig('title', e.target.value));
    titleRow.appendChild(titleLabel);
    titleRow.appendChild(titleInput);
    container.appendChild(titleRow);

    // Climate Entity Picker Row
    const climateRow = document.createElement('div');
    climateRow.className = 'form-row';
    const climateLabel = document.createElement('label');
    climateLabel.id = 'main-label';
    climateLabel.textContent = 'Termostato (Climate Entity)';
    const climatePicker = document.createElement('ha-entity-picker');
    climatePicker.includeDomains = ['climate'];
    climatePicker.value = this._config.entity || '';
    climatePicker.hass = this._hass;
    
    // Automatically pre-fill the corresponding switch when the climate entity changes
    climatePicker.addEventListener('value-changed', (e) => {
      const selectedClimate = e.detail.value;
      const discoveredSwitch = autoDiscoverSwitch(this._hass, selectedClimate);
      
      const newConfig = { 
        ...this._config, 
        entity: selectedClimate,
        switch: discoveredSwitch || ''
      };
      
      this._switchPicker.value = discoveredSwitch || '';
      
      this.dispatchEvent(new CustomEvent('config-changed', {
        detail: { config: newConfig },
        bubbles: true,
        composed: true
      }));
    });
    
    this._climatePicker = climatePicker;
    climateRow.appendChild(climateLabel);
    climateRow.appendChild(climatePicker);
    container.appendChild(climateRow);

    // Switch Entity Picker Row
    const switchRow = document.createElement('div');
    switchRow.className = 'form-row';
    const switchLabel = document.createElement('label');
    switchLabel.id = 'switch-label';
    switchLabel.textContent = 'Switch di Zona (Abilita/Escludi)';
    const switchPicker = document.createElement('ha-entity-picker');
    switchPicker.includeDomains = ['switch', 'select'];
    switchPicker.value = this._config.switch || '';
    switchPicker.hass = this._hass;
    switchPicker.addEventListener('value-changed', (e) => this._updateConfig('switch', e.detail.value));
    this._switchPicker = switchPicker;
    switchRow.appendChild(switchLabel);
    switchRow.appendChild(switchPicker);
    container.appendChild(switchRow);

    // Card Style Picker Row
    const styleRow = document.createElement('div');
    styleRow.className = 'form-row';
    const styleLabel = document.createElement('label');
    styleLabel.id = 'style-label';
    styleLabel.textContent = 'Stile Grafico Card';
    const styleSelect = document.createElement('select');
    styleSelect.id = 'card-style-select';
    styleSelect.style.padding = '10px';
    styleSelect.style.borderRadius = '4px';
    styleSelect.style.border = '1px solid var(--divider-color)';
    styleSelect.style.background = 'var(--card-background-color)';
    styleSelect.style.color = 'var(--primary-text-color)';
    styleSelect.style.fontSize = '14px';
    styleSelect.innerHTML = `
      <option value="luxury">Luxury Vector Arc (Nuovo)</option>
      <option value="classic">Standard Home Assistant (Classico)</option>
    `;
    styleSelect.value = this._config.card_style || this._config.style || 'luxury';
    styleSelect.addEventListener('change', (e) => {
      this._updateConfig('card_style', e.target.value);
    });
    styleRow.appendChild(styleLabel);
    styleRow.appendChild(styleSelect);
    container.appendChild(styleRow);

    // Summer Non-Cooling Visibility Options
    const summerRow = document.createElement('div');
    summerRow.className = 'form-row';
    const hideChecked = (this._config.hide_if_cannot_cool !== false) && !this._config.minimize_if_cannot_cool;
    const minChecked = Boolean(this._config.minimize_if_cannot_cool);
    summerRow.innerHTML = `
      <label style="display: flex; align-items: center; gap: 8px; cursor: pointer; margin-bottom: 8px;">
        <input type="checkbox" id="chk-hide-non-cooling" ${hideChecked ? 'checked' : ''}>
        <span>${getTranslation(this._hass, 'hide_non_cooling') || 'Nascondi card in modalità Raffrescamento se non climatizzata'}</span>
      </label>
      <label style="display: flex; align-items: center; gap: 8px; cursor: pointer;">
        <input type="checkbox" id="chk-min-non-cooling" ${minChecked ? 'checked' : ''}>
        <span>${getTranslation(this._hass, 'minimize_non_cooling') || 'Minimizza card in modalità Raffrescamento se non climatizzata'}</span>
      </label>
    `;
    const chkHide = summerRow.querySelector('#chk-hide-non-cooling');
    const chkMin = summerRow.querySelector('#chk-min-non-cooling');
    chkHide.addEventListener('change', (e) => {
      if (e.target.checked) {
        if (chkMin) chkMin.checked = false;
        this._updateConfigFields({ hide_if_cannot_cool: true, minimize_if_cannot_cool: false });
      } else {
        this._updateConfigFields({ hide_if_cannot_cool: false });
      }
    });
    chkMin.addEventListener('change', (e) => {
      if (e.target.checked) {
        if (chkHide) chkHide.checked = false;
        this._updateConfigFields({ minimize_if_cannot_cool: true, hide_if_cannot_cool: false });
      } else {
        this._updateConfigFields({ minimize_if_cannot_cool: false });
      }
    });
    container.appendChild(summerRow);

    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(container);
    this._rendered = true;
    this.translateLabels();
  }

  _updateConfig(key, value) {
    this._updateConfigFields({ [key]: value });
  }

  _updateConfigFields(updates) {
    if (!this._config) return;
    const newConfig = { ...this._config, ...updates };
    const event = new CustomEvent('config-changed', {
      detail: { config: newConfig },
      bubbles: true,
      composed: true,
    });
    this.dispatchEvent(event);
  }
}

function getActiveMzCardStyle() {
  return localStorage.getItem('mz_card_style') || 'luxury';
}

/* ==================== STATUS (BUTTON-STYLE MASTER SWITCH) CARD CLASS ==================== */
/* ==================== MULTIZONE STATUS CARD ==================== */
class MultizoneThermostatStatusCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  connectedCallback() {
    this._styleListener = () => {
      this.renderStructure();
      this.updateCard();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
  }

  getEffectiveStyle() {
    return getActiveMzCardStyle();
  }

  set hass(hass) {
    this._hass = hass;
    this.updateCard();
  }

  setConfig(config) {
    this._config = Object.assign({}, config);
    if (!this._rendered) {
      this.renderStructure();
    }
    this.updateCard();
  }

  getCardSize() {
    return 1;
  }

  renderStructure() {
    const card = document.createElement('ha-card');
    const style = document.createElement('style');

    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    const isClassic = (this.getEffectiveStyle() === 'classic');

    if (isClassic) {
      style.textContent = `
        :host {
          display: block;
          height: 100%;
          box-sizing: border-box;
        }
        ha-card {
          padding: 18px 20px;
          border-radius: ${radius} !important;
          overflow: hidden !important;
          color: var(--primary-text-color, white);
          background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
          border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(255, 255, 255, 0.12))) !important;
          box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.2)) !important;
          backdrop-filter: none !important;
          -webkit-backdrop-filter: none !important;
          transition: all 0.3s ease;
          cursor: pointer;
          display: flex;
          align-items: center;
          height: 100%;
          min-height: 96px;
          position: relative;
          box-sizing: border-box;
        }
        ha-card:hover {
          transform: translateY(-2px);
          box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
        }
        ha-card:active {
          transform: translateY(0);
        }
        .card-content {
          display: flex;
          align-items: center;
          width: 100%;
          gap: 16px;
          pointer-events: none;
        }
        .icon-wrap {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 54px;
          height: 54px;
          border-radius: 12px;
          background: var(--secondary-background-color, rgba(255, 255, 255, 0.05));
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
          flex-shrink: 0;
          transition: transform 0.2s ease;
        }
        ha-card:hover .icon-wrap {
          transform: scale(1.05);
        }
        .icon-wrap ha-icon {
          --mdc-icon-size: 28px;
          color: var(--primary-color, #0284c7);
        }
        .info-container {
          display: flex;
          flex-direction: column;
          justify-content: center;
          flex-grow: 1;
          overflow: hidden;
          gap: 3px;
        }
        .sub-title {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.8px;
          color: var(--secondary-text-color, #94a3b8);
        }
        .name {
          font-size: 16px;
          font-weight: 700;
          margin: 0;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          color: var(--primary-text-color, #ffffff);
        }
        .status-pill {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 2px 8px;
          border-radius: 6px;
          font-size: 11px;
          font-weight: 600;
          letter-spacing: 0.3px;
          align-self: flex-start;
          margin-top: 2px;
          background: rgba(255, 255, 255, 0.06);
          color: var(--primary-text-color, #ffffff);
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.1));
        }
        .status-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background: currentColor;
        }
        .telemetry {
          font-size: 11px;
          color: var(--secondary-text-color, #94a3b8);
          font-weight: 500;
          margin-top: 2px;
        }
      `;
    } else {
      style.textContent = `
        :host {
          display: block;
          height: 100%;
          box-sizing: border-box;
        }
        ha-card {
          padding: 18px 20px;
          border-radius: ${radius} !important;
          overflow: hidden !important;
          color: white;
          background: linear-gradient(135deg, rgba(20, 27, 41, 0.88) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
          backdrop-filter: blur(20px) !important;
          -webkit-backdrop-filter: blur(20px) !important;
          border: 1px solid rgba(255, 255, 255, 0.08) !important;
          box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
          transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
          cursor: pointer;
          display: flex;
          align-items: center;
          height: 100%;
          min-height: 96px;
          position: relative;
          box-sizing: border-box;
        }
        ha-card:hover {
          transform: translateY(-2px);
          border-color: rgba(255, 255, 255, 0.16) !important;
          box-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
        }
        ha-card:active {
          transform: translateY(0);
        }
        .card-content {
          display: flex;
          align-items: center;
          width: 100%;
          gap: 16px;
          pointer-events: none;
        }
        .icon-wrap {
          display: flex;
          align-items: center;
          justify-content: center;
          width: 58px;
          height: 58px;
          border-radius: 18px;
          background: rgba(255, 255, 255, 0.06);
          border: 1px solid rgba(255, 255, 255, 0.1);
          flex-shrink: 0;
          transition: transform 0.2s ease, background 0.3s ease, box-shadow 0.3s ease;
        }
        ha-card:hover .icon-wrap {
          transform: scale(1.08);
        }
        .icon-wrap ha-icon {
          --mdc-icon-size: 30px;
          color: inherit;
        }
        .info-container {
          display: flex;
          flex-direction: column;
          justify-content: center;
          flex-grow: 1;
          overflow: hidden;
          gap: 3px;
        }
        .sub-title {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 0.8px;
          color: #94a3b8;
        }
        .name {
          font-size: 17px;
          font-weight: 800;
          margin: 0;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          color: #ffffff;
          letter-spacing: -0.3px;
        }
        .status-pill {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 3px 10px;
          border-radius: 9999px;
          font-size: 11px;
          font-weight: 700;
          letter-spacing: 0.3px;
          text-transform: uppercase;
          align-self: flex-start;
          margin-top: 2px;
          box-shadow: 0 2px 6px rgba(0, 0, 0, 0.2);
        }
        .status-dot {
          width: 6px;
          height: 6px;
          border-radius: 50%;
          background: currentColor;
          box-shadow: 0 0 6px currentColor;
        }
        .telemetry {
          font-size: 11px;
          color: #94a3b8;
          font-weight: 600;
          margin-top: 2px;
        }
        .heating-aura {
          background: radial-gradient(circle at 30% 50%, rgba(249, 115, 22, 0.28) 0%, rgba(239, 68, 68, 0.10) 50%, rgba(20, 27, 41, 0.92) 85%) !important;
          border-color: rgba(249, 115, 22, 0.35) !important;
        }
        .cooling-aura {
          background: radial-gradient(circle at 30% 50%, rgba(56, 189, 248, 0.28) 0%, rgba(14, 165, 233, 0.10) 50%, rgba(20, 27, 41, 0.92) 85%) !important;
          border-color: rgba(56, 189, 248, 0.35) !important;
        }
        .idle-aura {
          background: radial-gradient(circle at 30% 50%, rgba(245, 158, 11, 0.18) 0%, rgba(20, 27, 41, 0.92) 80%) !important;
          border-color: rgba(245, 158, 11, 0.25) !important;
        }
        .cool-idle-aura {
          background: radial-gradient(circle at 30% 50%, rgba(14, 165, 233, 0.15) 0%, rgba(20, 27, 41, 0.92) 80%) !important;
          border-color: rgba(56, 189, 248, 0.2) !important;
        }
      `;
    }

    card.id = 'status-card';
    card.innerHTML = `
      <div class="card-content">
        <div class="icon-wrap" id="master-icon-wrap">
          <ha-icon id="master-icon" icon="mdi:power"></ha-icon>
        </div>
        <div class="info-container">
          <div class="sub-title" id="master-sub-title">${getTranslation(this._hass, 'central_plant') || 'Central Plant'}</div>
          <div class="name" id="master-name">${getTranslation(this._hass, 'heating_label') || 'Heating'}</div>
          <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
            <div class="status-pill" id="master-pill">
              <span class="status-dot"></span>
              <span id="master-state-text">...</span>
            </div>
            <div class="telemetry" id="master-telemetry">${getTranslation(this._hass, 'boiler_label') || 'Boiler'}: OFF</div>
          </div>
        </div>
      </div>
    `;

    card.addEventListener('click', () => {
      this.toggleMaster();
    });

    this.shadowRoot.innerHTML = '';
    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(card);
    this._rendered = true;
  }

  toggleMaster() {
    if (!this._hass) return;
    const masterEntity = findMasterEntity(this._hass);
    if (!masterEntity) return;

    this._hass.callService("switch", "toggle", {
      entity_id: masterEntity
    });
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;
    if (!this._rendered) return;

    const masterEntity = findMasterEntity(this._hass);
    let isMasterOn = false;
    let boilerEntity = null;

    if (masterEntity) {
      const masterState = this._hass.states[masterEntity];
      if (masterState) {
        isMasterOn = masterState.state === "on";
      }
    }

    const masterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    const isCoolMode = (masterMode === 'cool');

    boilerEntity = this._config.entity || this._config.boiler_entity;
    if (!boilerEntity && typeof findBoilerEntity === 'function') {
      boilerEntity = findBoilerEntity(this._hass);
    }

    let isBoilerActive = false;
    let boilerText = "OFF";

    if (boilerEntity) {
      const bState = this._hass.states[boilerEntity];
      if (bState) {
        if (boilerEntity.startsWith("switch.")) {
          isBoilerActive = bState.state === "on";
          boilerText = isBoilerActive ? "ON" : "OFF";
        } else if (boilerEntity.startsWith("sensor.")) {
          const val = parseFloat(bState.state);
          isBoilerActive = !isNaN(val) && val > 0;
          boilerText = `${bState.state} ${bState.attributes.unit_of_measurement || ''}`.trim();
        }
      }
    }

    // Central Heat Pump (PDC) detection
    let hpEntity = this._config.heat_pump_entity || this._config.hp_entity || null;
    const masterStateObj = (masterEntity && this._hass.states[masterEntity]) ? this._hass.states[masterEntity] : null;
    if (!hpEntity && masterStateObj && masterStateObj.attributes) {
      hpEntity = masterStateObj.attributes.heat_pump_ch_switch || masterStateObj.attributes.heat_pump_switch || masterStateObj.attributes.heat_pump_entity;
    }
    if (!hpEntity) {
      hpEntity = Object.keys(this._hass.states).find(k =>
        (k.startsWith("switch.") || k.startsWith("climate.")) &&
        (k.includes("heat_pump") || k.includes("pompa_di_calore") || k.includes("_pdc"))
      ) || null;
    }

    let isHpSwitchActive = false;
    if (hpEntity && this._hass.states[hpEntity]) {
      const hpSt = this._hass.states[hpEntity];
      isHpSwitchActive = (hpSt.state === "on" || hpSt.state === "heat" || hpSt.attributes?.hvac_action === "heating" || hpSt.attributes?.hvac_action === "cooling");
    }

    // Also inspect all multizone climate zones for active heating or cooling (including splits/PDC)
    let activeHeatingZones = 0;
    let activeCoolingZones = 0;
    let activeSplits = 0;
    let activePdcZones = 0;

    for (const key of Object.keys(this._hass.states)) {
      if (key.startsWith("climate.")) {
        const st = this._hass.states[key];
        const attrs = st ? st.attributes || {} : {};
        if (attrs.hybrid_zone || key.includes("multizone_thermostat_")) {
          const isZoneHeating = (attrs.hvac_action === "heating" || (st.state === "heat" && attrs.split_active));
          if (isZoneHeating) {
            activeHeatingZones++;
            if (attrs.pdc_active || attrs.hp_active || attrs.heat_pump_active || (attrs.active_heating_source === "electric" && !attrs.split_active)) {
              activePdcZones++;
            }
          }
          if (attrs.hvac_action === "cooling" || attrs.split_cooling || (st.state === "cool" && attrs.split_active)) {
            activeCoolingZones++;
            if (attrs.pdc_active || attrs.hp_active || attrs.heat_pump_active) {
              activePdcZones++;
            }
          }
          if (attrs.split_active) {
            activeSplits++;
          }
        }
      }
    }

    const isCentralHpActive = isHpSwitchActive || activePdcZones > 0 || (activeHeatingZones > 0 && !boilerEntity && Boolean(hpEntity));
    const hasCentralHp = Boolean(hpEntity || activePdcZones > 0);
    const hasBoiler = Boolean(boilerEntity);

    const isHeatingSystemActive = isBoilerActive || isCentralHpActive || activeHeatingZones > 0;
    const isCoolingSystemActive = activeCoolingZones > 0;

    const card = this.shadowRoot.getElementById('status-card');
    const iconWrap = this.shadowRoot.getElementById('master-icon-wrap');
    const icon = this.shadowRoot.getElementById('master-icon');
    const nameEl = this.shadowRoot.getElementById('master-name');
    const pill = this.shadowRoot.getElementById('master-pill');
    const stateText = this.shadowRoot.getElementById('master-state-text');
    const telemetry = this.shadowRoot.getElementById('master-telemetry');

    const subTitleEl = this.shadowRoot.getElementById('master-sub-title');
    if (subTitleEl) {
      subTitleEl.textContent = getTranslation(this._hass, 'central_plant') || 'Central Plant';
    }

    if (nameEl) {
      nameEl.textContent = isCoolMode
        ? (getTranslation(this._hass, 'cooling_label') || 'Cooling')
        : (getTranslation(this._hass, 'heating_label') || 'Heating');
    }

    const tBoiler = getTranslation(this._hass, 'boiler_label') || 'Boiler';
    const tHp = getTranslation(this._hass, 'hp_label') || 'HP';
    const tBoilerHp = getTranslation(this._hass, 'boiler_hp_label') || 'Boiler + HP';
    const tBoilerOrHp = getTranslation(this._hass, 'boiler_or_hp_label') || 'Boiler / HP';
    const tSplitElec = getTranslation(this._hass, 'split_electric_label') || 'Electric Split';
    const tActiveZones = getTranslation(this._hass, 'active_zones') || 'Active zones';

    if (telemetry) {
      if (isCoolMode) {
        telemetry.textContent = activeCoolingZones > 0
          ? `${tActiveZones}: ${activeCoolingZones}`
          : `Split / ${tHp}: Standby`;
      } else if (activeSplits > 0 && !isBoilerActive && !isCentralHpActive) {
        telemetry.textContent = `${tSplitElec}: ON`;
      } else if (activeSplits > 0 && isBoilerActive && !isCentralHpActive) {
        telemetry.textContent = `${tBoiler}: ON + Split`;
      } else if (activeSplits > 0 && isCentralHpActive && !isBoilerActive) {
        telemetry.textContent = `${tHp}: ON + Split`;
      } else if (activeSplits > 0 && isCentralHpActive && isBoilerActive) {
        telemetry.textContent = `${tBoilerHp}: ON + Split`;
      } else if (isCentralHpActive && isBoilerActive) {
        telemetry.textContent = `${tBoilerHp}: ON`;
      } else if (isCentralHpActive) {
        telemetry.textContent = `${tHp}: ON`;
      } else if (isBoilerActive) {
        telemetry.textContent = `${tBoiler}: ${boilerText}`;
      } else if (hasCentralHp && hasBoiler) {
        telemetry.textContent = `${tBoilerOrHp}: OFF`;
      } else if (hasCentralHp && !hasBoiler) {
        telemetry.textContent = `${tHp}: OFF`;
      } else if (activeHeatingZones > 0 && !isBoilerActive) {
        // Heating is active across zones without boiler switch: PDC or integrated central heating
        telemetry.textContent = hasCentralHp ? `${tHp}: ON` : `${tBoilerOrHp}: ON`;
      } else {
        telemetry.textContent = `${tBoiler}: ${boilerText}`;
      }
    }

    const isClassic = (this.getEffectiveStyle() === 'classic');

    if (!isMasterOn) {
      if (card && !isClassic) card.className = "";
      if (icon) {
        icon.icon = "mdi:power";
        icon.style.color = "var(--secondary-text-color, #94a3b8)";
      }
      if (iconWrap) {
        iconWrap.style.background = isClassic ? "var(--secondary-background-color, rgba(255, 255, 255, 0.05))" : "rgba(255, 255, 255, 0.04)";
        iconWrap.style.borderColor = "var(--divider-color, rgba(255, 255, 255, 0.1))";
        iconWrap.style.boxShadow = "none";
      }
      if (pill) {
        pill.style.background = isClassic ? "rgba(255, 255, 255, 0.06)" : "rgba(148, 163, 184, 0.12)";
        pill.style.color = "var(--secondary-text-color, #94a3b8)";
        pill.style.borderColor = "var(--divider-color, rgba(148, 163, 184, 0.25))";
      }
      if (stateText) stateText.textContent = getTranslation(this._hass, 'state_off_upper') || "OFF";
    } else if (isCoolMode) {
      if (isCoolingSystemActive) {
        if (card && !isClassic) card.className = "cooling-aura";
        if (icon) {
          icon.icon = "mdi:snowflake";
          icon.style.color = "#38bdf8";
        }
        if (iconWrap) {
          iconWrap.style.background = "rgba(56, 189, 248, 0.22)";
          iconWrap.style.borderColor = "#38bdf8";
          iconWrap.style.boxShadow = isClassic ? "none" : "0 0 18px rgba(56, 189, 248, 0.45)";
        }
        if (pill) {
          pill.style.background = "rgba(56, 189, 248, 0.18)";
          pill.style.color = "#38bdf8";
          pill.style.borderColor = "rgba(56, 189, 248, 0.45)";
        }
        if (stateText) stateText.textContent = getTranslation(this._hass, 'cooling_active') || "COOLING ACTIVE";
      } else {
        if (card && !isClassic) card.className = "cool-idle-aura";
        if (icon) {
          icon.icon = "mdi:snowflake";
          icon.style.color = "#38bdf8";
        }
        if (iconWrap) {
          iconWrap.style.background = "rgba(56, 189, 248, 0.12)";
          iconWrap.style.borderColor = "rgba(56, 189, 248, 0.35)";
          iconWrap.style.boxShadow = isClassic ? "none" : "0 0 12px rgba(56, 189, 248, 0.2)";
        }
        if (pill) {
          pill.style.background = "rgba(56, 189, 248, 0.12)";
          pill.style.color = "#7dd3fc";
          pill.style.borderColor = "rgba(56, 189, 248, 0.3)";
        }
        if (stateText) stateText.textContent = `${getTranslation(this._hass, 'standby_idle') || 'STANDBY'} (${getTranslation(this._hass, 'cool_mode') || 'COOL'})`;
      }
    } else {
      if (isHeatingSystemActive) {
        if (card && !isClassic) card.className = "heating-aura";
        if (icon) {
          icon.icon = "mdi:fire";
          icon.style.color = "#f97316";
        }
        if (iconWrap) {
          iconWrap.style.background = "rgba(249, 115, 22, 0.22)";
          iconWrap.style.borderColor = "#f97316";
          iconWrap.style.boxShadow = isClassic ? "none" : "0 0 18px rgba(249, 115, 22, 0.45)";
        }
        if (pill) {
          pill.style.background = "rgba(249, 115, 22, 0.18)";
          pill.style.color = "#f97316";
          pill.style.borderColor = "rgba(249, 115, 22, 0.45)";
        }
        if (stateText) stateText.textContent = getTranslation(this._hass, 'heating_active') || "HEATING ACTIVE";
      } else {
        if (card && !isClassic) card.className = "idle-aura";
        if (icon) {
          icon.icon = "mdi:power";
          icon.style.color = "#f59e0b";
        }
        if (iconWrap) {
          iconWrap.style.background = "rgba(245, 158, 11, 0.15)";
          iconWrap.style.borderColor = "#f59e0b";
          iconWrap.style.boxShadow = isClassic ? "none" : "0 0 15px rgba(245, 158, 11, 0.25)";
        }
        if (pill) {
          pill.style.background = "rgba(245, 158, 11, 0.15)";
          pill.style.color = "#f59e0b";
          pill.style.borderColor = "rgba(245, 158, 11, 0.35)";
        }
        if (stateText) stateText.textContent = getTranslation(this._hass, 'state_standby_upper') || "STANDBY (ON)";
      }
    }
  }
}

/* ==================== MULTIZONE PRESET CARD ==================== */
class MultizoneThermostatPresetCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  connectedCallback() {
    this._styleListener = () => {
      this.renderStructure();
      this.updateCard();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
    this.renderStructure();
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
  }

  getEffectiveStyle() {
    return getActiveMzCardStyle();
  }

  set hass(hass) {
    this._hass = hass;
    this.updateCard();
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
    this.renderStructure();
    this.updateCard();
  }

  getCardSize() {
    return 2;
  }

  static getConfigElement() {
    return document.createElement("multizone-thermostat-preset-card-editor");
  }

  static getStubConfig() {
    return {
      entity: "",
      title: ""
    };
  }

  get presetEntity() {
    if (this._config && this._config.entity) {
      return this._config.entity;
    }
    return findPresetEntity(this._hass);
  }

  renderStructure() {
    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    const isClassic = (this.getEffectiveStyle() === 'classic');

    const styleContent = isClassic ? `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 18px 16px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 12px;
        background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
        border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(255, 255, 255, 0.12))) !important;
        box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.2)) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        box-sizing: border-box;
        height: 100%;
        min-height: 96px;
      }
      .header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: var(--secondary-text-color, #94a3b8);
      }
      .header-left {
        display: flex;
        align-items: center;
        gap: 6px;
        flex: 1 1 auto;
        min-width: 0;
      }
      .mode-switch-wrap {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        cursor: pointer;
        user-select: none;
        flex-shrink: 0;
      }
      .mode-switch-label {
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        transition: color 0.25s ease;
      }
      .mode-switch-wrap.heat .mode-switch-label { color: #fb923c; }
      .mode-switch-wrap.cool .mode-switch-label { color: #38bdf8; }
      .mode-switch-track {
        position: relative;
        width: 56px;
        height: 28px;
        border-radius: 9999px;
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid rgba(255, 255, 255, 0.18);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 6px;
        box-sizing: border-box;
        transition: all 0.25s ease;
      }
      .mode-switch-wrap.heat .mode-switch-track {
        border-color: rgba(249, 115, 22, 0.5);
        background: rgba(249, 115, 22, 0.15);
      }
      .mode-switch-wrap.cool .mode-switch-track {
        border-color: rgba(56, 189, 248, 0.5);
        background: rgba(56, 189, 248, 0.15);
      }
      .track-icon {
        --mdc-icon-size: 14px;
        z-index: 1;
        transition: opacity 0.25s ease, color 0.25s ease;
      }
      .track-icon.fire { color: #fb923c; opacity: 0.45; }
      .track-icon.snow { color: #38bdf8; opacity: 0.45; }
      .mode-switch-thumb {
        position: absolute;
        top: 2px;
        left: 2px;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: transform 0.28s cubic-bezier(0.34, 1.56, 0.64, 1), background 0.25s ease, box-shadow 0.25s ease;
        z-index: 2;
      }
      .mode-switch-thumb ha-icon {
        --mdc-icon-size: 14px;
        color: #ffffff;
      }
      .mode-switch-wrap.heat .mode-switch-thumb {
        transform: translateX(0px);
        background: linear-gradient(135deg, #f97316, #ea580c);
        box-shadow: 0 2px 8px rgba(249, 115, 22, 0.6);
      }
      .mode-switch-wrap.cool .mode-switch-thumb {
        transform: translateX(28px);
        background: linear-gradient(135deg, #38bdf8, #0284c7);
        box-shadow: 0 2px 8px rgba(56, 189, 248, 0.6);
      }
      .preset-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 8px;
        width: 100%;
        box-sizing: border-box;
        align-items: stretch;
      }
      .preset-btn {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 10px 4px;
        border-radius: 12px;
        background: var(--card-background-color, #202b38);
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
        color: var(--secondary-text-color, #94a3b8);
        cursor: pointer;
        transition: all 0.2s ease;
        gap: 6px;
        min-height: 52px;
        box-sizing: border-box;
      }
      .preset-btn:hover {
        background: rgba(255, 255, 255, 0.08);
        color: var(--primary-text-color, white);
      }
      .preset-btn.active {
        background: var(--primary-color, #0284c7) !important;
        border-color: var(--primary-color, #0284c7) !important;
        color: #ffffff !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
      }
      .preset-btn ha-icon {
        --mdc-icon-size: 22px;
        color: inherit;
      }
      .preset-label {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.2px;
      }
      .priority-segmented {
        display: flex;
        flex-wrap: nowrap;
        overflow-x: auto;
        scrollbar-width: none;
        -ms-overflow-style: none;
        align-items: center;
        gap: 2px;
        background: var(--card-background-color, #202b38);
        padding: 3px;
        border-radius: 9999px;
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.15));
        justify-content: flex-start;
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
      }
      .priority-segmented::-webkit-scrollbar {
        display: none;
      }
      .priority-btn {
        background: transparent;
        border: none;
        color: var(--secondary-text-color, #94a3b8);
        font-size: 10.5px;
        font-weight: 600;
        padding: 4px 5.5px;
        border-radius: 9999px;
        cursor: pointer;
        transition: all 0.2s ease;
        text-align: center;
        flex: 0 0 auto;
        white-space: nowrap;
        letter-spacing: 0;
        text-transform: none;
        line-height: 1.2;
      }
      .priority-btn:hover {
        color: var(--primary-text-color, #ffffff);
        background: rgba(255, 255, 255, 0.08);
      }
      .priority-btn.active {
        color: #ffffff;
        background: #f97316;
        box-shadow: 0 2px 6px rgba(249, 115, 22, 0.4);
      }
      .priority-btn.active.electric {
        background: #38bdf8;
        box-shadow: 0 2px 6px rgba(56, 189, 248, 0.4);
      }
      .priority-btn.active.electric-priority {
        background: #0ea5e9;
        box-shadow: 0 2px 6px rgba(14, 165, 233, 0.4);
      }
      .priority-btn.active.gas-priority {
        background: #fb923c;
        box-shadow: 0 2px 6px rgba(251, 146, 60, 0.4);
      }
      .priority-btn.active.combined {
        background: #fcd34d;
        color: #0f172a;
        box-shadow: 0 2px 6px rgba(252, 211, 77, 0.4);
      }
      .summer-indicator {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.25);
        color: #38bdf8;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.3px;
        height: 28px;
        box-sizing: border-box;
      }
    ` : `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 18px 16px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 12px;
        background: linear-gradient(135deg, rgba(20, 27, 41, 0.88) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
        box-sizing: border-box;
        height: 100%;
        min-height: 96px;
        transition: border-color 0.3s ease, box-shadow 0.3s ease;
      }
      ha-card.cooling-mode {
        border-color: rgba(56, 189, 248, 0.25) !important;
        box-shadow: 0 10px 30px -10px rgba(14, 165, 233, 0.2), inset 0 1px 0 rgba(56, 189, 248, 0.15) !important;
      }
      .header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
        font-size: 11px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1px;
        color: #94a3b8;
      }
      .header-left {
        display: flex;
        align-items: center;
        gap: 6px;
        flex: 1 1 auto;
        min-width: 0;
      }
      .mode-switch-wrap {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        cursor: pointer;
        user-select: none;
        padding: 2px 4px;
        border-radius: 9999px;
        transition: transform 0.2s ease;
        flex-shrink: 0;
      }
      .mode-switch-wrap:hover {
        transform: scale(1.03);
      }
      .mode-switch-wrap:active {
        transform: scale(0.97);
      }
      .mode-switch-label {
        font-size: 11px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        transition: color 0.25s ease;
      }
      .mode-switch-wrap.heat .mode-switch-label {
        color: #fb923c;
        text-shadow: 0 0 10px rgba(249, 115, 22, 0.35);
      }
      .mode-switch-wrap.cool .mode-switch-label {
        color: #38bdf8;
        text-shadow: 0 0 10px rgba(56, 189, 248, 0.35);
      }
      .mode-switch-track {
        position: relative;
        width: 58px;
        height: 28px;
        border-radius: 9999px;
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid rgba(255, 255, 255, 0.14);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 7px;
        box-sizing: border-box;
        transition: all 0.3s ease;
        box-shadow: inset 0 2px 5px rgba(0, 0, 0, 0.5);
      }
      .mode-switch-wrap.heat .mode-switch-track {
        border-color: rgba(249, 115, 22, 0.45);
        background: linear-gradient(90deg, rgba(249, 115, 22, 0.2) 0%, rgba(15, 23, 42, 0.9) 100%);
        box-shadow: 0 0 12px rgba(249, 115, 22, 0.2), inset 0 1px 3px rgba(0, 0, 0, 0.5);
      }
      .mode-switch-wrap.cool .mode-switch-track {
        border-color: rgba(56, 189, 248, 0.45);
        background: linear-gradient(90deg, rgba(15, 23, 42, 0.9) 0%, rgba(56, 189, 248, 0.2) 100%);
        box-shadow: 0 0 12px rgba(56, 189, 248, 0.2), inset 0 1px 3px rgba(0, 0, 0, 0.5);
      }
      .track-icon {
        --mdc-icon-size: 14px;
        z-index: 1;
        transition: opacity 0.25s ease, transform 0.25s ease;
      }
      .track-icon.fire { color: #fb923c; opacity: 0.45; }
      .track-icon.snow { color: #38bdf8; opacity: 0.45; }
      .mode-switch-thumb {
        position: absolute;
        top: 2px;
        left: 2px;
        width: 22px;
        height: 22px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        transition: transform 0.3s cubic-bezier(0.34, 1.56, 0.64, 1), background 0.25s ease, box-shadow 0.25s ease;
        z-index: 2;
      }
      .mode-switch-thumb ha-icon {
        --mdc-icon-size: 14px;
        color: #ffffff;
      }
      .mode-switch-wrap.heat .mode-switch-thumb {
        transform: translateX(0px);
        background: linear-gradient(135deg, #fb923c 0%, #ea580c 100%);
        box-shadow: 0 0 10px rgba(249, 115, 22, 0.8), 0 2px 4px rgba(0, 0, 0, 0.4);
      }
      .mode-switch-wrap.cool .mode-switch-thumb {
        transform: translateX(30px);
        background: linear-gradient(135deg, #38bdf8 0%, #0284c7 100%);
        box-shadow: 0 0 10px rgba(56, 189, 248, 0.8), 0 2px 4px rgba(0, 0, 0, 0.4);
      }
      .preset-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 8px;
        width: 100%;
        box-sizing: border-box;
        align-items: stretch;
      }
      .preset-btn {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 10px 4px;
        border-radius: 14px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.08);
        color: #94a3b8;
        cursor: pointer;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        gap: 6px;
        min-height: 52px;
        box-sizing: border-box;
      }
      .preset-btn:hover {
        background: rgba(255, 255, 255, 0.08);
        color: #ffffff;
        transform: translateY(-2px);
      }
      .preset-btn.active.manual {
        background: rgba(14, 165, 233, 0.2) !important;
        border-color: #38bdf8 !important;
        color: #38bdf8 !important;
        box-shadow: 0 0 15px rgba(56, 189, 248, 0.35) !important;
      }
      .preset-btn.active.eco {
        background: rgba(16, 185, 129, 0.2) !important;
        border-color: #10b981 !important;
        color: #34d399 !important;
        box-shadow: 0 0 15px rgba(16, 185, 129, 0.35) !important;
      }
      .preset-btn.active.comfort {
        background: rgba(245, 158, 11, 0.2) !important;
        border-color: #f59e0b !important;
        color: #fbbf24 !important;
        box-shadow: 0 0 15px rgba(245, 158, 11, 0.35) !important;
      }
      .cooling-mode .preset-btn.active.comfort {
        background: rgba(14, 165, 233, 0.2) !important;
        border-color: #38bdf8 !important;
        color: #38bdf8 !important;
        box-shadow: 0 0 15px rgba(56, 189, 248, 0.35) !important;
      }
      .preset-btn.active.sleep {
        background: rgba(99, 102, 241, 0.2) !important;
        border-color: #6366f1 !important;
        color: #818cf8 !important;
        box-shadow: 0 0 15px rgba(99, 102, 241, 0.35) !important;
      }
      .preset-btn.active.away {
        background: rgba(239, 68, 68, 0.2) !important;
        border-color: #ef4444 !important;
        color: #f87171 !important;
        box-shadow: 0 0 15px rgba(239, 68, 68, 0.35) !important;
      }
      .cooling-mode .preset-btn.active.away {
        background: rgba(100, 116, 139, 0.2) !important;
        border-color: #94a3b8 !important;
        color: #cbd5e1 !important;
        box-shadow: 0 0 15px rgba(100, 116, 139, 0.35) !important;
      }
      .preset-btn ha-icon {
        --mdc-icon-size: 22px;
        color: inherit;
      }
      .preset-label {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.3px;
      }
      .priority-wrap {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        padding-top: 8px;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
      }
      .priority-label {
        font-size: 10px;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #94a3b8;
        white-space: nowrap;
      }
      
      .summer-indicator {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(56, 189, 248, 0.12);
        border: 1px solid rgba(56, 189, 248, 0.25);
        color: #38bdf8;
        padding: 4px 12px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.3px;
        height: 28px;
        box-sizing: border-box;
      }

      .priority-segmented {
        display: flex;
        flex-wrap: nowrap;
        overflow-x: auto;
        scrollbar-width: none;
        -ms-overflow-style: none;
        align-items: center;
        gap: 2px;
        background: rgba(15, 23, 42, 0.7);
        padding: 3px;
        border-radius: 9999px;
        border: 1px solid rgba(255, 255, 255, 0.08);
        justify-content: flex-start;
        width: fit-content;
        max-width: 100%;
        box-sizing: border-box;
      }
      .priority-segmented::-webkit-scrollbar {
        display: none;
      }
      .priority-btn {
        background: transparent;
        border: none;
        color: #94a3b8;
        font-size: 10px;
        font-weight: 700;
        padding: 4px 5.5px;
        border-radius: 9999px;
        cursor: pointer;
        transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
        text-align: center;
        flex: 0 0 auto;
        white-space: nowrap;
        letter-spacing: 0;
        text-transform: none;
        line-height: 1.2;
      }
      .priority-btn:hover {
        color: #ffffff;
        background: rgba(255, 255, 255, 0.08);
      }
      .priority-btn.active {
        color: #ffffff;
        background: #f97316;
        box-shadow: 0 2px 8px rgba(249, 115, 22, 0.4);
      }
      .priority-btn.active.electric {
        background: #38bdf8;
        box-shadow: 0 2px 8px rgba(56, 189, 248, 0.4);
      }
      .priority-btn.active.electric-priority {
        background: #0ea5e9;
        box-shadow: 0 2px 8px rgba(14, 165, 233, 0.4);
      }
      .priority-btn.active.gas-priority {
        background: #fb923c;
        box-shadow: 0 2px 8px rgba(251, 146, 60, 0.4);
      }
      .priority-btn.active.combined {
        background: #fcd34d;
        color: #0f172a;
        box-shadow: 0 2px 8px rgba(252, 211, 77, 0.4);
      }

    `;

    this.shadowRoot.innerHTML = `
      <style>${styleContent}</style>
      <ha-card id="preset-card-container">
        <div class="header">
          <div class="header-left">
            <div class="priority-segmented" id="priority-segmented">
              <button class="priority-btn" data-priority="auto" id="pbtn-auto" title="${getTranslation(this._hass, 'prio_auto_title') || 'Automatico (Surplus solare → Elettrico, altrimenti Gas)'}">Auto</button>
              <button class="priority-btn" data-priority="combined" id="pbtn-combined" title="${getTranslation(this._hass, 'prio_combined_title') || 'Combinato'}">${getTranslation(this._hass, 'prio_combined') || 'Combinato'}</button>
              <button class="priority-btn" data-priority="electric_priority" id="pbtn-electric-priority" title="${getTranslation(this._hass, 'prio_electric_priority_title') || 'Preferenza Elettrica'}">${getTranslation(this._hass, 'prio_electric_priority') || 'Pref. Elettr.'}</button>
              <button class="priority-btn" data-priority="gas_priority" id="pbtn-gas-priority" title="${getTranslation(this._hass, 'prio_gas_priority_title') || 'Preferenza Gas'}">${getTranslation(this._hass, 'prio_gas_priority') || 'Pref. Gas'}</button>
              <button class="priority-btn" data-priority="electric_only" id="pbtn-electric" title="${getTranslation(this._hass, 'prio_electric_title') || 'Solo Elettrico'}">${getTranslation(this._hass, 'prio_electric') || 'Solo Elettr.'}</button>
              <button class="priority-btn" data-priority="gas_only" id="pbtn-gas" title="${getTranslation(this._hass, 'prio_gas_title') || 'Solo Gas'}">${getTranslation(this._hass, 'prio_gas') || 'Solo Gas'}</button>
            </div>
            <div class="summer-indicator" id="summer-indicator" style="display: none;">
              <ha-icon icon="mdi:snowflake" style="--mdc-icon-size: 15px; color: #38bdf8;"></ha-icon>
              <span id="summer-indicator-label">${getTranslation(this._hass, 'electric_cooling') || 'Raffrescamento Elettrico'}</span>
            </div>
          </div>
          <div class="mode-switch-wrap heat" id="btn-mode-toggle" role="switch" aria-checked="false" title="${getTranslation(this._hass, 'toggle_season_title') || 'Commuta Riscaldamento / Raffrescamento'}">
            <span class="mode-switch-label" id="mode-toggle-label">${getTranslation(this._hass, 'master_mode_heat') || 'Caldo'}</span>
            <div class="mode-switch-track">
              <ha-icon class="track-icon fire" icon="mdi:fire"></ha-icon>
              <ha-icon class="track-icon snow" icon="mdi:snowflake"></ha-icon>
              <div class="mode-switch-thumb">
                <ha-icon id="mode-toggle-icon" icon="mdi:fire"></ha-icon>
              </div>
            </div>
          </div>
        </div>
        <div class="preset-grid">
          <div class="preset-btn" data-preset="manual" id="btn-manual">
            <ha-icon icon="mdi:power"></ha-icon>
            <span class="preset-label">${getTranslation(this._hass, 'preset_manual') || 'Manuale'}</span>
          </div>
          <div class="preset-btn" data-preset="eco" id="btn-eco">
            <ha-icon icon="mdi:leaf"></ha-icon>
            <span class="preset-label">${getTranslation(this._hass, 'preset_eco') || 'Eco'}</span>
          </div>
          <div class="preset-btn" data-preset="comfort" id="btn-comfort">
            <ha-icon icon="mdi:sofa"></ha-icon>
            <span class="preset-label">${getTranslation(this._hass, 'preset_comfort') || 'Comfort'}</span>
          </div>
          <div class="preset-btn" data-preset="sleep" id="btn-sleep">
            <ha-icon icon="mdi:bed"></ha-icon>
            <span class="preset-label">${getTranslation(this._hass, 'preset_sleep') || 'Notte'}</span>
          </div>
          <div class="preset-btn" data-preset="away" id="btn-away">
            <ha-icon icon="mdi:car"></ha-icon>
            <span class="preset-label">${getTranslation(this._hass, 'preset_away') || 'Fuori Casa'}</span>
          </div>
        </div>
      </ha-card>
    `;

    const modeBtn = this.shadowRoot.querySelector('#btn-mode-toggle');
    if (modeBtn) {
      modeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.toggleMasterMode();
      });
    }

    const buttons = this.shadowRoot.querySelectorAll('.preset-btn');
    buttons.forEach(btn => {
      btn.addEventListener('click', () => {
        const preset = btn.getAttribute('data-preset');
        this.selectPreset(preset);
      });
    });

    const pBtns = this.shadowRoot.querySelectorAll('.priority-btn');
    pBtns.forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const prio = btn.getAttribute('data-priority');
        this.selectHeatPriority(prio);
      });
    });
  }

  toggleMasterMode() {
    if (!this._hass) return;
    const currentMode = getMasterHVACMode(this._hass);
    const newMode = (currentMode === 'cool') ? 'heat' : 'cool';

    const modeEntity = findMasterOperationModeEntity(this._hass);
    if (modeEntity) {
      this._hass.callService("select", "select_option", {
        entity_id: modeEntity,
        option: newMode
      });
    } else {
      this._hass.callService("multizone_thermostat", "set_master_operation_mode", {
        operation_mode: newMode
      });
    }
  }

  selectHeatPriority(priority) {
    if (!this._hass) return;
    const priorityEntity = typeof findHeatSourcePriorityEntity === 'function' ? findHeatSourcePriorityEntity(this._hass) : null;
    if (!priorityEntity) return;

    this._hass.callService("select", "select_option", {
      entity_id: priorityEntity,
      option: priority
    });
  }

  selectPreset(preset) {
    if (!this._hass) return;
    const entityId = this.presetEntity;
    if (!entityId) return;

    let targetOption = preset;
    if (targetOption === 'none') targetOption = 'manual';

    this._hass.callService("select", "select_option", {
      entity_id: entityId,
      option: targetOption
    });
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;

    // 1. Update Master Mode Toggle (Heat vs Cool)
    const masterMode = getMasterHVACMode(this._hass);
    const isCool = (masterMode === 'cool');

    const card = this.shadowRoot.querySelector('#preset-card-container');
    const modeBtn = this.shadowRoot.querySelector('#btn-mode-toggle');
    const modeIcon = this.shadowRoot.querySelector('#mode-toggle-icon');
    const modeLabel = this.shadowRoot.querySelector('#mode-toggle-label');

    // Dynamic i18n refresh for header labels
    const pAuto = this.shadowRoot.querySelector('#pbtn-auto');
    if (pAuto) {
      pAuto.title = getTranslation(this._hass, 'prio_auto_title') || 'Automatic (Solar surplus → Electric, otherwise Gas)';
    }
    const pCombined = this.shadowRoot.querySelector('#pbtn-combined');
    if (pCombined) {
      pCombined.textContent = getTranslation(this._hass, 'prio_combined') || 'Combined';
      pCombined.title = getTranslation(this._hass, 'prio_combined_title') || 'Combined';
    }
    const pElectricPriority = this.shadowRoot.querySelector('#pbtn-electric-priority');
    if (pElectricPriority) {
      pElectricPriority.textContent = getTranslation(this._hass, 'prio_electric_priority') || 'Elec. First';
      pElectricPriority.title = getTranslation(this._hass, 'prio_electric_priority_title') || 'Electric Priority';
    }
    const pGasPriority = this.shadowRoot.querySelector('#pbtn-gas-priority');
    if (pGasPriority) {
      pGasPriority.textContent = getTranslation(this._hass, 'prio_gas_priority') || 'Gas First';
      pGasPriority.title = getTranslation(this._hass, 'prio_gas_priority_title') || 'Gas Priority';
    }
    const pElectric = this.shadowRoot.querySelector('#pbtn-electric');
    if (pElectric) {
      pElectric.textContent = getTranslation(this._hass, 'prio_electric') || 'Elec. Only';
      pElectric.title = getTranslation(this._hass, 'prio_electric_title') || 'Electric Only';
    }
    const pGas = this.shadowRoot.querySelector('#pbtn-gas');
    if (pGas) {
      pGas.textContent = getTranslation(this._hass, 'prio_gas') || 'Gas Only';
      pGas.title = getTranslation(this._hass, 'prio_gas_title') || 'Gas Only';
    }
    const summerLbl = this.shadowRoot.querySelector('#summer-indicator-label');
    if (summerLbl) summerLbl.textContent = getTranslation(this._hass, 'electric_cooling') || 'Electric Cooling';
    if (modeBtn) modeBtn.title = getTranslation(this._hass, 'toggle_season_title') || 'Switch Heating / Cooling';

    if (card) {
      if (isCool) {
        card.classList.add('cooling-mode');
      } else {
        card.classList.remove('cooling-mode');
      }
    }

    if (modeBtn) {
      modeBtn.setAttribute('aria-checked', isCool ? 'true' : 'false');
      if (isCool) {
        modeBtn.classList.remove('heat');
        modeBtn.classList.add('cool');
        if (modeIcon) {
          modeIcon.icon = "mdi:snowflake";
          modeIcon.style.color = "#38bdf8";
        }
        if (modeLabel) modeLabel.textContent = getTranslation(this._hass, 'master_mode_cool') || 'Freddo';
      } else {
        modeBtn.classList.remove('cool');
        modeBtn.classList.add('heat');
        if (modeIcon) {
          modeIcon.icon = "mdi:fire";
          modeIcon.style.color = "#fb923c";
        }
        if (modeLabel) modeLabel.textContent = getTranslation(this._hass, 'master_mode_heat') || 'Caldo';
      }
    }

    // 2. Update Heat Source Priority Selector in Header
    const prioritySegmented = this.shadowRoot.querySelector('#priority-segmented');
    const summerIndicator = this.shadowRoot.querySelector('#summer-indicator');
    if (prioritySegmented && summerIndicator) {
      if (isCool) {
        prioritySegmented.style.display = 'none';
        summerIndicator.style.display = 'inline-flex';
      } else {
        prioritySegmented.style.display = 'flex';
        summerIndicator.style.display = 'none';

        const priorityEntity = typeof findHeatSourcePriorityEntity === 'function' ? findHeatSourcePriorityEntity(this._hass) : null;
        let currentPriority = 'auto';
        if (priorityEntity && this._hass.states[priorityEntity]) {
          currentPriority = this._hass.states[priorityEntity].state;
        }
        if (currentPriority === 'hybrid') currentPriority = 'auto';

        const pBtns = this.shadowRoot.querySelectorAll('.priority-btn');
        pBtns.forEach(btn => {
          const prio = btn.getAttribute('data-priority');
          btn.classList.remove('active', 'electric', 'electric-priority', 'gas-priority', 'combined');
          if (prio === currentPriority) {
            btn.classList.add('active');
            if (prio === 'electric_only') btn.classList.add('electric');
            else if (prio === 'electric_priority') btn.classList.add('electric-priority');
            else if (prio === 'gas_priority') btn.classList.add('gas-priority');
            else if (prio === 'combined') btn.classList.add('combined');
          }
        });
      }
    }

    // 2. Update Active Preset
    const entityId = this.presetEntity;
    if (!entityId) return;

    const stateObj = this._hass.states[entityId];
    if (!stateObj) return;

    const currentPreset = stateObj.state;
    const buttons = this.shadowRoot.querySelectorAll('.preset-btn');
    buttons.forEach(btn => {
      const preset = btn.getAttribute('data-preset');
      const isActive = (preset === currentPreset) || (preset === 'manual' && (currentPreset === 'none' || currentPreset === 'manual'));
      if (isActive) {
        btn.classList.add('active');
        btn.classList.add(preset);
      } else {
        btn.classList.remove('active');
        btn.classList.remove(preset);
      }
    });
  }
}

class MultizoneThermostatPresetCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  setConfig(config) {
    this._config = config;
    this.render();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._rendered) {
      this.render();
      this._rendered = true;
    }
  }

  disconnectedCallback() {
    if (this._discoverTimer) {
      clearTimeout(this._discoverTimer);
      this._discoverTimer = null;
    }
  }

  configChanged(newConfig) {
    const event = new Event("config-changed", {
      bubbles: true,
      composed: true
    });
    event.detail = { config: newConfig };
    this.dispatchEvent(event);
  }

  render() {
    if (!this._config) return;
    
    // Only build DOM once, then just update values
    if (this.shadowRoot.querySelector('.editor-container')) {
        // Update existing input values
        const titleInput = this.shadowRoot.querySelector('#title-input');
        if (titleInput && titleInput.value !== (this._config.title || '')) {
            titleInput.value = this._config.title || '';
        }
        return;
    }

    if (!this._hass) return;
    const config = this._config || {};
    
    // Auto-discover preset entity if not configured
    let currentEntity = config.entity;
    if (!currentEntity) {
      currentEntity = findPresetEntity(this._hass) || '';
      if (currentEntity) {
        // Defer the config change slightly to let the editor finish rendering
        if (this._discoverTimer) clearTimeout(this._discoverTimer);
        this._discoverTimer = setTimeout(() => {
          this._discoverTimer = null;
          this._config = { ...this._config, entity: currentEntity };
          this.configChanged(this._config);
        }, 100);
      }
    }

    if (this.shadowRoot.hasChildNodes()) {
      this.shadowRoot.innerHTML = '';
    }

    const container = document.createElement('div');
    container.className = 'card-config editor-container';

    // Title Row
    const titleRow = document.createElement('div');
    titleRow.className = 'form-row';
    const titleLabel = document.createElement('label');
    titleLabel.textContent = getTranslation(this._hass, 'edit_title');
    titleLabel.style.display = 'block';
    titleLabel.style.marginBottom = '8px';
    const titleInput = document.createElement('input');
    titleInput.id = 'title-input';
    titleInput.type = 'text';
    titleInput.value = config.title || '';
    titleInput.style.width = '100%';
    titleInput.style.padding = '8px';
    titleInput.style.boxSizing = 'border-box';
    titleInput.addEventListener('input', (e) => {
      if (!this._config) return;
      this._config = { ...this._config, title: e.target.value };
      this.configChanged(this._config);
    });
    titleRow.appendChild(titleLabel);
    titleRow.appendChild(titleInput);
    container.appendChild(titleRow);

    // Entity Row
    const entityRow = document.createElement('div');
    entityRow.className = 'form-row';
    entityRow.style.marginTop = '16px';
    const entityLabel = document.createElement('label');
    entityLabel.textContent = getTranslation(this._hass, 'edit_preset');
    const entityPicker = document.createElement('ha-entity-picker');
    entityPicker.includeDomains = ['select'];
    entityPicker.value = config.entity || '';
    entityPicker.hass = this._hass;
    entityPicker.addEventListener('value-changed', (e) => {
      if (!this._config) return;
      this._config = { ...this._config, entity: e.detail.value };
      this.configChanged(this._config);
    });
    
    entityRow.appendChild(entityLabel);
    entityRow.appendChild(entityPicker);
    container.appendChild(entityRow);

    this.shadowRoot.appendChild(container);
  }
}

// Define elements safely to avoid "already been used" errors on hot-reloads
if (!customElements.get("multizone-thermostat-button-card")) {
  customElements.define("multizone-thermostat-button-card", MultizoneThermostatButtonCard);
}
if (!customElements.get("multizone-thermostat-dial-card")) {
  customElements.define("multizone-thermostat-dial-card", MultizoneThermostatDialCard);
}
if (!customElements.get("multizone-thermostat-status-card")) {
  customElements.define("multizone-thermostat-status-card", MultizoneThermostatStatusCard);
}
if (!customElements.get("multizone-thermostat-card-editor")) {
  customElements.define("multizone-thermostat-card-editor", MultizoneThermostatCardEditor);
}
if (!customElements.get("multizone-thermostat-preset-card")) {
  customElements.define("multizone-thermostat-preset-card", MultizoneThermostatPresetCard);
}
if (!customElements.get("multizone-thermostat-preset-card-editor")) {
  customElements.define("multizone-thermostat-preset-card-editor", MultizoneThermostatPresetCardEditor);
}

/* ==================== SPACER CARD ==================== */
class MultizoneThermostatSpacer extends HTMLElement {
  setConfig(config) {}
  set hass(hass) {}
}

if (!customElements.get("multizone-thermostat-spacer")) {
  customElements.define("multizone-thermostat-spacer", MultizoneThermostatSpacer);
}

/* ==================== HEALTH SUMMARY CARD ==================== */
/* ==================== SCHEDULE SUMMARY NAVIGATION BUTTON CARD ==================== */

let _mzStandaloneKeyHandler = null;

function closeMzStandaloneModal() {
  const existing = document.getElementById('mz-standalone-nav-overlay');
  if (existing) {
    existing.remove();
  }
  if (_mzStandaloneKeyHandler) {
    window.removeEventListener('keydown', _mzStandaloneKeyHandler);
    _mzStandaloneKeyHandler = null;
  }
}

function getGlobalHass() {
  if (window.hass) return window.hass;
  try {
    const ha = document.querySelector('home-assistant');
    if (ha && ha.hass) return ha.hass;
  } catch (e) {}
  try {
    const grid = document.querySelector('multizone-thermostat-responsive-grid') || document.querySelector('multizone-thermostat-nav-card');
    if (grid && grid._hass) return grid._hass;
  } catch (e) {}
  return null;
}

function openMzStandaloneModal(type, hass) {
  closeMzStandaloneModal();
  const effectiveHass = hass || getGlobalHass();

  const overlay = document.createElement('div');
  overlay.id = 'mz-standalone-nav-overlay';
  overlay.style.cssText = [
    'position: fixed',
    'inset: 0',
    'z-index: 999999',
    'background: rgba(10, 15, 29, 0.90)',
    'backdrop-filter: blur(12px)',
    '-webkit-backdrop-filter: blur(12px)',
    'overflow-y: auto',
    'padding: 24px 16px',
    'box-sizing: border-box',
    'display: flex',
    'flex-direction: column',
    'align-items: center'
  ].join(';');

  const wrapper = document.createElement('div');
  wrapper.style.cssText = 'width: 100%; max-width: 1200px; margin: 0 auto; box-sizing: border-box;';

  const topBar = document.createElement('div');
  topBar.style.cssText = 'display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; padding: 0 4px;';

  const titleEl = document.createElement('div');
  titleEl.style.cssText = 'font-size: 1.2rem; font-weight: 700; color: #ffffff; display: flex; align-items: center; gap: 10px;';
  titleEl.innerHTML = type === 'scheduler'
    ? `<ha-icon icon="mdi:calendar-clock" style="color:#38bdf8;"></ha-icon> <span>${escapeHtml(getTranslation(hass, 'sched_modal_title') || 'Weekly Schedule')}</span>`
    : (type === 'telemetry'
      ? `<ha-icon icon="mdi:chart-areaspline" style="color:#38bdf8;"></ha-icon> <span>${escapeHtml(getTranslation(hass, 'tel_title') || 'Telemetry & Charts')}</span>`
      : `<ha-icon icon="mdi:chart-box-outline" style="color:#10b981;"></ha-icon> <span>${escapeHtml(getTranslation(hass, 'diag_modal_title') || 'Plant & Diagnostics')}</span>`);

  const closeBtn = document.createElement('button');
  closeBtn.textContent = `✕ ${getTranslation(hass, 'close_btn') || 'Close'}`;
  closeBtn.style.cssText = [
    'background: rgba(255, 255, 255, 0.14)',
    'color: #ffffff',
    'border: 1px solid rgba(255, 255, 255, 0.25)',
    'border-radius: 10px',
    'padding: 8px 18px',
    'font-size: 0.95rem',
    'font-weight: 600',
    'cursor: pointer',
    'transition: background 0.2s ease'
  ].join(';');
  closeBtn.onmouseover = () => { closeBtn.style.background = 'rgba(255, 255, 255, 0.25)'; };
  closeBtn.onmouseout = () => { closeBtn.style.background = 'rgba(255, 255, 255, 0.14)'; };

  const dismissModal = () => {
    closeMzStandaloneModal();
  };

  _mzStandaloneKeyHandler = (e) => {
    if (e.key === 'Escape') dismissModal();
  };
  window.addEventListener('keydown', _mzStandaloneKeyHandler);
  closeBtn.addEventListener('click', dismissModal);

  topBar.appendChild(titleEl);
  topBar.appendChild(closeBtn);
  wrapper.appendChild(topBar);

  let innerCard;
  if (type === 'scheduler') {
    innerCard = document.createElement('multizone-thermostat-scheduler-card');
  } else if (type === 'telemetry') {
    innerCard = document.createElement('multizone-thermostat-telemetry-card');
  } else {
    innerCard = document.createElement('multizone-thermostat-plant-card');
  }
  if (typeof innerCard.setConfig === 'function') {
    innerCard.setConfig({ border_radius: '16px', is_modal: (type === 'telemetry') });
  }
  if (effectiveHass) {
    innerCard.hass = effectiveHass;
  }
  wrapper.appendChild(innerCard);
  overlay.appendChild(wrapper);

  overlay.addEventListener('click', (e) => {
    if (e.target === overlay) dismissModal();
  });

  document.body.appendChild(overlay);
}

function findLovelaceConfig(el) {
  let node = el;
  while (node) {
    if (node.lovelace && node.lovelace.config && Array.isArray(node.lovelace.config.views)) {
      return node.lovelace.config;
    }
    if (node.config && Array.isArray(node.config.views)) {
      return node.config;
    }
    node = node.parentNode || node.host || null;
  }
  try {
    const ha = document.querySelector('home-assistant');
    const main = ha && ha.shadowRoot && ha.shadowRoot.querySelector('home-assistant-main');
    const resolver = main && main.shadowRoot && main.shadowRoot.querySelector('partial-panel-resolver, ha-panel-lovelace');
    const panel = resolver && (resolver.tagName === 'HA-PANEL-LOVELACE' ? resolver : (resolver.shadowRoot && resolver.shadowRoot.querySelector('ha-panel-lovelace')));
    if (panel && panel.lovelace && panel.lovelace.config && Array.isArray(panel.lovelace.config.views)) {
      return panel.lovelace.config;
    }
  } catch (e) {}
  return null;
}

function haNavigate(node, path) {
  if (!path) return;
  // 1. Dispatch hass-action (official Lovelace action handler)
  try {
    const actionEv = new CustomEvent('hass-action', {
      detail: {
        config: {
          tap_action: {
            action: 'navigate',
            navigation_path: path
          }
        },
        action: 'tap'
      },
      bubbles: true,
      composed: true
    });
    (node || document.body).dispatchEvent(actionEv);
  } catch (e) {}

  // 2. Dispatch hass-navigate (Lovelace router event)
  try {
    const navEv = new CustomEvent('hass-navigate', {
      detail: { path: path },
      bubbles: true,
      composed: true
    });
    (node || document.body).dispatchEvent(navEv);
  } catch (e) {}

  // 3. Low-level history API and location-changed event (standard HA navigate.ts)
  try {
    if (window.location.pathname !== path) {
      window.history.pushState(null, '', path);
      const locEv = new CustomEvent('location-changed', {
        detail: { replace: false },
        bubbles: true,
        composed: true
      });
      (node || window).dispatchEvent(locEv);
      window.dispatchEvent(new CustomEvent('location-changed'));
    }
  } catch (e) {}
}

function navigateOrFallbackModal(hostEl, targetPath, onFallback) {
  let normalizedPath = targetPath || 'programmazione';
  if (normalizedPath === 'schedulatore') normalizedPath = 'programmazione';

  // 1. Resolve dashboard base and target fullPath
  const parts = window.location.pathname.split('/').filter(Boolean);
  const dashboardBase = parts.length > 0 ? `/${parts[0]}` : '/lovelace';
  let fullPath = normalizedPath.startsWith('/') 
    ? normalizedPath 
    : `${dashboardBase}/${normalizedPath}`;

  const llConfig = findLovelaceConfig(hostEl);
  let hasMatchingView = false;

  if (llConfig && Array.isArray(llConfig.views)) {
    const matchedView = llConfig.views.find((v, idx) => {
      const p = (v.path !== undefined && v.path !== null && v.path !== '') ? String(v.path) : String(idx);
      if (p.toLowerCase() === normalizedPath.toLowerCase() || (normalizedPath === 'programmazione' && p.toLowerCase() === 'schedulatore')) {
        fullPath = `${dashboardBase}/${p}`;
        return true;
      }
      const stratType = (v.strategy && v.strategy.type) ? String(v.strategy.type) : '';
      if ((normalizedPath === 'programmazione' || normalizedPath === 'schedulatore') && stratType.includes('multizone-thermostat-scheduler')) {
        fullPath = `${dashboardBase}/${p}`;
        return true;
      }
      if (normalizedPath === 'diagnostica' && stratType.includes('multizone-thermostat-diagnostics')) {
        fullPath = `${dashboardBase}/${p}`;
        return true;
      }
      if ((normalizedPath === 'telemetria' || normalizedPath === 'telemetry') && stratType.includes('multizone-thermostat-telemetry')) {
        fullPath = `${dashboardBase}/${p}`;
        return true;
      }
      return false;
    });

    if (matchedView) {
      hasMatchingView = true;
    } else {
      // Lovelace config exists but does not contain target view: open fallback modal immediately
      if (typeof onFallback === 'function') {
        onFallback();
        return;
      }
    }
  }

  // 2. Perform navigation
  const initialPath = window.location.pathname;
  haNavigate(hostEl, fullPath);

  // 3. Fallback verification: if path hasn't changed after 150ms and fallback is provided
  setTimeout(() => {
    if (window.location.pathname === initialPath && window.location.pathname !== fullPath) {
      if (typeof onFallback === 'function') {
        onFallback();
      }
    }
  }, 150);
}

function navigateToLovelaceView(viewSlug) {
  const type = (viewSlug === 'programmazione' || viewSlug === 'schedulatore')
    ? 'scheduler'
    : ((viewSlug === 'telemetria' || viewSlug === 'telemetry') ? 'telemetry' : 'diagnostics');
  navigateOrFallbackModal(document.body, viewSlug, () => openMzStandaloneModal(type, null));
}

/* ==================== SUMMARY NAVIGATION CARDS ==================== */
class MultizoneThermostatScheduleSummaryCard extends HTMLElement {
  getCardSize() { return 3; }
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  connectedCallback() {
    this._styleListener = () => {
      this.renderStructure();
      this.updateCard();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
  }

  getEffectiveStyle() {
    return getActiveMzCardStyle();
  }

  set hass(hass) {
    this._hass = hass;
    this.updateCard();
  }

  setConfig(config) {
    this._config = config || {};
    if (!this._rendered) this.renderStructure();
    this.updateCard();
  }

  renderStructure() {
    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    const isClassic = (this.getEffectiveStyle() === 'classic');

    const styleContent = isClassic ? `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 14px 10px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
        border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(255, 255, 255, 0.12))) !important;
        box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.2)) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        color: var(--primary-text-color, white);
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        min-height: 96px;
        cursor: pointer;
        transition: all 0.2s ease;
        box-sizing: border-box;
      }
      ha-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
      }
      .badge-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        gap: 4px;
        width: 100%;
      }
      .icon-box {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: var(--secondary-background-color, rgba(255, 255, 255, 0.06));
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
        display: flex;
        align-items: center;
        justify-content: center;
        color: var(--primary-color, #0284c7);
      }
      .icon-box ha-icon { --mdc-icon-size: 20px; }
      .badge-title {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.2px;
        color: var(--primary-text-color, #ffffff);
      }
      .badge-pill {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 6px;
        border-radius: 6px;
        font-size: 9px;
        font-weight: 600;
        background: rgba(255, 255, 255, 0.06);
        color: var(--secondary-text-color, #94a3b8);
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.1));
      }
      .badge-dot {
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: currentColor;
      }
    ` : `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 14px 10px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        background: linear-gradient(135deg, rgba(20, 27, 41, 0.88) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        min-height: 96px;
        cursor: pointer;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        box-sizing: border-box;
      }
      ha-card:hover {
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
      }
      .badge-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        gap: 5px;
        width: 100%;
      }
      .icon-box {
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.1);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #94a3b8;
        transition: transform 0.2s ease;
      }
      ha-card:hover .icon-box {
        transform: scale(1.08);
      }
      .icon-box ha-icon { --mdc-icon-size: 20px; }
      .badge-title {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.2px;
        color: #ffffff;
      }
      .badge-pill {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 7px;
        border-radius: 9999px;
        font-size: 9px;
        font-weight: 700;
        letter-spacing: 0.2px;
        text-transform: uppercase;
        background: rgba(148, 163, 184, 0.12);
        color: #94a3b8;
        border: 1px solid rgba(148, 163, 184, 0.25);
      }
      .badge-dot {
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: currentColor;
        box-shadow: 0 0 4px currentColor;
      }
    `;

    this.shadowRoot.innerHTML = `
      <style>${styleContent}</style>
      <ha-card id="card">
        <div class="badge-content">
          <div class="icon-box" id="icon-box">
            <ha-icon icon="mdi:calendar-clock"></ha-icon>
          </div>
          <div class="badge-title" id="sched-badge-title">${getTranslation(this._hass, 'sched_nav_title') || 'Scheduling'}</div>
          <div class="badge-pill" id="pill">
            <span class="badge-dot" id="dot"></span>
            <span id="label">In Pausa</span>
          </div>
        </div>
      </ha-card>
    `;

    const card = this.shadowRoot.getElementById('card');
    const handleSchedClick = (e) => {
      if (e) e.stopPropagation();
      const targetPath = (this._config && this._config.navigation_path) ? this._config.navigation_path : 'programmazione';
      navigateOrFallbackModal(this, targetPath, () => openMzStandaloneModal('scheduler', this._hass));
    };

    if (card) {
      card.addEventListener('click', handleSchedClick);
    }
    this.style.cursor = 'pointer';
    this.onclick = handleSchedClick;

    this._rendered = true;
  }

  updateCard() {
    if (!this._hass || !this._rendered) return;
    const titleEl = this.shadowRoot.getElementById('sched-badge-title');
    if (titleEl) titleEl.textContent = getTranslation(this._hass, 'sched_nav_title') || 'Scheduling';
    const pill = this.shadowRoot.getElementById('pill');
    const label = this.shadowRoot.getElementById('label');
    const dot = this.shadowRoot.getElementById('dot');

    const profileEntityId = Object.keys(this._hass.states).find(k =>
      k.startsWith('select.') && (
        k.includes('schedule_profile') ||
        k.includes('active_profile') ||
        k.includes('profilo_programmazione')
      )
    );
    const profileState = profileEntityId ? this._hass.states[profileEntityId] : null;
    const activeProfile = profileState ? profileState.state : 'standard';

    if (activeProfile && activeProfile !== 'none') {
      const name = activeProfile.charAt(0).toUpperCase() + activeProfile.slice(1);
      label.textContent = name;
      pill.style.background = 'rgba(56, 189, 248, 0.15)';
      pill.style.color = '#38bdf8';
      pill.style.borderColor = 'rgba(56, 189, 248, 0.35)';
      if (dot) dot.style.background = '#38bdf8';
    } else {
      label.textContent = 'In Pausa';
      pill.style.background = 'rgba(148, 163, 184, 0.12)';
      pill.style.color = '#94a3b8';
      pill.style.borderColor = 'rgba(148, 163, 184, 0.25)';
      if (dot) dot.style.background = '#94a3b8';
    }
  }
}

if (!customElements.get("multizone-thermostat-schedule-summary-card")) {
  customElements.define("multizone-thermostat-schedule-summary-card", MultizoneThermostatScheduleSummaryCard);
}

class MultizoneThermostatHealthSummaryCard extends HTMLElement {
  getCardSize() { return 3; }
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  connectedCallback() {
    this._styleListener = () => {
      this.renderStructure();
      this.updateCard();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
  }

  getEffectiveStyle() {
    return getActiveMzCardStyle();
  }

  set hass(hass) {
    this._hass = hass;
    this.updateCard();
  }

  setConfig(config) {
    this._config = config || {};
    if (!this._rendered) this.renderStructure();
    this.updateCard();
  }

  renderStructure() {
    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    const isClassic = (this.getEffectiveStyle() === 'classic');

    const styleContent = isClassic ? `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 14px 10px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
        border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color, rgba(255, 255, 255, 0.12))) !important;
        box-shadow: var(--ha-card-box-shadow, 0 2px 8px rgba(0, 0, 0, 0.2)) !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        color: var(--primary-text-color, white);
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        min-height: 96px;
        cursor: pointer;
        transition: all 0.2s ease;
        box-sizing: border-box;
      }
      ha-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3) !important;
      }
      .badge-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        gap: 4px;
        width: 100%;
      }
      .icon-box {
        width: 36px;
        height: 36px;
        border-radius: 10px;
        background: var(--secondary-background-color, rgba(255, 255, 255, 0.06));
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12));
        display: flex;
        align-items: center;
        justify-content: center;
        color: #10b981;
      }
      .icon-box ha-icon { --mdc-icon-size: 20px; }
      .badge-title {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.2px;
        color: var(--primary-text-color, #ffffff);
      }
      .badge-pill {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 6px;
        border-radius: 6px;
        font-size: 9px;
        font-weight: 600;
        background: rgba(16, 185, 129, 0.12);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.25);
      }
      .badge-dot {
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: currentColor;
      }
    ` : `
      :host {
        display: block;
        height: 100%;
        box-sizing: border-box;
      }
      ha-card {
        padding: 14px 10px;
        border-radius: ${radius} !important;
        overflow: hidden !important;
        background: linear-gradient(135deg, rgba(20, 27, 41, 0.88) 0%, rgba(15, 23, 42, 0.94) 100%) !important;
        backdrop-filter: blur(20px) !important;
        -webkit-backdrop-filter: blur(20px) !important;
        border: 1px solid rgba(255, 255, 255, 0.08) !important;
        box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(255, 255, 255, 0.08) !important;
        color: white;
        display: flex;
        align-items: center;
        justify-content: center;
        height: 100%;
        min-height: 96px;
        cursor: pointer;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        box-sizing: border-box;
      }
      ha-card:hover {
        transform: translateY(-2px);
        border-color: rgba(255, 255, 255, 0.16) !important;
        box-shadow: 0 16px 40px -10px rgba(0, 0, 0, 0.7), inset 0 1px 0 rgba(255, 255, 255, 0.12) !important;
      }
      .badge-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        gap: 5px;
        width: 100%;
      }
      .icon-box {
        width: 38px;
        height: 38px;
        border-radius: 12px;
        background: rgba(16, 185, 129, 0.12);
        border: 1px solid rgba(16, 185, 129, 0.25);
        display: flex;
        align-items: center;
        justify-content: center;
        color: #10b981;
        transition: transform 0.2s ease;
      }
      ha-card:hover .icon-box {
        transform: scale(1.08);
      }
      .icon-box ha-icon { --mdc-icon-size: 20px; }
      .badge-title {
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.2px;
        color: #ffffff;
      }
      .badge-pill {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        padding: 2px 7px;
        border-radius: 9999px;
        font-size: 9px;
        font-weight: 700;
        letter-spacing: 0.2px;
        text-transform: uppercase;
        background: rgba(16, 185, 129, 0.15);
        color: #10b981;
        border: 1px solid rgba(16, 185, 129, 0.35);
      }
      .badge-dot {
        width: 4px;
        height: 4px;
        border-radius: 50%;
        background: currentColor;
        box-shadow: 0 0 4px currentColor;
      }
    `;

    this.shadowRoot.innerHTML = `
      <style>${styleContent}</style>
      <ha-card id="card">
        <div class="badge-content">
          <div class="icon-box" id="icon-box">
            <ha-icon icon="mdi:shield-check"></ha-icon>
          </div>
          <div class="badge-title" id="diag-badge-title">${getTranslation(this._hass, 'diag_nav_title') || 'Diagnostics'}</div>
          <div class="badge-pill" id="pill">
            <span class="badge-dot" id="dot"></span>
            <span id="label">${getTranslation(this._hass, 'system_ok') || 'System OK'}</span>
          </div>
        </div>
      </ha-card>
    `;

    const card = this.shadowRoot.getElementById('card');
    const handleHealthClick = (e) => {
      if (e) e.stopPropagation();
      const targetPath = (this._config && this._config.navigation_path) ? this._config.navigation_path : 'diagnostica';
      navigateOrFallbackModal(this, targetPath, () => openMzStandaloneModal('diagnostics', this._hass));
    };

    if (card) {
      card.addEventListener('click', handleHealthClick);
    }
    this.style.cursor = 'pointer';
    this.onclick = handleHealthClick;

    this._rendered = true;
  }

  updateCard() {
    if (!this._hass || !this._rendered) return;
    const titleEl = this.shadowRoot.getElementById('diag-badge-title');
    if (titleEl) titleEl.textContent = getTranslation(this._hass, 'diag_nav_title') || 'Diagnostics';
    const pill = this.shadowRoot.getElementById('pill');
    const label = this.shadowRoot.getElementById('label');
    const dot = this.shadowRoot.getElementById('dot');
    const iconBox = this.shadowRoot.getElementById('icon-box');

    const errSensors = Object.keys(this._hass.states).filter(k =>
      k.startsWith('binary_sensor.') && (
        k.includes('plant_anomaly') ||
        k.includes('anomaly_detected') ||
        k.includes('anomalia_impianto')
      )
    );
    let hasAnomaly = false;
    for (const sid of errSensors) {
      if (this._hass.states[sid]?.state === 'on') {
        hasAnomaly = true;
        break;
      }
    }

    if (hasAnomaly) {
      label.textContent = getTranslation(this._hass, 'fault_detected') || 'Alert';
      pill.style.background = 'rgba(239, 68, 68, 0.18)';
      pill.style.color = '#ef4444';
      pill.style.borderColor = 'rgba(239, 68, 68, 0.4)';
      if (dot) dot.style.background = '#ef4444';
      if (iconBox) iconBox.style.color = '#ef4444';
    } else {
      label.textContent = getTranslation(this._hass, 'system_ok') || 'System OK';
      pill.style.background = 'rgba(16, 185, 129, 0.15)';
      pill.style.color = '#10b981';
      pill.style.borderColor = 'rgba(16, 185, 129, 0.35)';
      if (dot) dot.style.background = '#10b981';
      if (iconBox) iconBox.style.color = '#10b981';
    }
  }
}

if (!customElements.get("multizone-thermostat-health-summary-card")) {
  customElements.define("multizone-thermostat-health-summary-card", MultizoneThermostatHealthSummaryCard);
}

class MultizoneThermostatNavCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._schedCard = null;
    this._healthCard = null;
    this._rendered = false;
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
    if (!this._rendered) {
      this.render();
    }
  }

  getCardSize() {
    return 3;
  }

  set hass(hass) {
    this._hass = hass;
    if (this._schedCard) {
      this._schedCard.hass = hass;
    }
    if (this._healthCard) {
      this._healthCard.hass = hass;
    }
  }

  render() {
    const radius = (this._config && this._config.border_radius) ? this._config.border_radius : '20px';
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          height: 100%;
          box-sizing: border-box;
        }
        .nav-container {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 12px;
          height: 100%;
          box-sizing: border-box;
        }
        .nav-container > * {
          min-width: 0;
          height: 100%;
        }
      </style>
      <div class="nav-container" id="nav-container"></div>
    `;

    const container = this.shadowRoot.getElementById('nav-container');

    this._schedCard = document.createElement('multizone-thermostat-schedule-summary-card');
    if (typeof this._schedCard.setConfig === 'function') {
      this._schedCard.setConfig({
        border_radius: radius,
        navigation_path: (this._config && (this._config.scheduler_path || this._config.navigation_path)) || 'programmazione'
      });
    }
    if (this._hass) {
      this._schedCard.hass = this._hass;
    }
    this._schedCard.style.cursor = 'pointer';
    this._schedCard.addEventListener('click', (e) => {
      e.stopPropagation();
      navigateOrFallbackModal(this._schedCard, 'programmazione', () => openMzStandaloneModal('scheduler', this._hass));
    });

    this._healthCard = document.createElement('multizone-thermostat-health-summary-card');
    if (typeof this._healthCard.setConfig === 'function') {
      this._healthCard.setConfig({
        border_radius: radius,
        navigation_path: (this._config && (this._config.diagnostics_path || this._config.navigation_path)) || 'diagnostica'
      });
    }
    if (this._hass) {
      this._healthCard.hass = this._hass;
    }
    this._healthCard.style.cursor = 'pointer';
    this._healthCard.addEventListener('click', (e) => {
      e.stopPropagation();
      navigateOrFallbackModal(this._healthCard, 'diagnostica', () => openMzStandaloneModal('diagnostics', this._hass));
    });

    container.appendChild(this._schedCard);
    container.appendChild(this._healthCard);
    this._rendered = true;
  }
}

if (!customElements.get("multizone-thermostat-nav-card")) {
  customElements.define("multizone-thermostat-nav-card", MultizoneThermostatNavCard);
}


/* ==================== RESPONSIVE GRID CARD ==================== */
class MultizoneThermostatResponsiveGrid extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._cardElements = [];
    this._rendered = false;
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
    this.render();
  }

  getCardSize() {
    return 6;
  }

  set hass(hass) {
    this._hass = hass;
    const switcher = this.shadowRoot.querySelector('multizone-thermostat-style-switcher');
    if (switcher) {
      try { switcher.hass = hass; } catch (e) {}
    }
    if (this._cardElements && this._cardElements.length > 0) {
      for (const el of this._cardElements) {
        try {
          el.hass = hass;
        } catch (e) {}
      }
    }
  }

  async render() {
    const columns = parseInt(this._config.columns, 10) || 3;
    const cards = this._config.cards || [];
    const sectionTitle = this._config.section_title || '';
    const sectionSubtitle = this._config.section_subtitle || '';
    const sectionIcon = this._config.section_icon || 'mdi:thermometer-lines';
    const sectionAccent = this._config.section_accent || 'purple';
    const hideStyleSwitcher = Boolean(this._config.hide_style_switcher);

    const accentPalette = sectionAccent === 'purple'
      ? {
          bg: 'rgba(139, 92, 246, 0.16)',
          color: '#c4b5fd',
          border: 'rgba(139, 92, 246, 0.32)',
          line: 'rgba(139, 92, 246, 0.35)',
        }
      : {
          bg: 'rgba(56, 189, 248, 0.16)',
          color: '#7dd3fc',
          border: 'rgba(56, 189, 248, 0.32)',
          line: 'rgba(56, 189, 248, 0.35)',
        };

    const headerHtml = sectionTitle ? `
      <div class="section-header">
        <div class="section-icon">
          <ha-icon icon="${escapeHtml(sectionIcon)}"></ha-icon>
        </div>
        <div class="section-meta">
          <div class="section-title-row">
            <span class="section-title">${escapeHtml(sectionTitle)}</span>
            <span class="section-count">${cards.length}</span>
          </div>
          ${sectionSubtitle ? `<div class="section-subtitle">${escapeHtml(sectionSubtitle)}</div>` : ''}
        </div>
        <div class="section-divider"></div>
      </div>
    ` : '';

    const switcherHtml = hideStyleSwitcher
      ? ''
      : '<multizone-thermostat-style-switcher></multizone-thermostat-style-switcher>';

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          width: 100%;
          box-sizing: border-box;
          position: relative;
        }
        .section-header {
          display: flex;
          align-items: center;
          gap: 10px;
          margin: 16px 0 10px 0;
          padding: 0 2px;
        }
        .section-icon {
          width: 32px;
          height: 32px;
          border-radius: 10px;
          background: ${accentPalette.bg};
          border: 1px solid ${accentPalette.border};
          color: ${accentPalette.color};
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .section-icon ha-icon {
          --mdc-icon-size: 18px;
          color: inherit;
        }
        .section-meta {
          display: flex;
          flex-direction: column;
          gap: 2px;
          min-width: 0;
        }
        .section-title-row {
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .section-title {
          font-size: 13px;
          font-weight: 800;
          text-transform: uppercase;
          letter-spacing: 0.7px;
          color: var(--primary-text-color, #f1f5f9);
          white-space: nowrap;
        }
        .section-count {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          min-width: 20px;
          height: 18px;
          padding: 0 6px;
          border-radius: 9999px;
          font-size: 10.5px;
          font-weight: 700;
          background: ${accentPalette.bg};
          border: 1px solid ${accentPalette.border};
          color: ${accentPalette.color};
          box-sizing: border-box;
        }
        .section-subtitle {
          font-size: 11.5px;
          color: var(--secondary-text-color, #94a3b8);
          line-height: 1.2;
        }
        .section-divider {
          flex: 1;
          height: 1px;
          background: linear-gradient(90deg, ${accentPalette.line}, transparent);
          min-width: 16px;
        }
        .responsive-grid {
          display: grid;
          grid-template-columns: repeat(${columns}, minmax(0, 1fr));
          gap: 12px;
          width: 100%;
          box-sizing: border-box;
          margin-bottom: 12px;
        }
        @media (max-width: 1024px) and (min-width: 769px) {
          .responsive-grid {
            grid-template-columns: repeat(${Math.min(columns, 2)}, minmax(0, 1fr));
          }
        }
        @media (max-width: 768px) {
          .responsive-grid {
            grid-template-columns: 1fr !important;
            gap: 12px;
          }
        }
      </style>
      ${headerHtml}
      <div class="responsive-grid" id="grid"></div>
      ${switcherHtml}
    `;

    const grid = this.shadowRoot.getElementById('grid');
    this._cardElements = [];

    let helpers = window.cardHelpers;
    if (!helpers && window.loadCardHelpers) {
      try {
        helpers = await window.loadCardHelpers();
        window.cardHelpers = helpers;
      } catch (e) {
        console.warn("Could not load Lovelace card helpers:", e);
      }
    }

    for (const cardConfig of cards) {
      if (!cardConfig) continue;
      let cardEl = null;
      if (helpers && typeof helpers.createCardElement === 'function') {
        try {
          cardEl = helpers.createCardElement(cardConfig);
        } catch (e) {
          console.warn("Error creating card element with helpers:", e);
        }
      }
      if (!cardEl) {
        const type = cardConfig.type || '';
        const tag = type.startsWith('custom:') ? type.replace('custom:', '') : `hui-${type}-card`;
        cardEl = document.createElement(tag);
        if (typeof cardEl.setConfig === 'function') {
          try {
            cardEl.setConfig(cardConfig);
          } catch (e) {}
        }
      }
      if (this._hass) {
        try {
          cardEl.hass = this._hass;
        } catch (e) {}
      }
      this._cardElements.push(cardEl);
      grid.appendChild(cardEl);
    }

    this._rendered = true;
  }
}

if (!customElements.get("multizone-thermostat-responsive-grid")) {
  customElements.define("multizone-thermostat-responsive-grid", MultizoneThermostatResponsiveGrid);
}

/* ==================== PLANT DIAGNOSTIC CARD ==================== */
class MultizoneThermostatPlantCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._rendered = false;
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
  }

  getCardSize() {
    return 3;
  }

  static getStubConfig() {
    return {};
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._rendered) {
      this.render();
    }
    this.updateCard();
  }

  render() {
    const style = document.createElement('style');
    style.textContent = `
      :host {
        display: block;
      }
      ha-card {
        display: block;
        background: var(--ha-card-background, var(--card-background-color, rgba(30, 41, 59, 0.7)));
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.08));
        border-radius: var(--card-border-radius, 20px);
        padding: 20px;
        box-shadow: var(--ha-card-box-shadow, 0 4px 20px rgba(0, 0, 0, 0.15));
        font-family: var(--paper-font-body1_-_font-family, inherit);
        color: var(--primary-text-color, #e2e8f0);
        box-sizing: border-box;
      }
      .header-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
      }
      .title-group {
        display: flex;
        align-items: center;
        gap: 12px;
      }
      .icon-wrap {
        width: 46px;
        height: 46px;
        border-radius: 14px;
        display: flex;
        align-items: center;
        justify-content: center;
        background: rgba(14, 165, 233, 0.15);
        color: #38bdf8;
      }
      .icon-wrap ha-icon {
        --mdc-icon-size: 28px;
      }
      .title-text {
        font-size: 20px;
        font-weight: 800;
        margin: 0;
        line-height: 1.2;
      }
      .subtitle-text {
        font-size: 13px;
        color: var(--secondary-text-color, #94a3b8);
        margin-top: 3px;
      }
      .status-badge {
        padding: 6px 14px;
        border-radius: 9999px;
        font-size: 13px;
        font-weight: 800;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .status-optimal {
        background: rgba(16, 185, 129, 0.15);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.3);
      }
      .status-warning {
        background: rgba(245, 158, 11, 0.15);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.3);
      }
      .status-critical {
        background: rgba(239, 68, 68, 0.15);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.3);
      }
      .status-neutral {
        background: rgba(148, 163, 184, 0.15);
        color: #94a3b8;
        border: 1px solid rgba(148, 163, 184, 0.3);
      }
      .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: currentColor;
      }
      .kpi-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 14px;
        margin-bottom: 14px;
      }
      @media (max-width: 640px) {
        ha-card {
          padding: 16px 14px;
        }
        .header-row {
          flex-direction: column;
          align-items: flex-start;
          gap: 12px;
        }
        .title-text {
          font-size: 18px;
        }
        .kpi-grid {
          grid-template-columns: 1fr;
          gap: 10px;
        }
        .ot-grid {
          padding: 10px 12px !important;
        }
        .ot-grid > div:last-child {
          grid-template-columns: repeat(2, 1fr) !important;
          gap: 8px !important;
        }
      }
      .kpi-card {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 16px;
      }
      .kpi-label {
        font-size: 13px;
        font-weight: 600;
        color: var(--secondary-text-color, #94a3b8);
        display: block;
        margin-bottom: 6px;
      }
      .kpi-value-row {
        display: flex;
        align-items: baseline;
        gap: 6px;
      }
      .kpi-val {
        font-size: 30px;
        font-weight: 900;
        line-height: 1;
      }
      .kpi-unit {
        font-size: 13px;
        font-weight: 600;
        color: var(--secondary-text-color, #94a3b8);
      }
      .kpi-sub {
        font-size: 12px;
        margin-top: 8px;
        font-weight: 600;
      }
      .alert-box {
        padding: 14px 16px;
        border-radius: 14px;
        font-size: 13px;
        line-height: 1.5;
        display: flex;
        flex-direction: column;
        gap: 6px;
        background: rgba(255, 255, 255, 0.02);
        border: 1px solid rgba(255, 255, 255, 0.06);
      }
      .alert-box.alert-ok {
        background: rgba(16, 185, 129, 0.08);
        border-color: rgba(16, 185, 129, 0.2);
        color: #a7f3d0;
      }
      .alert-box.alert-err {
        background: rgba(239, 68, 68, 0.12);
        border-color: rgba(239, 68, 68, 0.35);
        color: #fca5a5;
      }
      .alert-title {
        font-weight: 700;
        font-size: 14px;
        display: flex;
        align-items: center;
        gap: 8px;
      }
      .plant-charts-btn {
        background: rgba(56, 189, 248, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.38);
        color: #7dd3fc;
        border-radius: 9999px;
        padding: 6px 13px;
        font-size: 12px;
        font-weight: 800;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        transition: all 0.18s ease;
      }
      .plant-charts-btn:hover {
        background: rgba(56, 189, 248, 0.28);
        color: #ffffff;
        transform: translateY(-1px);
      }
      .hyd-grid {
        display: none;
        margin-bottom: 14px;
        background: rgba(255, 255, 255, 0.025);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 14px;
        padding: 12px 16px;
      }
      .hyd-items {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 10px;
      }
      .hyd-item {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 12px;
        padding: 10px 12px;
        font-size: 12px;
      }
      .hyd-item.hyd-fault {
        border-color: rgba(239, 68, 68, 0.45);
        background: rgba(239, 68, 68, 0.08);
      }
      .hyd-item-head {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        margin-bottom: 6px;
        font-weight: 700;
      }
      .hyd-pill {
        font-size: 10px;
        font-weight: 800;
        padding: 2px 7px;
        border-radius: 9999px;
        text-transform: uppercase;
      }
      .hyd-pill-ok { background: rgba(16, 185, 129, 0.16); color: #34d399; }
      .hyd-pill-warn { background: rgba(245, 158, 11, 0.18); color: #fbbf24; }
      .hyd-pill-err { background: rgba(239, 68, 68, 0.2); color: #f87171; }
      .hyd-reset-btn {
        margin-top: 8px;
        width: 100%;
        padding: 5px 10px;
        border-radius: 8px;
        border: 1px solid rgba(239, 68, 68, 0.5);
        background: rgba(239, 68, 68, 0.2);
        color: #fecaca;
        font-size: 11px;
        font-weight: 700;
        cursor: pointer;
      }
    `;

    const t = (k) => getTranslation(this._hass, k);
    const card = document.createElement('ha-card');
    card.innerHTML = `
      <div class="header-row">
        <div class="title-group">
          <div class="icon-wrap">
            <ha-icon icon="mdi:shield-check"></ha-icon>
          </div>
          <div>
            <div class="title-text" id="plant-title">${t('plant_health_title')}</div>
            <div class="subtitle-text" id="plant-sub">${t('plant_health_sub')}</div>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <button type="button" class="plant-charts-btn" id="plant-charts-btn">
            <ha-icon icon="mdi:chart-areaspline" style="--mdc-icon-size: 16px;"></ha-icon>
            <span id="plant-charts-label">${t('tel_open_charts_btn')}</span>
          </button>
          <div class="status-badge status-optimal" id="health-badge">
            <span class="status-dot"></span>
            <span id="health-text">${t('optimal')}</span>
          </div>
        </div>
      </div>

      <div class="kpi-grid">
        <div class="kpi-card">
          <span class="kpi-label" id="cycles-label">${t('cycles_label')}</span>
          <div class="kpi-value-row">
            <span class="kpi-val" id="cycles-val">--</span>
            <span class="kpi-unit" id="cycles-unit">${t('cycles_unit')}</span>
          </div>
          <div class="kpi-sub" id="cycles-sub" style="color: #34d399;">${t('wear_low')}</div>
        </div>

        <div class="kpi-card">
          <span class="kpi-label" id="runtime-label">${t('runtime_24h')}</span>
          <div class="kpi-value-row">
            <span class="kpi-val" id="runtime-val" style="color: #60a5fa;">--</span>
            <span class="kpi-unit" id="runtime-unit">${t('hours')}</span>
          </div>
          <div class="kpi-sub" id="runtime-sub" style="color: #94a3b8;">${t('runtime_sub')}</div>
        </div>
      </div>

      <div class="ot-grid" id="ot-grid" style="display:none; margin-bottom: 14px; background: rgba(14, 165, 233, 0.05); border: 1px solid rgba(14, 165, 233, 0.2); border-radius: 14px; padding: 12px 16px;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
          <div style="font-weight: 700; font-size: 13px; color: #38bdf8; display: flex; align-items: center; gap: 6px;">
            <ha-icon icon="mdi:pipe-valve" style="--mdc-icon-size: 16px;"></ha-icon>
            <span id="ot-telemetry-title">${t('ot_telemetry')}</span>
          </div>
          <div id="ot-dhw-badge" style="display:none; font-size: 11px; font-weight: 700; background: rgba(59, 130, 246, 0.2); color: #60a5fa; border-radius: 6px; padding: 2px 8px; border: 1px solid rgba(59, 130, 246, 0.3);">
            ${t('ot_dhw_active')}
          </div>
        </div>
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(75px, 1fr)); gap: 10px;">
          <div>
            <div style="font-size: 11px; color: var(--secondary-text-color, #94a3b8);" id="ot-pressure-label">${t('ot_pressure')}</div>
            <div style="font-size: 16px; font-weight: 800;" id="ot-pressure-val">-- bar</div>
          </div>
          <div>
            <div style="font-size: 11px; color: var(--secondary-text-color, #94a3b8);" id="ot-flow-label">${t('ot_flow_temp')}</div>
            <div style="font-size: 16px; font-weight: 800;" id="ot-flow-val">--°C</div>
          </div>
          <div>
            <div style="font-size: 11px; color: var(--secondary-text-color, #94a3b8);" id="ot-return-label">${t('ot_return_temp')}</div>
            <div style="font-size: 16px; font-weight: 800;" id="ot-return-val">--°C</div>
            <div style="font-size: 10px; font-weight: 600;" id="ot-condense-eval"></div>
          </div>
          <div>
            <div style="font-size: 11px; color: var(--secondary-text-color, #94a3b8);" id="ot-mod-label">${t('ot_modulation')}</div>
            <div style="font-size: 16px; font-weight: 800;" id="ot-mod-val">--%</div>
          </div>
          <div>
            <div style="font-size: 11px; color: var(--secondary-text-color, #94a3b8);" id="ot-flame-label">${t('ot_flame_status')}</div>
            <div style="font-size: 14px; font-weight: 700;" id="ot-flame-val">${t('ot_flame_off')}</div>
          </div>
        </div>
      </div>

      <div class="hyd-grid" id="hyd-grid">
        <div style="font-weight: 700; font-size: 13px; color: #38bdf8; display: flex; align-items: center; gap: 6px; margin-bottom: 8px;">
          <ha-icon icon="mdi:pump" style="--mdc-icon-size: 16px;"></ha-icon>
          <span id="hyd-title">${t('hydraulics_title')}</span>
        </div>
        <div class="hyd-items" id="hyd-items"></div>
      </div>

      <div class="alert-box alert-ok" id="alert-box">
        <div class="alert-title" id="alert-title-wrap">
          <ha-icon id="alert-title-icon" icon="mdi:check-circle-outline" style="--mdc-icon-size: 18px; color: #34d399;"></ha-icon>
          <span id="alert-title-text">${t('all_circuits_ok')}</span>
        </div>
        <div id="alert-desc">${t('no_anomalies')}</div>
      </div>
    `;

    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(card);
    const chartsBtn = this.shadowRoot.getElementById('plant-charts-btn');
    if (chartsBtn) {
      chartsBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        try { sessionStorage.setItem('mz_telemetry_target', 'plant'); } catch (err) {}
        navigateOrFallbackModal(this, 'telemetria', () => openMzStandaloneModal('telemetry', this._hass));
      });
    }
    this._rendered = true;
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;
    if (!this._hass || !this._rendered) return;

    try {
      const t = (k) => getTranslation(this._hass, k);
      const labelMap = {
        'plant-charts-label': 'tel_open_charts_btn',
        'plant-title': 'plant_health_title',
        'plant-sub': 'plant_health_sub',
        'cycles-label': 'cycles_label',
        'cycles-unit': 'cycles_unit',
        'runtime-label': 'runtime_24h',
        'runtime-unit': 'hours',
        'runtime-sub': 'runtime_sub',
        'ot-telemetry-title': 'ot_telemetry',
        'ot-pressure-label': 'ot_pressure',
        'ot-flow-label': 'ot_flow_temp',
        'ot-return-label': 'ot_return_temp',
        'ot-mod-label': 'ot_modulation',
        'ot-flame-label': 'ot_flame_status',
      };
      for (const [elId, tKey] of Object.entries(labelMap)) {
        const lblEl = this.shadowRoot.getElementById(elId);
        if (lblEl) lblEl.innerText = t(tKey);
      }
      let healthEntity = this._config.health_entity;
      let cyclesEntity = this._config.cycles_entity;
      let runtimeEntity = this._config.runtime_entity;
      let anomalyEntity = this._config.anomaly_entity;

      if (!healthEntity) {
        healthEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
          k.startsWith('sensor.') && (k.includes('plant_health') || k.includes('stato_salute_impianto'))
        );
      }
      if (!cyclesEntity) {
        cyclesEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
          k.startsWith('sensor.') && (k.includes('boiler_cycles_per_hour') || k.includes('frequenza_accensioni_caldaia'))
        );
      }
      if (!runtimeEntity) {
        runtimeEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
          k.startsWith('sensor.') && (k.includes('boiler_daily_runtime') || k.includes('ore_funzionamento_caldaia_24h'))
        );
      }
      if (!anomalyEntity) {
        anomalyEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k => k.startsWith('binary_sensor.') && k.includes('plant_anomaly'));
      }

      const healthState = healthEntity ? this._hass.states[healthEntity] : null;
      const cyclesState = cyclesEntity ? this._hass.states[cyclesEntity] : null;
      const runtimeState = runtimeEntity ? this._hass.states[runtimeEntity] : null;
      const anomalyState = anomalyEntity ? this._hass.states[anomalyEntity] : null;

      const healthBadge = this.shadowRoot.getElementById('health-badge');
      const healthText = this.shadowRoot.getElementById('health-text');
      const cyclesVal = this.shadowRoot.getElementById('cycles-val');
      const cyclesSub = this.shadowRoot.getElementById('cycles-sub');
      const runtimeVal = this.shadowRoot.getElementById('runtime-val');
      const alertBox = this.shadowRoot.getElementById('alert-box');
      const alertDesc = this.shadowRoot.getElementById('alert-desc');

      const isHealthUnavailable = !healthState || ['unavailable', 'unknown'].includes(healthState.state);
      const statusVal = isHealthUnavailable ? null : healthState.state;
      const isCritical = statusVal === "Critical" || statusVal === "Critico";
      const isWarning = statusVal === "Warning" || statusVal === "Attenzione";
      const isOptimal = statusVal === "Optimal" || statusVal === "Ottimale";
      if (healthBadge && healthText) {
        if (isHealthUnavailable) {
          healthText.innerText = "--";
          healthBadge.className = "status-badge status-neutral";
        } else if (isCritical) {
          healthText.innerText = t('critical');
          healthBadge.className = "status-badge status-critical";
        } else if (isWarning) {
          healthText.innerText = t('warning');
          healthBadge.className = "status-badge status-warning";
        } else if (isOptimal) {
          healthText.innerText = t('optimal');
          healthBadge.className = "status-badge status-optimal";
        } else {
          healthText.innerText = statusVal;
          healthBadge.className = "status-badge status-neutral";
        }
      }

      if (cyclesVal) {
        if (cyclesState && !['unavailable', 'unknown'].includes(cyclesState.state)) {
          const c = parseFloat(cyclesState.state);
          if (!isNaN(c)) {
            cyclesVal.innerText = c.toFixed(1);
            if (cyclesSub) {
              if (c <= 3.5) {
                cyclesSub.innerText = t('wear_low');
                cyclesSub.style.color = "#34d399";
              } else if (c <= 5.0) {
                cyclesSub.innerText = t('wear_moderate');
                cyclesSub.style.color = "#fbbf24";
              } else {
                cyclesSub.innerText = t('wear_high');
                cyclesSub.style.color = "#f87171";
              }
            }
          } else {
            cyclesVal.innerText = "--";
            if (cyclesSub) {
              cyclesSub.innerText = "--";
              cyclesSub.style.color = "#94a3b8";
            }
          }
        } else {
          cyclesVal.innerText = "--";
          if (cyclesSub) {
            cyclesSub.innerText = "--";
            cyclesSub.style.color = "#94a3b8";
          }
        }
      }

      if (runtimeVal) {
        if (runtimeState && !['unavailable', 'unknown'].includes(runtimeState.state)) {
          const r = parseFloat(runtimeState.state);
          runtimeVal.innerText = !isNaN(r) ? r.toFixed(1) : "--";
        } else {
          runtimeVal.innerText = "--";
        }
      }

      if (alertBox && alertDesc) {
        const alertTitleIcon = this.shadowRoot.getElementById('alert-title-icon');
        const alertTitleText = this.shadowRoot.getElementById('alert-title-text');
        const hasAnomaly = anomalyState ? anomalyState.state === "on" : (!isHealthUnavailable && !isOptimal);
        if (hasAnomaly && healthState && healthState.attributes && healthState.attributes.anomalies && healthState.attributes.anomalies.length > 0) {
          alertBox.className = "alert-box alert-err";
          if (alertTitleIcon) {
            alertTitleIcon.setAttribute('icon', 'mdi:alert-circle-outline');
            alertTitleIcon.style.color = '#f87171';
          }
          if (alertTitleText) {
            alertTitleText.innerText = t('anomalies_detected') || t('warning');
          }
          const items = healthState.attributes.anomalies.map(a => `• <b>${escapeHtml(a.zone)}</b>: ${escapeHtml(a.description)}`).join('<br>');
          alertDesc.innerHTML = items;
        } else if (isWarning) {
          alertBox.className = "alert-box alert-err";
          if (alertTitleIcon) {
            alertTitleIcon.setAttribute('icon', 'mdi:alert-outline');
            alertTitleIcon.style.color = '#fbbf24';
          }
          if (alertTitleText) {
            alertTitleText.innerText = t('warning');
          }
          alertDesc.innerText = t('attention_cycles');
        } else {
          alertBox.className = "alert-box alert-ok";
          if (alertTitleIcon) {
            alertTitleIcon.setAttribute('icon', 'mdi:check-circle-outline');
            alertTitleIcon.style.color = '#34d399';
          }
          if (alertTitleText) {
            alertTitleText.innerText = t('all_circuits_ok');
          }
          alertDesc.innerText = t('no_anomalies');
        }
      }

      // OpenTherm Telemetry Update
      const otGrid = this.shadowRoot.getElementById('ot-grid');
      const otPressure = this.shadowRoot.getElementById('ot-pressure-val');
      const otFlow = this.shadowRoot.getElementById('ot-flow-val');
      const otReturn = this.shadowRoot.getElementById('ot-return-val');
      const otCondense = this.shadowRoot.getElementById('ot-condense-eval');
      const otMod = this.shadowRoot.getElementById('ot-mod-val');
      const otFlame = this.shadowRoot.getElementById('ot-flame-val');
      const otDhw = this.shadowRoot.getElementById('ot-dhw-badge');

      if (otGrid && healthState && healthState.attributes && healthState.attributes.opentherm && healthState.attributes.opentherm.enabled) {
        const ot = healthState.attributes.opentherm;
        otGrid.style.display = 'block';

        if (otPressure) {
          if (ot.water_pressure !== null && ot.water_pressure !== undefined) {
            otPressure.innerText = `${ot.water_pressure} bar`;
            otPressure.style.color = (ot.water_pressure < 0.8) ? '#f87171' : (ot.water_pressure > 2.5 ? '#fbbf24' : '#34d399');
          } else {
            otPressure.innerText = '-- bar';
            otPressure.style.color = 'inherit';
          }
        }

        if (otFlow) {
          const flowVal = ot.flow_temperature !== undefined && ot.flow_temperature !== null ? ot.flow_temperature :
                          (ot.flow_temp !== undefined && ot.flow_temp !== null ? ot.flow_temp : ot.water_flow_temperature);
          if (flowVal !== null && flowVal !== undefined && flowVal !== "") {
            const num = parseFloat(flowVal);
            const conv = !isNaN(num) ? celsiusToDisplay(num, this._hass) : NaN;
            const displayVal = !isNaN(conv) ? (Number.isInteger(conv) ? conv : conv.toFixed(1)) : escapeHtml(flowVal);
            otFlow.innerText = `${displayVal}${getTempUnit(this._hass)}`;
          } else {
            otFlow.innerText = '--' + getTempUnit(this._hass);
          }
        }

        if (otReturn) {
          if (ot.return_temperature !== null && ot.return_temperature !== undefined) {
            const rNum = parseFloat(ot.return_temperature);
            const rConv = !isNaN(rNum) ? celsiusToDisplay(rNum, this._hass) : NaN;
            const rDisplay = !isNaN(rConv) ? (Number.isInteger(rConv) ? rConv : rConv.toFixed(1)) : ot.return_temperature;
            otReturn.innerText = `${rDisplay}${getTempUnit(this._hass)}`;
            if (otCondense) {
              if (ot.condensing_optimal) {
                otCondense.innerText = t('ot_condensing_ok');
                otCondense.style.color = '#34d399';
              } else {
                otCondense.innerText = t('ot_return_hot');
                otCondense.style.color = '#fbbf24';
              }
            }
          } else {
            otReturn.innerText = '--' + getTempUnit(this._hass);
            if (otCondense) otCondense.innerText = '';
          }
        }

        if (otMod) {
          if (ot.modulation_level !== null && ot.modulation_level !== undefined) {
            otMod.innerText = `${ot.modulation_level}%`;
          } else {
            otMod.innerText = '--%';
          }
        }

        if (otFlame) {
          if (ot.flame_active) {
            otFlame.innerHTML = `<span style="color: #f59e0b;">${t('ot_flame_on')}</span>`;
          } else {
            otFlame.innerHTML = `<span style="color: #94a3b8;">${t('ot_flame_off')}</span>`;
          }
        }

        if (otDhw) {
          otDhw.style.display = ot.dhw_active ? 'inline-block' : 'none';
          otDhw.innerText = t('ot_dhw_active');
        }
      } else if (otGrid) {
        otGrid.style.display = 'none';
      }

      // Phase 12 — Secondary Circuits (Circulators & Mixing Valves)
      const hydGrid = this.shadowRoot.getElementById('hyd-grid');
      const hydTitle = this.shadowRoot.getElementById('hyd-title');
      const hydItems = this.shadowRoot.getElementById('hyd-items');
      if (hydGrid && hydItems) {
        if (hydTitle) hydTitle.innerText = t('hydraulics_title');
        const states = this._hass.states || {};
        const circSensors = [];
        const mixerSensors = [];
        const resetButtons = {};
        for (const [eid, st] of Object.entries(states)) {
          if (!st || !st.attributes) continue;
          if (eid.startsWith('sensor.') && st.attributes.circulator_id) {
            circSensors.push({ eid, st });
          } else if (eid.startsWith('sensor.') && st.attributes.mixer_id) {
            mixerSensors.push({ eid, st });
          } else if (eid.startsWith('button.') && st.attributes.multizone_type === 'mixer_reset_safety' && st.attributes.mixer_id) {
            resetButtons[st.attributes.mixer_id] = eid;
          }
        }
        if (circSensors.length === 0 && mixerSensors.length === 0) {
          hydGrid.style.display = 'none';
          hydItems.innerHTML = '';
        } else {
          hydGrid.style.display = 'block';
          const unit = getTempUnit(this._hass);
          const cardsHtml = [];
          for (const { st } of circSensors) {
            const a = st.attributes;
            const name = escapeHtml(a.friendly_name || a.circulator_id);
            const hasFault = (a.fault && a.fault !== 'none') || (a.delta_t_anomaly && a.delta_t_anomaly !== 'none');
            const spd = isNaN(parseFloat(st.state)) ? '--' : `${parseFloat(st.state).toFixed(0)}%`;
            const dtVal = (a.measured_delta_t !== null && a.measured_delta_t !== undefined && !isNaN(parseFloat(a.measured_delta_t)))
              ? `${celsiusDeltaToDisplay(parseFloat(a.measured_delta_t), this._hass).toFixed(1)}${unit}`
              : '--';
            const pillClass = hasFault ? 'hyd-pill-err' : (a.in_overrun ? 'hyd-pill-warn' : 'hyd-pill-ok');
            const pillText = hasFault ? t('hyd_state_fault') : (a.in_overrun ? t('hyd_overrun') : t('hyd_state_ok'));
            cardsHtml.push(
              `<div class="hyd-item${hasFault ? ' hyd-fault' : ''}">` +
              `<div class="hyd-item-head"><span>${name}</span><span class="hyd-pill ${pillClass}">${escapeHtml(pillText)}</span></div>` +
              `<div>${escapeHtml(t('hyd_pump_speed'))}: <b>${escapeHtml(spd)}</b> · ${escapeHtml(t('hyd_delta_t'))}: <b>${escapeHtml(dtVal)}</b></div>` +
              `</div>`
            );
          }
          for (const { st } of mixerSensors) {
            const a = st.attributes;
            const name = escapeHtml(a.friendly_name || a.mixer_id);
            const isFault = Boolean(a.is_anomaly);
            const tgt = (a.target_flow_temp !== null && a.target_flow_temp !== undefined && !isNaN(parseFloat(a.target_flow_temp)))
              ? `${celsiusToDisplay(parseFloat(a.target_flow_temp), this._hass).toFixed(1)}${unit}`
              : '--';
            const sup = (a.actual_supply_temp !== null && a.actual_supply_temp !== undefined && !isNaN(parseFloat(a.actual_supply_temp)))
              ? `${celsiusToDisplay(parseFloat(a.actual_supply_temp), this._hass).toFixed(1)}${unit}`
              : '--';
            const valvePart = (a.valve_position_pct !== null && a.valve_position_pct !== undefined && !isNaN(parseFloat(a.valve_position_pct)))
              ? ` · ${escapeHtml(t('hyd_mixer_valve'))}: <b>${parseFloat(a.valve_position_pct).toFixed(0)}%</b>`
              : '';
            const needReset = ['manual_lockout', 'inversion_fault', 'emergency_trip', 'sensor_fault'].includes(a.safety_state) && resetButtons[a.mixer_id];
            const pillClass = isFault ? 'hyd-pill-err' : 'hyd-pill-ok';
            const pillText = isFault ? (a.safety_state || t('hyd_state_fault')) : t('hyd_state_ok');
            cardsHtml.push(
              `<div class="hyd-item${isFault ? ' hyd-fault' : ''}">` +
              `<div class="hyd-item-head"><span>${name}</span><span class="hyd-pill ${pillClass}">${escapeHtml(pillText)}</span></div>` +
              `<div>${escapeHtml(t('hyd_mixer_target'))}: <b>${escapeHtml(tgt)}</b> · ${escapeHtml(t('hyd_mixer_supply'))}: <b>${escapeHtml(sup)}</b>${valvePart}</div>` +
              (needReset ? `<button type="button" class="hyd-reset-btn" data-reset-entity="${escapeHtml(resetButtons[a.mixer_id])}">${escapeHtml(t('hyd_reset_safety'))}</button>` : '') +
              `</div>`
            );
          }
          hydItems.innerHTML = cardsHtml.join('');
          hydItems.querySelectorAll('.hyd-reset-btn').forEach((btn) => {
            btn.addEventListener('click', (e) => {
              e.stopPropagation();
              const targetEnt = btn.getAttribute('data-reset-entity');
              if (targetEnt && this._hass && this._hass.callService) {
                this._hass.callService('button', 'press', { entity_id: targetEnt });
              }
            });
          });
        }
      }
    } catch (err) {
      console.error("Error updating MultizoneThermostatPlantCard:", err);
    }
  }
}

if (!customElements.get("multizone-thermostat-plant-card")) {
  customElements.define("multizone-thermostat-plant-card", MultizoneThermostatPlantCard);
}

/* ==================== ZONE ENERGY CARD ==================== */
class MultizoneThermostatZoneEnergyCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._rendered = false;
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Devi specificare un'entità climate");
    }
    this._config = Object.assign({}, config);
  }

  getCardSize() {
    return 3;
  }

  static getStubConfig(hass, entities) {
    const climate = entities ? entities.find(e => e.startsWith("climate.")) : "";
    return {
      entity: climate || "",
      title: ""
    };
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._rendered) {
      this.render();
    }
    this.updateCard();
  }

  render() {
    const style = document.createElement('style');
    style.textContent = `
      ha-card {
        background: var(--ha-card-background, var(--card-background-color, rgba(30, 41, 59, 0.7)));
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.08));
        border-radius: var(--card-border-radius, 20px);
        padding: 20px;
        box-shadow: var(--ha-card-box-shadow, 0 4px 20px rgba(0, 0, 0, 0.15));
        font-family: var(--paper-font-body1_-_font-family, inherit);
        color: var(--primary-text-color, #e2e8f0);
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
      }
      .top-row {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        margin-bottom: 14px;
      }
      .zone-name {
        font-size: 20px;
        font-weight: 800;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 10px;
      }
      .zone-mode-badge {
        font-size: 11px;
        font-weight: 800;
        padding: 4px 9px;
        border-radius: 6px;
        text-transform: uppercase;
        background: rgba(59, 130, 246, 0.2);
        color: #60a5fa;
        cursor: pointer;
        transition: opacity 0.2s ease, transform 0.1s ease;
      }
      .zone-mode-badge:hover {
        opacity: 0.85;
      }
      .zone-mode-badge:active {
        transform: scale(0.96);
      }
      .zone-sub {
        font-size: 14px;
        font-weight: 500;
        color: var(--secondary-text-color, #94a3b8);
        margin-top: 4px;
      }
      .energy-badge {
        padding: 6px 14px;
        border-radius: 10px;
        font-weight: 900;
        font-size: 18px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.2);
        min-width: 48px;
        background: #10b981;
        color: white;
      }
      .ribbon-scale {
        display: flex;
        height: 6px;
        border-radius: 3px;
        overflow: hidden;
        margin-bottom: 16px;
        opacity: 0.85;
        gap: 2px;
      }
      .ribbon-step {
        flex: 1;
        height: 100%;
        transition: transform 0.2s ease;
      }
      .ribbon-step.active {
        transform: scaleY(1.8);
        box-shadow: 0 0 6px white;
        z-index: 2;
      }
      .step-A4 { background-color: #00873d; }
      .step-A  { background-color: #139f37; }
      .step-B  { background-color: #55b726; }
      .step-C  { background-color: #96c818; }
      .step-D  { background-color: #e0d100; }
      .step-E  { background-color: #f39200; }
      .step-F  { background-color: #e64213; }
      .step-G  { background-color: #cb0019; }

      .stats-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
        margin-bottom: 14px;
      }
      @media (max-width: 640px) {
        ha-card {
          padding: 16px 14px;
        }
        .top-row {
          flex-wrap: wrap;
          gap: 10px;
        }
        .zone-name {
          font-size: 17px;
          flex-wrap: wrap;
        }
        .stats-grid {
          grid-template-columns: 1fr;
          gap: 10px;
        }
      }
      .stat-box {
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 14px;
        padding: 12px 14px;
      }
      .stat-label {
        font-size: 13px;
        font-weight: 600;
        color: var(--secondary-text-color, #94a3b8);
        display: block;
        margin-bottom: 5px;
      }
      .stat-val {
        font-size: 22px;
        font-weight: 800;
        line-height: 1.2;
      }
      .stat-unit {
        font-size: 13px;
        color: var(--secondary-text-color, #94a3b8);
        font-weight: 600;
        margin-left: 2px;
      }
      .stat-eval {
        font-size: 13px;
        margin-top: 5px;
        font-weight: 600;
        display: block;
      }
      .bottom-row {
        padding-top: 14px;
        border-top: 1px solid rgba(255, 255, 255, 0.06);
        display: flex;
        align-items: center;
        justify-content: space-between;
        font-size: 14px;
      }
      .valve-status {
        display: flex;
        align-items: center;
        gap: 8px;
        font-weight: 600;
      }
      .zone-charts-btn {
        background: rgba(56, 189, 248, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.38);
        color: #7dd3fc;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 0.78em;
        font-weight: 700;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        gap: 4px;
        margin-right: 8px;
        transition: all 0.15s ease;
      }
      .zone-charts-btn:hover {
        background: rgba(56, 189, 248, 0.28);
        color: #ffffff;
      }
      .pulse-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
      }
      .pulse-green { background: #10b981; }
      .pulse-red { background: #ef4444; animation: blink 1s infinite; }
      @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.3; } }
      .pid-panel {
        margin-top: 10px;
        margin-bottom: 10px;
        background: rgba(15, 23, 42, 0.38);
        border: 1px solid rgba(148, 163, 184, 0.16);
        border-radius: 12px;
        padding: 10px 12px;
      }
      .pid-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 8px;
        gap: 8px;
      }
      .pid-title-row {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 0.78em;
        font-weight: 600;
        color: var(--secondary-text-color, #94a3b8);
      }
      .pid-state-pill {
        font-size: 0.78em;
        padding: 2px 7px;
        border-radius: 999px;
        background: rgba(148, 163, 184, 0.16);
        color: #cbd5e1;
      }
      .pid-reset-btn {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        font-size: 0.75em;
        font-weight: 600;
        padding: 4px 8px;
        border-radius: 8px;
        border: 1px solid rgba(239, 68, 68, 0.35);
        background: rgba(239, 68, 68, 0.12);
        color: #fca5a5;
        cursor: pointer;
        transition: background 0.15s ease;
      }
      .pid-reset-btn:hover {
        background: rgba(239, 68, 68, 0.24);
      }
      .pid-actions {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        flex-wrap: wrap;
      }
      .pid-restore-backup-btn {
        display: none;
        align-items: center;
        gap: 4px;
        font-size: 0.75em;
        font-weight: 600;
        padding: 4px 8px;
        border-radius: 8px;
        border: 1px solid rgba(59, 130, 246, 0.4);
        background: rgba(59, 130, 246, 0.14);
        color: #93c5fd;
        cursor: pointer;
        transition: background 0.15s ease;
      }
      .pid-restore-backup-btn:hover {
        background: rgba(59, 130, 246, 0.28);
      }
      .pid-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
      }
      .pid-box {
        background: rgba(148, 163, 184, 0.14);
        border: 1px solid rgba(148, 163, 184, 0.28);
        border-radius: 10px;
        padding: 8px 6px;
        text-align: center;
        cursor: pointer;
        color: #94a3b8;
        transition: border-color 0.15s ease, transform 0.12s ease;
      }
      .pid-box:hover {
        border-color: rgba(148, 163, 184, 0.55);
        transform: translateY(-1px);
      }
      .pid-box.manual-override {
        background: rgba(245, 158, 11, 0.14);
        border-color: rgba(245, 158, 11, 0.55);
        color: #fde68a;
      }
      .pid-box-top {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 4px;
        font-size: 0.72em;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-bottom: 3px;
      }
      .pid-box-val {
        font-size: 0.95em;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
      }
      .pid-modal-backdrop {
        position: fixed;
        inset: 0;
        background: rgba(2, 6, 23, 0.72);
        backdrop-filter: blur(4px);
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 9999;
        padding: 16px;
      }
      .pid-modal-backdrop.open {
        display: flex;
      }
      .pid-modal {
        width: 100%;
        max-width: 360px;
        background: var(--card-background-color, #1e293b);
        color: var(--primary-text-color, #f1f5f9);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 16px;
        padding: 18px;
        box-shadow: 0 20px 45px rgba(0, 0, 0, 0.45);
      }
      .pid-modal-title {
        display: flex;
        align-items: center;
        gap: 8px;
        font-size: 1.02em;
        font-weight: 700;
        margin-bottom: 10px;
        color: #fbbf24;
      }
      .pid-modal-warn {
        font-size: 0.84em;
        line-height: 1.45;
        color: var(--secondary-text-color, #cbd5e1);
        background: rgba(245, 158, 11, 0.1);
        border: 1px solid rgba(245, 158, 11, 0.28);
        border-radius: 10px;
        padding: 10px;
        margin-bottom: 12px;
      }
      .pid-modal-input-wrap {
        margin-bottom: 14px;
      }
      .pid-modal-input-wrap label {
        display: block;
        font-size: 0.8em;
        color: var(--secondary-text-color, #94a3b8);
        margin-bottom: 4px;
      }
      .pid-modal-input-wrap input {
        width: 100%;
        box-sizing: border-box;
        padding: 8px 10px;
        border-radius: 8px;
        border: 1px solid rgba(148, 163, 184, 0.35);
        background: rgba(15, 23, 42, 0.55);
        color: var(--primary-text-color, #f8fafc);
        font-size: 1em;
        font-weight: 600;
      }
      .pid-modal-mode-tabs {
        display: flex;
        gap: 6px;
        margin-bottom: 10px;
      }
      .pid-mode-tab {
        flex: 1;
        border: 1px solid rgba(148, 163, 184, 0.25);
        background: rgba(15, 23, 42, 0.45);
        color: var(--secondary-text-color, #94a3b8);
        border-radius: 8px;
        padding: 6px 8px;
        font-size: 0.78em;
        font-weight: 600;
        cursor: pointer;
        text-align: center;
      }
      .pid-mode-tab.active {
        background: rgba(245, 158, 11, 0.16);
        border-color: rgba(245, 158, 11, 0.55);
        color: #fbbf24;
      }
      .pid-modal-scale-note {
        font-size: 0.76em;
        line-height: 1.4;
        color: var(--secondary-text-color, #94a3b8);
        background: rgba(56, 189, 248, 0.08);
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 8px;
        padding: 8px 10px;
        margin-bottom: 10px;
      }
      .pid-modal-seed-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 8px;
        margin-bottom: 14px;
      }
      .pid-modal-seed-grid .pid-modal-input-wrap {
        margin-bottom: 0;
      }
      .pid-modal-actions {
        display: flex;
        justify-content: flex-end;
        flex-wrap: wrap;
        gap: 8px;
      }
      .pid-btn {
        border: none;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.82em;
        font-weight: 600;
        cursor: pointer;
      }
      .pid-btn-cancel {
        background: rgba(148, 163, 184, 0.18);
        color: #cbd5e1;
      }
      .pid-btn-restore {
        background: rgba(56, 189, 248, 0.18);
        color: #7dd3fc;
      }
      .pid-btn-save {
        background: #f59e0b;
        color: #0f172a;
      }
      .pid-btn-danger {
        background: #ef4444;
        color: #ffffff;
      }
    `;

    const t = (k) => getTranslation(this._hass, k);
    const card = document.createElement('ha-card');
    card.innerHTML = `
      <div class="top-row">
        <div>
          <div class="zone-name">
            <span id="zone-title">Stanza</span>
            <span class="zone-mode-badge" id="zone-mode-badge" title="Click to cycle zone mode">${t('primary_tag')}</span>
          </div>
          <div class="zone-sub" id="temp-sub">-- °C</div>
        </div>
        <div class="energy-badge" id="energy-badge">--</div>
      </div>

      <div class="ribbon-scale" id="ribbon-scale">
        <div class="ribbon-step step-A4" id="step-A4"></div>
        <div class="ribbon-step step-A" id="step-A"></div>
        <div class="ribbon-step step-B" id="step-B"></div>
        <div class="ribbon-step step-C" id="step-C"></div>
        <div class="ribbon-step step-D" id="step-D"></div>
        <div class="ribbon-step step-E" id="step-E"></div>
        <div class="ribbon-step step-F" id="step-F"></div>
        <div class="ribbon-step step-G" id="step-G"></div>
      </div>

      <div class="stats-grid">
        <div class="stat-box">
          <span class="stat-label" id="retention-label">${t('retention_label')}</span>
          <div>
            <span class="stat-val" id="retention-val">--</span>
            <span class="stat-unit" id="retention-unit">${t('hours')}</span>
          </div>
          <span class="stat-eval" id="retention-eval" style="color: #38bdf8;">--</span>
        </div>

        <div class="stat-box" id="sizing-box">
          <span class="stat-label" id="sizing-label">${t('sizing_label')}</span>
          <div>
            <span class="stat-val" id="sizing-val">--</span>
          </div>
          <span class="stat-eval" id="sizing-eval" style="color: #34d399;">--</span>
        </div>
      </div>

      <div class="pid-panel" id="pid-panel">
        <div class="pid-header">
          <div class="pid-title-row">
            <span id="pid-section-title">${t('pid_section_title')}</span>
            <span class="pid-state-pill" id="pid-state-pill">--</span>
          </div>
          <div class="pid-actions">
            <button type="button" class="pid-restore-backup-btn" id="pid-restore-backup-btn" title="${t('pid_restore_backup_btn')}">
              <ha-icon icon="mdi:backup-restore" style="--mdc-icon-size: 14px;"></ha-icon>
              <span id="pid-restore-backup-label">${t('pid_restore_backup_btn')}</span>
            </button>
            <button type="button" class="pid-reset-btn" id="pid-reset-btn" title="${t('pid_reset_btn')}">
              <ha-icon icon="mdi:restart-alert" style="--mdc-icon-size: 14px;"></ha-icon>
              <span id="pid-reset-label">${t('pid_reset_btn')}</span>
            </button>
          </div>
        </div>
        <div class="pid-grid">
          <div class="pid-box" id="pid-box-kp" data-param="Kp" title="${t('pid_click_to_edit')}">
            <div class="pid-box-top"><span id="pid-lock-kp">🔒</span><span>Kp</span></div>
            <div class="pid-box-val" id="pid-val-kp">--</div>
          </div>
          <div class="pid-box" id="pid-box-ki" data-param="Ki" title="${t('pid_click_to_edit')}">
            <div class="pid-box-top"><span id="pid-lock-ki">🔒</span><span>Ki</span></div>
            <div class="pid-box-val" id="pid-val-ki">--</div>
          </div>
          <div class="pid-box" id="pid-box-kd" data-param="Kd" title="${t('pid_click_to_edit')}">
            <div class="pid-box-top"><span id="pid-lock-kd">🔒</span><span>Kd</span></div>
            <div class="pid-box-val" id="pid-val-kd">--</div>
          </div>
        </div>
      </div>

      <div class="bottom-row">
        <span style="color: var(--secondary-text-color, #94a3b8);" id="valve-status-label">${t('valve_status')}</span>
        <div class="valve-status" id="valve-status" style="margin-right: auto; padding-left: 10px;">
          <span class="pulse-dot pulse-green" id="valve-dot"></span>
          <span id="valve-text">${t('valve_ok')}</span>
        </div>
        <button type="button" class="zone-charts-btn" id="zone-charts-btn" title="${t('tel_zone_charts_btn')}">
          <ha-icon icon="mdi:chart-areaspline" style="--mdc-icon-size: 15px;"></ha-icon>
          <span id="zone-charts-label">${t('tel_zone_charts_btn')}</span>
        </button>
        <div class="battery-status" id="battery-status" style="display:flex; align-items:center; gap: 4px; font-weight:600;">
          <ha-icon icon="mdi:battery" id="battery-icon" style="--mdc-icon-size: 18px;"></ha-icon>
          <span id="battery-text">--%</span>
        </div>
      </div>

      <div class="pid-modal-backdrop" id="pid-modal-backdrop">
        <div class="pid-modal">
          <div class="pid-modal-title" id="pid-modal-title"></div>
          <div class="pid-modal-mode-tabs" id="pid-modal-mode-tabs" style="display:none;">
            <button type="button" class="pid-mode-tab active" id="pid-tab-manual" data-mode="manual"></button>
            <button type="button" class="pid-mode-tab" id="pid-tab-seed" data-mode="seed"></button>
          </div>
          <div class="pid-modal-warn" id="pid-modal-warn"></div>
          <div class="pid-modal-scale-note" id="pid-modal-scale-note" style="display:none;"></div>
          <div class="pid-modal-input-wrap" id="pid-modal-input-wrap">
            <label for="pid-modal-input" id="pid-modal-input-label"></label>
            <input type="number" id="pid-modal-input" />
          </div>
          <div class="pid-modal-seed-grid" id="pid-modal-seed-wrap" style="display:none;">
            <div class="pid-modal-input-wrap">
              <label for="pid-seed-kp">Kp</label>
              <input type="number" id="pid-seed-kp" min="0.1" max="500" step="0.1" />
            </div>
            <div class="pid-modal-input-wrap">
              <label for="pid-seed-ki">Ki</label>
              <input type="number" id="pid-seed-ki" min="0" max="10" step="0.0001" />
            </div>
            <div class="pid-modal-input-wrap">
              <label for="pid-seed-kd">Kd</label>
              <input type="number" id="pid-seed-kd" min="0" max="50000" step="1" />
            </div>
          </div>
          <div class="pid-modal-actions">
            <button type="button" class="pid-btn pid-btn-cancel" id="pid-modal-cancel">${t('pid_modal_cancel')}</button>
            <button type="button" class="pid-btn pid-btn-restore" id="pid-modal-restore">${t('pid_modal_restore')}</button>
            <button type="button" class="pid-btn pid-btn-save" id="pid-modal-confirm">${t('pid_modal_save')}</button>
          </div>
        </div>
      </div>
    `;

    this.shadowRoot.appendChild(style);
    this.shadowRoot.appendChild(card);
    this._bindPidEvents();
    this._rendered = true;
  }

  _bindPidEvents() {
    this._activePidParam = null;
    this._modalMode = null;
    this._pidEditAction = 'manual';

    const chartsBtn = this.shadowRoot.getElementById('zone-charts-btn');
    if (chartsBtn) {
      chartsBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        const targetId = this._resolvedZoneId || (this._config && this._config.entity);
        if (targetId) {
          try { sessionStorage.setItem('mz_telemetry_target', targetId); } catch (err) {}
        }
        navigateOrFallbackModal(this, 'telemetria', () => openMzStandaloneModal('telemetry', this._hass));
      });
    }

    const closeModal = () => {
      const backdrop = this.shadowRoot.getElementById('pid-modal-backdrop');
      if (backdrop) backdrop.classList.remove('open');
      this._activePidParam = null;
      this._modalMode = null;
    };

    ['kp', 'ki', 'kd'].forEach((paramLower) => {
      const box = this.shadowRoot.getElementById(`pid-box-${paramLower}`);
      if (!box) return;
      box.addEventListener('click', () => {
        if (!this._hass || !this._config || !this._config.entity) return;
        const param = box.dataset.param;
        this._openPidEditModal(param);
      });
    });

    const resetBtn = this.shadowRoot.getElementById('pid-reset-btn');
    if (resetBtn) {
      resetBtn.addEventListener('click', () => {
        if (!this._hass || !this._config || !this._config.entity) return;
        this._openResetModal();
      });
    }

    const restoreBackupBtn = this.shadowRoot.getElementById('pid-restore-backup-btn');
    if (restoreBackupBtn) {
      restoreBackupBtn.addEventListener('click', () => {
        if (!this._hass || !this._config || !this._config.entity) return;
        this._openRestoreBackupModal();
      });
    }

    const cancelBtn = this.shadowRoot.getElementById('pid-modal-cancel');
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

    const backdrop = this.shadowRoot.getElementById('pid-modal-backdrop');
    if (backdrop) {
      backdrop.addEventListener('click', (e) => {
        if (e.target === backdrop) closeModal();
      });
    }

    const restoreBtn = this.shadowRoot.getElementById('pid-modal-restore');
    if (restoreBtn) {
      restoreBtn.addEventListener('click', async () => {
        if (!this._hass || !this._config || !this._activePidParam) return;
        await this._hass.callService('multizone_thermostat', 'set_pid_parameters', {
          climate_entity: this._config.entity,
          lock_parameter: this._activePidParam,
          unlock: false,
        });
        closeModal();
      });
    }

    const manualTab = this.shadowRoot.getElementById('pid-tab-manual');
    const seedTab = this.shadowRoot.getElementById('pid-tab-seed');
    [manualTab, seedTab].forEach((tab) => {
      if (!tab) return;
      tab.addEventListener('click', () => {
        if (this._modalMode !== 'edit') return;
        this._setPidEditAction(tab.dataset.mode);
      });
    });

    const confirmBtn = this.shadowRoot.getElementById('pid-modal-confirm');
    if (confirmBtn) {
      confirmBtn.addEventListener('click', async () => {
        if (!this._hass || !this._config || !this._config.entity) return;
        if (this._modalMode === 'reset') {
          await this._hass.callService('multizone_thermostat', 'reset_autotune', {
            climate_entity: this._config.entity,
          });
          closeModal();
          return;
        }
        if (this._modalMode === 'restore_backup') {
          try {
            await this._hass.callService('multizone_thermostat', 'restore_autotune', {
              climate_entity: this._config.entity,
            });
            closeModal();
          } catch (err) {
            const warnEl = this.shadowRoot.getElementById('pid-modal-warn');
            if (warnEl) {
              warnEl.style.display = 'block';
              warnEl.textContent = (err && err.message) || String(err) || 'Service error';
            }
          }
          return;
        }
        if (this._modalMode === 'edit' && this._activePidParam) {
          const warnEl = this.shadowRoot.getElementById('pid-modal-warn');
          if (this._pidEditAction === 'seed') {
            const kpEl = this.shadowRoot.getElementById('pid-seed-kp');
            const kiEl = this.shadowRoot.getElementById('pid-seed-ki');
            const kdEl = this.shadowRoot.getElementById('pid-seed-kd');
            const kp = kpEl ? parseFloat(kpEl.value) : NaN;
            const ki = kiEl ? parseFloat(kiEl.value) : NaN;
            const kd = kdEl ? parseFloat(kdEl.value) : NaN;
            if (
              isNaN(kp) || kp < 0.1 || kp > 500 ||
              isNaN(ki) || ki < 0 || ki > 10 ||
              isNaN(kd) || kd < 0 || kd > 50000
            ) {
              if (warnEl) {
                warnEl.style.display = 'block';
                warnEl.textContent = 'Invalid PID range (Kp: 0.1-500, Ki: 0-10, Kd: 0-50000)';
              }
              return;
            }
            try {
              await this._hass.callService('multizone_thermostat', 'set_pid_parameters', {
                climate_entity: this._config.entity,
                kp,
                ki,
                kd,
                seed_autotuner: true,
              });
              closeModal();
            } catch (err) {
              if (warnEl) {
                warnEl.style.display = 'block';
                warnEl.textContent = (err && err.message) || String(err) || 'Service error';
              }
            }
            return;
          }
          const inputEl = this.shadowRoot.getElementById('pid-modal-input');
          const parsed = inputEl ? parseFloat(inputEl.value) : NaN;
          const pKey = this._activePidParam.toLowerCase();
          const bounds = { kp: [0.1, 500], ki: [0, 10], kd: [0, 50000] }[pKey] || [0, 50000];
          if (isNaN(parsed) || parsed < bounds[0] || parsed > bounds[1]) {
            if (warnEl) {
              warnEl.style.display = 'block';
              warnEl.textContent = `Invalid ${this._activePidParam} range (${bounds[0]} - ${bounds[1]})`;
            }
            return;
          }
          try {
            await this._hass.callService('multizone_thermostat', 'set_pid_parameters', {
              climate_entity: this._config.entity,
              [pKey]: parsed,
              unlock: true,
            });
            closeModal();
          } catch (err) {
            if (warnEl) {
              warnEl.style.display = 'block';
              warnEl.textContent = (err && err.message) || String(err) || 'Service error';
            }
          }
        }
      });
    }
  }

  _setPidEditAction(action) {
    const t = (k) => getTranslation(this._hass, k);
    this._pidEditAction = action === 'seed' ? 'seed' : 'manual';
    const manualTab = this.shadowRoot.getElementById('pid-tab-manual');
    const seedTab = this.shadowRoot.getElementById('pid-tab-seed');
    const warnEl = this.shadowRoot.getElementById('pid-modal-warn');
    const inputWrap = this.shadowRoot.getElementById('pid-modal-input-wrap');
    const seedWrap = this.shadowRoot.getElementById('pid-modal-seed-wrap');
    const restoreBtn = this.shadowRoot.getElementById('pid-modal-restore');
    const confirmBtn = this.shadowRoot.getElementById('pid-modal-confirm');

    if (manualTab) manualTab.classList.toggle('active', this._pidEditAction === 'manual');
    if (seedTab) seedTab.classList.toggle('active', this._pidEditAction === 'seed');
    if (warnEl) {
      warnEl.innerText = this._pidEditAction === 'seed' ? t('pid_modal_seed_info') : t('pid_modal_warn');
    }
    if (inputWrap) inputWrap.style.display = this._pidEditAction === 'manual' ? 'block' : 'none';
    if (seedWrap) seedWrap.style.display = this._pidEditAction === 'seed' ? 'grid' : 'none';
    if (restoreBtn) {
      const overrides = (this._latestPidInfo && this._latestPidInfo.overrides) || [];
      restoreBtn.style.display = (this._pidEditAction === 'manual' && overrides.includes(this._activePidParam))
        ? 'inline-block'
        : 'none';
      restoreBtn.innerText = t('pid_modal_restore');
    }
    if (confirmBtn) {
      confirmBtn.className = 'pid-btn pid-btn-save';
      confirmBtn.innerText = this._pidEditAction === 'seed' ? t('pid_modal_seed_save') : t('pid_modal_save');
    }
  }

  _openPidEditModal(param) {
    const t = (k) => getTranslation(this._hass, k);
    this._modalMode = 'edit';
    this._activePidParam = param;

    const specs = {
      Kp: { min: 0.1, max: 500, step: 0.1 },
      Ki: { min: 0, max: 10, step: 0.0001 },
      Kd: { min: 0, max: 50000, step: 1 },
    }[param];

    const titleEl = this.shadowRoot.getElementById('pid-modal-title');
    const modeTabs = this.shadowRoot.getElementById('pid-modal-mode-tabs');
    const manualTab = this.shadowRoot.getElementById('pid-tab-manual');
    const seedTab = this.shadowRoot.getElementById('pid-tab-seed');
    const scaleNoteEl = this.shadowRoot.getElementById('pid-modal-scale-note');
    const labelEl = this.shadowRoot.getElementById('pid-modal-input-label');
    const inputEl = this.shadowRoot.getElementById('pid-modal-input');
    const seedKpEl = this.shadowRoot.getElementById('pid-seed-kp');
    const seedKiEl = this.shadowRoot.getElementById('pid-seed-ki');
    const seedKdEl = this.shadowRoot.getElementById('pid-seed-kd');
    const cancelBtn = this.shadowRoot.getElementById('pid-modal-cancel');
    const valEl = this.shadowRoot.getElementById(`pid-val-${param.toLowerCase()}`);
    const backdrop = this.shadowRoot.getElementById('pid-modal-backdrop');

    if (titleEl) titleEl.innerText = `⚠️ ${t('pid_modal_title')} (${param})`;
    if (modeTabs) modeTabs.style.display = 'flex';
    if (manualTab) manualTab.innerText = t('pid_mode_manual');
    if (seedTab) seedTab.innerText = t('pid_mode_seed');
    if (scaleNoteEl) {
      scaleNoteEl.style.display = 'block';
      scaleNoteEl.innerText = t('pid_modal_scale_note');
    }
    if (labelEl) labelEl.innerText = `${t('pid_modal_value')} (${param})`;
    if (inputEl && specs) {
      inputEl.min = String(specs.min);
      inputEl.max = String(specs.max);
      inputEl.step = String(specs.step);
      const curNum = valEl ? parseFloat(valEl.innerText) : NaN;
      inputEl.value = isNaN(curNum) ? '0' : String(curNum);
    }
    const latest = this._latestPidInfo || {};
    if (seedKpEl) seedKpEl.value = (latest.kp !== null && latest.kp !== undefined && Number(latest.kp) > 0) ? String(latest.kp) : '100';
    if (seedKiEl) seedKiEl.value = (latest.ki !== null && latest.ki !== undefined) ? String(latest.ki) : '0.1';
    if (seedKdEl) seedKdEl.value = (latest.kd !== null && latest.kd !== undefined) ? String(latest.kd) : '0';
    if (cancelBtn) cancelBtn.innerText = t('pid_modal_cancel');
    this._setPidEditAction('manual');
    if (backdrop) backdrop.classList.add('open');
  }

  _openResetModal() {
    const t = (k) => getTranslation(this._hass, k);
    this._modalMode = 'reset';
    this._activePidParam = null;

    const titleEl = this.shadowRoot.getElementById('pid-modal-title');
    const modeTabs = this.shadowRoot.getElementById('pid-modal-mode-tabs');
    const warnEl = this.shadowRoot.getElementById('pid-modal-warn');
    const scaleNoteEl = this.shadowRoot.getElementById('pid-modal-scale-note');
    const inputWrap = this.shadowRoot.getElementById('pid-modal-input-wrap');
    const seedWrap = this.shadowRoot.getElementById('pid-modal-seed-wrap');
    const cancelBtn = this.shadowRoot.getElementById('pid-modal-cancel');
    const restoreBtn = this.shadowRoot.getElementById('pid-modal-restore');
    const confirmBtn = this.shadowRoot.getElementById('pid-modal-confirm');
    const backdrop = this.shadowRoot.getElementById('pid-modal-backdrop');

    if (titleEl) titleEl.innerText = `🔄 ${t('pid_reset_title')}`;
    if (modeTabs) modeTabs.style.display = 'none';
    if (warnEl) warnEl.innerText = t('pid_reset_confirm_msg');
    if (scaleNoteEl) scaleNoteEl.style.display = 'none';
    if (inputWrap) inputWrap.style.display = 'none';
    if (seedWrap) seedWrap.style.display = 'none';
    if (cancelBtn) cancelBtn.innerText = t('pid_modal_cancel');
    if (restoreBtn) restoreBtn.style.display = 'none';
    if (confirmBtn) {
      confirmBtn.className = 'pid-btn pid-btn-danger';
      confirmBtn.innerText = t('pid_reset_confirm_btn');
    }
    if (backdrop) backdrop.classList.add('open');
  }

  _openRestoreBackupModal() {
    const t = (k) => getTranslation(this._hass, k);
    this._modalMode = 'restore_backup';
    this._activePidParam = null;

    const titleEl = this.shadowRoot.getElementById('pid-modal-title');
    const modeTabs = this.shadowRoot.getElementById('pid-modal-mode-tabs');
    const warnEl = this.shadowRoot.getElementById('pid-modal-warn');
    const scaleNoteEl = this.shadowRoot.getElementById('pid-modal-scale-note');
    const inputWrap = this.shadowRoot.getElementById('pid-modal-input-wrap');
    const seedWrap = this.shadowRoot.getElementById('pid-modal-seed-wrap');
    const cancelBtn = this.shadowRoot.getElementById('pid-modal-cancel');
    const restoreBtn = this.shadowRoot.getElementById('pid-modal-restore');
    const confirmBtn = this.shadowRoot.getElementById('pid-modal-confirm');
    const backdrop = this.shadowRoot.getElementById('pid-modal-backdrop');

    const bp = this._latestBackupPid;
    const bpText = (bp && bp.Kp !== undefined)
      ? ` (Kp: ${bp.Kp}, Ki: ${bp.Ki}, Kd: ${bp.Kd})`
      : '';

    if (titleEl) titleEl.innerText = `↩️ ${t('pid_restore_backup_title')}`;
    if (modeTabs) modeTabs.style.display = 'none';
    if (warnEl) warnEl.innerText = `${t('pid_restore_backup_confirm_msg')}${bpText}`;
    if (scaleNoteEl) scaleNoteEl.style.display = 'none';
    if (inputWrap) inputWrap.style.display = 'none';
    if (seedWrap) seedWrap.style.display = 'none';
    if (cancelBtn) cancelBtn.innerText = t('pid_modal_cancel');
    if (restoreBtn) restoreBtn.style.display = 'none';
    if (confirmBtn) {
      confirmBtn.className = 'pid-btn pid-btn-save';
      confirmBtn.innerText = t('pid_restore_backup_confirm_btn');
    }
    if (backdrop) backdrop.classList.add('open');
  }

  updateCard() {
    if (!this._hass || !this._hass.states) return;
    if (!this._hass || !this._rendered || !this._config || !this._config.entity) return;

    try {
      const t = (k) => getTranslation(this._hass, k);
      const climateId = this._config.entity;
      const climateState = this._hass.states[climateId];
      if (!climateState) return;

      const entityAttrs = climateState.attributes || {};
      const zoneRole = entityAttrs.zone_role || 'hydronic';
      const isDiagnostic = zoneRole === 'diagnostic_only';
      const isIndependent = zoneRole === 'independent';
      const canonicalZoneId = entityAttrs.zone_id || climateId;
      this._resolvedZoneId = canonicalZoneId;
      this._isDiagnosticZone = isDiagnostic;
      this._isNonCentralRole = isDiagnostic || isIndependent;

      let title;
      if (this._config.title) {
        title = String(this._config.title)
          .replace(/^Virtual Thermostats VT /i, '')
          .replace(/^Heating Zones(?: Zone)? /i, '')
          .replace(/\s+(?:Energy Class|Classe Energetica)$/i, '');
        const dupMatch = title.match(/^(?:Zona|Zone)\s+(.+?)\s+(?:Zona|Zone)\s+(.+)$/i);
        if (dupMatch && dupMatch[1].trim().toLowerCase() === dupMatch[2].trim().toLowerCase()) {
          title = dupMatch[1].trim();
        }
      } else {
        title = cleanZoneTitle(entityAttrs.zone_name || entityAttrs.friendly_name || climateId, climateState);
      }
      let slug = canonicalZoneId
        .replace("climate.multizone_thermostat_", "")
        .replace("climate.", "")
        .replace("sensor.multizone_thermostat_", "")
        .replace("sensor.", "");
      const cleanSlug = slug.replace(/^zona_/, "");
      const isSlugMatch = (id) => {
        if (typeof isZoneEntityMatch === 'function') return isZoneEntityMatch(id, cleanSlug);
        const objId = (id.includes('.') ? id.split('.')[1] : id).toLowerCase();
        const cSlug = cleanSlug.toLowerCase();
        let stripped = objId.replace(/^(multizone_thermostat_|zona_|zone_)/, '');
        if (stripped === cSlug) return true;
        const sfxs = ['_energy_class', '_classe_energetica', '_thermal_retention', '_tempo_ritenzione_termica', '_tempo_di_ritenzione_termica', '_radiator_sizing', '_dimensionamento_radiatore', '_anomaly', '_anomalia', '_passive_heat', '_apporto_passivo', '_battery', '_batteria', '_heating_rate', '_cooling_rate', '_thermal_loss', '_duty_cycle', '_mode', '_modalita_zona'];
        for (const sfx of sfxs) {
          if (stripped.endsWith(sfx) && stripped.slice(0, -sfx.length) === cSlug) return true;
        }
        return objId.endsWith('_' + cSlug) || objId.endsWith('_zona_' + cSlug);
      };

      let energyEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
        k.startsWith('sensor.') && (k.includes('energy_class') || k.includes('classe_energetica')) && isSlugMatch(k)
      );
      if (!energyEntity && isDiagnostic && climateId.startsWith('sensor.')) {
        energyEntity = climateId;
      }
      const retentionEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
        k.startsWith('sensor.') && (k.includes('thermal_retention') || k.includes('tempo_ritenzione_termica') || k.includes('tempo_di_ritenzione_termica')) && isSlugMatch(k)
      );
      const sizingEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
        k.startsWith('sensor.') && (k.includes('radiator_sizing') || k.includes('dimensionamento_radiatore')) && isSlugMatch(k)
      );
      const anomalyEntity = this._hass && this._hass.states && Object.keys(this._hass.states).find(k => k.startsWith('binary_sensor.') && (k.includes('anomaly') || k.includes('anomalia')) && isSlugMatch(k));

      const titleEl = this.shadowRoot.getElementById('zone-title');
      const tempSubEl = this.shadowRoot.getElementById('temp-sub');
      const badgeEl = this.shadowRoot.getElementById('energy-badge');
      const modeBadge = this.shadowRoot.getElementById('zone-mode-badge');
      const retentionLabel = this.shadowRoot.getElementById('retention-label');
      const retentionUnit = this.shadowRoot.getElementById('retention-unit');
      const retentionVal = this.shadowRoot.getElementById('retention-val');
      const retentionEval = this.shadowRoot.getElementById('retention-eval');
      const sizingLabel = this.shadowRoot.getElementById('sizing-label');
      const sizingVal = this.shadowRoot.getElementById('sizing-val');
      const sizingEval = this.shadowRoot.getElementById('sizing-eval');
      const valveStatusLabel = this.shadowRoot.getElementById('valve-status-label');
      const valveDot = this.shadowRoot.getElementById('valve-dot');
      const valveText = this.shadowRoot.getElementById('valve-text');
      const batteryText = this.shadowRoot.getElementById('battery-text');
      const batteryIcon = this.shadowRoot.getElementById('battery-icon');

      const sizingBox = this.shadowRoot.getElementById('sizing-box');
      if (sizingBox) sizingBox.style.display = isDiagnostic ? 'none' : '';
      const pidPanel = this.shadowRoot.getElementById('pid-panel');
      if (pidPanel) pidPanel.style.display = isDiagnostic ? 'none' : '';

      if (retentionLabel) retentionLabel.innerText = t('retention_label');
      if (retentionUnit) retentionUnit.innerText = t('hours');
      if (sizingLabel) sizingLabel.innerText = t('sizing_label');
      if (valveStatusLabel) valveStatusLabel.innerText = t('valve_status');
      const zoneChartsLbl = this.shadowRoot.getElementById('zone-charts-label');
      if (zoneChartsLbl) zoneChartsLbl.innerText = t('tel_zone_charts_btn');

      // Robust determination of zone mode (primary, secondary, bypass)
      let zoneMode = "primary";
      const switchEntity = (isDiagnostic || isIndependent) ? null : autoDiscoverSwitch(this._hass, climateId);
      if (!isDiagnostic && !isIndependent) {
        if (switchEntity && this._hass.states[switchEntity]) {
          const sState = this._hass.states[switchEntity];
          if (switchEntity.startsWith("switch.")) {
            zoneMode = (sState.state === "off") ? "bypass" : "primary";
          } else {
            zoneMode = sState.state || "primary";
          }
        } else if (entityAttrs.zone_mode) {
          zoneMode = entityAttrs.zone_mode;
        } else {
          const selectObj = Object.values(this._hass.states).find(s => 
            s.entity_id && (s.entity_id.startsWith('select.') || s.entity_id.startsWith('switch.')) && (
              (s.attributes && s.attributes.climate_entity === climateId) ||
              (isSlugMatch(s.entity_id) && (s.entity_id.includes('mode') || s.entity_id.includes('zone') || s.entity_id.includes('modalita')))
            )
          );
          if (selectObj && selectObj.state) {
            zoneMode = selectObj.state;
          }
        }
      }

      if (titleEl) titleEl.innerText = title;

      if (tempSubEl) {
        if (isDiagnostic) {
          const tsId = entityAttrs.temp_sensor;
          const tsState = tsId ? this._hass.states[tsId] : null;
          const rawTemp = tsState && !['unavailable', 'unknown'].includes(tsState.state) ? parseFloat(tsState.state) : NaN;
          const curText = !isNaN(rawTemp) ? rawTemp.toFixed(1) : '--';
          tempSubEl.innerText = `${curText}${getTempUnit(this._hass)} • ${t('zone_role_diagnostic')}`;
        } else {
          const cur = entityAttrs.current_temperature;
          const tgt = entityAttrs.temperature;
          const curText = (cur !== undefined && cur !== null) ? cur : '--';
          const tgtText = (tgt !== undefined && tgt !== null) ? tgt : '--';
          if (zoneMode === "bypass") {
            tempSubEl.innerText = `${curText}${getTempUnit(this._hass)} / (${t('bypassed_tag')})`;
          } else {
            tempSubEl.innerText = `${curText}${getTempUnit(this._hass)} / ${t('target')} ${tgtText}${getTempUnit(this._hass)}`;
          }
        }
      }

      this._currentZoneMode = zoneMode;
      this._currentSwitchEntity = switchEntity;

      if (modeBadge) {
        if (!this._modeListenerAttached && switchEntity) {
          this._modeListenerAttached = true;
          modeBadge.addEventListener('click', (e) => {
            e.stopPropagation();
            if (this._isNonCentralRole) return;
            const activeSwitchEntity = this._currentSwitchEntity;
            const activeZoneMode = this._currentZoneMode || 'primary';
            if (!activeSwitchEntity) return;
            if (activeSwitchEntity.startsWith('select.')) {
              const modes = ['primary', 'secondary', 'bypass'];
              const curIdx = modes.indexOf(activeZoneMode);
              const nextMode = modes[(curIdx + 1) % modes.length];
              this._hass.callService('select', 'select_option', {
                entity_id: activeSwitchEntity,
                option: nextMode
              });
            } else if (activeSwitchEntity.startsWith('switch.')) {
              this._hass.callService('switch', 'toggle', {
                entity_id: activeSwitchEntity
              });
            }
          });
        }

        if (isDiagnostic) {
          modeBadge.innerText = t('zone_role_diagnostic');
          modeBadge.style.cursor = "default";
          modeBadge.style.background = "rgba(139, 92, 246, 0.2)";
          modeBadge.style.color = "#c4b5fd";
          modeBadge.style.border = "1px solid rgba(139, 92, 246, 0.35)";
        } else if (isIndependent) {
          modeBadge.innerText = t('zone_role_independent');
          modeBadge.style.cursor = "default";
          modeBadge.style.background = "rgba(20, 184, 166, 0.2)";
          modeBadge.style.color = "#5eead4";
          modeBadge.style.border = "1px solid rgba(20, 184, 166, 0.35)";
        } else if (zoneMode === "bypass") {
          modeBadge.innerText = t('bypassed_tag');
          modeBadge.style.cursor = "pointer";
          modeBadge.style.background = "rgba(100, 116, 139, 0.25)";
          modeBadge.style.color = "#94a3b8";
          modeBadge.style.border = "1px solid rgba(148, 163, 184, 0.3)";
        } else if (zoneMode === "secondary") {
          modeBadge.innerText = t('secondary_tag');
          modeBadge.style.cursor = "pointer";
          modeBadge.style.background = "rgba(168, 85, 247, 0.2)";
          modeBadge.style.color = "#c084fc";
          modeBadge.style.border = "1px solid rgba(168, 85, 247, 0.3)";
        } else {
          modeBadge.innerText = t('primary_tag');
          modeBadge.style.cursor = "pointer";
          modeBadge.style.background = "rgba(59, 130, 246, 0.2)";
          modeBadge.style.color = "#60a5fa";
          modeBadge.style.border = "1px solid rgba(59, 130, 246, 0.3)";
        }
      }

      const eState = energyEntity ? this._hass.states[energyEntity] : null;
      const energyClass = (eState && !['unavailable', 'unknown'].includes(eState.state)) ? eState.state : "--";
      const colors = {
        'A4': '#00873d', 'A': '#139f37', 'B': '#55b726', 'C': '#96c818',
        'D': '#e0d100', 'E': '#f39200', 'F': '#e64213', 'G': '#cb0019'
      };

      if (badgeEl) {
        badgeEl.innerText = energyClass;
        if (colors[energyClass]) {
          badgeEl.style.backgroundColor = colors[energyClass];
          badgeEl.style.color = (['C', 'D'].includes(energyClass)) ? '#111' : '#fff';
        } else {
          badgeEl.style.backgroundColor = '#64748b';
          badgeEl.style.color = '#fff';
        }
      }

      ['A4', 'A', 'B', 'C', 'D', 'E', 'F', 'G'].forEach(cls => {
        const stepEl = this.shadowRoot.getElementById('step-' + cls);
        if (stepEl) {
          if (cls === energyClass) {
            stepEl.classList.add('active');
          } else {
            stepEl.classList.remove('active');
          }
        }
      });

      const rState = retentionEntity ? this._hass.states[retentionEntity] : null;
      if (retentionVal) {
        if (rState && !['unavailable', 'unknown'].includes(rState.state)) {
          const r = parseFloat(rState.state);
          retentionVal.innerText = isNaN(r) ? "--" : r.toFixed(1);
          if (retentionEval) {
            if (isNaN(r)) retentionEval.innerText = t('learning');
            else if (r >= 6.0) retentionEval.innerText = t('opt_insulation');
            else if (r >= 3.5) retentionEval.innerText = t('med_insulation');
            else retentionEval.innerText = t('fast_dispersion');
          }
        } else {
          retentionVal.innerText = "--";
          if (retentionEval) retentionEval.innerText = "--";
        }
      }

      const sState = sizingEntity ? this._hass.states[sizingEntity] : null;
      if (sizingVal) {
        if (sState && !['unavailable', 'unknown'].includes(sState.state)) {
          sizingVal.innerText = sState.state;
          if (sizingEval) {
            if (sState.state === "Optimal" || sState.state === "Ottimale") {
              sizingEval.innerText = t('sizing_opt');
              sizingEval.style.color = "#34d399";
            } else if (sState.state === "Undersized" || sState.state === "Sottodimensionato") {
              sizingEval.innerText = t('sizing_under');
              sizingEval.style.color = "#f87171";
            } else if (sState.state === "Oversized" || sState.state === "Sovradimensionato") {
              sizingEval.innerText = t('sizing_over');
              sizingEval.style.color = "#fbbf24";
            } else {
              sizingEval.innerText = t('sizing_waiting');
              sizingEval.style.color = "#94a3b8";
            }
          }
        } else {
          sizingVal.innerText = "--";
          if (sizingEval) {
            sizingEval.innerText = "--";
            sizingEval.style.color = "#94a3b8";
          }
        }
      }

      const aState = anomalyEntity ? this._hass.states[anomalyEntity] : null;
      const passiveHeatSwitch = this._hass && this._hass.states && Object.keys(this._hass.states).find(k => 
        k.startsWith('switch.') && (k.includes('passive_heat') || k.includes('apporto_passivo')) && isSlugMatch(k)
      );
      const swState = passiveHeatSwitch ? this._hass.states[passiveHeatSwitch] : null;
      const allowPassive = (swState && swState.state === 'on') || (climateState.attributes && climateState.attributes.allow_passive_heat);

      const valveStatusEl = this.shadowRoot.getElementById('valve-status');
      if (valveStatusEl) {
        if (!isDiagnostic && !this._valveListenerAttached) {
          this._valveListenerAttached = true;
          valveStatusEl.style.cursor = 'pointer';
          valveStatusEl.addEventListener('click', (e) => {
            e.stopPropagation();
            if (this._isDiagnosticZone) return;
            const sw = this._hass && this._hass.states && Object.keys(this._hass.states).find(k => 
              k.startsWith('switch.') && (k.includes('passive_heat') || k.includes('apporto_passivo')) && isSlugMatch(k)
            );
            if (sw) {
              this._hass.callService('switch', 'toggle', { entity_id: sw });
            }
          });
        }
        if (isDiagnostic) {
          valveStatusEl.style.cursor = 'default';
          valveStatusEl.title = t('zone_role_diagnostic');
        } else {
          valveStatusEl.style.cursor = 'pointer';
          valveStatusEl.title = allowPassive 
            ? getTranslation(this._hass, 'passive_heat_active_tooltip') 
            : getTranslation(this._hass, 'passive_heat_inactive_tooltip');
        }
      }

      if (valveDot && valveText) {
        const hasAnomaly = aState && aState.state === "on";
        if (hasAnomaly) {
          valveDot.className = "pulse-dot pulse-red";
          valveText.innerText = (aState.attributes && aState.attributes.details) || getTranslation(this._hass, 'anomaly_detected');
          valveText.style.color = "#f87171";
        } else if (isDiagnostic) {
          valveDot.className = "pulse-dot pulse-green";
          valveText.innerText = t('zone_role_diagnostic');
          valveText.style.color = "#c4b5fd";
        } else if (zoneMode === "bypass") {
          valveDot.className = "pulse-dot pulse-green";
          valveText.innerText = allowPassive ? `${t('valve_closed_bypass')} (${t('passive_heat_active')})` : t('valve_closed_bypass');
          valveText.style.color = "#94a3b8";
        } else {
          valveDot.className = "pulse-dot pulse-green";
          valveText.innerText = allowPassive ? `${t('valve_ok')} (${t('passive_heat_active')})` : t('valve_ok');
          valveText.style.color = "#34d399";
        }
      }

      if (batteryText && batteryIcon) {
        let batVal = null;
        if (climateState.attributes && climateState.attributes.battery_level !== undefined && climateState.attributes.battery_level !== null) {
          batVal = climateState.attributes.battery_level;
        } else if (this._hass && this._hass.states) {
          const checkEntityBattery = (entId) => {
            if (!entId) return null;
            const clean = entId.replace('sensor.', '').replace('climate.', '').replace(/_temperature|_temp|_current_temperature$/, '');
            const candidateKeys = [
              `sensor.${clean}_battery`,
              `sensor.${clean}_battery_level`,
            ];
            for (const cand of candidateKeys) {
              if (this._hass.states[cand] && !['unavailable', 'unknown'].includes(this._hass.states[cand].state)) {
                const p = parseFloat(this._hass.states[cand].state);
                if (!isNaN(p)) return Math.round(p);
              }
            }
            const targetState = this._hass.states[entId];
            if (targetState && targetState.attributes) {
              for (const attr of ['battery', 'battery_level', 'battery_percent']) {
                if (targetState.attributes[attr] !== undefined) {
                  const p = parseFloat(targetState.attributes[attr]);
                  if (!isNaN(p)) return Math.round(p);
                }
              }
            }
            return null;
          };

          const tempSensorId = (climateState.attributes && (climateState.attributes.temp_sensor || climateState.attributes.temperature_sensor)) || null;
          if (tempSensorId) {
            batVal = checkEntityBattery(tempSensorId);
          }
          if (batVal === null && climateState.attributes && Array.isArray(climateState.attributes.climates)) {
            for (const trv of climateState.attributes.climates) {
              const trvBat = checkEntityBattery(trv);
              if (trvBat !== null) {
                batVal = trvBat;
                break;
              }
            }
          }
          if (batVal === null) {
            const batEntity = Object.keys(this._hass.states).find(k => 
              k.startsWith('sensor.') && 
              (k.includes('battery') || k.includes('batteria')) && 
              isSlugMatch(k) &&
              !['unavailable', 'unknown'].includes(this._hass.states[k].state)
            );
            if (batEntity && this._hass.states[batEntity]) {
              const parsed = parseFloat(this._hass.states[batEntity].state);
              if (!isNaN(parsed)) {
                batVal = Math.round(parsed);
              }
            }
          }
        }

        if (batVal !== null && batVal !== undefined) {
          batteryText.innerText = batVal + "%";
          if (batVal > 80) {
            batteryIcon.icon = "mdi:battery";
            batteryIcon.style.color = "#10b981";
          } else if (batVal > 40) {
            batteryIcon.icon = "mdi:battery-50";
            batteryIcon.style.color = "#f39c12";
          } else if (batVal > 15) {
            batteryIcon.icon = "mdi:battery-20";
            batteryIcon.style.color = "#e67e22";
          } else {
            batteryIcon.icon = "mdi:battery-alert";
            batteryIcon.style.color = "#ef4444";
          }
        } else {
          batteryText.innerText = "--%";
          batteryIcon.icon = "mdi:battery-unknown";
          batteryIcon.style.color = "var(--secondary-text-color, #94a3b8)";
        }
      }

      if (isDiagnostic) return;

      // PID & Autotuner Display
      const attrs = climateState.attributes || {};
      const autotuneSensorKey = this._hass && this._hass.states && Object.keys(this._hass.states).find(k =>
        k.startsWith('sensor.') && k.includes('autotun') && (isSlugMatch(k) || k.includes(slug))
      );
      const autotuneStateObj = autotuneSensorKey ? this._hass.states[autotuneSensorKey] : null;
      const autoAttrs = (autotuneStateObj && autotuneStateObj.attributes) || {};

      const readNumFallback = (paramLower) => {
        const numKey = Object.keys(this._hass.states).find(k =>
          k.startsWith('number.') && k.includes(`pid_${paramLower}`) && (isSlugMatch(k) || k.includes(slug))
        );
        if (numKey && this._hass.states[numKey]) {
          const parsed = parseFloat(this._hass.states[numKey].state);
          if (!isNaN(parsed)) return parsed;
        }
        return null;
      };

      const kpVal = attrs.pid_kp !== undefined ? attrs.pid_kp : (autoAttrs.Kp !== undefined ? autoAttrs.Kp : readNumFallback('kp'));
      const kiVal = attrs.pid_ki !== undefined ? attrs.pid_ki : (autoAttrs.Ki !== undefined ? autoAttrs.Ki : readNumFallback('ki'));
      const kdVal = attrs.pid_kd !== undefined ? attrs.pid_kd : (autoAttrs.Kd !== undefined ? autoAttrs.Kd : readNumFallback('kd'));
      const overrides = Array.isArray(attrs.pid_manual_overrides)
        ? attrs.pid_manual_overrides
        : (Array.isArray(autoAttrs.manual_overrides) ? autoAttrs.manual_overrides : []);
      const autotuneState = attrs.autotune_state || (autotuneStateObj ? autotuneStateObj.state : null);

      this._latestPidInfo = { kp: kpVal, ki: kiVal, kd: kdVal, overrides };
      this._latestBackupPid = attrs.autotune_backup_pid || null;

      const pidTitleEl = this.shadowRoot.getElementById('pid-section-title');
      if (pidTitleEl) pidTitleEl.innerText = t('pid_section_title');
      const resetLabelEl = this.shadowRoot.getElementById('pid-reset-label');
      if (resetLabelEl) resetLabelEl.innerText = t('pid_reset_btn');
      const restoreBackupBtn = this.shadowRoot.getElementById('pid-restore-backup-btn');
      const restoreBackupLabel = this.shadowRoot.getElementById('pid-restore-backup-label');
      if (restoreBackupLabel) restoreBackupLabel.innerText = t('pid_restore_backup_btn');
      if (restoreBackupBtn) {
        restoreBackupBtn.style.display = attrs.autotune_can_restore ? 'inline-flex' : 'none';
      }

      const pillEl = this.shadowRoot.getElementById('pid-state-pill');
      if (pillEl) {
        if (overrides.length > 0) {
          pillEl.innerText = t('pid_manual_badge');
        } else if (
          autotuneState === 'completed'
          || (
            ((attrs.active_season === 'cool' && attrs.cool_status === 'completed')
              || (attrs.active_season !== 'cool' && attrs.heat_status === 'completed'))
          )
          || (typeof autotuneState === 'string' && (
            autotuneState.includes('Smart PID')
            || autotuneState.includes('Smart PID Attivo')
            || autotuneState.includes('Smart PID Active')
          ))
        ) {
          pillEl.innerText = t('pid_auto_badge');
        } else {
          const cyc = attrs.autotune_cycles !== undefined ? attrs.autotune_cycles : 0;
          const req = attrs.autotune_required_cycles !== undefined ? attrs.autotune_required_cycles : 3;
          pillEl.innerText = `${t('pid_learning_status')} (${cyc}/${req})`;
        }
      }

      const fmtMap = {
        Kp: kpVal !== null && kpVal !== undefined ? Number(kpVal).toFixed(1) : '--',
        Ki: kiVal !== null && kiVal !== undefined ? Number(kiVal).toFixed(4) : '--',
        Kd: kdVal !== null && kdVal !== undefined ? Number(kdVal).toFixed(1) : '--',
      };
      ['Kp', 'Ki', 'Kd'].forEach((param) => {
        const lower = param.toLowerCase();
        const box = this.shadowRoot.getElementById(`pid-box-${lower}`);
        const valEl = this.shadowRoot.getElementById(`pid-val-${lower}`);
        const lockEl = this.shadowRoot.getElementById(`pid-lock-${lower}`);
        const isOverride = overrides.includes(param);
        if (valEl) valEl.innerText = fmtMap[param];
        if (box) {
          box.classList.toggle('manual-override', isOverride);
          box.title = t('pid_click_to_edit');
        }
        if (lockEl) lockEl.innerText = isOverride ? '✏️' : '🔒';
      });
    } catch (err) {
      console.error("Error updating MultizoneThermostatZoneEnergyCard:", err);
    }
  }
}

if (!customElements.get("multizone-thermostat-zone-energy-card")) {
  customElements.define("multizone-thermostat-zone-energy-card", MultizoneThermostatZoneEnergyCard);
}

/* ==================== DASHBOARD STRATEGY ==================== */
/* ==================== MULTIZONE SCHEDULER & SMART RETURN MAIN CARD ==================== */

/* ==================== NATIVE SVG CHART ENGINE (ZERO DEPENDENCIES) ==================== */

function mzBuildSvgChart(cfg, containerId) {
  if (!cfg) return '';
  const W = 680;
  const H = 224;
  const ML = 46;
  const MR = cfg.yRightLabel ? 46 : 18;
  const MT = 18;
  const MB = 30;
  const PW = W - ML - MR;
  const PH = H - MT - MB;
  const axis = Array.isArray(cfg.axis) ? cfg.axis : [];
  const len = axis.length;

  if (len < 2 || !Array.isArray(cfg.series) || cfg.series.length === 0) {
    return `
      <div class="chart-card">
        <div class="chart-head">
          <div class="chart-title">${escapeHtml(cfg.title || '')}</div>
          ${cfg.badge ? `<span class="chart-badge" style="color:${cfg.badgeColor || '#38bdf8'}; border-color:${cfg.badgeColor || '#38bdf8'}44; background:${cfg.badgeColor || '#38bdf8'}18;">${escapeHtml(cfg.badge)}</span>` : ''}
        </div>
        <div class="chart-empty">${escapeHtml(cfg.emptyText || 'Waiting for Recorder data...')}</div>
      </div>
    `;
  }

  let yLeftMin = typeof cfg.yLeftMin === 'number' ? cfg.yLeftMin : 0;
  let yLeftMax = typeof cfg.yLeftMax === 'number' ? cfg.yLeftMax : 100;
  if (Math.abs(yLeftMax - yLeftMin) < 0.01) {
    yLeftMin -= 1;
    yLeftMax += 1;
  }

  let yRightMin = typeof cfg.yRightMin === 'number' ? cfg.yRightMin : 0;
  let yRightMax = typeof cfg.yRightMax === 'number' ? cfg.yRightMax : 100;
  if (Math.abs(yRightMax - yRightMin) < 0.01) {
    yRightMin -= 1;
    yRightMax += 1;
  }

  const xPos = (i) => ML + (i / Math.max(1, len - 1)) * PW;
  const yLeft = (v) => MT + PH - ((v - yLeftMin) / Math.max(0.001, yLeftMax - yLeftMin)) * PH;
  const yRight = (v) => MT + PH - ((v - yRightMin) / Math.max(0.001, yRightMax - yRightMin)) * PH;

  let gridSvg = '';
  for (let g = 0; g <= 4; g++) {
    const frac = g / 4;
    const y = MT + PH - frac * PH;
    const valL = yLeftMin + frac * (yLeftMax - yLeftMin);
    const lblL = Math.abs(valL) >= 10 || Number.isInteger(valL) ? Math.round(valL * 10) / 10 : valL.toFixed(1);
    gridSvg += `<line x1="${ML}" y1="${y.toFixed(1)}" x2="${W - MR}" y2="${y.toFixed(1)}" stroke="rgba(148,163,184,0.13)" stroke-dasharray="3,3" />`;
    gridSvg += `<text x="${ML - 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="end" fill="#94a3b8" font-size="10" font-weight="600">${lblL}</text>`;
    if (cfg.yRightLabel) {
      const valR = yRightMin + frac * (yRightMax - yRightMin);
      const lblR = Math.abs(valR) >= 10 || Number.isInteger(valR) ? Math.round(valR * 10) / 10 : valR.toFixed(1);
      gridSvg += `<text x="${W - MR + 6}" y="${(y + 3.5).toFixed(1)}" text-anchor="start" fill="#94a3b8" font-size="10" font-weight="600">${lblR}</text>`;
    }
  }
  if (cfg.yLeftLabel) {
    gridSvg += `<text x="8" y="${MT + 8}" fill="#64748b" font-size="9.5" font-weight="700">${escapeHtml(cfg.yLeftLabel)}</text>`;
  }
  if (cfg.yRightLabel) {
    gridSvg += `<text x="${W - 8}" y="${MT + 8}" text-anchor="end" fill="#64748b" font-size="9.5" font-weight="700">${escapeHtml(cfg.yRightLabel)}</text>`;
  }

  let xAxisSvg = '';
  for (let t = 0; t <= 4; t++) {
    const idx = Math.round((t / 4) * (len - 1));
    xAxisSvg += `<text x="${xPos(idx).toFixed(1)}" y="${H - 8}" text-anchor="middle" fill="#94a3b8" font-size="10" font-weight="600">${escapeHtml(axis[idx].label || '')}</text>`;
  }

  let bandsSvg = '';
  if (Array.isArray(cfg.bands)) {
    cfg.bands.forEach((b) => {
      const x1 = xPos(b.start);
      const x2 = xPos(b.end);
      const bw = Math.max(4, x2 - x1);
      bandsSvg += `<rect x="${x1.toFixed(1)}" y="${MT}" width="${bw.toFixed(1)}" height="${PH}" fill="${b.color}" rx="2" />`;
      if (b.label && bw > 34) {
        bandsSvg += `<text x="${(x1 + bw / 2).toFixed(1)}" y="${MT + 12}" text-anchor="middle" fill="#e2e8f0" font-size="9" font-weight="700" opacity="0.85">${escapeHtml(b.label)}</text>`;
      }
    });
  }

  let hBandSvg = '';
  if (cfg.hBand && typeof cfg.hBand.minVal === 'number' && typeof cfg.hBand.maxVal === 'number') {
    const yTop = Math.max(MT, Math.min(MT + PH, yLeft(cfg.hBand.maxVal)));
    const yBot = Math.max(MT, Math.min(MT + PH, yLeft(cfg.hBand.minVal)));
    hBandSvg += `<rect x="${ML}" y="${yTop.toFixed(1)}" width="${PW}" height="${Math.max(2, yBot - yTop).toFixed(1)}" fill="${cfg.hBand.color}" />`;
  }

  let refSvg = '';
  if (Array.isArray(cfg.refLines)) {
    cfg.refLines.forEach((r) => {
      const y = r.axis === 'right' ? yRight(r.y) : yLeft(r.y);
      if (y >= MT && y <= MT + PH) {
        refSvg += `<line x1="${ML}" y1="${y.toFixed(1)}" x2="${W - MR}" y2="${y.toFixed(1)}" stroke="${r.color}" stroke-width="1.2" stroke-dasharray="${r.dash || '4,4'}" opacity="0.85" />`;
        if (r.label) {
          refSvg += `<text x="${W - MR - 4}" y="${(y - 4).toFixed(1)}" text-anchor="end" fill="${r.color}" font-size="9.5" font-weight="700">${escapeHtml(r.label)}</text>`;
        }
      }
    });
  }

  let pathsSvg = '';
  const legendItems = [];
  cfg.series.forEach((s) => {
    const yFn = s.axis === 'right' ? yRight : yLeft;
    let d = '';
    let lastValidIdx = -1;
    let firstValidIdx = -1;
    let lastVal = null;

    s.data.forEach((val, idx) => {
      if (val === null || val === undefined || isNaN(val)) return;
      const x = xPos(idx);
      const y = Math.max(MT, Math.min(MT + PH, yFn(val)));
      if (firstValidIdx === -1) {
        d = `M ${x.toFixed(1)} ${y.toFixed(1)}`;
        firstValidIdx = idx;
      } else if (s.step && lastVal !== null) {
        const prevY = Math.max(MT, Math.min(MT + PH, yFn(lastVal)));
        d += ` L ${x.toFixed(1)} ${prevY.toFixed(1)} L ${x.toFixed(1)} ${y.toFixed(1)}`;
      } else {
        d += ` L ${x.toFixed(1)} ${y.toFixed(1)}`;
      }
      lastValidIdx = idx;
      lastVal = val;
    });

    if (d && s.fill && firstValidIdx !== -1 && lastValidIdx !== -1) {
      const baseVal = (s.axis === 'right' ? yRightMin : yLeftMin);
      const baseY = Math.max(MT, Math.min(MT + PH, yFn(Math.max(baseVal, 0))));
      pathsSvg += `<path d="${d} L ${xPos(lastValidIdx).toFixed(1)} ${baseY.toFixed(1)} L ${xPos(firstValidIdx).toFixed(1)} ${baseY.toFixed(1)} Z" fill="${s.fill}" stroke="none" />`;
    }
    if (d) {
      pathsSvg += `<path d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.width || 2}" stroke-linejoin="round" stroke-linecap="round" ${s.dash ? `stroke-dasharray="${s.dash}"` : ''} />`;
    }
    const dispVal = lastVal !== null ? `${lastVal}${s.unit || ''}` : '--';
    legendItems.push(`
      <span class="chart-leg-item">
        <span class="chart-leg-dot" style="background:${s.color};"></span>
        <span>${escapeHtml(s.name)}: <b>${escapeHtml(dispVal)}</b></span>
      </span>
    `);
  });

  return `
    <div class="chart-card">
      <div class="chart-head">
        <div class="chart-title">${escapeHtml(cfg.title || '')}</div>
        ${cfg.badge ? `<span class="chart-badge" style="color:${cfg.badgeColor || '#38bdf8'}; border-color:${cfg.badgeColor || '#38bdf8'}44; background:${cfg.badgeColor || '#38bdf8'}18;">${escapeHtml(cfg.badge)}</span>` : ''}
      </div>
      ${cfg.banner ? `<div class="chart-banner">ℹ️ ${escapeHtml(cfg.banner)}</div>` : ''}
      <div class="chart-svg-wrap" data-chart-id="${escapeHtml(containerId)}">
        <svg viewBox="0 0 ${W} ${H}" class="chart-svg">
          ${bandsSvg}${hBandSvg}${gridSvg}${refSvg}${pathsSvg}${xAxisSvg}
          <line class="hover-line" x1="0" y1="${MT}" x2="0" y2="${MT + PH}" stroke="#cbd5e1" stroke-width="1" stroke-dasharray="3,3" style="display:none;" />
        </svg>
        <div class="chart-tooltip" style="display:none;"></div>
      </div>
      <div class="chart-legend">${legendItems.join('')}</div>
    </div>
  `;
}

function mzBindChartTooltips(shadowRoot, chartConfigs) {
  if (!shadowRoot || !chartConfigs) return;
  shadowRoot.querySelectorAll('.chart-svg-wrap').forEach((wrap) => {
    const cid = wrap.dataset.chartId;
    const cfg = chartConfigs[cid];
    if (!cfg || !Array.isArray(cfg.axis) || cfg.axis.length < 2) return;
    const svg = wrap.querySelector('.chart-svg');
    const hoverLine = wrap.querySelector('.hover-line');
    const tip = wrap.querySelector('.chart-tooltip');
    if (!svg || !hoverLine || !tip) return;

    const W = 680;
    const ML = 46;
    const MR = cfg.yRightLabel ? 46 : 18;
    const PW = W - ML - MR;

    const handleMove = (clientX) => {
      const rect = svg.getBoundingClientRect();
      if (!rect || rect.width <= 0) return;
      const svgX = ((clientX - rect.left) / rect.width) * W;
      const frac = Math.max(0, Math.min(1, (svgX - ML) / PW));
      const idx = Math.round(frac * (cfg.axis.length - 1));
      const xSnap = ML + (idx / Math.max(1, cfg.axis.length - 1)) * PW;

      hoverLine.setAttribute('x1', xSnap.toFixed(1));
      hoverLine.setAttribute('x2', xSnap.toFixed(1));
      hoverLine.style.display = '';

      const rows = cfg.series.map((s) => {
        const v = s.data[idx];
        const disp = (v !== null && v !== undefined && !isNaN(v)) ? `${v}${s.unit || ''}` : '--';
        return `
          <div style="display:flex;justify-content:space-between;gap:12px;">
            <span style="color:${s.color};font-weight:700;">● ${escapeHtml(s.name)}</span>
            <b>${escapeHtml(disp)}</b>
          </div>
        `;
      }).join('');
      tip.innerHTML = `<div style="font-weight:800;color:#94a3b8;margin-bottom:4px;">🕒 ${escapeHtml(cfg.axis[idx].label || '')}</div>${rows}`;
      tip.style.display = 'block';
      if (frac > 0.58) {
        tip.style.left = 'auto';
        tip.style.right = `${Math.max(12, ((W - xSnap) / W) * rect.width + 12)}px`;
      } else {
        tip.style.right = 'auto';
        tip.style.left = `${Math.max(12, (xSnap / W) * rect.width + 12)}px`;
      }
    };

    svg.addEventListener('mousemove', (e) => handleMove(e.clientX));
    svg.addEventListener('touchmove', (e) => {
      if (e.touches && e.touches[0]) handleMove(e.touches[0].clientX);
    }, { passive: true });
    svg.addEventListener('mouseleave', () => {
      hoverLine.style.display = 'none';
      tip.style.display = 'none';
    });
  });
}
/* ==================== DEDICATED TELEMETRY & ADAPTIVE CHARTS CARD ==================== */

class MultizoneThermostatTelemetryCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._target = 'plant';
    this._timeframe = '24h';
    this._historyCache = {};
    this._pendingKey = null;
    this._chartConfigs = {};
    this._copiedNotice = false;
    this._lastUpdateMs = 0;
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
    if (this._config.initial_target) {
      this._target = this._config.initial_target;
    }
  }

  getCardSize() {
    return 8;
  }

  connectedCallback() {
    this._styleListener = () => this.render();
    window.addEventListener('mz-style-changed', this._styleListener);
    try {
      const requested = sessionStorage.getItem('mz_telemetry_target');
      if (requested) {
        this._target = requested;
      }
    } catch (e) {}
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
    if (this._copiedTimer) {
      clearTimeout(this._copiedTimer);
      this._copiedTimer = null;
    }
  }

  set hass(hass) {
    this._hass = hass;
    try {
      const requested = sessionStorage.getItem('mz_telemetry_target');
      if (requested && requested !== this._consumedTarget) {
        this._consumedTarget = requested;
        this._target = requested;
      }
    } catch (e) {}
    const now = Date.now();
    if (!this._renderedOnce || now - this._lastUpdateMs > 1500) {
      this._lastUpdateMs = now;
      this.render();
      this._ensureHistoryLoaded();
    }
  }

  _t(k) {
    return getTranslation(this._hass, k);
  }

  _discoverPlantAndZones() {
    const states = (this._hass && this._hass.states) ? this._hass.states : {};
    const keys = Object.keys(states);

    const findSensor = (keywords) => keys.find((k) =>
      k.startsWith('sensor.') && keywords.some((kw) => k.includes(kw))
    ) || null;
    const findBinary = (keywords) => keys.find((k) =>
      k.startsWith('binary_sensor.') && keywords.some((kw) => k.includes(kw))
    ) || null;

    const plant = {
      masterDemand: findSensor(['master_control_master_demand', 'master_demand']),
      plantHealth: findSensor(['plant_health', 'stato_salute_impianto']),
      cycles: findSensor(['boiler_cycles_per_hour', 'frequenza_accensioni_caldaia']),
      runtime: findSensor(['boiler_daily_runtime', 'ore_funzionamento_caldaia_24h']),
      anomaly: findBinary(['plant_anomaly']),
    };

    const zones = [];
    for (const entityId of keys) {
      if (entityId.startsWith('select.') || entityId.startsWith('switch.')) {
        const st = states[entityId];
        if (entityId.includes('pid_') || entityId.includes('split_') || (st && st.attributes && st.attributes.multizone_type === 'pid_manual_unlock')) continue;
        const climateId = st && st.attributes ? st.attributes.climate_entity : null;
        if (climateId && states[climateId] && !zones.some((z) => z.climate === climateId)) {
          const title = cleanZoneTitle(states[climateId].attributes.zone_name || states[climateId].attributes.friendly_name || climateId, states[climateId]);
          zones.push({ climate: climateId, title });
        }
      }
    }
    for (const entityId of keys) {
      const isFallback = entityId.startsWith('climate.multizone_thermostat_') ||
        (entityId.startsWith('climate.') && states[entityId] && states[entityId].attributes && states[entityId].attributes.hybrid_zone === true);
      if (isFallback && !zones.some((z) => z.climate === entityId)) {
        const stObj = states[entityId];
        const title = cleanZoneTitle((stObj && stObj.attributes && (stObj.attributes.zone_name || stObj.attributes.friendly_name)) || entityId, stObj);
        const zoneRole = (stObj && stObj.attributes && stObj.attributes.zone_role) || 'hydronic';
        zones.push({ climate: entityId, title, zoneRole });
      }
    }
    for (const entityId of keys) {
      if (!entityId.startsWith('sensor.')) continue;
      const attrs = states[entityId] && states[entityId].attributes;
      if (!attrs || attrs.zone_role !== 'diagnostic_only' || !attrs.zone_id) continue;
      const zoneId = attrs.zone_id;
      if (!zones.some((z) => z.climate === zoneId)) {
        const title = cleanZoneTitle(attrs.zone_name || attrs.friendly_name || zoneId, states[entityId]);
        zones.push({
          climate: zoneId,
          title,
          zoneRole: 'diagnostic_only',
          tempSensor: attrs.temp_sensor || null,
          energyClass: entityId,
        });
      }
    }
    zones.sort((a, b) => {
      const aDiag = a.zoneRole === 'diagnostic_only' ? 1 : 0;
      const bDiag = b.zoneRole === 'diagnostic_only' ? 1 : 0;
      if (aDiag !== bDiag) return aDiag - bDiag;
      return a.title.localeCompare(b.title);
    });

    zones.forEach((z) => {
      if (!z.zoneRole && z.climate && states[z.climate] && states[z.climate].attributes) {
        z.zoneRole = states[z.climate].attributes.zone_role || 'hydronic';
      }
      const rawName = z.climate.split('.')[1] || '';
      const slug = rawName.replace(/^multizone_thermostat_/, '');
      const cleanSlug = slug.replace(/^zona_/, '');
      const matchFn = (id) => isZoneEntityMatch(id, cleanSlug);
      z.demand = keys.find((k) => k.startsWith('sensor.') && (k.includes('demand') || k.includes('fabbisogno')) && matchFn(k)) || null;
      z.autotune = keys.find((k) => k.startsWith('sensor.') && k.includes('autotun') && (matchFn(k) || k.includes(slug))) || null;
      z.heatingRate = keys.find((k) => k.startsWith('sensor.') && (k.includes('heating_rate') || k.includes('velocita_riscaldamento')) && matchFn(k)) || null;
      z.coolingRate = keys.find((k) => k.startsWith('sensor.') && (k.includes('cooling_rate') || k.includes('velocita_raffrescamento')) && matchFn(k)) || null;
      z.inertia = keys.find((k) => k.startsWith('sensor.') && (k.includes('thermal_inertia') || k.includes('inerzia_termica')) && matchFn(k)) || null;
      z.energyClass = z.energyClass || keys.find((k) => k.startsWith('sensor.') && (k.includes('energy_class') || k.includes('classe_energetica')) && matchFn(k)) || null;
      z.retention = keys.find((k) => k.startsWith('sensor.') && (k.includes('retention') || k.includes('ritenzione')) && matchFn(k)) || null;
      z.sizing = keys.find((k) => k.startsWith('sensor.') && (k.includes('sizing') || k.includes('dimensionamento')) && matchFn(k)) || null;
    });

    if (this._target !== 'plant' && !zones.some((z) => z.climate === this._target)) {
      this._target = 'plant';
    }
    return { plant, zones };
  }

  _getEntityIdsForTarget(plant, zones) {
    if (this._target === 'plant') {
      const ids = [];
      if (plant.masterDemand) ids.push(plant.masterDemand);
      if (plant.cycles) ids.push(plant.cycles);
      if (plant.runtime) ids.push(plant.runtime);
      if (plant.plantHealth) ids.push(plant.plantHealth);
      zones.forEach((z) => { if (z.demand) ids.push(z.demand); });
      return ids;
    }
    const z = zones.find((item) => item.climate === this._target);
    if (!z) return [];
    if (z.zoneRole === 'diagnostic_only') {
      return [z.tempSensor, z.coolingRate, z.energyClass].filter(Boolean);
    }
    return [z.climate, z.demand, z.heatingRate, z.coolingRate, z.inertia].filter(Boolean);
  }

  async _ensureHistoryLoaded() {
    if (!this._hass || typeof this._hass.callWS !== 'function') return;
    const { plant, zones } = this._discoverPlantAndZones();
    const hours = this._timeframe === '6h' ? 6 : (this._timeframe === '48h' ? 48 : (this._timeframe === '7d' ? 168 : 24));
    const cacheKey = `${this._target}|${hours}`;
    const cached = this._historyCache[cacheKey];
    const now = Date.now();
    if (cached && (now - cached.fetchedAt) < 60000) return;
    if (this._pendingKey === cacheKey) return;

    const entityIds = this._getEntityIdsForTarget(plant, zones);
    if (entityIds.length === 0) return;

    this._pendingKey = cacheKey;
    try {
      const fetchHours = this._target !== 'plant' ? Math.max(hours, 168) : hours;
      const startTime = new Date(now - fetchHours * 3600 * 1000).toISOString();
      const endTime = new Date(now).toISOString();
      const res = await this._hass.callWS({
        type: 'history/history_during_period',
        start_time: startTime,
        end_time: endTime,
        entity_ids: entityIds,
        minimal_response: false,
        significant_changes_only: false,
        no_attributes: false,
      });
      this._historyCache[cacheKey] = {
        fetchedAt: Date.now(),
        data: res || {},
      };
    } catch (err) {
      // Fallback safely when Recorder WS is unavailable
      this._historyCache[cacheKey] = { fetchedAt: Date.now(), data: {} };
    } finally {
      if (this._pendingKey === cacheKey) this._pendingKey = null;
      this.render();
    }
  }

  _normalizeEntry(raw) {
    if (!raw || typeof raw !== 'object') return null;
    const s = raw.s !== undefined ? raw.s : raw.state;
    const a = raw.a !== undefined ? raw.a : (raw.attributes || {});
    let tsMs = null;
    if (typeof raw.lu === 'number') tsMs = raw.lu * 1000;
    else if (typeof raw.lc === 'number') tsMs = raw.lc * 1000;
    else if (raw.last_updated) tsMs = Date.parse(raw.last_updated);
    else if (raw.last_changed) tsMs = Date.parse(raw.last_changed);
    if (!tsMs || isNaN(tsMs)) return null;
    return { tsMs, state: s, attrs: a || {} };
  }

  _sampleSeries(histEntries, liveStateObj, startMs, endMs, numPoints, extractorFn) {
    const events = [];
    if (Array.isArray(histEntries)) {
      histEntries.forEach((r) => {
        const norm = this._normalizeEntry(r);
        if (norm) events.push(norm);
      });
    }
    if (liveStateObj) {
      events.push({
        tsMs: endMs,
        state: liveStateObj.state,
        attrs: liveStateObj.attributes || {},
      });
    }
    events.sort((a, b) => a.tsMs - b.tsMs);

    const result = new Array(numPoints).fill(null);
    if (events.length === 0) return result;

    let evIdx = 0;
    let current = null;
    for (let i = 0; i < numPoints; i++) {
      const tickMs = startMs + (i / Math.max(1, numPoints - 1)) * (endMs - startMs);
      while (evIdx < events.length && events[evIdx].tsMs <= tickMs) {
        current = events[evIdx];
        evIdx++;
      }
      if (current) {
        const v = extractorFn(current);
        result[i] = (typeof v === 'number' && isFinite(v)) ? Math.round(v * 100) / 100 : null;
      }
    }
    return result;
  }

  _buildTimeAxis(startMs, endMs, numPoints, hours) {
    const axis = [];
    for (let i = 0; i < numPoints; i++) {
      const tickMs = startMs + (i / Math.max(1, numPoints - 1)) * (endMs - startMs);
      const d = new Date(tickMs);
      const hh = String(d.getHours()).padStart(2, '0');
      const mm = String(d.getMinutes()).padStart(2, '0');
      const label = hours >= 72 ? `${d.getDate()}/${d.getMonth() + 1} ${hh}:00` : `${hh}:${mm}`;
      axis.push({ tsMs: tickMs, label });
    }
    return axis;
  }

  _extractBands(histEntries, liveStateObj, startMs, endMs, numPoints, predFn, color, label) {
    const series = this._sampleSeries(histEntries, liveStateObj, startMs, endMs, numPoints, (ev) => predFn(ev) ? 1 : 0);
    const bands = [];
    series.forEach((v, idx) => {
      if (v === 1) {
        if (!bands.length || bands[bands.length - 1].end !== idx - 1) {
          bands.push({ start: idx, end: idx, color, label });
        } else {
          bands[bands.length - 1].end = idx;
        }
      }
    });
    return bands;
  }

  _numFromState(st, attrName = null) {
    if (!st) return null;
    const raw = attrName ? (st.attributes ? st.attributes[attrName] : null) : st.state;
    if (raw === null || raw === undefined || raw === 'unknown' || raw === 'unavailable') return null;
    const f = parseFloat(raw);
    return isNaN(f) || !isFinite(f) ? null : f;
  }

  _computeBounds(arrays, pad = 1, defaultMin = 0, defaultMax = 100) {
    const vals = [];
    arrays.forEach((arr) => {
      if (Array.isArray(arr)) {
        arr.forEach((v) => { if (typeof v === 'number' && isFinite(v)) vals.push(v); });
      }
    });
    if (vals.length === 0) return [defaultMin, defaultMax];
    let mn = Math.min(...vals);
    let mx = Math.max(...vals);
    if (mx - mn < 0.2) {
      mn -= 0.5;
      mx += 0.5;
    }
    return [Math.floor((mn - pad) * 2) / 2, Math.ceil((mx + pad) * 2) / 2];
  }

  _buildPlantDashboard(plant, zones, histData, hours) {
    const states = this._hass.states || {};
    const endMs = Date.now();
    const startMs = endMs - hours * 3600 * 1000;
    const N = 84;
    const axis = this._buildTimeAxis(startMs, endMs, N, hours);
    const unit = getTempUnit(this._hass);

    const mdState = plant.masterDemand ? states[plant.masterDemand] : null;
    const phState = plant.plantHealth ? states[plant.plantHealth] : null;
    const cycState = plant.cycles ? states[plant.cycles] : null;
    const runState = plant.runtime ? states[plant.runtime] : null;
    const mdAttrs = (mdState && mdState.attributes) || {};
    const phAttrs = (phState && phState.attributes) || {};
    const otLive = phAttrs.opentherm || {};

    let boilerType = mdAttrs.boiler_type;
    if (!boilerType) {
      boilerType = otLive.enabled ? 'opentherm' : 'relay';
    }

    const mdHist = plant.masterDemand ? (histData[plant.masterDemand] || []) : [];
    const phHist = plant.plantHealth ? (histData[plant.plantHealth] || []) : [];
    const cycHist = plant.cycles ? (histData[plant.cycles] || []) : [];
    const runHist = plant.runtime ? (histData[plant.runtime] || []) : [];

    const masterSeries = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => parseFloat(ev.state));
    const boilerOnSeries = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => {
      if (ev.attrs && typeof ev.attrs.boiler_active === 'boolean') return ev.attrs.boiler_active ? 100 : 0;
      const d = parseFloat(ev.state);
      return (!isNaN(d) && d > 0) ? 100 : 0;
    });

    // Panel 1 & Panel 3 adapt to boilerType
    let panel1, panel3;
    if (boilerType === 'opentherm') {
      const flowS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => {
        const raw = ev.attrs.flow_temp !== undefined ? ev.attrs.flow_temp : (ev.attrs.opentherm && ev.attrs.opentherm.flow_temperature);
        return raw !== undefined ? celsiusToDisplay(parseFloat(raw), this._hass) : null;
      });
      const retS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => {
        const raw = ev.attrs.return_temp !== undefined ? ev.attrs.return_temp : (ev.attrs.opentherm && ev.attrs.opentherm.return_temperature);
        return raw !== undefined ? celsiusToDisplay(parseFloat(raw), this._hass) : null;
      });
      const modS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.modulation_level));
      const outS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => {
        if (ev.attrs.outdoor_temp === undefined || ev.attrs.outdoor_temp === null) return null;
        const v = parseFloat(ev.attrs.outdoor_temp);
        return Number.isFinite(v) ? v : null;
      });
      const dhwBands = this._extractBands(mdHist, mdState, startMs, endMs, N, (ev) => ev.attrs.dhw_active === true, 'rgba(56, 189, 248, 0.18)', this._t('tel_dhw_band'));
      const [yMin1, yMax1] = this._computeBounds([flowS, retS, outS], 3, 15, 75);
      const condThresh = celsiusToDisplay(55, this._hass);

      panel1 = {
        title: `${this._t('tel_ot_chart')} (${this._timeframe})`,
        badge: 'OPENTHERM BUS',
        badgeColor: '#38bdf8',
        axis, yLeftLabel: unit, yLeftMin: yMin1, yLeftMax: yMax1,
        yRightLabel: '%', yRightMin: 0, yRightMax: 105,
        bands: dhwBands,
        refLines: [{ y: condThresh, axis: 'left', color: '#34d399', dash: '4,4', label: `${Math.round(condThresh)}${unit}` }],
        series: [
          { name: this._t('ot_flow_temp'), data: flowS, axis: 'left', color: '#f97316', width: 2.3, unit },
          { name: this._t('ot_return_temp'), data: retS, axis: 'left', color: '#38bdf8', width: 2.0, unit },
          { name: this._t('tel_outdoor'), data: outS, axis: 'left', color: '#a78bfa', dash: '3,3', width: 1.5, unit },
          { name: this._t('ot_modulation'), data: modS, axis: 'right', color: '#fbbf24', fill: 'rgba(251,191,36,0.16)', width: 1.5, unit: '%' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };

      const dtS = flowS.map((f, i) => (f !== null && retS[i] !== null) ? Math.round((f - retS[i]) * 10) / 10 : null);
      const [dtMin, dtMax] = this._computeBounds([dtS], 2, 0, 20);
      panel3 = {
        title: `${this._t('tel_ot_dt_chart')} (${this._timeframe})`,
        badge: 'ΔT = FLOW - RETURN',
        badgeColor: '#34d399',
        axis, yLeftLabel: unit, yLeftMin: Math.min(0, dtMin), yLeftMax: Math.max(15, dtMax),
        yRightLabel: '%', yRightMin: 0, yRightMax: 105,
        series: [
          { name: 'Boiler ΔT', data: dtS, axis: 'left', color: '#38bdf8', width: 2.2, unit },
          { name: 'Master Demand', data: masterSeries, axis: 'right', color: '#f97316', fill: 'rgba(249,115,22,0.15)', width: 1.6, unit: '%' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
    } else if (boilerType === 'heat_pump') {
      const outS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => {
        if (ev.attrs.outdoor_temp === undefined || ev.attrs.outdoor_temp === null) return null;
        const v = parseFloat(ev.attrs.outdoor_temp);
        return Number.isFinite(v) ? v : null;
      });
      const [yMinHp, yMaxHp] = this._computeBounds([outS], 3, -5, 30);
      const solarBands = this._extractBands(mdHist, mdState, startMs, endMs, N, (ev) => ev.attrs.solar_boost_active === true, 'rgba(16, 185, 129, 0.16)', this._t('tel_solar_boost'));

      panel1 = {
        title: `${this._t('tel_hp_chart')} (${this._timeframe})`,
        badge: mdAttrs.is_bivalent ? 'BIVALENT HP + GAS' : 'HEAT PUMP',
        badgeColor: '#22d3ee',
        axis, yLeftLabel: '%', yLeftMin: 0, yLeftMax: 105,
        yRightLabel: unit, yRightMin: yMinHp, yRightMax: yMaxHp,
        bands: solarBands,
        series: [
          { name: 'Master Demand', data: masterSeries, axis: 'left', color: '#22d3ee', fill: 'rgba(34,211,238,0.16)', width: 2.2, unit: '%' },
          { name: this._t('tel_generator_on'), data: boilerOnSeries, axis: 'left', color: '#f97316', step: true, width: 1.7, unit: '%' },
          { name: this._t('tel_outdoor'), data: outS, axis: 'right', color: '#fbbf24', dash: '4,3', width: 1.8, unit },
        ],
        emptyText: this._t('tel_waiting_history'),
      };

      const socS = this._sampleSeries(mdHist, mdState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.battery_soc));
      const cycS = this._sampleSeries(cycHist, cycState, startMs, endMs, N, (ev) => parseFloat(ev.state));
      panel3 = {
        title: `${this._t('tel_hp_sec_chart')} (${this._timeframe})`,
        badge: 'ENERGY & CYCLES',
        badgeColor: '#34d399',
        axis, yLeftLabel: '%', yLeftMin: 0, yLeftMax: 105,
        yRightLabel: 'c/h', yRightMin: 0, yRightMax: 6,
        series: [
          { name: 'Battery SoC %', data: socS, axis: 'left', color: '#34d399', fill: 'rgba(16,185,129,0.16)', width: 2.0, unit: '%' },
          { name: this._t('cycles_label'), data: cycS, axis: 'right', color: '#a78bfa', width: 2.0, unit: ' c/h' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
    } else if (boilerType === 'centralized') {
      panel1 = {
        title: `${this._t('tel_central_chart')} (${this._timeframe})`,
        badge: 'CENTRALIZED PLANT',
        badgeColor: '#34d399',
        axis, yLeftLabel: '%', yLeftMin: 0, yLeftMax: 105,
        series: [
          { name: 'Master Demand', data: masterSeries, axis: 'left', color: '#f97316', fill: 'rgba(249,115,22,0.16)', width: 2.3, unit: '%' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
      const runS = this._sampleSeries(runHist, runState, startMs, endMs, N, (ev) => parseFloat(ev.state));
      panel3 = {
        title: `${this._t('runtime_24h')} (${this._timeframe})`,
        badge: 'CONDO RUNTIME',
        badgeColor: '#60a5fa',
        axis, yLeftLabel: 'h', yLeftMin: 0, yLeftMax: 24,
        series: [
          { name: this._t('runtime_24h'), data: runS, axis: 'left', color: '#60a5fa', fill: 'rgba(96,165,250,0.16)', width: 2.1, unit: ' h' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
    } else {
      // Relay PWM Boiler
      panel1 = {
        title: `${this._t('tel_relay_chart')} (${this._timeframe})`,
        badge: 'RELAY PWM (SINGLE PULSE • >=95% ON)',
        badgeColor: '#38bdf8',
        axis, yLeftLabel: '%', yLeftMin: 0, yLeftMax: 105,
        refLines: [{ y: 95, axis: 'left', color: '#34d399', dash: '4,4', label: '95% ON' }],
        series: [
          { name: this._t('tel_generator_on'), data: boilerOnSeries, axis: 'left', color: '#f97316', step: true, fill: 'rgba(249,115,22,0.20)', width: 1.8, unit: '%' },
          { name: 'Master Demand %', data: masterSeries, axis: 'left', color: '#38bdf8', width: 2.2, unit: '%' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };

      const cycS = this._sampleSeries(cycHist, cycState, startMs, endMs, N, (ev) => parseFloat(ev.state));
      const runS = this._sampleSeries(runHist, runState, startMs, endMs, N, (ev) => parseFloat(ev.state));
      panel3 = {
        title: `${this._t('tel_cycles_chart')} (${this._timeframe})`,
        badge: 'SHORT-CYCLE GUARD (< 5 c/h)',
        badgeColor: '#a78bfa',
        axis, yLeftLabel: 'c/h', yLeftMin: 0, yLeftMax: 6,
        yRightLabel: 'h', yRightMin: 0, yRightMax: 24,
        refLines: [{ y: 5.0, axis: 'left', color: '#f87171', dash: '4,4', label: '5 c/h' }],
        series: [
          { name: this._t('cycles_unit'), data: cycS, axis: 'left', color: '#a78bfa', width: 2.2, unit: ' c/h' },
          { name: this._t('runtime_24h'), data: runS, axis: 'right', color: '#34d399', fill: 'rgba(16,185,129,0.14)', width: 1.8, unit: ' h' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
    }

    // Panel 2: Zone Contributions vs Master Demand
    const palette = ['#38bdf8', '#34d399', '#a78bfa', '#fbbf24', '#f472b6', '#2dd4bf'];
    const zSeries = [
      { name: 'Master Demand', data: masterSeries, axis: 'left', color: '#f97316', width: 2.5, unit: '%' },
    ];
    zones.slice(0, 6).forEach((z, idx) => {
      if (!z.demand) return;
      const zS = this._sampleSeries(histData[z.demand] || [], states[z.demand], startMs, endMs, N, (ev) => parseFloat(ev.state));
      zSeries.push({ name: z.title, data: zS, axis: 'left', color: palette[idx % palette.length], width: 1.7, unit: '%' });
    });
    const panel2 = {
      title: `${this._t('tel_zone_contrib_chart')} (${this._timeframe})`,
      badge: (mdAttrs.strategy || 'AGGREGATION').toUpperCase(),
      badgeColor: '#60a5fa',
      axis, yLeftLabel: '%', yLeftMin: 0, yLeftMax: 105,
      series: zSeries,
      emptyText: this._t('tel_waiting_history'),
    };

    const kpis = [
      { icon: '⚙️', label: this._t('tel_kpi_backend'), val: String(boilerType).toUpperCase(), color: '#38bdf8' },
      { icon: '📊', label: 'Master Demand', val: `${this._numFromState(mdState) !== null ? this._numFromState(mdState).toFixed(1) : '--'} %`, color: '#f97316' },
      { icon: '🔄', label: this._t('cycles_label'), val: `${this._numFromState(cycState) !== null ? this._numFromState(cycState).toFixed(1) : '--'} ${this._t('cycles_unit')}`, color: '#34d399' },
      { icon: '🕒', label: this._t('runtime_24h'), val: `${this._numFromState(runState) !== null ? this._numFromState(runState).toFixed(1) : '--'} ${this._t('hours')}`, color: '#60a5fa' },
      { icon: '🏔️', label: 'Peak Zone', val: mdAttrs.peak_zone || '--', color: '#e2e8f5' },
      { icon: 'ℹ️', label: 'Status', val: mdAttrs.boiler_status || (phState ? phState.state : '--'), color: '#cbd5e1' },
    ];
    if (boilerType === 'opentherm' && (mdAttrs.flow_temp !== undefined || otLive.flow_temperature !== undefined)) {
      const fValRaw = mdAttrs.flow_temp !== undefined ? mdAttrs.flow_temp : otLive.flow_temperature;
      const rValRaw = mdAttrs.return_temp !== undefined ? mdAttrs.return_temp : otLive.return_temperature;
      const fNum = fValRaw !== undefined && fValRaw !== null ? parseFloat(fValRaw) : NaN;
      const rNum = rValRaw !== undefined && rValRaw !== null ? parseFloat(rValRaw) : NaN;
      const fVal = !isNaN(fNum) ? celsiusToDisplay(fNum, this._hass).toFixed(1) : '--';
      const rVal = !isNaN(rNum) ? celsiusToDisplay(rNum, this._hass).toFixed(1) : '--';
      const mVal = mdAttrs.modulation_level !== undefined ? mdAttrs.modulation_level : otLive.modulation_level;
      kpis.push({ icon: '🌡️', label: `${this._t('ot_flow_temp')} / ${this._t('ot_return_temp')}`, val: `${fVal}${unit} / ${rVal}${unit}`, color: '#fbbf24' });
      kpis.push({ icon: '🔥', label: this._t('ot_modulation'), val: `${mVal !== undefined ? mVal : '--'}%`, color: '#f97316' });
    }

    return {
      mode: 'plant',
      boilerType,
      panels: [panel1, panel2, panel3],
      kpis,
      bars: null,
    };
  }

  _buildZoneDashboard(zone, histData, hours) {
    const states = this._hass.states || {};
    const endMs = Date.now();
    const startMs = endMs - hours * 3600 * 1000;
    const N = 84;
    const axis = this._buildTimeAxis(startMs, endMs, N, hours);
    const axis7d = this._buildTimeAxis(endMs - 168 * 3600 * 1000, endMs, 42, 168);
    const unit = getTempUnit(this._hass);

    if (zone.zoneRole === 'diagnostic_only') {
      const ecState = zone.energyClass ? states[zone.energyClass] : null;
      const ecAttrs = (ecState && ecState.attributes) || {};
      const tempSensorId = zone.tempSensor || ecAttrs.temp_sensor || null;
      const tsState = tempSensorId ? states[tempSensorId] : null;
      const tsHist = tempSensorId ? (histData[tempSensorId] || []) : [];
      const tsStateUnit = (tsState && tsState.attributes && (tsState.attributes.unit_of_measurement || tsState.attributes.temperature_unit)) || '';
      const sensorToDisplay = (v, rawUnit) => {
        if (v === null || isNaN(v)) return null;
        const u = String(rawUnit || tsStateUnit || '').toUpperCase();
        if (u.includes('F')) return isFahrenheit(this._hass) ? v : ((v - 32) * 5 / 9);
        return celsiusToDisplay(v, this._hass);
      };

      const tempS = this._sampleSeries(tsHist, tsState, startMs, endMs, N, (ev) => {
        const v = parseFloat(ev.state);
        const evUnit = ev.attrs && (ev.attrs.unit_of_measurement || ev.attrs.temperature_unit);
        return sensorToDisplay(v, evUnit);
      });
      const [tMin, tMax] = this._computeBounds([tempS], 0.8, 16, 26);

      const panel1 = {
        title: `${this._t('temp_detected')} (${this._timeframe})`,
        badge: this._t('zone_role_diagnostic'),
        badgeColor: '#a78bfa',
        axis, yLeftLabel: unit, yLeftMin: tMin, yLeftMax: tMax,
        series: [
          { name: this._t('temp_detected'), data: tempS, axis: 'left', color: '#a78bfa', width: 2.4, unit },
        ],
        emptyText: this._t('tel_waiting_history'),
      };

      const start7 = endMs - 168 * 3600 * 1000;
      const crS = this._sampleSeries(zone.coolingRate ? (histData[zone.coolingRate] || []) : [], zone.coolingRate ? states[zone.coolingRate] : null, start7, endMs, 42, (ev) => parseFloat(ev.state));
      const [rMin, rMax] = this._computeBounds([crS], 0.3, 0, 2.5);
      const kLoss = ecAttrs.k_loss ?? 0;

      const panel2 = {
        title: this._t('tel_phys_chart'),
        badge: kLoss ? `k_loss: ${kLoss}/h` : 'THERMAL OBSERVER',
        badgeColor: '#a78bfa',
        axis: axis7d, yLeftLabel: `${unit}/h`, yLeftMin: Math.max(0, rMin), yLeftMax: Math.max(0.5, rMax),
        series: [
          { name: this._t('tel_cool_rate'), data: crS, axis: 'left', color: '#38bdf8', width: 2.1, unit: `${unit}/h` },
        ],
        emptyText: this._t('tel_waiting_history'),
      };

      const curTempNum = this._numFromState(tsState);
      const dispDiagTemp = sensorToDisplay(curTempNum, tsStateUnit);
      const eCls = ecState ? ecState.state : '--';
      const retH = zone.retention && states[zone.retention] ? states[zone.retention].state : '--';
      const kpis = [
        { icon: '🌡️', label: this._t('temp_detected'), val: dispDiagTemp !== null ? `${dispDiagTemp.toFixed(1)} ${unit}` : '--', color: '#a78bfa' },
        { icon: '📉', label: 'Cooling / k_loss', val: `${this._numFromState(zone.coolingRate ? states[zone.coolingRate] : null) ?? '--'} ${unit}/h (${kLoss}/h)`, color: '#38bdf8' },
        { icon: '🏆', label: `${this._t('tel_energy_ret')}`, val: `${eCls} • ${retH} ${this._t('hours')}`, color: '#34d399' },
      ];
      return { mode: 'zone', panels: [panel1, panel2], kpis, bars: null };
    }

    const clState = states[zone.climate];
    const demState = zone.demand ? states[zone.demand] : null;
    const autoState = zone.autotune ? states[zone.autotune] : null;
    const clAttrs = (clState && clState.attributes) || {};
    const demAttrs = (demState && demState.attributes) || {};
    const autoAttrs = (autoState && autoState.attributes) || {};

    const ctrlMode = demAttrs.control_mode || 'smart_pid';
    const isHyst = ctrlMode === 'hysteresis';
    const isCool = demAttrs.active_track === 'cool' || (clState && clState.state === 'cool');
    const actType = demAttrs.actuator_type || 'trv';

    const clHist = histData[zone.climate] || [];
    const demHist = zone.demand ? (histData[zone.demand] || []) : [];

    const tempS = this._sampleSeries(clHist, clState, startMs, endMs, N, (ev) => ev.attrs.current_temperature !== undefined ? parseFloat(ev.attrs.current_temperature) : null);
    const targetS = this._sampleSeries(clHist, clState, startMs, endMs, N, (ev) => ev.attrs.temperature !== undefined ? parseFloat(ev.attrs.temperature) : null);
    const demS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => parseFloat(ev.state));
    const winBands = this._extractBands(demHist, demState, startMs, endMs, N, (ev) => ev.attrs && ev.attrs.window_open === true, 'rgba(148,163,184,0.22)', this._t('tel_window_open'));

    const [tMin, tMax] = this._computeBounds([tempS, targetS], 0.8, 16, 26);

    const c1Series = [
      { name: this._t('temp_detected'), data: tempS, axis: 'left', color: isCool ? '#22d3ee' : '#f87171', width: 2.4, unit },
      { name: this._t('target'), data: targetS, axis: 'left', color: '#34d399', dash: '5,4', unit },
      { name: 'Demand %', data: demS, axis: 'right', color: '#38bdf8', fill: 'rgba(56,189,248,0.16)', width: 1.8, unit: '%' },
    ];
    if (actType === 'pwm_relay' || actType === 'mixed') {
      const pwmS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => {
        if (ev.attrs && typeof ev.attrs.pwm_output_on === 'boolean') return ev.attrs.pwm_output_on ? 100 : 0;
        return null;
      });
      if (pwmS.some((v) => v !== null)) {
        c1Series.push({ name: 'PWM ON/OFF', data: pwmS, axis: 'right', color: '#fbbf24', step: true, width: 1.6, unit: '%' });
      }
    }

    const curTarget = this._numFromState(clState, 'temperature');
    const hDelta = celsiusDeltaToDisplay(0.3, this._hass);
    const hBand = (isHyst && curTarget !== null)
      ? { minVal: curTarget - hDelta, maxVal: curTarget + hDelta, color: 'rgba(52, 211, 153, 0.14)' }
      : null;

    const panel1 = {
      title: `${this._t('tel_temp_demand_chart')} (${this._timeframe})`,
      badge: `${String(actType).toUpperCase()} • ${isCool ? 'COOL' : 'HEAT'}`,
      badgeColor: isCool ? '#22d3ee' : '#38bdf8',
      axis, yLeftLabel: unit, yLeftMin: tMin, yLeftMax: tMax,
      yRightLabel: '%', yRightMin: 0, yRightMax: 105,
      bands: winBands,
      hBand,
      series: c1Series,
      emptyText: this._t('tel_waiting_history'),
    };

    // Panel 2: Physical Model 7d
    const start7 = endMs - 168 * 3600 * 1000;
    const hrS = this._sampleSeries(zone.heatingRate ? (histData[zone.heatingRate] || []) : [], zone.heatingRate ? states[zone.heatingRate] : null, start7, endMs, 42, (ev) => parseFloat(ev.state));
    const crS = this._sampleSeries(zone.coolingRate ? (histData[zone.coolingRate] || []) : [], zone.coolingRate ? states[zone.coolingRate] : null, start7, endMs, 42, (ev) => parseFloat(ev.state));
    const inS = this._sampleSeries(zone.inertia ? (histData[zone.inertia] || []) : [], zone.inertia ? states[zone.inertia] : null, start7, endMs, 42, (ev) => parseFloat(ev.state));
    const [rMin, rMax] = this._computeBounds([hrS, crS], 0.3, 0, 2.5);
    const [iMin, iMax] = this._computeBounds([inS], 0.1, 0, 0.5);

    const panel2 = {
      title: this._t('tel_phys_chart'),
      badge: demAttrs.k_loss ? `k_loss: ${demAttrs.k_loss}/h` : 'THERMAL MODEL',
      badgeColor: '#a78bfa',
      axis: axis7d, yLeftLabel: `${unit}/h`, yLeftMin: Math.max(0, rMin), yLeftMax: Math.max(0.5, rMax),
      yRightLabel: unit, yRightMin: Math.max(0, iMin), yRightMax: Math.max(0.2, iMax),
      series: [
        { name: this._t('tel_heat_rate'), data: hrS, axis: 'left', color: '#f87171', width: 2.1, unit: `${unit}/h` },
        { name: this._t('tel_cool_rate'), data: crS, axis: 'left', color: '#38bdf8', width: 2.1, unit: `${unit}/h` },
        { name: this._t('tel_inertia'), data: inS, axis: 'right', color: '#fbbf24', width: 1.9, unit },
      ],
      emptyText: this._t('tel_waiting_history'),
    };

    // Panel 3: PID Breakdown OR Hysteresis Error
    let panel3;
    if (isHyst) {
      const hRange = celsiusDeltaToDisplay(1.0, this._hass);
      const errS = this._sampleSeries(clHist, clState, startMs, endMs, N, (ev) => {
        const pv = parseFloat(ev.attrs.current_temperature);
        const sp = parseFloat(ev.attrs.temperature);
        return (!isNaN(pv) && !isNaN(sp)) ? (sp - pv) : null;
      });
      panel3 = {
        title: `${this._t('tel_hyst_chart')} (${this._timeframe})`,
        badge: `HYSTERESIS (±${hDelta.toFixed(1)}°)`,
        badgeColor: '#fbbf24',
        banner: this._t('tel_hyst_banner'),
        axis, yLeftLabel: `ΔT ${unit}`, yLeftMin: -hRange, yLeftMax: hRange,
        yRightLabel: '%', yRightMin: 0, yRightMax: 105,
        hBand: { minVal: -hDelta, maxVal: hDelta, color: 'rgba(251, 191, 36, 0.10)' },
        refLines: [{ y: 0, axis: 'left', color: '#64748b', dash: '3,3', label: '0' }],
        series: [
          { name: 'Error (ΔT)', data: errS, axis: 'left', color: '#f87171', width: 2.1, unit },
          { name: 'Demand %', data: demS, axis: 'right', color: '#38bdf8', step: true, fill: 'rgba(56,189,248,0.16)', width: 1.7, unit: '%' },
        ],
        emptyText: this._t('tel_waiting_history'),
      };
    } else {
      const pS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.p_term));
      const iS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.i_term));
      const dS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.d_term));
      const ffS = this._sampleSeries(demHist, demState, startMs, endMs, N, (ev) => parseFloat(ev.attrs.weather_ff));
      const [pMin, pMax] = this._computeBounds([pS, iS, dS, demS], 5, -30, 105);

      const pidSeries = [
        { name: 'P (p_term)', data: pS, axis: 'left', color: '#38bdf8', width: 2.0, unit: '%' },
        { name: 'I (i_term)', data: iS, axis: 'left', color: '#f87171', width: 2.0, unit: '%' },
        { name: 'D (d_term)', data: dS, axis: 'left', color: '#fbbf24', width: 1.8, unit: '%' },
      ];
      if (ffS.some((v) => v !== null && Math.abs(v) > 0.01)) {
        pidSeries.push({ name: 'Weather FF', data: ffS, axis: 'left', color: '#a78bfa', dash: '3,3', width: 1.5, unit: '%' });
      }
      pidSeries.push({ name: 'Demand', data: demS, axis: 'left', color: '#34d399', width: 2.2, unit: '%' });

      panel3 = {
        title: `${this._t('tel_pid_chart')} (${this._timeframe})`,
        badge: isCool ? 'TRACK COOL (SIMC)' : 'SMART PID (SIMC)',
        badgeColor: isCool ? '#22d3ee' : '#34d399',
        axis, yLeftLabel: '%', yLeftMin: Math.min(-15, pMin), yLeftMax: Math.max(100, pMax),
        refLines: [{ y: 0, axis: 'left', color: '#64748b', dash: '3,3', label: '0%' }],
        series: pidSeries,
        emptyText: this._t('tel_waiting_history'),
      };
    }

    const kpV = demAttrs.kp !== undefined ? demAttrs.kp : (autoAttrs.Kp !== undefined ? autoAttrs.Kp : clAttrs.pid_kp);
    const kiV = demAttrs.ki !== undefined ? demAttrs.ki : (autoAttrs.Ki !== undefined ? autoAttrs.Ki : clAttrs.pid_ki);
    const kdV = demAttrs.kd !== undefined ? demAttrs.kd : (autoAttrs.Kd !== undefined ? autoAttrs.Kd : clAttrs.pid_kd);
    const errV = demAttrs.error;
    const errDisp = typeof errV === 'number' ? celsiusDeltaToDisplay(errV, this._hass) : null;
    const guardrail = autoAttrs.weekly_guardrail_status || 'idle';
    const eCls = zone.energyClass && states[zone.energyClass] ? states[zone.energyClass].state : '--';
    const retH = zone.retention && states[zone.retention] ? states[zone.retention].state : '--';

    const kpis = [
      { icon: '🌡️', label: 'Error (ΔT)', val: errDisp !== null ? `${errDisp >= 0 ? '+' : ''}${errDisp.toFixed(2)} ${unit}` : '--', color: '#38bdf8' },
      { icon: '⚙️', label: 'PID (Kp / Ki / Kd)', val: (kpV !== undefined) ? `${Number(kpV).toFixed(1)} / ${Number(kiV || 0).toFixed(4)} / ${Number(kdV || 0).toFixed(1)}` : '--', color: '#e2e8f5' },
      { icon: '🛡️', label: 'Weekly Guardrail', val: guardrail, color: guardrail === 'reverted' ? '#f87171' : '#34d399' },
      { icon: '📉', label: 'Cooling / k_loss', val: `${this._numFromState(zone.coolingRate ? states[zone.coolingRate] : null) ?? '--'} ${unit}/h (${demAttrs.k_loss || 0}/h)`, color: '#38bdf8' },
      { icon: '🏆', label: `${this._t('tel_energy_ret')}`, val: `${eCls} • ${retH} ${this._t('hours')}`, color: '#34d399' },
    ];

    let bars = null;
    if (isHyst) {
      const done = clAttrs.autotune_cycles !== undefined ? clAttrs.autotune_cycles : 0;
      const tot = clAttrs.autotune_required_cycles !== undefined ? clAttrs.autotune_required_cycles : 3;
      bars = { type: 'learning', title: this._t('pid_learning_status'), done, total: tot };
    } else {
      bars = {
        type: 'pid_balance',
        title: this._t('tel_pid_balance'),
        items: [
          { lbl: 'P', val: Number(demAttrs.p_term || 0), color: '#38bdf8' },
          { lbl: 'I', val: Number(demAttrs.i_term || 0), color: '#f87171' },
          { lbl: 'D', val: Number(demAttrs.d_term || 0), color: '#fbbf24' },
          { lbl: 'FF', val: Number(demAttrs.weather_ff || 0), color: '#a78bfa' },
        ],
      };
    }

    return {
      mode: 'zone',
      panels: [panel1, panel2, panel3],
      kpis,
      bars,
    };
  }

  _buildSupportSnapshot(plant, zones) {
    const states = (this._hass && this._hass.states) ? this._hass.states : {};
    const mdSt = plant.masterDemand ? states[plant.masterDemand] : null;
    const phSt = plant.plantHealth ? states[plant.plantHealth] : null;
    const cycSt = plant.cycles ? states[plant.cycles] : null;
    const runSt = plant.runtime ? states[plant.runtime] : null;
    const mdAttrs = (mdSt && mdSt.attributes) || {};
    const phAttrs = (phSt && phSt.attributes) || {};
    const lines = [
      '=== Multizone Thermostat Telemetry Snapshot ===',
      `Timestamp: ${new Date().toISOString()}`,
      `Timeframe: ${this._timeframe}`,
      '',
      '[Plant]',
      `boiler_type: ${mdAttrs.boiler_type || (phAttrs.opentherm && phAttrs.opentherm.enabled ? 'opentherm' : 'relay')}`,
      `master_on: ${mdAttrs.master_on ?? '--'} | mode: ${mdAttrs.master_hvac_mode || '--'}`,
      `master_demand: ${mdSt ? mdSt.state : '--'}% | peak_zone: ${mdAttrs.peak_zone || '--'}`,
      `boiler_status: ${mdAttrs.boiler_status || (phSt ? phSt.state : '--')}`,
      `cycles_per_hour: ${cycSt ? cycSt.state : '--'} | runtime_24h: ${runSt ? runSt.state : '--'}h`,
      `anomalies: ${Array.isArray(phAttrs.anomalies) && phAttrs.anomalies.length ? phAttrs.anomalies.map((a) => `${a.zone}:${a.type || a.description}`).join('; ') : 'none'}`,
    ];
    if (mdAttrs.flow_temp !== undefined || (phAttrs.opentherm && phAttrs.opentherm.enabled)) {
      const f = mdAttrs.flow_temp ?? phAttrs.opentherm?.flow_temperature;
      const r = mdAttrs.return_temp ?? phAttrs.opentherm?.return_temperature;
      const m = mdAttrs.modulation_level ?? phAttrs.opentherm?.modulation_level;
      lines.push(`opentherm: flow=${f} return=${r} mod=${m}% dhw=${mdAttrs.dhw_active ?? phAttrs.opentherm?.dhw_active}`);
    }

    const activeZones = this._target === 'plant' ? zones : zones.filter((z) => z.climate === this._target);
    activeZones.forEach((z) => {
      const cr = z.coolingRate && states[z.coolingRate] ? states[z.coolingRate].state : '--';
      const ecObj = z.energyClass ? states[z.energyClass] : null;
      const ec = ecObj ? ecObj.state : '--';
      if (z.zoneRole === 'diagnostic_only') {
        const ecAttrs = (ecObj && ecObj.attributes) || {};
        const tsId = z.tempSensor || ecAttrs.temp_sensor;
        const ts = tsId && states[tsId] ? states[tsId].state : '--';
        const ret = z.retention && states[z.retention] ? states[z.retention].state : '--';
        lines.push('');
        lines.push(`[Zone: ${z.title}] (role=diagnostic_only)`);
        lines.push(`temp=${ts} sensor=${tsId || '--'}`);
        lines.push(`thermal: cool=${cr} k_loss=${ecAttrs.k_loss ?? 0} class=${ec} retention=${ret}h`);
        return;
      }
      const cl = states[z.climate];
      const dm = z.demand ? states[z.demand] : null;
      const at = z.autotune ? states[z.autotune] : null;
      const ca = (cl && cl.attributes) || {};
      const da = (dm && dm.attributes) || {};
      const aa = (at && at.attributes) || {};
      const hr = z.heatingRate && states[z.heatingRate] ? states[z.heatingRate].state : '--';
      const inr = z.inertia && states[z.inertia] ? states[z.inertia].state : '--';
      lines.push('');
      lines.push(`[Zone: ${z.title}] (role=${z.zoneRole || ca.zone_role || 'hydronic'})`);
      lines.push(`control_mode=${da.control_mode || '--'} track=${da.active_track || '--'} actuator=${da.actuator_type || '--'}`);
      lines.push(`temp=${ca.current_temperature ?? '--'} target=${ca.temperature ?? '--'} step=${ca.target_temp_step ?? '--'} demand=${dm ? dm.state : '--'}% window_open=${da.window_open ?? false}`);
      lines.push(`gains: Kp=${da.kp ?? aa.Kp ?? '--'} Ki=${da.ki ?? aa.Ki ?? '--'} Kd=${da.kd ?? aa.Kd ?? '--'} guardrail=${aa.weekly_guardrail_status || 'idle'}`);
      lines.push(`terms: P=${da.p_term ?? '--'}% I=${da.i_term ?? '--'}% D=${da.d_term ?? '--'}% FF=${da.weather_ff ?? '--'}% err=${da.error ?? '--'} smart_stop=${da.smart_stop_offset ?? '--'}`);
      lines.push(`thermal: heat=${hr} cool=${cr} inertia=${inr} k_loss=${da.k_loss ?? 0} class=${ec}`);
    });
    return lines.join('\n');
  }

  async _copySnapshot(plant, zones) {
    const text = this._buildSupportSnapshot(plant, zones);
    let copied = false;
    try {
      if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
        await navigator.clipboard.writeText(text);
        copied = true;
      }
    } catch (e) {}
    if (!copied) {
      try {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        document.execCommand('copy');
        ta.remove();
        copied = true;
      } catch (e) {}
    }
    this._copiedNotice = true;
    this.render();
    if (this._copiedTimer) clearTimeout(this._copiedTimer);
    this._copiedTimer = setTimeout(() => {
      this._copiedTimer = null;
      this._copiedNotice = false;
      this.render();
    }, 2400);
  }

  render() {
    if (!this._hass) return;
    this._renderedOnce = true;

    const { plant, zones } = this._discoverPlantAndZones();
    const hours = this._timeframe === '6h' ? 6 : (this._timeframe === '48h' ? 48 : (this._timeframe === '7d' ? 168 : 24));
    const cacheKey = `${this._target}|${hours}`;
    const histData = (this._historyCache[cacheKey] && this._historyCache[cacheKey].data) || {};

    let data;
    if (this._target === 'plant') {
      data = this._buildPlantDashboard(plant, zones, histData, hours);
    } else {
      const zObj = zones.find((z) => z.climate === this._target) || zones[0];
      if (zObj) {
        data = this._buildZoneDashboard(zObj, histData, hours);
      } else {
        data = this._buildPlantDashboard(plant, zones, histData, hours);
      }
    }

    this._chartConfigs = {
      c1: data.panels[0],
      c2: data.panels[1],
    };
    if (data.panels[2]) {
      this._chartConfigs.c3 = data.panels[2];
    }

    const isClassic = (typeof getActiveMzCardStyle === 'function' ? getActiveMzCardStyle() : 'luxury') === 'classic';
    const cardBg = isClassic
      ? 'background: var(--ha-card-background, #1c1d21); border: 1px solid var(--divider-color, rgba(255,255,255,0.12)); box-shadow: none;'
      : 'background: var(--ha-card-background, rgba(16, 23, 38, 0.85)); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid rgba(56, 189, 248, 0.22); box-shadow: 0 12px 32px -8px rgba(0, 0, 0, 0.55);';

    let barsHtml = '';
    if (data.bars) {
      if (data.bars.type === 'pid_balance') {
        barsHtml = `
          <div class="bars-box">
            <div class="bars-title">${escapeHtml(data.bars.title)}</div>
            ${data.bars.items.map((it) => {
              const pct = Math.min(100, Math.abs(it.val) * 1.4);
              return `
                <div class="bar-row">
                  <span class="bar-lbl">${escapeHtml(it.lbl)}</span>
                  <div class="bar-track"><div class="bar-fill" style="width:${pct.toFixed(0)}%;background:${it.color};"></div></div>
                  <span class="bar-val" style="color:${it.color};">${it.val >= 0 ? '+' : ''}${it.val.toFixed(1)}%</span>
                </div>
              `;
            }).join('')}
          </div>
        `;
      } else if (data.bars.type === 'learning') {
        const pct = Math.min(100, Math.round((data.bars.done / Math.max(1, data.bars.total)) * 100));
        barsHtml = `
          <div class="bars-box">
            <div class="bars-title">${escapeHtml(data.bars.title)} (${data.bars.done}/${data.bars.total})</div>
            <div class="bar-track" style="height:10px;margin:6px 0;"><div class="bar-fill" style="width:${pct}%;background:#fbbf24;"></div></div>
          </div>
        `;
      }
    }

    const kpiTitle = data.mode === 'plant' ? this._t('tel_kpi_plant_title') : this._t('tel_kpi_zone_title');
    const showBack = !(this._config && this._config.is_modal);

    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; width: 100%; }
        ha-card {
          display: block; ${cardBg}
          border-radius: var(--card-border-radius, 20px); padding: 18px 20px;
          color: var(--primary-text-color, #e2e8f0); font-family: inherit; box-sizing: border-box;
        }
        .tel-top-nav {
          display: flex; align-items: center; justify-content: space-between;
          flex-wrap: wrap; gap: 10px; margin-bottom: 14px;
        }
        .nav-action-btn {
          background: rgba(255, 255, 255, 0.06);
          border: 1px solid rgba(148, 163, 184, 0.28);
          color: var(--primary-text-color, #e2e8f0);
          padding: 6px 13px; border-radius: 999px;
          font-size: 12.5px; font-weight: 700; cursor: pointer;
          display: inline-flex; align-items: center; gap: 6px;
          transition: all 0.16s ease;
        }
        .nav-action-btn:hover { border-color: #38bdf8; background: rgba(56, 189, 248, 0.16); }
        .copy-btn.copied { border-color: #34d399; color: #34d399; background: rgba(16, 185, 129, 0.18); }
        .tel-header {
          display: flex; align-items: center; justify-content: space-between;
          flex-wrap: wrap; gap: 12px; margin-bottom: 12px;
        }
        .tel-title-wrap { display: flex; align-items: center; gap: 12px; }
        .tel-icon {
          width: 44px; height: 44px; border-radius: 13px;
          background: rgba(56, 189, 248, 0.16); color: #38bdf8;
          display: flex; align-items: center; justify-content: center;
        }
        .tel-title { font-size: 19px; font-weight: 800; }
        .tel-sub { font-size: 12px; color: var(--secondary-text-color, #94a3b8); margin-top: 2px; }
        .tf-bar { display: flex; gap: 5px; background: rgba(0,0,0,0.22); padding: 4px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.06); }
        .tf-btn {
          background: transparent; border: none; color: #94a3b8;
          padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; cursor: pointer;
        }
        .tf-btn.active { background: #0284c7; color: #ffffff; }
        .pill-bar { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; margin-bottom: 14px; }
        .pill-btn {
          background: rgba(255, 255, 255, 0.04);
          border: 1px solid rgba(148, 163, 184, 0.22);
          color: #cbd5e1; border-radius: 999px;
          padding: 6px 13px; font-size: 12.5px; font-weight: 700;
          cursor: pointer; transition: all 0.16s ease;
        }
        .pill-btn:hover { border-color: #38bdf8; color: #ffffff; }
        .pill-btn.active {
          background: rgba(14, 165, 233, 0.24);
          border-color: #38bdf8; color: #ffffff;
        }
        .grid-2x2 {
          display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 14px; align-items: stretch;
        }
        @media (max-width: 980px) { .grid-2x2 { grid-template-columns: 1fr; } }
        .chart-card {
          background: rgba(255, 255, 255, 0.025);
          border: 1px solid rgba(255, 255, 255, 0.07);
          border-radius: 14px; padding: 12px 14px;
          display: flex; flex-direction: column; height: 100%; box-sizing: border-box;
        }
        .chart-head {
          display: flex; align-items: center; justify-content: space-between;
          flex-wrap: wrap; gap: 6px; margin-bottom: 6px;
        }
        .chart-title { font-size: 13.5px; font-weight: 800; }
        .chart-badge {
          font-size: 10px; font-weight: 800; padding: 2px 8px;
          border-radius: 6px; border: 1px solid; letter-spacing: 0.3px;
        }
        .chart-banner {
          font-size: 11.5px; font-weight: 600; color: #cbd5e1;
          background: rgba(148,163,184,0.12); border: 1px solid rgba(148,163,184,0.22);
          border-radius: 8px; padding: 5px 9px; margin-bottom: 6px;
        }
        .chart-empty { padding: 48px 16px; text-align: center; color: #94a3b8; font-size: 13px; }
        .chart-svg-wrap { position: relative; width: 100%; }
        .chart-svg { width: 100%; height: auto; display: block; cursor: crosshair; }
        .chart-tooltip {
          position: absolute; top: 8px; pointer-events: none;
          background: rgba(15, 23, 42, 0.94); border: 1px solid rgba(56, 189, 248, 0.45);
          border-radius: 10px; padding: 7px 10px; font-size: 11px; color: #f8fafc;
          box-shadow: 0 8px 24px rgba(0,0,0,0.45); z-index: 20; white-space: nowrap;
        }
        .chart-legend {
          display: flex; flex-wrap: wrap; gap: 10px; margin-top: 6px;
          padding-top: 6px; border-top: 1px solid rgba(255,255,255,0.05);
          font-size: 11px; color: #cbd5e1;
        }
        .chart-leg-item { display: inline-flex; align-items: center; gap: 5px; }
        .chart-leg-dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
        .kpi-panel {
          background: rgba(255, 255, 255, 0.025);
          border: 1px solid rgba(255, 255, 255, 0.07);
          border-radius: 14px; padding: 14px 16px;
          display: flex; flex-direction: column; justify-content: space-between;
        }
        .kpi-panel-title { font-size: 14px; font-weight: 800; margin-bottom: 10px; }
        .kpi-list { display: flex; flex-direction: column; gap: 7px; }
        .kpi-row {
          display: flex; justify-content: space-between; align-items: center;
          gap: 8px; font-size: 12.5px; padding-bottom: 6px;
          border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }
        .kpi-row:last-child { border-bottom: none; padding-bottom: 0; }
        .kpi-k { color: var(--secondary-text-color, #94a3b8); font-weight: 600; }
        .kpi-v { font-weight: 800; text-align: right; font-variant-numeric: tabular-nums; }
        .bars-box { margin-top: 12px; padding-top: 10px; border-top: 1px solid rgba(255, 255, 255, 0.08); }
        .bars-title { font-size: 12px; font-weight: 800; color: #cbd5e1; margin-bottom: 7px; }
        .bar-row { display: grid; grid-template-columns: 28px 1fr 56px; align-items: center; gap: 8px; margin-bottom: 5px; font-size: 11.5px; }
        .bar-lbl { font-weight: 800; color: #94a3b8; }
        .bar-track { height: 7px; border-radius: 999px; background: rgba(255,255,255,0.07); overflow: hidden; }
        .bar-fill { height: 100%; border-radius: 999px; }
        .bar-val { text-align: right; font-weight: 800; font-variant-numeric: tabular-nums; }
      </style>
      <ha-card>
        <div class="tel-top-nav">
          <div>
            ${showBack ? `<button type="button" class="nav-action-btn" id="tel-back-btn">← ${escapeHtml(this._t('tel_back_diag'))}</button>` : ''}
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <button type="button" class="nav-action-btn copy-btn ${this._copiedNotice ? 'copied' : ''}" id="copy_snapshot_btn">
              ${this._copiedNotice ? `✓ ${escapeHtml(this._t('tel_copied'))}` : `📋 ${escapeHtml(this._t('tel_copy_snapshot'))}`}
            </button>
          </div>
        </div>

        <div class="tel-header">
          <div class="tel-title-wrap">
            <div class="tel-icon"><ha-icon icon="mdi:chart-areaspline"></ha-icon></div>
            <div>
              <div class="tel-title">${escapeHtml(this._t('tel_title'))}</div>
              <div class="tel-sub">${escapeHtml(this._t('tel_sub'))}</div>
            </div>
          </div>
          <div class="tf-bar">
            ${['6h', '24h', '48h', '7d'].map((tf) => `
              <button type="button" class="tf-btn ${this._timeframe === tf ? 'active' : ''}" data-tf="${tf}">${escapeHtml(tf)}</button>
            `).join('')}
          </div>
        </div>

        <div class="pill-bar">
          <button type="button" class="pill-btn ${this._target === 'plant' ? 'active' : ''}" data-target="plant">🏭 ${escapeHtml(this._t('central_plant'))}</button>
          ${zones.map((z) => `
            <button type="button" class="pill-btn ${this._target === z.climate ? 'active' : ''}" data-target="${escapeHtml(z.climate)}">${escapeHtml(z.title)}</button>
          `).join('')}
        </div>

        <div class="grid-2x2">
          <div>${mzBuildSvgChart(data.panels[0], 'c1')}</div>
          <div>${mzBuildSvgChart(data.panels[1], 'c2')}</div>
          ${data.panels[2] ? `<div>${mzBuildSvgChart(data.panels[2], 'c3')}</div>` : ''}
          <div class="kpi-panel">
            <div>
              <div class="kpi-panel-title">${escapeHtml(kpiTitle)}</div>
              <div class="kpi-list">
                ${data.kpis.map((k) => `
                  <div class="kpi-row">
                    <span class="kpi-k">${k.icon} ${escapeHtml(k.label)}</span>
                    <span class="kpi-v" style="color:${k.color};">${escapeHtml(k.val)}</span>
                  </div>
                `).join('')}
              </div>
            </div>
            ${barsHtml}
          </div>
        </div>
      </ha-card>
    `;

    const backBtn = this.shadowRoot.getElementById('tel-back-btn');
    if (backBtn) {
      backBtn.addEventListener('click', () => {
        navigateOrFallbackModal(this, 'diagnostica', () => openMzStandaloneModal('diagnostics', this._hass));
      });
    }
    const copyBtn = this.shadowRoot.getElementById('copy_snapshot_btn');
    if (copyBtn) {
      copyBtn.addEventListener('click', () => this._copySnapshot(plant, zones));
    }
    this.shadowRoot.querySelectorAll('[data-target]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this._target = btn.dataset.target;
        this._consumedTarget = this._target;
        try { sessionStorage.setItem('mz_telemetry_target', this._target); } catch (e) {}
        this.render();
        this._ensureHistoryLoaded();
      });
    });
    this.shadowRoot.querySelectorAll('[data-tf]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this._timeframe = btn.dataset.tf;
        this.render();
        this._ensureHistoryLoaded();
      });
    });
    mzBindChartTooltips(this.shadowRoot, this._chartConfigs);
  }
}

if (!customElements.get('multizone-thermostat-telemetry-card')) {
  customElements.define('multizone-thermostat-telemetry-card', MultizoneThermostatTelemetryCard);
}
/* ==================== SCHEDULER CARD STYLES ==================== */
const SCHEDULER_CARD_STYLES = `
        :host {
          display: block;
          --card-border-radius: var(--ha-card-border-radius, 20px);
          font-family: var(--paper-font-body1_-_font-family, sans-serif);
        }
        ha-card {
          display: block;
          padding: 20px;
          border-radius: var(--card-border-radius);
          background-color: var(--card-background-color, #1e293b);
          color: var(--primary-text-color, #f8fafc);
          box-sizing: border-box;
          position: relative;
        }
        .header-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 16px;
          margin-bottom: 20px;
          padding-bottom: 16px;
          border-bottom: 1px solid var(--divider-color, rgba(255, 255, 255, 0.1));
        }
        .header-title-box {
          display: flex;
          align-items: center;
          flex-wrap: wrap;
          gap: 12px;
        }
        .header-title-box ha-icon {
          --mdc-icon-size: 32px;
          color: #38bdf8;
        }
        .header-title {
          font-size: 1.35rem;
          font-weight: 700;
        }
        .header-badges {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 8px;
        }
        .badge {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          padding: 6px 12px;
          border-radius: 9999px;
          font-size: 0.85rem;
          font-weight: 600;
          background: rgba(255, 255, 255, 0.08);
          border: 1px solid rgba(255, 255, 255, 0.12);
        }
        .badge-btn {
          cursor: pointer;
          transition: all 0.2s ease;
        }
        .badge-btn:hover {
          background: rgba(255, 255, 255, 0.18);
          transform: translateY(-1px);
        }
        .badge-green {
          background: rgba(16, 185, 129, 0.2);
          border-color: rgba(16, 185, 129, 0.4);
          color: #34d399;
        }
        .badge-orange {
          background: rgba(249, 115, 22, 0.2);
          border-color: rgba(249, 115, 22, 0.4);
          color: #fb923c;
        }
        .badge-amber {
          background: rgba(245, 158, 11, 0.2);
          border-color: rgba(245, 158, 11, 0.4);
          color: #fcd34d;
        }
        .badge-blue {
          background: rgba(56, 189, 248, 0.2);
          border-color: rgba(56, 189, 248, 0.4);
          color: #38bdf8;
        }
        .badge-gray {
          background: rgba(148, 163, 184, 0.15);
          border-color: rgba(148, 163, 184, 0.3);
          color: #94a3b8;
        }
        .header-actions {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 10px;
        }
        .btn {
          display: inline-flex;
          align-items: center;
          justify-content: center;
          gap: 6px;
          padding: 8px 14px;
          border-radius: 8px;
          font-size: 0.875rem;
          font-weight: 600;
          cursor: pointer;
          border: none;
          transition: all 0.2s ease;
          background: rgba(255, 255, 255, 0.1);
          color: white;
        }
        .btn:hover {
          background: rgba(255, 255, 255, 0.2);
          transform: translateY(-1px);
        }
        .btn-primary { background: #0284c7; color: white; }
        .btn-primary:hover { background: #0369a1; }
        .btn-amber { background: #d97706; color: white; }
        .btn-amber:hover { background: #b45309; }
        .btn-danger { background: #dc2626; color: white; }
        .btn-danger:hover { background: #b91c1c; }
        
        .live-zones-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
          gap: 14px;
          margin-bottom: 24px;
        }
        .zone-card {
          background: rgba(255, 255, 255, 0.04);
          border: 1px solid rgba(255, 255, 255, 0.08);
          border-radius: 14px;
          padding: 14px;
          display: flex;
          flex-direction: column;
          gap: 10px;
          transition: border-color 0.2s;
        }
        .zone-card:hover { border-color: rgba(255, 255, 255, 0.18); }
        .zone-card-top {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 8px;
          flex-wrap: wrap;
        }
        .zone-card-title {
          font-weight: 700;
          font-size: 1.02rem;
          line-height: 1.25;
          word-break: break-word;
        }
        .zone-card-mid {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
          flex-wrap: wrap;
        }
        .temp-display {
          display: flex;
          align-items: baseline;
          gap: 6px;
        }
        .current-temp { font-size: 1.45rem; font-weight: 800; }
        .target-temp { font-size: 1.15rem; font-weight: 600; opacity: 0.85; }
        .temp-controls {
          display: flex;
          align-items: center;
          gap: 6px;
        }
        .btn-circle {
          width: 32px;
          height: 32px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          background: rgba(255, 255, 255, 0.1);
          color: white;
          border: none;
          font-size: 1.1rem;
          cursor: pointer;
          transition: all 0.2s;
        }
        .btn-circle:hover { background: rgba(255, 255, 255, 0.25); }
        .zone-card-bottom {
          display: flex;
          align-items: center;
          justify-content: space-between;
          font-size: 0.75rem;
          opacity: 0.75;
          border-top: 1px solid rgba(255, 255, 255, 0.08);
          padding-top: 8px;
          margin-top: 4px;
          gap: 8px;
          line-height: 1.4;
          overflow: hidden;
        }
        .zone-card-bottom span {
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }

        .editor-box {
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid rgba(255, 255, 255, 0.08);
          border-radius: 16px;
          padding: 16px;
          margin-bottom: 24px;
        }
        .editor-header-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-bottom: 14px;
        }
        .profile-tabs {
          display: flex;
          flex-wrap: wrap;
          gap: 6px;
        }
        .profile-tab {
          padding: 8px 16px;
          border-radius: 10px;
          background: rgba(255, 255, 255, 0.06);
          color: var(--primary-text-color, #f8fafc);
          font-weight: 600;
          cursor: pointer;
          border: 1px solid transparent;
          transition: all 0.2s;
        }
        .profile-tab.active {
          background: #0284c7;
          color: white;
          border-color: #38bdf8;
        }
        .editor-controls {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          gap: 10px;
        }
        .baseline-select-box {
          display: flex;
          align-items: center;
          gap: 6px;
          font-size: 0.875rem;
        }
        select, input[type="text"], input[type="number"], input[type="time"], input[type="datetime-local"] {
          background: rgba(15, 23, 42, 0.8);
          border: 1px solid rgba(255, 255, 255, 0.15);
          color: white;
          padding: 6px 10px;
          border-radius: 6px;
          font-size: 0.875rem;
          outline: none;
        }
        select:focus, input:focus { border-color: #38bdf8; }
        .bg-notice-banner {
          background: rgba(245, 158, 11, 0.12);
          border: 1px solid rgba(245, 158, 11, 0.3);
          color: #fcd34d;
          padding: 8px 12px;
          border-radius: 8px;
          font-size: 0.85rem;
          margin-bottom: 14px;
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .toolbar-bar {
          display: flex;
          flex-wrap: wrap;
          align-items: center;
          justify-content: space-between;
          gap: 12px;
          margin-bottom: 16px;
          background: rgba(255, 255, 255, 0.03);
          padding: 10px 14px;
          border-radius: 12px;
        }
        .day-pills { display: flex; gap: 4px; }
        .day-pill {
          padding: 6px 12px;
          border-radius: 8px;
          background: rgba(255, 255, 255, 0.06);
          cursor: pointer;
          font-size: 0.85rem;
          font-weight: 600;
          transition: all 0.2s;
        }
        .day-pill.active { background: #0284c7; color: white; }
        .day-pill.today::after { content: " •"; color: #38bdf8; font-weight: 900; }

        .matrix-container {
          overflow-x: auto;
          -webkit-overflow-scrolling: touch;
          margin-bottom: 20px;
        }
        .time-ruler {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 8px;
          min-width: 680px;
        }
        .ruler-spacer {
          width: 170px;
          flex-shrink: 0;
          box-sizing: border-box;
          position: sticky;
          left: 0;
          background: #1e293b;
          z-index: 20;
          height: 20px;
        }
        .ruler-track {
          flex: 1;
          position: relative;
          height: 20px;
          border-bottom: 1px solid rgba(255, 255, 255, 0.1);
          border-left: 1px solid transparent;
          border-right: 1px solid transparent;
          box-sizing: border-box;
        }
        .ruler-hour {
          position: absolute;
          top: 0;
          transform: translateX(-50%);
          font-size: 0.75rem;
          color: rgba(255, 255, 255, 0.6);
          white-space: nowrap;
          user-select: none;
        }
        .ruler-hour.ruler-start {
          transform: translateX(0);
        }
        .ruler-hour.ruler-end {
          transform: translateX(-100%);
        }
        .matrix-row {
          display: flex;
          align-items: center;
          margin-bottom: 8px;
          gap: 10px;
          min-width: 680px;
        }
        .room-label-box {
          width: 170px;
          flex-shrink: 0;
          box-sizing: border-box;
          position: sticky;
          left: 0;
          background: #1e293b;
          z-index: 20;
          padding-right: 6px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 4px;
        }
        .room-title {
          font-size: 0.875rem;
          font-weight: 600;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .room-copy-btn {
          background: none;
          border: none;
          color: rgba(255, 255, 255, 0.6);
          cursor: pointer;
          padding: 2px;
          font-size: 0.85rem;
        }
        .room-copy-btn:hover { color: white; }
        .timeline-track {
          flex: 1;
          height: 38px;
          background: rgba(255, 255, 255, 0.05);
          border-radius: 8px;
          position: relative;
          cursor: crosshair;
          overflow: hidden;
          border: 1px solid rgba(255, 255, 255, 0.08);
          box-sizing: border-box;
        }
        .grid-line {
          position: absolute;
          top: 0;
          bottom: 0;
          width: 1px;
          background: rgba(255, 255, 255, 0.04);
          pointer-events: none;
        }
        .current-time-line {
          position: absolute;
          top: 0;
          bottom: 0;
          width: 2px;
          background: #ef4444;
          z-index: 10;
          pointer-events: none;
          box-shadow: 0 0 6px #ef4444;
        }
        .time-block {
          position: absolute;
          top: 3px;
          bottom: 3px;
          border-radius: 6px;
          display: flex;
          align-items: center;
          padding: 0 6px;
          font-size: 0.75rem;
          font-weight: 700;
          color: white;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
          cursor: pointer;
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
          transition: transform 0.1s, filter 0.1s;
          z-index: 2;
        }
        .time-block:hover {
          transform: scaleY(1.08);
          filter: brightness(1.15);
          z-index: 5;
        }
        .time-block.baseline-block {
          opacity: 0.36;
          border: 1px dashed rgba(255, 255, 255, 0.35);
          box-shadow: none;
          font-weight: 500;
          font-size: 0.68rem;
          z-index: 1;
          pointer-events: none;
        }
        .time-block.manual-override-block {
          background: linear-gradient(135deg, rgba(245, 158, 11, 0.92), rgba(217, 119, 6, 0.92));
          border: 1px solid #fde68a;
          z-index: 6;
          box-shadow: 0 0 8px rgba(245, 158, 11, 0.45);
        }
        .matrix-row.general-master-row {
          padding-bottom: 8px;
          margin-bottom: 10px;
          border-bottom: 1px dashed rgba(56, 189, 248, 0.35);
        }
        .matrix-row.general-master-row .room-title {
          color: #38bdf8;
          font-weight: 700;
        }
        .matrix-row.general-master-row .timeline-track {
          border-color: rgba(56, 189, 248, 0.35);
          background: rgba(56, 189, 248, 0.06);
        }
        .block-comfort { background: linear-gradient(135deg, #f97316, #ea580c); }
        .block-eco { background: linear-gradient(135deg, #22c55e, #16a34a); }
        .block-sleep { background: linear-gradient(135deg, #6366f1, #4f46e5); }
        .block-away { background: linear-gradient(135deg, #06b6d4, #0891b2); }

        .matrix-table-container {
          margin-top: 24px;
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid rgba(255, 255, 255, 0.08);
          border-radius: 14px;
          padding: 16px;
          overflow-x: auto;
        }
        .matrix-table-title {
          font-size: 1.1rem;
          font-weight: 700;
          margin-bottom: 12px;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        table {
          width: 100%;
          border-collapse: collapse;
          font-size: 0.875rem;
        }
        th, td {
          padding: 10px 12px;
          text-align: left;
          border-bottom: 1px solid rgba(255, 255, 255, 0.06);
        }
        th { font-weight: 600; color: rgba(255, 255, 255, 0.7); }
        /* Preset summary card */
        .preset-summary-card {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.08);
          border-radius: 14px;
          padding: 14px;
          margin-top: 14px;
        }
        .preset-summary-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 12px;
        }
        .preset-summary-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
          gap: 10px;
        }
        .preset-summary-zone-card {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.06);
          border-radius: 10px;
          padding: 10px 12px;
        }
        .preset-zone-name {
          font-weight: 600;
          font-size: 0.85rem;
          margin-bottom: 6px;
          color: rgba(255, 255, 255, 0.9);
        }
        .preset-badges-row {
          display: flex;
          gap: 6px;
          flex-wrap: wrap;
        }
        .preset-badge {
          font-size: 0.75rem;
          font-weight: 600;
          padding: 3px 7px;
          border-radius: 6px;
        }
        .preset-badge.badge-comfort {
          background: rgba(239, 68, 68, 0.15);
          color: #f87171;
          border: 1px solid rgba(239, 68, 68, 0.3);
        }
        .preset-badge.badge-eco {
          background: rgba(34, 197, 94, 0.15);
          color: #4ade80;
          border: 1px solid rgba(34, 197, 94, 0.3);
        }
        .preset-badge.badge-sleep {
          background: rgba(59, 130, 246, 0.15);
          color: #60a5fa;
          border: 1px solid rgba(59, 130, 246, 0.3);
        }
        .preset-badge.badge-away {
          background: rgba(148, 163, 184, 0.15);
          color: #cbd5e1;
          border: 1px solid rgba(148, 163, 184, 0.3);
        }

        /* Responsive Mobile Layout Fixes for Scheduler Panel */
        @media (max-width: 768px) {
          ha-card {
            padding: 14px 10px;
          }
          .header-bar {
            flex-direction: column;
            align-items: flex-start;
            gap: 12px;
          }
          .header-title-box {
            width: 100%;
            justify-content: space-between;
          }
          .header-title {
            font-size: 1.15rem;
          }
          .header-badges {
            width: 100%;
          }
          .header-actions {
            width: 100%;
            display: grid;
            grid-template-columns: 1fr;
            gap: 8px;
          }
          .header-actions .btn {
            width: 100%;
            text-align: center;
            padding: 10px;
          }
          .live-zones-grid {
            grid-template-columns: 1fr;
            gap: 10px;
          }
          .editor-header-bar {
            flex-direction: column;
            align-items: stretch;
            gap: 10px;
          }
          .profile-tabs {
            display: flex;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            width: 100%;
            padding-bottom: 4px;
          }
          .editor-controls {
            justify-content: space-between;
            width: 100%;
          }
          .toolbar-bar {
            flex-direction: column;
            align-items: stretch;
            gap: 10px;
            padding: 10px 8px;
          }
          .day-pills {
            display: flex;
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            scrollbar-width: none;
            padding-bottom: 4px;
            width: 100%;
          }
          .day-pills::-webkit-scrollbar { display: none; }
          .matrix-container {
            overflow-x: auto;
            -webkit-overflow-scrolling: touch;
            width: 100%;
          }
          .time-ruler, .matrix-row {
            min-width: 680px;
          }
          .ruler-spacer,
          .room-label-box {
            width: 120px;
          }
          .matrix-table-container table {
            min-width: 520px;
          }
          .preset-summary-grid {
            grid-template-columns: 1fr;
          }
        }

        /* Slot modal enhancements */
        .slot-modal-wide {
          max-width: 580px;
          width: 100%;
        }
        .form-section {
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.07);
          border-radius: 12px;
          padding: 12px 14px;
          margin-bottom: 14px;
        }
        .sub-label {
          font-size: 0.75rem;
          color: rgba(255, 255, 255, 0.6);
          display: block;
          margin-bottom: 4px;
        }
        .time-input {
          background: rgba(0, 0, 0, 0.25);
          border: 1px solid rgba(255, 255, 255, 0.15);
          border-radius: 8px;
          color: white;
          padding: 8px 10px;
          font-size: 1rem;
          width: 100%;
          box-sizing: border-box;
          font-family: inherit;
        }
        .duration-badge {
          font-size: 0.78rem;
          background: rgba(56, 189, 248, 0.15);
          color: #38bdf8;
          border: 1px solid rgba(56, 189, 248, 0.3);
          border-radius: 6px;
          padding: 3px 8px;
        }
        .quick-duration-bar {
          display: flex;
          gap: 6px;
          flex-wrap: wrap;
          margin-top: 10px;
          align-items: center;
        }
        .duration-pill {
          background: rgba(255, 255, 255, 0.06);
          border: 1px solid rgba(255, 255, 255, 0.12);
          color: white;
          border-radius: 14px;
          padding: 4px 10px;
          font-size: 0.75rem;
          cursor: pointer;
          transition: all 0.15s ease;
        }
        .duration-pill:hover {
          background: rgba(255, 255, 255, 0.12);
          border-color: rgba(255, 255, 255, 0.25);
        }
        .duration-pill.active {
          background: #0284c7;
          border-color: #38bdf8;
          color: white;
          font-weight: 600;
        }
        .general-preset-grid {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 8px;
        }
        .general-preset-card {
          display: flex;
          flex-direction: column;
          align-items: center;
          justify-content: center;
          padding: 10px 6px;
          border-radius: 10px;
          border: 2px solid rgba(255, 255, 255, 0.1);
          background: rgba(255, 255, 255, 0.04);
          color: white;
          cursor: pointer;
          transition: all 0.15s ease;
        }
        .general-preset-card:hover {
          border-color: rgba(255, 255, 255, 0.25);
          background: rgba(255, 255, 255, 0.08);
        }
        .general-preset-card.active {
          border-color: #38bdf8;
          background: rgba(56, 189, 248, 0.2);
          box-shadow: 0 0 12px rgba(56, 189, 248, 0.3);
        }
        .preset-card-icon {
          font-size: 1.4rem;
          margin-bottom: 4px;
        }
        .preset-card-name {
          font-size: 0.8rem;
          font-weight: 600;
        }
        .zone-exceptions-container {
          display: flex;
          flex-direction: column;
          gap: 8px;
          max-height: 220px;
          overflow-y: auto;
          padding-right: 4px;
        }
        .zone-exception-row {
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 8px 10px;
          background: rgba(255, 255, 255, 0.02);
          border: 1px solid rgba(255, 255, 255, 0.06);
          border-radius: 8px;
          gap: 12px;
        }
        .zone-exception-name {
          font-weight: 600;
          font-size: 0.82rem;
          color: rgba(255, 255, 255, 0.9);
          flex: 1;
          white-space: nowrap;
          overflow: hidden;
          text-overflow: ellipsis;
        }
        .zone-override-select {
          background: #0f172a;
          border: 1px solid rgba(255, 255, 255, 0.18);
          color: white;
          border-radius: 6px;
          padding: 5px 8px;
          font-size: 0.8rem;
          max-width: 280px;
          font-family: inherit;
        }
        .btn-xs {
          padding: 2px 7px;
          font-size: 0.72rem;
        }

        .modal-overlay {
          position: fixed;
          inset: 0;
          background: rgba(0, 0, 0, 0.75);
          backdrop-filter: blur(4px);
          z-index: 9999;
          display: flex;
          align-items: center;
          justify-content: center;
          padding: 16px;
          box-sizing: border-box;
        }
        .modal-box {
          background: #1e293b;
          border: 1px solid rgba(255, 255, 255, 0.15);
          border-radius: 18px;
          padding: 24px;
          max-width: 520px;
          width: 100%;
          box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
          color: white;
          max-height: 90vh;
          overflow-y: auto;
        }
        .modal-title {
          font-size: 1.25rem;
          font-weight: 700;
          margin-bottom: 16px;
          display: flex;
          align-items: center;
          justify-content: space-between;
        }
        .modal-close-btn {
          background: none;
          border: none;
          color: rgba(255, 255, 255, 0.6);
          font-size: 1.2rem;
          cursor: pointer;
        }
        .form-group {
          margin-bottom: 16px;
          display: flex;
          flex-direction: column;
          gap: 6px;
        }
        .form-label {
          font-size: 0.85rem;
          font-weight: 600;
          color: rgba(255, 255, 255, 0.8);
        }
        .checkbox-group { display: flex; flex-wrap: wrap; gap: 8px; }
        .checkbox-label {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 0.85rem;
          background: rgba(255, 255, 255, 0.05);
          padding: 4px 8px;
          border-radius: 6px;
          cursor: pointer;
        }
        .modal-actions {
          display: flex;
          justify-content: flex-end;
          gap: 10px;
          margin-top: 20px;
        }
        .radar-list {
          margin-top: 14px;
          display: flex;
          flex-direction: column;
          gap: 8px;
          max-height: 250px;
          overflow-y: auto;
        }
        .radar-item {
          background: rgba(255, 255, 255, 0.04);
          padding: 10px 12px;
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          border-left: 4px solid #f97316;
        }
        .radar-item-left { display: flex; flex-direction: column; gap: 2px; }
        .radar-item-right { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; }
        .sched-toast {
          position: fixed;
          bottom: 20px;
          right: 20px;
          z-index: 1200;
          padding: 10px 16px;
          border-radius: 10px;
          font-size: 0.85rem;
          font-weight: 600;
          color: #f8fafc;
          background: rgba(15, 23, 42, 0.95);
          border: 1px solid rgba(255, 255, 255, 0.15);
          box-shadow: 0 10px 25px rgba(0, 0, 0, 0.45);
          opacity: 0;
          transform: translateY(8px);
          pointer-events: none;
          transition: opacity 0.2s ease, transform 0.2s ease;
          max-width: min(360px, calc(100vw - 32px));
        }
        .sched-toast.visible {
          opacity: 1;
          transform: translateY(0);
        }
        .sched-toast.success {
          background: rgba(6, 78, 59, 0.95);
          border-color: rgba(52, 211, 153, 0.55);
          color: #d1fae5;
        }
        .sched-toast.error {
          background: rgba(127, 29, 29, 0.95);
          border-color: rgba(248, 113, 113, 0.6);
          color: #fee2e2;
        }
`;
class MultizoneThermostatSchedulerCard extends HTMLElement {
  getCardSize() { return 6; }

  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._hass = null;
    this._config = {};
    this._editorProfileId = 'standard';
    const dayMap = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
    this._selectedDay = dayMap[new Date().getDay()] || 'mon';
    this._activeBrush = 'comfort'; // 'comfort', 'eco', 'sleep', 'away', 'erase'
    this._activeModal = null; // null | 'slot' | 'activate' | 'smart_return' | 'duplicate'
    this._modalData = {};
    this._copiedRoomSchedule = null;
    this._localScheduleCache = null;
    this._lastHaScheduleJson = "";
    this._rendered = false;
    this._refreshTimer = null;
    this._presetRefreshTimer = null;
    this._toastTimer = null;
  }

  setConfig(config) {
    this._config = config || {};
  }

  set hass(hass) {
    this._hass = hass;
    const currentMasterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(hass) : 'heat';
    if (!this._rendered) {
      this.render();
      this._rendered = true;
      this._lastMasterHvacMode = currentMasterMode;
      const raw = this._extractHaScheduleStatus();
      this._lastHaScheduleJson = raw ? JSON.stringify(raw) : "";
    } else {
      let masterModeChanged = false;
      if (this._lastMasterHvacMode && currentMasterMode !== this._lastMasterHvacMode) {
        masterModeChanged = true;
      }
      this._lastMasterHvacMode = currentMasterMode;

      const raw = this._extractHaScheduleStatus();
      const currentJson = raw ? JSON.stringify(raw) : "";
      if (currentJson && currentJson !== this._lastHaScheduleJson) {
        this._lastHaScheduleJson = currentJson;
        this._localScheduleCache = null;
        this.renderHeader();
        this.renderLiveZones();
        this.renderEditor();
        this.renderPresetMatrixTable();
      } else {
        if (masterModeChanged) {
          this.renderPresetMatrixTable();
          this.renderLiveZones();
        }
        this.updateDynamicState();
      }
    }
  }

  connectedCallback() {
    this._refreshTimer = setInterval(() => {
      this.updateCurrentTimeIndicator();
    }, 60000);
  }

  disconnectedCallback() {
    if (this._refreshTimer) {
      clearInterval(this._refreshTimer);
      this._refreshTimer = null;
    }
    if (this._presetRefreshTimer) {
      clearTimeout(this._presetRefreshTimer);
      this._presetRefreshTimer = null;
    }
    if (this._toastTimer) {
      clearTimeout(this._toastTimer);
      this._toastTimer = null;
    }
  }

  _t(key) {
    return getTranslation(this._hass, key);
  }

  _extractHaScheduleStatus() {
    if (!this._hass || !this._hass.states) return null;
    for (const eid of Object.keys(this._hass.states)) {
      if (eid.startsWith('switch.') && (eid.includes('weekly_scheduler') || eid.includes('scheduler'))) {
        const s = this._hass.states[eid];
        if (s.attributes && s.attributes.schedule_status) {
          return s.attributes.schedule_status;
        }
      }
    }
    const masterEid = findMasterEntity(this._hass);
    if (masterEid && this._hass.states[masterEid]?.attributes?.schedule_status) {
      return this._hass.states[masterEid].attributes.schedule_status;
    }
    for (const eid of Object.keys(this._hass.states)) {
      if (this._hass.states[eid]?.attributes?.schedule_status) {
        return this._hass.states[eid].attributes.schedule_status;
      }
    }
    return null;
  }

  _getScheduleStatus() {
    if (this._localScheduleCache) {
      return this._localScheduleCache;
    }
    const haSched = this._extractHaScheduleStatus();
    if (haSched) return haSched;
    return this._getDefaultSchedule();
  }

  _getDefaultSchedule() {
    return {
      scheduler_enabled: true,
      active_profile: 'standard',
      profile_expires_at: null,
      fallback_profile: 'standard',
      profiles: {
        standard: {
          name: 'Standard',
          baseline_preset: 'eco',
          days: { mon: {}, tue: {}, wed: {}, thu: {}, fri: {}, sat: {}, sun: {} }
        },
        smart_working: {
          name: 'Smart Working',
          baseline_preset: 'eco',
          days: { mon: {}, tue: {}, wed: {}, thu: {}, fri: {}, sat: {}, sun: {} }
        },
        holiday: {
          name: 'Festivo',
          baseline_preset: 'eco',
          days: { mon: {}, tue: {}, wed: {}, thu: {}, fri: {}, sat: {}, sun: {} }
        }
      },
      manual_overrides: {},
      smart_start_info: {},
      smart_return: null,
      smart_return_plan: {},
      preset_matrix: {
        comfort: {},
        eco: {},
        sleep: {},
        away: {}
      }
    };
  }

  _getZones() {
    if (!this._hass || !this._hass.states) return [];
    const zones = [];
    const seenClimates = new Set();

    const getRates = (climateId, cState) => {
      let heatingRate = (cState.attributes && typeof cState.attributes.heating_rate === 'number')
        ? celsiusDeltaToDisplay(cState.attributes.heating_rate, this._hass)
        : null;
      let coolingRate = (cState.attributes && typeof cState.attributes.cooling_rate === 'number')
        ? celsiusDeltaToDisplay(cState.attributes.cooling_rate, this._hass)
        : null;

      if ((heatingRate === null || coolingRate === null) && this._hass && this._hass.states) {
        const slug = climateId.replace("climate.multizone_thermostat_", "").replace("climate.", "");
        const cleanSlug = slug.replace(/^zona_/, "");
        const isSlugMatch = (id) => {
          if (typeof isZoneEntityMatch === 'function') return isZoneEntityMatch(id, cleanSlug);
          const objId = (id.includes('.') ? id.split('.')[1] : id).toLowerCase();
          const cSlug = cleanSlug.toLowerCase();
          let stripped = objId.replace(/^(multizone_thermostat_|zona_|zone_)/, '');
          if (stripped === cSlug) return true;
          const sfxs = ['_heating_rate', '_velocita_riscaldamento', '_cooling_rate', '_velocita_raffrescamento'];
          for (const sfx of sfxs) {
            if (stripped.endsWith(sfx) && stripped.slice(0, -sfx.length) === cSlug) return true;
          }
          return objId.endsWith('_' + cSlug) || objId.endsWith('_zona_' + cSlug);
        };

        if (coolingRate === null) {
          const cRateEntity = Object.keys(this._hass.states).find(k =>
            k.startsWith('sensor.') && k.includes('cooling_rate') && isSlugMatch(k) &&
            !['unavailable', 'unknown'].includes(this._hass.states[k].state)
          );
          if (cRateEntity) {
            const stObj = this._hass.states[cRateEntity];
            const parsed = parseFloat(stObj.state);
            const uom = String((stObj.attributes && stObj.attributes.unit_of_measurement) || '');
            if (!isNaN(parsed)) {
              coolingRate = uom.includes('°F') ? parsed : celsiusDeltaToDisplay(parsed, this._hass);
            }
          }
        }

        if (heatingRate === null) {
          const hRateEntity = Object.keys(this._hass.states).find(k =>
            k.startsWith('sensor.') && k.includes('heating_rate') && isSlugMatch(k) &&
            !['unavailable', 'unknown'].includes(this._hass.states[k].state)
          );
          if (hRateEntity) {
            const stObj = this._hass.states[hRateEntity];
            const parsed = parseFloat(stObj.state);
            const uom = String((stObj.attributes && stObj.attributes.unit_of_measurement) || '');
            if (!isNaN(parsed)) {
              heatingRate = uom.includes('°F') ? parsed : celsiusDeltaToDisplay(parsed, this._hass);
            }
          }
        }
      }

      return {
        heatingRate: heatingRate !== null ? heatingRate : (isFahrenheit(this._hass) ? 1.8 : 1.0),
        coolingRate: coolingRate
      };
    };

    for (const eid of Object.keys(this._hass.states)) {
      if (!eid.startsWith('select.') && !eid.startsWith('switch.')) continue;
      const s = this._hass.states[eid];
      if (eid.includes('pid_') || eid.includes('split_') || s.attributes?.multizone_type === 'pid_manual_unlock') continue;
      const climateId = s.attributes ? s.attributes.climate_entity : null;
      if (climateId && this._hass.states[climateId] && !seenClimates.has(climateId)) {
        seenClimates.add(climateId);
        const cState = this._hass.states[climateId];
        const name = cleanZoneTitle(cState.attributes.zone_name || cState.attributes.friendly_name || climateId, cState);
        const { heatingRate, coolingRate } = getRates(climateId, cState);
        zones.push({
          id: climateId,
          climate: climateId,
          switch: eid,
          name: name,
          current_temp: typeof cState.attributes.current_temperature === 'number' ? cState.attributes.current_temperature : celsiusToDisplay(20.0, this._hass),
          target_temp: typeof cState.attributes.temperature === 'number' ? cState.attributes.temperature : celsiusToDisplay(20.0, this._hass),
          hvac_mode: cState.state,
          heating_rate: heatingRate,
          cooling_rate: coolingRate,
          manual_override: !!cState.attributes.schedule_manual_override,
          override_until: cState.attributes.schedule_override_until || null,
          smart_start: !!cState.attributes.smart_start_active,
          smart_start_detail: this._formatSmartStartDetail(cState.attributes.smart_start_detail)
        });
      }
    }

    for (const eid of Object.keys(this._hass.states)) {
      if (eid.startsWith('climate.') && (eid.includes('multizone_thermostat_') || this._hass.states[eid]?.attributes?.hybrid_zone === true)) {
        if (!seenClimates.has(eid)) {
          seenClimates.add(eid);
          const cState = this._hass.states[eid];
          const name = cleanZoneTitle(cState.attributes.zone_name || cState.attributes.friendly_name || eid, cState);
          const { heatingRate, coolingRate } = getRates(eid, cState);
          zones.push({
            id: eid,
            climate: eid,
            switch: null,
            name: name,
            current_temp: typeof cState.attributes.current_temperature === 'number' ? cState.attributes.current_temperature : celsiusToDisplay(20.0, this._hass),
            target_temp: typeof cState.attributes.temperature === 'number' ? cState.attributes.temperature : celsiusToDisplay(20.0, this._hass),
            hvac_mode: cState.state,
            heating_rate: heatingRate,
            cooling_rate: coolingRate,
            manual_override: !!cState.attributes.schedule_manual_override,
            override_until: cState.attributes.schedule_override_until || null,
            smart_start: !!cState.attributes.smart_start_active,
            smart_start_detail: this._formatSmartStartDetail(cState.attributes.smart_start_detail)
          });
        }
      }
    }

    zones.sort((a, b) => a.name.localeCompare(b.name));
    return zones;
  }

  _formatSmartStartDetail(detail) {
    if (!detail) return "";
    if (typeof detail === 'string') return detail;
    if (typeof detail === 'object') {
      const parts = [];
      if (detail.start_time) parts.push(String(detail.start_time).slice(0, 5));
      if (detail.target_time) parts.push(`→ ${String(detail.target_time).slice(0, 5)}`);
      if (detail.preset) parts.push(`(${String(detail.preset)})`);
      return parts.join(' ');
    }
    return String(detail);
  }

  _resolvePresetTemp(zoneId, preset) {
    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const sched = this._getScheduleStatus();
    let rawC = null;
    if (sched.preset_matrix && sched.preset_matrix[preset]) {
      if (typeof sched.preset_matrix[preset][zoneId] === 'number') {
        rawC = sched.preset_matrix[preset][zoneId];
      }
    }
    if (rawC === null && this._hass && zoneId && this._hass.states[zoneId]) {
      const zState = this._hass.states[zoneId];
      if (isCoolMode && zState.attributes && zState.attributes.presets_cool && typeof zState.attributes.presets_cool[preset] === 'number') {
        rawC = zState.attributes.presets_cool[preset];
      } else if (zState.attributes && zState.attributes.presets && typeof zState.attributes.presets[preset] === 'number') {
        rawC = zState.attributes.presets[preset];
      }
    }
    if (rawC === null) {
      const defaults = isCoolMode
        ? { comfort: 24.5, eco: 26.5, sleep: 25.5, away: 28.0 }
        : { comfort: 21.0, eco: 19.0, sleep: 17.0, away: 15.0 };
      rawC = defaults[preset] || (isCoolMode ? 25.0 : 20.0);
    }
    return celsiusToDisplay(rawC, this._hass);
  }

  render() {
    this.shadowRoot.innerHTML = `
      <style>${SCHEDULER_CARD_STYLES}</style>
      <ha-card>
        <div id="header-container"></div>
        <div id="zones-container"></div>
        <div id="editor-container"></div>
        <div id="preset-matrix-container"></div>
        <div id="modal-container"></div>
        <div id="sched-toast" class="sched-toast" role="status" aria-live="polite"></div>
      </ha-card>
    `;

    this.renderHeader();
    this.renderLiveZones();
    this.renderEditor();
    this.renderPresetMatrixTable();
  }

  updateDynamicState() {
    const currentMasterMode = typeof getMasterHVACMode === 'function' ? getMasterHVACMode(this._hass) : 'heat';
    if (this._lastMasterHvacMode && currentMasterMode !== this._lastMasterHvacMode) {
      this.renderPresetMatrixTable();
      this.renderLiveZones();
    }
    this._lastMasterHvacMode = currentMasterMode;
    this.renderHeader();
    this.renderLiveZones();
    if (!this._activeModal) {
      this.updateCurrentTimeIndicator();
    }
  }

  renderHeader() {
    const container = this.shadowRoot.querySelector('#header-container');
    if (!container) return;

    const sched = this._getScheduleStatus();
    const enabled = !!sched.scheduler_enabled;
    const activeProf = sched.active_profile || 'standard';
    const profName = sched.profiles?.[activeProf]?.name || activeProf;

    let profPrefix = "🟢";
    if (activeProf === 'smart_working') profPrefix = "💼";
    else if (activeProf === 'holiday') profPrefix = "🎉";

    let expiryHtml = '';
    if (sched.profile_expires_at) {
      const expDate = new Date(sched.profile_expires_at);
      const expStr = isNaN(expDate.getTime()) ? String(sched.profile_expires_at) : expDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      expiryHtml = `
        <span class="badge badge-amber badge-btn" id="btn-cancel-expiry" title="${escapeHtml(getTranslation(this._hass, 'sched_cancel_expiry') || 'Cancel expiration')}">
          ⏳ ${escapeHtml(expStr)} ✕
        </span>
      `;
    }

    let srHtml = '';
    const sr = sched.smart_return;
    if (sr && sr.active) {
      const arr = sr.arrival_time ? sr.arrival_time.substring(0, 5) : '';
      srHtml = `
        <span class="badge badge-orange badge-btn" id="btn-cancel-sr" title="${escapeHtml(getTranslation(this._hass, 'sched_cancel_sr') || 'Cancel Smart Return')}">
          🚗 ${escapeHtml(getTranslation(this._hass, 'sched_return_at') || 'Return at')} ${escapeHtml(arr)} ✕
        </span>
      `;
    }

    container.innerHTML = `
      <div class="header-bar">
        <div class="header-title-box">
          <ha-icon icon="mdi:calendar-clock"></ha-icon>
          <div class="header-title">${escapeHtml(this._t('sched_title'))}</div>
          <div class="header-badges">
            <button class="badge ${enabled ? 'badge-green' : 'badge-gray'} badge-btn" id="btn-toggle-sched">
              ${enabled ? '🟢 ' + escapeHtml(this._t('sched_active')) : '⚪ ' + escapeHtml(this._t('sched_paused'))}
            </button>
            <span class="badge badge-blue">
              ${profPrefix} ${escapeHtml(profName)}
            </span>
            ${expiryHtml}
            ${srHtml}
          </div>
        </div>
        <div class="header-actions">
          <button class="btn btn-primary" id="btn-open-activate">
            📅 ${escapeHtml(this._t('sched_activate_btn'))}
          </button>
          <button class="btn btn-amber" id="btn-open-sr">
            🚗 ${escapeHtml(this._t('sched_smart_return_btn'))}
          </button>
          <button class="btn" id="btn-reset-overrides" title="${escapeHtml(this._t('sched_reset_overrides'))}">
            ↺ ${escapeHtml(this._t('sched_reset_overrides'))}
          </button>
        </div>
      </div>
    `;

    container.querySelector('#btn-toggle-sched')?.addEventListener('click', () => {
      this._toggleScheduler(!enabled);
    });
    container.querySelector('#btn-cancel-expiry')?.addEventListener('click', (e) => {
      e.stopPropagation();
      this._cancelProfileExpiry();
    });
    container.querySelector('#btn-cancel-sr')?.addEventListener('click', (e) => {
      e.stopPropagation();
      this._cancelSmartReturn();
    });
    container.querySelector('#btn-open-activate')?.addEventListener('click', () => {
      this.openActivateModal();
    });
    container.querySelector('#btn-open-sr')?.addEventListener('click', () => {
      this.openSmartReturnModal();
    });
    container.querySelector('#btn-reset-overrides')?.addEventListener('click', () => {
      this._clearAllOverrides();
    });
  }

  _toggleScheduler(enable) {
    if (!this._hass) return;
    for (const eid of Object.keys(this._hass.states)) {
      if (eid.startsWith('switch.') && (eid.includes('weekly_scheduler') || eid.includes('scheduler'))) {
        this._hass.callService('switch', enable ? 'turn_on' : 'turn_off', { entity_id: eid });
        return;
      }
    }
    for (const eid of Object.keys(this._hass.states)) {
      if (eid.startsWith('switch.') && this._hass.states[eid].attributes?.schedule_status && this._hass.states[eid].attributes?.multizone_type !== 'master') {
        this._hass.callService('switch', enable ? 'turn_on' : 'turn_off', { entity_id: eid });
        return;
      }
    }
  }

  _cancelProfileExpiry() {
    if (!this._hass) return;
    const sched = this._getScheduleStatus();
    this._hass.callService('multizone_thermostat', 'activate_schedule_profile', {
      profile_id: sched.fallback_profile || 'standard',
      expires_at: ''
    });
  }

  _cancelSmartReturn() {
    if (!this._hass) return;
    this._hass.callService('multizone_thermostat', 'cancel_smart_return', {});
  }

  _clearAllOverrides() {
    if (!this._hass) return;
    this._hass.callService('multizone_thermostat', 'clear_zone_override', {});
  }

  renderLiveZones() {
    const container = this.shadowRoot.querySelector('#zones-container');
    if (!container) return;

    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const zones = this._getZones();
    if (zones.length === 0) {
      container.innerHTML = `<div style="opacity:0.6; margin-bottom: 20px;">${getTranslation(this._hass, 'sched_no_zones') || 'No thermostat zones configured.'}</div>`;
      return;
    }

    container.innerHTML = `
      <div class="live-zones-grid">
        ${zones.map(z => {
          const safeClimate = escapeHtml(z.climate);
          const safeName = escapeHtml(z.name);
          const unit = getTempUnit(this._hass);
          let badgeHtml = '';
          if (z.hvac_mode === 'off') {
            badgeHtml = `<span class="badge badge-gray" style="color: #f87171;">⛔ ${escapeHtml(this._t('sched_explicit_off'))}</span>`;
          } else if (z.manual_override) {
            let untilStr = '';
            if (z.override_until) {
              const d = new Date(z.override_until);
              untilStr = isNaN(d.getTime()) ? String(z.override_until) : d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
            }
            badgeHtml = `
              <span class="badge badge-amber badge-btn btn-clear-zone-override" data-zone="${safeClimate}" title="${escapeHtml(this._t('sched_restore'))}">
                ✋ ${z.target_temp.toFixed(1)}${unit} ${untilStr ? escapeHtml(this._t('sched_override_until')) + ' ' + escapeHtml(untilStr) : ''} ✕
              </span>
            `;
          } else if (z.smart_start) {
            badgeHtml = `<span class="badge badge-orange">${isCoolMode ? '❄️' : '🔥'} Smart Start ${escapeHtml(z.smart_start_detail || '')}</span>`;
          } else {
            badgeHtml = `<span class="badge badge-green">🌿 ${z.target_temp.toFixed(1)}${unit}</span>`;
          }

          const isOff = z.hvac_mode === 'off';
          const rawZoneRate = (isCoolMode && typeof z.cooling_rate === 'number') ? z.cooling_rate : z.heating_rate;
          const zoneRate = (typeof rawZoneRate === 'number' && !isNaN(rawZoneRate))
            ? (unit === '°F' ? rawZoneRate * 1.8 : rawZoneRate)
            : NaN;
          return `
            <div class="zone-card" data-zone="${safeClimate}">
              <div class="zone-card-top">
                <span class="zone-card-title">${safeName}</span>
                ${badgeHtml}
              </div>
              <div class="zone-card-mid">
                <div class="temp-display">
                  <span class="current-temp">${z.current_temp.toFixed(1)}${unit}</span>
                  <span style="opacity:0.6;">➔</span>
                  <span class="target-temp">${z.target_temp.toFixed(1)}${unit}</span>
                </div>
                <div class="temp-controls">
                  <button class="btn-circle btn-temp-down" data-zone="${safeClimate}" data-target="${z.target_temp}">-</button>
                  <button class="btn-circle btn-temp-up" data-zone="${safeClimate}" data-target="${z.target_temp}">+</button>
                  <button class="btn ${isOff ? 'btn-primary' : 'btn-danger'}" data-zone="${safeClimate}" data-action="toggle-power" style="padding: 4px 10px; font-size: 0.75rem;">
                    ${isOff ? escapeHtml(this._t('sched_turn_on')) : 'OFF'}
                  </button>
                </div>
              </div>
              <div class="zone-card-bottom">
                <span>⚡ Inerzia: ${(typeof zoneRate === 'number' && !isNaN(zoneRate)) ? zoneRate.toFixed(1) : '--'} ${unit}/h</span>
                <span title="${safeClimate}">${escapeHtml(z.climate.replace('climate.', ''))}</span>
              </div>
            </div>
          `;
        }).join('')}
      </div>
    `;

    container.querySelectorAll('.btn-clear-zone-override').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const cid = btn.getAttribute('data-zone');
        if (this._hass && cid) {
          this._hass.callService('multizone_thermostat', 'clear_zone_override', { entity_id: cid });
        }
      });
    });

    const stepZoneTemp = (cid, direction, fallbackCur) => {
      const cState = this._hass && this._hass.states ? this._hass.states[cid] : null;
      const attrs = cState && cState.attributes ? cState.attributes : {};
      const isF = getTempUnit(this._hass) === '°F';
      const step = typeof attrs.target_temp_step === 'number' && !isNaN(attrs.target_temp_step)
        ? attrs.target_temp_step
        : (isF ? 1.0 : 0.5);
      const minTemp = typeof attrs.min_temp === 'number' && !isNaN(attrs.min_temp)
        ? attrs.min_temp
        : (isF ? 41.0 : 5.0);
      const maxTemp = typeof attrs.max_temp === 'number' && !isNaN(attrs.max_temp)
        ? attrs.max_temp
        : (isF ? 95.0 : 35.0);
      const cur = typeof attrs.temperature === 'number' && !isNaN(attrs.temperature)
        ? attrs.temperature
        : fallbackCur;
      const decimals = (step.toString().split('.')[1] || '').length;
      const next = parseFloat((Math.round((cur + direction * step) / step) * step).toFixed(decimals));
      this._setZoneTemp(cid, Math.min(maxTemp, Math.max(minTemp, next)));
    };

    container.querySelectorAll('.btn-temp-down').forEach(btn => {
      btn.addEventListener('click', () => {
        const cid = btn.getAttribute('data-zone');
        const parsed = parseFloat(btn.getAttribute('data-target'));
        const cur = Number.isFinite(parsed) ? parsed : celsiusToDisplay(20.0, this._hass);
        stepZoneTemp(cid, -1, cur);
      });
    });

    container.querySelectorAll('.btn-temp-up').forEach(btn => {
      btn.addEventListener('click', () => {
        const cid = btn.getAttribute('data-zone');
        const parsed = parseFloat(btn.getAttribute('data-target'));
        const cur = Number.isFinite(parsed) ? parsed : celsiusToDisplay(20.0, this._hass);
        stepZoneTemp(cid, 1, cur);
      });
    });

    container.querySelectorAll('[data-action="toggle-power"]').forEach(btn => {
      btn.addEventListener('click', () => {
        const cid = btn.getAttribute('data-zone');
        const z = zones.find(item => item.climate === cid);
        if (z && this._hass) {
          const nextMode = z.hvac_mode === 'off' ? (isCoolMode ? 'cool' : 'heat') : 'off';
          this._hass.callService('climate', 'set_hvac_mode', { entity_id: cid, hvac_mode: nextMode });
        }
      });
    });
  }

  _setZoneTemp(entityId, temp) {
    if (!this._hass) return;
    this._hass.callService('climate', 'set_temperature', {
      entity_id: entityId,
      temperature: temp
    });
  }

  _showSaveToast(message, isError = false) {
    const toast = this.shadowRoot?.querySelector('#sched-toast');
    if (!toast) return;
    toast.textContent = message;
    toast.className = `sched-toast visible ${isError ? 'error' : 'success'}`;
    if (this._toastTimer) {
      clearTimeout(this._toastTimer);
    }
    this._toastTimer = setTimeout(() => {
      toast.classList.remove('visible');
      this._toastTimer = null;
    }, isError ? 5000 : 3000);
  }

  async _saveProfileToServer(profileId, profObj) {
    if (!this._hass) return;
    try {
      await this._hass.callService('multizone_thermostat', 'save_schedule_profile', {
        profile_id: profileId,
        name: profObj.name || profileId,
        baseline_preset: profObj.baseline_preset || 'eco',
        days: profObj.days || {},
        profile: profObj
      });
      this._showSaveToast(this._t('sched_save_ok') || '✅ Schedule saved', false);
    } catch (err) {
      console.error('[Multizone Scheduler] save_schedule_profile failed:', err);
      this._localScheduleCache = null;
      this.renderMatrixRows();
      const baseErr = this._t('sched_save_err') || '❌ Failed to save schedule';
      const detail = err && err.message ? `: ${err.message}` : '';
      this._showSaveToast(`${baseErr}${detail}`, true);
    }
  }

}
/* ==================== SCHEDULER CARD TIMELINE & EDITOR ==================== */
Object.assign(MultizoneThermostatSchedulerCard.prototype, {
  renderEditor() {
    const container = this.shadowRoot.querySelector('#editor-container');
    if (!container) return;

    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const sched = this._getScheduleStatus();
    const activeProf = sched.active_profile || 'standard';
    const isBgEdit = this._editorProfileId !== activeProf;

    const profilesList = Object.keys(sched.profiles || { standard: {} });
    if (!profilesList.includes('standard')) profilesList.unshift('standard');
    if (!profilesList.includes('smart_working')) profilesList.push('smart_working');
    if (!profilesList.includes('holiday')) profilesList.push('holiday');

    const currentProfileData = sched.profiles?.[this._editorProfileId] || { baseline_preset: 'eco', days: {} };
    const currentBaseline = currentProfileData.baseline_preset || 'eco';

    const dayLabels = {
      mon: this._t('day_mon').substring(0, 3),
      tue: this._t('day_tue').substring(0, 3),
      wed: this._t('day_wed').substring(0, 3),
      thu: this._t('day_thu').substring(0, 3),
      fri: this._t('day_fri').substring(0, 3),
      sat: this._t('day_sat').substring(0, 3),
      sun: this._t('day_sun').substring(0, 3),
    };
    const dayMap = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
    const todayDay = dayMap[new Date().getDay()];

    container.innerHTML = `
      <div class="editor-box">
        <div class="editor-header-bar">
          <div class="profile-tabs">
            ${profilesList.map(pId => {
              const pObj = sched.profiles?.[pId];
              let pLabel = pObj?.name || pId.toUpperCase();
              let icon = "🟢";
              if (pId === 'smart_working') icon = "💼";
              else if (pId === 'holiday') icon = "🎉";
              const isActive = this._editorProfileId === pId;
              return `
                <button class="profile-tab ${isActive ? 'active' : ''}" data-profile="${escapeHtml(pId)}">
                  ${icon} ${escapeHtml(pLabel)}
                </button>
              `;
            }).join('')}
          </div>
          <div class="editor-controls">
            <div class="baseline-select-box">
              <span>${this._t('sched_baseline')}:</span>
              <select id="select-baseline">
                <option value="eco" ${currentBaseline === 'eco' ? 'selected' : ''}>🌿 ${escapeHtml(this._t('preset_eco'))}</option>
                <option value="sleep" ${currentBaseline === 'sleep' ? 'selected' : ''}>🌙 ${escapeHtml(this._t('preset_sleep'))}</option>
                <option value="away" ${currentBaseline === 'away' ? 'selected' : ''}>🚶 ${escapeHtml(this._t('preset_away'))}</option>
                <option value="comfort" ${currentBaseline === 'comfort' ? 'selected' : ''}>${isCoolMode ? '❄️' : '🔥'} ${escapeHtml(this._t('preset_comfort'))}</option>
              </select>
            </div>
            <button class="btn" id="btn-duplicate-profile">
              📋 ${this._t('sched_duplicate')}
            </button>
            <button class="btn btn-primary" id="btn-new-slot">
              ${this._t('sched_new_block')}
            </button>
          </div>
        </div>

        ${isBgEdit ? `
          <div class="bg-notice-banner">
            <span>✏️</span>
            <span>${this._t('sched_bg_edit_notice')}</span>
          </div>
        ` : ''}

        <div class="toolbar-bar">
          <div class="day-pills">
            ${['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'].map(d => {
              const isSel = this._selectedDay === d;
              const isToday = todayDay === d;
              return `
                <button class="day-pill ${isSel ? 'active' : ''} ${isToday ? 'today' : ''}" data-day="${d}">
                  ${dayLabels[d]}
                </button>
              `;
            }).join('')}
          </div>
          <div style="display:flex; gap:8px;">
            <button class="btn" id="btn-copy-weekdays" style="padding:4px 8px; font-size:0.75rem;">
              ⚡ ${this._t('sched_copy_weekdays')}
            </button>
            <button class="btn" id="btn-copy-weekend" style="padding:4px 8px; font-size:0.75rem;">
              ⚡ ${this._t('sched_copy_weekend')}
            </button>
          </div>
        </div>

        <div class="matrix-container" id="matrix-scroll-area">
          <div class="time-ruler">
            <div class="ruler-spacer"></div>
            <div class="ruler-track">
              ${Array.from({ length: 13 }).map((_, i) => {
                const h = String(i * 2).padStart(2, '0');
                const leftPct = (i * 100) / 12;
                const edgeCls = i === 0 ? 'ruler-start' : (i === 12 ? 'ruler-end' : '');
                return `<div class="ruler-hour ${edgeCls}" style="left: ${leftPct}%;">${h}:00</div>`;
              }).join('')}
            </div>
          </div>
          <div id="matrix-rows-container"></div>
        </div>
      </div>
    `;

    container.querySelectorAll('.profile-tab').forEach(tab => {
      tab.addEventListener('click', () => {
        this._editorProfileId = tab.getAttribute('data-profile');
        this.renderEditor();
      });
    });

    container.querySelector('#select-baseline')?.addEventListener('change', (e) => {
      this._updateBaselinePreset(e.target.value);
    });

    container.querySelector('#btn-duplicate-profile')?.addEventListener('click', () => {
      this.openDuplicateModal();
    });

    container.querySelector('#btn-new-slot')?.addEventListener('click', () => {
      this.openSlotModal({
        isEdit: false,
        preset: 'comfort',
        start: '07:00',
        end: '09:00',
        selectedDays: [this._selectedDay]
      });
    });

    container.querySelectorAll('.day-pill').forEach(pill => {
      pill.addEventListener('click', () => {
        this._selectedDay = pill.getAttribute('data-day');
        this.renderEditor();
      });
    });

    container.querySelector('#btn-copy-weekdays')?.addEventListener('click', () => {
      this._copyDayToRange(['mon', 'tue', 'wed', 'thu', 'fri']);
    });

    container.querySelector('#btn-copy-weekend')?.addEventListener('click', () => {
      this._copyDayToRange(['sat', 'sun']);
    });

    this.renderMatrixRows();
  },

  _updateBaselinePreset(newPreset) {
    const sched = JSON.parse(JSON.stringify(this._getScheduleStatus()));
    if (!sched.profiles[this._editorProfileId]) {
      sched.profiles[this._editorProfileId] = { name: this._editorProfileId, baseline_preset: 'eco', days: {} };
    }
    sched.profiles[this._editorProfileId].baseline_preset = newPreset;
    this._localScheduleCache = sched;
    this._saveProfileToServer(this._editorProfileId, sched.profiles[this._editorProfileId]);
    this.renderMatrixRows();
  },

  _copyDayToRange(targetDays) {
    const sched = JSON.parse(JSON.stringify(this._getScheduleStatus()));
    const prof = sched.profiles?.[this._editorProfileId];
    if (!prof) return;
    if (!prof.days) prof.days = {};

    const sourceDayBlocks = prof.days[this._selectedDay] || {};
    for (const d of targetDays) {
      if (d === this._selectedDay) continue;
      prof.days[d] = JSON.parse(JSON.stringify(sourceDayBlocks));
    }
    this._localScheduleCache = sched;
    this._saveProfileToServer(this._editorProfileId, prof);
    this.renderMatrixRows();
  },

  _computeBaselineGaps(blocks, baselinePreset) {
    const base = baselinePreset || 'eco';
    const sorted = (blocks || [])
      .map(b => {
        const s = this._toMinutes(b.start);
        const e = (b.end === '23:59' || b.end === '24:00') ? 1440 : this._toMinutes(b.end);
        return { s, e };
      })
      .filter(b => b.e > b.s)
      .sort((a, b) => a.s - b.s);

    const gaps = [];
    let cursor = 0;
    for (const seg of sorted) {
      if (seg.s > cursor) {
        gaps.push({
          startMin: cursor,
          endMin: seg.s,
          start: this._toTimeStr(cursor),
          end: seg.s >= 1440 ? '24:00' : this._toTimeStr(seg.s),
          preset: base,
        });
      }
      cursor = Math.max(cursor, seg.e);
    }
    if (cursor < 1440) {
      gaps.push({
        startMin: cursor,
        endMin: 1440,
        start: this._toTimeStr(cursor),
        end: '24:00',
        preset: base,
      });
    }
    return gaps;
  },

  _computeGeneralDayBlocks(zones, daySchedule) {
    if (!zones || zones.length === 0) return [];
    const points = new Set([0, 1440]);
    const zoneIntervals = zones.map(z => {
      const zBlocks = daySchedule[z.climate] || daySchedule[z.id] || [];
      return zBlocks.map(b => {
        const s = this._toMinutes(b.start);
        const e = (b.end === '23:59' || b.end === '24:00') ? 1440 : this._toMinutes(b.end);
        if (e > s) {
          points.add(s);
          points.add(e);
        }
        return { s, e, preset: b.preset || 'comfort' };
      }).filter(b => b.e > b.s);
    });

    const sortedPoints = Array.from(points).sort((a, b) => a - b);
    const priority = { comfort: 0, eco: 1, sleep: 2, away: 3 };
    const slices = [];

    for (let i = 0; i < sortedPoints.length - 1; i++) {
      const t1 = sortedPoints[i];
      const t2 = sortedPoints[i + 1];
      if (t2 <= t1) continue;
      const mid = (t1 + t2) / 2;
      const counts = {};
      let covered = 0;

      for (const intervals of zoneIntervals) {
        const hit = intervals.find(iv => iv.s <= mid && iv.e > mid);
        if (hit) {
          covered += 1;
          counts[hit.preset] = (counts[hit.preset] || 0) + 1;
        }
      }
      if (covered === 0) continue;

      const topPreset = Object.keys(counts).sort((a, b) => {
        if (counts[b] !== counts[a]) return counts[b] - counts[a];
        return (priority[a] ?? 99) - (priority[b] ?? 99);
      })[0];
      const mixed = counts[topPreset] < zones.length;
      slices.push({ startMin: t1, endMin: t2, preset: topPreset, mixed });
    }

    const merged = [];
    for (const sl of slices) {
      const prev = merged[merged.length - 1];
      if (prev && prev.endMin === sl.startMin && prev.preset === sl.preset && prev.mixed === sl.mixed) {
        prev.endMin = sl.endMin;
      } else {
        merged.push({ ...sl });
      }
    }

    return merged.map(m => ({
      start: this._toTimeStr(m.startMin),
      end: m.endMin >= 1440 ? '24:00' : this._toTimeStr(m.endMin),
      startMin: m.startMin,
      endMin: m.endMin,
      preset: m.preset,
      mixed: m.mixed,
    }));
  },

  renderMatrixRows() {
    const rowsContainer = this.shadowRoot.querySelector('#matrix-rows-container');
    if (!rowsContainer) return;

    const zones = this._getZones();
    const sched = this._getScheduleStatus();
    const prof = sched.profiles?.[this._editorProfileId] || {};
    const daySchedule = prof.days?.[this._selectedDay] || {};
    const currentBaseline = prof.baseline_preset || 'eco';
    const manualOverrides = sched.manual_overrides || {};

    const dayMap = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
    const isToday = dayMap[new Date().getDay()] === this._selectedDay;
    const now = new Date();
    const nowMinutes = now.getHours() * 60 + now.getMinutes();
    const nowPercent = (nowMinutes / 1440) * 100;

    const gridAndLine = `
      ${Array.from({ length: 12 }).map((_, i) => `
        <div class="grid-line" style="left: ${(i + 1) * (100 / 12)}%;"></div>
      `).join('')}
      ${isToday ? `<div class="current-time-line" style="left: ${nowPercent}%;"></div>` : ''}
    `;

    const renderBaselineGapsHtml = (blocks) => {
      const gaps = this._computeBaselineGaps(blocks, currentBaseline);
      return gaps.map(g => {
        const left = (g.startMin / 1440) * 100;
        const width = ((g.endMin - g.startMin) / 1440) * 100;
        if (width < 2) return '';
        const presetClass = 'block-' + escapeHtml(g.preset);
        const safePreset = escapeHtml(g.preset);
        const baseWord = escapeHtml(this._t('sched_base_tag'));
        return `
          <div class="time-block baseline-block ${presetClass}" style="left: ${left}%; width: ${width}%;"
               title="${safePreset.toUpperCase()} (${baseWord}): ${escapeHtml(g.start)} - ${escapeHtml(g.end)}">
            ${safePreset.substring(0, 3).toUpperCase()} (${baseWord})
          </div>
        `;
      }).join('');
    };

    const generalBlocks = this._computeGeneralDayBlocks(zones, daySchedule);
    const generalRowHtml = zones.length > 0 ? `
      <div class="matrix-row general-master-row" data-zone="__all__">
        <div class="room-label-box">
          <span class="room-title" title="${escapeHtml(this._t('sched_all_zones_row'))}">🏠 ${escapeHtml(this._t('sched_all_zones_row'))}</span>
        </div>
        <div class="timeline-track" data-zone="__all__">
          ${gridAndLine}
          ${renderBaselineGapsHtml(generalBlocks)}
          ${generalBlocks.map(b => {
            const left = (b.startMin / 1440) * 100;
            const width = Math.max(1.5, ((b.endMin - b.startMin) / 1440) * 100);
            const presetClass = 'block-' + escapeHtml(b.preset);
            const safePreset = escapeHtml(b.preset);
            const safeStart = escapeHtml(b.start);
            const safeEnd = escapeHtml(b.end);
            const prefix = b.mixed ? '⚡ ' : '';
            return `
              <div class="time-block ${presetClass}" style="left: ${left}%; width: ${width}%;"
                   data-zone="__all__" data-start="${safeStart}" data-end="${safeEnd}" data-preset="${safePreset}"
                   title="${safePreset.toUpperCase()}: ${safeStart} - ${safeEnd}${b.mixed ? ' (Mixed)' : ''}">
                ${prefix}${safePreset.substring(0, 3).toUpperCase()} ${safeStart}-${safeEnd}
              </div>
            `;
          }).join('')}
        </div>
      </div>
    ` : '';

    const zonesRowsHtml = zones.map(z => {
      const safeClimate = escapeHtml(z.climate);
      const safeName = escapeHtml(z.name);
      const blocks = daySchedule[z.climate] || daySchedule[z.id] || [];
      let overrideBlockHtml = '';
      if (isToday && manualOverrides[z.climate]) {
        const ov = manualOverrides[z.climate];
        const untilDt = ov.until ? new Date(ov.until) : null;
        if (untilDt && !isNaN(untilDt.getTime()) && untilDt > now && nowMinutes < 1440) {
          const sameDay = untilDt.getDate() === now.getDate()
            && untilDt.getMonth() === now.getMonth()
            && untilDt.getFullYear() === now.getFullYear();
          const untilMin = sameDay ? (untilDt.getHours() * 60 + untilDt.getMinutes()) : 1440;
          const ovEnd = Math.min(1440, Math.max(nowMinutes + 15, untilMin));
          const left = (nowMinutes / 1440) * 100;
          const width = Math.max(2.0, ((ovEnd - nowMinutes) / 1440) * 100);
          const ovVal = celsiusToDisplay(Number(ov.target_temp), this._hass);
          const ovStr = (!isNaN(ovVal) ? ovVal.toFixed(1) : '--') + getTempUnit(this._hass);
          overrideBlockHtml = `
            <div class="time-block manual-override-block" style="left: ${left}%; width: ${width}%;"
                 data-zone="${safeClimate}" data-override="1"
                 title="Override manuale attivo: ${ovStr}">
              ✋ ${ovStr}
            </div>
          `;
        }
      }

      return `
        <div class="matrix-row" data-zone="${safeClimate}">
          <div class="room-label-box">
            <span class="room-title" title="${safeName}">${safeName}</span>
            <button class="room-copy-btn btn-copy-room" data-zone="${safeClimate}" title="${escapeHtml(getTranslation(this._hass, 'sched_copy_room_title') || 'Copy/Paste room schedule')}">
              📋
            </button>
          </div>
          <div class="timeline-track" data-zone="${safeClimate}">
            ${gridAndLine}
            ${renderBaselineGapsHtml(blocks)}
            ${blocks.map((b, idx) => {
              const startMin = this._toMinutes(b.start);
              const endMin = (b.end === '23:59' || b.end === '24:00') ? 1440 : this._toMinutes(b.end);
              const left = (startMin / 1440) * 100;
              const width = Math.max(1.5, ((endMin - startMin) / 1440) * 100);
              const rawPreset = b.preset || 'comfort';
              const presetClass = 'block-' + escapeHtml(rawPreset);
              const safePreset = escapeHtml(rawPreset);
              const safeStart = escapeHtml(b.start);
              const safeEnd = escapeHtml(b.end);
              return `
                <div class="time-block ${presetClass}" style="left: ${left}%; width: ${width}%;"
                     data-zone="${safeClimate}" data-index="${idx}" title="${safePreset.toUpperCase()}: ${safeStart} - ${safeEnd}">
                  ${safePreset.substring(0, 3).toUpperCase()} ${safeStart}-${safeEnd}
                </div>
              `;
            }).join('')}
            ${overrideBlockHtml}
          </div>
        </div>
      `;
    }).join('');

    rowsContainer.innerHTML = generalRowHtml + zonesRowsHtml;

    rowsContainer.querySelectorAll('.btn-copy-room').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const cid = btn.getAttribute('data-zone');
        this._handleRoomCopyPaste(cid);
      });
    });

    rowsContainer.querySelectorAll('.timeline-track').forEach(track => {
      track.addEventListener('click', (e) => {
        if (e.target.closest('.time-block:not(.baseline-block)')) return;
        const cid = track.getAttribute('data-zone');
        const rect = track.getBoundingClientRect();
        const clickX = e.clientX - rect.left;
        const ratio = Math.max(0, Math.min(1, clickX / rect.width));
        const clickMin = Math.floor(ratio * 1440);
        const startMin = Math.floor(clickMin / 30) * 30;
        const endMin = Math.min(1440, startMin + 120);

        this.openSlotModal({
          isEdit: false,
          zoneId: cid === '__all__' ? undefined : cid,
          day: this._selectedDay,
          start: this._toTimeStr(startMin),
          end: this._toTimeStr(endMin),
          selectedDays: [this._selectedDay]
        });
      });
    });

    rowsContainer.querySelectorAll('.time-block:not(.baseline-block)').forEach(block => {
      block.addEventListener('click', (e) => {
        e.stopPropagation();
        const cid = block.getAttribute('data-zone');
        if (block.hasAttribute('data-override')) {
          if (this._hass && confirm(getTranslation(this._hass, 'sched_confirm_clear_override') || "Remove temporary manual override for this room?")) {
            this._hass.callService('multizone_thermostat', 'clear_zone_override', {
              entity_id: cid
            });
          }
          return;
        }
        if (cid === '__all__') {
          this.openSlotModal({
            isEdit: true,
            day: this._selectedDay,
            preset: block.getAttribute('data-preset') || 'comfort',
            start: block.getAttribute('data-start'),
            end: block.getAttribute('data-end'),
            selectedDays: [this._selectedDay]
          });
          return;
        }
        const idx = parseInt(block.getAttribute('data-index'), 10);
        const blocks = (sched.profiles?.[this._editorProfileId]?.days?.[this._selectedDay]?.[cid]) || [];
        const slot = blocks[idx];
        if (slot) {
          this.openSlotModal({
            isEdit: true,
            zoneId: cid,
            day: this._selectedDay,
            blockIndex: idx,
            preset: slot.preset || 'comfort',
            start: slot.start,
            end: slot.end,
            selectedDays: [this._selectedDay]
          });
        }
      });
    });
  },

  _handleRoomCopyPaste(zoneId) {
    const sched = this._getScheduleStatus();
    const prof = sched.profiles?.[this._editorProfileId];
    if (!prof) return;

    if (!this._copiedRoomSchedule) {
      const blocks = prof.days?.[this._selectedDay]?.[zoneId] || [];
      this._copiedRoomSchedule = {
        sourceZone: zoneId,
        blocks: JSON.parse(JSON.stringify(blocks))
      };
      alert(getTranslation(this._hass, 'sched_copied_alert') || "Room schedule copied! Click 📋 again on another room to paste.");
    } else {
      const updatedSched = JSON.parse(JSON.stringify(sched));
      if (!updatedSched.profiles) updatedSched.profiles = {};
      if (!updatedSched.profiles[this._editorProfileId]) {
        updatedSched.profiles[this._editorProfileId] = { name: this._editorProfileId, baseline_preset: 'eco', days: {} };
      }
      const updatedProf = updatedSched.profiles[this._editorProfileId];
      if (!updatedProf.days) updatedProf.days = {};
      if (!updatedProf.days[this._selectedDay]) updatedProf.days[this._selectedDay] = {};
      updatedProf.days[this._selectedDay][zoneId] = JSON.parse(JSON.stringify(this._copiedRoomSchedule.blocks));

      this._localScheduleCache = updatedSched;
      this._saveProfileToServer(this._editorProfileId, updatedProf);
      this.renderMatrixRows();
      this._copiedRoomSchedule = null;
    }
  },

  _toMinutes(timeStr) {
    if (!timeStr) return 0;
    const parts = timeStr.split(':').map(Number);
    return (parts[0] || 0) * 60 + (parts[1] || 0);
  },

  _toTimeStr(min) {
    const h = String(Math.floor(min / 60)).padStart(2, '0');
    const m = String(min % 60).padStart(2, '0');
    return h + ":" + m;
  },

  _applySlotToZone(prof, day, zoneId, startStr, endStr, preset) {
    if (!prof.days) prof.days = {};
    if (!prof.days[day]) prof.days[day] = {};
    if (!prof.days[day][zoneId]) prof.days[day][zoneId] = [];

    const startMin = this._toMinutes(startStr);
    let endMin = this._toMinutes(endStr);
    if (endStr === "23:59" || endStr === "24:00") endMin = 1440;
    if (startMin >= endMin) return;

    const existing = prof.days[day][zoneId];
    const newBlocks = [];

    for (const b of existing) {
      const bStart = this._toMinutes(b.start);
      let bEnd = this._toMinutes(b.end);
      if (b.end === "23:59" || b.end === "24:00") bEnd = 1440;
      const bPreset = b.preset || 'comfort';

      // No overlap
      if (bEnd <= startMin || bStart >= endMin) {
        newBlocks.push({ startMin: bStart, endMin: bEnd, preset: bPreset });
        continue;
      }
      // Overlap left remainder
      if (bStart < startMin) {
        newBlocks.push({ startMin: bStart, endMin: startMin, preset: bPreset });
      }
      // Overlap right remainder
      if (bEnd > endMin) {
        newBlocks.push({ startMin: endMin, endMin: bEnd, preset: bPreset });
      }
    }

    if (preset && preset !== 'none') {
      newBlocks.push({ startMin, endMin, preset });
    }

    newBlocks.sort((a, b) => a.startMin - b.startMin);

    const merged = [];
    for (const blk of newBlocks) {
      if (blk.startMin >= blk.endMin) continue;
      if (merged.length > 0) {
        const last = merged[merged.length - 1];
        if (last.endMin === blk.startMin && last.preset === blk.preset) {
          last.endMin = blk.endMin;
          continue;
        }
      }
      merged.push({ ...blk });
    }

    prof.days[day][zoneId] = merged.map(b => ({
      start: this._toTimeStr(b.startMin),
      end: b.endMin >= 1440 ? "24:00" : this._toTimeStr(b.endMin),
      preset: b.preset
    }));
  },

  _addSlot(zoneId, day, start, end, preset) {
    const sched = JSON.parse(JSON.stringify(this._getScheduleStatus()));
    if (!sched.profiles[this._editorProfileId]) {
      sched.profiles[this._editorProfileId] = {
        name: this._editorProfileId.toUpperCase(),
        baseline_preset: 'eco',
        days: {}
      };
    }
    const prof = sched.profiles[this._editorProfileId];
    this._applySlotToZone(prof, day, zoneId, start, end, preset);

    this._localScheduleCache = sched;
    this._saveProfileToServer(this._editorProfileId, prof);
    this.renderMatrixRows();
  },

  _deleteSlot(zoneId, day, blockIndex) {
    const sched = JSON.parse(JSON.stringify(this._getScheduleStatus()));
    const prof = sched.profiles?.[this._editorProfileId];
    if (prof && prof.days?.[day]?.[zoneId]) {
      prof.days[day][zoneId].splice(blockIndex, 1);
      this._localScheduleCache = sched;
      this._saveProfileToServer(this._editorProfileId, prof);
      this.renderMatrixRows();
    }
  },

  updateCurrentTimeIndicator() {
    const dayMap = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'];
    if (dayMap[new Date().getDay()] !== this._selectedDay) return;

    const now = new Date();
    const nowMinutes = now.getHours() * 60 + now.getMinutes();
    const nowPercent = (nowMinutes / 1440) * 100;
    this.shadowRoot.querySelectorAll('.current-time-line').forEach(el => {
      el.style.left = nowPercent + '%';
    });
  },

  renderPresetMatrixTable() {
    const container = this.shadowRoot.querySelector('#preset-matrix-container');
    if (!container) return;

    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const zones = this._getZones();
    if (zones.length === 0) {
      container.innerHTML = '';
      return;
    }

    container.innerHTML = `
      <div class="preset-summary-card">
        <div class="preset-summary-header">
          <div style="display:flex; align-items:center; gap:8px;">
            <span style="font-size:1.15rem;">🌡️</span>
            <div>
              <div style="font-weight:600; font-size:0.925rem;">Temperature Preset Standard</div>
              <div style="font-size:0.75rem; opacity:0.65;">Valori di riferimento sincronizzati dai Preset Standard dell'impianto (${isCoolMode ? 'Raffrescamento ❄️' : 'Riscaldamento 🔥'})</div>
            </div>
          </div>
        </div>
        <div class="preset-summary-grid">
          ${zones.map(z => {
            const safeClimate = escapeHtml(z.climate);
            const safeName = escapeHtml(z.name);
            const unit = getTempUnit(this._hass);
            const cVal = this._resolvePresetTemp(z.climate, 'comfort');
            const eVal = this._resolvePresetTemp(z.climate, 'eco');
            const sVal = this._resolvePresetTemp(z.climate, 'sleep');
            const aVal = this._resolvePresetTemp(z.climate, 'away');
            return `
              <div class="preset-summary-zone-card">
                <div class="preset-zone-name">${safeName}</div>
                <div class="preset-badges-row">
                  <span class="preset-badge badge-comfort ${isCoolMode ? 'cool' : ''}" style="${isCoolMode ? 'background:rgba(56,189,248,0.15); color:#38bdf8; border:1px solid rgba(56,189,248,0.3);' : ''} cursor:pointer;" data-zone="${safeClimate}" data-preset="comfort" data-temp="${cVal}" title="${escapeHtml(this._t('preset_comfort'))}">${isCoolMode ? '❄️' : '🔥'} ${cVal.toFixed(1)}${unit}</span>
                  <span class="preset-badge badge-eco" style="cursor:pointer;" data-zone="${safeClimate}" data-preset="eco" data-temp="${eVal}" title="${escapeHtml(this._t('preset_eco'))}">🌿 ${eVal.toFixed(1)}${unit}</span>
                  <span class="preset-badge badge-sleep" style="cursor:pointer;" data-zone="${safeClimate}" data-preset="sleep" data-temp="${sVal}" title="${escapeHtml(this._t('preset_sleep'))}">🌙 ${sVal.toFixed(1)}${unit}</span>
                  <span class="preset-badge badge-away" style="cursor:pointer;" data-zone="${safeClimate}" data-preset="away" data-temp="${aVal}" title="${escapeHtml(this._t('preset_away'))}">🚶 ${aVal.toFixed(1)}${unit}</span>
                </div>
              </div>
            `;
          }).join('')}
        </div>
      </div>
    `;

    container.querySelectorAll('.preset-badge').forEach(badge => {
      badge.addEventListener('click', (e) => {
        e.stopPropagation();
        const zoneId = badge.getAttribute('data-zone');
        const preset = badge.getAttribute('data-preset');
        const temp = parseFloat(badge.getAttribute('data-temp'));
        const zone = zones.find(z => z.climate === zoneId);
        this.openPresetModal(zone || { climate: zoneId, name: zoneId }, preset, temp);
      });
    });
  }
});
/* ==================== SCHEDULER CARD MODALS & REGISTRATION ==================== */
Object.assign(MultizoneThermostatSchedulerCard.prototype, {
  openPresetModal(zone, preset, currentTemp) {
    this._activeModal = 'preset';
    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const isF = isFahrenheit(this._hass);
    const unit = getTempUnit(this._hass);
    const zoneState = this._hass && this._hass.states ? this._hass.states[zone.climate] : null;
    const rawStep = zoneState?.attributes?.target_temp_step;
    const zoneStep = (typeof rawStep === 'number' && !isNaN(rawStep) && rawStep > 0)
      ? rawStep
      : (isF ? 1 : 0.5);
    const safeTemp = (typeof currentTemp === 'number' && !isNaN(currentTemp))
      ? currentTemp
      : celsiusToDisplay(isCoolMode ? 24.5 : 20.0, this._hass);
    const modalContainer = this.shadowRoot.querySelector('#modal-container');
    if (!modalContainer) return;

    const presetLabels = {
      comfort: { label: this._t('preset_comfort'), icon: isCoolMode ? '❄️' : '🔥', color: isCoolMode ? '#38bdf8' : '#f87171' },
      eco: { label: this._t('preset_eco'), icon: '🌿', color: '#4ade80' },
      sleep: { label: this._t('preset_sleep'), icon: '🌙', color: '#60a5fa' },
      away: { label: this._t('preset_away'), icon: '🚶', color: '#cbd5e1' }
    };
    const pInfo = presetLabels[preset] || { label: preset, icon: '🌡️', color: '#38bdf8' };

    modalContainer.innerHTML = `
      <div class="modal-overlay" id="modal-backdrop">
        <div class="modal-box" style="max-width: 400px;">
          <div class="modal-title">
            <div style="display:flex; align-items:center; gap:8px;">
              <span>${pInfo.icon}</span>
              <span>Preset ${escapeHtml(pInfo.label)} - ${escapeHtml(zone.name)}</span>
            </div>
            <button class="modal-close-btn" id="btn-close-modal">&times;</button>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(getTranslation(this._hass, 'sched_plant_mode') || 'Plant Mode:')}</label>
            <div style="font-weight:600; color: ${isCoolMode ? '#38bdf8' : '#fb923c'}; margin-bottom: 8px;">
              ${isCoolMode ? escapeHtml(getTranslation(this._hass, 'sched_cool_mode_label') || '❄️ Cooling (Cool)') : escapeHtml(getTranslation(this._hass, 'sched_heat_mode_label') || '🔥 Heating (Heat)')}
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">${escapeHtml(getTranslation(this._hass, 'target_temp') || 'Target Temperature')} (${unit}):</label>
            <input type="number" id="input-preset-temp" class="text-input" step="${zoneStep}" min="${isF ? '41' : '5'}" max="${isF ? '95' : '35'}" value="${safeTemp.toFixed(1)}" style="font-size:1.2rem; font-weight:700; text-align:center; padding:8px;">
          </div>
          <div class="modal-actions">
            <button class="btn" id="btn-cancel-modal">${escapeHtml(getTranslation(this._hass, 'btn_cancel') || 'Cancel')}</button>
            <button class="btn btn-primary" id="btn-save-preset">${escapeHtml(getTranslation(this._hass, 'btn_save') || 'Save')}</button>
          </div>
        </div>
      </div>
    `;

    modalContainer.querySelector('#btn-close-modal')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#btn-cancel-modal')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#modal-backdrop')?.addEventListener('click', (e) => {
      if (e.target.id === 'modal-backdrop') this.closeModal();
    });

    modalContainer.querySelector('#btn-save-preset')?.addEventListener('click', () => {
      const input = modalContainer.querySelector('#input-preset-temp');
      const val = parseFloat(input?.value);
      if (!isNaN(val) && this._hass) {
        this._hass.callService('multizone_thermostat', 'set_preset_temperature', {
          entity_id: zone.climate,
          preset: preset,
          temperature: val,
          hvac_mode: isCoolMode ? 'cool' : 'heat'
        });
      }
      this.closeModal();
      if (this._presetRefreshTimer) clearTimeout(this._presetRefreshTimer);
      this._presetRefreshTimer = setTimeout(() => {
        this._presetRefreshTimer = null;
        this.renderPresetMatrixTable();
      }, 300);
    });
  },

  closeModal() {
    this._activeModal = null;
    this._modalData = {};
    const modalBox = this.shadowRoot.querySelector('#modal-container');
    if (modalBox) modalBox.innerHTML = '';
  },

  openSlotModal(data) {
    this._activeModal = 'slot';
    this._modalData = data || {};
    const modalContainer = this.shadowRoot.querySelector('#modal-container');
    if (!modalContainer) return;

    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const zones = this._getZones();
    const sched = this._getScheduleStatus();
    const prof = sched.profiles?.[this._editorProfileId] || {};
    const currentBaseline = prof.baseline_preset || 'eco';
    const daySchedule = prof.days?.[data.day || this._selectedDay] || {};

    const days = [
      { id: 'mon', label: this._t('day_mon_short') },
      { id: 'tue', label: this._t('day_tue_short') },
      { id: 'wed', label: this._t('day_wed_short') },
      { id: 'thu', label: this._t('day_thu_short') },
      { id: 'fri', label: this._t('day_fri_short') },
      { id: 'sat', label: this._t('day_sat_short') },
      { id: 'sun', label: this._t('day_sun_short') }
    ];

    const isEdit = !!data.isEdit;
    let curStart = data.start || '07:00';
    let curEnd = data.end || '09:00';
    if (curEnd === '24:00') curEnd = '23:59';
    const selDays = data.selectedDays || [this._selectedDay];

    // Determine initial General Preset and per-zone initial choices
    let initialGeneralPreset = data.preset || 'comfort';
    const initialZoneChoices = {}; // climateId -> 'inherit' | 'comfort' | 'eco' | 'sleep' | 'away' | 'none'

    if (isEdit) {
      const slotStart = data.start;
      const slotEnd = data.end;
      const presetCounts = { comfort: 0, eco: 0, sleep: 0, away: 0 };
      const zoneMatchPreset = {};

      for (const z of zones) {
        const zBlocks = daySchedule[z.climate] || daySchedule[z.id] || [];
        const match = zBlocks.find(b => b.start === slotStart && b.end === slotEnd)
                   || zBlocks.find(b => {
                       const bS = this._toMinutes(b.start);
                       let bE = this._toMinutes(b.end);
                       if (b.end === '23:59' || b.end === '24:00') bE = 1440;
                       const sS = this._toMinutes(slotStart);
                       let sE = this._toMinutes(slotEnd);
                       if (slotEnd === '23:59' || slotEnd === '24:00') sE = 1440;
                       return Math.max(bS, sS) < Math.min(bE, sE);
                     });
        if (match) {
          const p = match.preset || 'comfort';
          zoneMatchPreset[z.climate] = p;
          presetCounts[p] = (presetCounts[p] || 0) + 1;
        } else {
          zoneMatchPreset[z.climate] = 'none';
        }
      }

      let maxC = 0;
      for (const [p, c] of Object.entries(presetCounts)) {
        if (c > maxC) {
          maxC = c;
          initialGeneralPreset = p;
        }
      }

      for (const z of zones) {
        const matchedP = zoneMatchPreset[z.climate];
        if (matchedP === initialGeneralPreset) {
          initialZoneChoices[z.climate] = 'inherit';
        } else if (matchedP && matchedP !== 'none') {
          initialZoneChoices[z.climate] = matchedP;
        } else {
          initialZoneChoices[z.climate] = 'none';
        }
      }
    } else {
      initialGeneralPreset = data.preset || 'comfort';
      for (const z of zones) {
        initialZoneChoices[z.climate] = 'inherit';
      }
    }

    let currentGeneralPreset = initialGeneralPreset;

    const parseTimeInput = (val) => {
      if (!val) return 0;
      if (val === '23:59' || val === '24:00') return 1440;
      const p = val.split(':').map(Number);
      return (p[0] || 0) * 60 + (p[1] || 0);
    };

    const formatTimeInput = (min) => {
      if (min >= 1440) return '23:59';
      const h = String(Math.floor(min / 60)).padStart(2, '0');
      const m = String(min % 60).padStart(2, '0');
      return `${h}:${m}`;
    };

    const formatDurationText = (min) => {
      if (min <= 0) return '0m';
      const h = Math.floor(min / 60);
      const m = min % 60;
      if (h === 0) return `${m}m`;
      if (m === 0) return `${h}h`;
      return `${h}h ${String(m).padStart(2, '0')}m`;
    };

    let startMin = parseTimeInput(curStart);
    let endMin = parseTimeInput(curEnd);
    if (endMin <= startMin) endMin = Math.min(1440, startMin + 120);
    let durationMin = endMin - startMin;

    modalContainer.innerHTML = `
      <div class="modal-overlay" id="slot-modal-backdrop">
        <div class="modal-box slot-modal-wide">
          <div class="modal-title">
            <div style="display:flex; align-items:center; gap:8px;">
              <span>${isEdit ? '✏️ ' + escapeHtml(this._t('sched_edit_slot')) : '➕ ' + escapeHtml(this._t('sched_new_slot'))}</span>
            </div>
            <button class="modal-close-btn" id="modal-close-x">✕</button>
          </div>

          <!-- 1. Start Time + Synchronized Duration & End -->
          <div class="form-section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <label class="form-label">⏰ ${escapeHtml(this._t('sched_time_duration'))}</label>
              <div id="slot-duration-badge" class="duration-badge">⏱️ ${escapeHtml(this._t('sched_duration'))} <strong>${formatDurationText(durationMin)}</strong></div>
            </div>
            <div style="display:flex; gap:12px; align-items:flex-end;">
              <div class="form-group" style="flex:1; margin-bottom:0;">
                <span class="sub-label">${escapeHtml(this._t('sched_start_time'))}</span>
                <input type="time" id="slot-start-time" class="time-input" step="900" value="${curStart}">
              </div>
              <div class="form-group" style="flex:1; margin-bottom:0;">
                <span class="sub-label">${escapeHtml(this._t('sched_end_time'))}</span>
                <input type="time" id="slot-end-time" class="time-input" step="900" value="${curEnd}">
              </div>
            </div>
            <div class="quick-duration-bar">
              <span class="sub-label" style="align-self:center; margin-bottom:0; margin-right:4px;">${escapeHtml(this._t('sched_quick_duration'))}</span>
              <button type="button" class="duration-pill ${durationMin === 30 ? 'active' : ''}" data-minutes="30">30m</button>
              <button type="button" class="duration-pill ${durationMin === 60 ? 'active' : ''}" data-minutes="60">1h</button>
              <button type="button" class="duration-pill ${durationMin === 90 ? 'active' : ''}" data-minutes="90">1.5h</button>
              <button type="button" class="duration-pill ${durationMin === 120 ? 'active' : ''}" data-minutes="120">2h</button>
              <button type="button" class="duration-pill ${durationMin === 180 ? 'active' : ''}" data-minutes="180">3h</button>
              <button type="button" class="duration-pill ${durationMin === 240 ? 'active' : ''}" data-minutes="240">4h</button>
              <button type="button" class="duration-pill ${durationMin === 360 ? 'active' : ''}" data-minutes="360">6h</button>
            </div>
          </div>

          <!-- 2. Days of Week -->
          <div class="form-section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <label class="form-label">📅 ${escapeHtml(this._t('sched_days_apply'))}</label>
              <div style="display:flex; gap:6px;">
                <button type="button" class="btn btn-xs" id="btn-quick-weekdays">${escapeHtml(this._t('sched_weekdays_short'))}</button>
                <button type="button" class="btn btn-xs" id="btn-quick-weekend">${escapeHtml(this._t('sched_weekend_short'))}</button>
                <button type="button" class="btn btn-xs" id="btn-quick-all">${escapeHtml(this._t('sched_all_days'))}</button>
              </div>
            </div>
            <div class="checkbox-group" id="slot-days-group">
              ${days.map(d => `
                <label class="checkbox-label ${selDays.includes(d.id) ? 'checked' : ''}">
                  <input type="checkbox" value="${d.id}" ${selDays.includes(d.id) ? 'checked' : ''}>
                  ${escapeHtml(d.label)}
                </label>
              `).join('')}
            </div>
          </div>

          <!-- 3. General Slot Preset -->
          <div class="form-section">
            <label class="form-label">🎯 ${escapeHtml(this._t('sched_general_preset_label'))}</label>
            <div class="sub-label" style="margin-bottom:8px;">${escapeHtml(this._t('sched_general_preset_desc'))}</div>
            <div class="general-preset-grid">
              <button type="button" class="general-preset-card preset-card-comfort ${initialGeneralPreset === 'comfort' ? 'active' : ''}" data-preset="comfort">
                <div class="preset-card-icon">${isCoolMode ? '❄️' : '🔥'}</div>
                <div class="preset-card-name">${escapeHtml(this._t('preset_comfort'))}</div>
              </button>
              <button type="button" class="general-preset-card preset-card-eco ${initialGeneralPreset === 'eco' ? 'active' : ''}" data-preset="eco">
                <div class="preset-card-icon">🌿</div>
                <div class="preset-card-name">${escapeHtml(this._t('preset_eco'))}</div>
              </button>
              <button type="button" class="general-preset-card preset-card-sleep ${initialGeneralPreset === 'sleep' ? 'active' : ''}" data-preset="sleep">
                <div class="preset-card-icon">🌙</div>
                <div class="preset-card-name">${escapeHtml(this._t('preset_sleep'))}</div>
              </button>
              <button type="button" class="general-preset-card preset-card-away ${initialGeneralPreset === 'away' ? 'active' : ''}" data-preset="away">
                <div class="preset-card-icon">🚶</div>
                <div class="preset-card-name">${escapeHtml(this._t('preset_away'))}</div>
              </button>
            </div>
          </div>

          <!-- 4. Per-Zone Exceptions -->
          <div class="form-section">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
              <label class="form-label">🏠 ${escapeHtml(this._t('sched_zone_exceptions_label'))}</label>
            </div>
            <div class="sub-label" style="margin-bottom:8px;">${escapeHtml(this._t('sched_zone_exceptions_desc'))}</div>
            <div class="zone-exceptions-container">
              ${zones.map(z => {
                const cTemp = this._resolvePresetTemp(z.climate, 'comfort');
                const eTemp = this._resolvePresetTemp(z.climate, 'eco');
                const sTemp = this._resolvePresetTemp(z.climate, 'sleep');
                const aTemp = this._resolvePresetTemp(z.climate, 'away');
                const baseTemp = this._resolvePresetTemp(z.climate, currentBaseline);
                const initialVal = initialZoneChoices[z.climate] || 'inherit';
                const safeClimate = escapeHtml(z.climate);
                const safeName = escapeHtml(z.name);

                return `
                  <div class="zone-exception-row" data-zone="${safeClimate}">
                    <div class="zone-exception-name" title="${safeName}">🏠 ${safeName}</div>
                    <div class="zone-exception-control">
                      <select class="zone-override-select" data-zone="${safeClimate}">
                        <option value="inherit" ${initialVal === 'inherit' ? 'selected' : ''}>🔗 ${escapeHtml(this._t('sched_follow_general'))}</option>
                        <option value="comfort" ${initialVal === 'comfort' ? 'selected' : ''}>${isCoolMode ? '❄️' : '🔥'} ${escapeHtml(this._t('preset_comfort'))} (${cTemp.toFixed(1)}${getTempUnit(this._hass)})</option>
                        <option value="eco" ${initialVal === 'eco' ? 'selected' : ''}>🌿 ${escapeHtml(this._t('preset_eco'))} (${eTemp.toFixed(1)}${getTempUnit(this._hass)})</option>
                        <option value="sleep" ${initialVal === 'sleep' ? 'selected' : ''}>🌙 ${escapeHtml(this._t('preset_sleep'))} (${sTemp.toFixed(1)}${getTempUnit(this._hass)})</option>
                        <option value="away" ${initialVal === 'away' ? 'selected' : ''}>🚶 ${escapeHtml(this._t('preset_away'))} (${aTemp.toFixed(1)}${getTempUnit(this._hass)})</option>
                        <option value="none" ${initialVal === 'none' ? 'selected' : ''}>${escapeHtml(getTranslation(this._hass, 'sched_no_change_baseline') || '⏸️ No change / Baseline')} (${baseTemp.toFixed(1)}${getTempUnit(this._hass)})</option>
                      </select>
                    </div>
                  </div>
                `;
              }).join('')}
            </div>
          </div>

          <!-- Modal Actions -->
          <div class="modal-actions">
            ${isEdit ? `
              <button type="button" class="btn btn-danger" id="btn-delete-slot">
                🗑️ ${getTranslation(this._hass, 'sched_delete') || 'Delete'}
              </button>
            ` : ''}
            <button type="button" class="btn" id="btn-cancel-modal">
              ${getTranslation(this._hass, 'btn_cancel') || 'Cancel'}
            </button>
            <button type="button" class="btn btn-primary" id="btn-save-slot">
              ${getTranslation(this._hass, 'sched_save_slot') || '💾 Save Slot'}
            </button>
          </div>
        </div>
      </div>
    `;

    // Dynamic inherit labels updater
    const updateZoneSelectLabels = (genPreset) => {
      const pInfo = {
        comfort: { label: this._t('preset_comfort'), icon: isCoolMode ? '❄️' : '🔥' },
        eco: { label: this._t('preset_eco'), icon: '🌿' },
        sleep: { label: this._t('preset_sleep'), icon: '🌙' },
        away: { label: this._t('preset_away'), icon: '🚶' }
      }[genPreset] || { label: this._t('preset_comfort'), icon: isCoolMode ? '❄️' : '🔥' };

      modalContainer.querySelectorAll('.zone-override-select').forEach(sel => {
        const zid = sel.getAttribute('data-zone');
        const temp = this._resolvePresetTemp(zid, genPreset);
        const inheritOpt = sel.querySelector('option[value="inherit"]');
        if (inheritOpt) {
          inheritOpt.textContent = `🔗 ${this._t('sched_follow_general')} (${pInfo.icon} ${pInfo.label} · ${temp.toFixed(1)}${getTempUnit(this._hass)})`;
        }
      });
    };

    updateZoneSelectLabels(currentGeneralPreset);

    // Event listeners
    modalContainer.querySelector('#modal-close-x')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#btn-cancel-modal')?.addEventListener('click', () => this.closeModal());

    const startInput = modalContainer.querySelector('#slot-start-time');
    const endInput = modalContainer.querySelector('#slot-end-time');
    const badge = modalContainer.querySelector('#slot-duration-badge');

    const updatePillActives = (curDur) => {
      modalContainer.querySelectorAll('.duration-pill').forEach(pill => {
        const m = parseInt(pill.getAttribute('data-minutes'), 10);
        if (m === curDur) pill.classList.add('active');
        else pill.classList.remove('active');
      });
    };

    startInput?.addEventListener('change', () => {
      startMin = parseTimeInput(startInput.value);
      endMin = Math.min(1440, startMin + durationMin);
      durationMin = Math.max(0, endMin - startMin);
      endInput.value = formatTimeInput(endMin);
      badge.innerHTML = `⏱️ ${escapeHtml(this._t('sched_duration'))} <strong>${formatDurationText(durationMin)}</strong>`;
      updatePillActives(durationMin);
    });

    endInput?.addEventListener('change', () => {
      endMin = parseTimeInput(endInput.value);
      if (endMin <= startMin) {
        startMin = Math.max(0, endMin - 15);
        startInput.value = formatTimeInput(startMin);
      }
      durationMin = endMin - startMin;
      badge.innerHTML = `⏱️ ${escapeHtml(this._t('sched_duration'))} <strong>${formatDurationText(durationMin)}</strong>`;
      updatePillActives(durationMin);
    });

    modalContainer.querySelectorAll('.duration-pill').forEach(pill => {
      pill.addEventListener('click', () => {
        durationMin = parseInt(pill.getAttribute('data-minutes'), 10);
        endMin = Math.min(1440, startMin + durationMin);
        durationMin = Math.max(0, endMin - startMin);
        endInput.value = formatTimeInput(endMin);
        badge.innerHTML = `⏱️ ${escapeHtml(this._t('sched_duration'))} <strong>${formatDurationText(durationMin)}</strong>`;
        updatePillActives(durationMin);
      });
    });

    modalContainer.querySelectorAll('.general-preset-card').forEach(card => {
      card.addEventListener('click', () => {
        currentGeneralPreset = card.getAttribute('data-preset');
        modalContainer.querySelectorAll('.general-preset-card').forEach(c => c.classList.remove('active'));
        card.classList.add('active');
        updateZoneSelectLabels(currentGeneralPreset);
      });
    });

    modalContainer.querySelector('#btn-quick-weekdays')?.addEventListener('click', () => {
      modalContainer.querySelectorAll('#slot-days-group input').forEach(cb => {
        cb.checked = ['mon', 'tue', 'wed', 'thu', 'fri'].includes(cb.value);
      });
    });

    modalContainer.querySelector('#btn-quick-weekend')?.addEventListener('click', () => {
      modalContainer.querySelectorAll('#slot-days-group input').forEach(cb => {
        cb.checked = ['sat', 'sun'].includes(cb.value);
      });
    });

    modalContainer.querySelector('#btn-quick-all')?.addEventListener('click', () => {
      modalContainer.querySelectorAll('#slot-days-group input').forEach(cb => {
        cb.checked = true;
      });
    });

    modalContainer.querySelector('#btn-delete-slot')?.addEventListener('click', () => {
      const schedObj = JSON.parse(JSON.stringify(this._getScheduleStatus()));
      const profObj = schedObj.profiles?.[this._editorProfileId];
      if (profObj) {
        const checkedDays = Array.from(modalContainer.querySelectorAll('#slot-days-group input:checked')).map(cb => cb.value);
        const daysToProcess = checkedDays.length > 0 ? checkedDays : [data.day || this._selectedDay];
        for (const d of daysToProcess) {
          for (const z of zones) {
            this._applySlotToZone(profObj, d, z.climate, curStart, (curEnd === '23:59' ? '24:00' : curEnd), 'none');
          }
        }
        this._localScheduleCache = schedObj;
        this._saveProfileToServer(this._editorProfileId, profObj);
        this.renderMatrixRows();
      }
      this.closeModal();
    });

    modalContainer.querySelector('#btn-save-slot')?.addEventListener('click', () => {
      const sVal = modalContainer.querySelector('#slot-start-time').value;
      const eVal = modalContainer.querySelector('#slot-end-time').value;
      const sMin = parseTimeInput(sVal);
      const eMin = parseTimeInput(eVal);

      if (sMin >= eMin) {
        alert(this._t('sched_err_start_before_end'));
        return;
      }

      const checkedDays = Array.from(modalContainer.querySelectorAll('#slot-days-group input:checked')).map(cb => cb.value);
      if (checkedDays.length === 0) {
        alert(this._t('sched_err_select_day'));
        return;
      }

      const schedObj = JSON.parse(JSON.stringify(this._getScheduleStatus()));
      if (!schedObj.profiles[this._editorProfileId]) {
        schedObj.profiles[this._editorProfileId] = {
          name: this._editorProfileId.toUpperCase(),
          baseline_preset: 'eco',
          days: {}
        };
      }
      const profObj = schedObj.profiles[this._editorProfileId];

      const effectiveEndStr = eMin >= 1440 ? '24:00' : eVal;

      for (const d of checkedDays) {
        for (const z of zones) {
          const sel = Array.from(modalContainer.querySelectorAll('.zone-override-select')).find(el => el.getAttribute('data-zone') === z.climate);
          const choice = sel ? sel.value : 'inherit';
          const zonePreset = choice === 'inherit' ? currentGeneralPreset : choice;
          this._applySlotToZone(profObj, d, z.climate, sVal, effectiveEndStr, zonePreset);
        }
      }

      this._localScheduleCache = schedObj;
      this._saveProfileToServer(this._editorProfileId, profObj);
      this.renderMatrixRows();
      this.closeModal();
    });
  },

  openActivateModal() {
    this._activeModal = 'activate';
    const modalContainer = this.shadowRoot.querySelector('#modal-container');
    if (!modalContainer) return;

    const sched = this._getScheduleStatus();
    const profilesList = Object.keys(sched.profiles || { standard: {} });
    const currentActive = sched.active_profile || 'standard';

    modalContainer.innerHTML = `
      <div class="modal-overlay">
        <div class="modal-box">
          <div class="modal-title">
            <span>📅 ${this._t('sched_activate_btn')}</span>
            <button class="modal-close-btn" id="modal-close-x">✕</button>
          </div>

          <div class="form-group">
            <label class="form-label">Seleziona Profilo da Attivare:</label>
            <select id="activate-profile-select">
              ${profilesList.map(pId => {
                const p = sched.profiles?.[pId];
                return `<option value="${escapeHtml(pId)}" ${currentActive === pId ? 'selected' : ''}>${escapeHtml(p?.name || pId.toUpperCase())}</option>`;
              }).join('')}
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">Durata Attivazione / Scadenza:</label>
            <div style="display:flex; flex-direction:column; gap:8px;">
              <label class="checkbox-label">
                <input type="radio" name="expiry-type" value="permanent" checked>
                Permanente (Nessuna scadenza)
              </label>
              <label class="checkbox-label">
                <input type="radio" name="expiry-type" value="temporary">
                Temporanea con scadenza
              </label>
            </div>
          </div>

          <div id="temporary-expiry-box" style="display:none; flex-direction:column; gap:10px; margin-top:8px;">
            <div style="display:flex; flex-wrap:wrap; gap:6px;">
              <button class="btn" id="btn-exp-24h" style="padding:4px 8px; font-size:0.8rem;">+24 ore</button>
              <button class="btn" id="btn-exp-today" style="padding:4px 8px; font-size:0.8rem;">Fine Oggi 23:59</button>
              <button class="btn" id="btn-exp-sunday" style="padding:4px 8px; font-size:0.8rem;">Fine Domenica 23:59</button>
              <button class="btn" id="btn-exp-3d" style="padding:4px 8px; font-size:0.8rem;">+3 giorni</button>
            </div>
            <input type="datetime-local" id="activate-expires-at">
            <div class="form-group" style="margin-top:6px;">
              <label class="form-label">Profilo di Ripristino (Fallback):</label>
              <select id="activate-fallback-select">
                ${profilesList.map(pId => {
                  return `<option value="${escapeHtml(pId)}" ${pId === 'standard' ? 'selected' : ''}>${escapeHtml(pId.toUpperCase())}</option>`;
                }).join('')}
              </select>
            </div>
          </div>

          <div class="modal-actions">
            <button class="btn" id="btn-cancel-modal">${escapeHtml(getTranslation(this._hass, 'btn_cancel') || 'Cancel')}</button>
            <button class="btn btn-primary" id="btn-confirm-activate">Attiva Profilo</button>
          </div>
        </div>
      </div>
    `;

    modalContainer.querySelector('#modal-close-x')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#btn-cancel-modal')?.addEventListener('click', () => this.closeModal());

    const expBox = modalContainer.querySelector('#temporary-expiry-box');
    modalContainer.querySelectorAll('input[name="expiry-type"]').forEach(r => {
      r.addEventListener('change', () => {
        expBox.style.display = r.value === 'temporary' ? 'flex' : 'none';
      });
    });

    const dtInput = modalContainer.querySelector('#activate-expires-at');
    const setDt = (d) => {
      const pad = (n) => String(n).padStart(2, '0');
      const s = d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes());
      dtInput.value = s;
    };

    modalContainer.querySelector('#btn-exp-24h')?.addEventListener('click', () => {
      setDt(new Date(Date.now() + 24 * 3600 * 1000));
    });
    modalContainer.querySelector('#btn-exp-today')?.addEventListener('click', () => {
      const d = new Date();
      d.setHours(23, 59, 0, 0);
      setDt(d);
    });
    modalContainer.querySelector('#btn-exp-sunday')?.addEventListener('click', () => {
      const d = new Date();
      const day = d.getDay();
      const diff = (7 - day) % 7;
      d.setDate(d.getDate() + (diff === 0 ? 7 : diff));
      d.setHours(23, 59, 0, 0);
      setDt(d);
    });
    modalContainer.querySelector('#btn-exp-3d')?.addEventListener('click', () => {
      setDt(new Date(Date.now() + 72 * 3600 * 1000));
    });

    modalContainer.querySelector('#btn-confirm-activate')?.addEventListener('click', () => {
      const profId = modalContainer.querySelector('#activate-profile-select').value;
      const isTemp = modalContainer.querySelector('input[name="expiry-type"]:checked').value === 'temporary';
      let expIso = '';
      let fbProf = 'standard';
      if (isTemp) {
        const parsedExp = dtInput.value ? new Date(dtInput.value) : null;
        if (!parsedExp || isNaN(parsedExp.getTime())) {
          alert(getTranslation(this._hass, 'sched_err_invalid_expiry') || "Seleziona una data/ora di scadenza valida!");
          return;
        }
        expIso = parsedExp.toISOString();
        fbProf = modalContainer.querySelector('#activate-fallback-select').value || 'standard';
      }

      if (this._hass) {
        this._hass.callService('multizone_thermostat', 'activate_schedule_profile', {
          profile_id: profId,
          expires_at: expIso,
          fallback_profile: fbProf
        });
      }
      this.closeModal();
    });
  },

  openSmartReturnModal() {
    this._activeModal = 'smart_return';
    const modalContainer = this.shadowRoot.querySelector('#modal-container');
    if (!modalContainer) return;

    const isCoolMode = (typeof getMasterHVACMode === 'function' && getMasterHVACMode(this._hass) === 'cool');
    const zones = this._getZones();
    const now = new Date();
    const defArr = new Date(now.getTime() + 2 * 3600 * 1000);
    const defArrStr = String(defArr.getHours()).padStart(2, '0') + ':' + String(defArr.getMinutes()).padStart(2, '0');

    modalContainer.innerHTML = `
      <div class="modal-overlay">
        <div class="modal-box" style="max-width: 580px;">
          <div class="modal-title">
            <span>🚗 ${this._t('sched_smart_return_btn')}</span>
            <button class="modal-close-btn" id="modal-close-x">✕</button>
          </div>

          <div style="display:flex; gap:12px;">
            <div class="form-group" style="flex:1;">
              <label class="form-label">${getTranslation(this._hass, 'sched_arrival_label') || 'Expected Arrival Time:'}</label>
              <input type="time" id="sr-arrival-time" value="${defArrStr}">
            </div>
            <div class="form-group" style="flex:1;">
              <label class="form-label">${getTranslation(this._hass, 'preset') || 'Preset'}:</label>
              <select id="sr-preset-select">
                <option value="comfort" selected>${isCoolMode ? '❄️' : '🔥'} Comfort</option>
                <option value="eco">🌿 Eco</option>
              </select>
            </div>
          </div>

          <div style="display:flex; gap:6px; margin-bottom:12px;">
            <button class="btn" id="btn-sr-add-1h" style="padding:4px 8px; font-size:0.8rem;">+1h</button>
            <button class="btn" id="btn-sr-add-2h" style="padding:4px 8px; font-size:0.8rem;">+2h</button>
            <button class="btn" id="btn-sr-add-3h" style="padding:4px 8px; font-size:0.8rem;">+3h</button>
          </div>

          <div class="form-group">
            <label class="form-label">${getTranslation(this._hass, 'sched_smart_return') || 'Smart Return'}:</label>
            <div class="radar-list" id="sr-radar-preview"></div>
          </div>

          <div class="modal-actions">
            <button class="btn" id="btn-cancel-modal">${getTranslation(this._hass, 'btn_cancel') || 'Cancel'}</button>
            <button class="btn btn-amber" id="btn-confirm-sr">${isCoolMode ? '❄️' : '🔥'} ${getTranslation(this._hass, 'sched_plan_return') || 'Plan Return'}</button>
          </div>
        </div>
      </div>
    `;

    modalContainer.querySelector('#modal-close-x')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#btn-cancel-modal')?.addEventListener('click', () => this.closeModal());

    const timeInput = modalContainer.querySelector('#sr-arrival-time');
    const presetSelect = modalContainer.querySelector('#sr-preset-select');
    const previewList = modalContainer.querySelector('#sr-radar-preview');

    const updateRadar = () => {
      const arrVal = timeInput.value;
      const chosenPreset = presetSelect.value;
      if (!arrVal) return;

      const [ah, am] = arrVal.split(':').map(Number);
      const arrDate = new Date();
      arrDate.setHours(ah, am, 0, 0);
      if (arrDate.getTime() < Date.now()) {
        arrDate.setDate(arrDate.getDate() + 1);
      }

      const unit = getTempUnit(this._hass);
      const plan = zones.map(z => {
        const targetTemp = this._resolvePresetTemp(z.climate, chosenPreset);
        const curTemp = z.current_temp;
        const delta = isCoolMode ? Math.max(0, curTemp - targetTemp) : Math.max(0, targetTemp - curTemp);
        const rawRate = (isCoolMode && typeof z.cooling_rate === 'number' && z.cooling_rate > 0.05)
          ? z.cooling_rate
          : (z.heating_rate > 0.05 ? z.heating_rate : 1.0);
        const rate = unit === '°F' ? rawRate * 1.8 : rawRate;
        const reqMin = Math.min(360, Math.round((delta / rate) * 60));
        const ignDate = new Date(arrDate.getTime() - reqMin * 60000);
        const now = new Date();
        const ignStr = ignDate <= now
          ? ' Subito (Immediata)'
          : String(ignDate.getHours()).padStart(2, '0') + ':' + String(ignDate.getMinutes()).padStart(2, '0');
        return {
          zone: z,
          targetTemp,
          curTemp,
          delta,
          rate,
          reqMin,
          ignDate,
          ignStr
        };
      });

      plan.sort((a, b) => b.reqMin - a.reqMin);

      previewList.innerHTML = plan.map(item => {
        const isReady = item.reqMin <= 0;
        const unit = getTempUnit(this._hass);
        return `
          <div class="radar-item">
            <div class="radar-item-left">
              <strong>${escapeHtml(item.zone.name)}</strong>
              <span style="font-size:0.8rem; opacity:0.8;">
                Attuale: ${item.curTemp.toFixed(1)}${unit} ➔ Target: ${item.targetTemp.toFixed(1)}${unit} (Δ ${item.delta.toFixed(1)}${unit}, ${item.rate.toFixed(1)}${unit}/h)
              </span>
            </div>
            <div class="radar-item-right">
              ${isReady ? `
                <span class="badge badge-green" style="font-size:0.75rem;">✅ In temperatura</span>
              ` : `
                <span class="badge badge-orange" style="font-size:0.75rem;">⏱️ ${item.reqMin} min</span>
                <span style="font-size:0.75rem; font-weight:700; color:#fcd34d;">Accensione: ${escapeHtml(item.ignStr.trim())}</span>
              `}
            </div>
          </div>
        `;
      }).join('');
    };

    timeInput.addEventListener('input', updateRadar);
    presetSelect.addEventListener('change', updateRadar);

    modalContainer.querySelector('#btn-sr-add-1h')?.addEventListener('click', () => {
      const d = new Date(Date.now() + 1 * 3600 * 1000);
      timeInput.value = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
      updateRadar();
    });
    modalContainer.querySelector('#btn-sr-add-2h')?.addEventListener('click', () => {
      const d = new Date(Date.now() + 2 * 3600 * 1000);
      timeInput.value = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
      updateRadar();
    });
    modalContainer.querySelector('#btn-sr-add-3h')?.addEventListener('click', () => {
      const d = new Date(Date.now() + 3 * 3600 * 1000);
      timeInput.value = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
      updateRadar();
    });

    updateRadar();

    modalContainer.querySelector('#btn-confirm-sr')?.addEventListener('click', () => {
      const arrival = timeInput.value;
      const preset = presetSelect.value;
      if (this._hass && arrival) {
        this._hass.callService('multizone_thermostat', 'set_smart_return', {
          arrival_time: arrival,
          preset: preset
        });
      }
      this.closeModal();
    });
  },

  openDuplicateModal() {
    this._activeModal = 'duplicate';
    const modalContainer = this.shadowRoot.querySelector('#modal-container');
    if (!modalContainer) return;

    modalContainer.innerHTML = `
      <div class="modal-overlay">
        <div class="modal-box">
          <div class="modal-title">
            <span>📋 ${this._t('sched_duplicate')}</span>
            <button class="modal-close-btn" id="modal-close-x">✕</button>
          </div>

          <div class="form-group">
            <label class="form-label">Profilo Sorgente:</label>
            <input type="text" value="${escapeHtml(this._editorProfileId)}" disabled style="opacity:0.7;">
          </div>

          <div class="form-group">
            <label class="form-label">Nuovo ID Profilo (es. standard_spring):</label>
            <input type="text" id="dup-target-id" placeholder="es. standard_spring">
          </div>

          <div class="form-group">
            <label class="form-label">Nome Visualizzato (es. Standard Primavera):</label>
            <input type="text" id="dup-target-name" placeholder="es. Standard Primavera">
          </div>

          <div class="modal-actions">
            <button class="btn" id="btn-cancel-modal">${escapeHtml(getTranslation(this._hass, 'btn_cancel') || 'Cancel')}</button>
            <button class="btn btn-primary" id="btn-confirm-dup">Duplica</button>
          </div>
        </div>
      </div>
    `;

    modalContainer.querySelector('#modal-close-x')?.addEventListener('click', () => this.closeModal());
    modalContainer.querySelector('#btn-cancel-modal')?.addEventListener('click', () => this.closeModal());

    modalContainer.querySelector('#btn-confirm-dup')?.addEventListener('click', () => {
      const targetId = modalContainer.querySelector('#dup-target-id').value.trim();
      const targetName = modalContainer.querySelector('#dup-target-name').value.trim() || targetId;

      if (!targetId) {
        alert("Inserisci un ID per il nuovo profilo!");
        return;
      }
      if (['__proto__', 'constructor', 'prototype'].includes(targetId) || !/^[a-zA-Z0-9_-]+$/.test(targetId)) {
        alert("ID profilo non valido. Usa solo lettere, numeri, '-' e '_'.");
        return;
      }
      const existingProfiles = (this._getScheduleStatus().profiles) || {};
      if (Object.prototype.hasOwnProperty.call(existingProfiles, targetId)) {
        alert("Esiste già un profilo con questo ID!");
        return;
      }

      if (this._hass) {
        this._hass.callService('multizone_thermostat', 'duplicate_schedule_profile', {
          source_profile_id: this._editorProfileId,
          target_profile_id: targetId,
          target_name: targetName
        });
      }

      const sched = JSON.parse(JSON.stringify(this._getScheduleStatus()));
      if (!sched.profiles) sched.profiles = {};
      const srcProf = sched.profiles[this._editorProfileId] || { name: this._editorProfileId, baseline_preset: 'eco', days: {} };
      const clonedProf = JSON.parse(JSON.stringify(srcProf));
      clonedProf.name = targetName;
      sched.profiles[targetId] = clonedProf;
      this._localScheduleCache = sched;

      this._editorProfileId = targetId;
      this.closeModal();
      this.renderEditor();
    });
  }
});

if (!customElements.get("multizone-thermostat-scheduler-card")) {
  customElements.define("multizone-thermostat-scheduler-card", MultizoneThermostatSchedulerCard);
}

/* ==================== FLOATING STYLE SWITCHER WITH POPUP MODAL ==================== */
function setHeaderVisibility(hide, retryCount = 0) {
  try {
    // 1. Document head global fallback
    let docStyle = document.getElementById('mz-header-hide-style-global');
    if (hide) {
      if (!docStyle) {
        docStyle = document.createElement('style');
        docStyle.id = 'mz-header-hide-style-global';
        docStyle.textContent = `
          app-header, .header, ha-top-app-bar, ha-top-app-bar-fixed, ha-tabs {
            display: none !important;
          }
          #view, #columns, hui-root {
            padding-top: 0 !important;
            margin-top: 0 !important;
          }
        `;
        document.head.appendChild(docStyle);
      }
    } else {
      if (docStyle) docStyle.remove();
    }

    // 2. Piercing Lovelace hui-root Shadow DOM
    const ha = document.querySelector('home-assistant');
    const main = ha?.shadowRoot?.querySelector('home-assistant-main');
    const lovelace = main?.shadowRoot?.querySelector('ha-panel-lovelace');
    const huiRoot = lovelace?.shadowRoot?.querySelector('hui-root');
    
    if (!huiRoot || !huiRoot.shadowRoot) {
      if (retryCount < 10) {
        setTimeout(() => setHeaderVisibility(hide, retryCount + 1), 300);
      }
      return;
    }

    let style = huiRoot.shadowRoot.querySelector('#mz-header-hide-style');
    if (hide) {
      if (!style) {
        style = document.createElement('style');
        style.id = 'mz-header-hide-style';
        style.textContent = `
          .header, app-header, ha-top-app-bar, ha-top-app-bar-fixed, ha-tabs {
            display: none !important;
          }
          #view, #columns {
            padding-top: 0 !important;
            margin-top: 0 !important;
          }
        `;
        huiRoot.shadowRoot.appendChild(style);
      }
    } else {
      if (style) {
        style.remove();
      }
    }
  } catch (e) {
    console.warn("Could not toggle header visibility:", e);
  }
}

class MultizoneThermostatStyleSwitcher extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._isOpen = false;
  }

  setConfig(config) {
    this._config = Object.assign({}, config || {});
    this.render();
  }

  getCardSize() {
    return 0;
  }

  connectedCallback() {
    const shouldHide = localStorage.getItem('mz_hide_header') === 'true';
    setHeaderVisibility(shouldHide);

    this._styleListener = (e) => {
      this.render();
    };
    window.addEventListener('mz-style-changed', this._styleListener);
    this.render();
  }

  disconnectedCallback() {
    if (this._styleListener) {
      window.removeEventListener('mz-style-changed', this._styleListener);
    }
  }

  getCurrentStyle() {
    return localStorage.getItem('mz_card_style') || 'luxury';
  }

  isHeaderHidden() {
    return localStorage.getItem('mz_hide_header') === 'true';
  }

  setStyle(style) {
    localStorage.setItem('mz_card_style', style);
    window.dispatchEvent(new CustomEvent('mz-style-changed', { detail: { style } }));
    this.render();
  }

  toggleHeader(hide) {
    localStorage.setItem('mz_hide_header', hide ? 'true' : 'false');
    setHeaderVisibility(hide);
    this.render();
  }

  openModal() {
    this._isOpen = true;
    this.render();
  }

  closeModal() {
    this._isOpen = false;
    this.render();
  }

  render() {
    const currentStyle = this.getCurrentStyle();
    const isClassic = currentStyle === 'classic';
    const hideHeader = this.isHeaderHidden();
    const bottom = this._config?.bottom || '2.5vh';
    const right = this._config?.right || '2.5vh';
    const icon = this._config?.icon || 'mdi:palette-outline';

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
        }
        .fab-btn {
          position: fixed !important;
          bottom: ${bottom} !important;
          right: ${right} !important;
          width: 52px !important;
          height: 52px !important;
          border-radius: 50% !important;
          z-index: 9999 !important;
          display: flex !important;
          justify-content: center !important;
          align-items: center !important;
          cursor: pointer !important;
          transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
        }
        
        /* Responsive styling: Luxury vs Classic */
        .fab-luxury {
          background: rgba(20, 27, 41, 0.85) !important;
          backdrop-filter: blur(16px) !important;
          -webkit-backdrop-filter: blur(16px) !important;
          border: 1.5px solid rgba(56, 189, 248, 0.4) !important;
          box-shadow: 0 8px 30px rgba(0, 0, 0, 0.6), 0 0 15px rgba(56, 189, 248, 0.25) !important;
          color: #38bdf8 !important;
        }
        .fab-luxury:hover {
          transform: scale(1.1) !important;
          background: rgba(30, 41, 59, 0.95) !important;
          border-color: rgba(56, 189, 248, 0.7) !important;
          box-shadow: 0 12px 35px rgba(0, 0, 0, 0.8), 0 0 25px rgba(56, 189, 248, 0.5) !important;
        }
        
        .fab-classic {
          background: var(--card-background-color, #202b38) !important;
          border: 1.5px solid var(--divider-color, rgba(255, 255, 255, 0.2)) !important;
          box-shadow: 0 4px 16px rgba(0, 0, 0, 0.5) !important;
          color: var(--primary-text-color, #ffffff) !important;
        }
        .fab-classic:hover {
          transform: scale(1.1) !important;
          background: var(--primary-color, #0284c7) !important;
          color: #ffffff !important;
        }

        .fab-btn:active {
          transform: scale(0.95) !important;
        }
        .fab-btn ha-icon {
          --mdc-icon-size: 26px;
          color: inherit;
        }

        /* Modal Overlay */
        .modal-overlay {
          position: fixed;
          inset: 0;
          z-index: 10000;
          background: rgba(0, 0, 0, 0.75);
          backdrop-filter: blur(8px);
          -webkit-backdrop-filter: blur(8px);
          display: ${this._isOpen ? 'flex' : 'none'};
          align-items: center;
          justify-content: center;
          padding: 16px;
          box-sizing: border-box;
          animation: fadeIn 0.2s ease;
        }
        @keyframes fadeIn {
          from { opacity: 0; }
          to { opacity: 1; }
        }
        .modal-card {
          border-radius: 24px;
          width: 100%;
          max-width: 440px;
          overflow: hidden;
          animation: popIn 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .modal-card.modal-luxury {
          background: linear-gradient(135deg, rgba(20, 27, 41, 0.96) 0%, rgba(15, 23, 42, 0.99) 100%);
          border: 1px solid rgba(255, 255, 255, 0.12);
          box-shadow: 0 25px 60px -15px rgba(0, 0, 0, 0.9), 0 0 30px rgba(56, 189, 248, 0.2);
        }
        .modal-card.modal-classic {
          background: var(--ha-card-background, var(--card-background-color, #1c1c1e)) !important;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.15)) !important;
          box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6) !important;
        }
        .modal-classic .modal-header {
          border-bottom: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12)) !important;
        }
        .modal-classic .modal-title {
          color: var(--primary-text-color, #ffffff) !important;
        }
        .modal-classic .section-label {
          color: var(--secondary-text-color, #94a3b8) !important;
        }
        .modal-classic .option-card {
          background: var(--card-background-color, #202b38) !important;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12)) !important;
        }
        .modal-classic .option-card:hover {
          background: rgba(255, 255, 255, 0.05) !important;
        }
        .modal-classic .option-card.active {
          background: rgba(var(--rgb-primary-color, 2, 132, 199), 0.15) !important;
          border-color: var(--primary-color, #0284c7) !important;
          box-shadow: 0 0 16px rgba(var(--rgb-primary-color, 2, 132, 199), 0.25) !important;
        }
        .modal-classic .option-card.active .option-icon {
          background: rgba(var(--rgb-primary-color, 2, 132, 199), 0.25) !important;
          color: var(--primary-color, #0284c7) !important;
        }
        .modal-classic .option-card.active .radio-dot {
          border-color: var(--primary-color, #0284c7) !important;
          background: var(--primary-color, #0284c7) !important;
        }
        .modal-classic .toggle-box {
          background: var(--card-background-color, #202b38) !important;
          border: 1px solid var(--divider-color, rgba(255, 255, 255, 0.12)) !important;
        }
        .modal-classic .toggle-title {
          color: var(--primary-text-color, #ffffff) !important;
        }
        .modal-classic .toggle-desc {
          color: var(--secondary-text-color, #94a3b8) !important;
        }
        .modal-classic input:checked + .slider {
          background-color: var(--primary-color, #0284c7) !important;
        }
        @keyframes popIn {
          from { transform: scale(0.92); opacity: 0; }
          to { transform: scale(1); opacity: 1; }
        }
        .modal-header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 18px 20px;
          border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }
        .modal-title {
          font-size: 16px;
          font-weight: 800;
          color: #ffffff;
          display: flex;
          align-items: center;
          gap: 8px;
        }
        .close-btn {
          background: rgba(255, 255, 255, 0.06);
          border: none;
          color: #94a3b8;
          width: 30px;
          height: 30px;
          border-radius: 50%;
          cursor: pointer;
          font-size: 16px;
          display: flex;
          align-items: center;
          justify-content: center;
          transition: all 0.2s ease;
        }
        .close-btn:hover {
          background: rgba(255, 255, 255, 0.15);
          color: #ffffff;
        }
        .modal-body {
          padding: 20px;
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        .section-label {
          font-size: 11px;
          font-weight: 700;
          text-transform: uppercase;
          letter-spacing: 1px;
          color: #94a3b8;
          margin-bottom: 2px;
        }
        .options-group {
          display: flex;
          flex-direction: column;
          gap: 10px;
        }
        .option-card {
          display: flex;
          align-items: center;
          padding: 14px 16px;
          border-radius: 16px;
          background: rgba(255, 255, 255, 0.03);
          border: 1.5px solid rgba(255, 255, 255, 0.08);
          cursor: pointer;
          gap: 14px;
          transition: all 0.2s ease;
        }
        .option-card:hover {
          background: rgba(255, 255, 255, 0.06);
          border-color: rgba(255, 255, 255, 0.18);
          transform: translateY(-1px);
        }
        .option-card.active {
          background: rgba(14, 165, 233, 0.15);
          border-color: #38bdf8;
          box-shadow: 0 0 20px rgba(14, 165, 233, 0.25);
        }
        .option-icon {
          width: 44px;
          height: 44px;
          border-radius: 12px;
          background: rgba(255, 255, 255, 0.06);
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 22px;
          flex-shrink: 0;
        }
        .option-card.active .option-icon {
          background: rgba(14, 165, 233, 0.25);
          color: #38bdf8;
        }
        .option-details {
          flex: 1;
        }
        .option-name {
          font-size: 14px;
          font-weight: 700;
          color: #ffffff;
          margin-bottom: 2px;
        }
        .option-desc {
          font-size: 11px;
          color: #94a3b8;
          line-height: 1.3;
        }
        .radio-dot {
          width: 20px;
          height: 20px;
          border-radius: 50%;
          border: 2px solid rgba(255, 255, 255, 0.2);
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .option-card.active .radio-dot {
          border-color: #38bdf8;
          background: #38bdf8;
        }
        .radio-dot::after {
          content: '';
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #ffffff;
          display: none;
        }
        .option-card.active .radio-dot::after {
          display: block;
        }

        /* Toggle Header Row */
        .toggle-box {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 14px 16px;
          border-radius: 16px;
          background: rgba(255, 255, 255, 0.03);
          border: 1px solid rgba(255, 255, 255, 0.08);
          gap: 12px;
        }
        .toggle-info {
          flex: 1;
        }
        .toggle-title {
          font-size: 14px;
          font-weight: 700;
          color: #ffffff;
          margin-bottom: 2px;
        }
        .toggle-desc {
          font-size: 11px;
          color: #94a3b8;
          line-height: 1.3;
        }
        .switch {
          position: relative;
          display: inline-block;
          width: 48px;
          height: 26px;
          flex-shrink: 0;
        }
        .switch input {
          opacity: 0;
          width: 0;
          height: 0;
        }
        .slider {
          position: absolute;
          cursor: pointer;
          top: 0; left: 0; right: 0; bottom: 0;
          background-color: rgba(255, 255, 255, 0.15);
          transition: .3s;
          border-radius: 26px;
        }
        .slider:before {
          position: absolute;
          content: "";
          height: 20px;
          width: 20px;
          left: 3px;
          bottom: 3px;
          background-color: white;
          transition: .3s;
          border-radius: 50%;
        }
        input:checked + .slider {
          background-color: #38bdf8;
        }
        input:checked + .slider:before {
          transform: translateX(22px);
        }
      </style>

      <div class="fab-btn ${isClassic ? 'fab-classic' : 'fab-luxury'}" id="fab-btn" title="Personalizza Grafica">
        <ha-icon icon="${icon}"></ha-icon>
      </div>

      <div class="modal-overlay" id="modal-overlay">
        <div class="modal-card ${isClassic ? 'modal-classic' : 'modal-luxury'}">
          <div class="modal-header">
            <div class="modal-title">
              <span>🎨</span> Personalizzazione Dashboard
            </div>
            <button class="close-btn" id="close-btn">✕</button>
          </div>
          <div class="modal-body">
            <div>
              <div class="section-label">Stile Schede Termostati</div>
              <div class="options-group">
                <div class="option-card ${currentStyle === 'luxury' ? 'active' : ''}" id="opt-luxury">
                  <div class="option-icon">💎</div>
                  <div class="option-details">
                    <div class="option-name">Luxury Vector Arc (Nuovo)</div>
                    <div class="option-desc">Design moderno con arco vettoriale a 270°, regolazione touch e tema glassmorphic.</div>
                  </div>
                  <div class="radio-dot"></div>
                </div>

                <div class="option-card ${currentStyle === 'classic' ? 'active' : ''}" id="opt-classic">
                  <div class="option-icon">🏛️</div>
                  <div class="option-details">
                    <div class="option-name">Standard Home Assistant (Classico)</div>
                    <div class="option-desc">Manopola circolare standard originale di Home Assistant.</div>
                  </div>
                  <div class="radio-dot"></div>
                </div>
              </div>
            </div>

            <div>
              <div class="section-label">Visualizzazione Interfaccia</div>
              <div class="toggle-box">
                <div class="toggle-info">
                  <div class="toggle-title">Nascondi Barra Superiore</div>
                  <div class="toggle-desc">Nasconde la barra in alto per una vista pulita. Disattiva per far riapparire la matita di modifica e i menu.</div>
                </div>
                <label class="switch">
                  <input type="checkbox" id="header-toggle" ${hideHeader ? 'checked' : ''}>
                  <span class="slider"></span>
                </label>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    const fab = this.shadowRoot.querySelector('#fab-btn');
    if (fab) fab.addEventListener('click', () => this.openModal());

    const closeBtn = this.shadowRoot.querySelector('#close-btn');
    if (closeBtn) closeBtn.addEventListener('click', () => this.closeModal());

    const overlay = this.shadowRoot.querySelector('#modal-overlay');
    if (overlay) overlay.addEventListener('click', (e) => {
      if (e.target === overlay) this.closeModal();
    });

    const optLuxury = this.shadowRoot.querySelector('#opt-luxury');
    if (optLuxury) optLuxury.addEventListener('click', () => this.setStyle('luxury'));

    const optClassic = this.shadowRoot.querySelector('#opt-classic');
    if (optClassic) optClassic.addEventListener('click', () => this.setStyle('classic'));

    const headerToggle = this.shadowRoot.querySelector('#header-toggle');
    if (headerToggle) {
      headerToggle.addEventListener('change', (e) => {
        this.toggleHeader(e.target.checked);
      });
    }
  }
}

if (!customElements.get("multizone-thermostat-style-switcher")) {
  customElements.define("multizone-thermostat-style-switcher", MultizoneThermostatStyleSwitcher);
}

class MultizoneThermostatDashboardStrategy extends HTMLElement {
  static async generateDashboard(info) {
    const view = await this.generateView(info);
    const schedView = await this.generateSchedulerView(info);
    const diagView = await this.generateDiagnosticView(info);
    const telView = await this.generateTelemetryView(info);
    return {
      title: "Multizone Thermostat",
      views: [
        {
          title: "Termostati",
          path: "home",
          icon: "mdi:radiator",
          panel: true,
          cards: view.cards,
        },
        {
          title: "Programmazione",
          path: "programmazione",
          icon: "mdi:calendar-clock",
          subview: true,
          panel: true,
          cards: schedView.cards,
        },
        {
          title: "Diagnostica & Efficienza",
          path: "diagnostica",
          icon: "mdi:chart-box-outline",
          subview: true,
          panel: true,
          cards: diagView.cards,
        },
        {
          title: "Grafici & Telemetria",
          path: "telemetria",
          icon: "mdi:chart-areaspline",
          subview: true,
          panel: true,
          cards: telView.cards,
        }
      ]
    };
  }

  static async generateTelemetryView(info) {
    return {
      cards: [
        {
          type: "vertical-stack",
          cards: [
            {
              type: "custom:multizone-thermostat-telemetry-card"
            }
          ]
        }
      ]
    };
  }

  static async generateSchedulerView(info) {
    return {
      cards: [
        {
          type: "vertical-stack",
          cards: [
            {
              type: "custom:multizone-thermostat-scheduler-card"
            }
          ]
        }
      ]
    };
  }

  static async generateDiagnosticView(info) {
    const hass = info.hass;
    if (!hass || !hass.states) return { cards: [] };
    const strategyConfig = info.view?.strategy || info.config?.strategy || info.strategy || info.config || {};
    
    // Find all zones (active vs diagnostic_only)
    const activeZones = [];
    const diagnosticZones = [];
    for (const entityId of Object.keys(hass.states)) {
      if (entityId.startsWith("select.") || entityId.startsWith("switch.")) {
        const stateObj = hass.states[entityId];
        if (entityId.includes("pid_") || entityId.includes("split_") || stateObj?.attributes?.multizone_type === "pid_manual_unlock") continue;
        const climateId = stateObj.attributes ? stateObj.attributes.climate_entity : null;
        if (climateId) {
          const climateState = hass.states[climateId];
          if (climateState && !activeZones.some(z => z.climate === climateId)) {
            const title = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || climateId, climateState);
            activeZones.push({
              climate: climateId,
              title: title,
            });
          }
        }
      }
    }

    // Fallback: discover climate.multizone_thermostat_* not yet found
    for (const entityId of Object.keys(hass.states)) {
      const isFallbackMatch = entityId.startsWith("climate.multizone_thermostat_") ||
        (entityId.startsWith("climate.") && (hass.states[entityId]?.attributes?.hybrid_zone === true || this._hass?.states?.[entityId]?.attributes?.hybrid_zone === true));
      if (isFallbackMatch && !activeZones.some(z => z.climate === entityId)) {
        const climateState = hass.states[entityId];
        if (climateState) {
          const title = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || entityId, climateState);
          activeZones.push({
            climate: entityId,
            title: title,
          });
        }
      }
    }

    // Also discover diagnostic_only zones (no climate entity; exposed via Energy Class sensor)
    for (const entityId of Object.keys(hass.states)) {
      if (!entityId.startsWith("sensor.")) continue;
      const attrs = hass.states[entityId]?.attributes;
      if (attrs && attrs.zone_role === "diagnostic_only" && attrs.zone_id) {
        const isDuplicate = activeZones.some(z => z.climate === attrs.zone_id || z.entity === entityId) ||
          diagnosticZones.some(z => z.climate === attrs.zone_id || z.entity === entityId);
        if (!isDuplicate) {
          diagnosticZones.push({
            climate: attrs.zone_id,
            entity: entityId,
            title: attrs.zone_name || attrs.zone_id,
          });
        }
      }
    }

    activeZones.sort((a, b) => a.title.localeCompare(b.title));
    diagnosticZones.sort((a, b) => a.title.localeCompare(b.title));

    let columns = parseInt(strategyConfig.columns, 10);
    if (isNaN(columns) || columns < 1) {
      columns = 3;
    }

    const activeZoneCards = activeZones.map(zone => ({
      type: "custom:multizone-thermostat-zone-energy-card",
      entity: zone.entity || zone.climate,
      title: zone.title,
      border_radius: "20px",
    }));

    const diagnosticZoneCards = diagnosticZones.map(zone => ({
      type: "custom:multizone-thermostat-zone-energy-card",
      entity: zone.entity || zone.climate,
      title: zone.title,
      border_radius: "20px",
    }));

    const stackCards = [
      {
        type: "custom:multizone-thermostat-plant-card",
        border_radius: "20px",
      },
    ];

    if (activeZoneCards.length > 0 || diagnosticZoneCards.length === 0) {
      stackCards.push({
        type: "custom:multizone-thermostat-responsive-grid",
        columns: columns,
        cards: activeZoneCards,
      });
    }

    if (diagnosticZoneCards.length > 0) {
      stackCards.push({
        type: "custom:multizone-thermostat-responsive-grid",
        columns: columns,
        hide_style_switcher: activeZoneCards.length > 0,
        section_title: getTranslation(hass, "diag_section_diagnostic_zones") || "Zone Solo Diagnostica",
        section_subtitle: getTranslation(hass, "diag_section_diagnostic_zones_sub") || "Monitoraggio termico passivo (senza attuatore di zona)",
        section_icon: "mdi:thermometer-lines",
        section_accent: "purple",
        cards: diagnosticZoneCards,
      });
    }

    return {
      cards: [
        {
          type: "vertical-stack",
          cards: stackCards,
        }
      ]
    };
  }

  static async generateView(info) {
    const hass = info.hass;
    if (!hass || !hass.states) return { cards: [] };
    // In view strategies, config is usually in info.config.strategy or info.strategy
    const strategyConfig = info.view?.strategy || info.config?.strategy || info.strategy || info.config || {};
    
    // Find master switch
    const masterEntity = findMasterEntity(hass);
    // Find preset entity
    const presetEntity = findPresetEntity(hass);
    
    // Find all zones (by checking for climate_entity attribute on zone_mode select/switch)
    const zones = [];
    for (const entityId of Object.keys(hass.states)) {
      if (entityId.startsWith("select.") || entityId.startsWith("switch.")) {
        const stateObj = hass.states[entityId];
        if (entityId.includes("pid_") || entityId.includes("split_") || stateObj?.attributes?.multizone_type === "pid_manual_unlock") continue;
        const climateId = stateObj.attributes ? stateObj.attributes.climate_entity : null;
        if (climateId) {
          const climateState = hass.states[climateId];
          if (climateState) {
            const existing = zones.find(z => z.climate === climateId);
            if (existing) {
              if (entityId.startsWith("select.") && existing.switch && existing.switch.startsWith("switch.")) {
                existing.switch = entityId;
              }
              continue;
            }
            const title = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || climateId, climateState);
            zones.push({
              climate: climateId,
              switch: entityId,
              title: title,
            });
          }
        }
      }
    }

    // Fallback: discover climate.multizone_thermostat_* not yet found
    for (const entityId of Object.keys(hass.states)) {
      const isFallbackMatch = entityId.startsWith("climate.multizone_thermostat_") ||
        (entityId.startsWith("climate.") && (hass.states[entityId]?.attributes?.hybrid_zone === true || this._hass?.states?.[entityId]?.attributes?.hybrid_zone === true));
      if (isFallbackMatch && !zones.some(z => z.climate === entityId)) {
        const climateState = hass.states[entityId];
        if (climateState) {
          const title = cleanZoneTitle(climateState.attributes.zone_name || climateState.attributes.friendly_name || entityId, climateState);
          const discoveredSwitch = typeof autoDiscoverSwitch === 'function' ? autoDiscoverSwitch(hass, entityId) : "";
          zones.push({
            climate: entityId,
            switch: discoveredSwitch || null,
            title: title,
          });
        }
      }
    }
    
    // Sort zones by title
    zones.sort((a, b) => a.title.localeCompare(b.title));
    
    // Build zone rows to get 'columns' config first
    let columns = parseInt(strategyConfig.columns, 10);
    if (isNaN(columns) || columns < 1) {
      columns = 3;
    }

    // Build top row
    const topRowCards = [];
    if (presetEntity) {
      topRowCards.push({
        type: "custom:multizone-thermostat-preset-card",
        entity: presetEntity,
        title: "",
        border_radius: "20px",
      });
    }
    
    topRowCards.push({
      type: "custom:multizone-thermostat-status-card",
      border_radius: "20px",
    });

    if (columns >= 4) {
      topRowCards.push({
        type: "custom:multizone-thermostat-schedule-summary-card",
        border_radius: "20px",
      });
      topRowCards.push({
        type: "custom:multizone-thermostat-health-summary-card",
        border_radius: "20px",
      });
    } else {
      // In standard 3-column layout, combine scheduler & diagnostica into the 3rd column
      topRowCards.push({
        type: "custom:multizone-thermostat-nav-card",
        border_radius: "20px",
      });
    }

    const cardStyle = strategyConfig.card_style || strategyConfig.style || "luxury";
    const minimizeNonCooling = Boolean(strategyConfig.minimize_if_cannot_cool);
    const hideNonCooling = strategyConfig.hide_if_cannot_cool !== undefined
      ? Boolean(strategyConfig.hide_if_cannot_cool)
      : !minimizeNonCooling;

    const zoneCards = zones.map(zone => ({
      type: "custom:multizone-thermostat-dial-card",
      entity: zone.climate,
      switch: zone.switch,
      title: zone.title,
      card_style: cardStyle,
      hide_if_cannot_cool: hideNonCooling,
      minimize_if_cannot_cool: minimizeNonCooling,
      border_radius: "20px",
    }));

    if (columns === 1) {
      return {
        cards: [
          {
            type: "vertical-stack",
            cards: topRowCards.concat(zoneCards),
          }
        ]
      };
    }

    return {
      cards: [
        {
          type: "custom:multizone-thermostat-responsive-grid",
          columns: columns,
          cards: topRowCards.concat(zoneCards),
        }
      ]
    };
  }
}

// Register Strategy
window.customStrategies = window.customStrategies || [];
window.customStrategies.push({
  type: "multizone-thermostat-dashboard",
  name: "Multizone Thermostat Dashboard",
  description: "Auto-generated dashboard for your heating system."
});
window.customStrategies.push({
  type: "multizone-thermostat-diagnostics",
  name: "Multizone Thermostat Diagnostics",
  description: "Auto-generated diagnostic and energy efficiency view for your heating zones."
});
window.customStrategies.push({
  type: "multizone-thermostat-scheduler",
  name: "Multizone Thermostat Scheduler",
  description: "Auto-generated scheduler and Smart Return view for your heating zones."
});
window.customStrategies.push({
  type: "multizone-thermostat-telemetry",
  name: "Multizone Thermostat Telemetry",
  description: "Auto-generated native plant and PID telemetry charts view."
});

class MultizoneThermostatViewStrategy extends MultizoneThermostatDashboardStrategy {}
class MultizoneThermostatDiagnosticViewStrategy extends HTMLElement {
  static async generateView(info) {
    return MultizoneThermostatDashboardStrategy.generateDiagnosticView(info);
  }
}
class MultizoneThermostatSchedulerViewStrategy extends HTMLElement {
  static async generateView(info) {
    return MultizoneThermostatDashboardStrategy.generateSchedulerView(info);
  }
}
class MultizoneThermostatTelemetryViewStrategy extends HTMLElement {
  static async generateView(info) {
    return MultizoneThermostatDashboardStrategy.generateTelemetryView(info);
  }
}

if (!customElements.get("ll-strategy-dashboard-multizone-thermostat-dashboard")) {
  customElements.define("ll-strategy-dashboard-multizone-thermostat-dashboard", MultizoneThermostatDashboardStrategy);
}
if (!customElements.get("ll-strategy-view-multizone-thermostat-dashboard")) {
  customElements.define("ll-strategy-view-multizone-thermostat-dashboard", MultizoneThermostatViewStrategy);
}
if (!customElements.get("ll-strategy-view-multizone-thermostat-diagnostics")) {
  customElements.define("ll-strategy-view-multizone-thermostat-diagnostics", MultizoneThermostatDiagnosticViewStrategy);
}
if (!customElements.get("ll-strategy-view-multizone-thermostat-scheduler")) {
  customElements.define("ll-strategy-view-multizone-thermostat-scheduler", MultizoneThermostatSchedulerViewStrategy);
}
if (!customElements.get("ll-strategy-view-multizone-thermostat-telemetry")) {
  customElements.define("ll-strategy-view-multizone-thermostat-telemetry", MultizoneThermostatTelemetryViewStrategy);
}

