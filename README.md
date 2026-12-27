<div align="center">
  <img src="kavel/dashboard/static/logo-k.svg" alt="Kavel logo" width="64" height="64" />
  <h1>Kavel</h1>
  <p><strong>Calibrated 24-hour rug &amp; unsellability forecasting on Base — powered by Bittensor 11.</strong></p>

  <p>
    <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/python-3.10--3.14-0b0d12?style=flat-square" /></a>
    <a href="https://bittensor.com/"><img alt="Bittensor 11" src="https://img.shields.io/badge/bittensor-v11-0b4bff?style=flat-square" /></a>
    <a href="https://base.org/"><img alt="Base Mainnet" src="https://img.shields.io/badge/base-chain%208453-0052ff?style=flat-square" /></a>
    <a href="https://getfoundry.sh/"><img alt="Foundry Anvil" src="https://img.shields.io/badge/simulator-foundry%20anvil-1f2430?style=flat-square" /></a>
    <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/api-fastapi-009688?style=flat-square" /></a>
    <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-475467?style=flat-square" /></a>
  </p>

  <p>
    <a href="#architecture">Architecture</a> ·
    <a href="#how-it-works">How It Works</a> ·
    <a href="#quickstart">Quickstart</a> ·
    <a href="#api-reference">API Reference</a> ·
    <a href="#empirical-results-base-001">Live Results</a> ·
    <a href="docs/design.md">Design Spec</a>
  </p>

  <p>
    <img src="kavel/dashboard/static/hero-temple-hd.jpg" alt="Kavel Protocol hero sanctuary artwork" width="100%" />
  </p>
</div>

---

Kavel is a **proper-scoring forecasting subnet without wagering**. When a newly launched **Base Mainnet** WETH pair reaches snapshot age (`+450` blocks / ~15 minutes by default, or `+90` blocks / ~3 minutes under `SNAPSHOT_PROFILE=fast`), miners emit a calibrated probability $p \in [0, 1]$ that the token will rug or become unsellable within 24 hours.

Predictions are sealed via **SR25519 commit-reveal** (`bt.http_auth`), resolved deterministically from **pinned on-chain logs and Foundry Anvil forks** 24 hours later (`+43,200` blocks), and scored using **Brier skill** against both a Laplace-smoothed base rate and an on-chain rule baseline.

> **Positioning & disclaimer:** Kavel is built for **held-token wallet warnings, portfolio dashboards, and mid-horizon survival screening** (`15m → 24h`) — not sub-minute sniper entry. Outputs are **probabilities and deterministic on-chain evidence only, not financial advice**.

---

## Key Capabilities

- **Deterministic ground truth:** Objective 3-rule labeling (LP `Burn`, Anvil round-trip sell trap, deployer/funder dump) anchored to Base block numbers — anyone can replay and audit any batch offline.
- **Anti-manipulation by design:**
  - SR25519 hotkey-signed HTTP (`bt.http_auth`) commit-reveal with persistent miner salt storage (`--state-db`).
  - Post-launch `keccak256` pair sampling with one-token-per-funder deduplication.
  - Hash-jittered simulation checkpoints (`±300` blocks) so attackers cannot toggle sell traps off at fixed blocks.
  - Noise-resistant Sybil clustering (`MAE ≤ 0.005`, or Pearson `r ≥ 0.995` and `MAE ≤ 0.04` over `≥ 8` tokens).
  - Linear funder-concentration emission tapering (`20%` soft cap → `50%` hard quarantine → `burn_uid = 0`).
  - Laplace base-rate smoothing (`smoothing=1.0`) to prevent single-class collapse on early batches.
- **Product-ready API & web surfaces:**
  - `/` — Clean editorial landing page with an instant, zero-signup **Token / Pair Risk Checker** (`/#check`) and shareable `/?check=0x…` verdict links.
  - `/dashboard` — Live operations dashboard with KPI cards, pipeline/label/Brier charts, miner scores, searchable pairs table, and slide-over audit bundle drawer.
  - `/docs` — Full technical documentation portal with **6 interactive inline SVG system diagrams** and fullscreen lightbox.
  - `/api/docs` — Interactive OpenAPI / Swagger explorer.
  - `/api/v1/risk/{address}` & `/api/v1/risk?tokens=…` — Single-token and batch portfolio warning API (accepts either `token_address` or `pair_address`).

---

## Architecture

