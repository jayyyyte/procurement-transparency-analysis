"""Bài toán 1 (§7.1): when a competitive package is posted, will only one contractor bid?

Binary classification on information available before bids are opened (features.single_bidder_frame).
Models: majority + solicitor-history-only (references) · Logistic Regression (baseline) · Random Forest (main) ·
LightGBM (advanced; falls back to scikit-learn HistGradientBoosting if lightgbm is not installed).
Evaluation: hold-out of the last `test_months` months; the best model is chosen by time-ordered CV on the
training period, never on the test set. One bidder is a sign of weak competition, not evidence of wrongdoing.
"""
from __future__ import annotations

import json
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.compose import ColumnTransformer  # noqa: E402
from sklearn.dummy import DummyClassifier  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,  # noqa: E402
                             f1_score, precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import TimeSeriesSplit, cross_val_score  # noqa: E402
from sklearn.pipeline import Pipeline, make_pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder, StandardScaler  # noqa: E402

from src.eda.plots import SERIES, SURFACE, TEXT_2  # noqa: E402  (also applies the shared rcParams)
from src.model.features import HISTORY, PACKAGE, SPLITTING, WINDOW, single_bidder_frame, time_split  # noqa: E402

try:
    from lightgbm import LGBMClassifier
except ImportError:  # optional dependency
    LGBMClassifier = None

MAJORITY, HISTORY_ONLY = "Lớp đa số (tham chiếu)", "Chỉ lịch sử bên mời thầu (tham chiếu)"
REFERENCES = (MAJORITY, HISTORY_ONLY)


def _pipe(model, cats: list[str], nums: list[str], scale: bool = False) -> Pipeline:
    num_steps = [SimpleImputer(strategy="median")] + ([StandardScaler()] if scale else [])
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20, sparse_output=False), cats),
        ("num", make_pipeline(*num_steps), nums),
    ])
    return Pipeline([("prep", prep), ("m", model)])


def _boosting(seed: int):
    if LGBMClassifier is None:
        return "HistGradientBoosting", HistGradientBoostingClassifier(max_iter=500, learning_rate=0.05, random_state=seed)
    return "LightGBM", LGBMClassifier(n_estimators=600, learning_rate=0.03, num_leaves=31, min_child_samples=30,
                                      subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=seed, verbose=-1)


def build_models(cats: list[str], nums: list[str], seed: int) -> dict[str, tuple[Pipeline, list[str]]]:
    """name -> (pipeline, input columns)"""
    cols = cats + nums
    name, boosting = _boosting(seed)
    return {
        MAJORITY: (_pipe(DummyClassifier(strategy="prior"), cats, nums), cols),
        HISTORY_ONLY: (_pipe(LogisticRegression(), [], HISTORY[:1], scale=True), HISTORY[:1]),
        "Logistic Regression": (_pipe(LogisticRegression(max_iter=2000), cats, nums, scale=True), cols),
        "Random Forest": (_pipe(RandomForestClassifier(n_estimators=300, min_samples_leaf=10, max_features=0.3,
                                                       n_jobs=-1, random_state=seed), cats, nums), cols),
        name: (_pipe(boosting, cats, nums), cols),
    }


def _metrics(y, p) -> dict[str, float]:
    flag = p >= 0.5
    return {"ROC_AUC": roc_auc_score(y, p), "PR_AUC": average_precision_score(y, p), "accuracy": accuracy_score(y, flag),
            "precision": precision_score(y, flag, zero_division=0), "recall": recall_score(y, flag),
            "F1": f1_score(y, flag), "brier": brier_score_loss(y, p)}


def _grouped_importance(pipe: Pipeline, cats: list[str]) -> pd.Series | None:
    """Impurity/split importance summed back from one-hot columns to the original feature."""
    model = pipe.named_steps["m"]
    if not hasattr(model, "feature_importances_"):
        return None
    names = pipe.named_steps["prep"].get_feature_names_out()
    orig = []
    for n in names:
        kind, rest = n.split("__", 1)
        orig.append(next((c for c in cats if rest.startswith(c + "_")), rest) if kind == "cat" else rest)
    s = pd.Series(model.feature_importances_, index=names, dtype=float).groupby(orig).sum()
    return s / s.sum()


