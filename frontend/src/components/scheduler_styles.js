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
