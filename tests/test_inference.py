import numpy as np
import pandas as pd

from src.eda.inference import BUYER, COUNT, bootstrap, eligible, paired, render, sign_test, weighted_median


def sample():
    return pd.DataFrame({
        BUYER: list("aabbcc"), COUNT: [1, 2] * 3,
        "tiet_kiem_pct": [.01, .03, .02, .01, .04, .04],
        "nam": [2024] * 5 + [2025], "linh_vuc": "A", "hinh_thuc_nhom": "Cạnh tranh",
    })


def test_scope_and_missing_comparison():
    df = sample()
    df.loc[0, BUYER] = ""
    df.loc[1, COUNT] = 0
    df.loc[2, "tiet_kiem_pct"] = np.inf
    df.loc[3, "hinh_thuc_nhom"] = "Khác"
    df.loc[4, COUNT] = np.nan
    d, total = eligible(df)
    assert total == 5 and list(d.index) == [5]
    assert "Thiếu nhóm" in render(d, total, "fixture")[-1]


def test_matching_and_exact_two_sided_test():
    d, _ = eligible(sample())
    np.testing.assert_allclose(paired(d), [2, -1, 0])
    assert list(paired(d, ("nam", "linh_vuc")).index) == ["a", "b"]
    pos, neg, result = sign_test(paired(d))
    assert (pos, neg, result.pvalue) == (1, 1, 1)
    assert sign_test(pd.Series([0]))[-1] is None
    assert sign_test(pd.Series([1] * 6))[-1].pvalue == .03125


def test_cluster_draws_match_literal_resampling():
    d, _ = eligible(sample())
    d = pd.concat([d, d.iloc[[0]]], ignore_index=True)
    buyers = d.sort_values("saving")[BUYER].unique()
    rng = np.random.default_rng(7)
    expected = []
    for _ in range(30):
        draw = pd.concat([d[d[BUYER] == b] for b in rng.choice(buyers, size=3)])
        med = draw.groupby("multi").saving.median()
        expected.append(med[True] - med[False])
    np.testing.assert_allclose(bootstrap(d, 30, 7), expected)
    assert weighted_median(np.array([1, 3, 9]), [2, 0, 2]) == 5

