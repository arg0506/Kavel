"""Detailed Kavel protocol documentation HTML page served at /docs."""

from __future__ import annotations

_DOCS_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="theme-color" content="#ffffff" />
  <title>Documentation — Kavel Protocol</title>
  <meta
    name="description"
    content="Complete technical documentation and system diagrams for Kavel:
 Base Mainnet Uniswap v2 tracking, Foundry Anvil fork simulation, bt.http_auth
 commit-reveal, Brier scoring, SQLite schema, and API reference."
  />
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
      --bg: #ffffff;
      --bg-soft: #f6f7fa;
      --bg-grid: #fafbfe;
      --ink: #0b0d12;
      --ink-2: #2f3542;
      --muted: #667085;
      --line: #e4e8f0;
      --line-strong: #cdd4e2;
      --blue: #0b4bff;
      --blue-soft: #eef3ff;
      --blue-mid: #cddaff;
      --green-bg: #ecfdf3;
      --green-bd: #abefc6;
      --green-tx: #067647;
      --warn-bg: #fff8eb;
      --warn-bd: #f5d08a;
      --warn-tx: #7a4b00;
      --red-bg: #fef3f2;
      --red-bd: #fecdca;
      --red-tx: #b42318;
      --font: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
    }
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; }
    body {
      font-family: var(--font);
      background: var(--bg);
      color: var(--ink);
      -webkit-font-smoothing: antialiased;
      line-height: 1.6;
    }
    a { color: inherit; text-decoration: none; }

    /* Top Nav */
    .nav {
      position: sticky; top: 0; z-index: 80;
      background: rgba(255, 255, 255, 0.94);
      backdrop-filter: blur(12px);
      border-bottom: 1px solid var(--line);
      padding: 13px 28px;
    }
    .nav-in {
      max-width: 1320px; margin: 0 auto;
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
    }
    .brand {
      display: inline-flex; align-items: center; gap: 9px;
      font-size: 1.14rem; font-weight: 700; letter-spacing: -0.04em;
    }
    .brand-tag {
      font-family: var(--mono); font-size: 0.66rem; font-weight: 600;
      color: var(--blue); background: var(--blue-soft);
      padding: 2px 8px; border-radius: 999px; margin-left: 2px;
    }
    .nav-right { display: flex; align-items: center; gap: 8px; }
    .nav-link {
      font-size: 0.84rem; font-weight: 500; color: var(--muted); padding: 7px 12px;
      border-radius: 7px; transition: color 0.16s, background 0.16s;
    }
    .nav-link:hover { color: var(--ink); background: var(--bg-soft); }
    .btn {
      padding: 8px 16px; border-radius: 7px; font-size: 0.82rem; font-weight: 600;
      background: var(--ink); color: #fff; transition: background 0.18s;
    }
    .btn:hover { background: var(--blue); }

    /* Shell */
    .shell {
      max-width: 1320px; margin: 0 auto; padding: 36px 28px 104px;
      display: grid; grid-template-columns: 244px minmax(0, 1fr); gap: 56px;
      align-items: start;
    }
    @media (max-width: 960px) {
      .shell { grid-template-columns: 1fr; gap: 28px; padding: 24px 18px 72px; }
      .toc {
        position: static !important;
        border-bottom: 1px solid var(--line);
        padding-bottom: 18px;
      }
      .nav-right .nav-hide { display: none; }
    }

    /* Sticky Sidebar TOC */
    .toc { position: sticky; top: 86px; max-height: calc(100vh - 108px); overflow: auto; }
    .toc-group {
      font-family: var(--mono); font-size: 0.64rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted);
      margin: 18px 0 6px; padding-left: 12px;
    }
    .toc-group:first-child { margin-top: 0; }
    .toc a {
      display: block; padding: 5px 12px;
      border-left: 2px solid transparent; border-radius: 0 6px 6px 0;
      font-size: 0.84rem; color: var(--muted);
      transition: color 0.14s, border-color 0.14s, background 0.14s;
    }
    .toc a:hover { color: var(--ink); }
    .toc a.active {
      color: var(--blue); border-left-color: var(--blue);
      background: var(--blue-soft); font-weight: 500;
    }
    .toc-meta {
      margin-top: 22px; padding: 12px; border-radius: 10px;
      background: var(--bg-soft); border: 1px solid var(--line);
      font-size: 0.76rem; color: var(--muted); line-height: 1.5;
    }
    .toc-meta strong { color: var(--ink); display: block; margin-bottom: 4px; }

    /* Prose */
    .doc { max-width: 900px; min-width: 0; }
    .doc-eyebrow {
      font-family: var(--mono); font-size: 0.7rem; font-weight: 600;
      letter-spacing: 0.08em; text-transform: uppercase; color: var(--blue);
      margin-bottom: 10px;
    }
    .doc h1 {
      font-size: clamp(2rem, 3.6vw, 2.75rem); font-weight: 600;
      letter-spacing: -0.038em; line-height: 1.08; margin-bottom: 14px;
    }
    .lead {
      font-size: 1.03rem; line-height: 1.65; color: var(--muted);
      padding-bottom: 24px;
    }
    .quick-stats {
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;
      padding: 18px 0 30px; border-bottom: 1px solid var(--line);
    }
    @media (max-width: 640px) { .quick-stats { grid-template-columns: 1fr 1fr; } }
    .qs {
      padding: 14px 16px; border-radius: 11px;
      background: var(--bg-soft); border: 1px solid var(--line);
    }
    .qs span {
      display: block; font-family: var(--mono); font-size: 0.65rem;
      text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted);
      margin-bottom: 4px;
    }
    .qs strong { font-size: 0.98rem; font-weight: 600; color: var(--ink); }

    .sec { padding-top: 52px; scroll-margin-top: 84px; }
    .sec-kicker {
      font-family: var(--mono); font-size: 0.66rem; font-weight: 600;
      text-transform: uppercase; letter-spacing: 0.08em; color: var(--blue);
      margin-bottom: 6px;
    }
    .sec h2 {
      font-size: 1.52rem; font-weight: 600; letter-spacing: -0.03em;
      margin-bottom: 12px; color: var(--ink);
    }
    .sec h3 {
      font-size: 1.04rem; font-weight: 600; margin: 24px 0 8px;
      color: var(--ink);
    }
    .sec p { font-size: 0.94rem; color: var(--ink-2); margin-bottom: 14px; }
    .sec ul {
      margin: 8px 0 16px 20px; font-size: 0.93rem; color: var(--ink-2);
      display: grid; gap: 7px;
    }
    .sec code {
      font-family: var(--mono); font-size: 0.81em;
      background: #f1f4f9; color: var(--ink); padding: 2px 6px; border-radius: 5px;
      border: 1px solid #e6eaf2;
    }

    /* Callouts */
    .callout {
      margin: 18px 0; padding: 15px 18px; border-radius: 12px;
      background: var(--blue-soft); border: 1px solid var(--blue-mid);
      font-size: 0.88rem; color: #112a7a;
    }
    .callout.warn {
      background: var(--warn-bg); border-color: var(--warn-bd); color: var(--warn-tx);
    }
    .callout strong { font-weight: 600; }

    /* System Diagram Cards */
    .diag-card {
      margin: 22px 0; border-radius: 14px;
      border: 1px solid var(--line);
      background: var(--bg);
      overflow: hidden;
      box-shadow: 0 1px 2px rgba(11, 13, 18, 0.03);
    }
    .diag-head {
      padding: 11px 16px;
      border-bottom: 1px solid var(--line);
      background: #fafbfd;
      display: flex; align-items: center; justify-content: space-between; gap: 12px;
    }
    .diag-title {
      display: flex; align-items: center; gap: 10px;
      font-size: 0.8rem; font-weight: 600; color: var(--ink);
    }
    .diag-badge {
      font-family: var(--mono); font-size: 0.63rem; font-weight: 600;
      letter-spacing: 0.06em; text-transform: uppercase;
      color: var(--blue); background: var(--blue-soft);
      padding: 2px 7px; border-radius: 999px;
    }
    .expand-btn {
      padding: 4px 10px; border-radius: 6px;
      border: 1px solid var(--line-strong); background: #fff;
      font-family: var(--mono); font-size: 0.66rem; font-weight: 500;
      color: var(--ink-2); cursor: pointer;
      transition: border-color 0.15s, color 0.15s, background 0.15s;
    }
    .expand-btn:hover {
      border-color: var(--blue); color: var(--blue); background: var(--blue-soft);
    }
    .diag-canvas {
      overflow-x: auto;
      padding: 18px 16px 14px;
      background-color: var(--bg-grid);
      background-image:
        radial-gradient(rgba(11, 13, 18, 0.075) 1px, transparent 1px);
      background-size: 18px 18px;
    }
    .diag-canvas svg {
      display: block; width: 100%; height: auto; min-width: 720px;
    }
    .diag-canvas svg text {
      font-family: var(--font);
    }
    .diag-canvas svg .m {
      font-family: var(--mono);
    }
    .diag-cap {
      padding: 10px 16px;
      border-top: 1px solid var(--line);
      font-size: 0.78rem; color: var(--muted);
      background: #fff;
    }

    /* Fullscreen Diagram Lightbox */
    .lightbox {
      position: fixed; inset: 0; z-index: 200;
      background: rgba(11, 13, 18, 0.72);
      backdrop-filter: blur(6px);
      display: none; align-items: center; justify-content: center;
      padding: 24px;
    }
    .lightbox.open { display: flex; }
    .lb-panel {
      width: min(1240px, 100%); max-height: 92vh;
      background: #fff; border-radius: 16px; overflow: hidden;
      display: flex; flex-direction: column;
      box-shadow: 0 24px 64px rgba(11, 13, 18, 0.32);
    }
    .lb-head {
      padding: 14px 20px; border-bottom: 1px solid var(--line);
      display: flex; align-items: center; justify-content: space-between;
      font-size: 0.9rem; font-weight: 600;
    }
    .lb-close {
      padding: 6px 12px; border-radius: 7px; border: 1px solid var(--line-strong);
      background: #fff; color: var(--ink); font-family: var(--mono);
      font-size: 0.72rem; cursor: pointer;
    }
    .lb-close:hover { background: var(--bg-soft); }
    .lb-body {
      padding: 24px; overflow: auto;
      background-color: var(--bg-grid);
      background-image: radial-gradient(rgba(11, 13, 18, 0.08) 1px, transparent 1px);
      background-size: 18px 18px;
    }
    .lb-body svg { width: 100%; min-width: 780px; height: auto; display: block; }

    /* Card Grids */
    .grid-3 {
      margin: 18px 0; display: grid;
      grid-template-columns: repeat(3, 1fr); gap: 12px;
    }
    @media (max-width: 700px) { .grid-3 { grid-template-columns: 1fr; } }
    .card {
      padding: 16px; border-radius: 12px;
      background: var(--bg-soft); border: 1px solid var(--line);
    }
    .card span {
      display: block; font-family: var(--mono); font-size: 0.64rem;
      font-weight: 600; color: var(--blue); text-transform: uppercase;
      letter-spacing: 0.06em; margin-bottom: 6px;
    }
    .card strong { display: block; font-size: 0.92rem; margin-bottom: 4px; }
    .card p { font-size: 0.82rem; color: var(--muted); margin: 0; line-height: 1.5; }

    /* Tables */
    .tbl-wrap {
      margin: 18px 0; overflow-x: auto;
      border: 1px solid var(--line); border-radius: 12px;
    }
    table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
    th, td {
      padding: 11px 14px; text-align: left;
      border-bottom: 1px solid #eef0f5; vertical-align: top;
    }
    th {
      font-family: var(--mono); font-size: 0.66rem; text-transform: uppercase;
      letter-spacing: 0.06em; color: var(--muted); background: #fafbfd;
    }
    tr:last-child td { border-bottom: 0; }
    .method {
      display: inline-block; padding: 2px 7px; border-radius: 5px;
      font-family: var(--mono); font-size: 0.68rem; font-weight: 600;
      background: var(--blue-soft); color: var(--blue);
    }
    .method.post { background: var(--green-bg); color: var(--green-tx); }
    .pill {
      display: inline-block; padding: 2px 8px; border-radius: 999px;
      font-family: var(--mono); font-size: 0.66rem; font-weight: 600;
    }
    .pill.crit { background: var(--red-bg); color: var(--red-tx); }
    .pill.warn { background: var(--warn-bg); color: var(--warn-tx); }
    .pill.ok { background: var(--green-bg); color: var(--green-tx); }
    .pill.info { background: var(--blue-soft); color: var(--blue); }

    /* Code blocks with copy */
    .code-wrap {
      margin: 16px 0; border-radius: 12px; overflow: hidden;
      background: #0b0d12; color: #e6ecf8;
    }
    .code-bar {
      padding: 9px 14px; border-bottom: 1px solid rgba(255, 255, 255, 0.08);
      display: flex; align-items: center; justify-content: space-between;
      font-family: var(--mono); font-size: 0.68rem; color: rgba(255, 255, 255, 0.56);
    }
    .copy-btn {
      padding: 3px 9px; border-radius: 5px; border: 1px solid rgba(255, 255, 255, 0.2);
      background: transparent; color: #e6ecf8; font-family: var(--mono);
      font-size: 0.66rem; cursor: pointer; transition: background 0.15s;
    }
    .copy-btn:hover { background: rgba(11, 75, 255, 0.45); border-color: #6c9bff; }
    .code-wrap pre {
      padding: 16px; overflow-x: auto; font-family: var(--mono);
      font-size: 0.78rem; line-height: 1.65;
    }

    /* Formula card */
    .formula {
      margin: 16px 0; padding: 16px 20px; border-radius: 12px;
      background: var(--bg-soft); border-left: 3px solid var(--blue);
      font-family: var(--mono); font-size: 0.83rem; color: var(--ink);
      line-height: 1.8; overflow-x: auto;
    }

    .doc-foot {
      margin-top: 64px; padding-top: 24px; border-top: 1px solid var(--line);
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px;
      font-size: 0.82rem; color: var(--muted);
    }
  </style>
</head>
<body>
  <header class="nav">
    <div class="nav-in">
      <a href="/" class="brand">
        <svg width="24" height="24" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <path d="M5.5 4h5.4v24H5.5V4Z" fill="#0b0d12"/>
          <path d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z" fill="#0b0d12"/>
          <path d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z" fill="#0b4bff"/>
        </svg>
        kavel
        <span class="brand-tag">DOCS</span>
      </a>
      <div class="nav-right">
        <a href="/" class="nav-link nav-hide">Home</a>
        <a href="/api/docs" class="nav-link nav-hide">Swagger</a>
        <a href="/llms.txt" class="nav-link nav-hide">llms.txt</a>
        <a href="/dashboard" class="btn">Dashboard</a>
      </div>
    </div>
  </header>

  <div class="shell">
    <aside class="toc" aria-label="Documentation navigation">
      <div class="toc-group">Architecture</div>
      <a href="#overview" class="active">Overview</a>
      <a href="#architecture">System Architecture</a>
      <a href="#lifecycle">Lifecycle &amp; Timing</a>
      <a href="#labels">Deterministic Labels</a>
      <a href="#data-model">SQLite Data Model</a>
      <div class="toc-group">Protocol</div>
      <a href="#commit-reveal">Commit-Reveal Sequence</a>
      <a href="#scoring">Brier Scoring &amp; Taper</a>
      <a href="#security">Anti-Sybil &amp; Threats</a>
      <div class="toc-group">Developers</div>
      <a href="#api">HTTP API Reference</a>
      <a href="#config">Configuration</a>
      <a href="#quickstart">CLI &amp; Quickstart</a>
      <a href="#status">Real Data Status</a>
      <div class="toc-meta">
        <strong>Interactive Diagrams</strong>
        6 vector system diagrams are embedded inline. Click <em>Expand</em> on any
        figure to inspect full-screen.
      </div>
    </aside>

    <article class="doc">
      <div class="doc-eyebrow">Protocol Specification · v0.1 · Base Mainnet + Bittensor 11</div>
      <h1>Kavel Technical Documentation</h1>
      <p class="lead">
        Kavel is a Bittensor 11 forecasting subnet that produces calibrated 24-hour rug
        and unsellability probabilities for newly launched Base Mainnet WETH pairs —
        anchored to pinned on-chain blocks and verified deterministically via Foundry
        Anvil forks.
      </p>

      <div class="quick-stats">
        <div class="qs"><span>Target Chain</span><strong>Base (ID 8453)</strong></div>
        <div class="qs"><span>Snapshot Profile</span><strong>+450 blks (~15m)</strong></div>
        <div class="qs"><span>Horizon Window</span><strong>+43,200 blks (24h)</strong></div>
        <div class="qs"><span>Scoring Rule</span><strong>Proper Brier</strong></div>
      </div>

      <!-- OVERVIEW -->
      <section class="sec" id="overview">
        <div class="sec-kicker">01 · Foundation</div>
        <h2>Overview</h2>
        <p>
          Unlike subjective human moderation or opaque token scanners, Kavel runs a
          <strong>proper-scoring forecasting market without wagering</strong>: miners
          emit a probability <code>p ∈ [0, 1]</code> once a pair reaches snapshot age,
          commit it cryptographically, and are scored against objective on-chain events
          24 hours later.
        </p>
        <div class="callout">
          <strong>Important boundary:</strong> Kavel outputs probabilistic forecasts and
          deterministic on-chain evidence only — <em>not financial advice</em>. A high
          risk score reflects historical similarity to bad outcomes, not proof of intent.
        </div>
        <h3>Core Stack</h3>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr><th>Layer</th><th>Technology</th><th>Role in Kavel</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>Incentive Network</td>
                <td><img src="/static/logos/bittensor.svg" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:8px;"/>
                  <strong>Bittensor 11</strong></td>
                <td>SR25519 <code>bt.http_auth</code>, <code>bt.set_weights</code>,
                  subnet registration</td>
              </tr>
              <tr>
                <td>Source Chain</td>
                <td><img src="/static/logos/base.png" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:8px;"/>
                  <strong>Base Mainnet</strong></td>
                <td>Chain ID <code>8453</code> (~2s blocks, Ethereum L2)</td>
              </tr>
              <tr>
                <td>DEX Factory</td>
                <td><img src="/static/logo-uniswap.webp" alt="Uniswap" height="18"
                  style="vertical-align:middle;"/></td>
                <td>Uniswap v2 <code>0x8909…eC6</code> (Aerodrome v2 hook ready)</td>
              </tr>
              <tr>
                <td>Fork Simulator</td>
                <td><img src="/static/logos/foundry.png" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:8px;"/>
                  <strong>Foundry Anvil</strong></td>
                <td>Pinned-block round-trip buy/sell intake &amp; checkpoints</td>
              </tr>
              <tr>
                <td>Runtime &amp; API</td>
                <td><img src="/static/logos/python.svg" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:6px;"/>
                  <img src="/static/logos/fastapi.svg" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:8px;"/>
                  <strong>Python + FastAPI</strong></td>
                <td>Collector, validator, miner, Risk API v1, docs &amp; dashboard</td>
              </tr>
              <tr>
                <td>Persistence</td>
                <td><img src="/static/logos/sqlite.svg" alt="" width="18" height="18"
                  style="vertical-align:middle; margin-right:8px;"/>
                  <strong>SQLite (WAL)</strong></td>
                <td><code>data/kavel.db</code> audit log &amp; miner commit store</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- FIGURE 1: SYSTEM ARCHITECTURE -->
      <section class="sec" id="architecture">
        <div class="sec-kicker">02 · Topology</div>
        <h2>System Architecture</h2>
        <p>
          Kavel cleanly separates on-chain data collection, deterministic Anvil
          simulation, Bittensor commit-reveal forecasting, and the read-only B2B/public
          API plane. Every prediction and label can be replayed offline from the stored
          block numbers and SQLite audit bundle.
        </p>

        <figure class="diag-card" data-diag-title="Figure 1 — End-to-End System Architecture">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 1</span>
              <span>End-to-End System Architecture</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 410" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="Kavel end-to-end four-layer system architecture diagram">
              <defs>
                <marker id="arr-ink" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#475467"/>
                </marker>
                <marker id="arr-blue" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#0b4bff"/>
                </marker>
              </defs>

              <!-- Layer 1: On-Chain Source -->
              <rect x="18" y="18" width="824" height="74" rx="12"
                fill="#ffffff" stroke="#dce2ee" stroke-dasharray="4 3"/>
              <text x="32" y="37" class="m" font-size="9.5" font-weight="600"
                fill="#667085">LAYER 1 · ON-CHAIN DATA SOURCE (BASE MAINNET · 8453)</text>

              <rect x="34" y="47" width="196" height="34" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="132" y="68" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">Uniswap v2 Factory</text>

              <rect x="248" y="47" width="196" height="34" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="346" y="68" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">Aerodrome v2 (hook ready)</text>

              <rect x="462" y="47" width="176" height="34" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="550" y="68" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">WETH Pair Contracts</text>

              <rect x="656" y="47" width="170" height="34" rx="8"
                fill="#eef3ff" stroke="#99b5ff"/>
              <text x="741" y="68" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b4bff">Archive / RPC Node</text>

              <!-- Arrows Layer 1 -> Layer 2 -->
              <line x1="132" y1="81" x2="132" y2="122" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>
              <text x="140" y="106" class="m" font-size="9" fill="#667085">PairCreated</text>
              <line x1="550" y1="81" x2="550" y2="122" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>
              <text x="558" y="106" class="m" font-size="9" fill="#667085">Burn / Swap logs</text>
              <line x1="741" y1="81" x2="365" y2="122" stroke="#0b4bff" stroke-width="1.3"
                stroke-dasharray="4 3" marker-end="url(#arr-blue)"/>
              <text x="615" y="103" class="m" font-size="8.5" fill="#0b4bff">pinned fork</text>

              <!-- Layer 2: Validator & Collector Plane -->
              <rect x="18" y="114" width="824" height="96" rx="12"
                fill="#ffffff" stroke="#dce2ee"/>
              <text x="32" y="133" class="m" font-size="9.5" font-weight="600"
                fill="#0b4bff">LAYER 2 · COLLECTOR, SIMULATOR &amp; VALIDATOR NODE</text>

              <rect x="34" y="144" width="144" height="52" rx="9"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="106" y="166" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">EventScanner</text>
              <text x="106" y="182" text-anchor="middle" class="m" font-size="9"
                fill="#667085">≥1 WETH · funder</text>

              <line x1="178" y1="170" x2="206" y2="170" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>

              <rect x="208" y="144" width="150" height="52" rx="9"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="283" y="166" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">Foundry Anvil</text>
              <text x="283" y="182" text-anchor="middle" class="m" font-size="9"
                fill="#667085">intake + 1/6/24h</text>

              <line x1="358" y1="170" x2="386" y2="170" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>

              <rect x="388" y="144" width="150" height="52" rx="9"
                fill="#eef3ff" stroke="#85a8ff"/>
              <text x="463" y="166" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">Batch Sampler</text>
              <text x="463" y="182" text-anchor="middle" class="m" font-size="9"
                fill="#0b4bff">keccak256 + dedup</text>

              <line x1="538" y1="170" x2="566" y2="170" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>

              <rect x="568" y="144" width="124" height="52" rx="9"
                fill="#0b0d12" stroke="#0b0d12"/>
              <text x="630" y="166" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#ffffff">Validator</text>
              <text x="630" y="182" text-anchor="middle" class="m" font-size="9"
                fill="#9db7ff">Brier + Sybil</text>

              <line x1="692" y1="170" x2="714" y2="170" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-ink)"/>

              <rect x="716" y="144" width="110" height="52" rx="9"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="771" y="166" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b0d12">SQLite WAL</text>
              <text x="771" y="182" text-anchor="middle" class="m" font-size="9"
                fill="#667085">kavel.db</text>

              <!-- Arrows Layer 2 <-> Layer 3 -->
              <line x1="608" y1="196" x2="360" y2="246" stroke="#0b4bff" stroke-width="1.5"
                marker-end="url(#arr-blue)" marker-start="url(#arr-blue)"/>
              <text x="412" y="229" class="m" font-size="8.8" fill="#0b4bff">
                SR25519 bt.http_auth (/commit, /reveal)</text>
              <line x1="652" y1="196" x2="652" y2="246" stroke="#0b4bff" stroke-width="1.5"
                marker-end="url(#arr-blue)"/>
              <text x="662" y="229" class="m" font-size="8.8" fill="#0b4bff">set_weights</text>

              <!-- Layer 3: Bittensor 11 Network -->
              <rect x="18" y="242" width="824" height="68" rx="12"
                fill="#f8faff" stroke="#c7d6ff"/>
              <text x="32" y="260" class="m" font-size="9.5" font-weight="600"
                fill="#0b4bff">LAYER 3 · BITTENSOR 11 SUBNET PLANE</text>

              <rect x="34" y="269" width="160" height="32" rx="7"
                fill="#ffffff" stroke="#cddaff"/>
              <text x="114" y="289" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">Miner · neutral / rule</text>

              <rect x="208" y="269" width="168" height="32" rx="7"
                fill="#ffffff" stroke="#cddaff"/>
              <text x="292" y="289" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">Miner · ML model</text>

              <rect x="390" y="269" width="142" height="32" rx="7"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="461" y="289" text-anchor="middle" class="m" font-size="10"
                fill="#2f3542">miner_state.db</text>

              <rect x="556" y="269" width="146" height="32" rx="7"
                fill="#0b4bff" stroke="#0b4bff"/>
              <text x="629" y="289" text-anchor="middle" font-size="11" font-weight="600"
                fill="#ffffff">Subtensor Weights</text>

              <rect x="716" y="269" width="110" height="32" rx="7"
                fill="#fff8eb" stroke="#f5d08a"/>
              <text x="771" y="289" text-anchor="middle" class="m" font-size="10"
                font-weight="600" fill="#7a4b00">burn_uid = 0</text>

              <!-- Arrow Layer 2/3 -> Layer 4 -->
              <line x1="771" y1="196" x2="771" y2="332" stroke="#475467" stroke-width="1.3"
                stroke-dasharray="4 3" marker-end="url(#arr-ink)"/>

              <!-- Layer 4: Product & Audit API -->
              <rect x="18" y="330" width="824" height="64" rx="12"
                fill="#ffffff" stroke="#dce2ee"/>
              <text x="32" y="348" class="m" font-size="9.5" font-weight="600"
                fill="#667085">LAYER 4 · FASTAPI PRODUCT, AUDIT &amp; WEB SURFACE</text>

              <rect x="34" y="356" width="188" height="28" rx="6"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="128" y="374" text-anchor="middle" class="m" font-size="10"
                fill="#0b0d12">/api/v1/risk/{addr}</text>

              <rect x="234" y="356" width="176" height="28" rx="6"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="322" y="374" text-anchor="middle" class="m" font-size="10"
                fill="#0b0d12">/api/v1/track-record</text>

              <rect x="422" y="356" width="136" height="28" rx="6"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="490" y="374" text-anchor="middle" class="m" font-size="10"
                fill="#0b0d12">/api/batches/{id}</text>

              <rect x="570" y="356" width="130" height="28" rx="6"
                fill="#eef3ff" stroke="#99b5ff"/>
              <text x="635" y="374" text-anchor="middle" class="m" font-size="10"
                font-weight="600" fill="#0b4bff">/dashboard</text>

              <rect x="712" y="356" width="114" height="28" rx="6"
                fill="#0b0d12" stroke="#0b0d12"/>
              <text x="769" y="374" text-anchor="middle" class="m" font-size="10"
                fill="#ffffff">/#check · /docs</text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            Read-only FastAPI endpoints serve straight from SQLite WAL storage without
            blocking scanner, Anvil simulation, or validator weight commits.
          </figcaption>
        </figure>
      </section>

      <!-- FIGURE 2: LIFECYCLE & TIMING -->
      <section class="sec" id="lifecycle">
        <div class="sec-kicker">03 · Time &amp; Anchoring</div>
        <h2>Lifecycle &amp; Hash-Jittered Checkpoints</h2>
        <p>
          Every tracked pair advances strictly by Base block number (~2 seconds/block).
          Anchoring both snapshot state and post-launch resolution to immutable block
          hashes stops look-ahead bias and allows any third party to reproduce verdicts.
        </p>

        <figure class="diag-card"
          data-diag-title="Figure 2 — Block Lifecycle &amp; Jittered Checkpoints">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 2</span>
              <span>Block-Anchored Lifecycle &amp; ±300 Block Jitter Bands</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 225" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="Timeline of Base block milestones and jittered checkpoints">
              <!-- Main axis -->
              <line x1="48" y1="108" x2="812" y2="108" stroke="#0b0d12" stroke-width="2.5"/>
              <polygon points="812,102 826,108 812,114" fill="#0b0d12"/>

              <!-- Active forecasting window bar -->
              <rect x="176" y="102" width="528" height="12" rx="6"
                fill="#0b4bff" fill-opacity="0.16"/>

              <!-- Jitter bands around 1h, 6h, 24h -->
              <rect x="380" y="92" width="52" height="32" rx="6"
                fill="#0b4bff" fill-opacity="0.18" stroke="#0b4bff" stroke-dasharray="3 2"/>
              <rect x="526" y="92" width="52" height="32" rx="6"
                fill="#0b4bff" fill-opacity="0.18" stroke="#0b4bff" stroke-dasharray="3 2"/>
              <rect x="678" y="92" width="52" height="32" rx="6"
                fill="#0b4bff" fill-opacity="0.18" stroke="#0b4bff" stroke-dasharray="3 2"/>

              <!-- Node 1: T+0 -->
              <circle cx="72" cy="108" r="8" fill="#0b0d12"/>
              <text x="72" y="72" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">PairCreated</text>
              <text x="72" y="87" text-anchor="middle" class="m" font-size="9.5"
                fill="#667085">T + 0</text>
              <text x="72" y="142" text-anchor="middle" font-size="10" fill="#475467">
                Index WETH</text>
              <text x="72" y="156" text-anchor="middle" font-size="10" fill="#475467">
                pair &amp; deployer</text>

              <!-- Node 2: Snapshot -->
              <circle cx="176" cy="108" r="8" fill="#0b4bff"/>
              <text x="176" y="56" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b4bff">Snapshot</text>
              <text x="176" y="71" text-anchor="middle" class="m" font-size="9.5"
                fill="#0b4bff">+450 blks (~15m)</text>
              <text x="176" y="85" text-anchor="middle" class="m" font-size="8.5"
                fill="#667085">fast: +90 (~3m)</text>
              <text x="176" y="142" text-anchor="middle" font-size="10" fill="#475467">
                ≥1 WETH reserve</text>
              <text x="176" y="156" text-anchor="middle" font-size="10" fill="#475467">
                Anvil intake gate</text>

              <!-- Node 3: Commit close -->
              <circle cx="288" cy="108" r="7" fill="#0b0d12"/>
              <text x="288" y="72" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">Commit Close</text>
              <text x="288" y="87" text-anchor="middle" class="m" font-size="9.5"
                fill="#667085">+10m (fast: +3m)</text>
              <text x="288" y="142" text-anchor="middle" font-size="10" fill="#475467">
                SHA-256 digests</text>
              <text x="288" y="156" text-anchor="middle" font-size="10" fill="#475467">
                sealed &amp; revealed</text>

              <!-- Node 4: 1h Checkpoint -->
              <circle cx="406" cy="108" r="6.5" fill="#0b4bff"/>
              <text x="406" y="64" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">1h Probe</text>
              <text x="406" y="79" text-anchor="middle" class="m" font-size="9"
                fill="#0b4bff">+1,800 ±300</text>
              <text x="406" y="142" text-anchor="middle" font-size="9.5" fill="#667085">
                Anvil round-trip</text>

              <!-- Node 5: 6h Checkpoint -->
              <circle cx="552" cy="108" r="6.5" fill="#0b4bff"/>
              <text x="552" y="64" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">6h Probe</text>
              <text x="552" y="79" text-anchor="middle" class="m" font-size="9"
                fill="#0b4bff">+10,800 ±300</text>
              <text x="552" y="142" text-anchor="middle" font-size="9.5" fill="#667085">
                Anvil round-trip</text>

              <!-- Node 6: 24h Horizon -->
              <circle cx="704" cy="108" r="8" fill="#0b0d12"/>
              <text x="704" y="56" text-anchor="middle" font-size="11" font-weight="600"
                fill="#0b0d12">Horizon (24h)</text>
              <text x="704" y="71" text-anchor="middle" class="m" font-size="9"
                fill="#0b4bff">+43,200 ±300</text>
              <text x="704" y="85" text-anchor="middle" class="m" font-size="8.5"
                fill="#667085">final label</text>
              <text x="704" y="142" text-anchor="middle" font-size="10" fill="#475467">
                Burn + Insider</text>
              <text x="704" y="156" text-anchor="middle" font-size="10" fill="#475467">
                + Final Anvil</text>

              <!-- Node 7: Score -->
              <circle cx="792" cy="108" r="7" fill="#067647"/>
              <text x="792" y="72" text-anchor="middle" font-size="11" font-weight="600"
                fill="#067647">Score</text>
              <text x="792" y="87" text-anchor="middle" class="m" font-size="9"
                fill="#067647">set_weights</text>

              <!-- Legend -->
              <rect x="240" y="182" width="380" height="28" rx="7"
                fill="#f6f7fa" stroke="#e4e8f0"/>
              <rect x="256" y="191" width="16" height="10" rx="2"
                fill="#0b4bff" fill-opacity="0.18" stroke="#0b4bff" stroke-dasharray="2 2"/>
              <text x="279" y="200" class="m" font-size="9.2" fill="#2f3542">
                SHA-256(selection_block_hash | pair | offset) jitter band (±300 blocks)
              </text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            Deterministic jitter derived from <code>selection_block_hash</code> prevents
            attackers from temporarily disabling sell traps at fixed checkpoint blocks.
          </figcaption>
        </figure>

        <div class="grid-3">
          <div class="card">
            <span>Standard Profile</span>
            <strong>+450 blks (~15m)</strong>
            <p>Default mode tuned for held-token wallet warnings and 15m → 24h survival.</p>
          </div>
          <div class="card">
            <span>Fast Profile</span>
            <strong>+90 blks (~3m)</strong>
            <p>Optional <code>SNAPSHOT_PROFILE=fast</code> with a 3-minute commit window.</p>
          </div>
          <div class="card">
            <span>Block Granularity</span>
            <strong>~2s / Base Block</strong>
            <p>43,200 blocks correspond to roughly 24 hours on Base Mainnet (ID 8453).</p>
          </div>
        </div>
      </section>

      <!-- FIGURE 3: LABEL DECISION TREE -->
      <section class="sec" id="labels">
        <div class="sec-kicker">04 · Ground Truth</div>
        <h2>Deterministic 24-Hour Labels</h2>
        <p>
          A token is labeled <code>1</code> (bad) if <strong>any</strong> of three
          objective on-chain rules fire between <code>snapshot_block</code> and
          <code>horizon_block</code>. Active honeypots caught at intake never enter
          scoring batches.
        </p>

        <figure class="diag-card" data-diag-title="Figure 3 — Deterministic Label Decision Tree">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 3</span>
              <span>Intake Gate &amp; Deterministic 3-Rule Label Flow</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 300" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="Decision tree for intake filtering and three deterministic label rules">
              <defs>
                <marker id="arr-d" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#475467"/>
                </marker>
                <marker id="arr-r" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#b42318"/>
                </marker>
                <marker id="arr-g" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#067647"/>
                </marker>
              </defs>

              <!-- Start node -->
              <rect x="24" y="108" width="150" height="58" rx="10"
                fill="#0b0d12"/>
              <text x="99" y="133" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#ffffff">Snapshot Pair</text>
              <text x="99" y="150" text-anchor="middle" class="m" font-size="9"
                fill="#9db7ff">≥1 WETH @ block</text>

              <!-- Intake gate -->
              <line x1="174" y1="137" x2="210" y2="137" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-d)"/>
              <rect x="212" y="104" width="152" height="66" rx="10"
                fill="#eef3ff" stroke="#0b4bff" stroke-width="1.5"/>
              <text x="288" y="129" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#0b4bff">Anvil Intake Gate</text>
              <text x="288" y="146" text-anchor="middle" class="m" font-size="9"
                fill="#112a7a">buy → sell round-trip</text>
              <text x="288" y="160" text-anchor="middle" class="m" font-size="8.5"
                fill="#475467">fresh wallet @ snapshot</text>

              <!-- Fail branch down -->
              <line x1="288" y1="170" x2="288" y2="226" stroke="#b42318" stroke-width="1.5"
                marker-end="url(#arr-r)"/>
              <text x="296" y="203" class="m" font-size="9" font-weight="600"
                fill="#b42318">revert / tax</text>
              <rect x="206" y="228" width="164" height="50" rx="9"
                fill="#fef3f2" stroke="#fecdca"/>
              <text x="288" y="250" text-anchor="middle" class="m" font-size="10.5"
                font-weight="600" fill="#b42318">intake_failed</text>
              <text x="288" y="266" text-anchor="middle" font-size="9.5" fill="#7a271a">
                Excluded from batches</text>

              <!-- Pass splits to 3 rules -->
              <path d="M 364 137 L 392 137 L 392 52 L 420 52" fill="none"
                stroke="#475467" stroke-width="1.5" marker-end="url(#arr-d)"/>
              <line x1="364" y1="137" x2="420" y2="137" stroke="#475467" stroke-width="1.5"
                marker-end="url(#arr-d)"/>
              <path d="M 392 137 L 392 222 L 420 222" fill="none"
                stroke="#475467" stroke-width="1.5" marker-end="url(#arr-d)"/>
              <text x="378" y="128" class="m" font-size="8.5" font-weight="600"
                fill="#067647">PASS</text>

              <!-- Rule A -->
              <rect x="422" y="20" width="218" height="64" rx="10"
                fill="#ffffff" stroke="#cdd4e2"/>
              <text x="436" y="42" class="m" font-size="8.8" font-weight="600"
                fill="#0b4bff">RULE A · LIQUIDITY PULL</text>
              <text x="436" y="60" font-size="11" font-weight="600" fill="#0b0d12">
                LP Burn ≥ 80% snapshot WETH</text>
              <text x="436" y="74" class="m" font-size="8.6" fill="#667085">
                5,000-blk chunked eth_getLogs</text>

              <!-- Rule B -->
              <rect x="422" y="105" width="218" height="64" rx="10"
                fill="#ffffff" stroke="#cdd4e2"/>
              <text x="436" y="127" class="m" font-size="8.8" font-weight="600"
                fill="#0b4bff">RULE B · SELL TRAP</text>
              <text x="436" y="145" font-size="11" font-weight="600" fill="#0b0d12">
                Round-trip reverts / &lt; 50% back</text>
              <text x="436" y="159" class="m" font-size="8.6" fill="#667085">
                Jittered Anvil @ 1h, 6h, 24h</text>

              <!-- Rule C -->
              <rect x="422" y="190" width="218" height="64" rx="10"
                fill="#ffffff" stroke="#cdd4e2"/>
              <text x="436" y="212" class="m" font-size="8.8" font-weight="600"
                fill="#0b4bff">RULE C · INSIDER DUMP</text>
              <text x="436" y="230" font-size="11" font-weight="600" fill="#0b0d12">
                Deployer/funder sell ≥ 80% WETH</text>
              <text x="436" y="244" class="m" font-size="8.6" fill="#667085">
                Swap outflows traced to graph</text>

              <!-- OR gate -->
              <path d="M 640 52 L 664 52 L 664 137 L 680 137" fill="none"
                stroke="#475467" stroke-width="1.5"/>
              <line x1="640" y1="137" x2="680" y2="137" stroke="#475467" stroke-width="1.5"/>
              <path d="M 640 222 L 664 222 L 664 137" fill="none"
                stroke="#475467" stroke-width="1.5"/>

              <circle cx="696" cy="137" r="18" fill="#0b0d12"/>
              <text x="696" y="141" text-anchor="middle" class="m" font-size="10"
                font-weight="600" fill="#ffffff">OR</text>

              <!-- Outcomes -->
              <path d="M 714 130 L 738 88 L 750 88" fill="none"
                stroke="#b42318" stroke-width="1.6" marker-end="url(#arr-r)"/>
              <text x="726" y="92" class="m" font-size="8.5" font-weight="600"
                fill="#b42318">ANY</text>
              <rect x="752" y="60" width="90" height="54" rx="9"
                fill="#fef3f2" stroke="#fecdca" stroke-width="1.5"/>
              <text x="797" y="84" text-anchor="middle" class="m" font-size="12"
                font-weight="700" fill="#b42318">label = 1</text>
              <text x="797" y="100" text-anchor="middle" font-size="9.5"
                fill="#7a271a">Bad / Rug</text>

              <path d="M 714 144 L 738 188 L 750 188" fill="none"
                stroke="#067647" stroke-width="1.6" marker-end="url(#arr-g)"/>
              <text x="723" y="182" class="m" font-size="8.5" font-weight="600"
                fill="#067647">NONE</text>
              <rect x="752" y="160" width="90" height="54" rx="9"
                fill="#ecfdf3" stroke="#abefc6" stroke-width="1.5"/>
              <text x="797" y="184" text-anchor="middle" class="m" font-size="12"
                font-weight="700" fill="#067647">label = 0</text>
              <text x="797" y="200" text-anchor="middle" font-size="9.5"
                fill="#067647">Survived</text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            Every rule stores structured JSON evidence inside <code>labels.evidence_json</code>
            and maps directly to <code>/api/v1/risk/{address}</code> reason tags.
          </figcaption>
        </figure>
      </section>

      <!-- FIGURE 4: DATA MODEL -->
      <section class="sec" id="data-model">
        <div class="sec-kicker">05 · Persistence</div>
        <h2>SQLite (WAL) Data Model</h2>
        <p>
          All state lives in a single WAL-mode SQLite database (<code>data/kavel.db</code>)
          defined in <code>kavel/db/schema.py</code>, with strict foreign-key integrity
          so every score traces back to its exact batch, commits, reveals, and labels.
        </p>

        <figure class="diag-card"
          data-diag-title="Figure 4 — SQLite WAL Entity-Relationship Diagram">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 4</span>
              <span>Audit Database Entity-Relationship Diagram</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 326" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="SQLite entity relationship diagram for Kavel tables">
              <!-- Connectors -->
              <line x1="208" y1="74" x2="292" y2="74" stroke="#667085" stroke-width="1.3"/>
              <text x="242" y="68" class="m" font-size="8.5" fill="#667085">1:N</text>

              <line x1="118" y1="136" x2="118" y2="188" stroke="#667085" stroke-width="1.3"/>
              <text x="125" y="166" class="m" font-size="8.5" fill="#667085">1:1</text>

              <line x1="208" y1="108" x2="292" y2="196" stroke="#0b4bff" stroke-width="1.3"/>

              <line x1="472" y1="224" x2="554" y2="74" stroke="#0b4bff" stroke-width="1.3"/>
              <line x1="472" y1="224" x2="554" y2="156" stroke="#0b4bff" stroke-width="1.3"/>
              <line x1="472" y1="224" x2="554" y2="236" stroke="#0b4bff" stroke-width="1.3"/>
              <line x1="472" y1="258" x2="554" y2="294" stroke="#067647" stroke-width="1.3"/>
              <line x1="382" y1="168" x2="382" y2="132" stroke="#0b4bff" stroke-width="1.3"
                stroke-dasharray="3 2"/>

              <!-- Table: pairs -->
              <rect x="28" y="22" width="180" height="114" rx="8" fill="#fff" stroke="#0b0d12"/>
              <rect x="28" y="22" width="180" height="26" rx="8" fill="#0b0d12"/>
              <text x="40" y="39" class="m" font-size="10.5" font-weight="600" fill="#fff">
                pairs</text>
              <text x="40" y="64" class="m" font-size="9" fill="#0b4bff">PK pair_address</text>
              <text x="40" y="80" class="m" font-size="9" fill="#2f3542">token_address</text>
              <text x="40" y="96" class="m" font-size="9" fill="#2f3542">deployer, funder</text>
              <text x="40" y="112" class="m" font-size="9" fill="#2f3542">snapshot_block/weth</text>
              <text x="40" y="128" class="m" font-size="9" fill="#667085">
                status, intake_reason</text>

              <!-- Table: intake_simulations -->
              <rect x="292" y="22" width="184" height="108" rx="8" fill="#fff" stroke="#cdd4e2"/>
              <rect x="292" y="22" width="184" height="26" rx="8" fill="#f6f7fa"/>
              <text x="304" y="39" class="m" font-size="10" font-weight="600" fill="#0b0d12">
                intake_simulations</text>
              <text x="304" y="64" class="m" font-size="9" fill="#0b4bff">PK id (auto)</text>
              <text x="304" y="80" class="m" font-size="9" fill="#475467">FK pair_address</text>
              <text x="304" y="96" class="m" font-size="9" fill="#2f3542">passed, buy/sell_ok</text>
              <text x="304" y="112" class="m" font-size="9" fill="#2f3542">
                weth_in/out, tax_ratio</text>

              <!-- Table: labels -->
              <rect x="28" y="188" width="180" height="114" rx="8" fill="#fff" stroke="#abefc6"/>
              <rect x="28" y="188" width="180" height="26" rx="8" fill="#ecfdf3"/>
              <text x="40" y="205" class="m" font-size="10.5" font-weight="600" fill="#067647">
                labels</text>
              <text x="40" y="230" class="m" font-size="9" fill="#067647">PK/FK pair_address</text>
              <text x="40" y="246" class="m" font-size="9" fill="#2f3542">label ∈ {0, 1}</text>
              <text x="40" y="262" class="m" font-size="9" fill="#2f3542">liquidity_pull</text>
              <text x="40" y="278" class="m" font-size="9" fill="#2f3542">
                sell_trap, insider_dump</text>
              <text x="40" y="294" class="m" font-size="9" fill="#667085">evidence_json</text>

              <!-- Table: batches -->
              <rect x="292" y="168" width="180" height="118" rx="8" fill="#fff" stroke="#0b4bff"/>
              <rect x="292" y="168" width="180" height="26" rx="8" fill="#0b4bff"/>
              <text x="304" y="185" class="m" font-size="10.5" font-weight="600" fill="#fff">
                batches</text>
              <text x="304" y="210" class="m" font-size="9" fill="#0b4bff">PK batch_id</text>
              <text x="304" y="226" class="m" font-size="9" fill="#2f3542">
                selection_block/hash</text>
              <text x="304" y="242" class="m" font-size="9" fill="#2f3542">commit_close_at</text>
              <text x="304" y="258" class="m" font-size="9" fill="#2f3542">horizon_block</text>
              <text x="304" y="274" class="m" font-size="9" fill="#667085">
                largest_funder_share</text>

              <!-- Right stack of batch children -->
              <rect x="554" y="22" width="276" height="62" rx="8" fill="#fff" stroke="#cdd4e2"/>
              <rect x="554" y="22" width="276" height="22" rx="8" fill="#f6f7fa"/>
              <text x="566" y="37" class="m" font-size="9.8" font-weight="600" fill="#0b0d12">
                batch_tokens</text>
              <text x="566" y="57" class="m" font-size="8.9" fill="#475467">
                PK (batch_id, token_address) · FK pair_address</text>
              <text x="566" y="72" class="m" font-size="8.8" fill="#667085">
                snapshot_block, excluded, exclude_reason</text>

              <rect x="554" y="100" width="276" height="62" rx="8" fill="#fff" stroke="#cdd4e2"/>
              <rect x="554" y="100" width="276" height="22" rx="8" fill="#f6f7fa"/>
              <text x="566" y="115" class="m" font-size="9.8" font-weight="600" fill="#0b0d12">
                commits &amp; reveals</text>
              <text x="566" y="135" class="m" font-size="8.9" fill="#475467">
                PK (batch_id, hotkey) · commit_hash</text>
              <text x="566" y="150" class="m" font-size="8.8" fill="#667085">
                salt, probabilities_json, verified</text>

              <rect x="554" y="178" width="276" height="60" rx="8" fill="#fff" stroke="#cdd4e2"/>
              <rect x="554" y="178" width="276" height="22" rx="8" fill="#f6f7fa"/>
              <text x="566" y="193" class="m" font-size="9.8" font-weight="600" fill="#0b0d12">
                baseline_predictions</text>
              <text x="566" y="213" class="m" font-size="8.9" fill="#475467">
                PK (batch_id, token_address, model_name)</text>
              <text x="566" y="228" class="m" font-size="8.8" fill="#667085">
                probability, features_json</text>

              <rect x="554" y="254" width="276" height="58" rx="8" fill="#fff" stroke="#abefc6"/>
              <rect x="554" y="254" width="276" height="22" rx="8" fill="#ecfdf3"/>
              <text x="566" y="269" class="m" font-size="9.8" font-weight="600" fill="#067647">
                scores</text>
              <text x="566" y="288" class="m" font-size="8.9" fill="#2f3542">
                PK (batch_id, hotkey) · miner_brier, skill</text>
              <text x="566" y="302" class="m" font-size="8.8" fill="#667085">
                reference_brier, coverage, resolved_count</text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            <code>PRAGMA foreign_keys = ON</code> and <code>journal_mode = WAL</code> are
            enabled automatically by <code>kavel.db.Store</code>. A separate
            <code>meta</code> key-value table tracks <code>last_scanned_block</code>.
          </figcaption>
        </figure>
      </section>

      <!-- FIGURE 5: COMMIT-REVEAL SEQUENCE -->
      <section class="sec" id="commit-reveal">
        <div class="sec-kicker">06 · Cryptography</div>
        <h2>Commit-Reveal Protocol</h2>
        <p>
          Validators query miners over SR25519-signed HTTP using Bittensor 11
          <code>bt.http_auth</code> (<code>expected_crypto_type=bt.CRYPTO_SR25519</code>).
          Commits bind the forecast to both the miner hotkey and batch ID, eliminating
          copy-trading and retroactive editing.
        </p>

        <div class="formula">
          commit_hash = sha256(batch_id || "|" || hotkey || "|" || salt || "|" || probs_json)
        </div>

        <figure class="diag-card" data-diag-title="Figure 5 — SR25519 Commit-Reveal Sequence">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 5</span>
              <span>SR25519 Commit-Reveal &amp; Settlement Sequence</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 356" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="Sequence diagram of commit-reveal interaction">
              <defs>
                <marker id="sq-b" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#0b4bff"/>
                </marker>
                <marker id="sq-k" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#0b0d12"/>
                </marker>
                <marker id="sq-g" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#067647"/>
                </marker>
              </defs>

              <!-- Lifeline headers -->
              <rect x="44" y="16" width="144" height="34" rx="8" fill="#0b0d12"/>
              <text x="116" y="37" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#fff">Validator</text>
              <line x1="116" y1="50" x2="116" y2="338" stroke="#cdd4e2" stroke-dasharray="4 4"/>

              <rect x="266" y="16" width="144" height="34" rx="8" fill="#0b4bff"/>
              <text x="338" y="37" text-anchor="middle" font-size="11.5" font-weight="600"
                fill="#fff">Miner (HTTP)</text>
              <line x1="338" y1="50" x2="338" y2="338" stroke="#cdd4e2" stroke-dasharray="4 4"/>

              <rect x="488" y="16" width="144" height="34" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="560" y="37" text-anchor="middle" class="m" font-size="10.5"
                font-weight="600" fill="#0b0d12">miner_state.db</text>
              <line x1="560" y1="50" x2="560" y2="338" stroke="#cdd4e2" stroke-dasharray="4 4"/>

              <rect x="702" y="16" width="132" height="34" rx="8"
                fill="#ecfdf3" stroke="#abefc6"/>
              <text x="768" y="37" text-anchor="middle" font-size="11" font-weight="600"
                fill="#067647">Subtensor</text>
              <line x1="768" y1="50" x2="768" y2="338" stroke="#cdd4e2" stroke-dasharray="4 4"/>

              <!-- Step 1 -->
              <line x1="116" y1="84" x2="334" y2="84" stroke="#0b4bff" stroke-width="1.6"
                marker-end="url(#sq-b)"/>
              <text x="130" y="77" class="m" font-size="9.2" fill="#0b4bff">
                1. POST /commit (SR25519 signed: batch_id, tokens)</text>

              <!-- Step 2 -->
              <line x1="338" y1="120" x2="556" y2="120" stroke="#0b0d12" stroke-width="1.5"
                marker-end="url(#sq-k)"/>
              <text x="352" y="113" class="m" font-size="9" fill="#2f3542">
                2. Save salt + probs_json</text>

              <!-- Step 3 -->
              <line x1="338" y1="156" x2="120" y2="156" stroke="#0b0d12" stroke-width="1.5"
                stroke-dasharray="5 3" marker-end="url(#sq-k)"/>
              <text x="148" y="149" class="m" font-size="9" fill="#2f3542">
                3. Return sha256 digest</text>

              <!-- Seal bar -->
              <rect x="64" y="176" width="328" height="26" rx="6"
                fill="#fff8eb" stroke="#f5d08a"/>
              <text x="228" y="193" text-anchor="middle" class="m" font-size="9.2"
                font-weight="600" fill="#7a4b00">
                BATCH SEALED · wait until commit_close_at</text>

              <!-- Step 4 -->
              <line x1="116" y1="226" x2="334" y2="226" stroke="#0b4bff" stroke-width="1.6"
                marker-end="url(#sq-b)"/>
              <text x="138" y="219" class="m" font-size="9.2" fill="#0b4bff">
                4. POST /reveal (SR25519 signed: batch_id)</text>

              <!-- Step 5 -->
              <line x1="560" y1="254" x2="342" y2="254" stroke="#0b0d12" stroke-width="1.3"
                stroke-dasharray="4 3" marker-end="url(#sq-k)"/>
              <text x="364" y="248" class="m" font-size="8.8" fill="#667085">
                5. Read committed salt</text>

              <!-- Step 6 -->
              <line x1="338" y1="282" x2="120" y2="282" stroke="#0b0d12" stroke-width="1.5"
                stroke-dasharray="5 3" marker-end="url(#sq-k)"/>
              <text x="130" y="275" class="m" font-size="9" fill="#2f3542">
                6. Return salt + probs (bad hash → 0.50)</text>

              <!-- Step 7 -->
              <line x1="116" y1="318" x2="764" y2="318" stroke="#067647" stroke-width="1.8"
                marker-end="url(#sq-g)"/>
              <text x="258" y="311" class="m" font-size="9.2" font-weight="600"
                fill="#067647">
                7. After +43,200 blks: bt.set_weights(netuid, weights, uids=…)</text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            Miners persist salts in <code>--state-db</code> so restarts during the commit
            window never lose a reveal. Unsigned calls fail with HTTP <code>401</code>.
          </figcaption>
        </figure>
      </section>

      <!-- FIGURE 6: SCORING & EMISSION TAPER -->
      <section class="sec" id="scoring">
        <div class="sec-kicker">07 · Incentives</div>
        <h2>Brier Scoring &amp; Emission Taper</h2>
        <p>
          Proper Brier scoring guarantees miners maximize expected reward by reporting
          honest, well-calibrated probabilities. When a batch shows high funder
          concentration or zero eligible skill, emissions taper directly to
          <code>burn_uid = 0</code>.
        </p>

        <div class="formula">
          brier(p, y)     = (p - y)^2 &nbsp;&nbsp;|&nbsp;&nbsp; missing reveal = 0.50<br/>
          reference_brier = min(base_rate_brier[smoothing=1.0], rule_baseline_brier)<br/>
          skill           = 0 if (ref - miner) &lt; 1e-12 else max(0, ref - miner)
        </div>

        <figure class="diag-card" data-diag-title="Figure 6 — Scoring Funnel &amp; Emission Taper">
          <div class="diag-head">
            <div class="diag-title">
              <span class="diag-badge">Figure 6</span>
              <span>Eligibility Funnel &amp; Funder Concentration Emission Taper</span>
            </div>
            <button type="button" class="expand-btn">Expand ⤢</button>
          </div>
          <div class="diag-canvas">
            <svg viewBox="0 0 860 278" xmlns="http://www.w3.org/2000/svg" role="img"
              aria-label="Scoring funnel and funder concentration taper curve">
              <defs>
                <marker id="sc-a" viewBox="0 0 10 10" refX="8" refY="5"
                  markerWidth="6" markerHeight="6" orient="auto">
                  <path d="M 0 1 L 10 5 L 0 9 z" fill="#475467"/>
                </marker>
              </defs>

              <!-- Left Panel: Scoring Funnel -->
              <text x="26" y="30" class="m" font-size="9.5" font-weight="600"
                fill="#0b4bff">A · ELIGIBILITY &amp; ANTI-SYBIL PIPELINE</text>

              <rect x="26" y="46" width="346" height="40" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="40" y="65" font-size="11" font-weight="600" fill="#0b0d12">
                1. Eligibility Gates</text>
              <text x="40" y="79" class="m" font-size="8.8" fill="#667085">
                resolved_count ≥ 50  ·  coverage ≥ 80%</text>

              <line x1="199" y1="86" x2="199" y2="104" stroke="#475467" stroke-width="1.4"
                marker-end="url(#sc-a)"/>

              <rect x="26" y="106" width="346" height="40" rx="8"
                fill="#eef3ff" stroke="#99b5ff"/>
              <text x="40" y="125" font-size="11" font-weight="600" fill="#0b0d12">
                2. Beat Reference Baseline</text>
              <text x="40" y="139" class="m" font-size="8.8" fill="#0b4bff">
                skill = max(0, min(base_rate, rule) - miner)</text>

              <line x1="199" y1="146" x2="199" y2="164" stroke="#475467" stroke-width="1.4"
                marker-end="url(#sc-a)"/>

              <rect x="26" y="166" width="346" height="40" rx="8"
                fill="#f6f7fa" stroke="#cdd4e2"/>
              <text x="40" y="185" font-size="11" font-weight="600" fill="#0b0d12">
                3. Near-Duplicate Sybil Cluster</text>
              <text x="40" y="199" class="m" font-size="8.8" fill="#667085">
                MAE ≤ 0.005  OR  (n ≥ 8, r ≥ 0.995, MAE ≤ 0.04)</text>

              <line x1="199" y1="206" x2="199" y2="224" stroke="#475467" stroke-width="1.4"
                marker-end="url(#sc-a)"/>

              <rect x="26" y="226" width="346" height="36" rx="8" fill="#0b0d12"/>
              <text x="199" y="248" text-anchor="middle" class="m" font-size="9.6"
                font-weight="600" fill="#ffffff">
                weight × emission_scale  →  remainder to burn_uid=0</text>

              <!-- Right Panel: Taper Chart -->
              <text x="424" y="30" class="m" font-size="9.5" font-weight="600"
                fill="#0b4bff">B · FUNDER CONCENTRATION TAPER CURVE</text>

              <rect x="424" y="46" width="414" height="216" rx="10"
                fill="#ffffff" stroke="#e4e8f0"/>

              <!-- Shaded zones (plot x: 476..806 = 330px for 0..100%; y: 78..218 = 140px) -->
              <rect x="476" y="78" width="66" height="140" fill="#ecfdf3"/>
              <rect x="542" y="78" width="99" height="140" fill="#fff8eb"/>
              <rect x="641" y="78" width="165" height="140" fill="#fef3f2"/>

              <!-- Zone labels -->
              <text x="509" y="94" text-anchor="middle" class="m" font-size="7.8"
                font-weight="600" fill="#067647">HEALTHY</text>
              <text x="591" y="94" text-anchor="middle" class="m" font-size="7.8"
                font-weight="600" fill="#7a4b00">TAPER</text>
              <text x="723" y="94" text-anchor="middle" class="m" font-size="7.8"
                font-weight="600" fill="#b42318">QUARANTINED</text>

              <!-- Grid & Axes -->
              <line x1="476" y1="218" x2="806" y2="218" stroke="#0b0d12" stroke-width="1.3"/>
              <line x1="476" y1="78" x2="476" y2="218" stroke="#0b0d12" stroke-width="1.3"/>
              <line x1="476" y1="148" x2="806" y2="148" stroke="#dce2ee" stroke-dasharray="3 3"/>

              <!-- Y labels -->
              <text x="468" y="82" text-anchor="end" class="m" font-size="9" fill="#475467">
                1.0×</text>
              <text x="468" y="151" text-anchor="end" class="m" font-size="9" fill="#475467">
                0.5×</text>
              <text x="468" y="221" text-anchor="end" class="m" font-size="9" fill="#475467">
                0.0×</text>

              <!-- X labels -->
              <text x="476" y="234" text-anchor="middle" class="m" font-size="9" fill="#475467">
                0%</text>
              <text x="542" y="234" text-anchor="middle" class="m" font-size="9" fill="#067647">
                20%</text>
              <text x="641" y="234" text-anchor="middle" class="m" font-size="9" fill="#b42318">
                50%</text>
              <text x="806" y="234" text-anchor="middle" class="m" font-size="9" fill="#475467">
                100%</text>
              <text x="641" y="250" text-anchor="middle" class="m" font-size="8.6" fill="#667085">
                largest_funder_share</text>

              <!-- Piecewise Taper Line -->
              <polyline points="476,78 542,78 641,218 806,218"
                fill="none" stroke="#0b4bff" stroke-width="2.8" stroke-linejoin="round"/>

              <!-- Live base-001 point (9.1% => 476 + 30 = 506, y = 78) -->
              <circle cx="506" cy="78" r="5.5" fill="#067647" stroke="#fff" stroke-width="2"/>
              <line x1="506" y1="84" x2="506" y2="122" stroke="#067647" stroke-dasharray="2 2"/>
              <rect x="484" y="122" width="106" height="22" rx="5"
                fill="#0b0d12"/>
              <text x="537" y="136" text-anchor="middle" class="m" font-size="8.3" fill="#fff">
                base-001: 9.1%</text>
            </svg>
          </div>
          <figcaption class="diag-cap">
            <code>funder_concentration_scale()</code> in <code>kavel/collector/sampling.py</code>
            protects emissions against planted-rug wash batches.
          </figcaption>
        </figure>
      </section>

      <!-- SECURITY -->
      <section class="sec" id="security">
        <div class="sec-kicker">08 · Hardening</div>
        <h2>Anti-Sybil &amp; Threat Defenses</h2>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr><th>Attack Vector</th><th>Defense</th><th>Status</th></tr>
            </thead>
            <tbody>
              <tr>
                <td>Copy-cat Sybil miners</td>
                <td>Shared slot if <code>MAE ≤ 0.005</code> or Pearson
                  <code>r ≥ 0.995</code> &amp; <code>MAE ≤ 0.04</code> (<code>n ≥ 8</code>)</td>
                <td><span class="pill ok">Active</span></td>
              </tr>
              <tr>
                <td>Timestamped sell traps</td>
                <td>Hash-jittered Anvil checkpoints (<code>±300</code> blocks)</td>
                <td><span class="pill ok">Active</span></td>
              </tr>
              <tr>
                <td>Planted-rug wash batches</td>
                <td>Funder dedup + linear emission taper (20%–50% cap) to
                  <code>burn_uid=0</code></td>
                <td><span class="pill ok">Active</span></td>
              </tr>
              <tr>
                <td>Single-class collapse</td>
                <td>Laplace base-rate smoothing (<code>smoothing=1.0</code>)</td>
                <td><span class="pill ok">Active</span></td>
              </tr>
              <tr>
                <td>Unsigned / spoofed calls</td>
                <td>SR25519 <code>bt.http_auth</code> returns HTTP <code>401</code></td>
                <td><span class="pill ok">Active</span></td>
              </tr>
              <tr>
                <td>NaN / inf / bool gaming</td>
                <td>Strict finite <code>[0, 1]</code> validation before scoring</td>
                <td><span class="pill ok">Active</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- API REFERENCE -->
      <section class="sec" id="api">
        <div class="sec-kicker">09 · Integration</div>
        <h2>HTTP API Reference</h2>
        <p>
          All read endpoints require no authentication on localhost and return JSON
          directly from the active SQLite database. Interactive OpenAPI schemas are
          available at <a href="/api/docs" style="color:var(--blue);font-weight:500;">
          /api/docs</a>.
        </p>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr><th>Route</th><th>Description</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="method">GET</span> <code>/api/v1/risk/{address}</code></td>
                <td>Matches <code>token_address</code> <em>or</em> <code>pair_address</code>.
                  Returns <code>risk_tier</code>
                  (<code>critical|elevated|low|pending|unknown</code>),
                  <code>risk_probability</code>, and on-chain reasons.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/v1/risk?tokens=…</code></td>
                <td>Batch portfolio check for up to 50 ERC-20 addresses in one request.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/v1/track-record</code></td>
                <td>Out-of-sample metrics, class balance, and
                  <code>production_ready_balance</code> gate status.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/v1/summary</code></td>
                <td>Lightweight SLA summary with Brier score and concentration health.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/report</code></td>
                <td>Go/no-go report: <code>pairs_by_status</code>,
                  <code>label_reasons</code>, <code>funder_emission_scale</code>.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/batches/{id}</code></td>
                <td>Full reproducibility bundle: tokens, baselines, commits, reveals,
                  labels, and miner scores.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/scores</code></td>
                <td>Miner <code>hotkey</code>, <code>miner_brier</code>,
                  <code>reference_brier</code>, <code>skill</code>, <code>coverage</code>.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/api/pairs?limit=50</code></td>
                <td>Recent Base pairs with snapshot reserves, intake status, and flags.</td>
              </tr>
              <tr>
                <td><span class="method">GET</span> <code>/llms.txt</code></td>
                <td>Plain-text protocol summary formatted for LLMs &amp; answer engines.</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="code-wrap">
          <div class="code-bar">
            <span>bash · query single token &amp; track record</span>
            <button type="button" class="copy-btn" data-copy="c-curl">Copy</button>
          </div>
          <pre id="c-curl">curl -sS \\
  http://127.0.0.1:8080/api/v1/risk/0xDfa3C4c14e3Dd16648ec3219Eb2af30aa30F3916 \\
  | python3 -m json.tool

