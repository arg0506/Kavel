"""Round-trip buy/sell trade simulation and intake filter logic."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from eth_account import Account
from web3 import Web3
from web3.exceptions import Web3Exception

from kavel.collector.abis import ERC20_ABI, UNISWAP_V2_PAIR_ABI, UNISWAP_V2_ROUTER_ABI
from kavel.config import Settings
from kavel.db.store import PairRecord, Store
from kavel.simulation.anvil import AnvilFork
from kavel.simulation.models import IntakeResult, TradeSimulationResult

logger = logging.getLogger(__name__)

DEFAULT_BUY_WETH_WEI = 10**16  # 0.01 WETH probe trade
DEFAULT_MIN_RETURN_RATIO = 0.50
GAS_BUFFER_WEI = 2 * 10**17  # 0.2 ETH on fork for gas


def _send_signed(w3: Web3, account: Any, tx_params: dict[str, Any]) -> dict[str, Any]:
    tx = {
        "from": account.address,
        "nonce": w3.eth.get_transaction_count(account.address),
        "chainId": w3.eth.chain_id,
        **tx_params,
    }
    if "maxFeePerGas" in tx:
        tx.pop("gasPrice", None)
    elif "gasPrice" not in tx:
        tx["gasPrice"] = w3.eth.gas_price
    if "gas" not in tx:
        tx["gas"] = min(w3.eth.estimate_gas(tx) * 2, 3_000_000)
    signed = account.sign_transaction(tx)
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return dict(receipt)


def simulate_round_trip(
    w3: Web3,
    *,
    block_number: int,
    router_address: str,
    weth_address: str,
    token_address: str,
    buy_weth_wei: int = DEFAULT_BUY_WETH_WEI,
) -> TradeSimulationResult:
    """Simulate a fresh wallet buying then selling token_address on an Anvil fork."""
    buyer = Account.create()
    weth = Web3.to_checksum_address(weth_address)
    token_addr = Web3.to_checksum_address(token_address)
    router_addr = Web3.to_checksum_address(router_address)

    # Fund fresh probe wallet on the local fork only.
    w3.provider.make_request(
        "anvil_setBalance",  # type: ignore[arg-type]
        [buyer.address, hex(buy_weth_wei + GAS_BUFFER_WEI)],
    )

    router = w3.eth.contract(address=router_addr, abi=UNISWAP_V2_ROUTER_ABI)
    token = w3.eth.contract(address=token_addr, abi=ERC20_ABI)
    deadline = int(w3.eth.get_block("latest")["timestamp"]) + 600

    try:
        buy_tx = router.functions.swapExactETHForTokensSupportingFeeOnTransferTokens(
            0,
            [weth, token_addr],
            buyer.address,
            deadline,
        ).build_transaction({"from": buyer.address, "value": buy_weth_wei})
        buy_receipt = _send_signed(w3, buyer, buy_tx)
        if buy_receipt.get("status") != 1:
            return TradeSimulationResult(
                block_number=block_number,
                buy_succeeded=False,
                sell_succeeded=False,
                weth_in_wei=buy_weth_wei,
                tokens_bought=0,
                weth_out_wei=0,
                error="buy_reverted",
            )
    except (Web3Exception, ValueError, RuntimeError) as exc:
        return TradeSimulationResult(
            block_number=block_number,
            buy_succeeded=False,
            sell_succeeded=False,
            weth_in_wei=buy_weth_wei,
            tokens_bought=0,
            weth_out_wei=0,
            error=f"buy_error: {exc}",
        )

    tokens_bought = int(token.functions.balanceOf(buyer.address).call())
    if tokens_bought <= 0:
        return TradeSimulationResult(
            block_number=block_number,
            buy_succeeded=False,
            sell_succeeded=False,
            weth_in_wei=buy_weth_wei,
            tokens_bought=0,
            weth_out_wei=0,
            error="zero_tokens_received",
        )

    try:
        approve_tx = token.functions.approve(router_addr, tokens_bought).build_transaction(
            {"from": buyer.address}
        )
        approve_receipt = _send_signed(w3, buyer, approve_tx)
        if approve_receipt.get("status") != 1:
            return TradeSimulationResult(
                block_number=block_number,
                buy_succeeded=True,
                sell_succeeded=False,
                weth_in_wei=buy_weth_wei,
                tokens_bought=tokens_bought,
                weth_out_wei=0,
                error="approve_reverted",
            )

        eth_before_sell = int(w3.eth.get_balance(buyer.address))
        sell_tx = router.functions.swapExactTokensForETHSupportingFeeOnTransferTokens(
            tokens_bought,
            0,
            [token_addr, weth],
            buyer.address,
            deadline,
        ).build_transaction({"from": buyer.address})
        sell_receipt = _send_signed(w3, buyer, sell_tx)
        if sell_receipt.get("status") != 1:
            return TradeSimulationResult(
                block_number=block_number,
                buy_succeeded=True,
                sell_succeeded=False,
                weth_in_wei=buy_weth_wei,
                tokens_bought=tokens_bought,
                weth_out_wei=0,
                error="sell_reverted",
            )

        eth_after_sell = int(w3.eth.get_balance(buyer.address))
        gas_used = int(sell_receipt.get("gasUsed", 0))
        eff_gas_price = int(sell_receipt.get("effectiveGasPrice", 0))
        weth_out_wei = max(0, eth_after_sell + gas_used * eff_gas_price - eth_before_sell)
    except (Web3Exception, ValueError, RuntimeError) as exc:
        return TradeSimulationResult(
            block_number=block_number,
            buy_succeeded=True,
            sell_succeeded=False,
            weth_in_wei=buy_weth_wei,
            tokens_bought=tokens_bought,
            weth_out_wei=0,
            error=f"sell_error: {exc}",
        )

    return TradeSimulationResult(
        block_number=block_number,
        buy_succeeded=True,
        sell_succeeded=True,
        weth_in_wei=buy_weth_wei,
        tokens_bought=tokens_bought,
        weth_out_wei=weth_out_wei,
    )


def evaluate_intake(
    pair: PairRecord,
    simulation: TradeSimulationResult,
    *,
    min_liquidity_wei: int,
    current_weth_wei: int | None = None,
    min_return_ratio: float = DEFAULT_MIN_RETURN_RATIO,
) -> IntakeResult:
    """Apply Kavel's intake filter rules to a candidate pair and simulation."""
    if current_weth_wei is not None and current_weth_wei < min_liquidity_wei:
        return IntakeResult(
            pair_address=pair.pair_address,
            block_number=simulation.block_number,
            passed=False,
            reason="below_min_liquidity",
            simulation=simulation,
        )
    if (
        current_weth_wei is not None
        and pair.snapshot_weth_wei
        and current_weth_wei < int(pair.snapshot_weth_wei * 0.2)
    ):
        return IntakeResult(
            pair_address=pair.pair_address,
            block_number=simulation.block_number,
            passed=False,
            reason="liquidity_already_removed",
            simulation=simulation,
        )
    if not simulation.buy_succeeded:
        return IntakeResult(
            pair_address=pair.pair_address,
            block_number=simulation.block_number,
            passed=False,
            reason="buy_failed",
            simulation=simulation,
        )
    if not simulation.sell_succeeded:
        return IntakeResult(
            pair_address=pair.pair_address,
            block_number=simulation.block_number,
            passed=False,
            reason="sell_failed",
            simulation=simulation,
        )
    if simulation.return_ratio < min_return_ratio:
        return IntakeResult(
            pair_address=pair.pair_address,
            block_number=simulation.block_number,
            passed=False,
            reason="excessive_tax",
            simulation=simulation,
        )
    return IntakeResult(
        pair_address=pair.pair_address,
        block_number=simulation.block_number,
        passed=True,
        reason=None,
        simulation=simulation,
    )


