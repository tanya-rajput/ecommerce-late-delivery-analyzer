import pandas as pd
import pytest

from src import config
from src.load_data import DataError, load_all
from src.validate import clean
from tests.fixtures import make_tables, write_csvs


def values(quality):
    return {(section, name): value for section, name, value in quality}


def run(tmp_path, tables=None, **kwargs):
    loaded, warnings = load_all(write_csvs(tmp_path / "raw", tables, **kwargs))
    cleaned, quality = clean(loaded)
    return cleaned, values(quality), warnings


def test_counts_and_exclusions_add_up(tmp_path):
    _, q, _ = run(tmp_path)
    assert q[("Totals", "All orders")] == 8
    assert q[("Totals", "Eligible orders")] == 5
    assert sum(v for (s, _), v in q.items() if s == "Excluded orders") == 3
    assert q[("Stage time left empty", "Handover stage")] == 1
    assert q[("Flags", "Delays over 30 days")] == 1


@pytest.mark.parametrize("damage, message", [
    (lambda p: p.unlink(), "Missing file"),
    (lambda p: p.write_text(""), "empty"),
    (lambda p: p.write_text("seller_id,seller_city,seller_state\n"), "no data rows"),
    (lambda p: p.write_text("seller_id,seller_city\nS1,x\n"), "seller_state"),
])
def test_file_errors(tmp_path, damage, message):
    folder = write_csvs(tmp_path / "raw")
    damage(folder / config.TABLES["sellers"][0])
    with pytest.raises(DataError, match=message):
        load_all(folder)


def test_missing_folder(tmp_path):
    with pytest.raises(DataError, match="missing"):
        load_all(tmp_path / "nope")


def test_latin1_and_extra_column(tmp_path):
    tables = make_tables()
    tables["sellers"]["extra"] = "x"
    cleaned, _, warnings = run(tmp_path, tables, encoding="latin-1")
    assert "São Paulo" in set(cleaned["customers"]["customer_city"])
    assert any("latin-1" in w for w in warnings) and any("extra" in w for w in warnings)


def test_bad_values(tmp_path):
    tables = make_tables()
    tables["orders"] = pd.concat([tables["orders"], tables["orders"].iloc[[0]]])
    tables["orders"].iloc[1, 4] = "not-a-date"
    tables["items"].loc[0, "price"] = "-5"
    tables["items"].loc[1, "freight_value"] = "abc"
    tables["reviews"].loc[0, "review_score"] = "9"
    cleaned, q, _ = run(tmp_path, tables)
    assert q[("Exact duplicates removed", "orders")] == 1
    assert q[("Bad dates", "order_approved_at")] == 1
    assert q[("Invalid values set to empty", "price")] == 1
    assert q[("Invalid values set to empty", "freight_value")] == 1
    assert q[("Invalid values set to empty", "review_score")] == 1
    assert len(cleaned["items"]) == 5
