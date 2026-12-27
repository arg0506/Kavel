"""Smoke tests for the FastAPI Kavel dashboard."""

from pathlib import Path

from fastapi.testclient import TestClient

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.dashboard import create_dashboard_app
from kavel.db import PairRecord, Store
from kavel.neurons import Validator
from kavel.scoring import LabelResult


def test_dashboard_endpoints(tmp_path: Path) -> None:
    db_path = tmp_path / "kavel.db"
    pair = PairRecord(
        pair_address="0x" + "1" * 40,
        token_address="0x" + "2" * 40,
        weth_address=DEFAULT_BASE_WETH,
        token_is_token0=True,
        created_block=100,
        created_tx="0x" + "a" * 64,
        snapshot_block=550,
        snapshot_weth_wei=2 * 10**18,
        deployer="0x" + "3" * 40,
        funder="0x" + "4" * 40,
        status="intake_passed",
    )

    with Store(db_path) as store:
        store.upsert_pair(pair)
        validator = Validator(Settings(), store)
        validator.create_batch(
            batch_id="b100",
            candidates=[pair],
            selection_block=600,
            selection_block_hash="0x" + "ff" * 32,
        )
        validator.resolve_and_score_batch(
            "b100",
            label_fn=lambda p: LabelResult(
                pair_address=p.pair_address,
                snapshot_block=p.snapshot_block,
                horizon_block=p.snapshot_block + 43200,
                label=0,
                liquidity_pull=False,
                sell_trap=False,
                insider_dump=False,
                evidence={},
            ),
            min_resolved=1,
        )

    client = TestClient(create_dashboard_app(db_path))

    html = client.get("/")
    assert html.status_code == 200
    assert "Kavel" in html.text

    overview = client.get("/api/overview").json()
    assert overview["pairs_total"] == 1
    assert overview["resolved_labels"] == 1
    assert overview["base_rate"] == 0.0

    batches = client.get("/api/batches").json()
    assert len(batches) == 1 and batches[0]["batch_id"] == "b100"

    detail = client.get("/api/batches/b100")
    assert detail.status_code == 200
    assert detail.json()["batch"]["status"] == "resolved"

    assert client.get("/api/batches/missing").status_code == 404
    assert len(client.get("/api/pairs").json()) == 1
    assert client.get("/api/scores").status_code == 200
