"""FastAPI miner service exposing hotkey-signed POST /commit and POST /reveal."""

from __future__ import annotations

import argparse
import json
import logging
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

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


class _CommitStateStore:
    """In-memory or SQLite-backed store so miner restarts never lose reveals."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self._memory: dict[str, _CommittedBatch] = {}
        self._conn: sqlite3.Connection | None = None
        if db_path is not None:
            path = Path(db_path)
            if str(path) != ":memory:":
                path.parent.mkdir(parents=True, exist_ok=True)
            self._conn = sqlite3.connect(str(path), check_same_thread=False)
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS miner_commits (
                    batch_id TEXT PRIMARY KEY,
                    salt TEXT NOT NULL,
                    probabilities_json TEXT NOT NULL,
                    commit_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                )
                """
            )
            self._conn.commit()

    def get(self, batch_id: str) -> _CommittedBatch | None:
        if self._conn is None:
            return self._memory.get(batch_id)
        row = self._conn.execute(
            "SELECT salt, probabilities_json, commit_hash FROM miner_commits WHERE batch_id = ?",
            (batch_id,),
        ).fetchone()
        if row is None:
            return None
        return _CommittedBatch(
            salt=str(row[0]),
            probabilities=json.loads(str(row[1])),
            commit_hash=str(row[2]),
        )

    def put(self, batch_id: str, entry: _CommittedBatch) -> None:
        if self._conn is None:
            self._memory[batch_id] = entry
            return
        self._conn.execute(
            """
            INSERT INTO miner_commits (batch_id, salt, probabilities_json, commit_hash)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(batch_id) DO NOTHING
            """,
            (batch_id, entry.salt, json.dumps(entry.probabilities), entry.commit_hash),
        )
        self._conn.commit()

    def count(self) -> int:
        if self._conn is None:
            return len(self._memory)
        row = self._conn.execute("SELECT COUNT(*) FROM miner_commits").fetchone()
        return int(row[0]) if row else 0


