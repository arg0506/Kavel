"""Smoke tests verifying the Kavel development environment."""

import os
import shutil
import sqlite3
import sys

import bittensor
import fastapi
import httpx
import pydantic
import web3

import kavel


def test_python_version() -> None:
    assert (3, 10) <= sys.version_info < (3, 15)


def test_package_imports() -> None:
    assert kavel.__version__ == "0.1.0"
    assert hasattr(bittensor, "Wallet")
    assert hasattr(bittensor, "http_auth")
    assert hasattr(web3, "Web3")
    assert hasattr(web3, "AsyncWeb3")
    assert fastapi.__version__
    assert httpx.__version__
    assert pydantic.__version__
    assert sqlite3.sqlite_version


def test_anvil_available() -> None:
    anvil_bin = os.environ.get("ANVIL_BIN", "anvil")
    found = shutil.which(anvil_bin)
    if found is None:
        fallback = os.path.expanduser("~/.foundry/bin/anvil")
        assert os.path.isfile(fallback) and os.access(fallback, os.X_OK), (
            "Foundry anvil not found on PATH or in ~/.foundry/bin/anvil"
        )
