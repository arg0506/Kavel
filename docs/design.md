# Kavel: Bittensor subnet design

*Draft · 27 December 2026 · for the 2026 Bittensor Global Hackathon, Build a Subnet track*

## Summary

Kavel is a Bittensor subnet where miners estimate the chance that a newly launched token will be rugged or become unsellable within 24 hours. Predictions are made when the token is 15 minutes old. Validators resolve them from on-chain data, and miners earn only by beating a simple public baseline.

It is a forecasting contest, not a prediction market: nobody trades or stakes on outcomes.

Status: design only. Nothing here has been built or measured yet.

## Problem

Buyers of new tokens have little time to judge them. Existing scanners mostly report what a contract looks like now. Kavel asks a different question: what is likely to happen next? Its planned users are wallets and trading tools that want a risk probability.

## Scope of the first version

| Setting | Choice | Reason |
| --- | --- | --- |
| Chain | Base | EVM tooling makes trade simulation straightforward |
| Pools | New WETH pairs on Uniswap v2 | Liquidity removal is easy to measure |
| Minimum liquidity | 1 WETH at snapshot | Filters out trivial tokens |
| Prediction point | 15 minutes after the pair is created | Some trading history exists |
| Horizon | 24 hours | Gives several resolved batches before the deadline |

These thresholds are starting values. Research on Solana found early differences between rug and non-rug tokens, but that does not show the same holds on Base.

## Problems and fixes

| Problem | Fix | What remains |
| --- | --- | --- |
| 7–14 day labels are too slow | Resolve after 24 hours | Slower rugs are missed |
| Creators predict their own rugs | Random sampling, one token per funding source per day | A well-funded attacker can still plant some tokens |
| Honeypots already active are not predictions | Exclude them at intake with a trade simulation | Simulation can miss conditions aimed at specific wallets |
| Miners relay free scanners | Pay only for beating a baseline | A better private scanner still counts, which is acceptable |
| “Always rug” looks accurate | Brier score against baseline and base rate | Needs enough tokens to be stable |
| Vague labels | Fixed rules at fixed blocks | Some cases will still be debatable |
| Miners copy each other | Commit, then reveal | One operator can run several hotkeys |

## How one batch works

1. The collector records new pairs.
2. At 15 minutes, the intake filter drops tokens that already cannot be sold, lose more than half their value to transfer tax, or have had liquidity removed.
3. The validator picks tokens using a hash of a block produced after they launched, so creators cannot know which will be picked.
4. The validator sends each miner the token list and snapshot block.
5. Within 10 minutes, miners return a hash of their probabilities, a secret salt, their hotkey and the batch ID.
6. After the commit window closes, miners reveal. A mismatch counts as missing.
7. Twenty-four hours after the snapshot, the validator labels each token and scores the miners.
8. The validator sets weights.

## Label rules

A token is labelled **1 (bad)** if any rule below is true between the snapshot block and 24 hours later. Otherwise it is **0**.

| Rule | Definition |
| --- | --- |
| Liquidity pull | Liquidity burns withdraw at least 80% of the pool’s snapshot WETH |
| Sell trap | A simulated buy then sell from a fresh address fails, or returns under 50% of the WETH spent, at 1, 6 or 24 hours |
| Insider dump | The creator, or wallets it funded, sell enough to remove at least 80% of the pool’s snapshot WETH |

A price fall caused by ordinary holders selling is not a rug.

Base produces a block about every 2 seconds, so 24 hours is about 43,200 blocks. The validator uses block numbers, not clock time, so that validators reach the same labels. Labelling needs an archive node.

Checkpoint simulations can miss a trap switched on and off between them. State this limit in the submission.

## Scoring

For each token, a miner’s error is the Brier score:

`error = (probability − label)²`

Lower is better. A missing prediction is treated as 0.5.

The validator compares each miner with the better of two references, measured over the same tokens:

- **Base rate:** the share of bad tokens in earlier resolved batches.
- **Rule baseline:** a fixed public model using on-chain checks, such as ownership, mint rights, liquidity lock and holder concentration.

`skill = max(0, reference error − miner error)`

Weights are each miner’s skill divided by the total skill, over a rolling window.