def create_miner_app(
    *,
    hotkey_ss58: str,
    predictor: PredictorFn | None = None,
    require_auth: bool = True,
    allowed_validators: set[str] | None = None,
    trusted_sender_schemes: dict[str, int] | None = None,
    expected_crypto_type: int | None = bt.CRYPTO_SR25519,
    state_db_path: str | Path | None = None,
) -> FastAPI:
    """Create the Kavel FastAPI miner application."""
    app = FastAPI(title="Kavel Miner", version="0.1.0")
    predict_fn = predictor or default_predictor
    nonce_store = bt.http_auth.InMemoryNonceStore()
    committed = _CommitStateStore(state_db_path)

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
            "persistent_state": state_db_path is not None,
            "committed_batches": committed.count(),
        }

    @app.post("/commit", response_model=CommitResponse)
    async def commit(request: Request) -> CommitResponse:
        raw_body = await _authorize(request, "/commit")
        payload = CommitRequest.model_validate_json(raw_body)

        existing = committed.get(payload.batch_id)
        if existing is not None:
            return CommitResponse(hash=existing.commit_hash)

        raw_probs = predict_fn(payload.tokens)
        probs = normalize_probabilities(raw_probs)
        salt = generate_salt()
        digest = compute_commit_hash(
            batch_id=payload.batch_id,
            hotkey=hotkey_ss58,
            salt=salt,
            probabilities=probs,
        )
        committed.put(
            payload.batch_id,
            _CommittedBatch(
                salt=salt,
                probabilities=probs,
                commit_hash=digest,
            ),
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


def build_rule_predictor(archive_rpc_url: str) -> PredictorFn:
    """Create a predictor that extracts on-chain features at snapshot_block."""
    from web3 import Web3

    from kavel.config import DEFAULT_BASE_WETH
    from kavel.db.store import PairRecord
    from kavel.scoring.baseline import score_rule_baseline
    from kavel.scoring.features import extract_rule_features

    w3 = Web3(Web3.HTTPProvider(archive_rpc_url))

    def _predict(tokens: list[TokenSpec]) -> dict[str, float]:
        preds: dict[str, float] = {}
        for token in tokens:
            pair = PairRecord(
                pair_address=token.pair,
                token_address=token.address,
                weth_address=DEFAULT_BASE_WETH,
                token_is_token0=True,
                created_block=max(0, token.snapshot_block - 450),
                created_tx="",
                snapshot_block=token.snapshot_block,
            )
            features = extract_rule_features(w3, pair, block_number=token.snapshot_block)
            preds[token.address.lower()] = score_rule_baseline(features)
        return preds

    return _predict


def build_model_predictor(archive_rpc_url: str, model_path: str) -> PredictorFn:
    """Create a predictor using a saved chronological LogisticModel."""
    import math

    from web3 import Web3

    from kavel.collector.abis import UNISWAP_V2_PAIR_ABI
    from kavel.config import DEFAULT_BASE_WETH
    from kavel.db.store import PairRecord
    from kavel.ml.train import load_model
    from kavel.scoring.features import extract_rule_features

    model = load_model(model_path)
    w3 = Web3(Web3.HTTPProvider(archive_rpc_url))
    weth_lower = DEFAULT_BASE_WETH.lower()

    def _predict(tokens: list[TokenSpec]) -> dict[str, float]:
        preds: dict[str, float] = {}
        for token in tokens:
            pair_contract = w3.eth.contract(
                address=Web3.to_checksum_address(token.pair),
                abi=UNISWAP_V2_PAIR_ABI,
            )
            r0, r1, _ = pair_contract.functions.getReserves().call(
                block_identifier=token.snapshot_block
            )
            token0 = str(pair_contract.functions.token0().call()).lower()
            weth_wei = int(r1) if token0 != weth_lower else int(r0)
            pair = PairRecord(
                pair_address=token.pair,
                token_address=token.address,
                weth_address=DEFAULT_BASE_WETH,
                token_is_token0=token0 != weth_lower,
                created_block=max(0, token.snapshot_block - 450),
                created_tx="",
                snapshot_block=token.snapshot_block,
                snapshot_weth_wei=weth_wei,
            )
            feats = extract_rule_features(w3, pair, block_number=token.snapshot_block)
            vec = (
                math.log1p(max(0.0, weth_wei / 1e18)),
                0.0 if feats.owner_renounced else 1.0,
                1.0 if feats.has_mint_function else 0.0,
                1.0 - feats.lp_locked_ratio,
                feats.top10_holder_share,
                0.0,
            )
            preds[token.address.lower()] = model.predict_proba(vec)
        return preds

    return _predict


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Kavel FastAPI miner service.")
    parser.add_argument("--host", default=None, help="Bind host (overrides MINER_HOST).")
    parser.add_argument("--port", type=int, default=None, help="Bind port (overrides MINER_PORT).")
    parser.add_argument(
        "--mode",
        choices=("neutral", "rule", "model"),
        default="neutral",
        help="Prediction mode: neutral (0.5), rule (on-chain features), or trained model.",
    )
    parser.add_argument(
        "--model-path",
        default="models/kavel_logreg.json",
        help="Path to saved model JSON when using --mode model.",
    )
    parser.add_argument(
        "--state-db",
        default="data/miner_state.db",
        help="SQLite file for persisting commit salts/predictions across restarts.",
    )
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

    if args.mode == "rule":
        predictor = build_rule_predictor(settings.require_archive_rpc_url())
    elif args.mode == "model":
        predictor = build_model_predictor(settings.require_archive_rpc_url(), args.model_path)
    else:
        predictor = default_predictor

    app = create_miner_app(
        hotkey_ss58=hotkey_ss58,
        predictor=predictor,
        require_auth=require_auth,
        state_db_path=args.state_db,
    )
    uvicorn.run(
        app,
        host=args.host or settings.miner_host,
        port=args.port or settings.miner_port,
    )


if __name__ == "__main__":
    main()
