"""Kavel web server: full-bleed hero landing page, docs, SEO/AEO, and live dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from kavel.dashboard.dashboard_page import _DASHBOARD_HTML
from kavel.dashboard.docs_page import _DOCS_HTML
from kavel.dashboard.risk_api import create_risk_router
from kavel.db.store import Store
from kavel.scoring.report import build_go_no_go_report

_STATIC_DIR = Path(__file__).resolve().parent / "static"

_ROBOTS_TXT = """User-agent: *
Allow: /

Sitemap: /sitemap.xml
# LLM & Answer Engine documentation:
# /llms.txt
"""

_SITEMAP_XML = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>/</loc>
    <changefreq>hourly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>/dashboard</loc>
    <changefreq>hourly</changefreq>
    <priority>0.9</priority>
  </url>
  <url>
    <loc>/docs</loc>
    <changefreq>daily</changefreq>
    <priority>0.8</priority>
  </url>
  <url>
    <loc>/api/report</loc>
    <changefreq>hourly</changefreq>
    <priority>0.7</priority>
  </url>
  <url>
    <loc>/llms.txt</loc>
    <changefreq>daily</changefreq>
    <priority>0.6</priority>
  </url>
</urlset>
"""

_LLMS_TXT = """# Kavel Protocol

> Kavel is a Bittensor 11 forecasting subnet where miners estimate the probability
> that a newly launched Base Uniswap v2 WETH token will rug or become unsellable
> within 24 hours. Predictions are made when a token is 15 minutes old, committed
> and revealed via hotkey-signed HTTP (`bt.http_auth`), resolved deterministically
> from on-chain Base block heights, and scored with Brier skill against public baselines.

## Core Facts
- Category: Decentralized forecasting subnet on Bittensor 11 (not a prediction market).
- Chain monitored: Base Mainnet (Uniswap v2 WETH pairs, >= 1 WETH at snapshot).
- Snapshot timing: 450 blocks (~15 minutes) after `PairCreated`.
- Resolution horizon: 43,200 blocks (~24 hours) after snapshot.
- Commit-reveal protocol: SHA-256 hash over batch ID, hotkey, salt, and probabilities.
- Intake filter: Foundry Anvil fork buy-then-sell simulation drops active honeypots
  and >50% transfer taxes before batching.

## Deterministic 24-Hour Label Rules
A token is labelled `1` (bad) if any rule triggers within 43,200 blocks of snapshot:
1. Liquidity pull: `Burn` events withdraw >= 80% of snapshot WETH reserve.
2. Sell trap: Fresh-wallet Anvil round-trip buy-then-sell fails or returns < 50% WETH
   at 1h (+1,800), 6h (+10,800), or 24h (+43,200) checkpoints.
3. Insider dump: Deployer or wallets it funded sell enough token to remove >= 80%
   of snapshot WETH.

## Scoring & Anti-Manipulation
- Error metric: Brier score `(probability - label)^2`. Missing reveals score as `0.5`.
- Reference: better of historical base rate and validator-computed rule baseline.
- Skill: `max(0, reference_brier - miner_brier)`.
- Eligibility gates: >= 50 resolved tokens and >= 80% coverage.
- Sybil defense: near-identical prediction clusters (MAE <= 0.005) share one reward.

## Public Endpoints
- `/` — Landing page with live Base Mainnet metrics and FAQ.
- `/dashboard` — Interactive live dashboard, Brier charts, and batch audit inspector.
- `/docs` — Full protocol documentation, label rules, and API reference.
- `/api/report` — Go/no-go summary metrics and label trigger counts (JSON).
- `/api/overview` — Pair, batch, and label counts (JSON).
- `/api/batches` — List of batches and `largest_funder_share` (JSON).
- `/api/batches/{batch_id}` — Full reproducibility audit bundle (JSON).
- `/api/pairs` — Recent tracked Base Mainnet pairs (JSON).
- `/api/scores` — Miner Brier errors, coverage, and skill scores (JSON).

## Disclaimer
Outputs are probabilistic forecasts and on-chain evidence only — not financial advice.
A high risk probability does not prove malicious intent.
"""

_LANDING_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="theme-color" content="#1e2d9f" />
  <title>Kavel — On-Chain Risk Forecasting Infrastructure</title>
  <meta
    name="description"
    content="Kavel is a Bittensor 11 forecasting subnet delivering calibrated 24-hour rug
 and sell-trap probabilities for new Base Uniswap v2 WETH pairs."
  />
  <meta name="robots" content="index, follow" />
  <link rel="canonical" href="/" />
  <link rel="icon" href="/static/favicon.svg" type="image/svg+xml" />
  <meta property="og:site_name" content="Kavel Protocol" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="Kavel — On-Chain Risk Forecasting Infrastructure" />
  <meta
    property="og:description"
    content="Calibrated 24h token risk forecasts powered by Bittensor 11, Foundry Anvil
 forks, and deterministic on-chain resolution."
  />
  <meta property="og:image" content="/static/hero-temple-hd.jpg" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="Kavel — On-Chain Risk Forecasting Infrastructure" />
  <meta
    name="twitter:description"
    content="Real-time Base Mainnet Uniswap v2 risk forecasting powered by Bittensor 11."
  />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link
    href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700
