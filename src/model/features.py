"""Feature frames for the single-bidder classifier and the anomaly models."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.clean.contractors import explode_winners

# §7.1 inputs: everything here is public when the notice is posted, before bids are opened
CATEGORICAL = ["linh_vuc", "tinh_thanh", "hinh_thuc_raw", "plan_type", "phuong_thuc"]
PACKAGE = ["log_gia_goi", "nam", "thang_trong_nam", "qua_mang", "thoi_gian_thuc_hien_hop_dong"]
HISTORY = ["lich_su_ty_le_1nt", "lich_su_log_so_goi"]   # the solicitor's earlier competitive tenders
SPLITTING = ["log_so_goi_30_ngay", "ty_trong_gia_kh"]   # many / small pieces of one plan
# ablation only: the closing date may have been extended because few bidders came, which would leak the label
WINDOW = ["so_ngay_moi_thau"]


def single_bidder_frame(df: pd.DataFrame, cfg) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Competitive packages with a known bidder count; label y = 1 when exactly one contractor took part.

    Returns (frame, categorical cols, numeric cols without WINDOW). Columns that are entirely empty in this
    dataset (e.g. contract duration from the list API) are dropped. The bidder count is only ever the label.
    """
    mc = cfg["model"]
    d = df[(df["hinh_thuc_nhom"] == "Cạnh tranh") & (df["gia_goi_thau"] > 0)]
    d = d.dropna(subset=["ngay_dang_tai", "ma_ben_moi_thau"]).sort_values("ngay_dang_tai").reset_index(drop=True)
    d["log_gia_goi"] = np.log(d["gia_goi_thau"])
    d["thang_trong_nam"] = d["ngay_dang_tai"].dt.month
    d["qua_mang"] = pd.to_numeric(d["qua_mang"], errors="coerce")
    d["thoi_gian_thuc_hien_hop_dong"] = pd.to_numeric(d["thoi_gian_thuc_hien_hop_dong"], errors="coerce")
    plan_total = d["tong_muc_dau_tu_kh"].where(d["tong_muc_dau_tu_kh"] > 0)
    d["ty_trong_gia_kh"] = (d["gia_goi_thau"] / plan_total).clip(upper=1)
    d["log_so_goi_30_ngay"] = np.log(trailing_count(d.groupby("ma_ben_moi_thau").ngroup(), d["ngay_dang_tai"], 30))
    d["so_ngay_moi_thau"] = ((d["thoi_diem_dong_mo_thau"] - d["ngay_dang_tai"]) / pd.Timedelta(days=1)).clip(0, 120)
    # 0 / missing = not opened yet, cancelled, or a form that publishes no count (CGTTRG): no label
    d = d[d["so_nha_thau_tham_du"] >= 1].reset_index(drop=True)
    d["y"] = (d["so_nha_thau_tham_du"] == 1).astype(int)
    # the label becomes public at bid opening; max() guards against opening dates entered before the posting date
    d["biet_luc"] = d["thoi_diem_mo_thau"].fillna(d["thoi_diem_dong_mo_thau"])
    d["biet_luc"] = d[["biet_luc", "ngay_dang_tai"]].max(axis=1)
    n, ones = past_single_bidder(d)
    k = mc["history_prior_weight"]
    d["lich_su_ty_le_1nt"] = (ones + 0.5 * k) / (n + k)   # shrunk to 0.5: a constant, so nothing is learned from labels
    d["lich_su_log_so_goi"] = np.log1p(n)
    cats = [c for c in CATEGORICAL if c in d and d[c].notna().any()]
    nums = [c for c in PACKAGE + HISTORY + SPLITTING if c in d and d[c].notna().any()]
    for c in cats:
        d[c] = d[c].fillna("NA").astype(str)
    return d, cats, nums


