"""Pre-build lightweight deployment artifacts for low-RAM hosting (e.g., Render Free 512 MB).

Outputs (under data/processed/deploy/):
  - dashboard.duckdb: read-only DuckDB database containing `bids`, `ranks`, `cutoff`, `buyers`
    tables plus `packages` and `anomaly_scores` views (no string duplication).
  - planner_model.joblib: pre-trained LightGBM pipeline and holdout arrays for Tender Planner.

Usage:
    python scripts/build_deploy_bundle.py
"""
from __future__ import annotations

import time
from pathlib import Path

import duckdb
import joblib

from src.ui.planner import Planner

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
OUT = DATA / "deploy"


def build_duckdb(out_path: Path) -> None:
    if out_path.exists():
        out_path.unlink()
    wal = out_path.with_suffix(".duckdb.wal")
    if wal.exists():
        wal.unlink()

    t0 = time.perf_counter()
    con = duckdb.connect(str(out_path))
    try:
        packages = str(DATA / "packages.parquet")
        scores = str(DATA / "anomaly_scores.parquet")

        con.read_parquet(packages).create_view("raw_packages")
        con.read_parquet(scores).create_view("raw_scores")

        con.execute("""
            CREATE TABLE ranks AS
            WITH ordered AS (SELECT *, row_number() OVER () seq FROM raw_scores)
            SELECT ma_tbmt, n_methods_flagged,
                   row_number() OVER (ORDER BY score_rule DESC, seq) rule_rank,
                   row_number() OVER (ORDER BY score_iforest DESC, seq) forest_rank,
                   row_number() OVER (ORDER BY score_lof DESC, seq) lof_rank
            FROM ordered
        """)
        con.execute("""
            CREATE TABLE cutoff AS
            WITH totals AS (SELECT count(*) n, sum(n_methods_flagged)//3 k FROM ranks)
            SELECT n, k FROM totals WHERE NOT EXISTS (
                SELECT 1 FROM ranks WHERE n_methods_flagged !=
                    (rule_rank<=k)::INT + (forest_rank<=k)::INT + (lof_rank<=k)::INT
            )
        """)
        con.execute("""
            CREATE TABLE _all_bids AS
            SELECT p.ma_tbmt AS id,
                   p.ten_goi_thau AS title,
                   p.nam AS y,
                   p.thang AS m,
                   p.linh_vuc AS sector,
                   p.hinh_thuc_nhom AS method,
                   p.gia_trung_thau AS price,
                   p.gia_goi_thau AS budget,
                   p.so_nha_thau_tham_du AS bidders,
                   p.tiet_kiem_pct AS saving,
                   s.n_methods_flagged AS flags,
                   p.tinh_thanh AS province,
                   p.ben_moi_thau AS buyer,
                   p.ma_ben_moi_thau AS buyer_id,
                   p.nha_thau_trung_thau AS winner,
                   p.hinh_thuc_raw AS kind,
                   p.ngay_dang_tai AS posted,
                   greatest(p.ngay_dang_tai, coalesce(p.thoi_diem_mo_thau, p.thoi_diem_dong_mo_thau)) AS opened,
                   s.score_rule,
                   s.score_iforest,
                   s.score_lof,
                   p.ty_le_trung_thau,
                   p.is_synthetic,
                   p.hinh_thuc_lua_chon_nha_thau,
                   p.ngay_dang_kqlcnt,
                   p.plan_type,
                   p.phuong_thuc,
                   p.qua_mang,
                   p.tong_muc_dau_tu_kh
            FROM raw_packages p
            LEFT JOIN raw_scores s USING (ma_tbmt)
            ORDER BY flags DESC NULLS LAST, score_rule DESC NULLS LAST, price DESC NULLS LAST, id
        """)
        con.execute("""
            CREATE VIEW bids AS
            SELECT id, title, y, m, sector, method, price, budget, bidders, saving, flags,
                   province, buyer, buyer_id, winner, kind, posted, opened,
                   score_rule, score_iforest, score_lof
            FROM _all_bids
        """)
        con.execute("""
            CREATE TABLE buyers AS
            SELECT buyer_id, arg_max(buyer, posted) AS buyer, count(*) AS n
            FROM bids
            WHERE method = 'Cạnh tranh' AND buyer_id IS NOT NULL
            GROUP BY buyer_id
        """)
        con.execute("""
            CREATE VIEW packages AS
            SELECT id AS ma_tbmt,
                   title AS ten_goi_thau,
                   y AS nam,
                   m AS thang,
                   sector AS linh_vuc,
                   method AS hinh_thuc_nhom,
                   price AS gia_trung_thau,
                   budget AS gia_goi_thau,
                   bidders AS so_nha_thau_tham_du,
                   saving AS tiet_kiem_pct,
                   province AS tinh_thanh,
                   buyer AS ben_moi_thau,
                   buyer_id AS ma_ben_moi_thau,
                   winner AS nha_thau_trung_thau,
                   kind AS hinh_thuc_raw,
                   posted AS ngay_dang_tai,
                   ty_le_trung_thau,
                   is_synthetic,
                   hinh_thuc_lua_chon_nha_thau,
                   ngay_dang_kqlcnt,
                   plan_type,
                   phuong_thuc,
                   qua_mang,
                   tong_muc_dau_tu_kh
            FROM _all_bids
        """)
        con.execute("""
            CREATE VIEW anomaly_scores AS
            SELECT id AS ma_tbmt,
                   flags AS n_methods_flagged,
                   score_rule,
                   score_iforest,
                   score_lof
            FROM _all_bids
            WHERE flags IS NOT NULL
        """)
        con.execute("CHECKPOINT")
    finally:
        con.close()

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Built {out_path} ({size_mb:.1f} MB) in {time.perf_counter() - t0:.1f}s", flush=True)


def build_planner_model(out_path: Path) -> None:
    t0 = time.perf_counter()
    planner = Planner()
    planner.train(DATA / "packages.parquet")
    if planner.state != "ready":
        raise RuntimeError(f"Planner training failed: state={planner.state}")
    payload = {
        "name": planner.name,
        "pipe": planner.pipe,
        "cats": planner.cats,
        "prior": planner.prior,
        "actual": planner.actual,
        "ids": planner.ids,
        "prob": planner.prob,
        "cutoff": planner.cutoff,
    }
    joblib.dump(payload, out_path, compress=3)
    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Built {out_path} ({size_mb:.2f} MB) in {time.perf_counter() - t0:.1f}s", flush=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    build_duckdb(OUT / "dashboard.duckdb")
    build_planner_model(OUT / "planner_model.joblib")


if __name__ == "__main__":
    main()
