"""Validator batch orchestrator: sampling, commit-reveal, labelling, scoring, and weights."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import bittensor as bt
import httpx

from kavel.collector.sampling import (
    SampleResult,
    funder_concentration_scale,
    sample_batch,
)
from kavel.config import Settings
from kavel.db.store import PairRecord, Store
from kavel.neurons.protocol import (
    CommitRequest,
    CommitResponse,
    RevealRequest,
    RevealResponse,
    TokenSpec,
    sign_http_request,
    verify_commit_reveal,
)
from kavel.scoring.baseline import compute_base_rate
from kavel.scoring.labels import LabelResult
from kavel.scoring.score import (
    DEFAULT_DEDUP_THRESHOLD,
    DEFAULT_MIN_COVERAGE,
    DEFAULT_MIN_RESOLVED,
    MinerScore,
    compute_weights,
    score_miner,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class MinerEndpoint:
    hotkey: str
    url: str  # Base URL, e.g. http://127.0.0.1:8091


@dataclass(frozen=True)
class BatchResolution:
    batch_id: str
    resolved_tokens: int
    base_rate: float
    miner_scores: list[MinerScore]
    weights: dict[str, float]


class Validator:
    """Orchestrates Kavel forecasting batches from sampling to on-chain weights."""

    def __init__(
        self,
        settings: Settings,
        store: Store,
        *,
        wallet: Any | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.wallet = wallet
        self._client = http_client

    def _get_client(self) -> tuple[httpx.Client, bool]:
        if self._client is not None:
            return self._client, False
        return httpx.Client(timeout=15.0), True

    # -- 1. Batch creation & baseline recording --

    def create_batch(
        self,
        *,
        batch_id: str,
        candidates: list[PairRecord],
        selection_block: int,
        selection_block_hash: str,
        rule_baseline_fn: Callable[[PairRecord], float] | None = None,
        max_tokens: int | None = None,
        already_seen_funders: set[str] | None = None,
        commit_close_at: datetime | None = None,
    ) -> SampleResult:
        """Sample candidates deterministically and store batch + validator baselines."""
        sample = sample_batch(
            candidates,
            selection_block_hash,
            max_tokens=max_tokens,
            already_seen_funders=already_seen_funders,
        )
        if not sample.selected:
            return sample

        close_dt = commit_close_at or (
            datetime.now(timezone.utc) + timedelta(minutes=self.settings.commit_window_minutes)
        )
        max_snapshot = max(p.snapshot_block for p in sample.selected)
        horizon_block = max_snapshot + self.settings.horizon_blocks

        self.store.create_batch(
            batch_id=batch_id,
            chain="base",
            selection_block=selection_block,
            selection_block_hash=selection_block_hash,
            commit_close_at=close_dt.isoformat(),
            horizon_block=horizon_block,
            largest_funder_share=sample.largest_funder_share,
            pairs=sample.selected,
        )

        prior_labels = self.store.list_prior_labels(exclude_batch_id=batch_id)
        base_rate = compute_base_rate(prior_labels, smoothing=1.0)
        for pair in sample.selected:
            self.store.save_baseline_prediction(
                batch_id=batch_id,
                token_address=pair.token_address,
                model_name="base_rate",
                probability=base_rate,
            )
            rule_prob = rule_baseline_fn(pair) if rule_baseline_fn is not None else 0.5
            self.store.save_baseline_prediction(
                batch_id=batch_id,
                token_address=pair.token_address,
                model_name="rule_baseline",
                probability=rule_prob,
            )
        return sample

    def exclude_early_rugs(
        self,
        batch_id: str,
        token_addresses: list[str],
        *,
        reason: str = "rug_before_commit_close",
    ) -> None:
        """Remove tokens that rugged before the commit window closed."""
        for token in token_addresses:
            self.store.exclude_batch_token(batch_id, token, reason)

    # -- 2. Commit & reveal collection --

    def _build_commit_request(self, batch_id: str) -> CommitRequest:
        batch = self.store.get_batch(batch_id)
        if batch is None:
            raise ValueError(f"Unknown batch_id: {batch_id}")
        rows = self.store.list_batch_tokens(batch_id, include_excluded=False)
        tokens = [
            TokenSpec(
                address=str(r["token_address"]),
                pair=str(r["pair_address"]),
                snapshot_block=int(r["snapshot_block"]),
            )
            for r in rows
        ]
        return CommitRequest(batch_id=batch_id, chain=str(batch["chain"]), tokens=tokens)

    def collect_commit(self, batch_id: str, miner: MinerEndpoint) -> str | None:
        """Send POST /commit to a miner and store the returned hash."""
        payload = self._build_commit_request(batch_id)
        body = payload.model_dump_json().encode("utf-8")
        headers = {"content-type": "application/json"}
        if self.wallet is not None:
            headers.update(
                sign_http_request(
                    self.wallet,
                    method="POST",
                    path="/commit",
                    body=body,
                    receiver_ss58=miner.hotkey,
                )
            )

        client, owns = self._get_client()
        try:
            resp = client.post(f"{miner.url.rstrip('/')}/commit", content=body, headers=headers)
            resp.raise_for_status()
            parsed = CommitResponse.model_validate(resp.json())
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Commit failed for %s on %s: %s", miner.hotkey, batch_id, exc)
            return None
        finally:
            if owns:
                client.close()

        self.store.save_commit(batch_id=batch_id, hotkey=miner.hotkey, commit_hash=parsed.hash)
        return parsed.hash

    def collect_reveal(self, batch_id: str, miner: MinerEndpoint) -> bool:
        """Send POST /reveal to a miner, verify against stored commit, and persist result."""
        commit_row = self.store.get_commit(batch_id, miner.hotkey)
        if commit_row is None:
            logger.warning("No commit found for %s on %s; skipping reveal", miner.hotkey, batch_id)
            return False

        payload = RevealRequest(batch_id=batch_id)
        body = payload.model_dump_json().encode("utf-8")
        headers = {"content-type": "application/json"}
        if self.wallet is not None:
            headers.update(
                sign_http_request(
                    self.wallet,
                    method="POST",
                    path="/reveal",
                    body=body,
                    receiver_ss58=miner.hotkey,
                )
            )

        client, owns = self._get_client()
        try:
            resp = client.post(f"{miner.url.rstrip('/')}/reveal", content=body, headers=headers)
            resp.raise_for_status()
            parsed = RevealResponse.model_validate(resp.json())
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("Reveal failed for %s on %s: %s", miner.hotkey, batch_id, exc)
            self.store.save_reveal(
                batch_id=batch_id,
                hotkey=miner.hotkey,
                salt="",
                probabilities={},
                verified=False,
            )
            return False
        finally:
            if owns:
                client.close()

        ok, normalized, reason = verify_commit_reveal(
            expected_hash=str(commit_row["commit_hash"]),
            batch_id=batch_id,
            hotkey=miner.hotkey,
            salt=parsed.salt,
            probabilities=parsed.probabilities,
        )
        if not ok:
            logger.warning("Reveal mismatch for %s on %s: %s", miner.hotkey, batch_id, reason)
        self.store.save_reveal(
            batch_id=batch_id,
            hotkey=miner.hotkey,
            salt=parsed.salt,
            probabilities=normalized or {},
            verified=ok,
        )
        return ok

    # -- 3. Resolution, scoring, and weights --

    def resolve_and_score_batch(
        self,
        batch_id: str,
        *,
        label_fn: Callable[[PairRecord], LabelResult] | None = None,
        min_resolved: int = DEFAULT_MIN_RESOLVED,
        min_coverage: float = DEFAULT_MIN_COVERAGE,
        dedup_threshold: float = DEFAULT_DEDUP_THRESHOLD,
    ) -> BatchResolution:
        """Resolve labels for non-excluded batch tokens, score miners, and compute weights."""
        token_rows = self.store.list_batch_tokens(batch_id, include_excluded=False)
        labels_by_token: dict[str, int] = {}

        for row in token_rows:
            pair_addr = str(row["pair_address"])
            token_addr = str(row["token_address"]).lower()
            existing = self.store.get_label(pair_addr)
            if existing is not None:
                labels_by_token[token_addr] = int(existing["label"])
                continue
            if label_fn is None:
                continue
            pair = self.store.get_pair(pair_addr)
            if pair is None:
                continue
            result = label_fn(pair)
            self.store.save_label(
                pair_address=result.pair_address,
                snapshot_block=result.snapshot_block,
                horizon_block=result.horizon_block,
                label=result.label,
                liquidity_pull=result.liquidity_pull,
                sell_trap=result.sell_trap,
                insider_dump=result.insider_dump,
                evidence=result.evidence,
            )
            labels_by_token[token_addr] = result.label

        if not labels_by_token:
            raise ValueError(f"No resolved labels available for batch {batch_id}.")

        base_preds = self.store.get_baseline_predictions(batch_id, "base_rate")
        rule_preds = self.store.get_baseline_predictions(batch_id, "rule_baseline")
        prior_labels = self.store.list_prior_labels(exclude_batch_id=batch_id)
        base_rate = (
            next(iter(base_preds.values()))
            if base_preds
            else compute_base_rate(prior_labels, smoothing=1.0)
        )
        effective_rule_preds = {t: rule_preds.get(t, base_rate) for t in labels_by_token}

        commits = self.store.list_commits(batch_id)
        reveals_by_hotkey = {r["hotkey"]: r for r in self.store.list_reveals(batch_id)}

        miner_scores: list[MinerScore] = []
        for commit_row in commits:
            hotkey = str(commit_row["hotkey"])
            reveal = reveals_by_hotkey.get(hotkey)
            preds: dict[str, float | None] = {}
            if reveal and reveal["verified"]:
                preds = {str(k).lower(): float(v) for k, v in reveal["probabilities"].items()}
            score = score_miner(
                hotkey,
                preds,
                labels_by_token,
                base_rate=base_rate,
                rule_baseline_preds=effective_rule_preds,
            )
            self.store.save_score(
                batch_id=batch_id,
                hotkey=hotkey,
                miner_brier=score.miner_brier,
                base_rate_brier=score.base_rate_brier,
                rule_baseline_brier=score.rule_baseline_brier,
                reference_brier=score.reference_brier,
                skill=score.skill,
                coverage=score.coverage,
                resolved_count=score.resolved_count,
            )
            miner_scores.append(score)

        weights = compute_weights(
            miner_scores,
            min_resolved=min_resolved,
            min_coverage=min_coverage,
            dedup_threshold=dedup_threshold,
        )
        self.store.update_batch_status(batch_id, "resolved")

        return BatchResolution(
            batch_id=batch_id,
            resolved_tokens=len(labels_by_token),
            base_rate=base_rate,
            miner_scores=miner_scores,
            weights=weights,
        )

    def set_weights_on_chain(
        self,
        weights_by_hotkey: Mapping[str, float],
        *,
        uids_by_hotkey: Mapping[str, int],
        largest_funder_share: float | None = None,
        burn_uid: int | None = 0,
        dry_run: bool = False,
    ) -> dict[int, float]:
        """Submit normalized weights via Bittensor 11 bt.set_weights.

        Applies `funder_concentration_scale` when `largest_funder_share` is provided so
        planted-rug syndicates cannot harvest full emissions. Any tapered/quarantined or
        zero-skill emission share routes to `burn_uid` (default UID 0).
        """
        raw = {
            uids_by_hotkey[hk]: float(w)
            for hk, w in weights_by_hotkey.items()
            if hk in uids_by_hotkey and w > 0.0
        }
        scale = funder_concentration_scale(largest_funder_share)
        uid_weights: dict[int, float] = {}
        if raw and scale > 0.0:
            total_raw = sum(raw.values())
            for uid, w in raw.items():
                uid_weights[uid] = (w / total_raw) * scale
            if scale < 1.0 and burn_uid is not None:
                uid_weights[burn_uid] = uid_weights.get(burn_uid, 0.0) + (1.0 - scale)
        elif burn_uid is not None:
            uid_weights = {burn_uid: 1.0}
            logger.info("No positive eligible weights; routing 100%% to burn UID %d.", burn_uid)
        else:
            logger.info("No positive eligible weights; withholding emission weight update.")
            return {}

        if dry_run:
            logger.info("Dry-run weights: %s", uid_weights)
            return uid_weights

        if self.settings.bt_netuid is None:
            raise ValueError("BT_NETUID must be set before submitting weights on chain.")
        if self.wallet is None:
            raise ValueError("Validator wallet is required to submit weights on chain.")

        uids = sorted(uid_weights)
        vals = [uid_weights[uid] for uid in uids]
        bt.set_weights(
            self.settings.bt_netuid,
            vals,
            uids=uids,
            wallet=self.wallet,
            network=self.settings.bt_network,
        )
        return uid_weights

    # -- 4. Public auditability export --

    def export_batch_audit(self, batch_id: str) -> dict[str, Any]:
        """Export a self-contained reproducibility bundle for a batch."""
        batch = self.store.get_batch(batch_id)
        if batch is None:
            raise ValueError(f"Unknown batch_id: {batch_id}")
        tokens = self.store.list_batch_tokens(batch_id, include_excluded=True)
        labels = {
            str(t["pair_address"]): self.store.get_label(str(t["pair_address"]))
            for t in tokens
        }
        return {
            "batch": batch,
            "tokens": tokens,
            "baselines": {
                "base_rate": self.store.get_baseline_predictions(batch_id, "base_rate"),
                "rule_baseline": self.store.get_baseline_predictions(batch_id, "rule_baseline"),
            },
            "commits": self.store.list_commits(batch_id),
            "reveals": self.store.list_reveals(batch_id),
            "labels": {k: v for k, v in labels.items() if v is not None},
            "scores": self.store.list_scores(batch_id),
        }
