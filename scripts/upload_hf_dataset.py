"""Upload pre-built dashboard artifacts to a free public Hugging Face Dataset.

Usage:
    python scripts/upload_hf_dataset.py --repo-id linhct05/vietnam-procurement-dashboard-data
"""
from __future__ import annotations

import argparse
import os
import tarfile
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
DEPLOY_DIR = ROOT / "data/processed/deploy"
TABLES_DIR = ROOT / "reports/tables"


def pack_tables(out_path: Path) -> None:
    with tarfile.open(out_path, "w:gz") as tar:
        for path in sorted(TABLES_DIR.iterdir()):
            if path.is_file():
                tar.add(path, arcname=path.name)


def main() -> None:
    parser = argparse.ArgumentParser(description="Upload dashboard bundle to a public HF Dataset.")
    parser.add_argument(
        "--repo-id",
        default="linhct05/vietnam-procurement-dashboard-data",
        help="Target HF Dataset ID (e.g. linhct05/vietnam-procurement-dashboard-data)",
    )
    parser.add_argument("--token", default=os.environ.get("HF_TOKEN"), help="Hugging Face Write token")
    args = parser.parse_args()

    db_file = DEPLOY_DIR / "dashboard.duckdb"
    model_file = DEPLOY_DIR / "planner_model.joblib"
    for f in (db_file, model_file):
        if not f.exists():
            raise FileNotFoundError(f"Missing {f}. Run `python -m scripts.build_deploy_bundle` first.")

    api = HfApi(token=args.token)
    who = api.whoami()
    print(f"Authenticated as: {who.get('name', 'unknown')}", flush=True)

    api.create_repo(repo_id=args.repo_id, repo_type="dataset", private=False, exist_ok=True)
    print(f"Dataset ready: https://huggingface.co/datasets/{args.repo_id}", flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        tables_tar = Path(tmp) / "tables.tar.gz"
        pack_tables(tables_tar)

        for local, name in [
            (tables_tar, "tables.tar.gz"),
            (model_file, "planner_model.joblib"),
            (db_file, "dashboard.duckdb"),
        ]:
            size_mb = local.stat().st_size / (1024 * 1024)
            print(f"Uploading {name} ({size_mb:.2f} MB)...", flush=True)
            api.upload_file(
                path_or_fileobj=str(local),
                path_in_repo=name,
                repo_id=args.repo_id,
                repo_type="dataset",
                commit_message=f"Upload {name}",
            )

    print("\nAll artifacts uploaded!", flush=True)
    print(f"Dataset URL: https://huggingface.co/datasets/{args.repo_id}", flush=True)


if __name__ == "__main__":
    main()
