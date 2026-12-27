"""Unit tests for deterministic block-anchored label rules."""

from kavel.scoring import compute_jittered_checkpoints, compute_label_from_evidence
from kavel.simulation import TradeSimulationResult


def _ok_sim(block: int, weth_out: int = 95 * 10**14) -> TradeSimulationResult:
    return TradeSimulationResult(
        block_number=block,
        buy_succeeded=True,
        sell_succeeded=True,
        weth_in_wei=10**16,
        tokens_bought=1000,
        weth_out_wei=weth_out,
    )


def test_clean_token_labels_zero() -> None:
    result = compute_label_from_evidence(
        pair_address="0x1",
        snapshot_block=1000,
        horizon_block=44200,
        snapshot_weth_wei=10 * 10**18,
        burned_weth_wei=2 * 10**18,
        insider_dumped_weth_wei=3 * 10**18,
        checkpoint_simulations=[_ok_sim(2800), _ok_sim(11800), _ok_sim(44200)],
    )
    assert result.label == 0
    assert not (result.liquidity_pull or result.sell_trap or result.insider_dump)


def test_liquidity_pull_triggers_label_one() -> None:
    result = compute_label_from_evidence(
        pair_address="0x1",
        snapshot_block=1000,
        horizon_block=44200,
        snapshot_weth_wei=10 * 10**18,
        burned_weth_wei=8 * 10**18,
        insider_dumped_weth_wei=0,
        checkpoint_simulations=[_ok_sim(2800)],
    )
    assert result.label == 1
    assert result.liquidity_pull is True
    assert result.sell_trap is False
    assert result.insider_dump is False


def test_sell_trap_checkpoint_triggers_label_one() -> None:
    trap = _ok_sim(11800, weth_out=4 * 10**15)
    result = compute_label_from_evidence(
        pair_address="0x1",
        snapshot_block=1000,
        horizon_block=44200,
        snapshot_weth_wei=10 * 10**18,
        burned_weth_wei=0,
        insider_dumped_weth_wei=0,
        checkpoint_simulations=[_ok_sim(2800), trap, _ok_sim(44200)],
    )
    assert result.label == 1
    assert result.sell_trap is True
    assert result.evidence["sell_trap_checkpoints"] == [11800]


def test_insider_dump_triggers_label_one() -> None:
    result = compute_label_from_evidence(
        pair_address="0x1",
        snapshot_block=1000,
        horizon_block=44200,
        snapshot_weth_wei=10 * 10**18,
        burned_weth_wei=0,
        insider_dumped_weth_wei=9 * 10**18,
        checkpoint_simulations=[_ok_sim(2800)],
    )
    assert result.label == 1
    assert result.insider_dump is True


def test_jittered_checkpoints_are_deterministic_and_hash_dependent() -> None:
    c1 = compute_jittered_checkpoints(
        snapshot_block=1000,
        horizon_blocks=43200,
        offsets=(1800, 10800, 43200),
        pair_address="0x" + "1" * 40,
        selection_block_hash="0x" + "aa" * 32,
        max_jitter=300,
    )
    c1_repeat = compute_jittered_checkpoints(
        snapshot_block=1000,
        horizon_blocks=43200,
        offsets=(1800, 10800, 43200),
        pair_address="0x" + "1" * 40,
        selection_block_hash="0x" + "aa" * 32,
        max_jitter=300,
    )
    c2 = compute_jittered_checkpoints(
        snapshot_block=1000,
        horizon_blocks=43200,
        offsets=(1800, 10800, 43200),
        pair_address="0x" + "1" * 40,
        selection_block_hash="0x" + "bb" * 32,
        max_jitter=300,
    )
    assert c1 == c1_repeat
    assert c1 != c2
    for blk in c1 + c2:
        assert 1001 <= blk <= 44200
