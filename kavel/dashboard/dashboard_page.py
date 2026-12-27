"""Redesigned Kavel live dashboard HTML page served at /dashboard."""

from __future__ import annotations

_DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="theme-color" content="#f6f7fa" />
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
      --bg: #f6f7fa;
      --surface: #ffffff;
      --border: #e6e9f0;
      --ink: #0b0d12;
      --ink-2: #2f3542;
      --muted: #667085;
      --blue: #0b4bff;
      --blue-soft: #eef3ff;
      --bad: #d92d20;
      --bad-bg: #fef3f2;
      --ok: #067647;
      --ok-bg: #ecfdf3;
      --warn: #b54708;
      --warn-bg: #fffaeb;
      --font: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
    }
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: var(--font);
      background: var(--bg);
      color: var(--ink);
      min-height: 100vh;
      -webkit-font-smoothing: antialiased;
    }
    a { color: inherit; text-decoration: none; }

    /* Top Bar */
    .topbar {
      position: sticky; top: 0; z-index: 60;
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--border);
      padding: 14px 28px;
    }
    .topbar-in {
      max-width: 1240px; margin: 0 auto;
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
    }
    .brand-grp { display: flex; align-items: center; gap: 14px; }
    .brand {
      display: inline-flex; align-items: center; gap: 9px;
      font-size: 1.18rem; font-weight: 700; letter-spacing: -0.04em;
    }
    .db-chip {
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 10px; border-radius: 999px;
      font-family: var(--mono); font-size: 0.68rem; font-weight: 500;
      background: var(--bg-soft, #f2f4f8); color: var(--ink-2);
      border: 1px solid var(--border);
    }
    .db-dot {
      width: 6px; height: 6px; border-radius: 50%; background: var(--blue);
      box-shadow: 0 0 8px rgba(11, 75, 255, 0.6);
    }
    .nav-actions { display: flex; align-items: center; gap: 8px; }
    .btn {
      padding: 8px 15px; border-radius: 7px; font-size: 0.82rem; font-weight: 600;
      background: #fff; color: var(--ink); border: 1px solid #d5dae4;
      cursor: pointer; transition: border-color 0.18s, color 0.18s, background 0.18s;
      display: inline-flex; align-items: center; gap: 6px;
    }
    .btn:hover { border-color: var(--blue); color: var(--blue); }
    .btn.primary { background: var(--ink); color: #fff; border-color: var(--ink); }
    .btn.primary:hover { background: var(--blue); border-color: var(--blue); color: #fff; }
    @media (max-width: 720px) { .db-chip, .hide-sm { display: none; } }

    /* Main Container */
    .wrap { max-width: 1240px; margin: 0 auto; padding: 32px 28px 80px; }
    .page-head {
      display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between;
      gap: 16px; margin-bottom: 26px;
    }
    .page-head h1 {
      font-size: clamp(1.65rem, 2.8vw, 2.1rem);
      font-weight: 600; letter-spacing: -0.032em;
    }
    .page-head p { color: var(--muted); font-size: 0.9rem; margin-top: 4px; }
    .updated {
      font-family: var(--mono); font-size: 0.72rem; color: var(--muted);
    }

    /* KPI Grid */
    .kpi-grid {
      display: grid; grid-template-columns: repeat(6, 1fr); gap: 14px;
      margin-bottom: 22px;
    }
    @media (max-width: 1080px) { .kpi-grid { grid-template-columns: repeat(3, 1fr); } }
    @media (max-width: 600px) { .kpi-grid { grid-template-columns: repeat(2, 1fr); } }
    .kpi {
      background: var(--surface); border-radius: 16px; padding: 20px;
      box-shadow: 0 1px 2px rgba(11, 13, 18, 0.04), 0 8px 24px rgba(11, 13, 18, 0.025);
      border-top: 2px solid transparent;
    }
    .kpi.lead { border-top-color: var(--blue); }
    .kpi-l {
      font-family: var(--mono); font-size: 0.65rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: 0.07em; color: var(--muted);
    }
    .kpi-v {
      margin-top: 10px; font-size: 1.72rem; font-weight: 600;
      letter-spacing: -0.03em; font-variant-numeric: tabular-nums;
    }
    .kpi.lead .kpi-v { color: var(--blue); }
    .kpi-s { margin-top: 4px; font-size: 0.72rem; color: var(--muted); }

    /* Visual Analytics Row */
    .charts-grid {
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;
      margin-bottom: 26px;
    }
    @media (max-width: 980px) { .charts-grid { grid-template-columns: 1fr; } }
    .panel {
      background: var(--surface); border-radius: 18px; padding: 22px 24px;
      box-shadow: 0 1px 2px rgba(11, 13, 18, 0.04), 0 10px 28px rgba(11, 13, 18, 0.03);
    }
    .panel-h {
      display: flex; align-items: center; justify-content: space-between;
      margin-bottom: 18px;
    }
    .panel-h h2 {
      font-size: 0.94rem; font-weight: 600; letter-spacing: -0.015em;
    }
    .panel-h span {
      font-family: var(--mono); font-size: 0.66rem; color: var(--muted);
      text-transform: uppercase; letter-spacing: 0.06em;
    }
    .bar-list { display: grid; gap: 13px; }
    .bar-row { display: grid; gap: 6px; }
    .bar-meta {
      display: flex; justify-content: space-between;
      font-size: 0.8rem; color: var(--ink-2);
    }
    .bar-meta code {
      font-family: var(--mono); font-size: 0.76rem; font-weight: 600; color: var(--ink);
    }
    .bar-track {
      height: 8px; border-radius: 999px; background: #eef1f7; overflow: hidden;
    }
    .bar-fill {
      height: 100%; border-radius: 999px; background: var(--blue);
      transition: width 0.6s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .bar-fill.ink { background: var(--ink); }
    .bar-fill.bad { background: var(--bad); }
    .bar-fill.muted { background: #98a2b3; }
    .bar-fill.ok { background: var(--ok); }

    /* Section Cards & Tables */
    .sec-card {
      background: var(--surface); border-radius: 18px; overflow: hidden;
      box-shadow: 0 1px 2px rgba(11, 13, 18, 0.04), 0 10px 28px rgba(11, 13, 18, 0.03);
      margin-bottom: 22px;
    }
    .sec-head {
      padding: 20px 24px; border-bottom: 1px solid #eef0f5;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 14px;
    }
    .sec-head h2 {
      font-size: 1rem; font-weight: 600; letter-spacing: -0.02em;
    }
    .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
    .search {
      padding: 7px 12px; border-radius: 7px; border: 1px solid #d5dae4;
      font-family: var(--mono); font-size: 0.76rem; width: 210px;
      outline: none; transition: border-color 0.18s;
    }
    .search:focus { border-color: var(--blue); }
    .filter-btn {
      padding: 6px 11px; border-radius: 999px; border: 1px solid var(--border);
      background: #fff; color: var(--muted); font-size: 0.74rem; font-weight: 500;
      cursor: pointer; transition: all 0.16s;
    }
    .filter-btn:hover { color: var(--ink); border-color: #cbd2df; }
    .filter-btn.active {
      background: var(--ink); color: #fff; border-color: var(--ink);
    }

    .tbl-scroll { overflow-x: auto; }
    table { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
    th, td {
      padding: 13px 18px; text-align: left;
      border-bottom: 1px solid #f0f2f7; white-space: nowrap;
    }
    th {
      font-family: var(--mono); font-size: 0.66rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: 0.06em;
      color: var(--muted); background: #fafbfd;
    }
    tbody tr { transition: background 0.14s; }
    tbody tr:hover { background: #f8faff; }
    tbody tr:last-child td { border-bottom: 0; }
    code { font-family: var(--mono); font-size: 0.78rem; color: var(--blue); }
    .mono { font-family: var(--mono); font-size: 0.78rem; color: var(--ink-2); }
    .link {
      color: var(--blue); font-weight: 500; cursor: pointer;
    }
    .link:hover { text-decoration: underline; }

    .pill {
      display: inline-flex; align-items: center; gap: 5px;
      padding: 3px 9px; border-radius: 999px;
      font-family: var(--mono); font-size: 0.66rem; font-weight: 600;
      background: #f2f4f8; color: var(--ink-2);
    }
    .pill.bad { background: var(--bad-bg); color: var(--bad); }
    .pill.ok { background: var(--ok-bg); color: var(--ok); }
    .pill.warn { background: var(--warn-bg); color: var(--warn); }
    .pill.blue { background: var(--blue-soft); color: var(--blue); }
    .empty { padding: 28px 24px; color: var(--muted); font-size: 0.88rem; }

    /* Slide-over Audit Drawer */
    .drawer-bg {
      position: fixed; inset: 0; z-index: 120;
      background: rgba(11, 13, 18, 0.42);
      backdrop-filter: blur(4px);
      display: none; justify-content: flex-end;
    }
    .drawer-bg.open { display: flex; }
    .drawer {
      width: min(640px, 100vw); height: 100%;
      background: #fff; box-shadow: -16px 0 50px rgba(11, 13, 18, 0.16);
      display: flex; flex-direction: column;
    }
    .drawer-h {
      padding: 18px 22px; border-bottom: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }
    .drawer-h h3 { font-family: var(--mono); font-size: 0.92rem; }
    .drawer-b { padding: 18px 22px; overflow-y: auto; flex: 1; }
    .drawer-b pre {
      background: #0b0d12; color: #dbe4ff; border-radius: 12px;
      padding: 16px; overflow-x: auto; font-family: var(--mono);
      font-size: 0.74rem; line-height: 1.6;
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-in">
      <div class="brand-grp">
        <a class="brand" href="/">
          <svg width="24" height="24" viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <path d="M5.5 4h5.4v24H5.5V4Z" fill="#0b0d12"/>
            <path d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z" fill="#0b0d12"/>
            <path d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z" fill="#0b4bff"/>
          </svg>
          kavel
        </a>
        <span class="db-chip">
          <i class="db-dot"></i>
          <span id="db-name">data/kavel.db</span>
        </span>
      </div>
      <div class="nav-actions">
        <a class="btn hide-sm" href="/">Home</a>
        <a class="btn" href="/docs">Docs</a>
        <a class="btn hide-sm" href="/api/report">JSON</a>
        <button class="btn primary" id="refresh-btn" type="button">Refresh</button>
      </div>
    </div>
  </header>

  <main class="wrap">
    <div class="page-head">
      <div>
        <h1>Kavel Dashboard</h1>
        <p>
          Live Base Mainnet Uniswap v2 tracking, deterministic labels, and Brier skill.
          Probabilities &amp; evidence only — not financial advice.
        </p>
      </div>
      <div class="updated" id="updated-at">Loading…</div>
    </div>

    <section class="kpi-grid" id="kpis"></section>

    <section class="charts-grid">
      <div class="panel">
        <div class="panel-h">
          <h2>Pair Pipeline</h2>
          <span>By status</span>
        </div>
        <div class="bar-list" id="chart-pipeline"></div>
      </div>

      <div class="panel">
        <div class="panel-h">
          <h2>Label Triggers</h2>
          <span>24h outcomes</span>
        </div>
        <div class="bar-list" id="chart-reasons"></div>
      </div>

      <div class="panel">
        <div class="panel-h">
          <h2>Brier Comparison</h2>
          <span>Lower is better</span>
        </div>
        <div class="bar-list" id="chart-brier"></div>
      </div>
    </section>

    <section class="sec-card">
      <div class="sec-head">
        <h2>Miner Scores</h2>
        <span class="mono" style="color:var(--muted)">
          Gates: ≥50 resolved · ≥80% coverage
        </span>
      </div>
      <div class="tbl-scroll" id="scores"></div>
    </section>

    <section class="sec-card">
      <div class="sec-head">
        <h2>Batches &amp; Audit Bundles</h2>
        <span class="mono" id="batch-count" style="color:var(--muted)">—</span>
      </div>
      <div class="tbl-scroll" id="batches"></div>
    </section>

    <section class="sec-card">
      <div class="sec-head">
        <h2>Recent Base Mainnet Pairs</h2>
        <div class="controls">
          <input
            type="search"
            id="pair-search"
            class="search"
            placeholder="Search token / reason…"
            aria-label="Search pairs"
          />
          <button type="button" class="filter-btn active" data-f="all">All</button>
          <button type="button" class="filter-btn" data-f="snapshot_ready">Ready</button>
          <button type="button" class="filter-btn" data-f="batched">Batched</button>
          <button type="button" class="filter-btn" data-f="intake_failed">Failed</button>
          <button type="button" class="filter-btn" data-f="pending">Pending</button>
        </div>
      </div>
      <div class="tbl-scroll" id="pairs"></div>
    </section>
  </main>

  <div class="drawer-bg" id="drawer-bg" role="dialog" aria-modal="true">
    <div class="drawer">
      <div class="drawer-h">
        <h3 id="drawer-title">Audit bundle</h3>
        <div style="display:flex; gap:8px;">
          <button type="button" class="btn" id="drawer-copy">Copy JSON</button>
          <button type="button" class="btn primary" id="drawer-close">Close</button>
        </div>
      </div>
      <div class="drawer-b">
        <pre id="drawer-pre">{}</pre>
      </div>
    </div>
  </div>

<script>
const shortAddr = (s) => s && s.length > 14 ? `${s.slice(0, 8)}…${s.slice(-6)}` : (s || '—');
const pct = (v) => v === null || v === undefined ? '—' : `${(Number(v) * 100).toFixed(1)}%`;
const num = (v) => v === null || v === undefined ? '—' : Number(v).toFixed(4);
const wethFmt = (wei) => wei ? `${(Number(wei) / 1e18).toFixed(2)} WETH` : '—';

let allPairs = [];
let activeFilter = 'all';

function renderBars(elId, rows) {
  const max = Math.max(1, ...rows.map(r => r.max ?? r.val));
  document.getElementById(elId).innerHTML = rows.map(r => {
    const w = Math.max(r.val > 0 ? 3 : 0, Math.min(100, (r.val / max) * 100));
    return `<div class="bar-row">
      <div class="bar-meta"><span>${r.label}</span><code>${r.text}</code></div>
      <div class="bar-track">
        <div class="bar-fill ${r.cls || ''}" style="width:${w.toFixed(1)}%"></div>
      </div>
    </div>`;
  }).join('');
}

function renderPairs() {
  const q = document.getElementById('pair-search').value.trim().toLowerCase();
  const rows = allPairs.filter(p => {
    if (activeFilter !== 'all' && p.status !== activeFilter) return false;
    if (!q) return true;
    return [p.token_address, p.pair_address, p.intake_reason, p.status]
      .some(x => String(x || '').toLowerCase().includes(q));
  });

  if (!rows.length) {
    document.getElementById('pairs').innerHTML =
      '<div class="empty">No pairs match the current filter.</div>';
    return;
  }

  document.getElementById('pairs').innerHTML = `<table><thead><tr>
    <th>Token</th><th>Pair</th><th>Liquidity</th><th>Created</th>
    <th>Snapshot</th><th>Status</th><th>Label</th><th>Reason</th>
  </tr></thead><tbody>${rows.map(p => {
    const statusCls = p.status === 'intake_failed'
      ? 'bad'
      : p.status === 'batched'
        ? 'blue'
        : p.status === 'snapshot_ready'
          ? 'ok'
          : 'warn';
    const lbl = p.label === null || p.label === undefined
      ? '<span class="mono">—</span>'
      : p.label === 1
        ? '<span class="pill bad">1 · bad</span>'
        : '<span class="pill ok">0 · ok</span>';
    return `<tr>
      <td><code>${shortAddr(p.token_address)}</code></td>
      <td><code>${shortAddr(p.pair_address)}</code></td>
      <td class="mono">${wethFmt(p.snapshot_weth_wei)}</td>
      <td class="mono">${p.created_block}</td>
      <td class="mono">${p.snapshot_block}</td>
      <td><span class="pill ${statusCls}">${p.status}</span></td>
      <td>${lbl}</td>
      <td class="mono">${p.intake_reason || '—'}</td>
    </tr>`;
  }).join('')}</tbody></table>`;
}

const drawerBg = document.getElementById('drawer-bg');
async function inspectBatch(id) {
  document.getElementById('drawer-title').textContent = `Audit · ${id}`;
  document.getElementById('drawer-pre').textContent = 'Loading…';
  drawerBg.classList.add('open');
  const res = await fetch(`/api/batches/${encodeURIComponent(id)}`);
  const data = await res.json();
  document.getElementById('drawer-pre').textContent = JSON.stringify(data, null, 2);
}
document.getElementById('drawer-close').addEventListener('click', () => {
  drawerBg.classList.remove('open');
});
drawerBg.addEventListener('click', (e) => {
  if (e.target === drawerBg) drawerBg.classList.remove('open');
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') drawerBg.classList.remove('open');
});
document.getElementById('drawer-copy').addEventListener('click', (e) => {
  const txt = document.getElementById('drawer-pre').textContent;
  navigator.clipboard.writeText(txt).then(() => {
    e.target.textContent = 'Copied ✓';
    setTimeout(() => e.target.textContent = 'Copy JSON', 1400);
  });
});

document.getElementById('pair-search').addEventListener('input', renderPairs);
document.querySelectorAll('.filter-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    activeFilter = btn.dataset.f;
    renderPairs();
  });
});
document.getElementById('refresh-btn').addEventListener('click', load);

async function load() {
  const [report, scores, batches, pairs] = await Promise.all([
    fetch('/api/report').then(r => r.json()),
    fetch('/api/scores').then(r => r.json()),
    fetch('/api/batches').then(r => r.json()),
    fetch('/api/pairs?limit=100').then(r => r.json()),
  ]);
  const st = report.pairs_by_status || {};
  const lr = report.label_reasons || {};
  allPairs = pairs;

  document.getElementById('db-name').textContent = `data/${report.db_name || 'kavel.db'}`;
  document.getElementById('updated-at').textContent =
    `Updated ${new Date().toLocaleTimeString()}`;

  document.getElementById('kpis').innerHTML = [
    { l: 'Pairs Tracked', v: (report.pairs_total ?? 0).toLocaleString(),
      s: 'Base Mainnet', lead: true },
    { l: 'Snapshot Ready', v: (st.snapshot_ready ?? 0).toLocaleString(),
      s: `${st.batched ?? 0} already batched` },
    { l: 'Intake Failed', v: (st.intake_failed ?? 0).toLocaleString(),
      s: 'Filtered pre-batch' },
    { l: 'Resolved Labels', v: (report.resolved_labels ?? 0).toLocaleString(),
      s: `${report.bad_labels ?? 0} bad outcomes` },
    { l: 'Rule Brier', v: num(report.avg_rule_baseline_brier),
      s: `vs ${num(report.avg_base_rate_brier)} base` },
    { l: 'Max Funder Share', v: pct(report.max_largest_funder_share),
      s: 'Batch concentration' },
  ].map(c => `<div class="kpi ${c.lead ? 'lead' : ''}">
    <div class="kpi-l">${c.l}</div>
    <div class="kpi-v">${c.v}</div>
    <div class="kpi-s">${c.s}</div>
  </div>`).join('');

  const totalP = Math.max(1, report.pairs_total || 1);
  renderBars('chart-pipeline', [
    { label: 'Snapshot ready', val: st.snapshot_ready ?? 0, max: totalP,
      text: `${st.snapshot_ready ?? 0}`, cls: '' },
    { label: 'Intake failed', val: st.intake_failed ?? 0, max: totalP,
      text: `${st.intake_failed ?? 0}`, cls: 'bad' },
    { label: 'Batched', val: st.batched ?? 0, max: totalP,
      text: `${st.batched ?? 0}`, cls: 'ink' },
    { label: 'Pending', val: st.pending ?? 0, max: totalP,
      text: `${st.pending ?? 0}`, cls: 'muted' },
  ]);

  const totalR = Math.max(1, report.resolved_labels || 1);
  renderBars('chart-reasons', [
    { label: 'Liquidity pull (≥80% burn)', val: lr.liquidity_pull ?? 0, max: totalR,
      text: `${lr.liquidity_pull ?? 0}`, cls: 'bad' },
    { label: 'Insider dump (≥80% sold)', val: lr.insider_dump ?? 0, max: totalR,
      text: `${lr.insider_dump ?? 0}`, cls: 'ink' },
    { label: 'Sell trap (<50% return)', val: lr.sell_trap ?? 0, max: totalR,
      text: `${lr.sell_trap ?? 0}`, cls: 'muted' },
  ]);

  const minerB = report.avg_miner_brier ?? 0;
  const ruleB = report.avg_rule_baseline_brier ?? 0;
  const baseB = report.avg_base_rate_brier ?? 0;
  const maxB = Math.max(0.25, minerB, ruleB, baseB);
  renderBars('chart-brier', [
    { label: 'Miner average', val: minerB, max: maxB,
      text: num(report.avg_miner_brier), cls: '' },
    { label: 'Rule baseline', val: ruleB, max: maxB,
      text: num(report.avg_rule_baseline_brier), cls: 'ink' },
    { label: 'Base rate', val: baseB, max: maxB,
      text: num(report.avg_base_rate_brier), cls: 'muted' },
  ]);

  document.getElementById('scores').innerHTML = !scores.length
    ? '<div class="empty">No miner scores recorded yet.</div>'
    : `<table><thead><tr>
        <th>Batch</th><th>Miner Hotkey</th><th>Resolved</th><th>Coverage</th>
        <th>Miner Brier</th><th>Reference</th><th>Skill</th><th>Gate</th>
      </tr></thead><tbody>${scores.map(s => {
        const cleanSkill = Math.abs(Number(s.skill || 0)) < 1e-12 ? 0 : Number(s.skill);
        const eligible = (s.resolved_count >= 50) && (Number(s.coverage) >= 0.8);
        return `<tr>
          <td class="mono">${s.batch_id}</td>
          <td><code>${shortAddr(s.hotkey)}</code></td>
          <td class="mono">${s.resolved_count}</td>
          <td class="mono">${pct(s.coverage)}</td>
          <td class="mono">${num(s.miner_brier)}</td>
          <td class="mono">${num(s.reference_brier)}</td>
          <td class="mono">${cleanSkill.toFixed(4)}</td>
          <td><span class="pill ${eligible ? 'ok' : 'warn'}">
            ${eligible ? 'eligible' : 'below gate'}</span></td>
        </tr>`;
      }).join('')}</tbody></table>`;

  document.getElementById('batch-count').textContent = `${batches.length} total`;
  document.getElementById('batches').innerHTML = !batches.length
    ? '<div class="empty">No batches recorded yet.</div>'
    : `<table><thead><tr>
        <th>Batch</th><th>Status</th><th>Selection Block</th>
        <th>Horizon Block</th><th>Largest Funder</th><th>Audit</th>
      </tr></thead><tbody>${batches.map(b => `<tr>
        <td class="mono">${b.batch_id}</td>
        <td><span class="pill ${b.status === 'resolved' ? 'ok' : 'blue'}">
          ${b.status}</span></td>
        <td class="mono">${b.selection_block}</td>
        <td class="mono">${b.horizon_block}</td>
        <td class="mono">${pct(b.largest_funder_share)}</td>
        <td>
          <span class="link" onclick="inspectBatch('${b.batch_id}')">Inspect</span> ·
          <a class="link" href="/api/batches/${b.batch_id}">JSON</a>
        </td>
      </tr>`).join('')}</tbody></table>`;

  renderPairs();
}
load();
</script>
</body>
</html>
"""
