"""Runtime configuration loaded from environment variables / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from web3 import Web3

DEFAULT_UNISWAP_V2_FACTORY = "0x8909Dc15e40173Ff4699343b6eB8132c65e18eC6"
DEFAULT_UNISWAP_V2_ROUTER = "0x4752ba5DBc23f44D87826276BF6Fd6b1C372aD24"
DEFAULT_AERODROME_V2_FACTORY = "0x420DD381b31aEf6683db6B902084cB0FFECe40Da"
DEFAULT_AERODROME_V2_ROUTER = "0xcF77a3Ba9A5CA399B7c97c74d54e5b1Beb874E43"
DEFAULT_BASE_WETH = "0x4200000000000000000000000000000000000006"
DEFAULT_CHECKPOINT_BLOCKS = (1800, 10800, 43200)
SNAPSHOT_PROFILES: dict[str, tuple[int, int]] = {
    # profile -> (snapshot_delay_blocks, commit_window_minutes)
    "standard": (450, 10),  # ~15m snapshot + 10m commit (held-token survival)
    "fast": (90, 3),        # ~3m snapshot + 3m commit (early screening profile)
}


def _parse_int_tuple(raw: str, default: tuple[int, ...]) -> tuple[int, ...]:
    cleaned = [part.strip() for part in raw.split(",") if part.strip()]
    if not cleaned:
        return default
    return tuple(int(part) for part in cleaned)


@dataclass(frozen=True)
class Settings:
    """Typed configuration for Kavel collector, validator, and miner."""

    # Bittensor
    bt_network: str = "test"
    bt_netuid: int | None = None
    bt_validator_wallet: str = "validator"
    bt_validator_hotkey: str = "default"
    bt_miner_wallet: str = "miner"
    bt_miner_hotkey: str = "default"

    # Base RPC & contracts
    base_rpc_url: str = ""
    base_archive_rpc_url: str = ""
    base_chain_id: int = 8453
    uniswap_v2_factory: str = DEFAULT_UNISWAP_V2_FACTORY
    uniswap_v2_router: str = DEFAULT_UNISWAP_V2_ROUTER
    aerodrome_v2_factory: str = DEFAULT_AERODROME_V2_FACTORY
    aerodrome_v2_router: str = DEFAULT_AERODROME_V2_ROUTER
    base_weth: str = DEFAULT_BASE_WETH

    # Scope & timing thresholds (Base ~2s blocks)
    snapshot_profile: str = "standard"
    min_liquidity_weth: float = 1.0
    snapshot_delay_blocks: int = 450
    commit_window_minutes: int = 10
    horizon_blocks: int = 43200
    checkpoint_blocks: tuple[int, ...] = DEFAULT_CHECKPOINT_BLOCKS

    # Simulation (Foundry Anvil)
    anvil_bin: str = "anvil"
    anvil_host: str = "127.0.0.1"
    anvil_port: int = 8545

    # Storage
    db_path: Path = Path("./data/kavel.db")

    # Miner HTTP service
    miner_host: str = "127.0.0.1"
    miner_port: int = 8091

    @property
    def archive_rpc_or_default(self) -> str:
        """Return archive RPC URL when set, falling back to primary RPC URL."""
        return self.base_archive_rpc_url or self.base_rpc_url

    @property
    def min_liquidity_wei(self) -> int:
        return int(self.min_liquidity_weth * 10**18)

    def require_rpc_url(self) -> str:
        if not self.base_rpc_url:
            raise ValueError("BASE_RPC_URL is required. Copy .env.example to .env and set it.")
        return self.base_rpc_url

    def require_archive_rpc_url(self) -> str:
        url = self.archive_rpc_or_default
        if not url:
            raise ValueError(
                "BASE_ARCHIVE_RPC_URL (or BASE_RPC_URL) is required for historical state reads."
            )
        return url


def load_settings(env_file: str | Path | None = None) -> Settings:
    """Load Settings from environment variables (and optional .env file)."""
    if env_file is not None:
        load_dotenv(env_file, override=False)
    else:
        load_dotenv(override=False)

    netuid_raw = os.getenv("BT_NETUID", "").strip()
    netuid = int(netuid_raw) if netuid_raw else None

    factory = Web3.to_checksum_address(
        os.getenv("UNISWAP_V2_FACTORY", DEFAULT_UNISWAP_V2_FACTORY)
    )
    router = Web3.to_checksum_address(os.getenv("UNISWAP_V2_ROUTER", DEFAULT_UNISWAP_V2_ROUTER))
    weth = Web3.to_checksum_address(os.getenv("BASE_WETH", DEFAULT_BASE_WETH))

    profile = os.getenv("SNAPSHOT_PROFILE", "standard").strip().lower() or "standard"
    if profile not in SNAPSHOT_PROFILES:
        raise ValueError(f"Invalid SNAPSHOT_PROFILE={profile!r}. Use 'standard' or 'fast'.")
    default_delay, default_commit_min = SNAPSHOT_PROFILES[profile]

    return Settings(
        bt_network=os.getenv("BT_NETWORK", "test"),
        bt_netuid=netuid,
        bt_validator_wallet=os.getenv("BT_VALIDATOR_WALLET", "validator"),
        bt_validator_hotkey=os.getenv("BT_VALIDATOR_HOTKEY", "default"),
        bt_miner_wallet=os.getenv("BT_MINER_WALLET", "miner"),
        bt_miner_hotkey=os.getenv("BT_MINER_HOTKEY", "default"),
        base_rpc_url=os.getenv("BASE_RPC_URL", "").strip(),
        base_archive_rpc_url=os.getenv("BASE_ARCHIVE_RPC_URL", "").strip(),
        base_chain_id=int(os.getenv("BASE_CHAIN_ID", "8453")),
        uniswap_v2_factory=factory,
        uniswap_v2_router=router,
        aerodrome_v2_factory=Web3.to_checksum_address(
            os.getenv("AERODROME_V2_FACTORY", DEFAULT_AERODROME_V2_FACTORY)
        ),
        aerodrome_v2_router=Web3.to_checksum_address(
            os.getenv("AERODROME_V2_ROUTER", DEFAULT_AERODROME_V2_ROUTER)
        ),
        base_weth=weth,
        snapshot_profile=profile,
        min_liquidity_weth=float(os.getenv("MIN_LIQUIDITY_WETH", "1.0")),
        snapshot_delay_blocks=int(os.getenv("SNAPSHOT_DELAY_BLOCKS", str(default_delay))),
        commit_window_minutes=int(os.getenv("COMMIT_WINDOW_MINUTES", str(default_commit_min))),
        horizon_blocks=int(os.getenv("HORIZON_BLOCKS", "43200")),
        checkpoint_blocks=_parse_int_tuple(
            os.getenv("CHECKPOINT_BLOCKS", ""),
            DEFAULT_CHECKPOINT_BLOCKS,
        ),
        anvil_bin=os.getenv("ANVIL_BIN", "anvil"),
        anvil_host=os.getenv("ANVIL_HOST", "127.0.0.1"),
        anvil_port=int(os.getenv("ANVIL_PORT", "8545")),
        db_path=Path(os.getenv("KAVEL_DB_PATH", "./data/kavel.db")),
        miner_host=os.getenv("MINER_HOST", "127.0.0.1"),
        miner_port=int(os.getenv("MINER_PORT", "8091")),
    )