```mermaid
flowchart TB
  subgraph L1["1 · Base Mainnet (Chain ID 8453)"]
    UNI["Uniswap v2 Factory\n0x8909…eC6"]
    AERO["Aerodrome v2 Factory\n(config & ABI wired)"]
    PAIR["WETH Pair Contracts\nBurn / Swap logs"]
    RPC["Base RPC / Archive Node"]
  end

  subgraph L2["2 · Collector, Simulator & Validator"]
    SCAN["EventScanner\n(≥1 WETH · funder trace)"]
    ANVIL["Foundry Anvil\n(pinned-block forks)"]
    SAMPLE["Batch Sampler\n(keccak256 + funder dedup)"]
    VAL["Validator\n(Brier · Sybil · taper)"]
    DB[("SQLite WAL\ndata/kavel.db")]
  end

  subgraph L3["3 · Bittensor 11 Network"]
    MINER["Miners (FastAPI)\nneutral | rule | model"]
    MSTATE[("Miner State DB\ncommitted salts")]
    SUB["Subtensor\nbt.set_weights"]
    BURN["burn_uid = 0\n(zero-skill / taper)"]
  end

  subgraph L4["4 · Product & Audit Plane (FastAPI)"]
    API["/api/v1/risk · /track-record\n/api/report · /api/batches/{id}"]
    WEB["/ · /#check · /dashboard\n/docs · /api/docs · /llms.txt"]
  end

  UNI -->|PairCreated| SCAN
  PAIR -->|Burn / Swap| VAL
  RPC -.->|historical state| ANVIL
  SCAN --> ANVIL --> SAMPLE --> VAL --> DB
  MINER --- MSTATE
  VAL <-->|"SR25519 bt.http_auth\n/commit · /reveal"| MINER
  VAL -->|weights| SUB
  VAL -.->|taper / zero skill| BURN
  DB --> API
  DB --> WEB
```

### Block-Anchored Lifecycle

```mermaid
flowchart LR
  T0["T + 0 blks\nPairCreated"] --> SNAP["T + 450 blks (~15m)\nSnapshot ≥ 1 WETH\n(fast: +90 / ~3m)"]
  SNAP --> INTAKE["Anvil Intake Gate\nbuy → sell round-trip"]
  INTAKE -->|revert / tax| DROP["intake_failed\n(excluded from scoring)"]
  INTAKE -->|pass| COMMIT["Commit Window\n10m (fast: 3m)\nSHA-256 sealed"]
  COMMIT --> C1["1h Probe\n+1,800 ±300"]
  C1 --> C6["6h Probe\n+10,800 ±300"]
  C6 --> C24["24h Horizon\n+43,200 ±300"]
  C24 --> SCORE["Deterministic Label\nBrier Skill → set_weights"]
```

---

## How It Works

### 1. Deterministic 24-Hour Labels

A pair passing intake resolves to **`label = 1` (bad)** if **any** rule fires between `snapshot_block` and `horizon_block`, or **`label = 0` (survived)** otherwise:

| Rule | Condition | Implementation |
| :--- | :--- | :--- |
| **Liquidity Pull** | LP `Burn` events withdraw `≥ 80%` of snapshot WETH | Chunked 5,000-block `eth_getLogs` scan with retry |
| **Sell Trap** | Fresh-wallet buy-then-sell reverts or returns `< 50%` WETH | Pinned Foundry Anvil fork at hash-jittered `1h`, `6h`, and `24h` checkpoints (`±300` blocks) |
| **Insider Dump** | Deployer or funded wallets sell `≥ 80%` of snapshot WETH | Swap outflows traced against deployer/funder graph |

Active honeypots that already fail the buy-then-sell check at `snapshot_block` are tagged `intake_failed` and excluded from batches so miners cannot farm trivially dead tokens.

### 2. Commit-Reveal Protocol

```mermaid
sequenceDiagram
  participant V as Validator
  participant M as Miner (FastAPI)
  participant S as miner_state.db
  participant C as Subtensor

  V->>M: POST /commit (SR25519 signed: batch_id, tokens)
  M->>S: Persist salt + probabilities
  M-->>V: sha256(batch_id | hotkey | salt | probs_json)
  Note over V,M: Batch sealed until commit_close_at
  V->>M: POST /reveal (SR25519 signed: batch_id)
  S-->>M: Load committed salt + probs
  M-->>V: salt + probabilities (hash mismatch → 0.50)
  V->>C: After +43,200 blks: bt.set_weights(netuid, weights, uids=...)
```

### 3. Brier Scoring, Gates & Emission Tapering

```text
brier(p, y)     = (p - y)^2                          (missing reveal = 0.50)
reference_brier = min(base_rate_brier[smoothing=1.0], rule_baseline_brier)
skill           = 0 if (ref - miner) < 1e-12 else max(0, ref - miner)
```

| Safeguard | Threshold / Behavior |
| :--- | :--- |
| **Minimum resolved** | `resolved_count ≥ 50` required for weight eligibility |
| **Coverage gate** | `coverage ≥ 80%` of resolved tokens |
| **Sybil clustering** | Merged into one reward slot if `MAE ≤ 0.005`, or (`n ≥ 8`, Pearson `r ≥ 0.995`, `MAE ≤ 0.04`) |
| **Funder concentration taper** | `≤ 20%`: `1.0×` (healthy) · `20–50%`: linear taper · `≥ 50%`: `0.0×` (quarantined) |
| **Zero-skill / remainder routing** | Routes cleanly to `burn_uid = 0` |
| **Invalid values** | `NaN`, `inf`, booleans, and values outside `[0, 1]` are rejected |

