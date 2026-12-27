"""Commit-reveal protocol models, hash verification, and Bittensor 11 HTTP auth wrappers."""

from __future__ import annotations

import hashlib
import hmac
import json
import math
import secrets
from collections.abc import Mapping
from typing import Any

import bittensor as bt
from pydantic import BaseModel, Field, field_validator


class TokenSpec(BaseModel):
    address: str
    pair: str
    snapshot_block: int


class CommitRequest(BaseModel):
    batch_id: str = Field(min_length=1)
    chain: str = "base"
    tokens: list[TokenSpec]


class CommitResponse(BaseModel):
    hash: str = Field(min_length=1)


class RevealRequest(BaseModel):
    batch_id: str = Field(min_length=1)


class RevealResponse(BaseModel):
    salt: str = Field(min_length=1)
    probabilities: dict[str, float]

    @field_validator("probabilities")
    @classmethod
    def _validate_probabilities(cls, value: dict[str, float]) -> dict[str, float]:
        for token, prob in value.items():
            if not isinstance(prob, (int, float)) or isinstance(prob, bool):
                raise ValueError(f"Invalid probability for {token}: {prob!r}")
            if not math.isfinite(prob) or prob < 0.0 or prob > 1.0:
                raise ValueError(f"Probability for {token} must be finite in [0, 1], got {prob!r}")
        return {token.lower(): float(prob) for token, prob in value.items()}


def generate_salt(num_bytes: int = 16) -> str:
    """Return a random hex salt for commit-reveal hashing."""
    return secrets.token_hex(num_bytes)


def normalize_probabilities(probabilities: Mapping[str, float]) -> dict[str, float]:
    """Validate finite [0, 1] probabilities, lowercase keys, and round to 8 decimals."""
    normalized: dict[str, float] = {}
    for token, prob in probabilities.items():
        if isinstance(prob, bool) or not isinstance(prob, (int, float)):
            raise ValueError(f"Invalid probability type for {token}: {prob!r}")
        val = float(prob)
        if not math.isfinite(val) or val < 0.0 or val > 1.0:
            raise ValueError(f"Probability for {token} must be finite in [0, 1], got {prob!r}")
        normalized[token.lower()] = round(val, 8)
    return dict(sorted(normalized.items()))


def compute_commit_hash(
    *,
    batch_id: str,
    hotkey: str,
    salt: str,
    probabilities: Mapping[str, float],
) -> str:
    """Compute canonical SHA-256 commit digest bound to batch, hotkey, salt, and predictions."""
    canonical = {
        "batch_id": batch_id,
        "hotkey": hotkey,
        "salt": salt,
        "probabilities": normalize_probabilities(probabilities),
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def verify_commit_reveal(
    *,
    expected_hash: str,
    batch_id: str,
    hotkey: str,
    salt: str,
    probabilities: Mapping[str, float],
) -> tuple[bool, dict[str, float] | None, str | None]:
    """Verify a reveal against a previously committed hash.

    Returns (ok, normalized_probabilities_or_none, error_reason_or_none).
    """
    try:
        normalized = normalize_probabilities(probabilities)
    except ValueError as exc:
        return False, None, f"invalid_probabilities: {exc}"

    actual_hash = compute_commit_hash(
        batch_id=batch_id,
        hotkey=hotkey,
        salt=salt,
        probabilities=normalized,
    )
    if not hmac.compare_digest(actual_hash.lower(), expected_hash.strip().lower()):
        return False, None, "hash_mismatch"
    return True, normalized, None


def sign_http_request(
    wallet: Any,
    *,
    method: str,
    path: str,
    body: bytes = b"",
    receiver_ss58: str | None = None,
) -> dict[str, str]:
    """Sign an outgoing HTTP request using Bittensor 11 hotkey authentication."""
    return bt.http_auth.sign(
        wallet=wallet,
        method=method.upper(),
        path=path,
        body=body,
        receiver_ss58=receiver_ss58,
    )


def verify_http_request(
    headers: Mapping[str, str],
    *,
    body: bytes,
    method: str,
    path: str,
    self_hotkey_ss58: str,
    expected_crypto_type: int | None = None,
    nonce_store: Any | None = None,
    require_receiver: bool = True,
) -> Any:
    """Verify an incoming Bittensor 11 signed HTTP request."""
    return bt.http_auth.verify(
        headers=headers,
        body=body,
        method=method.upper(),
        path=path,
        self_hotkey_ss58=self_hotkey_ss58,
        expected_crypto_type=expected_crypto_type,
        nonce_store=nonce_store,
        require_receiver=require_receiver,
    )
