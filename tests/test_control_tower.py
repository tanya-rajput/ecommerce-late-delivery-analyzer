"""Black-box acceptance, unit, and edge-case tests for the Control Tower dashboard."""
import json
import re
import sqlite3

import numpy as np
import pandas as pd
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from app.components import charts, filters as filter_ui, theme
from src import config, metrics, queries
from src.build_db import build
from tests.fixtures import make_tables, write_csvs

APP = str(config.ROOT / "app" / "streamlit_app.py")
PAGES = ["overview", "where_it_fails", "time_trends", "customer_impact", "data_quality", "ai_report"]
FORBIDDEN_BRANDING = ("brazil", "brazilian", "olist")


def _build_custom(tmp_path, name, tables):
    raw = write_csvs(tmp_path / f"raw_{name}", tables)
    path = tmp_path / f"{name}.db"
    build(raw, path)
    return path


def _start_app(monkeypatch, db_path, page="overview", min_orders=1):
    monkeypatch.setattr(config, "DB_PATH", db_path)
    monkeypatch.setenv("GEMINI_API_KEY", "")
    st.cache_data.clear()
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["f_min"] = min_orders
    at.switch_page(f"views/{page}.py")
    return at.run()


def _assert_clean(at):
    assert not at.exception, f"Unhandled exception: {at.exception}"
    assert not at.error, f"Unexpected st.error: {[e.value for e in at.error]}"


def _strip_style_and_tags(text):
    no_style = re.sub(r"<style.*?>.*?</style>", " ", str(text or ""), flags=re.IGNORECASE | re.DOTALL)
    return re.sub(r"<[^>]+>", " ", no_style)


def _visible_texts(at):
    texts = []
    for attr in ("title", "header", "subheader", "caption", "info", "warning", "error", "text"):
        for el in getattr(at, attr, []):
            texts.append(str(getattr(el, "value", "") or ""))
    for el in getattr(at, "markdown", []):
        texts.append(_strip_style_and_tags(getattr(el, "value", "")))
    for el in getattr(at, "metric", []):
        texts.append(f"{getattr(el, 'label', '')} {getattr(el, 'value', '')}")
    for el in getattr(at, "button", []):
        texts.append(str(getattr(el, "label", "") or ""))
    for attr in ("radio", "selectbox", "multiselect", "segmented_control"):
        for el in getattr(at, attr, []):
            texts.append(str(getattr(el, "label", "") or ""))
            texts.extend(str(o) for o in (getattr(el, "options", []) or []))
    for el in getattr(at, "tabs", []):
        texts.append(str(getattr(el, "label", "") or ""))
    return texts


# =============================================================================
# 1. src/queries.py cockpit_data(...) tests
# =============================================================================


@pytest.mark.parametrize("mode", ["orders", "routes", "regions", "sellers"])
@pytest.mark.parametrize("status_filter", ["all", "late", "on_time", "extreme"])
@pytest.mark.parametrize("sort_by", ["delay_desc", "delay_asc", "value_desc", "tightest_promise", "invalid_sort"])
def test_cockpit_data_modes_statuses_sorts(db, mode, status_filter, sort_by):
    res = queries.cockpit_data(
        db,
        mode=mode,
        status_filter=status_filter,
        sort_by=sort_by,
        node_focus="customer_state",
        limit=50,
    )
    assert set(res.keys()) == {
        "entities",
        "map_customer_states",
        "map_seller_states",
        "map_routes",
        "category_breakdown",
    }
    ent = res["entities"]
    if mode == "orders" and not ent.empty:
        if status_filter == "late":
            assert (ent["is_late"] == 1).all()
        elif status_filter == "on_time":
            assert (ent["is_late"] == 0).all()
        elif status_filter == "extreme":
            assert (ent["extreme_flag"] == 1).all()
    if sort_by == "delay_desc" and len(ent) > 1:
        col = "days_late" if mode == "orders" else "late_pct"
        assert ent[col].iloc[0] >= ent[col].iloc[-1]
    if sort_by == "delay_asc" and len(ent) > 1:
        col = "days_late" if mode == "orders" else "late_pct"
        assert ent[col].iloc[0] <= ent[col].iloc[-1]


