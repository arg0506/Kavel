"""SQLite repository for Kavel state."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kavel.db.schema import SCHEMA_SQL


@dataclass(frozen=True)
class PairRecord:
    pair_address: str
    token_address: str
    weth_address: str
    token_is_token0: bool
    created_block: int
    created_tx: str
    snapshot_block: int
    created_timestamp: int | None = None
    deployer: str | None = None
    funder: str | None = None
    snapshot_weth_wei: int | None = None
    snapshot_token_reserve: int | None = None
    status: str = "pending"
    intake_reason: str | None = None


def _row_to_pair(row: sqlite3.Row) -> PairRecord:
    return PairRecord(
        pair_address=row["pair_address"],
        token_address=row["token_address"],
        weth_address=row["weth_address"],
        token_is_token0=bool(row["token_is_token0"]),
        created_block=row["created_block"],
        created_tx=row["created_tx"],
        created_timestamp=row["created_timestamp"],
        deployer=row["deployer"],
        funder=row["funder"],
        snapshot_block=row["snapshot_block"],
        snapshot_weth_wei=(
            int(row["snapshot_weth_wei"]) if row["snapshot_weth_wei"] is not None else None
        ),
        snapshot_token_reserve=(
            int(row["snapshot_token_reserve"])
            if row["snapshot_token_reserve"] is not None
            else None
        ),
        status=row["status"],
        intake_reason=row["intake_reason"],
    )


class Store:
    """Thin, synchronous SQLite store with WAL mode enabled."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        if str(self.db_path) != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL")
        self.init_schema()

    def init_schema(self) -> None:
        self._conn.executescript(SCHEMA_SQL)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> Store:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    # -- Metadata / cursors --

    def get_meta(self, key: str) -> str | None:
        row = self._conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else None

    def set_meta(self, key: str, value: str) -> None:
        self._conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
        self._conn.commit()

    def get_last_scanned_block(self) -> int | None:
        raw = self.get_meta("last_scanned_block")
        return int(raw) if raw is not None else None

    def set_last_scanned_block(self, block_number: int) -> None:
        self.set_meta("last_scanned_block", str(block_number))

    # -- Pairs --

    def upsert_pair(self, pair: PairRecord) -> None:
        self._conn.execute(
            """
            INSERT INTO pairs (
                pair_address, token_address, weth_address, token_is_token0,
                created_block, created_tx, created_timestamp, deployer, funder,
                snapshot_block, snapshot_weth_wei, snapshot_token_reserve,
                status, intake_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(pair_address) DO NOTHING
            """,
            (
                pair.pair_address,
                pair.token_address,
                pair.weth_address,
                int(pair.token_is_token0),
                pair.created_block,
                pair.created_tx,
                pair.created_timestamp,
                pair.deployer,
                pair.funder,
                pair.snapshot_block,
                str(pair.snapshot_weth_wei) if pair.snapshot_weth_wei is not None else None,
                (
                    str(pair.snapshot_token_reserve)
                    if pair.snapshot_token_reserve is not None
                    else None
                ),
                pair.status,
                pair.intake_reason,
            ),
        )
        self._conn.commit()

    def get_pair(self, pair_address: str) -> PairRecord | None:
        row = self._conn.execute(
            "SELECT * FROM pairs WHERE pair_address = ?", (pair_address,)
        ).fetchone()
        return _row_to_pair(row) if row else None

    def list_pairs_due_for_snapshot(self, current_block: int) -> list[PairRecord]:
        rows = self._conn.execute(
            """
            SELECT * FROM pairs
            WHERE status = 'pending' AND snapshot_block <= ?
            ORDER BY snapshot_block ASC, pair_address ASC
            """,
            (current_block,),
        ).fetchall()
        return [_row_to_pair(row) for row in rows]

    def list_pairs_by_status(self, status: str) -> list[PairRecord]:
        rows = self._conn.execute(
            "SELECT * FROM pairs WHERE status = ? ORDER BY snapshot_block ASC, pair_address ASC",
            (status,),
        ).fetchall()
        return [_row_to_pair(row) for row in rows]

    def record_snapshot(
        self,
        pair_address: str,
        weth_wei: int,
        token_reserve: int,
        status: str,
        intake_reason: str | None = None,
    ) -> None:
        self._conn.execute(
            """
            UPDATE pairs
            SET snapshot_weth_wei = ?,
                snapshot_token_reserve = ?,
                status = ?,
                intake_reason = ?
            WHERE pair_address = ?
            """,
            (str(weth_wei), str(token_reserve), status, intake_reason, pair_address),
        )
        self._conn.commit()

    def update_pair_status(
        self, pair_address: str, status: str, intake_reason: str | None = None
    ) -> None:
        self._conn.execute(
            "UPDATE pairs SET status = ?, intake_reason = ? WHERE pair_address = ?",
            (status, intake_reason, pair_address),
        )
        self._conn.commit()

    def count_pairs_by_status(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT status, COUNT(*) AS count FROM pairs GROUP BY status"
        ).fetchall()
        return {str(row["status"]): int(row["count"]) for row in rows}

    # -- Intake simulations --

    def record_intake_simulation(
        self,
        *,
        pair_address: str,
        block_number: int,
        passed: bool,
        buy_succeeded: bool,
        sell_succeeded: bool,
        weth_in_wei: int,
        weth_out_wei: int,
        tax_ratio: float | None = None,
        reason: str | None = None,
        raw: dict[str, Any] | None = None,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO intake_simulations (
                pair_address, block_number, passed, buy_succeeded, sell_succeeded,
                weth_in_wei, weth_out_wei, tax_ratio, reason, raw_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pair_address,
                block_number,
                int(passed),
                int(buy_succeeded),
                int(sell_succeeded),
                str(weth_in_wei),
                str(weth_out_wei),
                tax_ratio,
                reason,
                json.dumps(raw) if raw is not None else None,
            ),
        )
        self._conn.commit()

    # -- Labels --

    def save_label(
        self,
        *,
        pair_address: str,
        snapshot_block: int,
        horizon_block: int,
        label: int,
        liquidity_pull: bool,
        sell_trap: bool,
        insider_dump: bool,
        evidence: dict[str, Any] | None = None,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO labels (
                pair_address, snapshot_block, horizon_block, label,
                liquidity_pull, sell_trap, insider_dump, evidence_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(pair_address) DO UPDATE SET
                label = excluded.label,
                liquidity_pull = excluded.liquidity_pull,
                sell_trap = excluded.sell_trap,
                insider_dump = excluded.insider_dump,
                evidence_json = excluded.evidence_json
            """,
            (
                pair_address,
                snapshot_block,
                horizon_block,
                label,
                int(liquidity_pull),
                int(sell_trap),
                int(insider_dump),
                json.dumps(evidence) if evidence is not None else None,
            ),
        )
        self._conn.commit()

    def get_label(self, pair_address: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM labels WHERE pair_address = ?", (pair_address,)
        ).fetchone()
        if row is None:
            return None
        return {
            "pair_address": str(row["pair_address"]),
            "snapshot_block": int(row["snapshot_block"]),
            "horizon_block": int(row["horizon_block"]),
            "label": int(row["label"]),
            "liquidity_pull": bool(row["liquidity_pull"]),
            "sell_trap": bool(row["sell_trap"]),
            "insider_dump": bool(row["insider_dump"]),
            "evidence": json.loads(row["evidence_json"]) if row["evidence_json"] else {},
            "labeled_at": str(row["labeled_at"]),
        }

    def list_prior_labels(self, *, exclude_batch_id: str | None = None) -> list[int]:
        if exclude_batch_id is not None:
            rows = self._conn.execute(
                """
                SELECT l.label FROM labels l
                WHERE NOT EXISTS (
                    SELECT 1 FROM batch_tokens bt
                    WHERE bt.pair_address = l.pair_address AND bt.batch_id = ?
                )
                ORDER BY l.horizon_block ASC
                """,
                (exclude_batch_id,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT label FROM labels ORDER BY horizon_block ASC"
            ).fetchall()
        return [int(row["label"]) for row in rows]

    # -- Batches & batch tokens --

    def create_batch(
        self,
        *,
        batch_id: str,
        chain: str,
        selection_block: int,
        selection_block_hash: str,
        commit_close_at: str,
        horizon_block: int,
        largest_funder_share: float,
        pairs: list[PairRecord],
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO batches (
                batch_id, chain, selection_block, selection_block_hash,
                commit_close_at, horizon_block, largest_funder_share, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'open')
            """,
            (
                batch_id,
                chain,
                selection_block,
                selection_block_hash,
                commit_close_at,
                horizon_block,
                largest_funder_share,
            ),
        )
        for pair in pairs:
            self._conn.execute(
                """
                INSERT INTO batch_tokens (
                    batch_id, token_address, pair_address, snapshot_block, excluded
                ) VALUES (?, ?, ?, ?, 0)
                """,
                (batch_id, pair.token_address, pair.pair_address, pair.snapshot_block),
            )
            self._conn.execute(
                "UPDATE pairs SET status = 'batched' WHERE pair_address = ?",
                (pair.pair_address,),
            )
        self._conn.commit()

    def get_batch(self, batch_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM batches WHERE batch_id = ?", (batch_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_batches(self, *, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM batches ORDER BY selection_block DESC, created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def update_batch_status(self, batch_id: str, status: str) -> None:
        self._conn.execute(
            "UPDATE batches SET status = ? WHERE batch_id = ?",
            (status, batch_id),
        )
        self._conn.commit()

    def list_batch_tokens(
        self, batch_id: str, *, include_excluded: bool = False
    ) -> list[dict[str, Any]]:
        if include_excluded:
            rows = self._conn.execute(
                "SELECT * FROM batch_tokens WHERE batch_id = ? ORDER BY token_address ASC",
                (batch_id,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT * FROM batch_tokens
                WHERE batch_id = ? AND excluded = 0
                ORDER BY token_address ASC
                """,
                (batch_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def exclude_batch_token(self, batch_id: str, token_address: str, reason: str) -> None:
        self._conn.execute(
            """
            UPDATE batch_tokens
            SET excluded = 1, exclude_reason = ?
            WHERE batch_id = ? AND lower(token_address) = lower(?)
            """,
            (reason, batch_id, token_address),
        )
        self._conn.execute(
            """
            UPDATE pairs SET status = 'excluded_early_rug', intake_reason = ?
            WHERE lower(token_address) = lower(?)
            """,
            (reason, token_address),
        )
        self._conn.commit()

    # -- Commits & reveals --

    def save_commit(self, *, batch_id: str, hotkey: str, commit_hash: str) -> None:
        self._conn.execute(
            """
            INSERT INTO commits (batch_id, hotkey, commit_hash)
            VALUES (?, ?, ?)
            ON CONFLICT(batch_id, hotkey) DO NOTHING
            """,
            (batch_id, hotkey, commit_hash),
        )
        self._conn.commit()

    def get_commit(self, batch_id: str, hotkey: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT * FROM commits WHERE batch_id = ? AND hotkey = ?",
            (batch_id, hotkey),
        ).fetchone()
        return dict(row) if row else None

    def list_commits(self, batch_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM commits WHERE batch_id = ? ORDER BY hotkey ASC",
            (batch_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def save_reveal(
        self,
        *,
        batch_id: str,
        hotkey: str,
        salt: str,
        probabilities: dict[str, float],
        verified: bool,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO reveals (batch_id, hotkey, salt, probabilities_json, verified)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(batch_id, hotkey) DO NOTHING
            """,
            (batch_id, hotkey, salt, json.dumps(probabilities), int(verified)),
        )
        self._conn.commit()

    def list_reveals(self, batch_id: str) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT * FROM reveals WHERE batch_id = ? ORDER BY hotkey ASC",
            (batch_id,),
        ).fetchall()
        results: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["verified"] = bool(item["verified"])
            item["probabilities"] = json.loads(item.pop("probabilities_json"))
            results.append(item)
        return results

    # -- Baselines & scores --

    def save_baseline_prediction(
        self,
        *,
        batch_id: str,
        token_address: str,
        model_name: str,
        probability: float,
        features: dict[str, Any] | None = None,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO baseline_predictions (
                batch_id, token_address, model_name, probability, features_json
            ) VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(batch_id, token_address, model_name) DO UPDATE SET
                probability = excluded.probability,
                features_json = excluded.features_json
            """,
            (
                batch_id,
                token_address,
                model_name,
                probability,
                json.dumps(features) if features is not None else None,
            ),
        )
        self._conn.commit()

    def get_baseline_predictions(self, batch_id: str, model_name: str) -> dict[str, float]:
        rows = self._conn.execute(
            """
            SELECT token_address, probability FROM baseline_predictions
            WHERE batch_id = ? AND model_name = ?
            """,
            (batch_id, model_name),
        ).fetchall()
        return {str(row["token_address"]).lower(): float(row["probability"]) for row in rows}

    def save_score(
        self,
        *,
        batch_id: str,
        hotkey: str,
        miner_brier: float,
        base_rate_brier: float,
        rule_baseline_brier: float,
        reference_brier: float,
        skill: float,
        coverage: float,
        resolved_count: int,
    ) -> None:
        self._conn.execute(
            """
            INSERT INTO scores (
                batch_id, hotkey, miner_brier, base_rate_brier, rule_baseline_brier,
                reference_brier, skill, coverage, resolved_count
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(batch_id, hotkey) DO UPDATE SET
                miner_brier = excluded.miner_brier,
                base_rate_brier = excluded.base_rate_brier,
                rule_baseline_brier = excluded.rule_baseline_brier,
                reference_brier = excluded.reference_brier,
                skill = excluded.skill,
                coverage = excluded.coverage,
                resolved_count = excluded.resolved_count
            """,
            (
                batch_id,
                hotkey,
                miner_brier,
                base_rate_brier,
                rule_baseline_brier,
                reference_brier,
                skill,
                coverage,
                resolved_count,
            ),
        )
        self._conn.commit()

    def list_scores(self, batch_id: str | None = None) -> list[dict[str, Any]]:
        if batch_id is not None:
            rows = self._conn.execute(
                "SELECT * FROM scores WHERE batch_id = ? ORDER BY skill DESC, hotkey ASC",
                (batch_id,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM scores ORDER BY scored_at DESC, skill DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def list_recent_pairs(self, *, limit: int = 50) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT p.*, l.label, l.liquidity_pull, l.sell_trap, l.insider_dump
            FROM pairs p
            LEFT JOIN labels l ON l.pair_address = p.pair_address
            ORDER BY p.created_block DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]

    def overview_stats(self) -> dict[str, Any]:
        pair_counts = self.count_pairs_by_status()
        batch_rows = self._conn.execute(
            "SELECT status, COUNT(*) AS count FROM batches GROUP BY status"
        ).fetchall()
        batch_counts = {str(row["status"]): int(row["count"]) for row in batch_rows}
        label_row = self._conn.execute(
            "SELECT COUNT(*) AS total, COALESCE(SUM(label), 0) AS bad FROM labels"
        ).fetchone()
        total_labels = int(label_row["total"]) if label_row else 0
        bad_labels = int(label_row["bad"]) if label_row else 0
        return {
            "pairs_total": sum(pair_counts.values()),
            "pairs_by_status": pair_counts,
            "batches_by_status": batch_counts,
            "resolved_labels": total_labels,
            "bad_labels": bad_labels,
            "base_rate": (bad_labels / total_labels) if total_labels > 0 else None,
        }
