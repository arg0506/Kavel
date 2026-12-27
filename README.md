# Kavel

Bittensor subnet where miners forecast the probability that a newly launched Base Uniswap v2 WETH token will be rugged or become unsellable within 24 hours. Predictions are made when a token is 15 minutes old, committed and revealed over Bittensor 11 hotkey-signed HTTP, resolved deterministically from on-chain data at fixed blocks, and scored with Brier skill against a base rate and rule baseline.

See the full design document at [docs/design.md](docs/design.md).

## Layout

```text
kavel/
  collector/    # Watches Base Uniswap v2 factory and records pair snapshots
  simulation/   # Foundry Anvil fork trade simulations & intake filter
  scoring/      # Block-anchored labels, rule baseline, base rate, Brier skill
  db/           # SQLite storage for snapshots, batches, commits, reveals, scores
  neurons/      # Miner (FastAPI /commit, /reveal) and validator
  dashboard/    # Live tokens, resolved batches, and miner skill
data/           # Local SQLite database and snapshots (gitignored)
tests/
  collector/    # Collector & sampling tests
  simulation/   # Intake filter & sell-trap simulation tests
  scoring/      # Label rule, Brier score, and baseline tests
  attacks/      # Anti-manipulation, commit-reveal, and dedup tests
docs/           # Design documentation
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Optional extras:

```bash
pip install -e ".[ml]"         # numpy, pandas, scikit-learn for miner models
pip install -e ".[dashboard]"  # Streamlit dashboard
```

Foundry (`anvil`) is used for forked trade simulations:

```bash
curl -L https://foundry.paradigm.xyz | bash
foundryup
```

Copy `.env.example` to `.env` and fill in `BASE_RPC_URL` / `BASE_ARCHIVE_RPC_URL` (archive access is required for historical block-anchored labelling and forks).

## Run locally

```bash
# 1. Start collecting Base Uniswap v2 WETH pairs (requires BASE_RPC_URL in .env)
python -m kavel.collector --once

# 2. Run the FastAPI miner service (/commit, /reveal)
python -m kavel.neurons.miner --no-auth --port 8091

# 3. Run the read-only dashboard over SQLite
python -m kavel.dashboard --port 8080
```

## Checks

```bash
pytest
ruff check .
btcli --help
anvil --version
```

## Testnet setup

Bittensor 11 bundles `btcli` inside the `bittensor` package and replaces Axon/Dendrite/Synapse with hotkey-signed HTTP (`bt.http_auth`).

```bash
btcli wallet create -w owner
btcli wallet create -w validator
btcli wallet create -w miner
btcli -n test tx register-subnet -w owner
```

Request test TAO first, confirm exact subcommands with `btcli tx --help`, and keep wallet keys off the machine that runs token simulations.

## Development Plan (to 12 January)

1. **27–29 Dec:** Collector, intake filter, labeller; start recording tokens
2. **30 Dec – 1 Jan:** Baseline, reference miner, commit and reveal; start live predictions
3. **2–5 Jan:** Testnet deployment and validator
4. **6–8 Jan:** Attack tests, dashboard
5. **9–11 Jan:** Results, video, deck, README
6. **12 Jan:** Submit early and check the deadline's time zone
