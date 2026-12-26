"""Read-only searches, market benchmarks and planning context."""
from datetime import date


def rows(db, sql, args=()):
    result = db.execute(sql, args)
    keys = [c[0] for c in result.description]
    return [dict(zip(keys, row)) for row in result.fetchall()]


def prepare(db):
    # The pipeline breaks score ties by original row order and saves a common
    # top-k flag count. Verify the reconstructed rankings before displaying them.
    db.execute("""
        CREATE TABLE ranks AS
        WITH ordered AS (SELECT *, row_number() OVER () seq FROM anomaly_scores)
        SELECT ma_tbmt, n_methods_flagged,
               row_number() OVER (ORDER BY score_rule DESC, seq) rule_rank,
               row_number() OVER (ORDER BY score_iforest DESC, seq) forest_rank,
               row_number() OVER (ORDER BY score_lof DESC, seq) lof_rank
        FROM ordered
    """)
    db.execute("""
        CREATE TABLE cutoff AS
        WITH totals AS (SELECT count(*) n, sum(n_methods_flagged)//3 k FROM ranks)
        SELECT n, k FROM totals WHERE NOT EXISTS (
            SELECT 1 FROM ranks WHERE n_methods_flagged !=
                (rule_rank<=k)::INT + (forest_rank<=k)::INT + (lof_rank<=k)::INT
        )
    """)
    db.execute("""
        CREATE TABLE bids AS
        SELECT ma_tbmt id, ten_goi_thau title, nam y, thang m, linh_vuc sector,
               hinh_thuc_nhom method, gia_trung_thau price, gia_goi_thau budget,
               so_nha_thau_tham_du bidders, tiet_kiem_pct saving, n_methods_flagged flags,
               tinh_thanh province, ben_moi_thau buyer, ma_ben_moi_thau buyer_id,
               nha_thau_trung_thau winner, hinh_thuc_raw kind, ngay_dang_tai posted,
               greatest(ngay_dang_tai, coalesce(thoi_diem_mo_thau, thoi_diem_dong_mo_thau)) opened,
               score_rule, score_iforest, score_lof
        FROM packages LEFT JOIN anomaly_scores USING (ma_tbmt)
    """)
    db.execute("""
        CREATE TABLE buyers AS
        SELECT buyer_id, arg_max(buyer,posted) buyer, count(*) n
        FROM bids WHERE method='Cạnh tranh' AND buyer_id IS NOT NULL
        GROUP BY buyer_id
    """)


def conditions(p):
    parts, args = ["true"], []
    for key in ("y", "sector", "method", "province", "buyer_id", "winner", "kind"):
        if p.get(key):
            parts.append(key + " = ?")
            args.append(p[key])
    for key, expr in (("low", "budget >= ?"), ("high", "budget <= ?"),
                      ("flags", "flags >= ?"), ("maxSaving", "saving <= ? / 100.0")):
        if p.get(key):
            parts.append(expr)
            args.append(float(p[key]))
    if p.get("bids"):
        parts.append({"one": "bidders=1", "many": "bidders>=2", "unknown": "(bidders IS NULL OR bidders<1)",
                      "positive": "bidders>=1"}[p["bids"]])
    if p.get("q"):
        field = {"title": "title", "buyer": "buyer", "winner": "winner"}[p.get("field", "title")]
        parts.append(f"(contains(lower(id),lower(?)) OR contains(strip_accents(lower({field})), strip_accents(lower(?))))")
        args.extend([p["q"]] * 2)
    return " FROM bids WHERE " + " AND ".join(parts), args


def search(db, p):
    source, args = conditions(p)
    order = {"priority": "flags DESC, score_rule DESC, price DESC", "latest": "posted DESC",
             "largest": "price DESC", "rule": "score_rule DESC", "forest": "score_iforest DESC",
             "lof": "score_lof DESC", "saving": "saving ASC"}[p.get("sort", "priority")]
    page = max(0, int(p.get("page", 0)))
    total = rows(db, """SELECT count(*) n, sum(price) awarded, count(price) awarded_count,
                 countif(flags>=2) consensus, count(flags) scored,
                 countif(bidders=1 AND method='Cạnh tranh') singles,
                 countif(saving<=0.01) near_budget,
                 (SELECT count(*) FROM bids) "all"
                 """ + source, args)[0]
    items = rows(db, """SELECT id,title,sector,province,buyer,winner,budget,price,method,
                 bidders,saving,flags,score_rule,score_iforest,score_lof
                 """ + source + f" ORDER BY {order}, id LIMIT 15 OFFSET ?", args + [page*15])
    return dict(total=total, items=items)


