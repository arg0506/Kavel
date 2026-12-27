"""Unit tests for the SQLite Store and Settings loader."""

from pathlib import Path

from kavel.config import DEFAULT_BASE_WETH, DEFAULT_UNISWAP_V2_FACTORY, load_settings
from kavel.db import PairRecord, Store


def test_load_settings_defaults(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delenv("BT_NETUID", raising=False)
    monkeypatch.delenv("BASE_RPC_URL", raising=False)
    monkeypatch.delenv("BASE_ARCHIVE_RPC_URL", raising=False)
    env_file = tmp_path / ".env"
    env_file.write_text("BT_NETUID=42\nMIN_LIQUIDITY_WETH=2.5\nCHECKPOINT_BLOCKS=100,200\n")

    settings = load_settings(env_file)
    assert settings.bt_netuid == 42
    assert settings.uniswap_v2_factory == DEFAULT_UNISWAP_V2_FACTORY
    assert settings.base_weth == DEFAULT_BASE_WETH
    assert settings.min_liquidity_wei == int(2.5 * 10**18)
    assert settings.checkpoint_blocks == (100, 200)


def test_store_pair_snapshot_and_label_lifecycle(tmp_path: Path) -> None:
    db_path = tmp_path / "kavel.db"
    with Store(db_path) as store:
        assert store.get_last_scanned_block() is None
        store.set_last_scanned_block(1000)
        assert store.get_last_scanned_block() == 1000

        pair = PairRecord(
            pair_address="0x0000000000000000000000000000000000000011",
            token_address="0x0000000000000000000000000000000000000022",
            weth_address=DEFAULT_BASE_WETH,
            token_is_token0=True,
            created_block=1000,
            created_tx="0xabc",
            created_timestamp=1700000000,
            deployer="0x0000000000000000000000000000000000000033",
            snapshot_block=1450,
        )
        store.upsert_pair(pair)
        assert store.list_pairs_due_for_snapshot(1449) == []
        assert len(store.list_pairs_due_for_snapshot(1450)) == 1

        store.record_snapshot(
            pair.pair_address,
            weth_wei=2 * 10**18,
            token_reserve=500_000 * 10**18,
            status="snapshot_ready",
        )
        loaded = store.get_pair(pair.pair_address)
        assert loaded is not None
        assert loaded.status == "snapshot_ready"
        assert loaded.snapshot_weth_wei == 2 * 10**18
        assert loaded.snapshot_token_reserve == 500_000 * 10**18

        store.record_intake_simulation(
            pair_address=pair.pair_address,
            block_number=1450,
            passed=True,
            buy_succeeded=True,
            sell_succeeded=True,
            weth_in_wei=10**16,
            weth_out_wei=95 * 10**14,
            tax_ratio=0.05,
        )
        store.save_label(
            pair_address=pair.pair_address,
            snapshot_block=1450,
            horizon_block=44650,
            label=1,
            liquidity_pull=True,
            sell_trap=False,
            insider_dump=False,
            evidence={"burned_ratio": 0.92},
        )
        assert store.count_pairs_by_status() == {"snapshot_ready": 1}
