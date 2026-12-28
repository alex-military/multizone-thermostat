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

