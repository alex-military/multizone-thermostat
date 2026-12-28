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

