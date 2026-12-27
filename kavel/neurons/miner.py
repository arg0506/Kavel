"""FastAPI miner service exposing hotkey-signed POST /commit and POST /reveal."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Callable
from dataclasses import dataclass

import bittensor as bt
import uvicorn
from fastapi import FastAPI, HTTPException, Request

from kavel.config import load_settings
from kavel.neurons.protocol import (
    CommitRequest,
    CommitResponse,
    RevealRequest,
    RevealResponse,
    TokenSpec,
    compute_commit_hash,
    generate_salt,
    normalize_probabilities,
    verify_http_request,
)

logger = logging.getLogger(__name__)

PredictorFn = Callable[[list[TokenSpec]], dict[str, float]]


def default_predictor(tokens: list[TokenSpec]) -> dict[str, float]:
    """Neutral placeholder predictor returning 0.5 until a miner model is plugged in."""
    return {token.address.lower(): 0.5 for token in tokens}


@dataclass
class _CommittedBatch:
    salt: str
    probabilities: dict[str, float]
    commit_hash: str


def create_miner_app(
    *,
    hotkey_ss58: str,
    predictor: PredictorFn | None = None,
    require_auth: bool = True,
    allowed_validators: set[str] | None = None,
    trusted_sender_schemes: dict[str, int] | None = None,
    expected_crypto_type: int | None = bt.CRYPTO_SR25519,
) -> FastAPI:
    """Create the Kavel FastAPI miner application."""
    app = FastAPI(title="Kavel Miner", version="0.1.0")
    predict_fn = predictor or default_predictor
    nonce_store = bt.http_auth.InMemoryNonceStore()
    committed: dict[str, _CommittedBatch] = {}
    if trusted_sender_schemes:
        bt.http_auth.configure_verifier(
            hotkey_ss58,
            trusted_sender_schemes=trusted_sender_schemes,
        )
        effective_crypto_type: int | None = None
    else:
        effective_crypto_type = expected_crypto_type

    async def _authorize(request: Request, path: str) -> bytes:
        body = await request.body()
        if not require_auth:
            return body
        try:
            caller = verify_http_request(
                request.headers,
                body=body,
                method=request.method,
                path=path,
                self_hotkey_ss58=hotkey_ss58,
                expected_crypto_type=effective_crypto_type,
                nonce_store=nonce_store,
            )
        except bt.http_auth.AuthError as exc:
            raise HTTPException(status_code=401, detail=f"Auth failed: {exc}") from exc
        if allowed_validators is not None and caller.hotkey_ss58 not in allowed_validators:
            raise HTTPException(status_code=403, detail="Caller hotkey not authorized")
        return body

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {
            "status": "ok",
            "hotkey": hotkey_ss58,
            "require_auth": require_auth,
            "committed_batches": len(committed),
        }

    @app.post("/commit", response_model=CommitResponse)
    async def commit(request: Request) -> CommitResponse:
        raw_body = await _authorize(request, "/commit")
        payload = CommitRequest.model_validate_json(raw_body)

        if payload.batch_id in committed:
            return CommitResponse(hash=committed[payload.batch_id].commit_hash)

        raw_probs = predict_fn(payload.tokens)
        probs = normalize_probabilities(raw_probs)
        salt = generate_salt()
        digest = compute_commit_hash(
            batch_id=payload.batch_id,
            hotkey=hotkey_ss58,
            salt=salt,
            probabilities=probs,
        )
        committed[payload.batch_id] = _CommittedBatch(
            salt=salt,
            probabilities=probs,
            commit_hash=digest,
        )
        return CommitResponse(hash=digest)

    @app.post("/reveal", response_model=RevealResponse)
    async def reveal(request: Request) -> RevealResponse:
        raw_body = await _authorize(request, "/reveal")
        payload = RevealRequest.model_validate_json(raw_body)

        entry = committed.get(payload.batch_id)
        if entry is None:
            raise HTTPException(status_code=404, detail=f"Unknown batch_id: {payload.batch_id}")
        return RevealResponse(salt=entry.salt, probabilities=entry.probabilities)

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Kavel FastAPI miner service.")
    parser.add_argument("--host", default=None, help="Bind host (overrides MINER_HOST).")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides MINER_PORT).")
    parser.add_argument(
        "--no-auth",
        action="store_true",
        help="Disable bt.http_auth verification (local development only).",
    )
    parser.add_argument(
        "--hotkey",
        default=None,
        help="Hotkey ss58 override when running with --no-auth.",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_settings()

    if args.no_auth:
        hotkey_ss58 = args.hotkey or "local-dev-hotkey"
        require_auth = False
    else:
        wallet = bt.Wallet(name=settings.bt_miner_wallet, hotkey=settings.bt_miner_hotkey)
        hotkey_ss58 = wallet.hotkey.ss58_address
        require_auth = True

    app = create_miner_app(hotkey_ss58=hotkey_ss58, require_auth=require_auth)
    uvicorn.run(
        app,
        host=args.host or settings.miner_host,
        port=args.port or settings.miner_port,
    )


if __name__ == "__main__":
    main()
