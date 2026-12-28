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
