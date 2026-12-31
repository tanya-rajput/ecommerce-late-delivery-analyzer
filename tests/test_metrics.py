import pandas as pd
import pytest

from src import metrics, queries


def test_expected_kpis(db):
    k = metrics.kpis(queries.run_all(db, min_orders=1))
    assert k["orders"] == 5
    assert k["on_time_pct"] == pytest.approx(40)
    assert k["late_pct"] == pytest.approx(60)
    assert k["avg_delay"] == pytest.approx(17)
    assert k["median_delay"] == 10
    assert k["late_value"] == 580
    assert k["late_freight"] == 57 + 5  # 62


def test_reviews(db):
    frame = queries.run_all(db)["review_by_result"].set_index("result")
    assert frame.loc["On time", "avg_score"] == 5
    assert frame.loc["On time", "reviewed_orders"] == 1
    assert frame.loc["Late", "avg_score"] == pytest.approx(7 / 3)


def test_multi_seller_counts_once_per_state(db):
    r = queries.run_all(db, min_orders=1)
    sellers = r["seller_states"].set_index("seller_state")["orders"].to_dict()
    assert sellers == {"SP": 3, "MG": 2}
    routes = r["routes"]
    assert routes["orders"].sum() == 5  # O4 has no items, O2 has two routes


@pytest.mark.parametrize("filters, orders", [
    ({"seller_states": ["MG"]}, 2),
    ({"categories": ["computers"]}, 2),
    ({"customer_states": ["RJ"]}, 2),
    ({"buckets": ["15+"]}, 1),
    ({"start": "2024-02-28", "end": "2024-01-01"}, 5),  # swapped dates
    ({"start": "2030-01-01"}, 0),
    ({"customer_states": ["x' OR 1=1 --"]}, 0),
])
def test_filters(db, filters, orders):
    assert metrics.kpis(queries.run_all(db, filters, 1))["orders"] == orders


def test_empty_and_no_late(db):
    empty = queries.run_all(db, {"start": "2030-01-01"})
    assert metrics.fmt(metrics.kpis(empty)["late_pct"], "pct") == "n/a"
    assert metrics.recommendations(empty)
    on_time = queries.run_all(db, {"buckets": ["On time/Early"]}, 1)
    assert metrics.kpis(on_time)["median_delay"] is None
    assert len(metrics.recommendations(on_time)) == 3


def test_three_recommendations(db):
    assert len(metrics.recommendations(queries.run_all(db, min_orders=1))) == 3
    assert len(metrics.recommendations(queries.run_all(db, min_orders=999))) == 3


def test_gap_months_and_incomplete(db):
    monthly = pd.DataFrame({"month": ["2024-01", "2024-03"], "orders": [2, 3], "late_pct": [0, 50]})
    assert list(metrics.fill_months(monthly)["month"]) == ["2024-01", "2024-02", "2024-03"]
    assert queries.incomplete_months(db) == {"2024-01", "2024-02"}


def test_safe_csv():
    out = metrics.safe_csv(pd.DataFrame({"a": ["=1+1", "@x", "ok"], "b": [-1, 2, 3]})).decode()
    assert "'=1+1" in out and "'@x" in out and "-1" in out and "'-1" not in out
