"""Local read-only dashboard for processed procurement data."""
import argparse
import json
import os
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import duckdb
from threading import Thread
from .explore import prepare, planning, detail, market, search, rows
from .planner import Planner

planner = Planner()

UI = Path(__file__).resolve().parent
ROOT = UI.parents[1]
TABLES = ROOT / "reports/tables"
DATA = ROOT / "data/processed"


def load():
    db_path = Path(os.environ["UI_DUCKDB_PATH"]) if os.environ.get("UI_DUCKDB_PATH") else DATA / "dashboard.duckdb"
    if db_path.exists():
        db = duckdb.connect(str(db_path), read_only=True)
        mem = os.environ.get("DUCKDB_MEMORY_LIMIT", "220MB")
        threads = int(os.environ.get("DUCKDB_THREADS", "2"))
        tmp_dir = Path(tempfile.gettempdir()) / "duckdb_tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        db.execute(f"SET memory_limit='{mem}'")
        db.execute(f"SET threads={threads}")
        db.execute(f"SET temp_directory='{tmp_dir.as_posix()}'")
        return db
    db = duckdb.connect()
    db.read_parquet(str(DATA / "packages.parquet")).create_view("packages")
    scores = DATA / "anomaly_scores.parquet"
    if scores.exists():
        db.read_parquet(str(scores)).create_view("anomaly_scores")
    else:
        db.execute("""CREATE VIEW anomaly_scores AS SELECT NULL::VARCHAR ma_tbmt,
                   NULL::INT n_methods_flagged, NULL::DOUBLE score_rule,
                   NULL::DOUBLE score_iforest, NULL::DOUBLE score_lof WHERE false""")
    prepare(db)
    return db


def study(db, step):
    """Only execute the five repository queries. Never accept SQL from HTTP."""
    def table(name):
        path = TABLES / (name + ".csv")
        return rows(db, "FROM read_csv_auto(?)", [str(path)]) if path.exists() else []

    def report(name):
        path = TABLES / (name + ".json")
        return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else None

    if step == "extensions":
        return dict(clusters=table("kmeans_clusters"), silhouette=table("kmeans_silhouette"),
                    network=table("network_communities")[:10])
    if step not in ("1", "2", "3", "4", "5"):
        raise ValueError("Unknown study step")
    script = (ROOT / "scripts/demo.sql").read_text(encoding="utf-8-sig")
    sql = db.extract_statements(script)[int(step) - 1].query.strip()
    result = dict(sql=sql)
    if step == "4":
        result.update(metrics=report("single_bidder_metrics"), ablation=table("single_bidder_ablation"),
                      importance=table("single_bidder_importance"), deciles=table("single_bidder_deciles"))
        path = TABLES / "single_bidder_comparison.csv"
        if not path.exists():
            return dict(result, data=[])
        sql = sql.replace("'reports/tables/single_bidder_comparison.csv'", "?")
        return dict(result, data=rows(db, sql, [str(path)]))
    result["data"] = rows(db, sql)
    if step == "1":
        result.update(missing=table("data_quality_missing"), quality=rows(db, """
            SELECT count(gia_trung_thau) awarded, countif(ty_le_trung_thau NOT BETWEEN 0.3 AND 1.2) extreme,
                   countif(is_synthetic) synthetic FROM packages
        """)[0])
    elif step == "2":
        result["methods"] = rows(db, """
            SELECT hinh_thuc_nhom method, count(*) n, sum(gia_goi_thau) budget,
                   median(tiet_kiem_pct)*100 savings FROM packages GROUP BY 1 ORDER BY 2 DESC
        """)
        result["places"] = rows(db, """
            SELECT tinh_thanh place, count(*) n FROM packages WHERE tinh_thanh IS NOT NULL
            GROUP BY 1 ORDER BY 2 DESC LIMIT 5
        """)
    elif step == "3":
        result["groups"] = rows(db, """
            SELECT coalesce(nam::VARCHAR, linh_vuc) category,
                100*median(tiet_kiem_pct) FILTER (WHERE so_nha_thau_tham_du=1) one_bid,
                100*median(tiet_kiem_pct) FILTER (WHERE so_nha_thau_tham_du>=2) multi
            FROM packages WHERE hinh_thuc_nhom='Cạnh tranh' AND tiet_kiem_pct IS NOT NULL
                AND so_nha_thau_tham_du>=1
            GROUP BY GROUPING SETS ((nam),(linh_vuc)) ORDER BY 1
        """)
    elif step == "5":
        result.update(summary=report("anomaly_summary"), cases=table("anomaly_top")[:20])
    return result


def query(db, route, params):
    if route == "/study":
        return study(db, params["step"])
    if route == "/detail":
        return detail(db, params["id"])
    if route == "/list":
        return search(db, params)
    if route == "/stats":
        return market(db, params)
    if route == "/predict":
        return planner.predict(params)
    if route == "/evaluate":
        return planner.evaluate(params)
    return planning(db, route, params)


class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        url = urlsplit(self.path)
        if url.path in ("/", "/health"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
        else:
            self.send_error(404)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/health":
            body = b'{"status":"ok"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        files = {"/work.js": ("work.js", "text/javascript"), "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                 "/study.js": ("study.js", "text/javascript"), "/style.css": ("style.css", "text/css")}
        if url.path in files:
            name, mime = files[url.path]
            body = (UI / name).read_bytes()
        elif url.path in ("/stats", "/list", "/detail", "/study", "/options", "/predict", "/evaluate", "/buyers", "/history", "/peers"):
            mime = "application/json"
            try:
                with self.server.db.cursor() as db:
                    data = query(db, url.path, {k: v[0] for k, v in parse_qs(url.query).items()})
                body = json.dumps(data, default=str, allow_nan=False).encode()
            except (ValueError, KeyError, duckdb.Error) as error:
                self.log_error("%s", error)
                return self.send_error(400)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8050")))
    args = parser.parse_args()
    # Load everything before binding: an open port tells the host we can answer.
    db = load()
    model_path = Path(os.environ["UI_PLANNER_PATH"]) if os.environ.get("UI_PLANNER_PATH") else DATA / "planner_model.joblib"
    if model_path.exists():
        planner.load_artifact(model_path)
    else:
        Thread(target=planner.train, args=(DATA / "packages.parquet",), daemon=True).start()
    with ThreadingHTTPServer((args.host, args.port), Handler) as server:
        server.db = db
        print(f"http://{args.host}:{args.port}", flush=True)
        server.serve_forever()
