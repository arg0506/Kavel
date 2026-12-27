"""Data models for Anvil trade simulation and intake filtering."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TradeSimulationResult:
    """Outcome of a simulated buy-then-sell round trip from a fresh wallet."""

    block_number: int
    buy_succeeded: bool
    sell_succeeded: bool
    weth_in_wei: int
    tokens_bought: int
    weth_out_wei: int
    error: str | None = None

    @property
    def return_ratio(self) -> float:
        if self.weth_in_wei <= 0 or not (self.buy_succeeded and self.sell_succeeded):
            return 0.0
        return self.weth_out_wei / self.weth_in_wei

    @property
    def tax_ratio(self) -> float:
        return max(0.0, min(1.0, 1.0 - self.return_ratio))

    def to_dict(self) -> dict[str, Any]:
        return {
            "block_number": self.block_number,
            "buy_succeeded": self.buy_succeeded,
            "sell_succeeded": self.sell_succeeded,
            "weth_in_wei": str(self.weth_in_wei),
            "tokens_bought": str(self.tokens_bought),
            "weth_out_wei": str(self.weth_out_wei),
            "return_ratio": self.return_ratio,
            "tax_ratio": self.tax_ratio,
            "error": self.error,
        }


@dataclass(frozen=True)
class IntakeResult:
    """Decision from the 15-minute intake filter for a candidate pair."""

    pair_address: str
    block_number: int
    passed: bool
    reason: str | None = None
    simulation: TradeSimulationResult | None = None
