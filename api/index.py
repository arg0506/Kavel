"""Vercel serverless entrypoint for Kavel's read-only web app and Risk API v1."""

from __future__ import annotations

import shutil
from pathlib import Path

from kavel.dashboard.app import create_dashboard_app

_ROOT = Path(__file__).resolve().parent.parent
_SRC_DB = _ROOT / "kavel_snapshot.db"
_TMP_DB = Path("/tmp/kavel.db")

if _SRC_DB.exists() and not _TMP_DB.exists():
    shutil.copy2(_SRC_DB, _TMP_DB)

app = create_dashboard_app(_TMP_DB)