---

## Project Layout

```text
kavel/
  config.py                  # Typed env config, SNAPSHOT_PROFILES, DEX addresses
  collector/                 # Base factory scanner, ABIs, keccak256 sampler & taper
  simulation/                # Foundry Anvil process wrapper, intake filter & CLI
  scoring/                   # Block-anchored labels, features, baselines, Brier & report
  db/                        # SQLite WAL schema & repository (data/kavel.db)
  ml/                        # Chronological logistic regression trainer (older → newer)
  neurons/                   # Bittensor 11 FastAPI miner, validator & validator_cli
  dashboard/
    app.py                   # Landing page (/), instant risk checker (/#check), SEO/AEO routes
    dashboard_page.py        # Operations dashboard (/dashboard)
    docs_page.py             # Docs portal (/docs) with 6 inline SVG system diagrams
    risk_api.py              # B2B / wallet Risk API v1 (/api/v1/*)
    static/                  # Brand marks, curated artwork & official ecosystem logos
scripts/
  demo_local.py              # Synthetic local demo DB generator (writes data/demo.db)
  run_real_batch.py          # End-to-end Base Mainnet real batch runner
  resolve_existing_batch.py  # Re-label / re-score helper
  deploy_testnet.sh          # Bittensor testnet registration & start-call helper
docs/
  design.md                  # Full subnet design document
  submission.md              # Hackathon / review submission notes
tests/                       # Unit, collector, simulation, scoring, attack & E2E tests
```

---

## Quickstart

### 1. Install Dependencies

```bash
git clone https://github.com/arg0506/Kavel.git
cd Kavel

python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Optional extras:

```bash
pip install -e ".[ml]"         # numpy, pandas, scikit-learn for miner models
pip install -e ".[dashboard]"  # optional Streamlit extra
```

Install [Foundry](https://getfoundry.sh/) (`anvil`) for pinned-block fork simulations:

```bash
curl -L https://foundry.paradigm.xyz | bash
foundryup
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Set `BASE_RPC_URL` (and `BASE_ARCHIVE_RPC_URL` for historical state reads and Anvil forks).

### 3. Run Locally

```bash
# 1. Collect newly launched Base Uniswap v2 WETH pairs
python -m kavel.collector --once

# 2. Run Foundry Anvil buy/sell intake filter on snapshot_ready pairs
python -m kavel.simulation

# 3. Start the persistent FastAPI miner (/commit, /reveal, /health)
python -m kavel.neurons.miner --mode neutral --state-db data/miner_state.db --port 8091
# Or with on-chain rule baseline features:
# python -m kavel.neurons.miner --mode rule --state-db data/miner_state.db --port 8091

# 4. Run validator batch operations (create-batch, commit, reveal, resolve, export-audit, report)
python -m kavel.neurons.validator_cli report

# 5. Resolve matured pairs or print the go/no-go report
python -m kavel.scoring
python -m kavel.scoring --report

# 6. Train a chronological model on resolved history (strict older → newer split)
python -m kavel.ml --db data/kavel.db --out models/kavel_logreg.json
# python -m kavel.neurons.miner --mode model --model-path models/kavel_logreg.json --port 8091

# 7. Launch the web app, dashboard, docs & Risk API v1
python -m kavel.dashboard --db data/kavel.db --host 127.0.0.1 --port 8080
```

Want to explore the UI immediately without an RPC node? Generate a synthetic demo DB (never touches `data/kavel.db`):

```bash
python scripts/demo_local.py
python -m kavel.dashboard --db data/demo.db --host 127.0.0.1 --port 8080
```

Then visit:
- `http://127.0.0.1:8080/` — Landing page & instant Token Risk Checker (`/#check`)
- `http://127.0.0.1:8080/dashboard` — Live operations dashboard
- `http://127.0.0.1:8080/docs` — Technical docs with 6 interactive SVG system diagrams
- `http://127.0.0.1:8080/api/docs` — OpenAPI / Swagger explorer

---

## API Reference

All read routes serve directly from the active SQLite WAL database and require no auth on localhost.