&family=JetBrains+Mono:wght@400;500;600&display=swap"
    rel="stylesheet"
  />
  <script type="application/ld+json">
  {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "WebApplication",
        "name": "Kavel Protocol",
        "applicationCategory": "FinanceApplication",
        "operatingSystem": "Web",
        "url": "/",
        "description": "Bittensor 11 forecasting subnet estimating 24h rug and sell-trap
 probability for new Base Uniswap v2 WETH pairs using Anvil forks and Brier scoring."
      },
      {
        "@type": "FAQPage",
        "mainEntity": [
          {
            "@type": "Question",
            "name": "What is Kavel Protocol?",
            "acceptedAnswer": {
              "@type": "Answer",
              "text": "Kavel is a Bittensor 11 forecasting subnet where miners estimate the
 probability a newly launched Base Uniswap v2 WETH pair will rug or become unsellable
 within 24 hours of a 15-minute liquidity snapshot."
            }
          },
          {
            "@type": "Question",
            "name": "How are 24-hour labels determined on-chain?",
            "acceptedAnswer": {
              "@type": "Answer",
              "text": "Deterministic rules inspect Base blocks over 43,200 blocks: liquidity
 pulls burning >= 80% of snapshot WETH, sell-trap Anvil round-trips returning < 50% at
 1h/6h/24h, or insider dumps selling >= 80% of snapshot WETH."
            }
          },
          {
            "@type": "Question",
            "name": "How does Kavel score miners and resist manipulation?",
            "acceptedAnswer": {
              "@type": "Answer",
              "text": "Commit-reveal via hotkey-signed HTTP prevents copying. Miners are
 scored by Brier skill against the better of base rate and rule baseline, with strict
 resolved-count and coverage gates plus near-duplicate clustering."
            }
          }
        ]
      }
    ]
  }
  </script>
  <style>
    :root {
      --bg: #ffffff;
      --bg-soft: #f6f7fa;
      --ink: #0b0d12;
      --ink-2: #2f3542;
      --muted: #667085;
      --line: #e6e9f0;
      --blue: #0b4bff;
      --blue-hover: #0038d6;
      --font: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, monospace;
    }

    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    html { scroll-behavior: smooth; background: var(--bg); }
    body {
      font-family: var(--font);
      background: var(--bg);
      color: var(--ink);
      overflow-x: hidden;
      overscroll-behavior-y: none;
      -webkit-font-smoothing: antialiased;
      text-rendering: optimizeLegibility;
    }
    a { color: inherit; text-decoration: none; }
    img, svg { display: block; }
    section { contain: layout style; }

    /* Smooth editorial scroll reveal choreography (GPU-only) */
    .reveal {
      opacity: 0;
      transform: translate3d(0, 28px, 0);
      transition:
        opacity 0.85s cubic-bezier(0.22, 1, 0.36, 1),
        transform 0.95s cubic-bezier(0.22, 1, 0.36, 1);
      transition-delay: var(--d, 0ms);
    }
    .reveal.in { opacity: 1; transform: translate3d(0, 0, 0); }

    .reveal-img {
      opacity: 0;
      clip-path: inset(10% 0% 0% 0% round 20px);
      transform: translate3d(0, 24px, 0);
      transition:
        opacity 0.9s cubic-bezier(0.22, 1, 0.36, 1),
        clip-path 1.05s cubic-bezier(0.22, 1, 0.36, 1),
        transform 1.05s cubic-bezier(0.22, 1, 0.36, 1);
      transition-delay: var(--d, 0ms);
    }
    .reveal-img.in {
      opacity: 1;
      clip-path: inset(0% 0% 0% 0% round 20px);
      transform: translate3d(0, 0, 0);
    }
    .reveal-img img {
      transform: scale(1.08);
      transition: transform 1.25s cubic-bezier(0.22, 1, 0.36, 1) 0.08s;
    }
    .reveal-img.in img { transform: scale(1); }

    .hero-line { display: block; overflow: hidden; padding-bottom: 0.05em; }
    .hero-line > span {
      display: block;
      opacity: 0;
      transform: translate3d(0, 108%, 0);
      transition:
        transform 1s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.75s cubic-bezier(0.22, 1, 0.36, 1);
      transition-delay: var(--d, 0ms);
    }
    body.ready .hero-line > span { opacity: 1; transform: translate3d(0, 0, 0); }

    .hero-fade {
      opacity: 0;
      transform: translate3d(0, 18px, 0);
      transition:
        opacity 0.85s cubic-bezier(0.22, 1, 0.36, 1),
        transform 0.9s cubic-bezier(0.22, 1, 0.36, 1);
      transition-delay: var(--d, 0ms);
    }
    body.ready .hero-fade { opacity: 1; transform: translate3d(0, 0, 0); }

    /* Atmospheric sanctuary loading screen (built from hero image) */
    .loader {
      position: fixed; inset: 0; z-index: 999;
      display: grid; place-items: center;
      background: #141f7a;
      overflow: hidden;
      clip-path: inset(0% 0% 0% 0%);
      transition:
        clip-path 0.9s cubic-bezier(0.76, 0, 0.24, 1),
        opacity 0.5s ease;
    }
    .loader.exit {
      clip-path: inset(0% 0% 100% 0%);
      pointer-events: none;
    }
    .loader-bg {
      position: absolute; inset: 0; width: 100%; height: 100%;
      object-fit: cover; object-position: center 48%;
      transform: scale(1.09);
      filter: brightness(0.78) saturate(1.12);
      transition: transform 1.4s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .loader.active .loader-bg { transform: scale(1.02); }
    .loader-scrim {
      position: absolute; inset: 0;
      background:
        radial-gradient(520px 380px at 50% 50%, rgba(16, 26, 98, 0.25), rgba(10, 14, 58, 0.72));
    }
    .loader-core {
      position: relative; z-index: 2;
      display: flex; flex-direction: column; align-items: center; gap: 20px;
      color: #ffffff;
    }
    .loader-ring-wrap {
      position: relative; width: 108px; height: 108px;
      display: grid; place-items: center;
    }
    .loader-ring {
      position: absolute; inset: 0; width: 108px; height: 108px;
      transform: rotate(-90deg);
    }
    .loader-ring-bg {
      stroke: rgba(255, 255, 255, 0.18);
      stroke-width: 1.5; fill: none;
    }
    .loader-ring-fg {
      stroke: #ffffff;
      stroke-width: 2; stroke-linecap: round; fill: none;
      stroke-dasharray: 295.3;
      stroke-dashoffset: 295.3;
      filter: drop-shadow(0 0 10px rgba(184, 205, 255, 0.85));
    }
    .loader-mark {
      filter: drop-shadow(0 4px 20px rgba(10, 16, 62, 0.55));
    }
    .loader-pct {
      font-family: var(--mono); font-size: 1.05rem; font-weight: 600;
      letter-spacing: 0.14em; font-variant-numeric: tabular-nums;
      color: #ffffff;
    }
    .loader-msg {
      font-family: var(--mono); font-size: 0.68rem; font-weight: 500;
      letter-spacing: 0.18em; text-transform: uppercase;
      color: rgba(226, 234, 255, 0.82);
    }

    @media (prefers-reduced-motion: reduce) {
      .loader { display: none !important; }
      .reveal, .reveal-img, .hero-line > span, .hero-fade {
        opacity: 1 !important; transform: none !important;
        clip-path: none !important; transition: none !important;
      }
      .reveal-img img, .hero-bg { transform: none !important; }
    }

    /* Buttons */
    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 7px;
      padding: 11px 22px; border-radius: 8px;
      font-size: 0.86rem; font-weight: 600; letter-spacing: -0.01em;
      transition: background 0.2s, border-color 0.2s, color 0.2s, transform 0.2s;
    }
    .btn-light { background: #ffffff; color: var(--ink); }
    .btn-light:hover { background: #eef3ff; color: var(--blue); transform: translateY(-1px); }
    .btn-glass {
      background: rgba(255, 255, 255, 0.14); color: #ffffff;
      border: 1px solid rgba(255, 255, 255, 0.34);
      backdrop-filter: blur(10px);
    }
    .btn-glass:hover {
      background: rgba(255, 255, 255, 0.24); border-color: #ffffff;
    }
    .btn-primary { background: var(--ink); color: #ffffff; }
    .btn-primary:hover { background: var(--blue); transform: translateY(-1px); }
    .btn-secondary {
      background: #ffffff; color: var(--ink); border: 1px solid #d5dae4;
    }
    .btn-secondary:hover { border-color: var(--ink); }
    .btn-blue { background: var(--blue); color: #ffffff; }
    .btn-blue:hover { background: var(--blue-hover); transform: translateY(-1px); }

    /* NAV — transparent glass over hero, solid white after scroll */
    .nav {
      position: fixed; top: 0; left: 0; right: 0; z-index: 90;
      padding: 16px 28px;
      background: transparent;
      border-bottom: 1px solid transparent;
      transition: background 0.32s ease, border-color 0.32s ease, color 0.32s ease;
    }
    .nav.scrolled {
      background: rgba(255, 255, 255, 0.95);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      border-bottom-color: var(--line);
    }
    .nav-inner {
      max-width: 1180px; margin: 0 auto;
      display: flex; align-items: center; justify-content: space-between; gap: 20px;
    }
    .brand {
      display: inline-flex; align-items: center; gap: 9px;
      font-size: 1.2rem; font-weight: 700; letter-spacing: -0.04em;
      color: #ffffff; transition: color 0.25s;
    }
    .nav.scrolled .brand { color: var(--ink); }
    .brand .k-stem { fill: #ffffff; transition: fill 0.25s; }
    .nav.scrolled .brand .k-stem { fill: #0b0d12; }
    .brand .k-accent { fill: #b8cdff; transition: fill 0.25s; }
    .nav.scrolled .brand .k-accent { fill: #0b4bff; }

    .nav-links {
      display: flex; align-items: center;
      font-size: 0.84rem; font-weight: 500; color: rgba(255, 255, 255, 0.86);
    }
    .nav.scrolled .nav-links { color: var(--ink-2); }
    .nav-links a {
      padding: 4px 16px; border-left: 1px solid rgba(255, 255, 255, 0.26);
      line-height: 1.1; transition: color 0.2s, border-color 0.25s;
    }
    .nav-links a:last-child { border-right: 1px solid rgba(255, 255, 255, 0.26); }
    .nav.scrolled .nav-links a { border-color: #dde2ec; }
    .nav-links a:hover, .nav-links a.active { color: #ffffff; }
    .nav.scrolled .nav-links a:hover,
    .nav.scrolled .nav-links a.active { color: var(--blue); }

    .nav-right { display: flex; align-items: center; gap: 10px; }
    .nav-docs {
      font-size: 0.83rem; font-weight: 500; color: rgba(255, 255, 255, 0.86);
      padding: 8px 10px; transition: color 0.2s;
    }
    .nav.scrolled .nav-docs { color: var(--muted); }
    .nav-docs:hover { color: #fff; }
    .nav.scrolled .nav-docs:hover { color: var(--ink); }
    .nav-cta {
      padding: 9px 18px; border-radius: 7px; font-size: 0.82rem; font-weight: 600;
      background: #ffffff; color: var(--ink);
      transition: background 0.25s, color 0.25s, transform 0.2s;
    }
    .nav.scrolled .nav-cta { background: var(--ink); color: #ffffff; }
    .nav-cta:hover { transform: translateY(-1px); background: #eef3ff; color: var(--blue); }
    .nav.scrolled .nav-cta:hover { background: var(--blue); color: #ffffff; }
    @media (max-width: 860px) { .nav-links, .nav-docs { display: none; } }

    /* FULL-BLEED HERO WITH TEMPLE IMAGE AS BACKGROUND */
    .hero {
      position: relative;
      min-height: 92vh;
      display: flex; flex-direction: column; justify-content: center;
      padding: 132px 24px 116px;
      overflow: hidden;
      background: #1d2a9e;
      color: #ffffff;
    }
    .hero-bg {
      position: absolute; inset: 0; width: 100%; height: 100%;
      object-fit: cover; object-position: center 48%;
      will-change: transform;
      transform: scale(1.02);
      z-index: 0;
    }
    .hero-scrim {
      position: absolute; inset: 0; z-index: 1; pointer-events: none;
      background:
        linear-gradient(
          180deg,
          rgba(12, 18, 72, 0.56) 0%,
          rgba(18, 28, 108, 0.34) 52%,
          rgba(255, 255, 255, 0.10) 84%,
          rgba(255, 255, 255, 1) 100%
        );
    }
    .hero-content {
      position: relative; z-index: 2;
      max-width: 820px; margin: 0 auto; text-align: center;
    }
    .announce {
      display: inline-flex; align-items: center; gap: 8px;
      padding: 5px 14px 5px 7px; border-radius: 999px;
      background: rgba(255, 255, 255, 0.14);
      border: 1px solid rgba(255, 255, 255, 0.30);
      backdrop-filter: blur(10px);
      font-size: 0.76rem; font-weight: 500; color: #ffffff;
      margin-bottom: 24px;
      transition: background 0.2s, border-color 0.2s;
    }
    .announce:hover { background: rgba(255, 255, 255, 0.24); border-color: #fff; }
    .announce-tag {
      padding: 2px 8px; border-radius: 999px;
      background: #ffffff; color: #16268c;
      font-family: var(--mono); font-size: 0.64rem; font-weight: 700;
      letter-spacing: 0.04em;
    }
    .hero h1 {
      font-size: clamp(2.75rem, 5.8vw, 4.7rem);
      font-weight: 600; line-height: 1.03; letter-spacing: -0.042em;
      color: #ffffff;
      text-shadow: 0 8px 36px rgba(10, 16, 62, 0.36);
    }
    .hero-sub {
      max-width: 560px; margin: 22px auto 0;
      font-size: clamp(1rem, 1.38vw, 1.12rem);
      line-height: 1.56; color: rgba(244, 247, 255, 0.92);
      text-shadow: 0 2px 18px rgba(10, 16, 62, 0.36);
    }
    .hero-ctas {
      margin-top: 30px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 12px;
    }

    /* INFRA BAR WITH REAL LOGOS */
    .infra-bar {
      max-width: 1120px; margin: 0 auto;
      padding: 36px 24px 56px; text-align: center;
      background: #ffffff;
    }
    .infra-label {
      font-size: 0.78rem; font-weight: 500; color: var(--muted); margin-bottom: 22px;
    }
    .infra-logos {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
      gap: 24px 42px;
    }
    .infra-item {
      display: inline-flex; align-items: center; gap: 9px;
      font-size: 0.94rem; font-weight: 600; letter-spacing: -0.02em;
      color: var(--ink); opacity: 0.92;
      transition: opacity 0.2s, transform 0.2s;
    }
    .infra-item:hover { opacity: 1; transform: translateY(-1px); }
    .infra-item img { display: block; height: 24px; width: auto; object-fit: contain; }
    .infra-item .uni-word { height: 26px; width: auto; }

    /* INSTANT TOKEN RISK CHECKER (zero-signup product hook) */
    .checker-sec {
      padding: 76px 24px 86px;
      background: #ffffff;
      border-top: 1px solid var(--line);
    }
    .checker-box {
      max-width: 820px; margin: 0 auto; text-align: center;
    }
    .checker-box h2 {
      font-size: clamp(1.75rem, 3.2vw, 2.4rem);
      font-weight: 600; letter-spacing: -0.035em; color: var(--ink);
    }
    .checker-box p {
      margin: 12px auto 0; max-width: 520px;
      font-size: 0.95rem; line-height: 1.6; color: var(--muted);
    }
    .chk-form {
      margin: 28px auto 0; max-width: 680px;
      display: flex; gap: 8px; padding: 6px;
      border-radius: 14px; background: #f6f7fa;
      border: 1px solid #dfe4ee;
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    .chk-form:focus-within {
      border-color: var(--blue);
      box-shadow: 0 0 0 4px rgba(11, 75, 255, 0.10);
      background: #ffffff;
    }
    .chk-input {
      flex: 1; border: 0; background: transparent; outline: none;
      padding: 12px 16px;
      font-family: var(--mono); font-size: 0.86rem; color: var(--ink);
    }
    .chk-input::placeholder { color: #8c96a8; font-family: var(--font); }
    .chk-btn {
      padding: 12px 24px; border-radius: 10px; border: 0;
      background: var(--blue); color: #ffffff;
      font-size: 0.86rem; font-weight: 600; cursor: pointer;
      white-space: nowrap;
      transition: background 0.18s, transform 0.18s;
    }
    .chk-btn:hover { background: var(--blue-hover); transform: translateY(-1px); }
    .chk-chips {
      margin-top: 14px; display: flex; flex-wrap: wrap;
      justify-content: center; gap: 8px;
    }
    .chk-chip {
      padding: 6px 13px; border-radius: 999px;
      border: 1px solid var(--line); background: #ffffff;
      font-size: 0.76rem; font-weight: 500; color: var(--ink-2);
      cursor: pointer; transition: border-color 0.18s, color 0.18s, background 0.18s;
    }
    .chk-chip:hover { border-color: var(--blue); color: var(--blue); background: #eef3ff; }

    .verdict {
      margin: 26px auto 0; max-width: 680px; text-align: left;
      background: #ffffff; border-radius: 20px; padding: 26px 28px;
      border: 1px solid var(--line);
      box-shadow: 0 20px 52px rgba(11, 13, 18, 0.08);
      display: none;
      animation: verdictIn 0.35s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .verdict.open { display: block; }
    @keyframes verdictIn {
      from { opacity: 0; transform: translate3d(0, 12px, 0); }
      to { opacity: 1; transform: translate3d(0, 0, 0); }
    }
    .v-head {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 12px; padding-bottom: 16px; border-bottom: 1px solid #eef0f5;
    }
    .v-addr { font-family: var(--mono); font-size: 0.9rem; font-weight: 600; color: var(--ink); }
    .v-tier {
      padding: 5px 12px; border-radius: 999px;
      font-family: var(--mono); font-size: 0.7rem; font-weight: 700;
      letter-spacing: 0.05em; text-transform: uppercase;
      background: #f2f4f8; color: var(--ink-2);
    }
    .v-tier.critical { background: #fef3f2; color: #b42318; }
    .v-tier.elevated { background: #fffaeb; color: #b54708; }
    .v-tier.low { background: #ecfdf3; color: #067647; }
    .v-grid {
      margin-top: 18px; display: grid;
      grid-template-columns: repeat(3, 1fr); gap: 16px;
    }
    @media (max-width: 560px) {
      .chk-form { flex-direction: column; }
      .v-grid { grid-template-columns: 1fr; }
    }
    .v-k {
      font-family: var(--mono); font-size: 0.65rem; text-transform: uppercase;
      letter-spacing: 0.07em; color: var(--muted);
    }
    .v-v {
      margin-top: 5px; font-family: var(--mono); font-size: 0.98rem;
      font-weight: 600; color: var(--ink);
    }
    .v-reasons {
      margin-top: 16px; display: flex; flex-wrap: wrap; gap: 7px;
    }
    .v-r {
      padding: 4px 10px; border-radius: 999px;
      background: #f6f7fa; color: var(--ink-2);
      font-family: var(--mono); font-size: 0.7rem; font-weight: 500;
    }
    .v-actions {
      margin-top: 20px; padding-top: 16px; border-top: 1px solid #eef0f5;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 10px; font-size: 0.76rem; color: var(--muted);
    }
    .v-share {
      padding: 7px 14px; border-radius: 7px;
      border: 1px solid #d5dae4; background: #fff; color: var(--ink);
      font-size: 0.78rem; font-weight: 600; cursor: pointer;
      transition: border-color 0.18s, color 0.18s;
    }
    .v-share:hover { border-color: var(--blue); color: var(--blue); }

    /* SHARED */
    .wrap { max-width: 1160px; margin: 0 auto; padding: 0 24px; }
    .sec { padding: 92px 0; border-top: 1px solid var(--line); }
    .sec-soft { background: var(--bg-soft); }
    .eyebrow {
      font-family: var(--mono); font-size: 0.72rem; font-weight: 600;
      letter-spacing: 0.08em; text-transform: uppercase; color: var(--blue);
      margin-bottom: 12px;
    }
    .sec-title {
      font-size: clamp(1.85rem, 3.3vw, 2.65rem);
      font-weight: 600; line-height: 1.1; letter-spacing: -0.036em;
      color: var(--ink); max-width: 650px;
    }
    .sec-desc {
      margin-top: 14px; max-width: 560px;
      font-size: 0.96rem; line-height: 1.62; color: var(--muted);
    }

    /* HOW IT WORKS CARDS (REAL ASSETS FROM DOWNLOADS/ASSETS) */
    .value-grid {
      margin-top: 46px;
      display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px;
    }
    @media (max-width: 820px) { .value-grid { grid-template-columns: 1fr; } }
    .val-card {
      background: #ffffff; border-radius: 20px; overflow: hidden;
      box-shadow: 0 1px 3px rgba(11, 13, 18, 0.04), 0 14px 36px rgba(11, 13, 18, 0.035);
      transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1),
        box-shadow 0.35s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .val-card:hover {
      transform: translateY(-5px);
      box-shadow: 0 2px 6px rgba(11, 13, 18, 0.06), 0 26px 56px rgba(11, 13, 18, 0.08);
    }
    .val-art { height: 220px; overflow: hidden; background: #0f1738; }
    .val-art img {
      width: 100%; height: 100%; object-fit: cover; display: block;
    }
    .val-body { padding: 24px 26px 28px; }
    .val-k {
      font-family: var(--mono); font-size: 0.7rem; font-weight: 600;
      letter-spacing: 0.06em; color: var(--blue); margin-bottom: 10px;
    }
    .val-card h3 {
      font-size: 1.16rem; font-weight: 600; letter-spacing: -0.025em;
      margin-bottom: 8px;
    }
    .val-card p { font-size: 0.89rem; line-height: 1.6; color: var(--muted); }

    /* PLATFORM VISUAL SHOWCASE (NO CODE) */
    .plat-grid {
      display: grid; grid-template-columns: 0.92fr 1.08fr; gap: 46px;
      align-items: center;
    }
    @media (max-width: 860px) { .plat-grid { grid-template-columns: 1fr; gap: 32px; } }
    .plat-points { margin-top: 24px; display: grid; gap: 13px; }
    .plat-pt {
      display: flex; align-items: center; gap: 11px;
      font-size: 0.92rem; font-weight: 500; color: var(--ink-2);
    }
    .plat-pt i {
      width: 20px; height: 20px; border-radius: 50%; flex-shrink: 0;
      background: #eef3ff; color: var(--blue);
      display: grid; place-items: center; font-style: normal; font-size: 0.72rem;
      font-weight: 700;
    }
    .plat-art {
      border-radius: 22px; overflow: hidden;
      aspect-ratio: 1472 / 736;
      background: #0b0d12;
      box-shadow: 0 28px 64px rgba(11, 13, 18, 0.14);
    }
    .plat-art img { width: 100%; height: 100%; object-fit: cover; display: block; }

    /* METRICS BAND */
    .metrics-band {
      background: #0b0d12; color: #ffffff;
      padding: 88px 0; position: relative; overflow: hidden;
    }
    .metrics-band::before {
      content: ""; position: absolute; right: -120px; top: -120px;
      width: 500px; height: 500px; border-radius: 50%;
      background: radial-gradient(circle, rgba(11, 75, 255, 0.28), transparent 68%);
      pointer-events: none;
    }
    .metrics-head {
      position: relative; z-index: 2;
      display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between;
      gap: 20px; margin-bottom: 48px;
    }
    .metrics-band h2 {
      font-size: clamp(1.8rem, 3vw, 2.45rem);
      font-weight: 600; letter-spacing: -0.035em; max-width: 520px;
    }
    .metrics-grid {
      position: relative; z-index: 2;
      display: grid; grid-template-columns: repeat(4, 1fr); gap: 32px;
    }
    @media (max-width: 820px) { .metrics-grid { grid-template-columns: repeat(2, 1fr); } }
    .m-card { padding-top: 20px; border-top: 1px solid rgba(255, 255, 255, 0.16); }
    .m-card:first-child { border-top-color: #2e6bff; }
    .m-label {
      font-family: var(--mono); font-size: 0.68rem; text-transform: uppercase;
      letter-spacing: 0.08em; color: rgba(255, 255, 255, 0.58);
    }
    .m-val {
      margin-top: 10px; font-size: clamp(2.1rem, 3.8vw, 3rem);
      font-weight: 600; letter-spacing: -0.04em;
      font-variant-numeric: tabular-nums;
    }
    .m-val.accent { color: #6c9bff; }

    /* DASHBOARD SCREENSHOT SHOWCASE */
    .dash-show {
      padding: 40px 24px 96px;
      background: linear-gradient(180deg, #ffffff 0%, #f5f7fc 100%);
    }
    .dash-show-head {
      text-align: center; max-width: 660px; margin: 0 auto 38px;
    }
    .dash-show-head .sec-desc { margin: 12px auto 0; }
    .browser-frame {
      display: block; max-width: 1120px; margin: 0 auto;
      border-radius: 18px; overflow: hidden;
      background: #ffffff;
      border: 1px solid #e2e7f1;
      box-shadow: 0 2px 6px rgba(11, 13, 18, 0.04), 0 32px 84px rgba(11, 13, 18, 0.10);
      transition: transform 0.35s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.35s;
    }
    .browser-frame:hover {
      transform: translateY(-4px);
      box-shadow: 0 4px 10px rgba(11, 13, 18, 0.05), 0 42px 96px rgba(11, 75, 255, 0.14);
    }
    .browser-bar {
      height: 38px; padding: 0 14px;
      display: flex; align-items: center; gap: 12px;
      background: #f8f9fc; border-bottom: 1px solid #e9edf4;
    }
    .b-dots { display: flex; gap: 6px; }
    .b-dots i {
      width: 10px; height: 10px; border-radius: 50%;
      background: #dfe4ee; display: block;
    }
    .b-dots i:first-child { background: #f28b82; }
    .b-dots i:nth-child(2) { background: #fdd663; }
    .b-dots i:nth-child(3) { background: #81c995; }
    .b-url {
      flex: 1; max-width: 320px; margin: 0 auto;
      text-align: center; padding: 3px 12px; border-radius: 999px;
      background: #ffffff; border: 1px solid #e6eaf2;
      font-family: var(--mono); font-size: 0.68rem; color: var(--muted);
    }
    .browser-frame img {
      display: block; width: 100%; height: auto;
    }

    /* SECURITY EDITORIAL SPLIT (ASSET FROM DOWNLOADS/ASSETS) */
    .split-card {
      background: #ffffff; border-radius: 24px; overflow: hidden;
      display: grid; grid-template-columns: 1.04fr 0.96fr;
      box-shadow: 0 1px 3px rgba(11, 13, 18, 0.04), 0 24px 60px rgba(11, 13, 18, 0.06);
    }
    @media (max-width: 860px) { .split-card { grid-template-columns: 1fr; } }
    .split-copy {
      padding: 46px; display: flex; flex-direction: column; justify-content: center;
    }
    @media (max-width: 600px) { .split-copy { padding: 30px 24px; } }
    .split-copy h3 {
      font-size: clamp(1.5rem, 2.4vw, 2rem);
      font-weight: 600; letter-spacing: -0.032em; line-height: 1.12;
      margin-bottom: 12px;
    }
    .split-copy p { font-size: 0.93rem; line-height: 1.65; color: var(--muted); }
    .proto-steps { margin-top: 24px; }
    .ps-row {
      display: flex; align-items: baseline; justify-content: space-between; gap: 14px;
      padding: 13px 0; border-top: 1px solid #eef0f5; font-size: 0.86rem;
    }
    .ps-row strong {
      font-size: 0.82rem; font-weight: 600; color: var(--blue); white-space: nowrap;
    }
    .ps-row span { color: var(--ink-2); text-align: right; }
    .split-art { min-height: 400px; max-height: 480px; overflow: hidden; background: #0b0d12; }
    .split-art img {
      width: 100%; height: 100%; object-fit: cover; object-position: 50% 22%;
      display: block;
    }

    /* FAQ */
    .faq-list { margin-top: 30px; max-width: 820px; }
    details.faq-item {
      border-bottom: 1px solid var(--line); padding: 20px 0;
      interpolate-size: allow-keywords;
    }
    details.faq-item:first-child { border-top: 1px solid var(--line); }
    details.faq-item::details-content {
      opacity: 0; block-size: 0; overflow: hidden;
      transition: block-size 0.32s cubic-bezier(0.22, 1, 0.36, 1),
        opacity 0.25s ease, content-visibility 0.32s allow-discrete;
    }
    details.faq-item[open]::details-content { opacity: 1; block-size: auto; }
    details.faq-item summary {
      list-style: none; cursor: pointer;
      font-size: 0.98rem; font-weight: 600; color: var(--ink);
      display: flex; justify-content: space-between; align-items: center; gap: 16px;
    }
    details.faq-item summary::-webkit-details-marker { display: none; }
    details.faq-item summary::after {
      content: "+"; color: var(--blue); font-size: 1.3rem; font-weight: 400;
    }
    details.faq-item[open] summary::after { content: "−"; }
    details.faq-item p {
      margin-top: 12px; max-width: 680px;
      font-size: 0.9rem; line-height: 1.65; color: var(--muted);
    }

    /* CTA BAND */
    .cta-band {
      padding: 80px 24px; background: var(--bg-soft); border-top: 1px solid var(--line);
    }
    .cta-box {
      max-width: 1112px; margin: 0 auto;
      background: #0b0d12; color: #ffffff;
      border-radius: 24px; padding: 56px 48px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 28px; position: relative; overflow: hidden;
    }
    .cta-box::before {
      content: ""; position: absolute; right: -80px; bottom: -120px;
      width: 380px; height: 380px; border-radius: 50%;
      background: radial-gradient(circle, rgba(11, 75, 255, 0.44), transparent 68%);
      pointer-events: none;
    }
    .cta-box h2 {
      position: relative; z-index: 2;
      font-size: clamp(1.65rem, 3vw, 2.35rem);
      font-weight: 600; letter-spacing: -0.035em; max-width: 520px;
    }
    .cta-box p {
      position: relative; z-index: 2;
      margin-top: 10px; font-size: 0.94rem; color: rgba(255, 255, 255, 0.68);
      max-width: 480px;
    }
    .cta-actions {
      position: relative; z-index: 2; display: flex; flex-wrap: wrap; gap: 12px;
    }
    .btn-ghost-dark {
      padding: 11px 20px; border-radius: 8px;
      border: 1px solid rgba(255, 255, 255, 0.24);
      color: #fff; font-size: 0.86rem; font-weight: 600;
      transition: border-color 0.2s, background 0.2s;
    }
    .btn-ghost-dark:hover { border-color: #6c9bff; background: rgba(11, 75, 255, 0.16); }

    /* FOOTER */
    footer {
      position: relative;
      overflow: hidden;
      background:
        linear-gradient(
          180deg,
          rgba(4, 10, 42, 0.76) 0%,
          rgba(6, 16, 62, 0.58) 48%,
          rgba(2, 6, 26, 0.90) 100%
        ),
        url('/static/footer-cathedral-hd.jpg') center 62% / cover no-repeat;
      background-color: #050b2c;
      color: #ffffff;
      padding: 88px 24px 38px;
      border-top: 1px solid rgba(255, 255, 255, 0.12);
    }
    .foot-in { position: relative; z-index: 1; max-width: 1160px; margin: 0 auto; }
    .foot-grid {
      display: grid; grid-template-columns: 1.8fr 1fr 1fr; gap: 40px;
      padding-bottom: 44px; border-bottom: 1px solid rgba(255, 255, 255, 0.16);
    }
    @media (max-width: 720px) { .foot-grid { grid-template-columns: 1fr; gap: 28px; } }
    .foot-desc {
      margin-top: 14px; max-width: 310px;
      font-size: 0.87rem; line-height: 1.65; color: rgba(235, 241, 255, 0.78);
    }
    .foot-col h4 {
      font-size: 0.7rem; font-weight: 600; text-transform: uppercase;
      letter-spacing: 0.09em; color: rgba(188, 206, 255, 0.72); margin-bottom: 14px;
    }
    .foot-col ul { list-style: none; display: grid; gap: 10px; }
    .foot-col a {
      font-size: 0.86rem; color: rgba(240, 244, 255, 0.88);
      transition: color 0.2s, transform 0.2s; display: inline-block;
    }
    .foot-col a:hover { color: #ffffff; transform: translateX(2px); }
    .foot-bottom {
      padding-top: 24px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
      gap: 14px; font-size: 0.79rem; color: rgba(214, 224, 252, 0.72);
    }
    .foot-top {
      font-size: 0.79rem; font-weight: 500; color: rgba(240, 244, 255, 0.90);
      padding: 6px 12px; border-radius: 999px;
      border: 1px solid rgba(255, 255, 255, 0.20);
      background: rgba(255, 255, 255, 0.06);
      backdrop-filter: blur(8px);
      transition: background 0.2s, border-color 0.2s;
    }
    .foot-top:hover {
      background: rgba(255, 255, 255, 0.14);
      border-color: rgba(255, 255, 255, 0.42);
      color: #ffffff;
    }
  </style>
</head>
<body>
  <!-- Cinematic loading screen built from the hero sanctuary asset -->
  <div class="loader" id="loader" aria-hidden="true">
    <img
      class="loader-bg"
      src="/static/hero-temple-hd.jpg"
      alt=""
      decoding="sync"
      fetchpriority="high"
    />
    <div class="loader-scrim"></div>
    <div class="loader-core">
      <div class="loader-ring-wrap">
        <svg class="loader-ring" viewBox="0 0 108 108">
          <circle class="loader-ring-bg" cx="54" cy="54" r="47"/>
          <circle class="loader-ring-fg" id="loader-arc" cx="54" cy="54" r="47"/>
        </svg>
        <svg class="loader-mark" width="32" height="32" viewBox="0 0 32 32" fill="none">
          <path d="M5.5 4h5.4v24H5.5V4Z" fill="#ffffff"/>
          <path d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z" fill="#ffffff"/>
          <path d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z" fill="#b8cdff"/>
        </svg>
      </div>
      <div class="loader-pct" id="loader-pct">00%</div>
      <div class="loader-msg" id="loader-msg">Syncing Base Mainnet</div>
    </div>
  </div>

  <header class="nav" id="nav">
    <div class="nav-inner">
      <a href="#top" class="brand">
        <svg width="26" height="26" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <path class="k-stem" d="M5.5 4h5.4v24H5.5V4Z"/>
          <path class="k-stem" d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z"/>
          <path class="k-accent" d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z"/>
        </svg>
        kavel
      </a>
      <nav class="nav-links" aria-label="Primary">
        <a href="#check">Check Token</a>
        <a href="#product">Product</a>
        <a href="#metrics">Traction</a>
        <a href="#security">Security</a>
        <a href="#faq">FAQ</a>
      </nav>
      <div class="nav-right">
        <a href="/docs" class="nav-docs">Docs</a>
        <a href="/dashboard" class="nav-cta">Open dashboard</a>
      </div>
    </div>
  </header>

  <main id="top">
    <!-- 1. FULL-BLEED HERO WITH TEMPLE IMAGE BACKGROUND -->
    <section class="hero">
      <img
        id="hero-bg"
        class="hero-bg"
        src="/static/hero-temple-hd.jpg"
        alt="Royal indigo sanctuary architecture rising from mist under halftone moon"
        width="1472"
        height="824"
        loading="eager"
        fetchpriority="high"
        decoding="sync"
      />
      <div class="hero-scrim" aria-hidden="true"></div>

      <div class="hero-content">
        <a href="/dashboard" class="announce hero-fade" style="--d: 40ms">
          <span class="announce-tag">LIVE</span>
          <span>Tracking Base Mainnet Uniswap v2 on Bittensor 11 →</span>
        </a>
        <h1>
          <span class="hero-line">
            <span style="--d: 100ms">On-chain risk forecasting,</span>
          </span>
          <span class="hero-line">
            <span style="--d: 200ms">verified by math.</span>
          </span>
        </h1>
        <p class="hero-sub hero-fade" style="--d: 300ms">
          Kavel is a decentralized forecasting network estimating 24-hour survival and
          rug risk for held tokens and new Base launches — verified on-chain.
        </p>
        <div class="hero-ctas hero-fade" style="--d: 380ms">
          <a href="#check" class="btn btn-light">Check a Base token →</a>
          <a href="/dashboard" class="btn btn-glass">Open dashboard</a>
        </div>
      </div>
    </section>

    <!-- REAL OFFICIAL INFRASTRUCTURE LOGOS -->
    <div class="infra-bar reveal">
      <div class="infra-label">Built on open on-chain infrastructure</div>
      <div class="infra-logos">
        <span class="infra-item" title="Base Mainnet">
          <img src="/static/logos/base.png" alt="Base logo" />
          Base
        </span>
        <span class="infra-item" title="Bittensor">
          <img src="/static/logos/bittensor.svg" alt="Bittensor TAO logo" />
          Bittensor
        </span>
        <span class="infra-item" title="Uniswap v2">
          <img src="/static/logo-uniswap.webp" alt="Uniswap logo" class="uni-word" />
        </span>
        <span class="infra-item" title="Foundry Anvil">
          <img src="/static/logos/foundry.png" alt="Foundry logo" />
          Foundry
        </span>
        <span class="infra-item" title="FastAPI">
          <img src="/static/logos/fastapi.svg" alt="FastAPI logo" />
          FastAPI
        </span>
        <span class="infra-item" title="Python">
          <img src="/static/logos/python.svg" alt="Python logo" />
          Python
        </span>
        <span class="infra-item" title="SQLite">
          <img src="/static/logos/sqlite.svg" alt="SQLite logo" />
          SQLite
        </span>
      </div>
    </div>

    <!-- INSTANT ZERO-SIGNUP TOKEN RISK CHECKER -->
    <section class="checker-sec" id="check">
      <div class="checker-box reveal">
        <div class="eyebrow">Instant Risk Check</div>
        <h2>Check any Base token in seconds.</h2>
        <p>
          Paste a Base token or Uniswap v2 pair address for an instant on-chain verdict
          with shareable evidence — no signup required.
        </p>

        <form class="chk-form" id="chk-form">
          <input
            type="text"
            id="chk-input"
            class="chk-input"
            placeholder="Paste Base token or pair address (0x…)"
            aria-label="Base token or pair address"
            spellcheck="false"
            autocomplete="off"
          />
          <button type="submit" class="chk-btn">Check risk</button>
        </form>

        <div class="chk-chips">
          <button type="button" class="chk-chip"
            data-addr="0x1401D7db3fd8a935a9c1EC093b1EA1303DD59F26">
            Try honeypot sample
          </button>
          <button type="button" class="chk-chip"
            data-addr="0xDfa3C4c14e3Dd16648ec3219Eb2af30aa30F3916">
            Try insider dump sample
          </button>
          <button type="button" class="chk-chip"
            data-addr="0xc4bdf3aee1bfD060520d97f3a7243b9a61eBB79e">
            Try tracked pool
          </button>
        </div>

        <div class="verdict" id="verdict" aria-live="polite"></div>
      </div>
    </section>

    <!-- 2. HOW IT WORKS -->
    <section class="sec sec-soft" id="product">
      <div class="wrap">
        <div class="reveal">
          <div class="eyebrow">How it works</div>
          <h2 class="sec-title">One deterministic pipeline for every new launch.</h2>
          <p class="sec-desc">
            Built for wallets flagging held tokens, portfolio risk dashboards, and
            trading filters that need auditable 15m → 24h survival probabilities.
          </p>
        </div>

        <div class="value-grid">
          <article class="val-card reveal" style="--d: 40ms">
            <div class="val-art reveal-img" style="--d: 80ms">
              <img src="/static/card-liquidity-hd.jpg"
                alt="Cobalt liquidity stack illustration"
                style="object-position: 50% 50%;" />
            </div>
            <div class="val-body">
              <div class="val-k">01 / SNAPSHOT</div>
              <h3>15-minute liquidity filter</h3>
              <p>
                Indexes new Base Uniswap v2 pairs and locks state for pools holding at
                least 1 WETH fifteen minutes after creation.
              </p>
            </div>
          </article>

          <article class="val-card reveal" style="--d: 120ms">
            <div class="val-art reveal-img" style="--d: 160ms">
              <img src="/static/card-plane-hd.jpg"
                alt="Cobalt geometric paper plane illustration"
                style="object-position: 50% 50%;" />
            </div>
            <div class="val-body">
              <div class="val-k">02 / INTAKE FORK</div>
              <h3>Foundry Anvil simulation</h3>
              <p>
                Executes a live buy-then-sell round-trip on a pinned fork to drop active
                honeypots before miners compete.
              </p>
            </div>
          </article>

          <article class="val-card reveal" style="--d: 200ms">
            <div class="val-art reveal-img" style="--d: 240ms">
              <img src="/static/card-spark-hd.jpg"
                alt="Cobalt four-point calibration spark illustration"
                style="object-position: 50% 50%;" />
            </div>
            <div class="val-body">
              <div class="val-k">03 / SCORING</div>
              <h3>Commit-reveal Brier skill</h3>
              <p>
                Scores hotkey-signed forecasts twenty-four hours later against public
                baselines using strict anti-Sybil gates.
              </p>
            </div>
          </article>
        </div>
      </div>
    </section>

    <!-- 3. PLATFORM VISUAL SHOWCASE (NO CODE) -->
    <section class="sec" id="platform">
      <div class="wrap">
        <div class="plat-grid">
          <div class="reveal">
            <div class="eyebrow">Platform</div>
            <h2 class="sec-title">Built for automated pipelines and risk engines.</h2>
            <p class="sec-desc">
              Every tracked pair, sealed commitment, deterministic outcome, and Brier
              score is openly auditable through live reports and pinned block replays.
            </p>
            <div class="plat-points">
              <div class="plat-pt"><i>✓</i>Real Base Mainnet tracking and audit bundles</div>
              <div class="plat-pt"><i>✓</i>Pinned block numbers for deterministic replay</div>
              <div class="plat-pt"><i>✓</i>Full technical reference and scoring spec</div>
            </div>
            <div style="margin-top: 28px; display: flex; gap: 12px; flex-wrap: wrap;">
              <a href="/dashboard" class="btn btn-primary">Explore dashboard</a>
              <a href="/docs" class="btn btn-secondary">Read documentation</a>
            </div>
          </div>

          <div class="plat-art reveal-img" style="--d: 120ms">
            <img src="/static/asset-tower-hd.jpg"
              alt="Isometric cobalt skyscraper representing Kavel infrastructure"
              style="object-position: 50% 34%;" />
          </div>
        </div>
      </div>
    </section>

    <!-- 3B. LIVE DASHBOARD SCREENSHOT SHOWCASE -->
    <section class="dash-show" id="dashboard-preview">
      <div class="wrap">
        <div class="dash-show-head reveal">
          <div class="eyebrow">Live Workspace</div>
          <h2 class="sec-title">Every signal, audit, and score in one clean view.</h2>
          <p class="sec-desc">
            Filter live Base pairs, run single or batch risk scans, monitor funder
            concentration, and export verified JSON and CSV audit bundles.
          </p>
        </div>
        <a href="/dashboard" class="browser-frame reveal" style="--d: 100ms"
          aria-label="Open live Kavel Dashboard">
          <div class="browser-bar">
            <div class="b-dots"><i></i><i></i><i></i></div>
            <div class="b-url">kavel / dashboard</div>
            <span style="font-size: 0.68rem; font-weight: 600; color: var(--blue);">
              Open live →
            </span>
          </div>
          <img src="/static/dashboard-preview.png"
            alt="Screenshot of the live Kavel Dashboard showing 187 Base Mainnet pairs,
 snapshot readiness, rule Brier score, and the Pair Detail inspector" />
        </a>
      </div>
    </section>

    <!-- 4. LIVE TRACTION BAND -->
    <section class="metrics-band" id="metrics">
      <div class="wrap">
        <div class="metrics-head reveal">
          <div>
            <div class="eyebrow" style="color: #6c9bff;">Traction</div>
            <h2>Real Base Mainnet telemetry.</h2>
          </div>
          <a href="/dashboard" class="btn-ghost-dark">Explore dashboard →</a>
        </div>

        <div class="metrics-grid">
          <div class="m-card reveal" style="--d: 40ms">
            <div class="m-label">Pairs Tracked</div>
            <div class="m-val accent" id="m-total">187</div>
          </div>
          <div class="m-card reveal" style="--d: 100ms">
            <div class="m-label">Snapshot Ready</div>
            <div class="m-val" id="m-ready">124</div>
          </div>
          <div class="m-card reveal" style="--d: 160ms">
            <div class="m-label">Resolved Labels</div>
            <div class="m-val" id="m-res">11</div>
          </div>
          <div class="m-card reveal" style="--d: 220ms">
            <div class="m-label">Rule Baseline Brier</div>
            <div class="m-val" id="m-brier">0.2025</div>
          </div>
        </div>
      </div>
    </section>

    <!-- 5. SECURITY EDITORIAL SPLIT -->
    <section class="sec sec-soft" id="security">
      <div class="wrap">
        <div class="split-card reveal">
          <div class="split-copy">
            <div class="eyebrow">Security</div>
            <h3>Commit-Reveal &amp; Sybil Defense</h3>
            <p>
              Validators challenge miners over cryptographically signed requests.
              Sealed commitments eliminate copying before resolution, and strict Brier
              gates ensure rewards flow only to genuine forecasting skill.
            </p>
            <div class="proto-steps">
              <div class="ps-row">
                <strong>Sealed Commit</strong>
                <span>Salted hash bound to batch and hotkey</span>
              </div>
              <div class="ps-row">
                <strong>Signed Reveal</strong>
                <span>Verified after window closes</span>
              </div>
              <div class="ps-row">
                <strong>Fair Scoring</strong>
                <span>Minimum volume, coverage, and dedup gates</span>
              </div>
            </div>
          </div>

          <div class="split-art reveal-img" style="--d: 120ms">
            <img src="/static/card-shield-hd.jpg"
              alt="Cobalt 3D shield representing commit-reveal and Sybil defense"
              style="object-position: 50% 50%;" />
          </div>
        </div>
      </div>
    </section>

    <!-- 6. FAQ -->
    <section class="sec" id="faq">
      <div class="wrap">
        <div class="eyebrow reveal">FAQ</div>
        <h2 class="sec-title reveal">Frequently asked questions</h2>
        <div class="faq-list">
          <details class="faq-item reveal" style="--d: 40ms" open>
            <summary>What is Kavel Protocol?</summary>
            <p>
              Kavel is a Bittensor 11 forecasting subnet where miners estimate the probability
              that a newly launched Base Uniswap v2 WETH pair will rug or become unsellable
              within 24 hours of a 15-minute liquidity snapshot.
            </p>
          </details>
          <details class="faq-item reveal" style="--d: 100ms">
            <summary>How are labels determined deterministically on-chain?</summary>
            <p>
              A pair is labelled bad if any of three rules trigger: liquidity pull
              (most snapshot WETH burned), sell trap (fresh-wallet round-trip fails or
              loses over half at 1h, 6h, or 24h), or insider dump (deployer wallets selling
              out the reserve).
            </p>
          </details>
          <details class="faq-item reveal" style="--d: 160ms">
            <summary>How does Kavel stop copying and Sybil attacks?</summary>
            <p>
              Miners commit a sealed digest over hotkey-signed HTTP and reveal only after
              the window closes. Eligibility requires sufficient resolved pairs and coverage,
              and near-duplicate forecasts share one reward slot.
            </p>
          </details>
        </div>
      </div>
    </section>

    <!-- 7. FINAL STARTUP CTA -->
    <section class="cta-band">
      <div class="cta-box reveal">
        <div>
          <h2>Inspect live Base Mainnet risk data now.</h2>
          <p>
            Browse scored batches, deterministic labels, and reproducible Anvil fork
            evidence directly in the dashboard.
          </p>
        </div>
        <div class="cta-actions">
          <a href="/dashboard" class="btn btn-blue">Open dashboard →</a>
          <a href="/docs" class="btn-ghost-dark">Read docs</a>
        </div>
      </div>
    </section>
  </main>

  <footer>
    <div class="foot-in">
      <div class="foot-grid">
        <div>
          <a href="#top" class="brand" style="color: #ffffff;">
            <svg width="24" height="24" viewBox="0 0 32 32" fill="none" aria-hidden="true">
              <path d="M5.5 4h5.4v24H5.5V4Z" fill="#ffffff"/>
              <path d="M26.5 4h-6.4l-7.2 10.4h6.4L26.5 4Z" fill="#ffffff"/>
              <path d="M12.9 17.6h6.4L26.5 28h-6.4l-7.2-10.4Z" fill="#6ea0ff"/>
            </svg>
            kavel
          </a>
          <p class="foot-desc">
            Decentralized 24-hour token risk forecasting subnet on Bittensor 11
            and Base Mainnet.
          </p>
        </div>

        <div class="foot-col">
          <h4>Protocol</h4>
          <ul>
            <li><a href="#product">Product</a></li>
            <li><a href="#platform">Platform</a></li>
            <li><a href="#metrics">Traction</a></li>
            <li><a href="#security">Security</a></li>
            <li><a href="#faq">FAQ</a></li>
          </ul>
        </div>

        <div class="foot-col">
          <h4>Resources</h4>
          <ul>
            <li><a href="/dashboard">Dashboard</a></li>
            <li><a href="/docs">Documentation</a></li>
            <li><a href="/api/report">JSON Report</a></li>
            <li><a href="/llms.txt">llms.txt</a></li>
          </ul>
        </div>
      </div>

      <div class="foot-bottom">
        <span>© 2026 Kavel Protocol · Probabilities &amp; evidence only —
          not financial advice.</span>
        <a href="#top" class="foot-top">Back to top ↑</a>
      </div>
    </div>
  </footer>

  <script>
    // Cinematic sanctuary loading sequence synced to hero reveal
    (() => {
      const loader = document.getElementById('loader');
      const arc = document.getElementById('loader-arc');
      const pctEl = document.getElementById('loader-pct');
      const msgEl = document.getElementById('loader-msg');
      const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      const finish = () => {
        loader?.classList.add('exit');
        document.body.classList.add('ready');
        setTimeout(() => loader?.remove(), 950);
      };
      if (reduced || !loader || !arc) { finish(); return; }
      requestAnimationFrame(() => loader.classList.add('active'));
      const circ = 295.3;
      const dur = 1150;
      const start = performance.now();
      const step = (now) => {
        const t = Math.min(1, (now - start) / dur);
        const eased = 1 - Math.pow(1 - t, 3);
        const pct = Math.round(eased * 100);
        arc.style.strokeDashoffset = (circ * (1 - eased)).toFixed(2);
        pctEl.textContent = `${String(pct).padStart(2, '0')}%`;
        if (pct >= 45 && pct < 92) msgEl.textContent = 'Verifying Snapshots';
        else if (pct >= 92) msgEl.textContent = 'Ready';
        if (t < 1) requestAnimationFrame(step);
        else setTimeout(finish, 180);
      };
      requestAnimationFrame(step);
      setTimeout(() => { if (loader.isConnected) finish(); }, 2800);
    })();

    const nav = document.getElementById('nav');
    const heroBg = document.getElementById('hero-bg');
    const spyLinks = [...document.querySelectorAll('.nav-links a[href^="#"]')];
    const spySecs = spyLinks
      .map(a => document.querySelector(a.getAttribute('href')))
      .filter(Boolean);
    const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let vh = window.innerHeight, spyTops = [];
    const measure = () => {
      vh = window.innerHeight;
      const dy = window.scrollY;
      spyTops = spySecs.map(s => ({ id: s.id, top: s.getBoundingClientRect().top + dy }));
    };
    measure();
    window.addEventListener('resize', measure, { passive: true });
    window.addEventListener('load', measure);

    let targetY = window.scrollY, smoothY = targetY, rafId = null;
    let lastId = '', lastSc = false;
    const render = (y) => {
      const sc = y > 60;
      if (sc !== lastSc) { lastSc = sc; nav.classList.toggle('scrolled', sc); }
      const probe = y + vh * 0.42;
      let act = '';
      for (const s of spyTops) if (s.top <= probe) act = s.id;
      if (act !== lastId) {
        lastId = act;
        spyLinks.forEach(a => a.classList.toggle('active', a.getAttribute('href') === `#${act}`));
      }
      if (!reduceMotion && heroBg) {
        const t = Math.max(0, Math.min(1, y / vh));
        heroBg.style.transform =
          `translate3d(0, ${(t * 96).toFixed(2)}px, 0) scale(${(1.02 + t * 0.06).toFixed(4)})`;
      }
    };
    const tick = () => {
      const diff = targetY - smoothY;
      if (reduceMotion || Math.abs(diff) < 0.25) {
        smoothY = targetY; render(smoothY); rafId = null; return;
      }
      smoothY += diff * 0.11;
      render(smoothY);
      rafId = requestAnimationFrame(tick);
    };
    window.addEventListener('scroll', () => {
      targetY = window.scrollY;
      if (rafId === null) rafId = requestAnimationFrame(tick);
    }, { passive: true });
    render(smoothY);

    // Smooth GPU scroll reveal observer for cards and editorial images
    const io = new IntersectionObserver((entries, obs) => {
      for (const e of entries) {
        if (e.isIntersecting) { e.target.classList.add('in'); obs.unobserve(e.target); }
      }
    }, { threshold: 0.12, rootMargin: '0px 0px -4% 0px' });
    document.querySelectorAll('.reveal, .reveal-img').forEach(el => io.observe(el));

    // Hydrate live Base Mainnet traction numbers
    fetch('/api/report').then(r => r.json()).then(rep => {
      const readyCnt = (rep.pairs_by_status && rep.pairs_by_status.snapshot_ready) ?? 0;
      document.getElementById('m-total').textContent = (rep.pairs_total ?? 0).toLocaleString();
      document.getElementById('m-ready').textContent = readyCnt.toLocaleString();
      document.getElementById('m-res').textContent = (rep.resolved_labels ?? 0).toLocaleString();
      if (typeof rep.avg_rule_baseline_brier === 'number') {
        document.getElementById('m-brier').textContent = rep.avg_rule_baseline_brier.toFixed(4);
      }
    }).catch(() => {});

    // Instant zero-signup Token / Pair Risk Checker with shareable URL (?check=0x...)
    const chkForm = document.getElementById('chk-form');
    const chkInput = document.getElementById('chk-input');
    const verdictBox = document.getElementById('verdict');
    const shortA = (s) => s && s.length > 14 ? `${s.slice(0, 8)}…${s.slice(-6)}` : (s || '—');

    const runCheck = async (rawAddr) => {
      const addr = (rawAddr || '').trim();
      if (!addr) return;
      chkInput.value = addr;
      verdictBox.className = 'verdict open';
      verdictBox.innerHTML = '<div class="v-k">Scanning Kavel Base Mainnet index…</div>';
      try {
        const res = await fetch(`/api/v1/risk/${encodeURIComponent(addr.toLowerCase())}`);
        const d = res.ok
          ? await res.json()
          : {
              found: false,
              token_address: addr,
              risk_tier: 'unknown',
              recommended_action: 'untracked',
              reasons: [],
            };
        const tier = String(d.risk_tier || 'unknown').toLowerCase();
        const probText = typeof d.risk_probability === 'number'
          ? `${(d.risk_probability * 100).toFixed(1)}%`
          : '—';
        const liqText = typeof d.snapshot_weth === 'number'
          ? `${d.snapshot_weth.toFixed(2)} WETH`
          : '—';
        const blkText = d.snapshot_block ? `${d.snapshot_block}` : '—';
        const reasons = Array.isArray(d.reasons) && d.reasons.length
          ? d.reasons.map(r => `<span class="v-r">${r.replace(/_/g, ' ')}</span>`).join('')
          : `<span class="v-r">${(d.recommended_action || 'untracked').replace(/_/g, ' ')}</span>`;
        const shareUrl = `${window.location.origin}/?check=${encodeURIComponent(addr)}`;

        verdictBox.innerHTML = `
          <div class="v-head">
            <span class="v-addr">${shortA(d.token_address || addr)}</span>
            <span class="v-tier ${tier}">${tier} risk</span>
          </div>
          <div class="v-grid">
            <div><div class="v-k">Liquidity</div><div class="v-v">${liqText}</div></div>
            <div><div class="v-k">Snapshot Block</div><div class="v-v">${blkText}</div></div>
            <div><div class="v-k">Baseline Risk</div><div class="v-v">${probText}</div></div>
          </div>
          <div class="v-reasons">${reasons}</div>
          <div class="v-actions">
            <span>Probabilities &amp; evidence only — not financial advice.</span>
            <div style="display:flex; gap:8px;">
              <button type="button" class="v-share" id="copy-share">Copy share link</button>
              <a href="/dashboard" class="v-share">Full dashboard →</a>
            </div>
          </div>`;
        document.getElementById('copy-share')?.addEventListener('click', (ev) => {
          const summary =
            `Kavel Base Risk Check (${shortA(d.token_address || addr)}): ` +
            `${tier.toUpperCase()} — ${shareUrl}`;
          navigator.clipboard.writeText(summary).then(() => {
            ev.target.textContent = 'Copied ✓';
            setTimeout(() => ev.target.textContent = 'Copy share link', 1500);
          });
        });
      } catch {
        verdictBox.innerHTML =
          '<div class="v-k" style="color:#b42318;">Could not reach risk API right now.</div>';
      }
    };

    chkForm?.addEventListener('submit', (e) => {
      e.preventDefault();
      runCheck(chkInput.value);
    });
    document.querySelectorAll('.chk-chip').forEach(btn => {
      btn.addEventListener('click', () => runCheck(btn.dataset.addr));
    });
    const urlCheck = new URLSearchParams(window.location.search).get('check');
    if (urlCheck) {
      runCheck(urlCheck);
      setTimeout(
        () => document.getElementById('check')?.scrollIntoView({ behavior: 'smooth' }),
        1300
      );
    }
  </script>
</body>
</html>
"""


def create_dashboard_app(db_path: str | Path) -> FastAPI:
    """Create the FastAPI web app serving the landing page, docs, SEO/AEO, and dashboard."""
    app = FastAPI(title="Kavel", version="0.1.0", docs_url="/api/docs", redoc_url=None)
    if _STATIC_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")
    db_name = Path(db_path).name

    def _open_store() -> Store:
        return Store(db_path)

    app.include_router(create_risk_router(_open_store, db_name))

    @app.get("/", response_class=HTMLResponse)
    def landing() -> HTMLResponse:
        return HTMLResponse(_LANDING_HTML)

    @app.get("/dashboard", response_class=HTMLResponse)
    def dashboard() -> HTMLResponse:
        return HTMLResponse(_DASHBOARD_HTML)

    @app.get("/docs", response_class=HTMLResponse)
    def docs() -> HTMLResponse:
        return HTMLResponse(_DOCS_HTML)

    @app.get("/robots.txt", response_class=PlainTextResponse)
    def robots() -> PlainTextResponse:
        return PlainTextResponse(_ROBOTS_TXT)

    @app.get("/sitemap.xml")
    def sitemap() -> Response:
        return Response(content=_SITEMAP_XML, media_type="application/xml")

    @app.get("/llms.txt", response_class=PlainTextResponse)
    def llms() -> PlainTextResponse:
        return PlainTextResponse(_LLMS_TXT)

    @app.get("/api/overview")
    def overview() -> dict[str, Any]:
        with _open_store() as store:
            return store.overview_stats()

    @app.get("/api/report")
    def report() -> dict[str, Any]:
        with _open_store() as store:
            data = build_go_no_go_report(store)
            data["db_name"] = db_name
            return data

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
                str(t["pair_address"]): self_label
                for t in tokens
                if (self_label := store.get_label(str(t["pair_address"]))) is not None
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
                "labels": labels,
                "scores": store.list_scores(batch_id),
            }

    @app.get("/api/scores")
    def scores(batch_id: str | None = None) -> list[dict[str, Any]]:
        with _open_store() as store:
            return store.list_scores(batch_id=batch_id)

    return app
