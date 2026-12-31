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
