from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import ai_summary, config

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")
PAGES = ["overview", "where_it_fails", "time_trends", "customer_impact", "data_quality", "ai_report"]


def start(monkeypatch, path, page):
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("GEMINI_API_KEY", "")  # .env cannot override this
    st.cache_data.clear()
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["f_min"] = 1
    at.switch_page(f"views/{page}.py")
    return at.run()


def check(at):
    assert not at.exception
    assert not at.error, [e.value for e in at.error]


@pytest.mark.parametrize("page", PAGES)
def test_page_loads(db, monkeypatch, page):
    at = start(monkeypatch, db, page)
    check(at)
    assert at.title[0].value


@pytest.mark.parametrize("page", PAGES)
def test_page_with_zero_results(db, monkeypatch, page):
    at = start(monkeypatch, db, page)
    at.multiselect(key="f_customer").set_value(["SP"])
    at.multiselect(key="f_bucket").set_value(["15+"])
    check(at.run())


@pytest.mark.parametrize("page", PAGES[:4])
def test_only_on_time_orders(db, monkeypatch, page):
    at = start(monkeypatch, db, page)
    at.multiselect(key="f_bucket").set_value(["On time/Early"])
    check(at.run())


def test_default_minimum_and_reset(db, monkeypatch):
    at = start(monkeypatch, db, "where_it_fails")
    at.number_input(key="f_min").set_value(30)
    check(at.run())
    at.button[0].click()
    check(at.run())


def test_ai_button_without_key(db, monkeypatch):
    def no_network(**kwargs):
        raise AssertionError("tests must not call the AI service")
    monkeypatch.setattr(ai_summary.genai, "Client", no_network)
    at = start(monkeypatch, db, "ai_report")
    next(b for b in at.button if b.label.startswith("Write")).click()
    check(at.run())
    assert any("GEMINI_API_KEY" in i.value for i in at.info)


def test_missing_database(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "none.db")
    st.cache_data.clear()
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception and "build_db" in at.error[0].value


def test_filters_persist_across_pages(db, monkeypatch):
    at = start(monkeypatch, db, "overview")
    at.multiselect(key="f_customer").set_value(["RJ"])
    at.run()
    at.switch_page("views/time_trends.py").run()
    check(at)
    assert at.multiselect(key="f_customer").value == ["RJ"]
