"""Read the database. Filters use ? placeholders only."""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from src import config


class DatabaseError(Exception):
    pass


REBUILD = "Run: python -m src.build_db"


def connect(db_path):
    db_path = Path(db_path)
    if not db_path.is_file():
        raise DatabaseError(f"Database not found. {REBUILD}")
    con = None
    try:
        con = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)
        row = con.execute("SELECT value FROM meta WHERE key = 'schema_version'").fetchone()
        if not row or row[0] != config.SCHEMA_VERSION:
            raise DatabaseError(f"Database is from an old version. {REBUILD}")
        con.execute("SELECT 1 FROM order_facts LIMIT 1")
        con.execute("SELECT 1 FROM order_links LIMIT 1")
    except (sqlite3.Error, DatabaseError) as error:
        if con:
            con.close()
        if isinstance(error, DatabaseError):
            raise
        raise DatabaseError(f"Database is damaged or incomplete. {REBUILD}")
    return con


def named_queries():
    result = {}
    for filename in ["03_kpis.sql", "04_rankings.sql", "05_trends.sql", "06_reviews.sql"]:
        text = (config.SQL_DIR / filename).read_text(encoding="utf-8")
        for block in text.split("-- name:")[1:]:
            name, sql = block.split("\n", 1)
            result[name.strip()] = sql.strip().rstrip(";")
    return result


def build_where(filters):
    clauses, params = [], []
    start, end = filters.get("start"), filters.get("end")
    if start and end and str(start) > str(end):
        start, end = end, start
    if start:
        clauses.append("purchase_date >= ?")
        params.append(str(start))
    if end:
        clauses.append("purchase_date <= ?")
        params.append(str(end))
    for key, column in [("customer_states", "customer_state"), ("buckets", "delay_bucket")]:
        if filters.get(key):
            clauses.append(f"{column} IN ({','.join('?' * len(filters[key]))})")
            params += list(filters[key])
    # match ANY item in the order without duplicating the order
    for key, column in [("seller_states", "seller_state"), ("categories", "category")]:
        if filters.get(key):
            marks = ",".join("?" * len(filters[key]))
            clauses.append(f"order_id IN (SELECT order_id FROM order_links WHERE {column} IN ({marks}))")
            params += list(filters[key])
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def run_all(db_path, filters=None, min_orders=config.MIN_ORDERS):
    where, params = build_where(filters or {})
    with closing(connect(db_path)) as con:
        con.execute("CREATE TEMP TABLE f AS SELECT * FROM order_facts" + where, params)
        return {name: pd.read_sql_query(sql, con,
                                        params={"min_orders": int(min_orders)} if ":min_orders" in sql else None)
                for name, sql in named_queries().items()}


def filter_options(db_path):
    with closing(connect(db_path)) as con:
        def values(sql):
            return [row[0] for row in con.execute(sql)]
        first, last = con.execute("SELECT MIN(purchase_date), MAX(purchase_date) FROM order_facts").fetchone()
        return {
            "first": first, "last": last,
            "customer_states": values("SELECT DISTINCT customer_state FROM order_facts ORDER BY 1"),
            "seller_states": values("SELECT DISTINCT seller_state FROM order_links ORDER BY 1"),
            "categories": values("SELECT DISTINCT category FROM order_links ORDER BY 1"),
        }


def quality_report(db_path):
    with closing(connect(db_path)) as con:
        return pd.read_sql_query("SELECT section, name, value FROM quality", con)


def incomplete_months(db_path):
    """Decided from ALL data, never from filtered data."""
    with closing(connect(db_path)) as con:
        rows = con.execute("SELECT purchase_month, COUNT(*) FROM order_facts GROUP BY 1 ORDER BY 1").fetchall()
    if not rows:
        return set()
    return {m for m, n in rows if n < config.MONTH_MIN_ORDERS} | {rows[0][0], rows[-1][0]}


_STATUS_CLAUSES = {
    "all": "",
    "late": "f.is_late = 1",
    "on_time": "f.is_late = 0",
    "extreme": "f.extreme_flag = 1",
}