def _ablation(train, test, cats, nums, seed) -> pd.DataFrame:
    """Boosting model refitted on growing feature sets: what each group of signals adds on the test period."""
    package = [c for c in nums if c in PACKAGE]
    sets = {"Thông tin gói thầu": package, "+ lịch sử bên mời thầu": package + HISTORY,
            "+ tín hiệu chia nhỏ (mô hình chính)": package + HISTORY + [c for c in nums if c in SPLITTING]}
    sets["+ thời gian mời thầu (có thể leakage)"] = sets["+ tín hiệu chia nhỏ (mô hình chính)"] + WINDOW
    rows = []
    for name, cols in sets.items():
        pipe = _pipe(_boosting(seed)[1], cats, cols).fit(train[cats + cols], train["y"])
        m = _metrics(test["y"], pipe.predict_proba(test[cats + cols])[:, 1])
        rows.append({"dac_trung": name, "so_dac_trung": len(cats + cols),
                     **{c: m[c] for c in ("ROC_AUC", "PR_AUC", "accuracy", "F1")}})
    return pd.DataFrame(rows)


def run(df: pd.DataFrame, cfg, logger) -> dict:
    mc = cfg["model"]
    seed = mc["random_state"]
    d, cats, nums = single_bidder_frame(df, cfg)
    if len(d) < mc["min_rows"]:
        logger.warning("single-bidder model skipped: only %d labelled packages (< min_rows=%d)", len(d), mc["min_rows"])
        return {"skipped": True, "rows": len(d)}
    train, test, cutoff = time_split(d, mc["test_months"])
    train = train[train["biet_luc"] <= cutoff]   # labels not yet public at the cut-off cannot be trained on
    if train["y"].nunique() < 2 or test["y"].nunique() < 2:
        logger.warning("single-bidder model skipped: train or test holds a single class")
        return {"skipped": True, "rows": len(d)}
    logger.info("single bidder: rows=%d train=%d (%.1f%% positive) test=%d (%.1f%%), test after %s, features=%s",
                len(d), len(train), 100 * train["y"].mean(), len(test), 100 * test["y"].mean(), cutoff.date(), cats + nums)

    rows, fitted = [], {}
    for name, (pipe, cols) in build_models(cats, nums, seed).items():
        t0 = time.time()
        # train is sorted by posting date, so every fold is validated on packages posted after those it learned from
        cv = cross_val_score(pipe, train[cols], train["y"], cv=TimeSeriesSplit(mc["cv_folds"]), scoring="roc_auc")
        pipe.fit(train[cols], train["y"])
        p = pipe.predict_proba(test[cols])[:, 1]
        m = _metrics(test["y"], p)
        rows.append({"model": name, "cv_ROC_AUC_mean": cv.mean(), "cv_ROC_AUC_std": cv.std(),
                     **{f"test_{k}": v for k, v in m.items()}, "fit_seconds": round(time.time() - t0, 1)})
        fitted[name] = (pipe, p)
        logger.info("%-38s cv AUC=%.3f | test AUC=%.3f acc=%.3f F1=%.3f", name, cv.mean(), m["ROC_AUC"], m["accuracy"],
                    m["F1"])
    comp = pd.DataFrame(rows)
    best = comp[~comp["model"].isin(REFERENCES)].sort_values("cv_ROC_AUC_mean").iloc[-1]["model"]
    best_pipe, best_p = fitted[best]

    imp = {n: _grouped_importance(pipe, cats) for n, (pipe, _) in fitted.items()}
    imp = pd.DataFrame({n: s for n, s in imp.items() if s is not None})
    sample = test.sample(min(len(test), 10000), random_state=seed)
    perm = permutation_importance(best_pipe, sample[cats + nums], sample["y"], n_repeats=5, random_state=seed,
                                  scoring="roc_auc")
    perm_col = f"permutation ({best})"
    imp[perm_col] = pd.Series(perm.importances_mean, index=cats + nums)

    ablation = _ablation(train, test, cats, nums, seed)
    decile = pd.DataFrame({"y": test["y"].to_numpy(), "p": best_p})
    decile["nhom"] = np.ceil(decile["p"].rank(method="first", pct=True) * 10).astype(int)
    decile = decile.groupby("nhom").agg(so_goi=("y", "size"), xac_suat_du_doan_tb=("p", "mean"),
                                        ty_le_1nt_thuc_te=("y", "mean")).reset_index()
    new = (test["lich_su_log_so_goi"] == 0).to_numpy()
    auc = lambda mask: float(roc_auc_score(test["y"][mask], best_p[mask])) if test["y"][mask].nunique() == 2 else None  # noqa: E731
    tn, fp, fn, tp = (int(v) for v in confusion_matrix(test["y"], best_p >= 0.5).ravel())

    tables, figs = cfg.path("tables_dir"), cfg.path("figures_dir")
    tables.mkdir(parents=True, exist_ok=True)
    figs.mkdir(parents=True, exist_ok=True)
    comp.round(5).to_csv(tables / "single_bidder_comparison.csv", index=False)
    ablation.round(5).to_csv(tables / "single_bidder_ablation.csv", index=False)
    decile.round(5).to_csv(tables / "single_bidder_deciles.csv", index=False)
    imp.sort_values(perm_col, ascending=False).round(5).to_csv(tables / "single_bidder_importance.csv",
                                                               index_label="feature")
    summary = {"rows": len(d), "train_rows": len(train), "test_rows": len(test), "test_after": str(cutoff.date()),
               "positive_rate_train": float(train["y"].mean()), "positive_rate_test": float(test["y"].mean()),
               "features": cats + nums, "best_model": best, "confusion_best": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
               "test_share_without_history": float(new.mean()), "auc_without_history": auc(new),
               "auc_with_history": auc(~new), "comparison": comp.round(5).to_dict("records")}
    (tables / "single_bidder_metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    _plot_comparison(comp, figs / "fig09_so_sanh_phan_loai.png", summary)
    _plot_importance(imp, perm_col, figs / "fig10_feature_importance.png")
    _plot_roc_deciles(test["y"], fitted, decile, best, figs / "fig11_roc_va_nhom_rui_ro.png")
    return summary


def _plot_comparison(comp: pd.DataFrame, path, s) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.6), sharey=True)
    c = comp.iloc[::-1]
    for ax, col, label in zip(axes, ["test_ROC_AUC", "test_accuracy", "test_F1"], ["ROC-AUC", "Accuracy", "F1 (lớp 1 nhà thầu)"]):
        ax.barh(c["model"], c[col], color=SERIES[0], height=0.6, edgecolor=SURFACE, linewidth=2)
        for i, v in enumerate(c[col]):
            ax.text(v, i, f" {v:.3f}", va="center", fontsize=8, color=TEXT_2)
        ax.set_xlim(0, 1)
        ax.set_title(label)
        ax.grid(axis="y", visible=False)
    fig.suptitle(f"Dự đoán gói cạnh tranh chỉ có 1 nhà thầu — tập test {s['test_rows']:,} gói (đăng sau {s['test_after']}, "
                 f"{s['positive_rate_test']:.1%} có 1 nhà thầu)", x=0.01, ha="left", weight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _plot_importance(imp: pd.DataFrame, perm_col: str, path) -> None:
    fig, axes = plt.subplots(1, len(imp.columns), figsize=(4.6 * len(imp.columns), 4.2))
    for ax, col in zip(np.atleast_1d(axes), imp.columns):
        s = imp[col].dropna().sort_values()
        ax.barh(s.index, s.values, color=SERIES[0], height=0.6, edgecolor=SURFACE, linewidth=2)
        ax.set_title(col, fontsize=10)
        ax.set_xlabel("mức giảm ROC-AUC khi xáo trộn đặc trưng" if col == perm_col else "tỉ trọng trong mô hình")
        ax.grid(axis="y", visible=False)
    fig.suptitle("Mức độ ảnh hưởng của đặc trưng", x=0.01, ha="left", weight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _plot_roc_deciles(y, fitted: dict, decile: pd.DataFrame, best: str, path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))
    for name, color in zip(dict.fromkeys([best, "Logistic Regression", HISTORY_ONLY]), SERIES):
        p = fitted[name][1]
        fpr, tpr, _ = roc_curve(y, p)
        axes[0].plot(fpr, tpr, color=color, linewidth=2, label=f"{name}: AUC {roc_auc_score(y, p):.3f}")
    axes[0].plot([0, 1], [0, 1], color=TEXT_2, linewidth=1, linestyle="--", label="Đoán ngẫu nhiên: AUC 0.500")
    axes[0].set_xlabel("Tỉ lệ báo nhầm (gói ≥ 2 nhà thầu)")
    axes[0].set_ylabel("Tỉ lệ bắt đúng (gói 1 nhà thầu)")
    axes[0].set_title("Đường ROC trên tập test")
    axes[0].legend(fontsize=8, loc="lower right")
    axes[1].bar(decile["nhom"], decile["ty_le_1nt_thuc_te"], color=SERIES[0], width=0.7, edgecolor=SURFACE, linewidth=2,
                label="Thực tế")
    axes[1].plot(decile["nhom"], decile["xac_suat_du_doan_tb"], color=SERIES[1], linewidth=2, marker="o", markersize=8,
                 markeredgecolor=SURFACE, markeredgewidth=2, label="Dự đoán trung bình")
    axes[1].set_xticks(decile["nhom"])
    axes[1].set_ylim(0, 1)
    axes[1].yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    axes[1].set_xlabel("Nhóm 10% số gói, từ xác suất dự đoán thấp nhất (1) đến cao nhất (10)")
    axes[1].set_title(f"Tỉ lệ gói chỉ có 1 nhà thầu theo nhóm — {best}")
    axes[1].grid(axis="x", visible=False)
    axes[1].legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
