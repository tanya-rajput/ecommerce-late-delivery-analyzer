"""Worst-case, edge-case, and best-case tests for v2 analytics and Control Tower UI."""
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app.components import charts
from src import config, metrics, queries
from src.build_db import build
from tests.fixtures import make_tables, write_csvs

APP = str(config.ROOT / "app" / "streamlit_app.py")
PAGES = ["overview", "where_it_fails", "time_trends", "customer_impact", "data_quality", "ai_report"]


def _build_custom(tmp_path, name, tables):
    raw = write_csvs(tmp_path / f"raw_{name}", tables)
    path = tmp_path / f"{name}.db"
    build(raw, path)
    return path


def _run_all_pages(monkeypatch, path):
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    for page in PAGES:
        st.cache_data.clear()
        at = AppTest.from_file(APP, default_timeout=60)
        at.session_state["f_min"] = 1
        at.switch_page(f"views/{page}.py").run()
        assert not at.exception, f"{page} raised {at.exception}"
        assert not at.error, f"{page} errored {[e.value for e in at.error]}"


def test_buffer_math_and_negative_window(tmp_path):
    tables = make_tables()
    # O1: purchased 01-01, promised 01-10 (9d), delivered 01-10 (9d) -> 0d late
    # O2: purchased 01-02, promised 01-10 (8d), delivered 01-11 (9d) -> 1d late
    # Make O4 have promised date BEFORE purchase date -> negative buffer "<0"
    tables["orders"].loc[tables["orders"]["order_id"] == "O4", "order_estimated_delivery_date"] = "2024-01-01 00:00:00"
    path = _build_custom(tmp_path, "neg_buf", tables)
    res = queries.run_all(path, min_orders=1)
    bb = set(res["buffer_buckets"]["buffer_bucket"])
    assert "<0" in bb and "0-10" in bb
    # Check exact identity actual_days - promised_days == days_late in SQLite
    import sqlite3
    with sqlite3.connect(path) as con:
        bad = con.execute(
            "SELECT COUNT(*) FROM order_facts WHERE actual_days - promised_days != days_late"
        ).fetchone()[0]
    assert bad == 0


def test_same_day_midnight_boundary_is_on_time(tmp_path):
    tables = make_tables()
    tables["orders"] = tables["orders"].iloc[[0]].copy()
    tables["orders"].loc[:, "order_purchase_timestamp"] = "2024-01-01 08:00:00"
    tables["orders"].loc[:, "order_estimated_delivery_date"] = "2024-01-10 00:00:00"
    tables["orders"].loc[:, "order_delivered_customer_date"] = "2024-01-10 23:59:59"
    path = _build_custom(tmp_path, "sameday", tables)
    k = metrics.kpis(queries.run_all(path, min_orders=1))
    assert k["orders"] == 1 and k["on_time_pct"] == 100 and k["late_orders"] == 0


def test_repeat_customers_and_null_id(tmp_path):
    tables = make_tables()
    # U1 buys O1 (on-time) and O4 (on-time) -> 1 repeat customer under On time
    # U2 buys O2 (late) and O7 (late) -> 1 repeat customer under Late
    # O8 has NULL customer_unique_id -> ignored safely in repeat_customers
    tables["customers"].loc[tables["customers"]["customer_id"] == "C4", "customer_unique_id"] = "U1"
    tables["customers"].loc[tables["customers"]["customer_id"] == "C7", "customer_unique_id"] = "U2"
    tables["customers"].loc[tables["customers"]["customer_id"] == "C8", "customer_unique_id"] = None
    path = _build_custom(tmp_path, "repeat", tables)
    rep = queries.run_all(path, min_orders=1)["repeat_customers"].set_index("first_result")
    assert rep.loc["On time", "customers"] == 1 and rep.loc["On time", "repeat_pct"] == 100
    assert rep.loc["Late", "customers"] == 1 and rep.loc["Late", "repeat_pct"] == 100


def test_routes_include_late_orders(db):
    routes = queries.run_all(db, min_orders=1)["routes"]
    assert "late_orders" in routes.columns
    assert routes["late_orders"].sum() >= 1


def test_review_dist_counts(db):
    dist = queries.run_all(db, min_orders=1)["review_dist"]
    assert not dist.empty
    assert dist["orders"].sum() == 4  # O1(5), O2(latest=4), O7(1), O8(2)


