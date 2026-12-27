"""CLI entrypoint for the Kavel read-only dashboard."""

from __future__ import annotations

import argparse

import uvicorn

from kavel.config import load_settings
from kavel.dashboard.app import create_dashboard_app


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Kavel dashboard server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host.")
    parser.add_argument("--port", type=int, default=8080, help="Bind port.")
    args = parser.parse_args()

    settings = load_settings()
    app = create_dashboard_app(settings.db_path)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