_SORT_CLAUSES = {
    "orders": {
        "delay_desc": "f.days_late DESC, f.actual_days DESC, f.order_id ASC",
        "delay_asc": "f.days_late ASC, f.actual_days ASC, f.order_id ASC",
        "value_desc": "COALESCE(f.price, 0) DESC, f.days_late DESC, f.order_id ASC",
        "tightest_promise": "f.promised_days ASC, f.days_late DESC, f.order_id ASC",
    },
    "routes": {
        "delay_desc": "late_pct DESC, avg_days_late DESC, orders DESC, seller_state ASC, customer_state ASC",
        "delay_asc": "late_pct ASC, avg_days_late ASC, orders DESC, seller_state ASC, customer_state ASC",
        "value_desc": "total_price DESC, late_orders DESC, orders DESC, seller_state ASC, customer_state ASC",
        "tightest_promise": "avg_promised ASC, late_pct DESC, orders DESC, seller_state ASC, customer_state ASC",
    },
    "regions": {
        "delay_desc": "late_pct DESC, avg_days_late DESC, orders DESC, state ASC",
        "delay_asc": "late_pct ASC, avg_days_late ASC, orders DESC, state ASC",
        "value_desc": "total_price DESC, late_orders DESC, orders DESC, state ASC",
        "tightest_promise": "avg_promised ASC, late_pct DESC, orders DESC, state ASC",
    },
    "sellers": {
        "delay_desc": "late_pct DESC, avg_days_late DESC, orders DESC, seller_id ASC, seller_state ASC",
        "delay_asc": "late_pct ASC, avg_days_late ASC, orders DESC, seller_id ASC, seller_state ASC",
        "value_desc": "total_price DESC, late_orders DESC, orders DESC, seller_id ASC, seller_state ASC",
        "tightest_promise": "avg_promised ASC, late_pct DESC, orders DESC, seller_id ASC, seller_state ASC",
    },
}


