import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components import charts, theme

results = st.session_state["results"]
min_orders = st.session_state.get("min_orders", 30)

st.title("Where It Fails")
theme.hero_meta(
    "Pinpoint which states, categories, routes, and sellers drive the highest late share.",
    [(f"Min {min_orders} orders/group", "")],
)

def _top_card(frame, col, label, icon, tone):
    if frame is None or frame.empty:
        return (label, "n/a", f"Under {min_orders} orders", "slate", icon)
    top = frame.iloc[0]
    return (label, str(top[col]), f"{top['late_pct']:.1f}% late · {int(top['orders']):,} orders", tone, icon)

theme.kpi_grid([
    _top_card(results["seller_states"], "seller_state", "Worst seller state", "🏭", "orange"),
    _top_card(results["customer_states"], "customer_state", "Worst customer state", "📍", "coral"),
    _top_card(results["categories"], "category", "Worst category", "📦", "blue"),
], cols=3)

st.caption(
    "Worst = highest late %. Orders with multiple sellers or categories count once in each group, "
    "so group totals can exceed total orders. Seller and category filters keep whole orders."
)

tab_states, tab_cats, tab_routes, tab_sellers = st.tabs([
    "🗺️ States & Map", "📦 Categories", "🔀 Routes", "🏪 Top Sellers",
])

with tab_states:
    view_mode = st.radio(
        "Inspect by",
        ["Customer state", "Seller state"],
        horizontal=True,
        key="state_map_mode",
    )
    key = "customer_states" if view_mode == "Customer state" else "seller_states"
    col_name = "customer_state" if view_mode == "Customer state" else "seller_state"
    frame = results[key]
    if frame.empty:
        theme.empty_state("No state meets the minimum orders filter", "Lower 'Minimum orders for rankings' in the sidebar.")
    else:
        map_col, bar_col = st.columns([1.15, 1.0], gap="medium")
        with map_col:
            with st.container(border=True):
                rendered = charts.brazil_map(frame, col_name, f"Brazil Late % Map — {view_mode}")
                if not rendered:
                    theme.insight("Map unavailable for the current state values — showing ranking bar chart instead.",
                                  tone="slate", icon="ℹ️")
        with bar_col:
            with st.container(border=True):
                top10 = frame.head(10).iloc[::-1]
                fig = px.bar(
                    top10, x="late_pct", y=col_name, orientation="h",
                    title=f"Top 10 Worst — {view_mode}",
                    labels={"late_pct": "Late %", col_name: view_mode},
                    text_auto=".1f",
                    hover_data={"orders": ":,", "late_orders": ":,"},
                    color_discrete_sequence=[charts.ORANGE],
                )
                fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
                charts.style_fig(fig, height=430, legend_top=False)
                st.plotly_chart(fig, width="stretch")
        theme.insight(charts.worst(frame, col_name, view_mode.lower()), tone="orange", icon="📍")
        charts.table(frame.round(1), key, column_config=charts.late_table_config(frame))

with tab_cats:
    cats = results["categories"]
    if cats.empty:
        theme.empty_state("No category meets the minimum orders filter", "Lower the minimum orders filter to see more categories.")
    else:
        with st.container(border=True):
            top12 = cats.head(12).iloc[::-1]
            fig = px.bar(
                top12, x="late_pct", y="category", orientation="h",
                title="Top 12 Worst Product Categories by Late %",
                labels={"late_pct": "Late %", "category": "Category"},
                text_auto=".1f",
                hover_data={"orders": ":,", "late_orders": ":,"},
                color_discrete_sequence=[charts.BLUE],
            )
            fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
            charts.style_fig(fig, height=420, legend_top=False)
            st.plotly_chart(fig, width="stretch")
        theme.insight(charts.worst(cats, "category", "category"), tone="blue", icon="📦")
        charts.table(cats.round(1), "categories", column_config=charts.late_table_config(cats))