def test_helpers_on_empty_and_extreme_inputs():
    assert metrics.stage_bottleneck({}) is None
    assert metrics.stage_bottleneck({"stages": pd.DataFrame()}) is None
    assert metrics.quality_funnel(pd.DataFrame()).empty
    assert metrics.quality_funnel(None).empty

    empty_res = {
        "kpis": pd.DataFrame([{
            "orders": 0, "on_time_pct": None, "late_pct": None,
            "late_orders": 0, "avg_delay": None, "late_value": None, "late_freight": None,
        }]),
        "late_days": pd.DataFrame({"days_late": []}),
        "seller_states": pd.DataFrame(),
        "customer_states": pd.DataFrame(),
        "stages": pd.DataFrame(),
    }
    md = metrics.executive_report_md(empty_res)
    assert "No orders match" in md


def test_executive_report_best_case(db):
    res = queries.run_all(db, min_orders=1)
    md = metrics.executive_report_md(
        res,
        incomplete=queries.incomplete_months(db),
        summary_text="- Bullet one",
        summary_note="Rule-based note",
    )
    assert "Snapshot KPIs" in md and "Recommended Actions" in md and "Bullet one" in md


def test_brazil_map_fallbacks(tmp_path, monkeypatch):
    # Empty frame -> False
    assert charts.brazil_map(pd.DataFrame(), "customer_state", "Empty") is False
    # Unknown state only -> False
    unk = pd.DataFrame([{"customer_state": "Unknown", "orders": 5, "late_orders": 1, "late_pct": 20.0}])
    assert charts.brazil_map(unk, "customer_state", "Unknown") is False
    # Missing GeoJSON file -> False
    monkeypatch.setattr(config, "GEOJSON_PATH", tmp_path / "missing.geojson")
    sp = pd.DataFrame([{"customer_state": "SP", "orders": 5, "late_orders": 1, "late_pct": 20.0}])
    assert charts.brazil_map(sp, "customer_state", "Missing") is False


def test_worst_case_single_late_extreme_no_items_no_reviews(tmp_path, monkeypatch):
    tables = make_tables()
    tables["orders"] = tables["orders"].iloc[[0]].copy()
    tables["orders"].loc[:, "order_purchase_timestamp"] = "2024-01-10 00:00:00"
    tables["orders"].loc[:, "order_approved_at"] = None
    tables["orders"].loc[:, "order_delivered_carrier_date"] = None
    tables["orders"].loc[:, "order_estimated_delivery_date"] = "2024-01-05 00:00:00"  # negative window!
    tables["orders"].loc[:, "order_delivered_customer_date"] = "2025-02-10 00:00:00"  # >365d late!
    # Leave unrelated rows in items/reviews so CSVs are non-empty, while O1 has ZERO items/reviews
    tables["items"] = tables["items"][tables["items"]["order_id"] != "O1"].copy()
    tables["reviews"] = tables["reviews"][tables["reviews"]["order_id"] != "O1"].copy()
    path = _build_custom(tmp_path, "single_late", tables)
    _run_all_pages(monkeypatch, path)


def test_worst_case_all_on_time_no_late(tmp_path, monkeypatch):
    tables = make_tables()
    tables["orders"] = tables["orders"].iloc[[0, 3]].copy()  # O1 on-time, O4 early
    path = _build_custom(tmp_path, "all_ontime", tables)
    _run_all_pages(monkeypatch, path)


def test_worst_case_all_late_duplicate_seller_prefixes(tmp_path, monkeypatch):
    tables = make_tables()
    tables["orders"] = tables["orders"].iloc[[1, 6, 7]].copy()  # O2, O7, O8 all late
    # Force two sellers to share first 8 chars of ID
    tables["sellers"]["seller_id"] = ["SELLER_SAME_1111", "SELLER_SAME_2222"]
    tables["items"]["seller_id"] = tables["items"]["seller_id"].map(
        {"S1": "SELLER_SAME_1111", "S2": "SELLER_SAME_2222"}
    )
    # Inject XSS-like string into a category name to ensure escaping never breaks layout
    tables["translation"].loc[0, "product_category_name_english"] = "<script>alert(1)</script>"
    path = _build_custom(tmp_path, "all_late_xss", tables)
    _run_all_pages(monkeypatch, path)


def test_worst_case_missing_geojson_ui(db, monkeypatch, tmp_path):
    monkeypatch.setattr(config, "GEOJSON_PATH", tmp_path / "nope.geojson")
    _run_all_pages(monkeypatch, db)
