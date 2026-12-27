"""Unit tests for intake filter evaluation and persistence."""

from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import PairRecord, Store
from kavel.simulation import TradeSimulationResult, evaluate_intake, run_intake_filter


def _pair(idx: int = 1, snapshot_weth_wei: int = 2 * 10**18) -> PairRecord:
    return PairRecord(
        pair_address=f"0x{idx:040x}",
        token_address=f"0x{idx + 100:040x}",
        weth_address=DEFAULT_BASE_WETH,
        token_is_token0=True,
        created_block=1000,
        created_tx=f"0x{idx:064x}",
        snapshot_block=1450,
        snapshot_weth_wei=snapshot_weth_wei,
        status="snapshot_ready",
    )


def _sim(
    *,
    buy_ok: bool = True,
    sell_ok: bool = True,
    weth_in: int = 10**16,
    weth_out: int = 95 * 10**14,
) -> TradeSimulationResult:
    return TradeSimulationResult(
        block_number=1450,
        buy_succeeded=buy_ok,
        sell_succeeded=sell_ok,
        weth_in_wei=weth_in,
        tokens_bought=1000 if buy_ok else 0,
        weth_out_wei=weth_out,
    )


def test_evaluate_intake_cases() -> None:
    pair = _pair()
    min_liq = 10**18

    ok = evaluate_intake(pair, _sim(), min_liquidity_wei=min_liq, current_weth_wei=2 * 10**18)
    assert ok.passed

    buy_fail = evaluate_intake(pair, _sim(buy_ok=False), min_liquidity_wei=min_liq)
    assert not buy_fail.passed and buy_fail.reason == "buy_failed"

    sell_fail = evaluate_intake(pair, _sim(sell_ok=False), min_liquidity_wei=min_liq)
    assert not sell_fail.passed and sell_fail.reason == "sell_failed"

    high_tax = evaluate_intake(pair, _sim(weth_out=4 * 10**15), min_liquidity_wei=min_liq)
    assert not high_tax.passed and high_tax.reason == "excessive_tax"

    pulled = evaluate_intake(pair, _sim(), min_liquidity_wei=min_liq, current_weth_wei=3 * 10**17)
    assert not pulled.passed and pulled.reason == "below_min_liquidity"

    huge_pool_pulled = evaluate_intake(
        _pair(snapshot_weth_wei=20 * 10**18),
        _sim(),
        min_liquidity_wei=min_liq,
        current_weth_wei=3 * 10**18,
    )
    assert not huge_pool_pulled.passed and huge_pool_pulled.reason == "liquidity_already_removed"


def test_run_intake_filter_updates_store() -> None:
    settings = Settings(min_liquidity_weth=1.0)
    with Store(":memory:") as store:
        good = _pair(1)
        trap = _pair(2)
        store.upsert_pair(good)
        store.upsert_pair(trap)

        def fake_sim(
            pair: PairRecord, block_number: int
        ) -> tuple[TradeSimulationResult, int | None]:
            if pair.pair_address == good.pair_address:
                return _sim(weth_out=96 * 10**14), 2 * 10**18
            return _sim(sell_ok=False), 2 * 10**18

        results = run_intake_filter(settings, store, simulator_fn=fake_sim)
        assert len(results) == 2

        loaded_good = store.get_pair(good.pair_address)
        loaded_trap = store.get_pair(trap.pair_address)
        assert loaded_good is not None and loaded_good.status == "intake_passed"
        assert loaded_trap is not None and loaded_trap.status == "intake_failed"
        assert loaded_trap.intake_reason == "sell_failed"