def test_cockpit_data_region_node_focus(db):
    cust = queries.cockpit_data(db, mode="regions", node_focus="customer_state")["entities"]
    sell = queries.cockpit_data(db, mode="regions", node_focus="seller_state")["entities"]
    assert set(cust["state"]) == {"SP", "RJ"}
    assert set(sell["state"]) == {"SP", "MG", "Unknown"}


@pytest.mark.parametrize("mode", ["orders", "routes", "regions", "sellers"])
def test_cockpit_data_search_wildcards_and_sql_injection(tmp_path, mode):
    tables = make_tables()
    # Add literal wildcard characters into searchable fields and verify % / _ / \ don't match everything
    tables["translation"].loc[0, "product_category_name_english"] = "100%_special\\cat"
    tables["sellers"].loc[0, "seller_id"] = "SELL_%_\\1"
    tables["items"]["seller_id"] = tables["items"]["seller_id"].replace({"S1": "SELL_%_\\1"})
    path = _build_custom(tmp_path, f"wild_{mode}", tables)

    # SQL injection attempt must not drop or alter order_facts
    inj = "'; DROP TABLE order_facts; --"
    inj_res = queries.cockpit_data(path, mode=mode, search=inj)
    assert inj_res["entities"].empty

    with sqlite3.connect(path) as con:
        count = con.execute("SELECT COUNT(*) FROM order_facts").fetchone()[0]
    assert count == 5

    # Literal '%' should NOT match all rows like an unescaped LIKE '%%%'
    all_rows = queries.cockpit_data(path, mode=mode, search="")["entities"]
    pct_rows = queries.cockpit_data(path, mode=mode, search="%")["entities"]
    under_rows = queries.cockpit_data(path, mode=mode, search="_")["entities"]
    slash_rows = queries.cockpit_data(path, mode=mode, search="\\")["entities"]
    if mode in ("orders", "sellers"):
        assert 0 < len(pct_rows) < len(all_rows)
        assert 0 < len(under_rows) < len(all_rows)
        assert 0 < len(slash_rows) < len(all_rows)
    else:
        assert pct_rows.empty
        assert under_rows.empty
        assert slash_rows.empty


def test_cockpit_data_zero_item_order_unknown_preservation(tmp_path):
    tables = make_tables()
    # Keep only O4 (which has zero rows in items)
    tables["orders"] = tables["orders"][tables["orders"]["order_id"] == "O4"].copy()
    path = _build_custom(tmp_path, "zero_item", tables)

    res = queries.cockpit_data(path, mode="orders")
    assert len(res["entities"]) == 1
    assert res["entities"].iloc[0]["main_category"] == "Unknown"
    assert res["entities"].iloc[0]["main_seller_state"] == "Unknown"
    assert set(res["category_breakdown"]["category"]) == {"Unknown"}
    assert set(res["map_seller_states"]["seller_state"]) == {"Unknown"}
    assert set(res["map_routes"]["seller_state"]) == {"Unknown"}

    sellers = queries.cockpit_data(path, mode="sellers")["entities"]
    assert len(sellers) == 1
    assert sellers.iloc[0]["seller_id"] == "Unknown"
    assert sellers.iloc[0]["seller_state"] == "Unknown"


