"""Public reference baselines: historical base rate and deterministic rule model."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

# Common ERC-20 mint(address,uint256) 4-byte selector (0x40c10f19)
MINT_SELECTOR_BYTES = bytes.fromhex("40c10f19")
BURN_ADDRESSES = frozenset(
    {
        "0x0000000000000000000000000000000000000000",
        "0x000000000000000000000000000000000000dead",
    }
)


def compute_base_rate(prior_labels: Sequence[int], *, default: float = 0.5) -> float:
    """Share of bad tokens (label == 1) in earlier resolved batches."""
    if not prior_labels:
        return default
    bad = sum(1 for y in prior_labels if y == 1)
    return bad / len(prior_labels)


def bytecode_has_mint_selector(bytecode: bytes) -> bool:
    """Heuristic check for the standard mint(address,uint256) selector in bytecode."""
    return MINT_SELECTOR_BYTES in bytecode


def is_renounced_owner(owner_address: str | None) -> bool:
    """Return True if ownership is zero/dead or absent."""
    if owner_address is None:
        return True
    return owner_address.lower() in BURN_ADDRESSES


@dataclass(frozen=True)
class RuleBaselineFeatures:
    """On-chain features computed directly by the validator at snapshot block."""

    owner_renounced: bool
    has_mint_function: bool
    lp_locked_ratio: float  # [0.0, 1.0]
    top10_holder_share: float  # [0.0, 1.0]


def score_rule_baseline(features: RuleBaselineFeatures) -> float:
    """Deterministic public rule baseline returning a risk probability in [0.0, 1.0].

    Weights are starting constants to calibrate once real Base data is collected.
    """
    lp_locked = max(0.0, min(1.0, features.lp_locked_ratio))
    top10 = max(0.0, min(1.0, features.top10_holder_share))

    risk = 0.10
    if not features.owner_renounced:
        risk += 0.25
    if features.has_mint_function:
        risk += 0.20
    risk += 0.30 * (1.0 - lp_locked)
    risk += 0.15 * top10
    return max(0.0, min(1.0, risk))