| Method | Route | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/risk/{address}` | Single-call verdict matching `token_address` **or** `pair_address` (`critical \| elevated \| low \| pending \| unknown`) |
| `GET` | `/api/v1/risk?tokens=0x…,0x…` | Batch portfolio check for up to 50 ERC-20 addresses |
| `GET` | `/api/v1/track-record` | Out-of-sample accuracy, class balance, and `production_ready_balance` gate |
| `GET` | `/api/v1/summary` | Lightweight SLA summary with positioning, Brier score, and concentration health |
| `GET` | `/api/report` | Go/no-go report (`pairs_by_status`, `label_reasons`, `funder_emission_scale`) |
| `GET` | `/api/overview` | Pair, batch, and resolved-label counts |
| `GET` | `/api/pairs?limit=50` | Recent Base pairs with snapshot blocks, reserves, intake status, and label flags |
| `GET` | `/api/batches?limit=50` | Recorded batches with block anchors and `largest_funder_share` |
| `GET` | `/api/batches/{id}` | Full reproducibility audit bundle (tokens, baselines, commits, reveals, labels, scores) |
| `GET` | `/api/scores` | Miner `hotkey`, `miner_brier`, `reference_brier`, `skill`, and `coverage` |
| `GET` | `/llms.txt` | Plain-text protocol summary formatted for LLMs & answer engines |

```bash
curl -sS http://127.0.0.1:8080/api/v1/risk/0xDfa3C4c14e3Dd16648ec3219Eb2af30aa30F3916 | python3 -m json.tool
curl -sS http://127.0.0.1:8080/api/v1/track-record | python3 -m json.tool
```

---

## Configuration

Loaded via `kavel.config.load_settings()` from environment variables or `.env`:

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `BASE_RPC_URL` | *required* | Primary Base Mainnet HTTP RPC endpoint |
| `BASE_ARCHIVE_RPC_URL` | fallback to primary | Historical block reads for Anvil forks |
| `SNAPSHOT_PROFILE` | `standard` | `standard` (`+450` blks / `10m`) or `fast` (`+90` blks / `3m`) |
| `MIN_LIQUIDITY_WETH` | `1.0` | Minimum WETH reserve required at snapshot block |
| `BT_NETWORK` | `test` | Bittensor network (`test`, `finney`, or local) |
| `BT_NETUID` | *unset* | Registered subnet UID on Bittensor |
| `UNISWAP_V2_FACTORY` | `0x8909…eC6` | Base Uniswap v2 factory contract address |

---

## Empirical Results (`base-001`)

A 130,000-block Base Mainnet scan (blocks `75,666,266..75,797,309`) indexed **187 real Uniswap v2 WETH pairs**:

- **Anvil intake:** `11 / 12` passed round-trip buy/sell; `1` live honeypot rejected (`sell_failed`).
- **Resolved labels (`base-001`):** `11 / 11` resolved `label = 1` (`10` liquidity pulls, `1` insider dump).
- **Scoring sanity:** rule baseline Brier `0.2025` vs. constant base-rate Brier `0.2500`; `best_miner_skill = 0.0` (floating-point residuals `< 1e-12` clamped cleanly).
- **Funder diversity:** `max_largest_funder_share = 9.1%` (`healthy`, `emission_scale = 1.0`).
- **Key empirical finding:** Probing 6 of the deepest `56 WETH` Base Uniswap v2 pairs showed **6/6 burned 121–122%** of snapshot WETH across unique deployers. `AERODROME_V2_FACTORY` is wired in config/ABIs for multi-DEX expansion; indexing **Base Uniswap v3 / Slipstream / Clanker** pools is the next step toward healthy 20–65% class balance.

---

## Checks & Testnet Deployment

```bash
ruff check .
pytest -v
btcli --help
anvil --version
```

Current test suite covers collector & funder sampling, Anvil intake filtering, deterministic & jittered label rules, Brier scoring & Sybil noise-evasion clustering, attack resistance (tampered reveals, unsigned requests, `NaN`/`inf`/`bool`), chronological ML training, FastAPI dashboard & Risk API v1, and full validator↔miner commit-reveal end-to-end rounds.

### Bittensor 11 Testnet

Bittensor 11 bundles `btcli` inside `bittensor` and replaces Axon/Dendrite/Synapse with hotkey-signed HTTP (`bt.http_auth`):

```bash
btcli wallet create -w owner
btcli wallet create -w validator
btcli wallet create -w miner
# Fund owner coldkey via the Bittensor testnet faucet, then run:
./scripts/deploy_testnet.sh
```

Keep wallet keys isolated from machines executing untrusted token fork simulations.

---

## Built With

<p>
  <img src="kavel/dashboard/static/logos/bittensor.svg" alt="Bittensor" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/base.png" alt="Base" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logo-uniswap.webp" alt="Uniswap" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/foundry.png" alt="Foundry" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/ethereum.svg" alt="Ethereum" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/python.svg" alt="Python" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/fastapi.svg" alt="FastAPI" height="22" />&nbsp;&nbsp;
  <img src="kavel/dashboard/static/logos/sqlite.svg" alt="SQLite" height="22" />
</p>

## License

Released under the [MIT License](LICENSE).
