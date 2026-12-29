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