def _escape_like(text):
    return str(text).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def cockpit_data(
    db_path,
    filters=None,
    mode="orders",
    status_filter="all",
    search="",
    sort_by="delay_desc",
    node_focus="customer_state",
    selected_route=None,
    limit=50,
):
    """Fetch live Control Tower cockpit slices from TEMP TABLE f."""
    mode = mode if mode in _SORT_CLAUSES else "orders"
    status_key = status_filter if status_filter in _STATUS_CLAUSES else "all"
    status_clause = _STATUS_CLAUSES[status_key]
    status_where = f" WHERE {status_clause}" if status_clause else ""
    sort_key = sort_by if sort_by in _SORT_CLAUSES[mode] else "delay_desc"
    order_by = _SORT_CLAUSES[mode][sort_key]
    focus = node_focus if node_focus in {"customer_state", "seller_state"} else "customer_state"
    try:
        safe_limit = max(1, min(200, int(limit)))
    except (TypeError, ValueError):
        safe_limit = 50

    query_text = (search or "").strip()
    like_pat = f"%{_escape_like(query_text)}%" if query_text else None

    where, params = build_where(filters or {})
    with closing(connect(db_path)) as con:
        con.execute("CREATE TEMP TABLE f AS SELECT * FROM order_facts" + where, params)

        if mode == "orders":
            clauses = [status_clause] if status_clause else []
            ent_params = []
            if like_pat is not None:
                clauses.append(
                    "(f.order_id LIKE ? ESCAPE '\\' OR f.customer_state LIKE ? ESCAPE '\\' "
                    "OR f.main_seller_state LIKE ? ESCAPE '\\' OR f.main_category LIKE ? ESCAPE '\\')"
                )
                ent_params.extend([like_pat, like_pat, like_pat, like_pat])
            ent_where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
            ent_sql = f"""
                SELECT f.order_id, f.customer_state, f.main_seller_state, f.main_category,
                       f.purchase_date, f.days_late, f.is_late, f.delay_bucket, f.extreme_flag,
                       f.promised_days, f.actual_days, f.price, f.freight, f.review_score,
                       f.approval_days, f.handover_days, f.transit_days
                FROM f
                {ent_where}
                ORDER BY {order_by}
                LIMIT ?
            """
            entities = pd.read_sql_query(ent_sql, con, params=[*ent_params, safe_limit])

        elif mode == "routes":
            ent_params = []
            search_where = ""
            if like_pat is not None:
                search_where = (
                    " WHERE (seller_state LIKE ? ESCAPE '\\' OR customer_state LIKE ? ESCAPE '\\' "
                    "OR (seller_state || ' -> ' || customer_state) LIKE ? ESCAPE '\\' "
                    "OR (seller_state || ' → ' || customer_state) LIKE ? ESCAPE '\\')"
                )
                ent_params.extend([like_pat, like_pat, like_pat, like_pat])
            ent_sql = f"""
                SELECT seller_state, customer_state,
                       COUNT(*) AS orders,
                       COALESCE(SUM(is_late), 0) AS late_orders,
                       100.0 * AVG(is_late) AS late_pct,
                       AVG(days_late) AS avg_days_late,
                       AVG(promised_days) AS avg_promised,
                       AVG(actual_days) AS avg_actual,
                       AVG(approval_days) AS avg_approval,
                       AVG(handover_days) AS avg_handover,
                       AVG(transit_days) AS avg_transit,
                       COALESCE(SUM(price), 0.0) AS total_price
                FROM (
                    SELECT DISTINCT
                           COALESCE(l.seller_state, f.main_seller_state) AS seller_state,
                           f.customer_state,
                           f.order_id,
                           f.is_late,
                           f.days_late,
                           f.promised_days,
                           f.actual_days,
                           f.approval_days,
                           f.handover_days,
                           f.transit_days,
                           f.price
                    FROM f
                    LEFT JOIN order_links l USING (order_id)
                    {status_where}
                )
                {search_where}
                GROUP BY seller_state, customer_state
                ORDER BY {order_by}
                LIMIT ?
            """
            entities = pd.read_sql_query(ent_sql, con, params=[*ent_params, safe_limit])

        elif mode == "regions":
            ent_params = []
            search_clause = ""
            if like_pat is not None:
                matched_codes = [
                    code for code, name in config.STATE_NAMES.items()
                    if query_text.lower() in name.lower()
                ]
                if matched_codes:
                    marks = ",".join("?" * len(matched_codes))
                    search_clause = f"(state LIKE ? ESCAPE '\\' OR state IN ({marks}))"
                    ent_params.extend([like_pat, *matched_codes])
                else:
                    search_clause = "state LIKE ? ESCAPE '\\'"
                    ent_params.append(like_pat)

            if focus == "seller_state":
                search_where = f" WHERE {search_clause}" if search_clause else ""
                ent_sql = f"""
                    SELECT state,
                           COUNT(*) AS orders,
                           COALESCE(SUM(is_late), 0) AS late_orders,
                           100.0 * AVG(is_late) AS late_pct,
                           AVG(days_late) AS avg_days_late,
                           AVG(promised_days) AS avg_promised,
                           AVG(actual_days) AS avg_actual,
                           AVG(approval_days) AS avg_approval,
                           AVG(handover_days) AS avg_handover,
                           AVG(transit_days) AS avg_transit,
                           COALESCE(SUM(price), 0.0) AS total_price
                    FROM (
                        SELECT DISTINCT
                               COALESCE(l.seller_state, f.main_seller_state) AS state,
                               f.order_id,
                               f.is_late,
                               f.days_late,
                               f.promised_days,
                               f.actual_days,
                               f.approval_days,
                               f.handover_days,
                               f.transit_days,
                               f.price
                        FROM f
                        LEFT JOIN order_links l USING (order_id)
                        {status_where}
                    )
                    {search_where}
                    GROUP BY state
                    ORDER BY {order_by}
                    LIMIT ?
                """
            else:
                clauses = [status_clause] if status_clause else []
                if search_clause:
                    clauses.append(search_clause.replace("state ", "f.customer_state "))
                combined_where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
                ent_sql = f"""
                    SELECT f.customer_state AS state,
                           COUNT(*) AS orders,
                           COALESCE(SUM(f.is_late), 0) AS late_orders,
                           100.0 * AVG(f.is_late) AS late_pct,
                           AVG(f.days_late) AS avg_days_late,
                           AVG(f.promised_days) AS avg_promised,
                           AVG(f.actual_days) AS avg_actual,
                           AVG(f.approval_days) AS avg_approval,
                           AVG(f.handover_days) AS avg_handover,
                           AVG(f.transit_days) AS avg_transit,
                           COALESCE(SUM(f.price), 0.0) AS total_price
                    FROM f
                    {combined_where}
                    GROUP BY f.customer_state
                    ORDER BY {order_by}
                    LIMIT ?
                """
            entities = pd.read_sql_query(ent_sql, con, params=[*ent_params, safe_limit])

        else:  # mode == "sellers"
            ent_params = []
            search_where = ""
            if like_pat is not None:
                search_where = " WHERE (seller_id LIKE ? ESCAPE '\\' OR seller_state LIKE ? ESCAPE '\\')"
                ent_params.extend([like_pat, like_pat])
            ent_sql = f"""
                SELECT seller_id,
                       seller_state,
                       COUNT(*) AS orders,
                       COALESCE(SUM(is_late), 0) AS late_orders,
                       100.0 * AVG(is_late) AS late_pct,
                       AVG(days_late) AS avg_days_late,
                       AVG(promised_days) AS avg_promised,
                       AVG(actual_days) AS avg_actual,
                       AVG(approval_days) AS avg_approval,
                       AVG(handover_days) AS avg_handover,
                       AVG(transit_days) AS avg_transit,
                       COALESCE(SUM(price), 0.0) AS total_price
                FROM (
                    SELECT DISTINCT
                           COALESCE(l.seller_id, 'Unknown') AS seller_id,
                           COALESCE(l.seller_state, f.main_seller_state) AS seller_state,
                           f.order_id,
                           f.is_late,
                           f.days_late,
                           f.promised_days,
                           f.actual_days,
                           f.approval_days,
                           f.handover_days,
                           f.transit_days,
                           f.price
                    FROM f
                    LEFT JOIN order_links l USING (order_id)
                    {status_where}
                )
                {search_where}
                GROUP BY seller_id, seller_state
                ORDER BY {order_by}
                LIMIT ?
            """
            entities = pd.read_sql_query(ent_sql, con, params=[*ent_params, safe_limit])

        map_customer_states = pd.read_sql_query(
            f"""
            SELECT f.customer_state,
                   COUNT(*) AS orders,
                   COALESCE(SUM(f.is_late), 0) AS late_orders,
                   100.0 * AVG(f.is_late) AS late_pct,
                   AVG(f.days_late) AS avg_days_late,
                   COALESCE(SUM(f.price), 0.0) AS total_price
            FROM f
            {status_where}
            GROUP BY f.customer_state
            ORDER BY late_pct DESC, orders DESC, f.customer_state ASC
            """,
            con,
        )

        map_seller_states = pd.read_sql_query(
            f"""
            SELECT seller_state,
                   COUNT(*) AS orders,
                   COALESCE(SUM(is_late), 0) AS late_orders,
                   100.0 * AVG(is_late) AS late_pct,
                   AVG(days_late) AS avg_days_late,
                   COALESCE(SUM(price), 0.0) AS total_price
            FROM (
                SELECT DISTINCT
                       COALESCE(l.seller_state, f.main_seller_state) AS seller_state,
                       f.order_id,
                       f.is_late,
                       f.days_late,
                       f.price
                FROM f
                LEFT JOIN order_links l USING (order_id)
                {status_where}
            )
            GROUP BY seller_state
            ORDER BY late_pct DESC, orders DESC, seller_state ASC
            """,
            con,
        )

        routes_subquery = f"""
            SELECT DISTINCT
                   COALESCE(l.seller_state, f.main_seller_state) AS seller_state,
                   f.customer_state,
                   f.order_id,
                   f.is_late,
                   f.days_late,
                   f.price
            FROM f
            LEFT JOIN order_links l USING (order_id)
            {status_where}
        """
        map_routes = pd.read_sql_query(
            f"""
            SELECT seller_state, customer_state,
                   COUNT(*) AS orders,
                   COALESCE(SUM(is_late), 0) AS late_orders,
                   100.0 * AVG(is_late) AS late_pct,
                   AVG(days_late) AS avg_days_late,
                   COALESCE(SUM(price), 0.0) AS total_price
            FROM ({routes_subquery})
            GROUP BY seller_state, customer_state
            ORDER BY orders DESC, late_orders DESC, seller_state ASC, customer_state ASC
            LIMIT 40
            """,
            con,
        )

        if (
            selected_route is not None
            and isinstance(selected_route, (tuple, list))
            and len(selected_route) == 2
        ):
            sel_s, sel_c = selected_route[0], selected_route[1]
            if sel_s and sel_c and sel_s != "Unknown" and sel_c != "Unknown":
                already = (
                    not map_routes.empty
                    and ((map_routes["seller_state"] == sel_s) & (map_routes["customer_state"] == sel_c)).any()
                )
                if not already:
                    extra = pd.read_sql_query(
                        f"""
                        SELECT seller_state, customer_state,
                               COUNT(*) AS orders,
                               COALESCE(SUM(is_late), 0) AS late_orders,
                               100.0 * AVG(is_late) AS late_pct,
                               AVG(days_late) AS avg_days_late,
                               COALESCE(SUM(price), 0.0) AS total_price
                        FROM ({routes_subquery})
                        WHERE seller_state = ? AND customer_state = ?
                        GROUP BY seller_state, customer_state
                        """,
                        con,
                        params=[str(sel_s), str(sel_c)],
                    )
                    if not extra.empty:
                        map_routes = pd.concat([map_routes, extra], ignore_index=True)

        category_breakdown = pd.read_sql_query(
            """
            SELECT category,
                   COUNT(*) AS orders,
                   COALESCE(SUM(is_late), 0) AS late_orders,
                   100.0 * AVG(is_late) AS late_pct
            FROM (
                SELECT DISTINCT
                       COALESCE(l.category, f.main_category) AS category,
                       f.order_id,
                       f.is_late
                FROM f
                LEFT JOIN order_links l USING (order_id)
            )
            GROUP BY category
            ORDER BY late_orders DESC, orders DESC, category
            """,
            con,
        )

    return {
        "entities": entities,
        "map_customer_states": map_customer_states,
        "map_seller_states": map_seller_states,
        "map_routes": map_routes,
        "category_breakdown": category_breakdown,
    }
