import logging

import numpy as np
import pandas as pd

from src.model import clustering


def packages(n=400, seed=0):
    rng = np.random.default_rng(seed)
    direct = rng.random(n) < 0.6
    ratio = np.where(direct, 1.0, rng.uniform(0.7, 1.0, n))
    price = np.exp(rng.normal(20, 1, n))
    return pd.DataFrame({"ma_tbmt": [f"IB{i}" for i in range(n)], "gia_goi_thau": price, "gia_trung_thau": price * ratio,
                         "ty_le_trung_thau": ratio, "tiet_kiem_pct": 1 - ratio,
                         "so_nha_thau_tham_du": np.where(direct, 0, rng.integers(1, 6, n)).astype(float),
                         "hinh_thuc_nhom": np.where(direct, "Chỉ định thầu", "Cạnh tranh"), "linh_vuc": "Hàng hóa"})


def test_price_outliers_do_not_form_their_own_cluster(cfg):
    """A data-entry error (winning price 4.29e12 times the package price) must be left out, not become a cluster."""
    df = packages()
    bad = df.head(1).assign(ma_tbmt="BAD", gia_goi_thau=1.0, gia_trung_thau=4.29e12, ty_le_trung_thau=4.29e12,
                            tiet_kiem_pct=1 - 4.29e12)
    no_result = df.head(1).assign(ma_tbmt="OPEN", gia_trung_thau=np.nan, ty_le_trung_thau=np.nan, tiet_kiem_pct=np.nan)
    cfg.path("tables_dir").mkdir(parents=True)
    clustering.run(pd.concat([df, bad, no_result], ignore_index=True), cfg, logging.getLogger("test"))
    profile = pd.read_csv(cfg.path("tables_dir") / "kmeans_clusters.csv")
    assert profile["so_goi"].sum() == len(df)
    assert profile["so_goi"].min() > 1
    assert profile["tiet_kiem_trung_vi"].between(0, 0.3).all()