- A miner needs at least 50 resolved tokens and 80% coverage before earning.
- If no miner beats the reference, no miner should be rewarded. Confirm how to burn or withhold emissions with the current Bittensor documentation.
- Near-identical prediction sets share one reward.

The rule baseline is computed by the validator itself. Results from external scanners can change over time, so they are used only for reporting.

## Stopping manipulation

- **Planted tokens:** select one token per deployer or funding source each day. Tracing funders is imperfect.
- **Volume:** an attacker’s advantage grows with their share of the sample. Report the largest funding cluster in every batch.
- **Late information:** commits close 25 minutes after launch, long before resolution. A rug before the commit closes is removed from that batch.
- **Copying:** reveals open only after all commits close.
- **Validator leakage:** every validator should publish its sample, predictions, labels and block numbers so others can recompute them.

## Architecture

| Part | Job |
| --- | --- |
| Collector | Watches the pair factory and stores snapshots |
| Intake filter | Runs trade simulations on a fork |
| Miner | FastAPI service running any model |
| Validator | Samples, collects commits and reveals, labels, scores, sets weights |
| Database | Keeps snapshots, commits, labels and scores |
| Dashboard | Shows live tokens, resolved results and miner skill |

Suggested stack: Python, FastAPI, web3.py, Foundry’s Anvil for simulation and SQLite.

## Protocol

Bittensor 11 removed Axon, Dendrite and Synapse, so validators and miners use HTTP requests signed with hotkeys.

`POST /commit`

```json
{"batch_id": "b042", "chain": "base",
 "tokens": [{"address": "0x…", "pair": "0x…", "snapshot_block": 123456}]}
```

Returns `{"hash": "…"}`.

`POST /reveal`

```json
{"batch_id": "b042"}
```

Returns `{"salt": "…", "probabilities": {"0x…": 0.82}}`.

## Testnet setup

```bash
pip install "bittensor>=11,<12"
btcli wallet create -w owner
btcli wallet create -w validator
btcli wallet create -w miner
btcli -n test tx register-subnet -w owner
```

Request test TAO first. Then register the validator and miner, stake to the validator and set weights. Check command names with `btcli tx --help`. Keep wallet keys off the machine that runs token simulations.

## Proof and go/no-go tests

Run these in the first three days.

| Question | Result | Stop or change if |
| --- | --- | --- |
| How many tokens pass intake each day? |  | Too few to reach 50 quickly |
| What share become bad within 24 hours? |  | Almost all or almost none |
| Does a trained model beat the rule baseline? |  | No improvement |
| Do hand-checked labels match the rules? |  | Frequent wrong labels |

Train on older tokens and test on later ones. Use only information available at each snapshot. Historical data is for training; show only live predictions as evidence.

## Plan to 12 January

| Dates | Work |
| --- | --- |
| 27–29 Dec | Collector, intake filter, labeller; start recording tokens |
| 30 Dec – 1 Jan | Baseline, reference miner, commit and reveal; start live predictions |
| 2–5 Jan | Testnet deployment and validator |
| 6–8 Jan | Attack tests, dashboard |
| 9–11 Jan | Results, video, deck, README |
| 12 Jan | Submit early and check the deadline’s time zone |

## Go-to-market

These are hypotheses to test.

- **First users:** developers of wallets and trading bots on Base.
- **First product:** a public dashboard with a track record.
- **Later:** a paid risk API.
- **Difference from scanners:** a probability about future behaviour, with a published record of how often it was right.

The forecast-then-resolve design is also used by other forecasting projects, so pitch the token-risk application and anti-manipulation rules, not the pattern itself.

## Risks

- A wrong high score could harm an honest project. Show probabilities and evidence, never call a token a scam on a forecast alone.
- Outputs are information, not financial advice.
- Public signals can be imitated by scammers, so models need retraining.

## Submission checklist

- [ ] Open-source repo with setup steps and technical docs
- [ ] Working prototype
- [ ] Live testnet deployment and NetUID
- [ ] Demo video
- [ ] Pitch deck or written go-to-market summary
- [ ] Disclosure of reused code or earlier work

## Demo script

1. Show a batch of new tokens and the baseline scores.
2. Show miners’ committed hashes, then the reveals.
3. Open a batch from at least a day earlier with its labels.
4. Compare miner error with the baseline.
5. Show the weights on testnet.

Report the real results, including misses.