def test_cockpit_data_selected_route_outside_top_40(tmp_path):
    # Create 45 distinct seller->customer routes, each with 2 orders, plus 1 rare route (1 order)
    states = ["AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA", "PB", "PR"]
    pairs = []
    for s in states:
        for c in states:
            if s != c:
                pairs.append((s, c))
    top_pairs = pairs[:45]
    rare_pair = pairs[45]

    orders_rows, items_rows, cust_rows, sell_rows = [], [], [], []
    seller_id_for_state = {st_code: f"SEL_{st_code}" for st_code in states}
    for st_code, sid in seller_id_for_state.items():
        sell_rows.append([sid, "City", st_code])

    oid = 1
    for s_state, c_state in top_pairs:
        for _ in range(2):
            o = f"ORD_{oid:04d}"
            c = f"CUS_{oid:04d}"
            orders_rows.append([
                o, c, "delivered",
                "2024-01-01 00:00:00", "2024-01-01 01:00:00",
                "2024-01-02 00:00:00", "2024-01-05 00:00:00", "2024-01-10 00:00:00",
            ])
            cust_rows.append([c, f"U_{oid:04d}", "City", c_state])
            items_rows.append([o, "1", "P1", seller_id_for_state[s_state], "100", "10"])
            oid += 1

    # Add rare route with only 1 order so it is outside top-40 by volume
    o = f"ORD_{oid:04d}"
    c = f"CUS_{oid:04d}"
    orders_rows.append([
        o, c, "delivered",
        "2024-01-01 00:00:00", "2024-01-01 01:00:00",
        "2024-01-02 00:00:00", "2024-01-15 00:00:00", "2024-01-10 00:00:00",
    ])
    cust_rows.append([c, f"U_{oid:04d}", "City", rare_pair[1]])
    items_rows.append([o, "1", "P1", seller_id_for_state[rare_pair[0]], "100", "10"])

    tables = {
        "orders": pd.DataFrame(orders_rows, columns=config.TABLES["orders"][1]),
        "items": pd.DataFrame(items_rows, columns=config.TABLES["items"][1]),
        "customers": pd.DataFrame(cust_rows, columns=config.TABLES["customers"][1]),
        "sellers": pd.DataFrame(sell_rows, columns=config.TABLES["sellers"][1]),
        "reviews": pd.DataFrame(
            [["REV_1", "ORD_0001", "5", "2024-01-06 00:00:00", "2024-01-07 00:00:00"]],
            columns=config.TABLES["reviews"][1],
        ),
        "products": pd.DataFrame([["P1", "moveis"]], columns=config.TABLES["products"][1]),
        "translation": pd.DataFrame([["moveis", "furniture"]], columns=config.TABLES["translation"][1]),
    }
    path = _build_custom(tmp_path, "routes46", tables)

    base = queries.cockpit_data(path, mode="routes", selected_route=None)
    assert len(base["map_routes"]) == 40
    assert not ((base["map_routes"]["seller_state"] == rare_pair[0]) & (base["map_routes"]["customer_state"] == rare_pair[1])).any()

    with_sel = queries.cockpit_data(path, mode="routes", selected_route=rare_pair)
    assert len(with_sel["map_routes"]) == 41
    assert ((with_sel["map_routes"]["seller_state"] == rare_pair[0]) & (with_sel["map_routes"]["customer_state"] == rare_pair[1])).any()


# =============================================================================
# 2. Chart & Helper Edge Cases (charts.py, theme.py, metrics.py)
# =============================================================================


def _capture_plotly(monkeypatch):
    captured = []
    monkeypatch.setattr(charts.st, "plotly_chart", lambda fig, *args, **kwargs: captured.append(fig))
    return captured


def test_stepped_sparkline_edge_cases(monkeypatch):
    captured = _capture_plotly(monkeypatch)

    # 0 rows
    fig0 = charts.stepped_sparkline(pd.DataFrame(), late_pct=None)
    assert len(fig0.data) == 0
    assert len(fig0.layout.annotations) == 1

    # 1 month (single point -> lines+markers with visible marker)
    one = pd.DataFrame([{"month": "2024-01", "orders": 3, "late_pct": 33.3}])
    fig1 = charts.stepped_sparkline(one, late_pct=33.3)
    assert fig1.data[0].mode == "lines+markers"
    assert fig1.data[0].line.shape == "hv"

    # Multi-month with NaN gaps filled via metrics.fill_months
    gapped = metrics.fill_months(pd.DataFrame([
        {"month": "2024-01", "orders": 4, "late_pct": 0.0},
        {"month": "2024-03", "orders": 2, "late_pct": 50.0},
    ]))
    fig_gap = charts.stepped_sparkline(gapped, late_pct=16.7)
    assert list(fig_gap.data[0].x) == ["2024-01", "2024-02", "2024-03"]
    assert list(fig_gap.data[0].y) == [0.0, 0.0, 50.0]
    assert len(captured) == 3


