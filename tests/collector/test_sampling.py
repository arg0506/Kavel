"""Unit tests for deterministic anti-manipulation batch sampling."""

from kavel.collector import sample_batch
from kavel.config import DEFAULT_BASE_WETH
from kavel.db import PairRecord


def _pair(idx: int, *, deployer: str, funder: str | None = None) -> PairRecord:
    return PairRecord(
        pair_address=f"0x{idx:040x}",
        token_address=f"0x{idx + 1000:040x}",
        weth_address=DEFAULT_BASE_WETH,
        token_is_token0=True,
        created_block=100 + idx,
        created_tx=f"0x{idx:064x}",
        snapshot_block=550 + idx,
        deployer=deployer,
        funder=funder,
    )


def test_sample_batch_dedupes_funder_and_is_deterministic() -> None:
    candidates = [
        _pair(1, deployer="0xaaa", funder="0xf1"),
        _pair(2, deployer="0xbbb", funder="0xf1"),
        _pair(3, deployer="0xccc", funder="0xf1"),
        _pair(4, deployer="0xddd", funder="0xf2"),
    ]
    block_hash = "0x" + "ab" * 32

    first = sample_batch(candidates, block_hash)
    second = sample_batch(list(reversed(candidates)), block_hash)

    assert [p.pair_address for p in first.selected] == [p.pair_address for p in second.selected]
    assert len(first.selected) == 2
    assert first.largest_funder_share == 0.75


def test_sample_batch_respects_already_seen_funders_and_max_tokens() -> None:
    candidates = [
        _pair(1, deployer="0xaaa", funder="0xf1"),
        _pair(2, deployer="0xbbb", funder="0xf2"),
        _pair(3, deployer="0xccc", funder="0xf3"),
    ]
    result = sample_batch(
        candidates,
        "0x" + "cd" * 32,
        max_tokens=1,
        already_seen_funders={"0xF1"},
    )
    assert len(result.selected) == 1
    assert result.selected[0].funder != "0xf1"


def test_sample_batch_empty() -> None:
    result = sample_batch([], "0x" + "00" * 32)
    assert result.selected == []
    assert result.largest_funder_share == 0.0
    assert result.deduped_count == 0