curl -sS http://127.0.0.1:8080/api/v1/track-record | python3 -m json.tool</pre>
        </div>
      </section>

      <!-- CONFIG -->
      <section class="sec" id="config">
        <div class="sec-kicker">10 · Settings</div>
        <h2>Environment Configuration</h2>
        <p>
          Loaded by <code>kavel.config.load_settings()</code> from environment variables
          or <code>.env</code>:
        </p>
        <div class="tbl-wrap">
          <table>
            <thead>
              <tr><th>Variable</th><th>Default</th><th>Purpose</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><code>BASE_RPC_URL</code></td>
                <td><em>required</em></td>
                <td>Primary Base Mainnet HTTP RPC endpoint</td>
              </tr>
              <tr>
                <td><code>BASE_ARCHIVE_RPC_URL</code></td>
                <td>fallback to primary</td>
                <td>Historical block reads for Anvil forks</td>
              </tr>
              <tr>
                <td><code>SNAPSHOT_PROFILE</code></td>
                <td><code>standard</code></td>
                <td><code>standard</code> (+450 blks / 10m) or <code>fast</code> (+90 / 3m)</td>
              </tr>
              <tr>
                <td><code>MIN_LIQUIDITY_WETH</code></td>
                <td><code>1.0</code></td>
                <td>Minimum WETH pair reserve required at snapshot</td>
              </tr>
              <tr>
                <td><code>BT_NETWORK</code></td>
                <td><code>test</code></td>
                <td>Bittensor network (<code>test</code>, <code>finney</code>, local)</td>
              </tr>
              <tr>
                <td><code>BT_NETUID</code></td>
                <td><em>unset</em></td>
                <td>Registered subnet UID on Bittensor</td>
              </tr>
              <tr>
                <td><code>UNISWAP_V2_FACTORY</code></td>
                <td><code>0x8909…eC6</code></td>
                <td>Base Uniswap v2 factory contract address</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- QUICKSTART -->
      <section class="sec" id="quickstart">
        <div class="sec-kicker">11 · Local Run</div>
        <h2>CLI &amp; Quickstart</h2>
        <div class="code-wrap">
          <div class="code-bar">
            <span>bash · local services, lint &amp; tests</span>
            <button type="button" class="copy-btn" data-copy="c-cli">Copy</button>
          </div>
          <pre id="c-cli"># 1. Persistent miner (neutral baseline)
