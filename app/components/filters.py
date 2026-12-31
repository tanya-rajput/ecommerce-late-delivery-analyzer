import datetime as dt

import streamlit as st

from app.components import theme
from src import config

KEYS = ["f_dates", "f_customer", "f_seller", "f_category", "f_bucket", "f_min"]


def reset():
    for key in KEYS:
        st.session_state.pop(key, None)


def sidebar_filters(options):
    """Draw the branded header and filters once in the entry script so they persist across pages."""
    theme.sidebar_brand()
    side = st.sidebar
    side.markdown("##### Control Filters")
    filters = {}
    if options["first"] and options["last"]:
        first = dt.date.fromisoformat(options["first"])
        last = dt.date.fromisoformat(options["last"])
        stored = st.session_state.get("f_dates", ())
        if any(day < first or day > last for day in stored):  # database was rebuilt
            st.session_state.pop("f_dates", None)
        st.session_state.setdefault("f_dates", (first, last))
        dates = side.date_input("Purchase date", min_value=first, max_value=last, key="f_dates")
        if len(dates) >= 1 and dates[0] != first:
            filters["start"] = str(dates[0])
        if len(dates) == 2 and dates[1] != last:
            filters["end"] = str(dates[1])
    for name, label, key, choices in [
        ("customer_states", "Customer state", "f_customer", options["customer_states"]),
        ("seller_states", "Seller state", "f_seller", options["seller_states"]),
        ("categories", "Product category", "f_category", options["categories"]),
        ("buckets", "Delay (days)", "f_bucket", config.BUCKETS),
    ]:
        picked = side.multiselect(label, choices, key=key, placeholder="All")
        if picked:
            filters[name] = picked
    st.session_state.setdefault("f_min", config.MIN_ORDERS)
    min_orders = side.number_input("Minimum orders for rankings", min_value=1, step=5, key="f_min")
    side.button("↺ Reset filters", on_click=reset)
    return filters, int(min_orders)
