"""Miner (/commit, /reveal) and validator neurons using Bittensor 11 signed HTTP."""

from kavel.neurons.miner import create_miner_app, default_predictor
from kavel.neurons.protocol import (
    CommitRequest,
    CommitResponse,
    RevealRequest,
    RevealResponse,
    TokenSpec,
    compute_commit_hash,
    generate_salt,
    normalize_probabilities,
    sign_http_request,
    verify_commit_reveal,
    verify_http_request,
)
from kavel.neurons.validator import BatchResolution, MinerEndpoint, Validator

__all__ = [
    "BatchResolution",
    "CommitRequest",
    "CommitResponse",
    "MinerEndpoint",
    "RevealRequest",
    "RevealResponse",
    "TokenSpec",
    "Validator",
    "compute_commit_hash",
    "create_miner_app",
    "default_predictor",
    "generate_salt",
    "normalize_probabilities",
    "sign_http_request",
    "verify_commit_reveal",
    "verify_http_request",
]
