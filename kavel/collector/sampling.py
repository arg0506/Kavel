"""Deterministic, anti-manipulation batch sampling helpers."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from web3 import Web3

from kavel.db.store import PairRecord


@dataclass(frozen=True)
class SampleResult:
    selected: list[PairRecord]
    largest_funder_share: float
    deduped_count: int


def _cluster_key(pair: PairRecord) -> str:
    """Return the funding-cluster key for a pair (funder when known, else deployer)."""
    source = pair.funder or pair.deployer or pair.pair_address
    return source.lower()


def _selection_score(selection_block_hash: str, pair_address: str) -> bytes:
    """Deterministic keccak256 rank from a post-launch block hash and pair address."""
    normalized_hash = selection_block_hash.lower().removeprefix("0x")
    normalized_pair = pair_address.lower().removeprefix("0x")
    return bytes(Web3.keccak(hexstr=normalized_hash + normalized_pair))


def sample_batch(
    candidates: list[PairRecord],
    selection_block_hash: str,
    *,
    max_tokens: int | None = None,
    already_seen_funders: set[str] | None = None,
) -> SampleResult:
    """Select candidate pairs using a post-launch block hash.

    Enforces at most one token per funding source (or deployer) per batch/day,
    choosing deterministically by keccak256(selection_block_hash || pair_address).
    Also reports the largest funding cluster share among the input candidates.
    """
    if not candidates:
        return SampleResult(selected=[], largest_funder_share=0.0, deduped_count=0)

    counts = Counter(_cluster_key(pair) for pair in candidates)
    largest_funder_share = max(counts.values()) / len(candidates)

    ranked = sorted(
        candidates,
        key=lambda p: _selection_score(selection_block_hash, p.pair_address),
    )

    seen = {key.lower() for key in (already_seen_funders or set())}
    selected: list[PairRecord] = []
    for pair in ranked:
        key = _cluster_key(pair)
        if key in seen:
            continue
        seen.add(key)
        selected.append(pair)
        if max_tokens is not None and len(selected) >= max_tokens:
            break

    return SampleResult(
        selected=selected,
        largest_funder_share=largest_funder_share,
        deduped_count=len(selected),
    )
