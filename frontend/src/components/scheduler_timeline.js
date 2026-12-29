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
