"""Block-anchored label rules for Kavel (liquidity pull, sell trap, insider dump)."""

from __future__ import annotations

import hashlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from web3 import Web3

from kavel.collector.abis import UNISWAP_V2_PAIR_ABI
from kavel.config import Settings
from kavel.db.store import PairRecord, Store
from kavel.simulation.models import TradeSimulationResult
from kavel.simulation.simulator import simulate_pair_on_fork

DEFAULT_LIQUIDITY_PULL_RATIO = 0.80
DEFAULT_INSIDER_DUMP_RATIO = 0.80
DEFAULT_SELL_TRAP_MIN_RETURN = 0.50
DEFAULT_CHECKPOINT_JITTER = 300  # ~10 minutes on Base (2s blocks)


def compute_jittered_checkpoints(
    *,
    snapshot_block: int,
    horizon_blocks: int,
    offsets: Sequence[int],
    pair_address: str,
    selection_block_hash: str,
    max_jitter: int = DEFAULT_CHECKPOINT_JITTER,
) -> list[int]:
    """Derive deterministic, post-launch unpredictable checkpoint blocks.

    Prevents attackers from disabling sell traps only around fixed 1h/6h/24h blocks
    while keeping every validator in exact agreement on which blocks are simulated.
    """
    lo = snapshot_block + 1
    hi = snapshot_block + horizon_blocks
    blocks: list[int] = []
    for offset in offsets:
        seed = f"{selection_block_hash.lower()}|{pair_address.lower()}|{offset}".encode()
        digest = hashlib.sha256(seed).digest()
        span = 2 * max_jitter + 1
        jitter = (int.from_bytes(digest[:8], "big") % span) - max_jitter if max_jitter > 0 else 0
        block = max(lo, min(hi, snapshot_block + offset + jitter))
        blocks.append(block)
    return blocks


@dataclass(frozen=True)
class LabelResult:
    pair_address: str
    snapshot_block: int
    horizon_block: int
    label: int
    liquidity_pull: bool
    sell_trap: bool
    insider_dump: bool
    evidence: dict[str, Any]


def compute_label_from_evidence(
    *,
    pair_address: str,
    snapshot_block: int,
    horizon_block: int,
    snapshot_weth_wei: int,
    burned_weth_wei: int,
    insider_dumped_weth_wei: int,
    checkpoint_simulations: Sequence[TradeSimulationResult],
    liquidity_pull_ratio: float = DEFAULT_LIQUIDITY_PULL_RATIO,
    insider_dump_ratio: float = DEFAULT_INSIDER_DUMP_RATIO,
    sell_trap_min_return: float = DEFAULT_SELL_TRAP_MIN_RETURN,
) -> LabelResult:
    """Deterministically apply Kavel's three label rules to collected evidence."""
    burn_ratio = (burned_weth_wei / snapshot_weth_wei) if snapshot_weth_wei > 0 else 0.0
    dump_ratio = (insider_dumped_weth_wei / snapshot_weth_wei) if snapshot_weth_wei > 0 else 0.0

    liquidity_pull = burn_ratio >= liquidity_pull_ratio
    insider_dump = dump_ratio >= insider_dump_ratio

    sell_trap_checkpoints: list[int] = []
    for sim in checkpoint_simulations:
        if (
            not sim.buy_succeeded
            or not sim.sell_succeeded
            or sim.return_ratio < sell_trap_min_return
        ):
            sell_trap_checkpoints.append(sim.block_number)
    sell_trap = len(sell_trap_checkpoints) > 0

    label = 1 if (liquidity_pull or sell_trap or insider_dump) else 0
    return LabelResult(
        pair_address=pair_address,
        snapshot_block=snapshot_block,
        horizon_block=horizon_block,
        label=label,
        liquidity_pull=liquidity_pull,
        sell_trap=sell_trap,
        insider_dump=insider_dump,
        evidence={
            "snapshot_weth_wei": str(snapshot_weth_wei),
            "burned_weth_wei": str(burned_weth_wei),
            "burn_ratio": burn_ratio,
            "insider_dumped_weth_wei": str(insider_dumped_weth_wei),
            "dump_ratio": dump_ratio,
            "sell_trap_checkpoints": sell_trap_checkpoints,
            "checkpoints": [sim.to_dict() for sim in checkpoint_simulations],
        },
    )


def _with_rpc_retry(fn: Callable[[], Any], *, retries: int = 3) -> Any:
    import time

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
            raise
    assert last_exc is not None
    raise last_exc


def _sum_burned_weth(
    pair_contract: Any,
    *,
    token_is_token0: bool,
    from_block: int,
    to_block: int,
    chunk_size: int = 5000,
) -> int:
    total = 0
    for start in range(from_block, to_block + 1, chunk_size):
        end = min(start + chunk_size - 1, to_block)
        events = _with_rpc_retry(
            lambda s=start, e=end: pair_contract.events.Burn.get_logs(from_block=s, to_block=e)
        )
        for event in events:
            args = event["args"]
            amount = int(args["amount1"]) if token_is_token0 else int(args["amount0"])
            total += amount
    return total


