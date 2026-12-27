"""Block-anchored label rules for Kavel (liquidity pull, sell trap, insider dump)."""

from __future__ import annotations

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


def _sum_burned_weth(
    pair_contract: Any,
    *,
    token_is_token0: bool,
    from_block: int,
    to_block: int,
    chunk_size: int = 2000,
) -> int:
    total = 0
    for start in range(from_block, to_block + 1, chunk_size):
        end = min(start + chunk_size - 1, to_block)
        events = pair_contract.events.Burn.get_logs(from_block=start, to_block=end)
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
    chunk_size: int = 2000,
) -> int:
    if not insider_addresses:
        return 0
    normalized = {addr.lower() for addr in insider_addresses}
    tx_sender_cache: dict[str, str] = {}
    total = 0

    for start in range(from_block, to_block + 1, chunk_size):
        end = min(start + chunk_size - 1, to_block)
        events = pair_contract.events.Swap.get_logs(from_block=start, to_block=end)
        for event in events:
            args = event["args"]
            weth_out = int(args["amount1Out"]) if token_is_token0 else int(args["amount0Out"])
            if weth_out <= 0:
                continue
            tx_hash = event["transactionHash"].hex()
            if not tx_hash.startswith("0x"):
                tx_hash = f"0x{tx_hash}"
            if tx_hash not in tx_sender_cache:
                tx = w3.eth.get_transaction(tx_hash)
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

        checkpoints = [
            self._simulate_checkpoint(pair, pair.snapshot_block + offset)
            for offset in self.settings.checkpoint_blocks
        ]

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
