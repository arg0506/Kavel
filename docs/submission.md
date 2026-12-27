# Kavel — Hackathon Submission & Pitch Outline

*Draft scaffold · fill bracketed fields with real live Base + Bittensor testnet results before submitting.*

## 1. One-liner

**Kavel** is a Bittensor subnet where miners forecast the probability that a newly launched Base Uniswap v2 WETH token will rug or become unsellable within 24 hours — resolved deterministically from on-chain data and rewarded only for beating public baselines.

## 2. Problem & Differentiation

- Existing token scanners report static contract state *right now*; buyers need a calibrated probability of what happens *next*.
- Kavel is a **forecasting contest** (not a prediction market: no staking or betting on outcomes).
- Miners compete via **commit-reveal over Bittensor 11 hotkey-signed HTTP (`bt.http_auth`)**, preventing copying and anchoring incentives to Brier skill over the better of the historical base rate and a validator-computed rule baseline.

## 3. Architecture

1. **Collector (`kavel.collector`)**: watches Base Uniswap v2 `PairCreated` for WETH pairs and snapshots reserves at `+450` blocks (~15 min).
2. **Simulation / Intake (`kavel.simulation`)**: forks Base with Foundry **Anvil** and simulates a fresh-wallet round-trip buy→sell, dropping active honeypots, >50% transfer taxes, and already-pulled liquidity.
3. **Validator (`kavel.neurons.validator`)**: samples using a post-launch block hash (1 token per deployer/funder per day), collects commits then reveals, resolves block-anchored labels (liquidity pull ≥80%, sell trap at 1/6/24h checkpoints, insider dump ≥80%), scores with Brier skill, deduplicates near-identical Sybil predictions, and calls `bt.set_weights`.
4. **Miner (`kavel.neurons.miner`)**: FastAPI `/commit` & `/reveal` service with replay-protected `bt.http_auth` and SQLite commit persistence. Supports `neutral`, `rule`, and chronological `model` modes.
5. **Dashboard (`kavel.dashboard`)**: live UI and reproducibility audit JSON endpoints over SQLite.

## 4. Go / No-Go Evidence (real Base Mainnet batch `base-001`, 75666266–75797309)

| Question | Result |
| --- | --- |
| Pairs tracked (last ~3 days, Base Mainnet Uniswap v2 WETH) | **187** (~62/day) |
| Pairs passing ≥1 WETH snapshot check | **136** (~45/day) |
| Sampled intake pass rate (first 12 pairs) | **11 / 12** (1 active honeypot dropped: `0x1401...59F26`) |
| Share becoming `label = 1` within 24h (`base-001`) | **11 / 11 (100%)** — 10 liquidity pulls, 1 insider dump |
| Rule baseline vs. base rate Brier (`base-001`) | Rule baseline **`0.2025`** vs. Base rate **`0.2500`** |
| Hand-checked labels matching automated rules | `[TBD — verify sample pairs on BaseScan]` |

> **Live empirical finding (Red Flag #1 confirmed):** All 11 resolved pairs in `base-001` **and** 6/6 probed deepest `56 WETH` Uniswap v2 pairs burned `121–122%` of snapshot WETH (cookie-cutter liquidity-pull farms across unique deployers). Multi-DEX expansion to **Aerodrome v2** (`AERODROME_V2_FACTORY` now wired in `kavel/config.py` and `kavel/collector/abis.py`) is the required next dataset step for healthy class balance.

## 4b. Hardening & Red-Flag Mitigations Implemented
- **Class imbalance & multi-DEX:** Added `AERODROME_V2_FACTORY_ABI` (`PoolCreated`) and `filter_by_liquidity(...)` alongside `base-001`/deep-pool empirical verification.
- **Window positioning & fast profile:** Explicitly positioned Kavel for **held-token & portfolio survival (15m → 24h)** rather than sniper entry, plus `SNAPSHOT_PROFILE=fast` (`90` blocks / `3m` commit) for early screening.
- **Planted-rug economics:** Added `funder_concentration_scale(...)` (linear taper above `20%`, hard quarantine at `≥50%` routing excess to `burn_uid=0`), exposed in `/api/report` as `concentration_status` and `funder_emission_scale`.
- **Sybil & checkpoint hardening:** Correlation-based noise-evasion clustering (`corr ≥ 0.995`, `MAE ≤ 0.04`), Laplace base-rate smoothing (`smoothing=1.0`), liquidity-aware rule baseline, and post-launch SHA-256 jittered checkpoints (`±300` blocks).

## 5. Testnet Deployment (fill after running `./scripts/deploy_testnet.sh`)

- **Network:** Bittensor `test`
- **NetUID:** `[TBD]`
- **Owner coldkey:** `5ChzgioczJwukGj94DF9EXwQfT3JFVWrHLrZwrkP8jRbL3AK`
- **Validator hotkey:** `5DfffMWonJjUJgu7Gayx9TkXJ7KwiAdf6hdX67MW5cnt8YM3`
- **Miner hotkey:** `5HgXs9hkMPU1qibSp6AJkmznShzQjhe9x4iEDbDXCgV6FJiJ`

## 6. Go-to-Market Hypotheses

- **First users:** Base wallets (held-token risk warnings), portfolio dashboards, and trading filters — *not* sub-minute snipers (standard 15m snapshot + 10m commit targets mid-horizon survival; optional `SNAPSHOT_PROFILE=fast` runs 3m snapshot + 3m commit).
- **First product:** Public dashboard with a verifiable, auditable track record.
- **Later:** Paid risk-scoring API backed by top-performing miners.

## 7. Known Limitations & Responsible Use

- Checkpoint simulations (1h / 6h / 24h) can miss sell traps toggled on and off between checkpoints.
- Slow rugs occurring after 24 hours are outside v1's label horizon.
- Outputs are probabilities and on-chain evidence only — **not financial advice**, and a high risk score alone does not establish malicious intent.
- Public signals can be imitated by attackers; models must be retrained chronologically.

## 8. 5-Step Demo Video Script

1. Show a batch of new tokens and the validator's baseline scores on the dashboard.
2. Show miners' committed SHA-256 hashes, then the verified reveals.
3. Open a resolved batch (24h+ old) with its block-anchored labels and audit JSON.
4. Compare miner Brier error and skill against the base rate and rule baseline (include misses!).
5. Show the resulting weights set on Bittensor testnet.

## 9. Disclosure of Reused Work / Libraries

- Built with `bittensor>=11,<12`, `web3.py`, `FastAPI`, `Foundry Anvil`, `SQLite`.
- Concept adapted from our Kavel design specification (`docs/design.md`).
- `[Add any additional reused code, templates, or earlier work here.]`
