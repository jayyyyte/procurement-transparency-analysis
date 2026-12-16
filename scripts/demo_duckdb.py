"""Run from the repo root. Pass --all to skip pauses."""
import argparse
import os
from pathlib import Path

import duckdb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="print all results without pausing")
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parents[1])
    sql = Path("scripts/demo.sql").read_text(encoding="utf-8")
    db = Path("data/procurement.duckdb")
    try:
        con = duckdb.connect(str(db), read_only=True) if db.exists() else duckdb.connect()
    except duckdb.IOException:
        print("Database unavailable. Reading local Parquet files with DuckDB.")
        con = duckdb.connect()
    with con:
        views = {row[0] for row in con.execute("SHOW TABLES").fetchall()}
        for name in ("packages", "anomaly_scores"):
            if name not in views:
                con.execute(f"CREATE TEMP VIEW {name} AS FROM 'data/processed/{name}.parquet'")
        for i, statement in enumerate(con.extract_statements(sql)):
            if i and not args.all:
                input("\n[Enter] Next question ")
            print("\n" + statement.query.strip().splitlines()[0])
            result = con.execute(statement)
            rows = [[col[0] for col in result.description]]
            rows.extend([str(v) for v in row] for row in result.fetchall())
            widths = [max(map(len, col)) for col in zip(*rows)]
            for row in rows:
                print("  ".join(v.ljust(w) for v, w in zip(row, widths)).rstrip())


if __name__ == "__main__":
    main()