def test_control_tower_map_geojson_polygon_multipolygon_and_fallbacks(tmp_path, monkeypatch):
    _capture_plotly(monkeypatch)

    # Polygon + MultiPolygon centroid extraction
    sample_geo = {
        "type": "FeatureCollection",
        "features": [
            {
                "id": "SP",
                "properties": {"sigla": "SP"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[-47.0, -24.0], [-45.0, -24.0], [-45.0, -22.0], [-47.0, -22.0], [-47.0, -24.0]]],
                },
            },
            {
                "id": "RJ",
                "properties": {"sigla": "RJ"},
                "geometry": {
                    "type": "MultiPolygon",
                    "coordinates": [
                        [[[-44.0, -23.0], [-43.9, -23.0], [-43.9, -22.9], [-44.0, -22.9], [-44.0, -23.0]]],
                        [[[-43.5, -23.0], [-41.5, -23.0], [-41.5, -21.0], [-43.5, -21.0], [-43.5, -23.0]]],
                    ],
                },
            },
        ],
    }
    centroids = charts.geojson_centroids(sample_geo)
    assert pytest.approx(centroids["SP"], abs=1e-4) == (-23.0, -46.0)
    assert pytest.approx(centroids["RJ"], abs=1e-4) == (-22.0, -42.5)

    state_df = pd.DataFrame([
        {"customer_state": "SP", "orders": 10, "late_orders": 2, "late_pct": 20.0},
        {"customer_state": "RJ", "orders": 5, "late_orders": 0, "late_pct": 0.0},
    ])
    routes_df = pd.DataFrame([
        {"seller_state": "SP", "customer_state": "RJ", "orders": 5, "late_orders": 1, "late_pct": 20.0},
    ])

    # Valid bundled GeoJSON (both modes) + explicit bounds (no fitbounds)
    fig_net = charts.control_tower_map(state_df, routes_df, view_mode="route_network", selected_route=("SP", "RJ"), selected_state="RJ")
    assert len(fig_net.data) >= 2
    assert fig_net.layout.geo.fitbounds is None
    assert fig_net.layout.geo.lataxis.range is not None and len(fig_net.layout.geo.lataxis.range) == 2
    assert fig_net.layout.geo.lonaxis.range is not None and len(fig_net.layout.geo.lonaxis.range) == 2
    assert fig_net.layout.geo.lataxis.range[0] < fig_net.layout.geo.lataxis.range[1]
    assert fig_net.layout.geo.lonaxis.range[0] < fig_net.layout.geo.lonaxis.range[1]

    fig_choro = charts.control_tower_map(state_df, routes_df, view_mode="state_choropleth", selected_state="SP")
    assert len(fig_choro.data) >= 2
    assert fig_choro.layout.geo.fitbounds is None
    assert fig_choro.layout.geo.lataxis.range is not None
    assert fig_choro.layout.geo.lonaxis.range is not None

    # 0 rows with valid GeoJSON
    fig_empty = charts.control_tower_map(pd.DataFrame(), pd.DataFrame())
    assert len(fig_empty.data) == 0 and len(fig_empty.layout.annotations) == 1

    # Missing GeoJSON fallback
    monkeypatch.setattr(config, "GEOJSON_PATH", tmp_path / "missing.geojson")
    fig_missing = charts.control_tower_map(state_df, routes_df)
    assert len(fig_missing.data) == 1

    # Corrupt GeoJSON fallback
    bad_geo = tmp_path / "bad.geojson"
    bad_geo.write_text("{not valid json", encoding="utf-8")
    monkeypatch.setattr(config, "GEOJSON_PATH", bad_geo)
    fig_corrupt = charts.control_tower_map(state_df, routes_df)
    assert len(fig_corrupt.data) == 1


