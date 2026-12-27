"""Export Kavel's frontend and read-only JSON snapshots to ./public for static CDN hosting."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from kavel.dashboard.app import create_dashboard_app
from kavel.db.store import Store

_STATIC_FILES = (
    "favicon.svg",
    "logo-k.svg",
    "logo-uniswap.webp",
    "hero-temple-hd.jpg",
    "footer-cathedral-hd.jpg",
    "asset-tower-hd.jpg",
    "card-liquidity-hd.jpg",
    "card-plane-hd.jpg",
    "card-spark-hd.jpg",
    "card-shield-hd.jpg",
    "dashboard-preview.png",
    "logos",
)


def build_static_site(db_path: Path, out_dir: Path) -> None:
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    app = create_dashboard_app(db_path)
    client = TestClient(app)

    pages = {
        "/": out_dir / "index.html",
        "/dashboard": out_dir / "dashboard" / "index.html",
        "/docs": out_dir / "docs" / "index.html",
        "/robots.txt": out_dir / "robots.txt",
        "/sitemap.xml": out_dir / "sitemap.xml",
        "/llms.txt": out_dir / "llms.txt",
    }
    for route, dest in pages.items():
        resp = client.get(route)
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)

    json_routes = {
        "/api/report": out_dir / "api" / "report.json",
        "/api/overview": out_dir / "api" / "overview.json",
        "/api/pairs?limit=100": out_dir / "api" / "pairs.json",
        "/api/batches?limit=50": out_dir / "api" / "batches.json",
        "/api/scores": out_dir / "api" / "scores.json",
        "/api/v1/summary": out_dir / "api" / "v1" / "summary.json",
        "/api/v1/track-record": out_dir / "api" / "v1" / "track-record.json",
    }
    for route, dest in json_routes.items():
        resp = client.get(route)
        resp.raise_for_status()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(resp.content)

    with Store(db_path) as store:
        batches = store.list_batches(limit=200)
        for batch in batches:
            batch_id = str(batch["batch_id"])
            resp = client.get(f"/api/batches/{batch_id}")
            resp.raise_for_status()
            dest = out_dir / "api" / "batches" / f"{batch_id}.json"
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(resp.content)

        pairs = client.get("/api/pairs?limit=1000").json()
        seen_addrs: set[str] = set()
        for pair in pairs:
            for key in ("token_address", "pair_address"):
                addr = str(pair[key]).lower()
                if addr in seen_addrs:
                    continue
                seen_addrs.add(addr)
                resp = client.get(f"/api/v1/risk/{addr}")
                resp.raise_for_status()
                dest = out_dir / "api" / "v1" / "risk" / f"{addr}.json"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(resp.content)

    src_static = Path(__file__).resolve().parent.parent / "kavel" / "dashboard" / "static"
    dst_static = out_dir / "static"
    dst_static.mkdir(parents=True, exist_ok=True)
    for item in _STATIC_FILES:
        src = src_static / item
        dst = dst_static / item
        if src.is_dir():
            shutil.copytree(src, dst)
        elif src.exists():
            shutil.copy2(src, dst)

    print(
        f"Built static frontend in {out_dir} "
        f"({len(batches)} batches, {len(seen_addrs)} risk lookup files)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build static Kavel frontend into ./public.")
    parser.add_argument("--db", default="data/kavel.db", help="Source SQLite DB path.")
    parser.add_argument("--out", default="public", help="Output directory.")
    args = parser.parse_args()
    build_static_site(Path(args.db), Path(args.out))


if __name__ == "__main__":
    main()
