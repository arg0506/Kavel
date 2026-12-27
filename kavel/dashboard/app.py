"""FastAPI dashboard serving live Kavel tokens, batches, labels, and miner skill."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from kavel.db.store import Store

_INDEX_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Kavel — Base Token Risk Forecast Dashboard</title>
  <style>
    :root {
      color-scheme: light dark;
      --bg: #0f1115;
      --panel: #161a22;
      --border: #262c38;
      --text: #e6e9ef;
      --muted: #98a2b3;
      --accent: #4f8cff;
      --bad: #f05a5b;
      --good: #2ecc71;
    }
    @media (prefers-color-scheme: light) {
      :root {
        --bg: #f6f8fa;
        --panel: #ffffff;
        --border: #d8dee4;
        --text: #1f2328;
        --muted: #59636e;
      }
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      padding: 24px;
      font-family: ui-sans-serif, system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }
    main { max-width: 1120px; margin: 0 auto; }
    h1 { margin: 0 0 4px; font-size: 1.6rem; }
    h2 { margin: 28px 0 10px; font-size: 1.1rem; }
    .subtitle { color: var(--muted); margin: 0 0 20px; font-size: 0.92rem; }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 12px;
    }
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 16px;
    }
    .metric-label { color: var(--muted); font-size: 0.78rem; text-transform: uppercase; }
    .metric-value { font-size: 1.5rem; font-weight: 600; margin-top: 4px; }
    table {
      width: 100%;
      border-collapse: collapse;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 10px;
      overflow: hidden;
      font-size: 0.88rem;
    }
    th, td {
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
      text-align: left;
      font-variant-numeric: tabular-nums;
    }
    th { color: var(--muted); font-weight: 500; }
    tr:last-child td { border-bottom: none; }
    code { font-size: 0.82rem; }
    .pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.75rem;
      border: 1px solid var(--border);
    }
    .bad { color: var(--bad); border-color: var(--bad); }
    .good { color: var(--good); border-color: var(--good); }
    .empty { color: var(--muted); padding: 14px; }
    a { color: var(--accent); text-decoration: none; }
  </style>
</head>
<body>
<main>
  <h1>Kavel</h1>
  <p class="subtitle">
    Forecasting 24-hour rug/unsellability probabilities for new Base Uniswap v2 WETH pairs.
    Probabilities and on-chain evidence only — not financial advice.
  </p>

  <section class="grid" id="metrics"></section>

  <h2>Miner skill leaderboard</h2>
  <div id="scores"></div>

  <h2>Batches</h2>
  <div id="batches"></div>

  <h2>Recent pairs</h2>
  <div id="pairs"></div>
</main>
<script>
const shortAddr = (s) => s && s.length > 14 ? `${s.slice(0, 8)}...${s.slice(-6)}` : (s || '—');
const pct = (v) => (v === null || v === undefined) ? '—' : `${(v * 100).toFixed(1)}%`;
const num = (v) => (v === null || v === undefined) ? '—' : Number(v).toFixed(4);

async function load() {
  const [overview, scores, batches, pairs] = await Promise.all([
    fetch('/api/overview').then(r => r.json()),
    fetch('/api/scores').then(r => r.json()),
    fetch('/api/batches').then(r => r.json()),
    fetch('/api/pairs?limit=25').then(r => r.json()),
  ]);

  document.getElementById('metrics').innerHTML = [
    ['Pairs tracked', overview.pairs_total],
    ['Intake passed', overview.pairs_by_status.intake_passed || 0],
    ['Batched', overview.pairs_by_status.batched || 0],
    ['Resolved labels', overview.resolved_labels],
    ['Observed base rate', pct(overview.base_rate)],
  ].map(([label, value]) =>
    `<div class="card"><div class="metric-label">${label}</div>` +
    `<div class="metric-value">${value}</div></div>`
  ).join('');

  document.getElementById('scores').innerHTML = scores.length === 0
    ? '<div class="card empty">No scored batches yet.</div>'
    : `<table><thead><tr>
        <th>Batch</th><th>Hotkey</th><th>Miner Brier</th>
        <th>Reference Brier</th><th>Skill</th><th>Coverage</th><th>Resolved</th>
      </tr></thead><tbody>${scores.map(s => `<tr>
        <td><a href="/api/batches/${s.batch_id}">${s.batch_id}</a></td>
        <td><code>${shortAddr(s.hotkey)}</code></td>
        <td>${num(s.miner_brier)}</td>
        <td>${num(s.reference_brier)}</td>
        <td><strong>${num(s.skill)}</strong></td>
        <td>${pct(s.coverage)}</td>
        <td>${s.resolved_count}</td>
      </tr>`).join('')}</tbody></table>`;

  document.getElementById('batches').innerHTML = batches.length === 0
    ? '<div class="card empty">No batches recorded yet.</div>'
    : `<table><thead><tr>
        <th>Batch</th><th>Status</th><th>Selection block</th>
        <th>Horizon block</th><th>Largest funder share</th><th>Audit</th>
      </tr></thead><tbody>${batches.map(b => `<tr>
        <td>${b.batch_id}</td>
        <td><span class="pill">${b.status}</span></td>
        <td>${b.selection_block}</td>
        <td>${b.horizon_block}</td>
        <td>${pct(b.largest_funder_share)}</td>
        <td><a href="/api/batches/${b.batch_id}">JSON</a></td>
      </tr>`).join('')}</tbody></table>`;

  document.getElementById('pairs').innerHTML = pairs.length === 0
    ? '<div class="card empty">No pairs collected yet.</div>'
    : `<table><thead><tr>
        <th>Token</th><th>Pair</th><th>Created</th><th>Snapshot</th>
        <th>Status</th><th>Label</th><th>Reason</th>
      </tr></thead><tbody>${pairs.map(p => {
        const lbl = p.label === null || p.label === undefined
          ? '—'
          : p.label === 1
            ? '<span class="pill bad">1 (bad)</span>'
            : '<span class="pill good">0 (ok)</span>';
        return `<tr>
          <td><code>${shortAddr(p.token_address)}</code></td>
          <td><code>${shortAddr(p.pair_address)}</code></td>
          <td>${p.created_block}</td>
          <td>${p.snapshot_block}</td>
          <td><span class="pill">${p.status}</span></td>
          <td>${lbl}</td>
          <td>${p.intake_reason || '—'}</td>
        </tr>`;
      }).join('')}</tbody></table>`;
}
load();
</script>
</body>
</html>
"""