with tab_routes:
    routes = results["routes"]
    if routes.empty:
        theme.empty_state("No route meets the minimum orders filter", "Lower the minimum orders filter to inspect shipping lanes.")
    else:
        top_s = routes.groupby("seller_state")["orders"].sum().nlargest(10).index
        top_c = routes.groupby("customer_state")["orders"].sum().nlargest(10).index
        grid = routes[routes["seller_state"].isin(top_s) & routes["customer_state"].isin(top_c)].copy()
        if not grid.empty:
            with st.container(border=True):
                late_pct_piv = grid.pivot(index="seller_state", columns="customer_state", values="late_pct")
                orders_piv = grid.pivot(index="seller_state", columns="customer_state", values="orders")
                late_ord_piv = (
                    grid.pivot(index="seller_state", columns="customer_state", values="late_orders")
                    if "late_orders" in grid.columns
                    else orders_piv * 0
                )
                custom = np.dstack([
                    orders_piv.reindex_like(late_pct_piv).fillna(0).to_numpy(),
                    late_ord_piv.reindex_like(late_pct_piv).fillna(0).to_numpy(),
                ])
                vals = late_pct_piv.to_numpy(dtype=float)
                text_matrix = [
                    ["" if pd.isna(v) else f"{round(float(v)):.0f}%" for v in row]
                    for row in vals
                ]
                finite = vals[~np.isnan(vals)]
                max_z = max(1.0, float(finite.max())) if finite.size else 1.0
                fig = go.Figure(go.Heatmap(
                    z=vals,
                    x=list(late_pct_piv.columns),
                    y=list(late_pct_piv.index),
                    customdata=custom,
                    text=text_matrix,
                    texttemplate="%{text}",
                    colorscale=[[0.0, "#E0F2FE"], [0.4, "#38BDF8"], [0.7, charts.BLUE], [1.0, charts.ORANGE]],
                    zmin=0.0,
                    zmax=max_z,
                    colorbar=dict(title="Late %", thickness=12),
                    hovertemplate=(
                        "<b>%{y} → %{x}</b><br>"
                        "Late: %{z:.1f}%<br>"
                        "Orders: %{customdata[0]:,.0f}<br>"
                        "Late orders: %{customdata[1]:,.0f}<extra></extra>"
                    ),
                ))
                fig.update_layout(
                    title="Late % by Route (Top 10 States by Volume)",
                    xaxis_title="Customer state",
                    yaxis_title="Seller state",
                )
                charts.style_fig(fig, height=430, legend_top=False)
                st.plotly_chart(fig, width="stretch")
            top = grid.sort_values(["late_pct", "orders"], ascending=False).iloc[0]
            theme.insight(
                f"Worst major route: {top['seller_state']} → {top['customer_state']} "
                f"({top['late_pct']:.1f}% late across {int(top['orders']):,} orders). Blank cells have fewer than {min_orders} orders.",
                tone="orange",
                icon="🔀",
            )
        sorted_routes = routes.sort_values(["late_pct", "orders"], ascending=False)
        charts.table(sorted_routes.round(1), "routes", column_config=charts.late_table_config(sorted_routes))

with tab_sellers:
    sellers = results["sellers"]
    if sellers.empty:
        theme.empty_state("No seller meets the minimum orders filter", "Lower the minimum orders filter to see seller rankings.")
    else:
        display_sellers = sellers.copy()
        labels = [s[:8] + "…" if len(s) > 12 else s for s in display_sellers["seller_id"].astype(str)]
        if len(set(labels)) < len(labels):
            labels = [f"{lbl} ({i + 1})" for i, lbl in enumerate(labels)]
        display_sellers["seller_short"] = labels
        with st.container(border=True):
            top10_s = display_sellers.head(10).iloc[::-1]
            fig = px.bar(
                top10_s, x="late_pct", y="seller_short", orientation="h",
                title="Top 10 Worst Sellers by Late % (anonymised ID prefix)",
                labels={"late_pct": "Late %", "seller_short": "Seller ID"},
                text_auto=".1f",
                hover_data={"seller_state": True, "orders": ":,", "late_orders": ":,"},
                color_discrete_sequence=[charts.CORAL],
            )
            fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
            charts.style_fig(fig, height=380, legend_top=False)
            st.plotly_chart(fig, width="stretch")
        theme.insight(charts.worst(sellers, "seller_id", "seller"), tone="coral", icon="🏪")
        charts.table(sellers.round(1), "sellers", column_config=charts.late_table_config(sellers))
