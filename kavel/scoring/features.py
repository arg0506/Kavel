"""On-chain feature extraction at snapshot_block for the Kavel rule baseline."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from web3 import Web3
from web3.exceptions import Web3Exception

from kavel.collector.abis import ERC20_ABI, UNISWAP_V2_PAIR_ABI
from kavel.db.store import PairRecord
from kavel.scoring.baseline import (
    BURN_ADDRESSES,
    RuleBaselineFeatures,
    bytecode_has_mint_selector,
    is_renounced_owner,
)

logger = logging.getLogger(__name__)

TRANSFER_EVENT_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "from", "type": "address"},
            {"indexed": True, "name": "to", "type": "address"},
            {"indexed": False, "name": "value", "type": "uint256"},
        ],
        "name": "Transfer",
        "type": "event",
    }
]


def compute_top10_holder_share_from_transfers(
    transfers: list[tuple[str, str, int]],
    *,
    excluded_addresses: set[str],
    top_n: int = 10,
) -> float:
    """Reconstruct balances from (from, to, value) transfers and compute top-N concentration."""
    excluded = {addr.lower() for addr in excluded_addresses}
    balances: dict[str, int] = defaultdict(int)

    for sender, recipient, value in transfers:
        if value <= 0:
            continue
        s = sender.lower()
        r = recipient.lower()
        if s not in BURN_ADDRESSES:
            balances[s] -= value
        if r not in BURN_ADDRESSES:
            balances[r] += value

    positive = [
        bal for addr, bal in balances.items() if bal > 0 and addr not in excluded
    ]
    total = sum(positive)
    if total <= 0:
        return 1.0
    top_sum = sum(sorted(positive, reverse=True)[:top_n])
    return max(0.0, min(1.0, top_sum / total))


def _fetch_owner_renounced(token_contract: Any, block_number: int) -> bool:
    try:
        owner = token_contract.functions.owner().call(block_identifier=block_number)
    except (Web3Exception, ValueError, RuntimeError):
        # Contracts without Ownable/owner() are treated as having no active owner.
        return True
    return is_renounced_owner(str(owner))


def _fetch_lp_locked_ratio(pair_contract: Any, block_number: int) -> float:
    try:
        total_supply = int(
            pair_contract.functions.totalSupply().call(block_identifier=block_number)
        )
        if total_supply <= 0:
            return 0.0
        locked = 0
        for burn_addr in BURN_ADDRESSES:
            locked += int(
                pair_contract.functions.balanceOf(
                    Web3.to_checksum_address(burn_addr)
                ).call(block_identifier=block_number)
            )
        return max(0.0, min(1.0, locked / total_supply))
    except (Web3Exception, ValueError, RuntimeError) as exc:
        logger.debug("Failed to read LP lock ratio at %d: %s", block_number, exc)
        return 0.0


def _fetch_top10_share(
    w3: Web3,
    *,
    token_address: str,
    pair_address: str,
    from_block: int,
    to_block: int,
    chunk_size: int = 500,
) -> float:
    contract = w3.eth.contract(
        address=Web3.to_checksum_address(token_address),
        abi=TRANSFER_EVENT_ABI,
    )
    transfers: list[tuple[str, str, int]] = []
    try:
        for start in range(from_block, to_block + 1, chunk_size):
            end = min(start + chunk_size - 1, to_block)
            events = contract.events.Transfer.get_logs(from_block=start, to_block=end)
            for event in events:
                args = event["args"]
                transfers.append((str(args["from"]), str(args["to"]), int(args["value"])))
    except (Web3Exception, ValueError, RuntimeError) as exc:
        logger.debug("Failed to read Transfer logs for %s: %s", token_address, exc)
        return 0.5

    if not transfers:
        return 0.5
    return compute_top10_holder_share_from_transfers(
        transfers,
        excluded_addresses={pair_address, *BURN_ADDRESSES},
    )


def extract_rule_features(
    w3: Web3,
    pair: PairRecord,
    *,
    block_number: int | None = None,
) -> RuleBaselineFeatures:
    """Extract validator-computed rule baseline features at snapshot_block."""
    target_block = pair.snapshot_block if block_number is None else block_number
    token_addr = Web3.to_checksum_address(pair.token_address)
    pair_addr = Web3.to_checksum_address(pair.pair_address)

    token_contract = w3.eth.contract(address=token_addr, abi=ERC20_ABI)
    pair_contract = w3.eth.contract(
        address=pair_addr,
        abi=[
            *UNISWAP_V2_PAIR_ABI,
            {
                "constant": True,
                "inputs": [{"name": "account", "type": "address"}],
                "name": "balanceOf",
                "outputs": [{"name": "", "type": "uint256"}],
                "stateMutability": "view",
                "type": "function",
            },
        ],
    )

    owner_renounced = _fetch_owner_renounced(token_contract, target_block)
    bytecode = bytes(w3.eth.get_code(token_addr, block_identifier=target_block))
    has_mint = bytecode_has_mint_selector(bytecode)
    lp_locked = _fetch_lp_locked_ratio(pair_contract, target_block)
    top10_share = _fetch_top10_share(
        w3,
        token_address=pair.token_address,
        pair_address=pair.pair_address,
        from_block=pair.created_block,
        to_block=target_block,
    )

    return RuleBaselineFeatures(
        owner_renounced=owner_renounced,
        has_mint_function=has_mint,
        lp_locked_ratio=lp_locked,
        top10_holder_share=top10_share,
    )