.venv/bin/python -m kavel.neurons.miner \\
  --mode neutral --state-db data/miner_state.db --port 8091

# 2. Dashboard, docs &amp; Risk API server
.venv/bin/python -m kavel.dashboard \\
  --db data/kavel.db --host 127.0.0.1 --port 8080

# 3. Lint &amp; unit tests
.venv/bin/ruff check .
.venv/bin/pytest -v</pre>
        </div>
        <p>
          For Bittensor testnet deployment, fund the <code>owner</code> coldkey with
          testnet TAO and execute <code>./scripts/deploy_testnet.sh</code> to register,
          run <code>start-call</code>, and wire <code>BT_NETUID</code> into <code>.env</code>.
        </p>
      </section>

      <!-- LIVE STATUS -->
      <section class="sec" id="status">
        <div class="sec-kicker">12 · Empirical Log</div>
        <h2>Real Data Status (<code>base-001</code>)</h2>
        <p>
          A 130,000-block Base Mainnet scan indexed <strong>187 real Uniswap v2 WETH
          pairs</strong>. Batch <code>base-001</code> ran end-to-end with Foundry Anvil
          intake and SR25519 <code>bt.http_auth</code> commit-reveal:
        </p>
        <ul>
          <li><strong>11/12 passed</strong> Anvil round-trip intake; 1 real honeypot
            excluded (<code>sell_failed</code>).</li>
          <li><strong>11/11 resolved <code>label=1</code>:</strong> 10 liquidity pulls,
            1 insider dump.</li>
          <li><strong>Rule baseline Brier:</strong> <code>0.2025</code> vs.
            <code>0.2500</code> constant base-rate Brier;
            <code>best_miner_skill = 0.0</code>.</li>
          <li><strong>Funder concentration:</strong> <code>9.1%</code>
            (<code>healthy</code>, <code>emission_scale = 1.0</code>).</li>
        </ul>
        <div class="callout warn">
          <strong>Live empirical finding:</strong> Both <code>base-001</code> (11/11 bad)
          and 6/6 probed deepest <code>56 WETH</code> Base Uniswap v2 pairs burned
          <code>121–122%</code> of snapshot WETH across unique deployers. Indexing Base
          Uniswap v3 / Slipstream / Clanker pools is the next milestone for healthy
          20–65% class balance.
        </div>
      </section>

      <div class="doc-foot">
        <span>© 2026 Kavel Protocol · Probabilities &amp; on-chain evidence only.</span>
        <div style="display:flex; gap:18px;">
          <a href="/#check" style="color:var(--blue); font-weight:500;">Token checker →</a>
          <a href="/dashboard" style="color:var(--blue); font-weight:500;">Live dashboard →</a>
        </div>
      </div>
    </article>
  </div>

  <!-- Fullscreen Diagram Lightbox -->
  <div class="lightbox" id="lightbox" role="dialog" aria-modal="true"
    aria-label="Expanded system diagram">
    <div class="lb-panel">
      <div class="lb-head">
        <span id="lb-title">System Diagram</span>
        <button type="button" class="lb-close" id="lb-close">Close (Esc)</button>
      </div>
      <div class="lb-body" id="lb-body"></div>
    </div>
  </div>

  <script>
    // Copy buttons
    document.querySelectorAll('.copy-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const target = document.getElementById(btn.dataset.copy);
        if (!target) return;
        navigator.clipboard.writeText(target.textContent.trim()).then(() => {
          const old = btn.textContent;
          btn.textContent = 'Copied ✓';
          setTimeout(() => btn.textContent = old, 1400);
        });
      });
    });

    // Sidebar scroll-spy
    const links = [...document.querySelectorAll('.toc a[href^="#"]')];
    const secs = links.map(a => document.querySelector(a.getAttribute('href'))).filter(Boolean);
    const spy = () => {
      let cur = secs[0]?.id || '';
      for (const s of secs) {
        if (s.getBoundingClientRect().top <= 130) cur = s.id;
      }
      links.forEach(a => a.classList.toggle('active', a.getAttribute('href') === `#${cur}`));
    };
    window.addEventListener('scroll', spy, { passive: true });
    spy();

    // Diagram expand lightbox
    const lb = document.getElementById('lightbox');
    const lbTitle = document.getElementById('lb-title');
    const lbBody = document.getElementById('lb-body');
    const closeLb = () => { lb.classList.remove('open'); lbBody.innerHTML = ''; };

    document.querySelectorAll('.diag-card').forEach(card => {
      const btn = card.querySelector('.expand-btn');
      const svg = card.querySelector('svg');
      if (!btn || !svg) return;
      btn.addEventListener('click', () => {
        lbTitle.textContent = card.dataset.diagTitle || 'System Diagram';
        lbBody.innerHTML = '';
        lbBody.appendChild(svg.cloneNode(true));
        lb.classList.add('open');
      });
    });
    document.getElementById('lb-close').addEventListener('click', closeLb);
    lb.addEventListener('click', (e) => { if (e.target === lb) closeLb(); });
    window.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeLb(); });
  </script>
</body>
</html>
"""