def test_stage_timeline_edge_cases(monkeypatch):
    _capture_plotly(monkeypatch)

    # 0 rows / None
    fig_none = charts.stage_timeline(None)
    assert len(fig_none.data) == 0

    # NULL stage durations + negative promised_days < 0
    fig_null_neg = charts.stage_timeline({
        "approval_days": None,
        "handover_days": float("nan"),
        "transit_days": 6.5,
        "actual_days": 8.0,
        "promised_days": -2.0,
        "days_late": 10.0,
        "is_late": True,
    })
    assert any("Tight/negative promise" in str(a.text) for a in fig_null_neg.layout.annotations)
    assert any(a.text == "n/a" for a in fig_null_neg.layout.annotations)

    # 100% on-time: no warning triangles
    fig_ok = charts.stage_timeline({
        "approval_days": 0.5,
        "handover_days": 1.0,
        "transit_days": 3.0,
        "actual_days": 4.5,
        "promised_days": 10.0,
        "days_late": -5.5,
        "is_late": False,
        "baseline_approval": 0.5,
        "baseline_handover": 1.0,
        "baseline_transit": 3.0,
    })
    triangles_ok = [t for t in fig_ok.data if getattr(t, "type", "") == "scatter"]
    assert not triangles_ok

    # 100% late DataFrame (no "On time" row) -> crimson bars + warning indicators, no KeyError
    late_only_df = pd.DataFrame([{
        "result": "Late",
        "approval": 1.0,
        "handover": 3.0,
        "transit": 12.0,
        "actual_days": 16.0,
        "promised_days": 8.0,
        "days_late": 8.0,
    }])
    fig_late = charts.stage_timeline(late_only_df)
    bar_colors_late = [t.marker.color for t in fig_late.data if getattr(t, "type", "") == "bar"]
    assert charts.ROSE in bar_colors_late
    triangles_late = [t for t in fig_late.data if getattr(t, "type", "") == "scatter"]
    assert triangles_late and "triangle-up" in str(triangles_late[0].marker.symbol)


def test_stage_timeline_gate2_regressions(monkeypatch):
    _capture_plotly(monkeypatch)

    # 1) results["stages"]-shaped DataFrame (On time + Late) with np.nan stage values:
    #    must highlight Late as crimson/warning and emit "n/a" (not 0.0d bar) for NaN stage
    stages_df = pd.DataFrame([
        {"result": "On time", "approval": 0.5, "handover": 1.5, "transit": 4.0},
        {"result": "Late", "approval": np.nan, "handover": 4.0, "transit": 14.0},
    ])
    fig_df = charts.stage_timeline(stages_df)
    bars_df = [t for t in fig_df.data if getattr(t, "type", "") == "bar"]
    bar_y_df = [t.y[0] for t in bars_df]
    assert "Payment Approval" not in bar_y_df
    assert any(a.y == "Payment Approval" and a.text == "n/a" for a in fig_df.layout.annotations)
    assert any(t.marker.color == charts.ROSE for t in bars_df)
    assert any(getattr(t, "type", "") == "scatter" for t in fig_df.data)

    # 2) On-time order whose stage exceeds baseline (d > base * 1.15) while delivered on time:
    #    must NEVER render crimson bars or warning triangles
    fig_ontime_slow_stage = charts.stage_timeline({
        "approval_days": 2.5,
        "handover_days": 1.0,
        "transit_days": 3.0,
        "actual_days": 6.5,
        "promised_days": 15.0,
        "days_late": -8.5,
        "is_late": False,
        "baseline_approval": 0.5,
        "baseline_handover": 1.0,
        "baseline_transit": 3.0,
    })
    bars_ok = [t for t in fig_ontime_slow_stage.data if getattr(t, "type", "") == "bar"]
    assert all(t.marker.color != charts.ROSE for t in bars_ok)
    assert all("▲" not in str(t.text[0]) for t in bars_ok)
    assert not [t for t in fig_ontime_slow_stage.data if getattr(t, "type", "") == "scatter"]

    # 3) Narrow delayed bar (d < 0.14 * max_extent): must render "▲ ..." in bar text,
    #    not an overlapping scatter triangle-up marker on that narrow bar
    fig_narrow = charts.stage_timeline({
        "approval_days": 2.0,
        "handover_days": 1.0,
        "transit_days": 25.0,
        "actual_days": 28.0,
        "promised_days": 10.0,
        "days_late": 18.0,
        "is_late": True,
        "baseline_approval": 0.5,
        "baseline_handover": 0.5,
        "baseline_transit": 5.0,
    })
    bars_narrow = {t.y[0]: t for t in fig_narrow.data if getattr(t, "type", "") == "bar"}
    assert "▲ 2.0d" in str(bars_narrow["Payment Approval"].text[0])
    scatters_narrow = [t for t in fig_narrow.data if getattr(t, "type", "") == "scatter"]
    scatter_ys = list(scatters_narrow[0].y) if scatters_narrow else []
    assert "Payment Approval" not in scatter_ys
    assert "Carrier Transit" in scatter_ys