def _sum_insider_dumped_weth(
    w3: Web3,
    pair_contract: Any,
    *,
    token_is_token0: bool,
    insider_addresses: set[str],
    from_block: int,
    to_block: int,
    chunk_size: int = 5000,
) -> int:
    if not insider_addresses:
        return 0
    normalized = {addr.lower() for addr in insider_addresses}
    tx_sender_cache: dict[str, str] = {}
    total = 0

    for start in range(from_block, to_block + 1, chunk_size):
        end = min(start + chunk_size - 1, to_block)
        events = _with_rpc_retry(
            lambda s=start, e=end: pair_contract.events.Swap.get_logs(from_block=s, to_block=e)
        )
        for event in events:
            args = event["args"]
            weth_out = int(args["amount1Out"]) if token_is_token0 else int(args["amount0Out"])
            if weth_out <= 0:
                continue
            tx_hash = event["transactionHash"].hex()
            if not tx_hash.startswith("0x"):
                tx_hash = f"0x{tx_hash}"
            if tx_hash not in tx_sender_cache:
                tx = _with_rpc_retry(lambda h=tx_hash: w3.eth.get_transaction(h))
                sender = tx.get("from", "") if tx else ""
                tx_sender_cache[tx_hash] = str(sender).lower()
            if tx_sender_cache[tx_hash] in normalized:
                total += weth_out
    return total


class Labeler:
    """Computes block-anchored 24-hour rug labels for resolved pairs."""

    def __init__(
        self,
        settings: Settings,
        store: Store,
        *,
        archive_w3: Web3 | None = None,
        simulator_fn: Callable[[PairRecord, int], TradeSimulationResult] | None = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.archive_w3 = archive_w3 or Web3(
            Web3.HTTPProvider(settings.require_archive_rpc_url())
        )
        self._simulator_fn = simulator_fn

    def _simulate_checkpoint(self, pair: PairRecord, block_number: int) -> TradeSimulationResult:
        if self._simulator_fn is not None:
            return self._simulator_fn(pair, block_number)
        sim, _ = simulate_pair_on_fork(self.settings, pair, block_number)
        return sim

    def label_pair(
        self,
        pair: PairRecord,
        *,
        insider_addresses: set[str] | None = None,
        persist: bool = True,
        always_simulate_checkpoints: bool = False,
        selection_block_hash: str | None = None,
    ) -> LabelResult:
        if pair.snapshot_weth_wei is None or pair.snapshot_weth_wei <= 0:
            raise ValueError(f"Pair {pair.pair_address} is missing snapshot_weth_wei.")

        horizon_block = pair.snapshot_block + self.settings.horizon_blocks
        start_block = pair.snapshot_block + 1

        pair_contract = self.archive_w3.eth.contract(
            address=Web3.to_checksum_address(pair.pair_address),
            abi=UNISWAP_V2_PAIR_ABI,
        )
        burned_weth = _sum_burned_weth(
            pair_contract,
            token_is_token0=pair.token_is_token0,
            from_block=start_block,
            to_block=horizon_block,
        )

        insiders = set(insider_addresses or ())
        if pair.deployer:
            insiders.add(pair.deployer)
        if pair.funder:
            insiders.add(pair.funder)
        insider_dumped = _sum_insider_dumped_weth(
            self.archive_w3,
            pair_contract,
            token_is_token0=pair.token_is_token0,
            insider_addresses=insiders,
            from_block=start_block,
            to_block=horizon_block,
        )

        burn_ratio = burned_weth / pair.snapshot_weth_wei
        dump_ratio = insider_dumped / pair.snapshot_weth_wei
        already_bad = (
            burn_ratio >= DEFAULT_LIQUIDITY_PULL_RATIO
            or dump_ratio >= DEFAULT_INSIDER_DUMP_RATIO
        )
        checkpoint_blocks = (
            compute_jittered_checkpoints(
                snapshot_block=pair.snapshot_block,
                horizon_blocks=self.settings.horizon_blocks,
                offsets=self.settings.checkpoint_blocks,
                pair_address=pair.pair_address,
                selection_block_hash=selection_block_hash,
            )
            if selection_block_hash
            else [pair.snapshot_block + offset for offset in self.settings.checkpoint_blocks]
        )
        checkpoints = (
            []
            if (already_bad and not always_simulate_checkpoints)
            else [self._simulate_checkpoint(pair, blk) for blk in checkpoint_blocks]
        )

        result = compute_label_from_evidence(
            pair_address=pair.pair_address,
            snapshot_block=pair.snapshot_block,
            horizon_block=horizon_block,
            snapshot_weth_wei=pair.snapshot_weth_wei,
            burned_weth_wei=burned_weth,
            insider_dumped_weth_wei=insider_dumped,
            checkpoint_simulations=checkpoints,
        )
        if persist:
            self.store.save_label(
                pair_address=result.pair_address,
                snapshot_block=result.snapshot_block,
                horizon_block=result.horizon_block,
                label=result.label,
                liquidity_pull=result.liquidity_pull,
                sell_trap=result.sell_trap,
                insider_dump=result.insider_dump,
                evidence=result.evidence,
            )
        return result
