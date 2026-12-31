"""Run: streamlit run app/streamlit_app.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st

from app.components import theme
from app.components.filters import sidebar_filters
from src import config, metrics, queries
from src.logging_setup import setup_logging

st.set_page_config(
    page_title="Control Tower",
    page_icon=":material/analytics:",
    layout="wide",
    initial_sidebar_state="collapsed",
)
theme.inject_css()
log = setup_logging()


@st.cache_data(show_spinner=False)
def load_options(path, modified):
    return queries.filter_options(path), queries.incomplete_months(path), queries.quality_report(path)


@st.cache_data(show_spinner=False, max_entries=50)
def load_results(path, modified, filters, min_orders):
    return queries.run_all(path, filters, min_orders)


@st.cache_data(show_spinner=False, max_entries=50)
def load_cockpit(
    path,
    modified,
    filters,
    mode,
    status_filter,
    search,
    sort_by,
    node_focus,
    selected_route,
    limit=50,
):
    return queries.cockpit_data(
        path,
        filters=filters,
        mode=mode,
        status_filter=status_filter,
        search=search,
        sort_by=sort_by,
        node_focus=node_focus,
        selected_route=selected_route,
        limit=limit,
    )


try:
    path = str(config.DB_PATH)
    modified = config.DB_PATH.stat().st_mtime if config.DB_PATH.is_file() else 0
    if not modified:
        raise queries.DatabaseError(f"Database not found. {queries.REBUILD}")
    options, months, quality = load_options(path, modified)
    filters, min_orders = sidebar_filters(options)
    results = load_results(path, modified, filters, min_orders)

    pages = [
        st.Page("views/overview.py", title="Control Tower", default=True),
        st.Page("views/where_it_fails.py", title="Where It Fails"),
        st.Page("views/time_trends.py", title="Time Trends"),
        st.Page("views/customer_impact.py", title="Customer Impact"),
        st.Page("views/data_quality.py", title="Data Quality"),
        st.Page("views/ai_report.py", title="AI Report"),
    ]
    page = st.navigation(pages, position="hidden")

    st.session_state.update(
        results=results,
        kpis=metrics.kpis(results),
        incomplete=months,
        quality=quality,
        filters=filters,
        filter_key=repr((modified, filters, min_orders)),
        active_filters=len(filters),
        date_span=(options["first"], options["last"]),
        min_orders=min_orders,
        pages=pages,
        active_page=page,
        db_path=path,
        db_modified=modified,
        load_cockpit=load_cockpit,
    )

    page.run()
    st.sidebar.markdown("---")
    st.sidebar.caption(config.CREDIT)
except queries.DatabaseError as error:
    log.error(str(error))
    st.error(str(error))
except Exception:
    log.exception("App error")
    st.error("Something went wrong. Press Reset or reload the page. Details are in logs/app.log.")
