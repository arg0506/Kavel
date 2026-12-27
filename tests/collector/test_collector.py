"""Unit tests for PairCollector using lightweight fake web3 objects."""

from dataclasses import dataclass
from typing import Any

from kavel.collector import PairCollector
from kavel.config import DEFAULT_BASE_WETH, Settings
from kavel.db import Store


class _FakeTxHash:
    def __init__(self, value: str) -> None:
        self._value = value

    def hex(self) -> str:
        return self._value


class _FakeEventSource:
    def __init__(self, events: list[dict[str, Any]]) -> None:
        self._events = events

    def get_logs(self, from_block: int, to_block: int) -> list[dict[str, Any]]:
        return [e for e in self._events if from_block <= e["blockNumber"] <= to_block]


class _FakeEvents:
    def __init__(self, events: list[dict[str, Any]]) -> None:
        self.PairCreated = _FakeEventSource(events)


class _FakeCall:
    def __init__(self, value: tuple[int, int, int]) -> None:
        self._value = value

    def call(self, block_identifier: int) -> tuple[int, int, int]:
        assert block_identifier > 0
        return self._value


class _FakePairFunctions:
    def __init__(self, reserves: tuple[int, int, int]) -> None:
        self._reserves = reserves

    def getReserves(self) -> _FakeCall:
        return _FakeCall(self._reserves)


class _FakeContract:
    def __init__(
        self,
        *,
        events: list[dict[str, Any]] | None = None,
        reserves: tuple[int, int, int] = (0, 0, 0),
    ) -> None:
        self.events = _FakeEvents(events or [])
        self.functions = _FakePairFunctions(reserves)


@dataclass
class _FakeEth:
    block_number: int
    events: list[dict[str, Any]]
    reserves_by_pair: dict[str, tuple[int, int, int]]
    tx_senders: dict[str, str]

    def contract(self, address: str, abi: list[dict[str, Any]]) -> _FakeContract:
        reserves = self.reserves_by_pair.get(address.lower(), (0, 0, 0))
        return _FakeContract(events=self.events, reserves=reserves)

    def get_block(self, block_number: int) -> dict[str, int]:
        return {"timestamp": 1_700_000_000 + block_number * 2}

    def get_transaction(self, tx_hash: str) -> dict[str, str]:
        return {"from": self.tx_senders[tx_hash]}


class _FakeWeb3:
    def __init__(self, eth: _FakeEth) -> None:
        self.eth = eth


def test_collector_filters_weth_and_snapshots_liquidity() -> None:
    token_good = "0x0000000000000000000000000000000000000101"
    token_low = "0x0000000000000000000000000000000000000102"
    token_other = "0x0000000000000000000000000000000000000103"
    pair_good = "0x0000000000000000000000000000000000000201"
    pair_low = "0x0000000000000000000000000000000000000202"
    pair_non_weth = "0x0000000000000000000000000000000000000203"
    deployer = "0x0000000000000000000000000000000000000999"

    tx_good = "0x" + "1" * 64
    tx_low = "0x" + "2" * 64
    tx_other = "0x" + "3" * 64

    events = [
        {
            "blockNumber": 1000,
            "transactionHash": _FakeTxHash(tx_good),
            "args": {"token0": token_good, "token1": DEFAULT_BASE_WETH, "pair": pair_good},
        },
        {
            "blockNumber": 1005,
            "transactionHash": _FakeTxHash(tx_low),
            "args": {"token0": DEFAULT_BASE_WETH, "token1": token_low, "pair": pair_low},
        },
        {
            "blockNumber": 1010,
            "transactionHash": _FakeTxHash(tx_other),
            "args": {"token0": token_good, "token1": token_other, "pair": pair_non_weth},
        },
    ]

    fake_w3 = _FakeWeb3(
        _FakeEth(
            block_number=1500,
            events=events,
            reserves_by_pair={
                pair_good.lower(): (1000 * 10**18, 2 * 10**18, 0),
                pair_low.lower(): (5 * 10**17, 1000 * 10**18, 0),
            },
            tx_senders={tx_good: deployer, tx_low: deployer, tx_other: deployer},
        )
    )

    settings = Settings(snapshot_delay_blocks=450, min_liquidity_weth=1.0)
    with Store(":memory:") as store:
        collector = PairCollector(settings, store, w3=fake_w3, archive_w3=fake_w3)  # type: ignore[arg-type]
        summary = collector.run_once(from_block=990)

        assert summary.new_weth_pairs == 2
        assert summary.snapshots_taken == 2
        assert summary.passed_liquidity == 1
        assert summary.below_liquidity == 1

        good = store.get_pair(pair_good)
        low = store.get_pair(pair_low)
        assert good is not None and good.status == "snapshot_ready"
        assert good.token_is_token0 is True
        assert good.snapshot_weth_wei == 2 * 10**18
        assert good.deployer == deployer

        assert low is not None and low.status == "intake_failed"
        assert low.token_is_token0 is False
        assert low.intake_reason == "below_min_liquidity"
        assert store.get_pair(pair_non_weth) is None
