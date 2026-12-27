"""SQLite schema definition for Kavel."""

from __future__ import annotations

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS pairs (
    pair_address TEXT PRIMARY KEY,
    token_address TEXT NOT NULL,
    weth_address TEXT NOT NULL,
    token_is_token0 INTEGER NOT NULL,
    created_block INTEGER NOT NULL,
    created_tx TEXT NOT NULL,
    created_timestamp INTEGER,
    deployer TEXT,
    funder TEXT,
    snapshot_block INTEGER NOT NULL,
    snapshot_weth_wei TEXT,
    snapshot_token_reserve TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    intake_reason TEXT,
    recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_pairs_status_snapshot ON pairs(status, snapshot_block);
CREATE INDEX IF NOT EXISTS idx_pairs_created_block ON pairs(created_block);
CREATE INDEX IF NOT EXISTS idx_pairs_funder ON pairs(funder);

CREATE TABLE IF NOT EXISTS intake_simulations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pair_address TEXT NOT NULL REFERENCES pairs(pair_address) ON DELETE CASCADE,
    block_number INTEGER NOT NULL,
    passed INTEGER NOT NULL,
    buy_succeeded INTEGER NOT NULL,
    sell_succeeded INTEGER NOT NULL,
    weth_in_wei TEXT NOT NULL,
    weth_out_wei TEXT NOT NULL,
    tax_ratio REAL,
    reason TEXT,
    raw_json TEXT,
    simulated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE INDEX IF NOT EXISTS idx_intake_sim_pair ON intake_simulations(pair_address);

CREATE TABLE IF NOT EXISTS batches (
    batch_id TEXT PRIMARY KEY,
    chain TEXT NOT NULL DEFAULT 'base',
    selection_block INTEGER NOT NULL,
    selection_block_hash TEXT NOT NULL,
    commit_close_at TEXT NOT NULL,
    horizon_block INTEGER NOT NULL,
    largest_funder_share REAL,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS batch_tokens (
    batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    token_address TEXT NOT NULL,
    pair_address TEXT NOT NULL REFERENCES pairs(pair_address) ON DELETE CASCADE,
    snapshot_block INTEGER NOT NULL,
    excluded INTEGER NOT NULL DEFAULT 0,
    exclude_reason TEXT,
    PRIMARY KEY (batch_id, token_address)
);

CREATE TABLE IF NOT EXISTS commits (
    batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    hotkey TEXT NOT NULL,
    commit_hash TEXT NOT NULL,
    committed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (batch_id, hotkey)
);

CREATE TABLE IF NOT EXISTS reveals (
    batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    hotkey TEXT NOT NULL,
    salt TEXT NOT NULL,
    probabilities_json TEXT NOT NULL,
    verified INTEGER NOT NULL DEFAULT 0,
    revealed_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (batch_id, hotkey)
);

CREATE TABLE IF NOT EXISTS labels (
    pair_address TEXT PRIMARY KEY REFERENCES pairs(pair_address) ON DELETE CASCADE,
    snapshot_block INTEGER NOT NULL,
    horizon_block INTEGER NOT NULL,
    label INTEGER NOT NULL CHECK (label IN (0, 1)),
    liquidity_pull INTEGER NOT NULL DEFAULT 0,
    sell_trap INTEGER NOT NULL DEFAULT 0,
    insider_dump INTEGER NOT NULL DEFAULT 0,
    evidence_json TEXT,
    labeled_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);

CREATE TABLE IF NOT EXISTS baseline_predictions (
    batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    token_address TEXT NOT NULL,
    model_name TEXT NOT NULL,
    probability REAL NOT NULL,
    features_json TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (batch_id, token_address, model_name)
);

CREATE TABLE IF NOT EXISTS scores (
    batch_id TEXT NOT NULL REFERENCES batches(batch_id) ON DELETE CASCADE,
    hotkey TEXT NOT NULL,
    miner_brier REAL NOT NULL,
    base_rate_brier REAL NOT NULL,
    rule_baseline_brier REAL NOT NULL,
    reference_brier REAL NOT NULL,
    skill REAL NOT NULL,
    coverage REAL NOT NULL,
    resolved_count INTEGER NOT NULL,
    scored_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (batch_id, hotkey)
);
"""