def create_dashboard_app(db_path: str | Path) -> FastAPI:
    """Create the FastAPI dashboard backed by a Kavel SQLite database."""
    app = FastAPI(title="Kavel Dashboard", version="0.1.0")

    def _open_store() -> Store:
        return Store(db_path)

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return HTMLResponse(_INDEX_HTML)

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
        with _open_store() as store:
            return store.overview_stats()

    @app.get("/api/pairs")
    def pairs(limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 500))
        with _open_store() as store:
            return store.list_recent_pairs(limit=safe_limit)

    @app.get("/api/batches")
    def batches(limit: int = 50) -> list[dict[str, Any]]:
        safe_limit = max(1, min(limit, 200))
        with _open_store() as store:
            return store.list_batches(limit=safe_limit)

    @app.get("/api/batches/{batch_id}")
    def batch_detail(batch_id: str) -> dict[str, Any]:
        with _open_store() as store:
            batch = store.get_batch(batch_id)
            if batch is None:
                raise HTTPException(status_code=404, detail=f"Unknown batch_id: {batch_id}")
            tokens = store.list_batch_tokens(batch_id, include_excluded=True)
            labels = {
                str(t["pair_address"]): store.get_label(str(t["pair_address"]))
                for t in tokens
            }
            return {
                "batch": batch,
                "tokens": tokens,
                "baselines": {
                    "base_rate": store.get_baseline_predictions(batch_id, "base_rate"),
                    "rule_baseline": store.get_baseline_predictions(batch_id, "rule_baseline"),
                },
                "commits": store.list_commits(batch_id),
                "reveals": store.list_reveals(batch_id),
                "labels": {k: v for k, v in labels.items() if v is not None},
                "scores": store.list_scores(batch_id),
            }

    @app.get("/api/scores")
    def scores(batch_id: str | None = None) -> list[dict[str, Any]]:
        with _open_store() as store:
            return store.list_scores(batch_id=batch_id)

    return app
