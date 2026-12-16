"""Exploratory inference for the competitive tenders in fig07."""
import numpy as np
import pandas as pd
from scipy.stats import binomtest

BUYER = "ma_ben_moi_thau"
COUNT = "so_nha_thau_tham_du"
COLUMNS = [BUYER, COUNT, "hinh_thuc_nhom", "tiet_kiem_pct", "nam", "linh_vuc"]
REPS, SEED = 1999, 42


def eligible(df):
    comp = df.loc[df.hinh_thuc_nhom == "Cạnh tranh", COLUMNS]
    valid = (np.isfinite(comp.tiet_kiem_pct) & comp[COUNT].ge(1)
             & comp[COUNT].mod(1).eq(0) & comp[BUYER].str.strip().ne("") & comp[BUYER].notna())
    d = comp.loc[valid].copy()
    d["multi"] = d[COUNT].ge(2)
    d["saving"] = d.tiet_kiem_pct * 100
    return d, len(comp)


def weighted_median(values, weights):
    """Sorted values with integer multiplicities, including zero."""
    cum = np.cumsum(weights)
    n = int(cum[-1])
    if not n:
        return np.nan
    a, b = cum.searchsorted([(n + 1) // 2, n // 2 + 1])
    return (values[a] + values[b]) / 2


def bootstrap(d, reps=REPS, seed=SEED):
    # Sort once. Use the same buyer draws for both groups to retain dependence.
    ordered = d.sort_values("saving")
    codes, buyers = pd.factorize(ordered[BUYER])
    y = ordered.saving.to_numpy(dtype=float)
    multi = ordered.multi.to_numpy(dtype=bool)
    groups = [(y[m], codes[m]) for m in (~multi, multi)]
    rng = np.random.default_rng(seed)
    gaps = []
    for _ in range(reps):
        w = np.bincount(rng.integers(len(buyers), size=len(buyers)), minlength=len(buyers))
        one, many = (weighted_median(v, w[i]) for v, i in groups)
        gaps.append(many - one)
    return np.asarray(gaps)


def paired(d, strata=()):
    med = d.groupby([BUYER, *strata, "multi"], observed=True).saving.median().unstack("multi")
    pairs = med.reindex(columns=[False, True]).dropna()
    gaps = pairs[True] - pairs[False]
    return gaps.groupby(level=0).median() if strata else gaps


def sign_test(gaps):
    signs = np.sign(gaps.round(10))
    pos, neg = int((signs > 0).sum()), int((signs < 0).sum())
    return pos, neg, binomtest(pos, pos + neg, p=0.5) if pos + neg else None


def describe(name, d):
    one = d.loc[~d.multi, "saving"]
    many = d.loc[d.multi, "saving"]
    a, b = one.median(), many.median()
    return [name, len(one), len(many), a, b, b - a]


def render(d, total, mode):
    lines = ["# Suy luận thống kê — cạnh tranh và tiết kiệm (hình 07)", ""]
    if mode != "raw":
        lines += [f"> Dữ liệu {mode} chỉ dùng để chạy thử.", ""]
    lines += [f"Trong {total:,} gói cạnh tranh, giữ **{len(d):,}** gói của {d[BUYER].nunique():,} bên mời thầu. "
              f"Loại {total-len(d):,} gói thiếu mã đơn vị, có tỷ lệ tiết kiệm không xác định hoặc số nhà thầu không hợp lệ. "
              "Tiết kiệm = 100 × (1 − giá trúng / giá gói). Mỗi gói có trọng số bằng nhau.", ""]
    overall = describe("Toàn bộ", d)
    if min(overall[1:3]) == 0:
        return lines + ["Thiếu nhóm đối chiếu, chưa thể suy luận."]
    lines += ["**Chênh lệch trung vị Δ = nhóm ≥2 trừ nhóm 1 nhà thầu.**", "",
              "| Phạm vi | Số gói 1 | Số gói ≥2 | Trung vị 1 (%) | Trung vị ≥2 (%) | Δ (điểm %) |",
              "|---|---:|---:|---:|---:|---:|"]
    rows = [overall]
    for key in ("nam", "linh_vuc"):
        for label, part in d.groupby(key, observed=True):
            rows.append(describe(str(label), part))
    for label, n, m, a, b, diff in rows:
        stats = f"{a:.2f} | {b:.2f} | {diff:+.2f}" if n and m else "— | — | —"
        lines.append(f"| {label} | {n:,} | {m:,} | {stats} |")
    lines += ["", "Các hàng theo năm đăng tải và lĩnh vực chỉ mô tả độ nhạy. "
              "Năm đầu và cuối có thể thiếu tháng. Dấu — chỉ nhóm thiếu đối chứng.", ""]
    if min(d.groupby("multi")[BUYER].nunique()) < 30:
        return lines + ["Ít hơn 30 đơn vị ở ít nhất một nhóm. Chỉ báo cáo mô tả theo quy ước của dự án."]
    draws = bootstrap(d)
    lo, hi = np.quantile(draws, [.025, .975])
    lines += [f"**Độ bất định của Δ gộp theo gói.** Δ = {overall[-1]:+.2f} điểm phần trăm, "
              f"khoảng tin cậy bootstrap 95% **[{lo:.2f}, {hi:.2f}]**, "
              f"sai số chuẩn {draws.std(ddof=1):.3f} điểm phần trăm. "
              f"Lấy mẫu có hoàn lại {REPS:,} lần (seed {SEED}). Mỗi lần rút bằng số đơn vị ban đầu, "
              "giữ toàn bộ gói của mỗi đơn vị theo số lần được rút và tính lại Δ. "
              "Hai đầu khoảng là phân vị 2,5% và 97,5% của các Δ này. "
              + ("Khoảng chứa 0 nên chưa xác định rõ chiều chênh lệch." if lo <= 0 <= hi
                 else "Khoảng không chứa 0, cho thấy chiều chênh lệch ổn định khi thay đổi mẫu đơn vị."), ""]
    gaps = paired(d)
    pos, neg, test = sign_test(gaps)
    lines += ["**Kiểm định dấu hai phía theo bên mời thầu.** Với mỗi đơn vị có cả hai nhóm, "
              "tính chênh lệch hai trung vị trong đơn vị. Mỗi đơn vị có một phiếu. "
              "Gọi p là xác suất chênh lệch dương khi hai trung vị khác nhau. "
              "H₀: p = 0,5. H₁: p ≠ 0,5. Mức ý nghĩa 5%. "
              "Kiểm định này xét chiều chênh lệch giữa các đơn vị, khác với Δ gộp theo gói.", "",
              f"Có {len(gaps):,} đơn vị đủ hai nhóm, gồm {pos:,} dương, {neg:,} âm và "
              f"{len(gaps)-pos-neg:,} hòa (loại khỏi kiểm định sau khi làm tròn đến 10 chữ số thập phân)."]
    if test:
        ci = test.proportion_ci(confidence_level=.95, method="exact")
        pv = "< 0,0001" if test.pvalue < .0001 else f"= {test.pvalue:.5g}"
        decision = "Bác bỏ" if test.pvalue < .05 else "Chưa đủ bằng chứng bác bỏ"
        lines += [f"Tỷ lệ dương trong các đơn vị không hòa là **{test.statistic:.2%}** "
                  f"(KTC nhị thức chính xác 95% [{ci.low:.2%}, {ci.high:.2%}]). "
                  f"Kiểm định nhị thức chính xác cho p-value {pv}. **{decision} H₀**."]
    else:
        lines += ["Không có cặp khác nhau để kiểm định."]
    matched = paired(d, ("nam", "linh_vuc"))
    if len(matched):
        lines += ["", "**Độ nhạy khi so sánh cùng năm và lĩnh vực.** Chỉ giữ các tổ hợp đơn vị × năm × "
                  "lĩnh vực có cả hai nhóm. Tính chênh lệch trong từng tổ hợp, sau đó lấy trung vị "
                  f"theo đơn vị. Trong {len(matched):,} đơn vị còn lại, "
                  f"{(matched.round(10) > 0).mean():.1%} có chênh lệch dương (tính cả hòa trong mẫu số). "
                  f"Trung vị các chênh lệch theo đơn vị là {matched.median():+.2f} điểm phần trăm. "
                  "Con số này có thể khác Δ gộp vì mẫu thu hẹp và mỗi đơn vị có trọng số bằng nhau, "
                  "kể cả khi số gói rất khác nhau. Không thể quy toàn bộ khác biệt cho năm hay lĩnh vực."]
    return lines + ["", "**Giới hạn và ứng dụng.** Đây là phân tích thăm dò sau EDA. "
                    "Khoảng tin cậy và kiểm định giả định các bên mời thầu độc lập và đại diện cho các đơn vị tương tự. "
                    "Chúng đo biến động khi thay đổi mẫu đơn vị, không đo sai lệch do thiếu dữ liệu hay cú sốc chung. "
                    "So sánh nội bộ chỉ áp dụng cho đơn vị có cả hai nhóm. Quy mô, độ khó và điều kiện thị trường "
                    "có thể đồng thời ảnh hưởng đến số người dự thầu và giá. Dùng kết quả để chọn nhóm gói cần "
                    "rà soát điều kiện tham gia. Không suy ra mức tiết kiệm nhân quả khi thêm nhà thầu hay kết luận vi phạm."]


def write(df, cfg, mode):
    d, total = eligible(df)
    out = cfg.path("reports_dir") / "statistical_inference.md"
    out.write_text("\n".join(render(d, total, mode)) + "\n", encoding="utf-8")
    return out

