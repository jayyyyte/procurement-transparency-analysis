"""Offline presentation example for the December 2026 data snapshot."""
import gzip
import json
from math import isclose
from pathlib import Path

import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parents[1] / "data"
BATCH = DATA / "raw/tbmt/20261002_174150/batch_00017.jsonl.gz"
CODE = "IB2600040558"


def lookup(name, columns=None):
    rows = pq.read_table(DATA / "processed" / name, columns=columns,
                         filters=[("ma_tbmt", "=", CODE)]).to_pylist()
    if len(rows) != 1:
        raise ValueError(f"Expected one row for {CODE} in {name}, found {len(rows)}")
    return rows[0]


def main():
    print(f"REAL DATA  |  {CODE}  |  {BATCH.relative_to(DATA)}")
    clean = lookup("packages.parquet", ["notify_version", "step_code", "gia_goi_thau",
                   "gia_trung_thau", "so_nha_thau_tham_du", "tiet_kiem_pct"])
    with gzip.open(BATCH, "rt", encoding="utf-8") as stream:
        raw = next(r for line in stream for r in json.loads(line)["payload"]["page"]["content"]
                   if r["notifyNo"] == CODE and str(r["notifyVersion"]) == str(clean["notify_version"])
                   and r["stepCode"] == clean["step_code"])
    print("\n1  RAW API RECORD            ->  CLEAN PACKAGE")
    for key, col in [("bidPrice", "gia_goi_thau"), ("bidWinningPrice", "gia_trung_thau"),
                     ("numBidderJoin", "so_nha_thau_tham_du")]:
        value = raw[key]
        if float(sum(value) if isinstance(value, list) else value) != clean[col]:
            raise ValueError(f"Raw and clean values disagree for {key}")
        print(f"   {key} {value!s:<17} ->  {col} = {clean[col]:,.0f}")
    saving = 1 - clean["gia_trung_thau"] / clean["gia_goi_thau"]
    if not isclose(saving, clean["tiet_kiem_pct"]):
        raise ValueError("Savings mismatch")
    print(f"\n2  Savings = 1 - winning price / budget = {saving:.2%}  [verified]")
    s = lookup("anomaly_scores.parquet")
    print(f"\n3  SAVED ANOMALY SCORES  |  {s['ma_tbmt']}")
    print(f"   Rule {s['score_rule']:.3f}   Isolation Forest {s['score_iforest']:.3f}"
          f"   LOF {s['score_lof']:.3f}")
    print(f"   Methods flagging this package: {s['n_methods_flagged']} / 3")


if __name__ == "__main__":
    main()
