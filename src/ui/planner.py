"""Interactive scoring with the same feature frame and holdout as the project."""
from math import log, log1p, isfinite
from threading import Lock
import traceback


def inputs(p, prior):
    budget = float(p["budget"])
    total = float(p.get("plan") or 0)
    n, ones, recent = (int(p[k]) for k in ("history", "singles", "recent"))
    if not (isfinite(budget) and 0 < budget <= 1e18 and isfinite(total)
            and (total == 0 or total >= budget) and 0 <= ones <= n <= 10**7
            and 0 <= recent <= 10**7 and 1 <= int(p["month"]) <= 12):
        raise ValueError("Invalid scenario")
    return dict(linh_vuc=p["sector"], tinh_thanh=p["province"],
                hinh_thuc_raw=p["kind"], plan_type=p["funding"], phuong_thuc=p["procedure"],
                log_gia_goi=log(budget), nam=2026, thang_trong_nam=int(p["month"]),
                qua_mang=int(p["online"]), lich_su_ty_le_1nt=(ones+prior/2)/(n+prior),
                lich_su_log_so_goi=log1p(n), log_so_goi_30_ngay=log1p(recent),
                ty_trong_gia_kh=budget/total if total else float("nan"),
                thoi_gian_thuc_hien_hop_dong=float("nan"))


class Planner:
    def __init__(self):
        self.state = "training"
        self.lock = Lock()

    def train(self, path):
        try:
            import pandas as pd
            from src.config import load_config
            from src.model.features import single_bidder_frame, time_split, CATEGORICAL
            from src.model.single_bidder import build_models, _boosting
            cfg = load_config()
            mc = cfg["model"]
            self.prior = mc["history_prior_weight"]
            columns = CATEGORICAL + [
                "ma_tbmt", "hinh_thuc_nhom", "gia_goi_thau", "ngay_dang_tai", "ma_ben_moi_thau",
                "qua_mang", "thoi_gian_thuc_hien_hop_dong", "tong_muc_dau_tu_kh", "nam",
                "thoi_diem_dong_mo_thau", "so_nha_thau_tham_du", "thoi_diem_mo_thau"]
            frame, cats, nums = single_bidder_frame(pd.read_parquet(path, columns=columns), cfg)
            train, test, cutoff = time_split(frame, mc["test_months"])
            train = train[train.biet_luc <= cutoff]
            self.name = _boosting(mc["random_state"])[0]
            self.pipe, cols = build_models(cats, nums, mc["random_state"])[self.name]
            self.pipe.fit(train[cols], train.y)
            self.cats = cats
            self.actual = test.y.to_numpy()
            self.ids = test.ma_tbmt.to_numpy()
            self.prob = self.pipe.predict_proba(test[cols])[:, 1]
            self.cutoff = str(cutoff.date())
            self.state = "ready"
        except Exception:
            traceback.print_exc()
            self.state = "unavailable"

    def load_artifact(self, path):
        try:
            import joblib
            payload = joblib.load(path)
            self.name = payload["name"]
            self.pipe = payload["pipe"]
            self.cats = payload["cats"]
            self.prior = payload["prior"]
            self.actual = payload["actual"]
            self.ids = payload["ids"]
            self.prob = payload["prob"]
            self.cutoff = payload["cutoff"]
            self.state = "ready"
        except Exception:
            traceback.print_exc()
            self.state = "unavailable"

    def predict(self, params):
        if self.state != "ready":
            return dict(state=self.state)
        import pandas as pd
        row = inputs(params, self.prior)
        frame = pd.DataFrame([row])
        contributions = {}
        with self.lock:
            probability = float(self.pipe.predict_proba(frame)[0, 1])
            if self.name == "LightGBM":
                prep = self.pipe.named_steps["prep"]
                model = self.pipe.named_steps["m"].booster_
                values = model.predict(prep.transform(frame), pred_contrib=True, num_threads=1)[0]
                # Group all one-hot columns of a field, excluding the final intercept.
                for feature, value in zip(prep.get_feature_names_out(), values[:-1], strict=True):
                    kind, name = feature.split("__", 1)
                    if kind == "cat":
                        name = next(c for c in self.cats if name.startswith(c + "_"))
                    contributions[name] = contributions.get(name, 0.0) + float(value)
        return dict(state=self.state, model=self.name, probability=probability,
                    contributions=contributions,
                    prior=self.prior, smoothed=row["lich_su_ty_le_1nt"])

    def evaluate(self, params):
        if self.state != "ready":
            return dict(state=self.state)
        threshold = int(params["threshold"]) / 100
        flagged = self.prob >= threshold
        actual = self.actual == 1
        masks = dict(tp=flagged & actual, fp=flagged & ~actual,
                     fn=~flagged & actual, tn=~flagged & ~actual)
        mask = masks[params.get("group", "fp")]
        indices = mask.nonzero()[0]
        if len(indices):
            indices = indices[abs(self.prob[indices] - self.actual[indices]).argsort()[::-1][:5]]
        return dict(state=self.state, cutoff=self.cutoff, count=len(actual), model=self.name,
                    counts={k: int(v.sum()) for k, v in masks.items()},
                    examples=[dict(id=self.ids[i], score=float(self.prob[i])) for i in indices])