def test_category_donut_and_promised_vs_actual_edge_cases(monkeypatch):
    _capture_plotly(monkeypatch)

    # 0 rows
    assert len(charts.category_donut(pd.DataFrame(), total_count=0).data) == 0
    assert len(charts.promised_vs_actual_bars(pd.DataFrame()).data) == 0

    # 1 row + XSS category name
    one_cat = pd.DataFrame([{"category": "<script>alert(1)</script>", "orders": 1, "late_orders": 1}])
    fig_donut = charts.category_donut(one_cat, total_count=1, label="Late")
    assert "<script>" not in str(fig_donut.data[0].labels[0])
    assert "&lt;script&gt;" in str(fig_donut.data[0].labels[0])

    # Negative promised window bucket "<0"
    buf = pd.DataFrame([
        {"buffer_bucket": "<0", "avg_promised": -3.0, "avg_actual": 5.0},
        {"buffer_bucket": "0-10", "avg_promised": 7.0, "avg_actual": 6.0},
    ])
    fig_buf = charts.promised_vs_actual_bars(buf)
    assert list(fig_buf.data[0].x) == ["<0", "0-10"]
    assert list(fig_buf.data[0].y) == [-3.0, 7.0]


def test_duplicate_seller_prefix_disambiguation():
    ids = ["SELLER_SAME_1111", "SELLER_SAME_2222", "OTHER_SELLER_9999", "SELLER_SAME_1111"]
    m_labels = metrics.disambiguate_labels(ids)
    c_labels = charts.disambiguate_seller_ids(ids)
    assert m_labels[0] != m_labels[1]
    assert m_labels[0] == m_labels[3]
    assert c_labels[0] != c_labels[1]
    assert c_labels[0] == c_labels[3]


def test_theme_xss_escaping(monkeypatch):
    rendered = []
    monkeypatch.setattr(theme.st, "markdown", lambda body, **kwargs: rendered.append(str(body)))

    xss = "<script>alert(1)</script><img src=x onerror=alert(1)>"
    theme.ct_entity_card(
        title=xss,
        status_label=xss,
        is_late=True,
        origin=xss,
        dest=xss,
        subtitle=xss,
        metric_text=xss,
    )
    theme.metadata_grid([(xss, xss, "#EF4444")])
    theme.summary_banner(xss, tone="late")

    joined = "\n".join(rendered)
    assert "<script>" not in joined
    assert "<img " not in joined
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in joined
    assert "&lt;img src=x onerror=alert(1)&gt;" in joined


# =============================================================================
# 3. Full AppTest End-to-End UI & Branding Verification
# =============================================================================


