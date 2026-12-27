"""Full-featured clean SaaS Kavel dashboard HTML page served at /dashboard."""

from __future__ import annotations

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="theme-color" content="#f7f8fa" />
  <title>Kavel Dashboard — Live Base Mainnet Scoring &amp; Audit</title>
  <link rel="icon" href="/static/favicon.svg" type="image/svg+xml" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700
&family=JetBrains+Mono:wght@400;500;600&display=swap"
    rel="stylesheet"
  />
  <style>
    :root {
      --bg: #f5f6f8;
      --surface: #ffffff;
      --side: #f8f9fb;
      --soft: #f5f6f9;
      --border: #e9ecf2;
      --border-strong: #dce1eb;
      --ink: #0b0d12;
      --ink-2: #2f3542;
      --muted: #7a8499;
      --blue: #0b4bff;
      --blue-soft: #eef3ff;
      --teal: #12b5a0;
      --ok-bg: #e7f8f3;
      --ok-tx: #0d8a68;
      --warn-bg: #fff2e8;
      --warn-tx: #c7531d;
      --bad-bg: #fdeeee;
      --bad-tx: #c9342c;
      --info-bg: #eaf5ff;
      --info-tx: #0c62b5;
      --font: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
      --shadow-sm: 0 1px 2px rgba(11, 13, 18, 0.03), 0 4px 12px rgba(11, 13, 18, 0.025);
      --shadow-card: 0 1px 3px rgba(11, 13, 18, 0.035), 0 8px 24px rgba(11, 13, 18, 0.02);
    }
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    html, body { height: 100%; }
    body {
      font-family: var(--font);
      background: var(--surface);
      color: var(--ink);
      -webkit-font-smoothing: antialiased;
      font-size: 13px;
    }
    a { color: inherit; text-decoration: none; }
    button { font-family: inherit; cursor: pointer; }

    /* App Shell */
    .shell {
      min-height: 100vh;
      display: grid;
      grid-template-columns: 238px minmax(0, 1fr);
    }

    /* Sidebar */
    .sidebar {
      background: var(--side);
      border-right: 1px solid var(--border);
      padding: 16px 14px 20px;
      display: flex;
      flex-direction: column;
      position: sticky;
      top: 0;
      height: 100vh;
      overflow-y: auto;
    }
    .ws-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 11px;
      display: flex;
      align-items: center;
      gap: 10px;
      box-shadow: var(--shadow-sm);
      margin-bottom: 20px;
    }
    .ws-icon {
      width: 34px; height: 34px;
      border-radius: 9px;
      background: var(--ink);
      display: grid; place-items: center;
      flex-shrink: 0;
    }
    .ws-meta { min-width: 0; flex: 1; }
    .ws-name { font-size: 0.85rem; font-weight: 600; letter-spacing: -0.02em; color: var(--ink); }
    .ws-sub { font-size: 0.69rem; color: var(--muted); white-space: nowrap; }
    .ws-chev { color: var(--muted); flex-shrink: 0; }

    .nav-group {
      font-size: 0.62rem;
      font-weight: 600;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: #98a2b3;
      padding: 0 10px;
      margin: 15px 0 5px;
    }
    .nav-group:first-of-type { margin-top: 0; }
    .nav-item {
      width: 100%;
      border: 0;
      background: transparent;
      display: flex;
      align-items: center;
      gap: 10px;
      padding: 8.5px 10px;
      border-radius: 9px;
      font-size: 0.81rem;
      font-weight: 500;
      color: #5f697d;
      text-align: left;
      transition: background 0.15s, color 0.15s, box-shadow 0.15s;
    }
    .nav-item svg { width: 15px; height: 15px; flex-shrink: 0; opacity: 0.72; }
    .nav-item:hover { background: #eff1f5; color: var(--ink); }
    .nav-item.active {
      background: var(--surface);
      color: var(--ink);
      font-weight: 600;
      box-shadow: 0 1px 2px rgba(11, 13, 18, 0.05), 0 0 0 1px var(--border);
    }
    .nav-item.active svg { opacity: 1; color: var(--ink); }
    .nav-badge {
      margin-left: auto;
      font-family: var(--mono);
      font-size: 0.63rem;
      font-weight: 600;
      padding: 2px 6px;
      border-radius: 999px;
      background: #e1f8f5;
      color: #0b8c7c;
    }
    .side-foot { margin-top: auto; padding-top: 14px; }

    /* Main Column */
    .main {
      min-width: 0;
      display: flex;
      flex-direction: column;
      background: var(--surface);
    }

    /* Top Header */
    .topbar {
      height: 68px;
      padding: 0 26px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(10px);
      position: sticky;
      top: 0;
      z-index: 40;
    }
    .top-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
    .menu-btn {
      display: none;
      width: 34px; height: 34px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fff;
      align-items: center; justify-content: center;
    }
    .crumb {
      font-size: 0.69rem; color: var(--muted); display: flex; align-items: center; gap: 6px;
    }
    .page-title {
      font-size: 1.05rem;
      font-weight: 600;
      letter-spacing: -0.02em;
      color: var(--ink);
      margin-top: 1px;
    }
    .top-right { display: flex; align-items: center; gap: 9px; }
    .sync-tag {
      font-family: var(--mono);
      font-size: 0.66rem;
      color: var(--muted);
      padding: 4px 8px;
      border-radius: 999px;
      background: var(--side);
      border: 1px solid var(--border);
      white-space: nowrap;
    }
    .quick-search {
      display: flex; align-items: center; gap: 8px;
      height: 36px; width: 242px;
      padding: 0 8px 0 11px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--side);
      color: var(--muted);
      transition: border-color 0.16s, background 0.16s, box-shadow 0.16s;
    }
    .quick-search:focus-within {
      border-color: var(--border-strong);
      background: #fff;
      box-shadow: 0 0 0 3px rgba(11, 75, 255, 0.08);
    }
    .quick-search input {
      border: 0; outline: 0; background: transparent;
      width: 100%; font-size: 0.78rem; color: var(--ink);
      font-family: inherit;
    }
    .kbd {
      font-family: var(--mono);
      font-size: 0.62rem;
      font-weight: 500;
      color: var(--muted);
      background: #fff;
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 2px 5px;
      white-space: nowrap;
    }
    .icon-btn {
      width: 36px; height: 36px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--ink-2);
      display: grid; place-items: center;
      transition: border-color 0.15s, color 0.15s, background 0.15s;
    }
    .icon-btn:hover { border-color: var(--border-strong); background: var(--soft); }
    .avatar-chip {
      width: 34px; height: 34px;
      border-radius: 50%;
      border: 1px solid var(--border);
      background: #f5f7fc;
      display: grid; place-items: center;
      overflow: hidden;
    }
    .avatar-chip img { width: 20px; height: 20px; object-fit: contain; }

    /* Workspace Canvas */
    .content { padding: 20px 26px 36px; display: flex; flex-direction: column; gap: 18px; }

    /* KPI Row */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 16px;
    }
    .kpi {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px 16px;
      box-shadow: var(--shadow-card);
      transition: border-color 0.15s;
    }
    .kpi:hover { border-color: var(--border-strong); }
    .kpi-top {
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
      margin-bottom: 12px;
    }
    .kpi-label { font-size: 0.78rem; font-weight: 500; color: var(--ink-2); }
    .kpi-dots {
      width: 24px; height: 20px;
      border-radius: 6px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--muted);
      display: grid; place-items: center;
      font-size: 0.72rem;
    }
    .kpi-val {
      font-size: clamp(1.45rem, 2.2vw, 1.82rem);
      font-weight: 700;
      letter-spacing: -0.035em;
      color: var(--ink);
      line-height: 1.1;
      font-variant-numeric: tabular-nums;
    }
    .kpi-foot {
      margin-top: 12px;
      display: flex; align-items: center; justify-content: space-between; gap: 8px;
    }
    .kpi-sub { font-size: 0.72rem; color: var(--muted); }
    .trend-pill {
      display: inline-flex; align-items: center; gap: 3px;
      padding: 3px 8px;
      border-radius: 999px;
      font-family: var(--mono);
      font-size: 0.65rem;
      font-weight: 600;
      background: var(--ok-bg);
      color: var(--ok-tx);
      white-space: nowrap;
    }
    .trend-pill.warn { background: var(--warn-bg); color: var(--warn-tx); }
    .trend-pill.bad { background: var(--bad-bg); color: var(--bad-tx); }

    /* Split Workspace Grid */
    .split {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 338px;
      gap: 16px;
      align-items: start;
    }
    .two-col {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
    }

    /* Card Panel */
    .panel {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      box-shadow: var(--shadow-card);
      overflow: hidden;
      min-width: 0;
    }
    .panel-head {
      padding: 15px 18px;
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      flex-wrap: wrap;
    }
    .panel-title { font-size: 0.88rem; font-weight: 600; color: var(--ink); }
    .toolbar { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .tb-search {
      display: flex; align-items: center; gap: 6px;
      height: 32px; padding: 0 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fff;
      width: 178px;
    }
    .tb-search svg { width: 13px; height: 13px; color: var(--muted); flex-shrink: 0; }
    .tb-search input {
      border: 0; outline: 0; background: transparent;
      width: 100%; font-size: 0.76rem; color: var(--ink);
    }
    .tb-select, .tb-btn {
      height: 32px;
      padding: 0 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--ink-2);
      font-size: 0.74rem;
      font-weight: 500;
      outline: 0;
      display: inline-flex; align-items: center; gap: 5px;
      transition: border-color 0.14s, color 0.14s, background 0.14s;
    }
    .tb-btn:hover, .tb-select:hover { border-color: var(--blue); color: var(--blue); }
    .tb-count {
      height: 32px; padding: 0 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--soft);
      color: var(--muted);
      font-family: var(--mono);
      font-size: 0.69rem;
      display: inline-flex; align-items: center;
    }

    /* Clean Table */
    .tbl-wrap { overflow-x: auto; padding: 0 14px 14px; }
    table { width: 100%; border-collapse: separate; border-spacing: 0; }
    thead tr th {
      background: var(--soft);
      color: #6b7488;
      font-size: 0.7rem;
      font-weight: 500;
      padding: 10px 11px;
      text-align: left;
      white-space: nowrap;
      border-top: 1px solid var(--border);
      border-bottom: 1px solid var(--border);
    }
    thead tr th.sortable { cursor: pointer; user-select: none; }
    thead tr th.sortable:hover { color: var(--ink); }
    thead tr th:first-child { border-left: 1px solid var(--border); border-radius: 9px 0 0 9px; }
    thead tr th:last-child { border-right: 1px solid var(--border); border-radius: 0 9px 9px 0; }
    tbody tr { cursor: pointer; transition: background 0.12s; }
    tbody td {
      padding: 11px 11px;
      border-bottom: 1px solid #f0f2f6;
      font-size: 0.78rem;
      color: var(--ink-2);
      white-space: nowrap;
      vertical-align: middle;
    }
    tbody tr:last-child td { border-bottom: 0; }
    tbody tr:hover td { background: #f8f9fc; }
    tbody tr.selected td { background: #f3f6fb; }
    tbody tr.selected td:first-child { border-radius: 8px 0 0 8px; }
    tbody tr.selected td:last-child { border-radius: 0 8px 8px 0; }

    .chk {
      width: 15px; height: 15px;
      border-radius: 4px;
      border: 1.5px solid #cfd5e2;
      display: inline-grid; place-items: center;
      background: #fff;
      vertical-align: middle;
    }
    tr.selected .chk { background: var(--teal); border-color: var(--teal); color: #fff; }
    .mono { font-family: var(--mono); font-size: 0.73rem; color: var(--ink-2); }
    .strong { font-weight: 600; color: var(--ink); }

    /* Soft Pastel Pills */
    .pill {
      display: inline-flex; align-items: center; gap: 4px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 0.68rem;
      font-weight: 600;
      text-transform: capitalize;
    }
    .pill.ok { background: var(--ok-bg); color: var(--ok-tx); }
    .pill.warn { background: var(--warn-bg); color: var(--warn-tx); }
    .pill.bad { background: var(--bad-bg); color: var(--bad-tx); }
    .pill.info { background: var(--info-bg); color: var(--info-tx); }
    .pill.muted { background: #f1f3f7; color: #667085; }

    /* Right Detail Inspector Card */
    .detail-panel { position: sticky; top: 86px; }
    .detail-body { padding: 4px 18px 18px; display: flex; flex-direction: column; gap: 14px; }
    .close-x {
      width: 26px; height: 26px;
      border-radius: 7px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--muted);
      display: grid; place-items: center;
      font-size: 0.9rem;
    }
    .close-x:hover { background: var(--soft); color: var(--ink); }

    /* From -> To Entity Row */
    .pair-flow {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
      align-items: center;
      gap: 8px;
      padding: 4px 0 2px;
    }
    .entity { display: flex; align-items: center; gap: 8px; min-width: 0; }
    .entity-ico {
      width: 30px; height: 30px;
      border-radius: 8px;
      background: var(--ink);
      color: #fff;
      display: grid; place-items: center;
      font-family: var(--mono);
      font-size: 0.68rem;
      font-weight: 700;
      flex-shrink: 0;
    }
    .entity-ico.tok { background: var(--blue); }
    .entity-lbl { font-size: 0.62rem; color: var(--muted); }
    .entity-val {
      font-family: var(--mono);
      font-size: 0.72rem;
      font-weight: 600;
      color: var(--ink);
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .pair-arrow { color: var(--muted); font-size: 0.85rem; }

    /* Soft Metadata Grid */
    .meta-box {
      background: var(--soft);
      border: 1px solid #eef0f5;
      border-radius: 12px;
      padding: 13px 14px;
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px 10px;
    }
    .meta-k { font-size: 0.65rem; color: var(--muted); margin-bottom: 2px; }
    .meta-v {
      font-size: 0.77rem;
      font-weight: 600;
      color: var(--ink);
      font-variant-numeric: tabular-nums;
      word-break: break-word;
    }

    /* Itemized Inner Card */
    .ledger {
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px 14px;
      background: #fff;
    }
    .ledger-row {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      padding: 7px 0;
      font-size: 0.75rem;
      color: var(--muted);
      border-bottom: 1px solid #f2f4f8;
    }
    .ledger-row:last-child { border-bottom: 0; padding-bottom: 2px; }
    .ledger-row.head {
      font-size: 0.65rem; font-weight: 600; text-transform: uppercase;
      letter-spacing: 0.05em; color: #98a2b3; padding-top: 2px;
    }
    .ledger-row strong { color: var(--ink); font-weight: 600; font-family: var(--mono); }
    .ledger-row.total {
      padding-top: 10px; margin-top: 2px;
      border-top: 1px solid var(--border); border-bottom: 0;
      color: var(--ink); font-weight: 600;
    }

    /* Buttons */
    .cta-dark {
      width: 100%;
      height: 40px;
      border-radius: 10px;
      border: 0;
      background: var(--ink);
      color: #fff;
      font-size: 0.8rem;
      font-weight: 600;
      display: inline-flex; align-items: center; justify-content: center; gap: 7px;
      transition: background 0.16s;
    }
    .cta-dark:hover { background: var(--blue); }
    .cta-ghost {
      width: 100%;
      height: 34px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: #fff;
      color: var(--ink-2);
      font-size: 0.75rem;
      font-weight: 500;
      transition: border-color 0.15s, color 0.15s;
    }
    .cta-ghost:hover { border-color: var(--blue); color: var(--blue); }

    /* Risk Scanner Controls */
    .scan-box { padding: 0 18px 18px; display: grid; gap: 12px; }
    .scan-area {
      width: 100%; min-height: 92px; padding: 12px 13px;
      border-radius: 10px; border: 1px solid var(--border);
      background: var(--soft); font-family: var(--mono);
      font-size: 0.75rem; color: var(--ink); outline: 0; resize: vertical;
    }
    .scan-area:focus { border-color: var(--blue); background: #fff; }
    .chip-row { display: flex; flex-wrap: wrap; gap: 7px; align-items: center; }
    .chip-btn {
      padding: 4px 10px; border-radius: 999px;
      border: 1px solid var(--border); background: #fff;
      font-size: 0.71rem; font-weight: 500; color: var(--ink-2);
    }
    .chip-btn:hover { border-color: var(--blue); color: var(--blue); background: var(--blue-soft); }

    /* Callout Banner */
    .notice {
      padding: 13px 16px; border-radius: 12px;
      background: var(--warn-bg); border: 1px solid #f7d8c0;
      font-size: 0.79rem; color: #7a340f; line-height: 1.5;
    }
    .notice.ok { background: var(--ok-bg); border-color: #b7ebd9; color: #0b5d47; }

    /* Analytics Bars */
    .chart-body { padding: 4px 18px 20px; display: grid; gap: 14px; }
    .bar-row { display: grid; gap: 6px; }
    .bar-meta { display: flex; justify-content: space-between; font-size: 0.77rem; }
    .bar-meta span { color: var(--ink-2); font-weight: 500; }
    .bar-meta strong { font-family: var(--mono); font-size: 0.73rem; color: var(--ink); }
    .bar-track { height: 8px; border-radius: 999px; background: #f0f2f6; overflow: hidden; }
    .bar-fill {
      height: 100%; border-radius: 999px; background: var(--blue);
      transition: width 0.45s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .bar-fill.teal { background: var(--teal); }
    .bar-fill.bad { background: #e05249; }
    .bar-fill.ink { background: var(--ink); }

    /* JSON Code Box */
    .json-box {
      margin: 0 18px 18px;
      padding: 16px;
      border-radius: 12px;
      background: #0b0d12;
      color: #dbe6ff;
      font-family: var(--mono);
      font-size: 0.72rem;
      line-height: 1.65;
      overflow: auto;
      max-height: 520px;
    }

    .empty { padding: 34px 18px; text-align: center; color: var(--muted); font-size: 0.81rem; }

    /* Responsive */
    @media (max-width: 1120px) {
      .split { grid-template-columns: 1fr; }
      .detail-panel { position: static; }
    }
    @media (max-width: 880px) {
      .shell { grid-template-columns: 1fr; }
      .sidebar {
        position: fixed; left: 0; top: 0; bottom: 0; width: 250px;
        z-index: 90; transform: translateX(-100%);
        transition: transform 0.2s ease;
        box-shadow: 0 12px 36px rgba(11, 13, 18, 0.16);
      }
      .sidebar.open { transform: translateX(0); }
      .side-scrim {
        position: fixed; inset: 0; background: rgba(11, 13, 18, 0.36);
        z-index: 80; display: none;
      }
      .side-scrim.open { display: block; }
      .menu-btn { display: grid; }
      .kpi-grid, .two-col { grid-template-columns: 1fr; }
      .sync-tag { display: none; }
      .quick-search { width: 146px; }
      .quick-search .kbd { display: none; }
      .topbar { padding: 0 16px; }
      .content { padding: 16px 16px 32px; }
    }
  </style>
</head>
<body>
  <div class="side-scrim" id="side-scrim"></div>
  <div class="shell">
    <!-- Sidebar -->
    <aside class="sidebar" id="sidebar" aria-label="Dashboard navigation">
      <a href="/" class="ws-card">
        <div class="ws-icon">
          <svg width="18" height="18" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <path d="M5.5 4h5.4v24H5.5V4Z" fill="#ffffff"/>
            <path d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z" fill="#ffffff"/>
            <path d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z" fill="#4f82ff"/>
          </svg>
        </div>
        <div class="ws-meta">
          <div class="ws-name">Kavel Dashboard</div>
          <div class="ws-sub">Base · Bittensor 11</div>
        </div>
        <svg class="ws-chev" width="14" height="14" viewBox="0 0 24 24" fill="none"
          stroke="currentColor" stroke-width="2" stroke-linecap="round">
          <path d="m7 15 5 5 5-5"/><path d="m7 9 5-5 5 5"/>
        </svg>
      </a>

      <div class="nav-group">Quick Menu</div>
      <button type="button" class="nav-item active" data-view="pairs">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="3" width="7" height="7" rx="1.5"/>
          <rect x="14" y="3" width="7" height="7" rx="1.5"/>
          <rect x="14" y="14" width="7" height="7" rx="1.5"/>
          <rect x="3" y="14" width="7" height="7" rx="1.5"/>
        </svg>
        Pairs
      </button>
      <button type="button" class="nav-item" data-view="alerts">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/>
          <path d="M13.73 21a2 2 0 0 1-3.46 0"/>
        </svg>
        Flagged Alerts
        <span class="nav-badge" id="alert-badge">0</span>
      </button>
      <button type="button" class="nav-item" data-view="scanner">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
          <path d="m9 12 2 2 4-4"/>
        </svg>
        Risk Scanner
      </button>

      <div class="nav-group">Protocol</div>
      <button type="button" class="nav-item" data-view="batches">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <rect x="3" y="4" width="18" height="16" rx="2"/>
          <path d="M3 10h18M9 4v6"/>
        </svg>
        Batches
      </button>
      <button type="button" class="nav-item" data-view="analytics">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="M3 3v18h18"/><path d="m7 14 4-4 4 3 5-6"/>
        </svg>
        Analytics
      </button>
      <button type="button" class="nav-item" data-view="miners">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
          <circle cx="9" cy="7" r="4"/>
          <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
        </svg>
        Miner Scores
      </button>
      <button type="button" class="nav-item" data-view="track">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>
        </svg>
        Track Record
      </button>
      <button type="button" class="nav-item" data-view="audit">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
          stroke-linecap="round" stroke-linejoin="round">
          <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
          <path d="M14 2v6h6M8 13h8M8 17h5"/>
        </svg>
        Audit Bundle
      </button>

      <div class="side-foot">
        <div class="nav-group">Others</div>
        <button type="button" class="nav-item" data-view="settings">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
            stroke-linecap="round" stroke-linejoin="round">
            <circle cx="12" cy="12" r="3"/>
            <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65
 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65
 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0
 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1
 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65
 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0
 0-.33 1.82V9c.26.604.852.997 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>
          </svg>
          Protocol Settings
        </button>
        <a href="/docs" class="nav-item">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
            stroke-linecap="round" stroke-linejoin="round">
            <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>
            <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>
          </svg>
          Documentation
        </a>
        <a href="/" class="nav-item">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
            stroke-linecap="round" stroke-linejoin="round">
            <path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>
          </svg>
          Back to Home
        </a>
      </div>
    </aside>

    <!-- Main Column -->
    <div class="main">
      <header class="topbar">
        <div class="top-left">
          <button type="button" class="menu-btn" id="menu-btn" aria-label="Open menu">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="2" stroke-linecap="round">
              <path d="M3 6h18M3 12h18M3 18h18"/>
            </svg>
          </button>
          <div>
            <div class="crumb">
              <span>Kavel</span><span>›</span><span id="crumb-cur">Pairs</span>
            </div>
            <h1 class="page-title" id="page-title">Pairs</h1>
          </div>
        </div>
        <div class="top-right">
          <span class="sync-tag" id="sync-tag">Synced —</span>
          <label class="quick-search" aria-label="Quick search">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="2" stroke-linecap="round">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>
            </svg>
            <input type="text" id="global-search" placeholder="Quick search" />
            <span class="kbd">⌘ K</span>
          </label>
          <button type="button" class="icon-btn" id="refresh-btn" title="Refresh data"
            aria-label="Refresh data">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor"
              stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/>
              <path d="M3 3v5h5"/>
              <path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/>
              <path d="M16 16h5v5"/>
            </svg>
          </button>
          <div class="avatar-chip" title="Base Mainnet · Chain 8453">
            <img src="/static/logos/base.png" alt="Base" />
          </div>
        </div>
      </header>

      <main class="content">
        <section class="kpi-grid" id="kpis" aria-label="Key metrics">
          <div class="kpi"><div class="kpi-label">Loading…</div></div>
          <div class="kpi"><div class="kpi-label">Loading…</div></div>
          <div class="kpi"><div class="kpi-label">Loading…</div></div>
        </section>
        <section id="view-root"></section>
      </main>
    </div>
  </div>

<script>
const state = {
  view: 'pairs',
  search: '',
  filter: 'all',
  sortKey: 'snapshot_block',
  sortDir: -1,
  report: null,
  track: null,
  summary: null,
  scores: [],
  batches: [],
  pairs: [],
  selectedPair: null,
  selectedBatchId: null,
  selectedBatchData: null,
  selectedRisk: null,
  scanInput: '0x1401D7db3fd8a935a9c1EC093b1EA1303DD59F26\\n'
    + '0xDfa3C4c14e3Dd16648ec3219Eb2af30aa30F3916\\n'
    + '0xc4bdf3aee1bfD060520d97f3a7243b9a61eBB79e',
  scanResults: [],
  scanSelected: null,
};

const shortA = (s) => s && s.length > 14 ? `${s.slice(0, 6)}…${s.slice(-4)}` : (s || '—');
const wethFmt = (w) => w ? `${(Number(w) / 1e18).toFixed(2)} WETH` : '—';
const pct = (v) => v === null || v === undefined ? '—' : `${(Number(v) * 100).toFixed(1)}%`;
const num = (v, d = 4) => v === null || v === undefined ? '—' : Number(v).toFixed(d);
const checkSvg = '<svg width="10" height="10" viewBox="0 0 24 24" fill="none" '
  + 'stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round">'
  + '<polyline points="20 6 9 17 4 12"/></svg>';

function statusPill(st) {
  if (st === 'snapshot_ready') return '<span class="pill ok">Ready</span>';
  if (st === 'batched') return '<span class="pill info">Batched</span>';
  if (st === 'intake_failed') return '<span class="pill warn">Filtered</span>';
  if (st === 'resolved') return '<span class="pill ok">Resolved</span>';
  return `<span class="pill muted">${st || 'pending'}</span>`;
}
function tierPill(t) {
  const k = String(t || 'unknown').toLowerCase();
  if (k === 'critical') return '<span class="pill bad">Critical</span>';
  if (k === 'elevated') return '<span class="pill warn">Elevated</span>';
  if (k === 'low') return '<span class="pill ok">Low</span>';
  if (k === 'pending') return '<span class="pill info">Pending</span>';
  return '<span class="pill muted">Unknown</span>';
}
function labelPill(lbl) {
  if (lbl === 1) return '<span class="pill bad">1 · bad</span>';
  if (lbl === 0) return '<span class="pill ok">0 · ok</span>';
  return '<span class="pill muted">Pending</span>';
}

function renderKPIs() {
  const r = state.report || {};
  const st = r.pairs_by_status || {};
  const total = r.pairs_total ?? 0;
  const ready = st.snapshot_ready ?? 0;
  const readyPct = total > 0 ? Math.round((ready / total) * 100) : 0;
  const cStatus = r.concentration_status || 'healthy';
  const cCls = cStatus === 'healthy' ? '' : cStatus === 'elevated' ? 'warn' : 'bad';

  document.getElementById('kpis').innerHTML = `
    <div class="kpi">
      <div class="kpi-top"><span class="kpi-label">Total Pairs</span>
        <span class="kpi-dots">···</span></div>
      <div class="kpi-val">${total.toLocaleString()}</div>
      <div class="kpi-foot"><span class="kpi-sub">Uniswap v2 · WETH pairs</span>
        <span class="trend-pill">Base 8453 ↗</span></div>
    </div>
    <div class="kpi">
      <div class="kpi-top"><span class="kpi-label">Snapshot Ready</span>
        <span class="kpi-dots">···</span></div>
      <div class="kpi-val">${ready.toLocaleString()}</div>
      <div class="kpi-foot"><span class="kpi-sub">
        from ${st.batched ?? 0} batched · ${st.intake_failed ?? 0} filtered
      </span><span class="trend-pill">${readyPct}% ↗</span></div>
    </div>
    <div class="kpi">
      <div class="kpi-top"><span class="kpi-label">Rule Brier Score</span>
        <span class="kpi-dots">···</span></div>
      <div class="kpi-val">${num(r.avg_rule_baseline_brier)}</div>
      <div class="kpi-foot"><span class="kpi-sub">
        vs ${num(r.avg_base_rate_brier)} base · funder ${pct(r.max_largest_funder_share)}
      </span><span class="trend-pill ${cCls}">${cStatus} ↗</span></div>
    </div>`;
}

function getFilteredPairs(alertsOnly = false) {
  const q = state.search.trim().toLowerCase();
  const filtered = state.pairs.filter(p => {
    if (alertsOnly && !(p.status === 'intake_failed' || p.label === 1)) return false;
    if (!alertsOnly && state.filter !== 'all' && p.status !== state.filter) return false;
    if (!q) return true;
    return [p.token_address, p.pair_address, p.status, p.intake_reason || '']
      .some(x => String(x).toLowerCase().includes(q));
  });
  const k = state.sortKey;
  const d = state.sortDir;
  return filtered.slice().sort((a, b) => {
    if (k === 'snapshot_weth_wei' || k === 'snapshot_block') {
      return (Number(a[k] || 0) - Number(b[k] || 0)) * d;
    }
    return String(a[k] ?? '').localeCompare(String(b[k] ?? '')) * d;
  });
}

function exportCsv(rows) {
  const cols = ['token_address', 'pair_address', 'created_block', 'snapshot_block',
    'snapshot_weth_wei', 'status', 'label', 'intake_reason'];
  const csv = [cols.join(',')].concat(rows.map(r =>
    cols.map(c => `"${String(r[c] ?? '').replace(/"/g, '""')}"`).join(',')
  )).join('\\n');
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'kavel-pairs.csv';
  a.click();
  URL.revokeObjectURL(a.href);
}

function renderPairDetail() {
  const p = state.selectedPair;
  if (!p) {
    return `<div class="panel detail-panel">
      <div class="panel-head"><span class="panel-title">Pair Detail</span></div>
      <div class="empty">Select any row to inspect block timing, liquidity, and verdict.</div>
    </div>`;
  }
  const r = state.report || {};
  const rk = state.selectedRisk;
  const prob = rk && typeof rk.risk_probability === 'number'
    ? `${(rk.risk_probability * 100).toFixed(1)}%` : '—';
  const tier = rk && rk.risk_tier ? String(rk.risk_tier) : (p.label === 1 ? 'critical' : 'pending');
  const reasons = rk && Array.isArray(rk.reasons) && rk.reasons.length
    ? rk.reasons.map(x => x.replace(/_/g, ' ')).join(', ')
    : (p.intake_reason || 'none triggered');

  return `<aside class="panel detail-panel" aria-label="Pair detail">
    <div class="panel-head">
      <span class="panel-title">Pair Detail</span>
      <button type="button" class="close-x" id="clear-pair" title="Clear selection">×</button>
    </div>
    <div class="detail-body">
      <div class="pair-flow">
        <div class="entity">
          <div class="entity-ico">PR</div>
          <div style="min-width:0;">
            <div class="entity-lbl">Pair</div>
            <div class="entity-val">${shortA(p.pair_address)}</div>
          </div>
        </div>
        <span class="pair-arrow">→</span>
        <div class="entity">
          <div class="entity-ico tok">TK</div>
          <div style="min-width:0;">
            <div class="entity-lbl">Token</div>
            <div class="entity-val">${shortA(p.token_address)}</div>
          </div>
        </div>
      </div>
      <div class="meta-box">
        <div><div class="meta-k">Snapshot Block</div>
          <div class="meta-v">${p.snapshot_block ?? '—'}</div></div>
        <div><div class="meta-k">Created Block</div>
          <div class="meta-v">${p.created_block ?? '—'}</div></div>
        <div><div class="meta-k">Liquidity</div>
          <div class="meta-v">${wethFmt(p.snapshot_weth_wei)}</div></div>
        <div><div class="meta-k">Pipeline Status</div>
          <div class="meta-v">${statusPill(p.status)}</div></div>
      </div>
      <div class="ledger">
        <div class="ledger-row head"><span>Signal</span><span>Value</span></div>
        <div class="ledger-row"><span>Resolved Label</span>
          <strong>${p.label === 1 ? '1 (bad)' : p.label === 0 ? '0 (ok)' : 'pending'}</strong></div>
        <div class="ledger-row"><span>Risk Tier</span>
          <strong style="text-transform:capitalize;">${tier}</strong></div>
        <div class="ledger-row"><span>Baseline Probability</span><strong>${prob}</strong></div>
        <div class="ledger-row"><span>Reason</span>
          <strong style="font-size:0.69rem;">${reasons}</strong></div>
        <div class="ledger-row"><span>Funder Share (batch)</span>
          <strong>${pct(r.max_largest_funder_share)}</strong></div>
        <div class="ledger-row total"><span>Rule Brier</span>
          <strong>${num(r.avg_rule_baseline_brier)}</strong></div>
      </div>
      <a class="cta-dark" href="/?check=${encodeURIComponent(p.token_address)}">
        Open Shareable Verdict →
      </a>
      <button type="button" class="cta-ghost" id="copy-tok" data-addr="${p.token_address}">
        Copy Token Address
      </button>
    </div>
  </aside>`;
}

function renderPairsView(alertsOnly = false) {
  const rows = getFilteredPairs(alertsOnly);
  const title = alertsOnly ? 'Flagged Alerts' : 'All Pairs';
  if (!state.selectedPair && rows.length) {
    state.selectedPair = rows[0];
    loadRiskForSelected();
  }
  const arrow = (k) => state.sortKey === k ? (state.sortDir === -1 ? ' ↓' : ' ↑') : '';
  const tableHtml = !rows.length
    ? '<div class="empty">No matching pairs found.</div>'
    : `<table><thead><tr>
        <th style="width:36px;"></th>
        <th>Token</th><th>Pair</th>
        <th class="sortable" data-sort="snapshot_block">Snapshot${arrow('snapshot_block')}</th>
        <th class="sortable" data-sort="status">Status${arrow('status')}</th>
        <th class="sortable" data-sort="label">Label${arrow('label')}</th>
        <th class="sortable" data-sort="snapshot_weth_wei">
          Liquidity${arrow('snapshot_weth_wei')}</th>
      </tr></thead><tbody>${rows.map(p => {
        const sel = state.selectedPair && state.selectedPair.pair_address === p.pair_address;
        return `<tr class="${sel ? 'selected' : ''}" data-pair="${p.pair_address}">
          <td><span class="chk">${sel ? checkSvg : ''}</span></td>
          <td class="strong mono">${shortA(p.token_address)}</td>
          <td class="mono">${shortA(p.pair_address)}</td>
          <td class="mono">${p.snapshot_block ?? '—'}</td>
          <td>${statusPill(p.status)}</td>
          <td>${labelPill(p.label)}</td>
          <td class="strong mono">${wethFmt(p.snapshot_weth_wei)}</td>
        </tr>`;
      }).join('')}</tbody></table>`;

  const filterSelect = alertsOnly ? '' : `
    <select class="tb-select" id="status-filter" aria-label="Filter by status">
      <option value="all" ${state.filter === 'all' ? 'selected' : ''}>Filter: All</option>
      <option value="snapshot_ready"
        ${state.filter === 'snapshot_ready' ? 'selected' : ''}>Ready</option>
      <option value="batched"
        ${state.filter === 'batched' ? 'selected' : ''}>Batched</option>
      <option value="intake_failed"
        ${state.filter === 'intake_failed' ? 'selected' : ''}>Filtered</option>
      <option value="pending"
        ${state.filter === 'pending' ? 'selected' : ''}>Pending</option>
    </select>`;

  return `<div class="split">
    <div class="panel">
      <div class="panel-head">
        <span class="panel-title">${title}</span>
        <div class="toolbar">
          <label class="tb-search">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>
            </svg>
            <input type="text" id="tbl-search" placeholder="Search here" value="${state.search}" />
          </label>
          ${filterSelect}
          <button type="button" class="tb-btn" id="export-csv">Export CSV</button>
          <span class="tb-count">${rows.length}</span>
        </div>
      </div>
      <div class="tbl-wrap">${tableHtml}</div>
    </div>
    ${renderPairDetail()}
  </div>`;
}

function renderScannerView() {
  const res = state.scanResults;
  const sel = state.scanSelected || res[0] || null;
  const detail = !sel
    ? '<div class="empty">Run a scan to inspect token or pair risk evidence.</div>'
    : `<div class="detail-body">
        <div class="meta-box">
          <div><div class="meta-k">Risk Tier</div>
            <div class="meta-v">${tierPill(sel.risk_tier)}</div></div>
          <div><div class="meta-k">Baseline Risk</div>
            <div class="meta-v">${typeof sel.risk_probability === 'number'
              ? (sel.risk_probability * 100).toFixed(1) + '%' : '—'}</div></div>
          <div><div class="meta-k">Liquidity</div>
            <div class="meta-v">${typeof sel.snapshot_weth === 'number'
              ? sel.snapshot_weth.toFixed(2) + ' WETH' : '—'}</div></div>
          <div><div class="meta-k">Snapshot Block</div>
            <div class="meta-v">${sel.snapshot_block ?? '—'}</div></div>
        </div>
        <div class="ledger">
          <div class="ledger-row head"><span>Field</span><span>Value</span></div>
          <div class="ledger-row"><span>Address</span>
            <strong>${shortA(sel.token_address || sel.address)}</strong></div>
          <div class="ledger-row"><span>Action</span>
            <strong>${(sel.recommended_action || 'untracked').replace(/_/g, ' ')}</strong></div>
          <div class="ledger-row total"><span>Reasons</span>
            <strong style="font-size:0.69rem;">${Array.isArray(sel.reasons) && sel.reasons.length
              ? sel.reasons.join(', ') : 'none'}</strong></div>
        </div>
        <a class="cta-dark"
          href="/?check=${encodeURIComponent(sel.token_address || sel.address || '')}">
          Open Shareable Verdict →
        </a>
      </div>`;

  return `<div class="split">
    <div class="panel">
      <div class="panel-head">
        <span class="panel-title">Single &amp; Batch Portfolio Risk Scanner</span>
        <span class="tb-count">max 50</span>
      </div>
      <div class="scan-box">
        <textarea class="scan-area" id="scan-input"
          placeholder="Paste Base token or pair addresses (0x…)"
        >${state.scanInput}</textarea>
        <div class="chip-row">
          <button type="button" class="cta-dark" id="run-scan-btn"
            style="width:auto;padding:0 18px;height:34px;">
            Run Risk Scan
          </button>
          <button type="button" class="chip-btn" id="scan-samples">Load Live Samples</button>
          <button type="button" class="chip-btn" id="scan-clear">Clear</button>
        </div>
      </div>
      <div class="tbl-wrap">
        ${!res.length ? '<div class="empty">Paste addresses above and click Run Risk Scan.</div>'
          : `<table><thead><tr>
              <th style="width:36px;"></th>
              <th>Address</th><th>Tier</th><th>Probability</th><th>Liquidity</th><th>Action</th>
            </tr></thead><tbody>${res.map((d, i) => {
              const isSel = sel === d;
              const pTxt = typeof d.risk_probability === 'number'
                ? `${(d.risk_probability * 100).toFixed(1)}%` : '—';
              const lTxt = typeof d.snapshot_weth === 'number'
                ? `${d.snapshot_weth.toFixed(2)} WETH` : '—';
              return `<tr class="${isSel ? 'selected' : ''}" data-sidx="${i}">
                <td><span class="chk">${isSel ? checkSvg : ''}</span></td>
                <td class="mono strong">${shortA(d.token_address || d.address)}</td>
                <td>${tierPill(d.risk_tier)}</td>
                <td class="mono">${pTxt}</td>
                <td class="mono">${lTxt}</td>
                <td>${(d.recommended_action || 'untracked').replace(/_/g, ' ')}</td>
              </tr>`;
            }).join('')}</tbody></table>`}
      </div>
    </div>
    <aside class="panel detail-panel">
      <div class="panel-head"><span class="panel-title">Verdict Detail</span></div>
      ${detail}
    </aside>
  </div>`;
}

function renderBatchesView() {
  const rows = state.batches;
  const b = rows.find(x => x.batch_id === state.selectedBatchId) || rows[0] || null;
  const detail = !b
    ? '<div class="empty">No batches recorded.</div>'
    : `<div class="detail-body">
        <div class="meta-box">
          <div><div class="meta-k">Batch ID</div><div class="meta-v mono">${b.batch_id}</div></div>
          <div><div class="meta-k">Status</div>
            <div class="meta-v">${statusPill(b.status)}</div></div>
          <div><div class="meta-k">Selection Block</div>
            <div class="meta-v">${b.selection_block}</div></div>
          <div><div class="meta-k">Horizon Block</div>
            <div class="meta-v">${b.horizon_block}</div></div>
        </div>
        <div class="ledger">
          <div class="ledger-row head"><span>Metric</span><span>Value</span></div>
          <div class="ledger-row"><span>Largest Funder Share</span>
            <strong>${pct(b.largest_funder_share)}</strong></div>
          <div class="ledger-row"><span>Selection Hash</span>
            <strong>${shortA(b.selection_block_hash)}</strong></div>
          <div class="ledger-row total"><span>Commit Close</span>
            <strong style="font-size:0.7rem;">
              ${(b.commit_close_at || '—').slice(0, 19)}</strong></div>
        </div>
        <button type="button" class="cta-dark" id="open-audit-btn" data-bid="${b.batch_id}">
          Inspect Full Audit JSON →
        </button>
      </div>`;

  return `<div class="split">
    <div class="panel">
      <div class="panel-head">
        <span class="panel-title">Recorded Batches</span>
        <span class="tb-count">${rows.length}</span>
      </div>
      <div class="tbl-wrap">
        ${!rows.length ? '<div class="empty">No batches yet.</div>' : `<table><thead><tr>
          <th style="width:36px;"></th>
          <th>Batch</th><th>Chain</th><th>Selection</th>
          <th>Horizon</th><th>Funder Share</th><th>Status</th>
        </tr></thead><tbody>${rows.map(x => {
          const sel = b && b.batch_id === x.batch_id;
          return `<tr class="${sel ? 'selected' : ''}" data-batch="${x.batch_id}">
            <td><span class="chk">${sel ? checkSvg : ''}</span></td>
            <td class="strong mono">${x.batch_id}</td>
            <td>${x.chain || 'base'}</td>
            <td class="mono">${x.selection_block}</td>
            <td class="mono">${x.horizon_block}</td>
            <td class="mono">${pct(x.largest_funder_share)}</td>
            <td>${statusPill(x.status)}</td>
          </tr>`;
        }).join('')}</tbody></table>`}
      </div>
    </div>
    <aside class="panel detail-panel">
      <div class="panel-head"><span class="panel-title">Batch Detail</span></div>
      ${detail}
    </aside>
  </div>`;
}

function renderMinersView() {
  const rows = state.scores;
  const s = rows[0] || null;
  const detail = !s
    ? '<div class="empty">No miner scores recorded yet.</div>'
    : `<div class="detail-body">
        <div class="meta-box">
          <div><div class="meta-k">Batch</div><div class="meta-v mono">${s.batch_id}</div></div>
          <div><div class="meta-k">Resolved</div><div class="meta-v">${s.resolved_count}</div></div>
          <div><div class="meta-k">Coverage</div><div class="meta-v">${pct(s.coverage)}</div></div>
          <div><div class="meta-k">Gate (≥50)</div>
            <div class="meta-v">${(s.resolved_count >= 50 && s.coverage >= 0.8)
              ? '<span class="pill ok">Eligible</span>'
              : '<span class="pill muted">Warming</span>'}</div></div>
        </div>
        <div class="ledger">
          <div class="ledger-row head"><span>Score</span><span>Value</span></div>
          <div class="ledger-row"><span>Miner Brier</span>
            <strong>${num(s.miner_brier)}</strong></div>
          <div class="ledger-row"><span>Reference Brier</span>
            <strong>${num(s.reference_brier)}</strong></div>
          <div class="ledger-row total"><span>Skill</span>
            <strong>${num(Math.abs(Number(s.skill || 0)) < 1e-12 ? 0 : s.skill)}</strong></div>
        </div>
      </div>`;

  return `<div class="split">
    <div class="panel">
      <div class="panel-head">
        <span class="panel-title">Miner Scores</span>
        <span class="tb-count">${rows.length}</span>
      </div>
      <div class="tbl-wrap">
        ${!rows.length ? '<div class="empty">No miner scores yet.</div>' : `<table><thead><tr>
          <th>Batch</th><th>Miner Hotkey</th><th>Resolved</th><th>Coverage</th>
          <th>Miner Brier</th><th>Reference</th><th>Skill</th>
        </tr></thead><tbody>${rows.map(m => {
          const sk = Math.abs(Number(m.skill || 0)) < 1e-12 ? 0 : Number(m.skill);
          return `<tr class="selected">
            <td class="mono strong">${m.batch_id}</td>
            <td class="mono">${shortA(m.hotkey)}</td>
            <td class="mono">${m.resolved_count}</td>
            <td class="mono">${pct(m.coverage)}</td>
            <td class="mono">${num(m.miner_brier)}</td>
            <td class="mono">${num(m.reference_brier)}</td>
            <td class="strong mono">${sk.toFixed(4)}</td>
          </tr>`;
        }).join('')}</tbody></table>`}
      </div>
    </div>
    <aside class="panel detail-panel">
      <div class="panel-head"><span class="panel-title">Top Miner</span></div>
      ${detail}
    </aside>
  </div>`;
}

function barsHtml(items) {
  return items.map(it => {
    const w = it.max > 0 ? Math.max(2, Math.min(100, (it.val / it.max) * 100)) : 0;
    return `<div class="bar-row">
      <div class="bar-meta"><span>${it.label}</span><strong>${it.text}</strong></div>
      <div class="bar-track"><div class="bar-fill ${it.cls || ''}" style="width:${w}%"></div></div>
    </div>`;
  }).join('');
}

function renderAnalyticsView() {
  const r = state.report || {};
  const st = r.pairs_by_status || {};
  const lr = r.label_reasons || {};
  const tp = Math.max(1, r.pairs_total || 1);
  const tr = Math.max(1, r.resolved_labels || 1);
  const mb = r.avg_miner_brier ?? 0;
  const rb = r.avg_rule_baseline_brier ?? 0;
  const bb = r.avg_base_rate_brier ?? 0;
  const maxB = Math.max(0.25, mb, rb, bb);

  return `<div class="two-col">
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Pair Pipeline Distribution</span></div>
      <div class="chart-body">${barsHtml([
        { label: 'Snapshot ready', val: st.snapshot_ready ?? 0, max: tp,
          text: `${st.snapshot_ready ?? 0}`, cls: 'teal' },
        { label: 'Intake failed (honeypot)', val: st.intake_failed ?? 0, max: tp,
          text: `${st.intake_failed ?? 0}`, cls: 'bad' },
        { label: 'Batched', val: st.batched ?? 0, max: tp,
          text: `${st.batched ?? 0}`, cls: '' },
        { label: 'Pending', val: st.pending ?? 0, max: tp,
          text: `${st.pending ?? 0}`, cls: 'ink' },
      ])}</div>
    </div>
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Label Trigger Breakdown</span></div>
      <div class="chart-body">${barsHtml([
        { label: 'Liquidity pull (≥80% burn)', val: lr.liquidity_pull ?? 0, max: tr,
          text: `${lr.liquidity_pull ?? 0}`, cls: 'bad' },
        { label: 'Insider dump (≥80% sold)', val: lr.insider_dump ?? 0, max: tr,
          text: `${lr.insider_dump ?? 0}`, cls: 'ink' },
        { label: 'Sell trap (<50% return)', val: lr.sell_trap ?? 0, max: tr,
          text: `${lr.sell_trap ?? 0}`, cls: 'teal' },
      ])}</div>
    </div>
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Brier Error (lower is better)</span></div>
      <div class="chart-body">${barsHtml([
        { label: 'Rule baseline', val: rb, max: maxB,
          text: num(r.avg_rule_baseline_brier), cls: 'teal' },
        { label: 'Miner average', val: mb, max: maxB,
          text: num(r.avg_miner_brier), cls: '' },
        { label: 'Constant base rate', val: bb, max: maxB,
          text: num(r.avg_base_rate_brier), cls: 'ink' },
      ])}</div>
    </div>
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Funder Concentration Cap</span></div>
      <div class="chart-body">${barsHtml([
        { label: 'Live max funder share', val: r.max_largest_funder_share ?? 0, max: 1,
          text: pct(r.max_largest_funder_share), cls: 'teal' },
        { label: 'Soft taper threshold', val: 0.2, max: 1, text: '20.0%', cls: '' },
        { label: 'Hard quarantine cap', val: 0.5, max: 1, text: '50.0%', cls: 'bad' },
      ])}</div>
    </div>
  </div>`;
}

function renderTrackRecordView() {
  const tr = state.track || {};
  const sm = state.summary || {};
  const ready = Boolean(tr.production_ready_balance);
  return `<div style="display:grid; gap:16px;">
    <div class="notice ${ready ? 'ok' : ''}">
      <strong>${ready ? 'Production class balance ready'
        : 'Class balance gate not yet met'}:</strong>
      ${ready
        ? 'Out-of-sample outcomes span both good and bad pairs within the target 20–65% range.'
        : 'Current Base Uniswap v2 batch base-001 resolved 11/11 bad outcomes. Adding '
          + 'Uniswap v3 / Slipstream / Clanker pools is the next step for 20–65% balance.'}
    </div>
    <div class="two-col">
      <div class="panel">
        <div class="panel-head">
          <span class="panel-title">Public Track Record (/api/v1/track-record)</span>
        </div>
        <div class="detail-body">
          <div class="ledger">
            <div class="ledger-row"><span>Resolved Labels</span>
              <strong>${tr.resolved_labels ?? '—'}</strong></div>
            <div class="ledger-row"><span>Bad Outcomes</span>
              <strong>${tr.bad_labels ?? '—'}</strong></div>
            <div class="ledger-row"><span>Observed Base Rate</span>
              <strong>${pct(tr.base_rate)}</strong></div>
            <div class="ledger-row"><span>Rule Baseline Brier</span>
              <strong>${num(tr.avg_rule_baseline_brier)}</strong></div>
            <div class="ledger-row"><span>Best Miner Skill</span>
              <strong>${num(tr.best_miner_skill)}</strong></div>
            <div class="ledger-row total"><span>Balance Ready</span>
              <strong>${ready ? 'true' : 'false'}</strong></div>
          </div>
        </div>
      </div>
      <div class="panel">
        <div class="panel-head">
          <span class="panel-title">SLA &amp; Concentration (/api/v1/summary)</span>
        </div>
        <div class="detail-body">
          <div class="ledger">
            <div class="ledger-row"><span>API Version</span>
              <strong>${sm.api_version || 'v1'}</strong></div>
            <div class="ledger-row"><span>Concentration Status</span>
              <strong>${sm.concentration_status || 'healthy'}</strong></div>
            <div class="ledger-row"><span>Emission Scale</span>
              <strong>${sm.funder_emission_scale ?? 1.0}×</strong></div>
            <div class="ledger-row"><span>Max Funder Share</span>
              <strong>${pct(sm.max_largest_funder_share)}</strong></div>
            <div class="ledger-row total"><span>Positioning</span>
              <strong style="font-size:0.68rem;">15m → 24h survival</strong></div>
          </div>
        </div>
      </div>
    </div>
  </div>`;
}

function renderAuditView() {
  const opts = state.batches.map(b =>
    `<option value="${b.batch_id}" ${b.batch_id === state.selectedBatchId ? 'selected' : ''}>
      ${b.batch_id}</option>`
  ).join('');
  const txt = state.selectedBatchData
    ? JSON.stringify(state.selectedBatchData, null, 2)
    : 'Loading batch audit bundle…';
  return `<div class="panel">
    <div class="panel-head">
      <span class="panel-title">Audit Bundle</span>
      <div class="toolbar">
        <select class="tb-select" id="audit-batch-sel">${opts}</select>
        <button type="button" class="tb-btn" id="dl-json">Download JSON</button>
        <button type="button" class="tb-btn" id="copy-json">Copy JSON</button>
      </div>
    </div>
    <pre class="json-box" id="audit-pre">${txt}</pre>
  </div>`;
}

function renderSettingsView() {
  const eps = [
    '/api/v1/risk/{address}',
    '/api/v1/risk?tokens=0x…,0x…',
    '/api/v1/track-record',
    '/api/v1/summary',
    '/api/report',
    '/api/batches/base-001',
    '/api/pairs?limit=100',
    '/api/scores',
  ];
  return `<div class="two-col">
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Protocol Parameters</span></div>
      <div class="detail-body">
        <div class="ledger">
          <div class="ledger-row"><span>Chain</span><strong>Base Mainnet (8453)</strong></div>
          <div class="ledger-row"><span>Standard Snapshot</span>
            <strong>+450 blks (~15m)</strong></div>
          <div class="ledger-row"><span>Fast Profile</span>
            <strong>+90 blks (~3m)</strong></div>
          <div class="ledger-row"><span>Horizon</span>
            <strong>+43,200 blks (24h)</strong></div>
          <div class="ledger-row"><span>Checkpoint Jitter</span>
            <strong>±300 blocks (SHA-256)</strong></div>
          <div class="ledger-row"><span>Min Resolved Gate</span>
            <strong>≥ 50 pairs</strong></div>
          <div class="ledger-row"><span>Coverage Gate</span>
            <strong>≥ 80%</strong></div>
          <div class="ledger-row"><span>Sybil Clustering</span>
            <strong>MAE ≤ 0.005 / r ≥ 0.995</strong></div>
          <div class="ledger-row total"><span>Funder Taper</span>
            <strong>20% → 50% (burn 0)</strong></div>
        </div>
      </div>
    </div>
    <div class="panel">
      <div class="panel-head"><span class="panel-title">Public Endpoints</span></div>
      <div class="detail-body">
        <div class="ledger">
          ${eps.map(e => `<div class="ledger-row">
            <span class="mono">${e}</span>
            <button type="button" class="chip-btn" data-copy-ep="${e}">Copy</button>
          </div>`).join('')}
        </div>
        <a class="cta-dark" href="/docs">Open Full Technical Docs →</a>
      </div>
    </div>
  </div>`;
}

function bindViewEvents() {
  const ts = document.getElementById('tbl-search');
  if (ts) {
    ts.addEventListener('input', () => {
      state.search = ts.value;
      document.getElementById('global-search').value = ts.value;
      renderView();
      const nt = document.getElementById('tbl-search');
      if (nt) { nt.focus(); nt.setSelectionRange(nt.value.length, nt.value.length); }
    });
  }
  const sf = document.getElementById('status-filter');
  if (sf) sf.addEventListener('change', () => { state.filter = sf.value; renderView(); });
  const csvBtn = document.getElementById('export-csv');
  if (csvBtn) {
    csvBtn.addEventListener('click', () => exportCsv(getFilteredPairs(state.view === 'alerts')));
  }
  document.querySelectorAll('th[data-sort]').forEach(th => {
    th.addEventListener('click', () => {
      const k = th.dataset.sort;
      if (state.sortKey === k) state.sortDir *= -1;
      else { state.sortKey = k; state.sortDir = -1; }
      renderView();
    });
  });
  document.querySelectorAll('tr[data-pair]').forEach(tr => {
    tr.addEventListener('click', () => {
      state.selectedPair = state.pairs.find(p => p.pair_address === tr.dataset.pair) || null;
      state.selectedRisk = null;
      renderView();
      loadRiskForSelected();
    });
  });
  document.querySelectorAll('tr[data-batch]').forEach(tr => {
    tr.addEventListener('click', () => {
      state.selectedBatchId = tr.dataset.batch;
      state.selectedBatchData = null;
      renderView();
    });
  });
  document.querySelectorAll('tr[data-sidx]').forEach(tr => {
    tr.addEventListener('click', () => {
      state.scanSelected = state.scanResults[Number(tr.dataset.sidx)] || null;
      renderView();
    });
  });
  const clr = document.getElementById('clear-pair');
  if (clr) clr.addEventListener('click', () => {
    state.selectedPair = null; state.selectedRisk = null; renderView();
  });
  const cp = document.getElementById('copy-tok');
  if (cp) cp.addEventListener('click', () => {
    navigator.clipboard.writeText(cp.dataset.addr || '').then(() => {
      cp.textContent = 'Copied ✓';
      setTimeout(() => cp.textContent = 'Copy Token Address', 1400);
    });
  });
  const oa = document.getElementById('open-audit-btn');
  if (oa) oa.addEventListener('click', () => switchView('audit'));
  const ab = document.getElementById('audit-batch-sel');
  if (ab) ab.addEventListener('change', () => {
    state.selectedBatchId = ab.value; state.selectedBatchData = null; loadAuditBundle();
  });
  const cj = document.getElementById('copy-json');
  if (cj) cj.addEventListener('click', () => {
    navigator.clipboard.writeText(document.getElementById('audit-pre').textContent).then(() => {
      cj.textContent = 'Copied ✓';
      setTimeout(() => cj.textContent = 'Copy JSON', 1400);
    });
  });
  const dj = document.getElementById('dl-json');
  if (dj) dj.addEventListener('click', () => {
    const blob = new Blob([document.getElementById('audit-pre').textContent],
      { type: 'application/json' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = `${state.selectedBatchId || 'batch'}-audit.json`;
    a.click();
    URL.revokeObjectURL(a.href);
  });
  const si = document.getElementById('scan-input');
  if (si) si.addEventListener('input', () => { state.scanInput = si.value; });
  const rsb = document.getElementById('run-scan-btn');
  if (rsb) rsb.addEventListener('click', runBatchScan);
  const ss = document.getElementById('scan-samples');
  if (ss) ss.addEventListener('click', () => {
    state.scanInput = '0x1401D7db3fd8a935a9c1EC093b1EA1303DD59F26\\n'
      + '0xDfa3C4c14e3Dd16648ec3219Eb2af30aa30F3916\\n'
      + '0xc4bdf3aee1bfD060520d97f3a7243b9a61eBB79e';
    runBatchScan();
  });
  const sc = document.getElementById('scan-clear');
  if (sc) sc.addEventListener('click', () => {
    state.scanInput = ''; state.scanResults = []; state.scanSelected = null; renderView();
  });
  document.querySelectorAll('[data-copy-ep]').forEach(btn => {
    btn.addEventListener('click', () => {
      navigator.clipboard.writeText(window.location.origin + btn.dataset.copyEp).then(() => {
        btn.textContent = 'Copied';
        setTimeout(() => btn.textContent = 'Copy', 1200);
      });
    });
  });
}

async function runBatchScan() {
  const addrs = (state.scanInput || '')
    .split(/[\\s,;]+/).map(s => s.trim()).filter(Boolean).slice(0, 50);
  if (!addrs.length) return;
  const results = await Promise.all(addrs.map(async (addr) => {
    try {
      const res = await fetch(`/api/v1/risk/${encodeURIComponent(addr.toLowerCase())}`);
      if (res.ok) return await res.json();
    } catch (_) {}
    return {
      found: false, address: addr, token_address: addr,
      risk_tier: 'unknown', recommended_action: 'untracked', reasons: [],
    };
  }));
  state.scanResults = results;
  state.scanSelected = results[0] || null;
  renderView();
}

async function loadRiskForSelected() {
  const p = state.selectedPair;
  if (!p) return;
  try {
    const res = await fetch(`/api/v1/risk/${encodeURIComponent(p.token_address.toLowerCase())}`);
    if (res.ok && state.selectedPair && state.selectedPair.pair_address === p.pair_address) {
      state.selectedRisk = await res.json();
      renderView();
    }
  } catch (_) {}
}

async function loadAuditBundle() {
  if (!state.selectedBatchId) return;
  const res = await fetch(`/api/batches/${encodeURIComponent(state.selectedBatchId)}`);
  if (res.ok) {
    state.selectedBatchData = await res.json();
    if (state.view === 'audit') renderView();
  }
}

function renderView() {
  const titles = {
    pairs: 'Pairs',
    alerts: 'Flagged Alerts',
    scanner: 'Risk Scanner',
    batches: 'Batches',
    analytics: 'Analytics',
    miners: 'Miner Scores',
    track: 'Track Record',
    audit: 'Audit Bundle',
    settings: 'Protocol Settings',
  };
  document.getElementById('page-title').textContent = titles[state.view] || 'Pairs';
  document.getElementById('crumb-cur').textContent = titles[state.view] || 'Pairs';
  const root = document.getElementById('view-root');
  if (state.view === 'pairs') root.innerHTML = renderPairsView(false);
  else if (state.view === 'alerts') root.innerHTML = renderPairsView(true);
  else if (state.view === 'scanner') root.innerHTML = renderScannerView();
  else if (state.view === 'batches') root.innerHTML = renderBatchesView();
  else if (state.view === 'miners') root.innerHTML = renderMinersView();
  else if (state.view === 'analytics') root.innerHTML = renderAnalyticsView();
  else if (state.view === 'track') root.innerHTML = renderTrackRecordView();
  else if (state.view === 'audit') root.innerHTML = renderAuditView();
  else if (state.view === 'settings') root.innerHTML = renderSettingsView();
  bindViewEvents();
}

function switchView(v) {
  state.view = v;
  document.querySelectorAll('.nav-item[data-view]').forEach(el => {
    el.classList.toggle('active', el.dataset.view === v);
  });
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('side-scrim').classList.remove('open');
  if (v === 'audit' && !state.selectedBatchData) loadAuditBundle();
  if (v === 'scanner' && !state.scanResults.length) runBatchScan();
  renderView();
}

async function load() {
  const [report, scores, batches, pairs, track, summary] = await Promise.all([
    fetch('/api/report').then(r => r.json()),
    fetch('/api/scores').then(r => r.json()),
    fetch('/api/batches').then(r => r.json()),
    fetch('/api/pairs?limit=100').then(r => r.json()),
    fetch('/api/v1/track-record').then(r => r.ok ? r.json() : null).catch(() => null),
    fetch('/api/v1/summary').then(r => r.ok ? r.json() : null).catch(() => null),
  ]);
  state.report = report;
  state.scores = scores;
  state.batches = batches;
  state.pairs = pairs;
  state.track = track;
  state.summary = summary;
  if (!state.selectedBatchId && batches.length) state.selectedBatchId = batches[0].batch_id;
  const flagged = pairs.filter(p => p.status === 'intake_failed' || p.label === 1).length;
  document.getElementById('alert-badge').textContent = flagged;
  document.getElementById('sync-tag').textContent =
    `Synced ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
  renderKPIs();
  renderView();
}

document.querySelectorAll('.nav-item[data-view]').forEach(btn => {
  btn.addEventListener('click', () => switchView(btn.dataset.view));
});
document.getElementById('refresh-btn').addEventListener('click', load);
document.getElementById('global-search').addEventListener('input', (e) => {
  state.search = e.target.value;
  if (state.view !== 'pairs' && state.view !== 'alerts') switchView('pairs');
  else renderView();
});
document.addEventListener('keydown', (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    document.getElementById('global-search').focus();
  }
});
document.getElementById('menu-btn').addEventListener('click', () => {
  document.getElementById('sidebar').classList.add('open');
  document.getElementById('side-scrim').classList.add('open');
});
document.getElementById('side-scrim').addEventListener('click', () => {
  document.getElementById('sidebar').classList.remove('open');
  document.getElementById('side-scrim').classList.remove('open');
});

load();
</script>
</body>
</html>
"""
