"""Lifecycle wrapper around Foundry's Anvil fork node."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time

from web3 import Web3


def resolve_anvil_bin(configured: str = "anvil") -> str:
    """Locate the anvil executable on PATH or under ~/.foundry/bin."""
    found = shutil.which(configured)
    if found:
        return found
    fallback = os.path.expanduser("~/.foundry/bin/anvil")
    if os.path.isfile(fallback) and os.access(fallback, os.X_OK):
        return fallback
    raise FileNotFoundError(
        f"Foundry anvil binary not found ({configured!r} or ~/.foundry/bin/anvil)."
    )


def _pick_free_port(host: str) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((host, 0))
        return int(sock.getsockname()[1])


class AnvilFork:
    """Context manager that runs an ephemeral Anvil fork pinned to a block."""

    def __init__(
        self,
        *,
        fork_url: str,
        fork_block_number: int,
        chain_id: int = 8453,
        anvil_bin: str = "anvil",
        host: str = "127.0.0.1",
        port: int = 0,
        startup_timeout_sec: float = 45.0,
    ) -> None:
        self.fork_url = fork_url
        self.fork_block_number = fork_block_number
        self.chain_id = chain_id
        self.anvil_bin = anvil_bin
        self.host = host
        self.port = port or _pick_free_port(host)
        self.startup_timeout_sec = startup_timeout_sec
        self._proc: subprocess.Popen[bytes] | None = None
        self.w3: Web3 | None = None

    @property
    def rpc_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def start(self) -> Web3:
        binary = resolve_anvil_bin(self.anvil_bin)
        cmd = [
            binary,
            "--fork-url",
            self.fork_url,
            "--fork-block-number",
            str(self.fork_block_number),
            "--chain-id",
            str(self.chain_id),
            "--host",
            self.host,
            "--port",
            str(self.port),
            "--silent",
        ]
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        w3 = Web3(Web3.HTTPProvider(self.rpc_url, request_kwargs={"timeout": 10}))
        deadline = time.monotonic() + self.startup_timeout_sec
        while time.monotonic() < deadline:
            if self._proc.poll() is not None:
                stderr = (
                    self._proc.stderr.read().decode(errors="replace")
                    if self._proc.stderr
                    else ""
                )
                raise RuntimeError(f"Anvil exited early (code {self._proc.returncode}): {stderr}")
            try:
                if w3.is_connected():
                    self.w3 = w3
                    return w3
            except Exception:
                pass
            time.sleep(0.15)
        self.stop()
        raise TimeoutError(f"Timed out waiting for Anvil fork on {self.rpc_url}")

    def stop(self) -> None:
        if self._proc is None:
            return
        if self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=5)
        self._proc = None
        self.w3 = None

    def __enter__(self) -> Web3:
        return self.start()

    def __exit__(self, *_: object) -> None:
        self.stop()
