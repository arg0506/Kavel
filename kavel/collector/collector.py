"""Base Uniswap v2 WETH pair collector and snapshot recorder."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any

from web3 import Web3
from web3.types import EventData

from kavel.collector.abis import UNISWAP_V2_FACTORY_ABI, UNISWAP_V2_PAIR_ABI
from kavel.config import Settings
from kavel.db.store import PairRecord, Store

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ScanSummary:
    from_block: int
    to_block: int
    new_weth_pairs: int
    snapshots_taken: int
    passed_liquidity: int
    below_liquidity: int


class PairCollector:
    """Watches Uniswap v2 PairCreated events on Base and records +15 min snapshots."""

    def __init__(
        self,
        settings: Settings,
        store: Store,
        *,
        w3: Web3 | None = None,
        archive_w3: Web3 | None = None,
    ) -> None:
        self.settings = settings
        self.store = store
        self.w3 = w3 or Web3(Web3.HTTPProvider(settings.require_rpc_url()))
        self.archive_w3 = archive_w3 or (
            Web3(Web3.HTTPProvider(settings.require_archive_rpc_url()))
            if settings.base_archive_rpc_url
            else self.w3
        )
        self.factory = self.w3.eth.contract(
            address=Web3.to_checksum_address(settings.uniswap_v2_factory),
            abi=UNISWAP_V2_FACTORY_ABI,
        )
        self.weth = Web3.to_checksum_address(settings.base_weth)
        self.weth_lower = self.weth.lower()

    def _pair_from_event(
        self, event: EventData, *, block_timestamps: dict[int, int]
    ) -> PairRecord | None:
        args: dict[str, Any] = dict(event["args"])
        token0 = Web3.to_checksum_address(args["token0"])
        token1 = Web3.to_checksum_address(args["token1"])

        if token0.lower() == self.weth_lower:
            token_address = token1
            token_is_token0 = False
        elif token1.lower() == self.weth_lower:
            token_address = token0
            token_is_token0 = True
        else:
            return None

        pair_address = Web3.to_checksum_address(args["pair"])
        created_block = int(event["blockNumber"])
        created_tx = event["transactionHash"].hex()
        if not created_tx.startswith("0x"):
            created_tx = f"0x{created_tx}"

        if created_block not in block_timestamps:
            block = self.w3.eth.get_block(created_block)
            block_timestamps[created_block] = int(block["timestamp"])

        tx = self.w3.eth.get_transaction(created_tx)
        deployer = Web3.to_checksum_address(tx["from"]) if tx and tx.get("from") else None

        return PairRecord(
            pair_address=pair_address,
            token_address=token_address,
            weth_address=self.weth,
            token_is_token0=token_is_token0,
            created_block=created_block,
            created_tx=created_tx,
            created_timestamp=block_timestamps[created_block],
            deployer=deployer,
            snapshot_block=created_block + self.settings.snapshot_delay_blocks,
            status="pending",
        )

    def scan_range(self, from_block: int, to_block: int, *, chunk_size: int = 1000) -> int:
        """Scan PairCreated logs in [from_block, to_block] and store new WETH pairs."""
        if from_block > to_block:
            return 0

        new_pairs = 0
        block_timestamps: dict[int, int] = {}

        for start in range(from_block, to_block + 1, chunk_size):
            end = min(start + chunk_size - 1, to_block)
            events = self.factory.events.PairCreated.get_logs(from_block=start, to_block=end)
            for event in events:
                record = self._pair_from_event(event, block_timestamps=block_timestamps)
                if record is None:
                    continue
                if self.store.get_pair(record.pair_address) is not None:
                    continue
                self.store.upsert_pair(record)
                new_pairs += 1
                logger.info(
                    "Recorded pair %s (token=%s, created=%d, snapshot=%d)",
                    record.pair_address,
                    record.token_address,
                    record.created_block,
                    record.snapshot_block,
                )
            self.store.set_last_scanned_block(end)

        return new_pairs

    def snapshot_due_pairs(self, current_block: int) -> tuple[int, int, int]:
        """Fetch reserves at snapshot_block for pending pairs due at or before current_block.

        Returns (snapshots_taken, passed_liquidity, below_liquidity).
        """
        due = self.store.list_pairs_due_for_snapshot(current_block)
        taken = 0
        passed = 0
        below = 0

        for pair in due:
            contract = self.archive_w3.eth.contract(
                address=Web3.to_checksum_address(pair.pair_address),
                abi=UNISWAP_V2_PAIR_ABI,
            )
            reserve0, reserve1, _ = contract.functions.getReserves().call(
                block_identifier=pair.snapshot_block
            )
            if pair.token_is_token0:
                token_reserve, weth_wei = int(reserve0), int(reserve1)
            else:
                weth_wei, token_reserve = int(reserve0), int(reserve1)

            taken += 1
            if weth_wei >= self.settings.min_liquidity_wei:
                # Remains pending Anvil trade simulation before entering batches.
                self.store.record_snapshot(
                    pair.pair_address,
                    weth_wei=weth_wei,
                    token_reserve=token_reserve,
                    status="snapshot_ready",
                    intake_reason=None,
                )
                passed += 1
            else:
                self.store.record_snapshot(
                    pair.pair_address,
                    weth_wei=weth_wei,
                    token_reserve=token_reserve,
                    status="intake_failed",
                    intake_reason="below_min_liquidity",
                )
                below += 1

        return taken, passed, below

    def run_once(
        self,
        *,
        from_block: int | None = None,
        lookback_blocks: int = 1000,
        chunk_size: int = 1000,
    ) -> ScanSummary:
        """Scan up to the latest block and snapshot any due pairs."""
        latest = int(self.w3.eth.block_number)
        last_scanned = self.store.get_last_scanned_block()
        if from_block is not None:
            start = from_block
        elif last_scanned is not None:
            start = last_scanned + 1
        else:
            start = max(0, latest - lookback_blocks)

        new_pairs = self.scan_range(start, latest, chunk_size=chunk_size)
        taken, passed, below = self.snapshot_due_pairs(latest)
        return ScanSummary(
            from_block=start,
            to_block=latest,
            new_weth_pairs=new_pairs,
            snapshots_taken=taken,
            passed_liquidity=passed,
            below_liquidity=below,
        )

    def run_forever(
        self,
        *,
        poll_seconds: float = 15.0,
        from_block: int | None = None,
        lookback_blocks: int = 1000,
        chunk_size: int = 1000,
    ) -> None:
        """Continuously poll Base for new Uniswap v2 WETH pairs and take snapshots."""
        first = True
        while True:
            summary = self.run_once(
                from_block=from_block if first else None,
                lookback_blocks=lookback_blocks,
                chunk_size=chunk_size,
            )
            first = False
            logger.info(
                "Scanned %d..%d: +%d pairs, %d snapshots (%d ready, %d below min liq)",
                summary.from_block,
                summary.to_block,
                summary.new_weth_pairs,
                summary.snapshots_taken,
                summary.passed_liquidity,
                summary.below_liquidity,
            )
            time.sleep(poll_seconds)
