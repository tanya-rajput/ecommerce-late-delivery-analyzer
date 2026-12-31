import sqlite3
from contextlib import closing

import pytest

from src import queries
from src.build_db import build
from src.load_data import DataError
from tests.fixtures import make_tables, write_csvs


def dump(path):
    with closing(sqlite3.connect(path)) as con:
        return list(con.iterdump())


def test_one_row_per_order_and_latest_review(db):
    with closing(sqlite3.connect(db)) as con:
        rows = dict(con.execute("SELECT order_id, review_score FROM order_facts"))
        assert sorted(rows) == ["O1", "O2", "O4", "O7", "O8"] and rows["O2"] == 4
        assert con.execute("SELECT handover_days, transit_days FROM order_facts WHERE order_id='O7'"
                           ).fetchone() == (None, 18.0)
        assert con.execute("SELECT main_category FROM order_facts WHERE order_id='O7'").fetchone()[0] == "Unknown"


def test_rebuild_is_identical(db, tmp_path):
    before = dump(db)
    build(tmp_path / "raw", db)
    assert dump(db) == before


def test_failed_build_keeps_old_database(db, tmp_path):
    before = db.read_bytes()
    with pytest.raises(DataError):
        build(tmp_path / "nope", db)
    assert db.read_bytes() == before and not db.with_suffix(".tmp").exists()


def test_no_eligible_orders(tmp_path):
    tables = make_tables()
    tables["orders"]["order_status"] = "canceled"
    path = tmp_path / "empty.db"
    build(write_csvs(tmp_path / "raw2", tables), path)
    assert queries.run_all(path, min_orders=1)["kpis"].iloc[0]["orders"] == 0
    assert queries.filter_options(path)["first"] is None


@pytest.mark.parametrize("content", [None, b"not a database"])
def test_missing_or_damaged_database(tmp_path, content):
    path = tmp_path / "x.db"
    if content:
        path.write_bytes(content)
    with pytest.raises(queries.DatabaseError, match="build_db"):
        queries.connect(path)


def test_old_version_rejected(db):
    with closing(sqlite3.connect(db)) as con:
        con.execute("UPDATE meta SET value='0'")
        con.commit()
    with pytest.raises(queries.DatabaseError, match="old version"):
        queries.connect(db)