def market(db, p):
    source, args = conditions(p)
    stats = rows(db, """
        SELECT m, sector, grouping_id(m,sector) g, count(*) n,
               countif(method='Cạnh tranh') competitive,
               countif(method='Cạnh tranh' AND saving IS NOT NULL AND bidders=1) single_count,
               countif(method='Cạnh tranh' AND saving IS NOT NULL AND bidders>=1) known,
               median(saving) FILTER (WHERE method='Cạnh tranh') * 100 savings,
               median(saving) FILTER (WHERE method='Cạnh tranh' AND bidders=1) * 100 one_bid,
               median(saving) FILTER (WHERE method='Cạnh tranh' AND bidders>=2) * 100 multi
    """ + source + " GROUP BY GROUPING SETS ((),(m),(sector)) ORDER BY m,n DESC", args)
    key = {"province":"province", "sector":"sector", "buyer":"buyer_id"}[p.get("group","province")]
    label = "arg_max(buyer,posted)" if key == "buyer_id" else key
    order = {"volume":"n", "single":"single_rate", "value":"awarded", "savings":"savings"}[p.get("rank","volume")]
    groups = rows(db, f"""
        SELECT {key} category, {label} display_name, count(*) n, sum(price) awarded,
               countif(method='Cạnh tranh' AND bidders>=1 AND saving IS NOT NULL) eligible,
               countif(method='Cạnh tranh' AND bidders=1 AND saving IS NOT NULL)/nullif(eligible,0) single_rate,
               median(saving) FILTER (WHERE method='Cạnh tranh') savings
        """ + source + f""" AND {key} IS NOT NULL GROUP BY {key}
        HAVING eligible >= ? ORDER BY {order} DESC, n DESC, category LIMIT 20""", args+[int(p.get("minimum",0))])
    return dict(total=next(r for r in stats if r["g"] == 3),
                months=[r for r in stats if r["g"] == 1],
                sectors=[r for r in stats if r["g"] == 2], groups=groups)


def detail(db, package_id):
    result = rows(db, """
        SELECT b.*, hinh_thuc_lua_chon_nha_thau selection, ngay_dang_kqlcnt::DATE published,
               plan_type funding, phuong_thuc procedure, qua_mang online, tong_muc_dau_tu_kh plan
        FROM bids b JOIN packages p ON b.id=p.ma_tbmt WHERE b.id=?
    """, [package_id])
    if not result:
        return None
    r = result[0]
    ranks = rows(db, """SELECT n,k,rule_rank,forest_rank,lof_rank FROM ranks CROSS JOIN cutoff
                        WHERE ma_tbmt=?""", [package_id])
    r["ranks"] = ranks[0] if ranks else None
    r["peers"] = rows(db, """
        SELECT count(*) n, median(saving) typical,
               countif(bidders=1)/nullif(countif(bidders>=1),0) single_rate
        FROM bids WHERE sector=? AND method=? AND y=? AND budget BETWEEN ?/2 AND ?*2
          AND saving IS NOT NULL AND id<>?
    """, [r["sector"], r["method"], r["y"], r["budget"], r["budget"], package_id])[0]
    r["relationship"] = rows(db, """
        SELECT count(*) awards, countif(winner=?) wins, sum(price) FILTER(WHERE winner=?) amount
        FROM bids WHERE buyer_id=? AND winner IS NOT NULL AND price IS NOT NULL
    """, [r["winner"], r["winner"], r["buyer_id"]])[0]
    return r


def planning(db, route, p):
    if route == "/options":
        return [r[0] for r in db.execute("SELECT DISTINCT province FROM bids WHERE province IS NOT NULL ORDER BY 1").fetchall()]
    if route == "/buyers":
        return rows(db, """
            SELECT * FROM buyers
            WHERE contains(strip_accents(lower(buyer)),strip_accents(lower(?))) OR buyer_id=?
            ORDER BY n DESC LIMIT 10
        """, [p["q"],p["q"]])
    if route == "/history":
        start = date(2026, int(p["month"]), 1)
        return rows(db, """
            SELECT count(*) FILTER (WHERE bidders>=1 AND opened<?) history,
                   count(*) FILTER (WHERE bidders=1 AND opened<?) singles,
                   count(*) FILTER (WHERE posted>?::DATE - INTERVAL 30 DAY) recent
            FROM bids WHERE buyer_id=? AND method='Cạnh tranh' AND budget>0 AND posted<?
        """,[start,start,start,p["buyer_id"],start])[0]
    if route == "/peers":
        budget = float(p["budget"])
        source = """ FROM bids WHERE method='Cạnh tranh' AND sector=? AND province=?
                    AND budget BETWEEN ? AND ? AND bidders>=1 AND kind=? """
        args = [p["sector"],p["province"],budget/2,budget*2,p["kind"]]
        summary = rows(db, "SELECT count(*) n, countif(bidders=1) singles, median(saving) savings"+source,args)[0]
        summary["items"] = rows(db, "SELECT id,title,bidders,budget,saving"+source+
                                " ORDER BY abs(budget-?),id LIMIT 5",args+[budget])
        return summary
    raise ValueError(route)