def test_cockpit_interactive_controls_and_reset_invariant(db, monkeypatch):
    at = _start_app(monkeypatch, db, page="overview")
    _assert_clean(at)

    # Verify sidebar Reset filters button and filter keys exist
    assert at.sidebar.button[0].label.endswith("Reset filters")
    for key in filter_ui.KEYS:
        assert key in at.session_state

    # Switch through all 4 Quick Action modes
    for qa_key, expected_mode in [
        ("qa_routes", "routes"),
        ("qa_regions", "regions"),
        ("qa_sellers", "sellers"),
        ("qa_orders", "orders"),
    ]:
        at.button(key=qa_key).click().run()
        _assert_clean(at)
        assert at.session_state["ct_mode"] == expected_mode
        assert at.sidebar.button[0].label.endswith("Reset filters")

    # Search, sort, and card selection
    at.text_input(key="ct_search").set_value("SP").run()
    _assert_clean(at)
    at.selectbox(key="ct_sort").set_value("Order Value (High to Low)").run()
    _assert_clean(at)
    if any(b.key == "pick_1" for b in at.button):
        at.button(key="pick_1").click().run()
        _assert_clean(at)

    # Zone 2 controls (Status, Geospatial View, Node Focus) and Zone 3 Timeline mode
    at.segmented_control(key="ct_status").set_value("Delayed").run()
    _assert_clean(at)
    at.segmented_control(key="ct_geo_view").set_value("Choropleth").run()
    _assert_clean(at)
    at.segmented_control(key="ct_node_focus").set_value("Seller").run()
    _assert_clean(at)
    at.segmented_control(key="ct_timeline_mode").set_value("Dataset Avg").run()
    _assert_clean(at)

    # Summary tab toggle
    at.segmented_control(key="ct_view_tab").set_value("Summary").run()
    _assert_clean(at)
    assert at.sidebar.button[0].label.endswith("Reset filters")

    # Secondary view Reset filters remains at.button[0]
    at.switch_page("views/where_it_fails.py").run()
    _assert_clean(at)
    assert at.button[0].label.endswith("Reset filters")


def test_overview_dataset_avg_and_summary_timeline_row4_numeric(db, monkeypatch):
    recorded = []
    real_stage_timeline = charts.stage_timeline

    def spy_stage_timeline(stages_data, mode="selected", height=225):
        fig = real_stage_timeline(stages_data, mode=mode, height=height)
        recorded.append((mode, stages_data, fig))
        return fig

    monkeypatch.setattr(charts, "stage_timeline", spy_stage_timeline)

    at = _start_app(monkeypatch, db, page="overview")
    _assert_clean(at)

    # Dataset Avg mode
    at.segmented_control(key="ct_timeline_mode").set_value("Dataset Avg").run()
    _assert_clean(at)
    mode_avg, payload_avg, fig_avg = recorded[-1]
    assert mode_avg == "avg"
    assert payload_avg is not None and payload_avg["actual_days"] is not None
    span_bars_avg = [t for t in fig_avg.data if getattr(t, "type", "") == "bar" and t.y[0] == "Actual vs Promised Span"]
    assert len(span_bars_avg) == 1 and float(span_bars_avg[0].x[0]) > 0
    assert not any(a.y == "Actual vs Promised Span" and a.text == "n/a" for a in fig_avg.layout.annotations)

    # Summary view tab mode
    at.segmented_control(key="ct_view_tab").set_value("Summary").run()
    _assert_clean(at)
    mode_sum, payload_sum, fig_sum = recorded[-1]
    assert mode_sum == "avg"
    assert payload_sum is not None and payload_sum["actual_days"] is not None
    span_bars_sum = [t for t in fig_sum.data if getattr(t, "type", "") == "bar" and t.y[0] == "Actual vs Promised Span"]
    assert len(span_bars_sum) == 1 and float(span_bars_sum[0].x[0]) > 0
    assert not any(a.y == "Actual vs Promised Span" and a.text == "n/a" for a in fig_sum.layout.annotations)