def past_single_bidder(d: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """For each package: (number, number with one bidder) of the same solicitor's packages whose bids were opened
    strictly before this one was posted. Needs d sorted by ngay_dang_tai, with y and biet_luc."""
    e = d[["ma_ben_moi_thau", "biet_luc", "y"]].sort_values("biet_luc", kind="stable")
    g = e.groupby("ma_ben_moi_thau")["y"]
    e = e.assign(n=g.cumcount() + 1, ones=g.cumsum()).drop(columns="y")
    m = pd.merge_asof(d[["ma_ben_moi_thau", "ngay_dang_tai"]], e, left_on="ngay_dang_tai", right_on="biet_luc",
                      by="ma_ben_moi_thau", allow_exact_matches=False)
    return m["n"].fillna(0).to_numpy(), m["ones"].fillna(0).to_numpy()


def time_split(d: pd.DataFrame, test_months: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    cutoff = d["ngay_dang_tai"].max() - pd.DateOffset(months=test_months)
    return d[d["ngay_dang_tai"] <= cutoff], d[d["ngay_dang_tai"] > cutoff], cutoff


def anomaly_frame(df: pd.DataFrame, cfg) -> pd.DataFrame:
    """Packages with a result + per-package competition signals (§FR-5 / §7.2)."""
    a = cfg["anomaly"]
    low, high = cfg["clean"]["ratio_outlier_low"], cfg["clean"]["ratio_outlier_high"]
    d = df[df["co_ket_qua"] & df["ty_le_trung_thau"].between(low, high)].copy()
    d["ngay_kq"] = d["ngay_dang_kqlcnt"].fillna(d["ngay_dang_tai"])
    d = d.dropna(subset=["nha_thau_key", "ngay_kq", "ma_ben_moi_thau"])
    d = d.sort_values(["ma_ben_moi_thau", "nha_thau_key", "ngay_kq"]).reset_index(drop=True)
    d["is_competitive"] = (d["hinh_thuc_nhom"] == "Cạnh tranh").astype(int)
    d["is_direct"] = (d["hinh_thuc_nhom"] == "Chỉ định thầu").astype(int)
    d["so_nha_thau"] = d["so_nha_thau_tham_du"].fillna(0)
    d["single_bidder"] = ((d["is_competitive"] == 1) & (d["so_nha_thau"] == 1)).astype(int)
    d["log_gia_goi"] = np.log(d["gia_goi_thau"])

    # one row per (package, winner): a consortium member or the winner of one lot is credited with the win
    pair_keys = ["ma_ben_moi_thau", "nha_thau_key"]
    w = explode_winners(d)[pair_keys + ["ngay_kq"]]
    w["wins"] = trailing_count(w.groupby(pair_keys).ngroup(), w["ngay_kq"], a["repeat_window_days"])
    # winner's share of the solicitor's packages, and the solicitor's concentration (HHI over winning slots)
    pair = w.groupby(pair_keys).size()
    tot = d.groupby("ma_ben_moi_thau").size()
    w = w.join((pair / tot.reindex(pair.index.get_level_values(0)).to_numpy()).rename("share"), on=pair_keys)
    hhi = ((pair / pair.groupby(level=0).transform("sum")) ** 2).groupby(level=0).sum()
    # a package with several winners carries the signal of its most repeated / most dominant winner
    by_package = w.groupby(level=0)[["wins", "share"]].max()
    d["wins_in_window"] = by_package["wins"].astype(float)
    d["winner_share"] = by_package["share"]
    d["solicitor_hhi"] = d["ma_ben_moi_thau"].map(hhi)
    d["solicitor_n"] = d["ma_ben_moi_thau"].map(tot)
    d["repeat_winner"] = (d["wins_in_window"] >= a["repeat_min_wins"]).astype(int)
    return d


def trailing_count(group: pd.Series, when: pd.Series, days: int) -> np.ndarray:
    """For each row, the number of rows of the same group dated in (when - days, when], itself included.

    Rows are matched by their own (group, time) position on one sorted axis, so the result cannot be
    misaligned — groupby().rolling() returns groups in an order that need not be the frame's.
    """
    g = group.to_numpy(dtype="int64")
    t = when.to_numpy(dtype="datetime64[s]").astype("int64")
    if not len(t):
        return np.zeros(0, dtype="int64")
    window = days * 86_400
    t = t - t.min()
    pos = g * (t.max() + window + 1) + t   # groups occupy disjoint, increasing ranges at least a window apart
    order = np.argsort(pos, kind="stable")
    ps = pos[order]
    out = np.empty(len(ps), dtype="int64")
    out[order] = np.searchsorted(ps, ps, side="right") - np.searchsorted(ps, ps - window, side="right")
    return out
