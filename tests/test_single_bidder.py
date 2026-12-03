import logging

import numpy as np
import pandas as pd

from src.model import single_bidder
from src.model.features import single_bidder_frame

T0 = pd.Timestamp("2024-03-01")


def packages(rows):
    base = {"hinh_thuc_nhom": "Cạnh tranh", "hinh_thuc_raw": "DTRR", "so_nha_thau_tham_du": 2.0, "gia_goi_thau": 1e9,
            "tong_muc_dau_tu_kh": 4e9, "ma_ben_moi_thau": "B1", "linh_vuc": "Hàng hóa", "tinh_thanh": "Hà Nội",
            "plan_type": "TX", "phuong_thuc": "1_MTHS", "qua_mang": 1, "thoi_gian_thuc_hien_hop_dong": None, "nam": 2024,
            "ngay_dang_tai": T0}
    df = pd.DataFrame([{**base, **r} for r in rows])
    for c in ("thoi_diem_dong_mo_thau", "thoi_diem_mo_thau"):
        df[c] = df[c] if c in df else df["ngay_dang_tai"] + pd.Timedelta(days=10)
    return df


def random_packages(n=900, seed=0):
    """Solicitors differ in how often they attract one bidder; some opening dates are wrongly before the posting date."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        b = int(rng.integers(12))
        post = T0 + pd.Timedelta(days=int(rng.integers(600)))
        rows.append({"ma_tbmt": f"IB{i}", "ma_ben_moi_thau": f"B{b}", "ngay_dang_tai": post, "nam": post.year,
                     "thoi_diem_mo_thau": post + pd.Timedelta(days=int(rng.integers(-5, 30))),
                     "gia_goi_thau": float(np.exp(rng.normal(20, 1))),
                     "so_nha_thau_tham_du": 1.0 if rng.random() < (0.9 if b < 6 else 0.1) else float(rng.integers(2, 6))})
    return packages(rows)


def test_only_competitive_packages_with_a_known_count_are_labelled(cfg):
    df = packages([{"ma_tbmt": "ONE", "so_nha_thau_tham_du": 1}, {"ma_tbmt": "MANY", "so_nha_thau_tham_du": 4},
                   {"ma_tbmt": "ZERO", "so_nha_thau_tham_du": 0}, {"ma_tbmt": "MISSING", "so_nha_thau_tham_du": np.nan},
                   {"ma_tbmt": "DIRECT", "so_nha_thau_tham_du": 1, "hinh_thuc_nhom": "Chỉ định thầu"}])
    d, cats, nums = single_bidder_frame(df, cfg)
    assert d.set_index("ma_tbmt")["y"].to_dict() == {"ONE": 1, "MANY": 0}
    assert "thoi_gian_thuc_hien_hop_dong" not in nums   # empty column dropped
    known_after_opening = {"so_nha_thau_tham_du", "so_nha_thau_dat_kt", "gia_trung_thau", "ty_le_trung_thau",
                           "tiet_kiem_pct", "biet_luc", "so_ngay_moi_thau", "y"}
    assert not known_after_opening & set(cats + nums)


def test_history_only_counts_packages_opened_before_posting(cfg):
    """Brute force over every pair; a package must never see its own label, even with a wrong opening date."""
    d, _, _ = single_bidder_frame(random_packages(), cfg)
    k = cfg["model"]["history_prior_weight"]
    for i, r in d.iterrows():
        known = d["thoi_diem_mo_thau"].where(d["thoi_diem_mo_thau"] > d["ngay_dang_tai"], d["ngay_dang_tai"])
        past = d[(d["ma_ben_moi_thau"] == r["ma_ben_moi_thau"]) & (known < r["ngay_dang_tai"])]
        assert i not in past.index
        assert np.isclose(r["lich_su_log_so_goi"], np.log1p(len(past)))
        assert np.isclose(r["lich_su_ty_le_1nt"], (past["y"].sum() + 0.5 * k) / (len(past) + k))


def test_run_learns_the_solicitor_pattern_and_writes_outputs(cfg):
    s = single_bidder.run(random_packages(), cfg, logging.getLogger("test"))
    comp = pd.DataFrame(s["comparison"]).set_index("model")
    assert comp.loc[single_bidder.MAJORITY, "test_ROC_AUC"] == 0.5
    assert comp.loc[s["best_model"], "test_ROC_AUC"] > 0.8
    assert s["best_model"] not in single_bidder.REFERENCES
    assert sum(s["confusion_best"].values()) == s["test_rows"]
    for name in ("comparison.csv", "ablation.csv", "deciles.csv", "importance.csv", "metrics.json"):
        assert (cfg.path("tables_dir") / f"single_bidder_{name}").exists()
    assert len(list(cfg.path("figures_dir").glob("fig*.png"))) == 3


def test_run_skips_small_data(cfg):
    assert single_bidder.run(packages([{"ma_tbmt": "IB1"}]), cfg, logging.getLogger("test"))["skipped"]
