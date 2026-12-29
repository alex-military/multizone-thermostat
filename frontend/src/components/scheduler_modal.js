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