def simulate_pair_on_fork(
    settings: Settings,
    pair: PairRecord,
    block_number: int,
    *,
    buy_weth_wei: int = DEFAULT_BUY_WETH_WEI,
    retries: int = 2,
) -> tuple[TradeSimulationResult, int]:
    """Spin up an Anvil fork at block_number, read WETH reserve, and run round-trip simulation."""
    import time

    archive_url = settings.require_archive_rpc_url()
    last_exc: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with AnvilFork(
                fork_url=archive_url,
                fork_block_number=block_number,
                chain_id=settings.base_chain_id,
                anvil_bin=settings.anvil_bin,
                host=settings.anvil_host,
                port=0,
            ) as fork_w3:
                pair_contract = fork_w3.eth.contract(
                    address=Web3.to_checksum_address(pair.pair_address),
                    abi=UNISWAP_V2_PAIR_ABI,
                )
                r0, r1, _ = pair_contract.functions.getReserves().call()
                weth_wei = int(r1) if pair.token_is_token0 else int(r0)
                sim = simulate_round_trip(
                    fork_w3,
                    block_number=block_number,
                    router_address=settings.uniswap_v2_router,
                    weth_address=settings.base_weth,
                    token_address=pair.token_address,
                    buy_weth_wei=buy_weth_wei,
                )
                return sim, weth_wei
        except (TimeoutError, RuntimeError) as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    assert last_exc is not None
    raise last_exc


def run_intake_filter(
    settings: Settings,
    store: Store,
    *,
    pairs: list[PairRecord] | None = None,
    simulator_fn: Callable[[PairRecord, int], tuple[TradeSimulationResult, int | None]]
    | None = None,
    buy_weth_wei: int = DEFAULT_BUY_WETH_WEI,
    min_return_ratio: float = DEFAULT_MIN_RETURN_RATIO,
) -> list[IntakeResult]:
    """Evaluate all snapshot_ready pairs, persist simulation rows, and update pair status."""
    targets = pairs if pairs is not None else store.list_pairs_by_status("snapshot_ready")
    results: list[IntakeResult] = []

    for pair in targets:
        if simulator_fn is not None:
            sim, current_weth_wei = simulator_fn(pair, pair.snapshot_block)
        else:
            sim, current_weth_wei = simulate_pair_on_fork(
                settings, pair, pair.snapshot_block, buy_weth_wei=buy_weth_wei
            )

        decision = evaluate_intake(
            pair,
            sim,
            min_liquidity_wei=settings.min_liquidity_wei,
            current_weth_wei=current_weth_wei,
            min_return_ratio=min_return_ratio,
        )
        store.record_intake_simulation(
            pair_address=pair.pair_address,
            block_number=sim.block_number,
            passed=decision.passed,
            buy_succeeded=sim.buy_succeeded,
            sell_succeeded=sim.sell_succeeded,
            weth_in_wei=sim.weth_in_wei,
            weth_out_wei=sim.weth_out_wei,
            tax_ratio=sim.tax_ratio,
            reason=decision.reason,
            raw=sim.to_dict(),
        )
        new_status = "intake_passed" if decision.passed else "intake_failed"
        store.update_pair_status(pair.pair_address, new_status, decision.reason)
        logger.info(
            "Intake %s for %s at block %d (reason=%s, return=%.3f)",
            new_status,
            pair.pair_address,
            sim.block_number,
            decision.reason,
            sim.return_ratio,
        )
        results.append(decision)

    return results
