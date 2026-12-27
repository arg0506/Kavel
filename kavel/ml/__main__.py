"""CLI entrypoint for chronological model training from Kavel SQLite data."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from kavel.config import load_settings
from kavel.db.store import Store
from kavel.ml.train import build_dataset_from_store, save_model, train_chronological


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a chronological Kavel logistic model.")
    parser.add_argument("--db", default=None, help="SQLite DB path override.")
    parser.add_argument("--out", default="models/kavel_logreg.json", help="Model JSON output path.")
    parser.add_argument("--train-fraction", type=float, default=0.7)
    parser.add_argument("--epochs", type=int, default=400)
    args = parser.parse_args()

    settings = load_settings()
    with Store(args.db or settings.db_path) as store:
        samples = build_dataset_from_store(store)
    model, report = train_chronological(
        samples,
        train_fraction=args.train_fraction,
        epochs=args.epochs,
    )
    save_model(model, Path(args.out))
    print(json.dumps({"model_path": args.out, "evaluation": asdict(report)}, indent=2))


if __name__ == "__main__":
    main()
