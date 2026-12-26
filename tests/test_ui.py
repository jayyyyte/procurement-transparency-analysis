"""Check the presentation SQL without requiring the full procurement dataset."""
import duckdb
import pytest

from src.ui import __main__ as ui


@pytest.fixture
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(ui, "TABLES", tmp_path)
    with duckdb.connect() as con:
        con.execute("""
            CREATE TABLE packages AS
            SELECT *, 2026 nam, 'Goods' linh_vuc, 'Hanoi' tinh_thanh,
                   100 gia_goi_thau, 100 * (1 - tiet_kiem_pct) gia_trung_thau,
                   1 - tiet_kiem_pct ty_le_trung_thau, false is_synthetic
            FROM (VALUES
                ('IB2600040558', 'Cạnh tranh', 1, 0.05),
                ('b', 'Cạnh tranh', 2, 0.10),
                ('c', 'Cạnh tranh', 0, 0.01),
                ('d', 'Cạnh tranh', NULL, 0.02),
                ('e', 'Cạnh tranh', 1, NULL),
                ('f', 'Other', 1, 0.02)
            ) t(ma_tbmt, hinh_thuc_nhom, so_nha_thau_tham_du, tiet_kiem_pct);
            CREATE VIEW anomaly_scores AS SELECT 'IB2600040558' ma_tbmt, 0 n_methods_flagged;
        """)
        yield con


def test_demo_cohorts(db):
    assert ui.study(db, "1")["data"] == [{"packages": 6, "unique_ids": 6}]
    rates = ui.study(db, "2")["data"][0]
    assert (rates["pct_all"], rates["pct_known_positive"]) == (25, 50)
    assert [row["median_pct"] for row in ui.study(db, "3")["data"]] == [5, 10]
    assert ui.study(db, "5")["data"][0]["flags_out_of_three"] == 0


def test_saved_experiments(db):
    assert ui.study(db, "4")["data"] == []
    (ui.TABLES / "single_bidder_comparison.csv").write_text(
        "model,cv_ROC_AUC_mean,test_ROC_AUC,test_F1\nA,0.6,0.9,0.7\nB,0.7,0.8,0.6\n",
        encoding="utf-8",
    )
    assert ui.study(db, "4")["data"][0]["method"] == "B"
    assert ui.study(db, "extensions")["clusters"] == []
    with pytest.raises(ValueError):
        ui.study(db, "6")


def test_scenario_and_threshold():
    import numpy as np
    from src.ui.planner import Planner, inputs

    scenario = dict(history=10, singles=8, recent=3, month=6, sector="Goods",
                    province="Hanoi", kind="DTRR", funding="TX", procedure="1_MTHS",
                    online=1, budget=100, plan=200)
    features = inputs(scenario, 10)
    assert features["lich_su_ty_le_1nt"] == .65
    assert features["ty_trong_gia_kh"] == .5
    assert features["log_so_goi_30_ngay"] == pytest.approx(np.log(4))
    with pytest.raises(ValueError):
        inputs(dict(scenario, singles=11), 10)
    with pytest.raises(ValueError):
        inputs(dict(scenario, plan=99), 10)
    model = Planner()
    model.state, model.name, model.cutoff = "ready", "test", "2026-04-02"
    model.actual = np.array([0, 1, 1, 0])
    model.ids = np.array(["a", "b", "c", "d"])
    model.prob = np.array([.4, .48, .5, .8])
    result = model.evaluate({"threshold": 50})
    assert result["counts"] == dict(tp=1, fp=1, tn=1, fn=1)
    assert result["examples"][0]["id"] == "d"
    assert model.evaluate({"threshold": 90})["counts"]["fn"] == 2


def test_market_and_review_share_filters(db):
    from src.ui.explore import market, search, planning
    db.execute("""
        CREATE TABLE bids AS SELECT ma_tbmt id, ma_tbmt title, nam y, '2026-05' m,
          linh_vuc sector, tinh_thanh province, 'Bệnh viện' buyer, 'ID' buyer_id, 'ABC' winner,
          hinh_thuc_nhom method, gia_goi_thau budget, gia_trung_thau price,
          so_nha_thau_tham_du bidders, tiet_kiem_pct saving, 2 flags,
          0.9 score_rule, 0.4 score_iforest, 1.2 score_lof, 'DTRR' kind,
          DATE '2026-05-10' posted, DATE '2026-06-01' opened FROM packages
    """)
    p = {"province": "Hanoi", "sector": "Goods"}
    m = market(db, p)
    assert m["groups"][0]["single_rate"] == .5
    assert m["total"]["n"] == search(db, p)["total"]["n"] == 6
    filters = dict(p, flags="2", method="Cạnh tranh", bids="one", field="buyer", q="benh vien")
    assert search(db, filters)["total"]["n"] == 2
    assert search(db, dict(filters, flags="3"))["total"]["n"] == 0
    assert search(db, dict(filters, flags="3"))["total"]["all"] == 6
    assert search(db, dict(filters, q="' OR 1=1 --"))["items"] == []
    assert planning(db, "/history", dict(buyer_id="ID", month=6))["history"] == 0
    assert planning(db, "/history", dict(buyer_id="ID", month=7))["history"] == 3
    assert planning(db, "/peers", dict(p, kind="DTRR", budget=100))["n"] == 3