def test_cockpit_zero_orders_no_short_circuit_and_all_pages(db, monkeypatch):
    # Force 0 matching orders via filters and verify 4-zone cockpit still renders on overview
    at = _start_app(monkeypatch, db, page="overview")
    at.multiselect(key="f_customer").set_value(["SP"])
    at.multiselect(key="f_bucket").set_value(["15+"])
    at.run()
    _assert_clean(at)
    # 4-zone cockpit controls remain rendered even at 0 orders
    assert at.button(key="qa_orders") is not None
    assert at.segmented_control(key="ct_geo_view") is not None
    assert at.segmented_control(key="ct_timeline_mode") is not None
    assert any("No orders match" in _strip_style_and_tags(m.value) for m in at.markdown)

    # Also test a DB with 0 eligible orders across all 6 pages
    tables = make_tables()
    tables["orders"] = tables["orders"].iloc[[2]].copy()  # canceled -> 0 eligible orders
    raw = write_csvs(db.parent / "raw_zero_elig", tables)
    zero_db = db.parent / "zero_elig.db"
    build(raw, zero_db)
    for page in PAGES:
        at_z = _start_app(monkeypatch, zero_db, page=page)
        _assert_clean(at_z)


def test_cockpit_edge_case_synthetic_dbs(tmp_path, monkeypatch):
    # 1) Single order + negative promised window + NULL approval/carrier + 0 items/reviews
    t_one = make_tables()
    t_one["orders"] = t_one["orders"].iloc[[0]].copy()
    t_one["orders"].loc[:, "order_approved_at"] = None
    t_one["orders"].loc[:, "order_delivered_carrier_date"] = None
    t_one["orders"].loc[:, "order_estimated_delivery_date"] = "2023-12-25 00:00:00"
    t_one["items"] = t_one["items"][t_one["items"]["order_id"] != "O1"].copy()
    t_one["reviews"] = t_one["reviews"][t_one["reviews"]["order_id"] != "O1"].copy()
    db_one = _build_custom(tmp_path, "ct_one", t_one)

    # 2) 100% on-time
    t_ok = make_tables()
    t_ok["orders"] = t_ok["orders"].iloc[[0, 3]].copy()
    db_ok = _build_custom(tmp_path, "ct_ok", t_ok)

    # 3) 100% late + duplicate seller 8-char prefixes + XSS payloads in DB
    t_xss = make_tables()
    t_xss["orders"] = t_xss["orders"].iloc[[1, 6, 7]].copy()
    t_xss["sellers"]["seller_id"] = ["SELLER_SAME_1111", "SELLER_SAME_2222"]
    t_xss["items"]["seller_id"] = t_xss["items"]["seller_id"].map(
        {"S1": "SELLER_SAME_1111", "S2": "SELLER_SAME_2222"}
    )
    t_xss["translation"].loc[0, "product_category_name_english"] = "<script>alert(1)</script>"
    db_xss = _build_custom(tmp_path, "ct_xss", t_xss)

    for path in (db_one, db_ok, db_xss):
        at = _start_app(monkeypatch, path, page="overview")
        _assert_clean(at)
        at.button(key="qa_sellers").click().run()
        _assert_clean(at)

    # Verify XSS payload was escaped in rendered markdown on db_xss
    at_xss = _start_app(monkeypatch, db_xss, page="overview")
    raw_md = "\n".join(str(m.value) for m in at_xss.markdown)
    assert "<script>alert(1)</script>" not in raw_md
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in raw_md

    # Missing GeoJSON on overview cockpit
    monkeypatch.setattr(config, "GEOJSON_PATH", tmp_path / "missing_ct.geojson")
    at_nogeo = _start_app(monkeypatch, db_ok, page="overview")
    _assert_clean(at_nogeo)


@pytest.mark.parametrize("page", PAGES)
def test_zero_country_specific_branding_across_pages(db, monkeypatch, page):
    at = _start_app(monkeypatch, db, page=page)
    _assert_clean(at)
    combined = " \n ".join(_visible_texts(at)).lower()
    for term in FORBIDDEN_BRANDING:
        assert term not in combined, f"Found forbidden branding '{term}' on page '{page}'"


def test_zero_country_specific_branding_in_credit_and_report(db):
    credit_lower = config.CREDIT.lower()
    for term in FORBIDDEN_BRANDING:
        assert term not in credit_lower

    res = queries.run_all(db, min_orders=1)
    report = metrics.executive_report_md(
        res,
        incomplete=queries.incomplete_months(db),
        summary_text="- Action item",
        summary_note="Rule-based note",
    ).lower()
    for term in FORBIDDEN_BRANDING:
        assert term not in report
