import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from app.components import charts, theme
from src import config, metrics

results = st.session_state["results"]
k = st.session_state.get("kpis") or metrics.kpis(results)
pages = st.session_state.get("pages", [])
active_page = st.session_state.get("active_page")
first, last = st.session_state.get("date_span", (None, None))
span_str = f"{first} → {last}" if (first and last) else ""
n_filters = st.session_state.get("active_filters", 0)

_, main_col = theme.render_shell(
    pages,
    active_page,
    k,
    filter_count=n_filters,
    date_span=span_str,
    page_title="Time Trends",
)

with main_col:
    theme.hero_meta("Spot seasonal spikes, weekday patterns, stage bottlenecks, and tight delivery promises.", [])

    if int(k.get("orders") or 0) == 0:
        theme.empty_state()
    else:
        monthly = metrics.fill_months(results["monthly"])
        incomplete = set(st.session_state.get("incomplete", ()))
        peak_month_val, peak_month_sub = "n/a", "No complete months"
        avg_month_orders = "n/a"
        if not monthly.empty:
            partial = monthly["month"].isin(incomplete)
            full = monthly[~partial].dropna(subset=["late_pct"])
            if not full.empty:
                top_m = full.loc[full["late_pct"].idxmax()]
                peak_month_val = str(top_m["month"])
                peak_month_sub = f"{top_m['late_pct']:.1f}% late ({int(top_m['orders']):,} orders)"
            active_months = monthly[monthly["orders"] > 0]
            if not active_months.empty:
                avg_month_orders = f"{active_months['orders'].mean():,.0f}"

        weekday = results["weekday"].copy()
        peak_day_val, peak_day_sub = "n/a", "No data"
        if not weekday.empty:
            weekday["day"] = weekday["weekday"].map(dict(enumerate(config.WEEKDAYS)))
            top_w = weekday.loc[weekday["late_pct"].idxmax()]
            peak_day_val = str(top_w["day"])
            peak_day_sub = f"{top_w['late_pct']:.1f}% late ({int(top_w['orders']):,} orders)"

        bneck = metrics.stage_bottleneck(results)
        bneck_val = bneck[1] if bneck else "Balanced"
        bneck_sub = f"+{bneck[2]:.1f}d late vs on-time" if bneck else "Need both late & on-time orders"

        theme.kpi_grid([
            ("Peak late month", peak_month_val, peak_month_sub, "orange", "calendar"),
            ("Peak weekday", peak_day_val, peak_day_sub, "blue", "clock"),
            ("Main bottleneck", bneck_val, bneck_sub, "coral" if bneck else "teal", "truck"),
            ("Avg orders / active month", avg_month_orders, "Across visible months", "slate", "trend"),
        ], cols=4)

        if not monthly.empty:
            with st.container(border=True):
                partial = monthly["month"].isin(incomplete)
                fig = make_subplots(specs=[[{"secondary_y": True}]])
                fig.add_bar(
                    x=monthly["month"], y=monthly["orders"], name="Orders",
                    marker=dict(color="#334155", cornerradius=4),
                    hovertemplate="<b>%{x}</b><br>Orders: %{y:,.0f}<extra></extra>",
                )
                fig.add_trace(
                    go.Scatter(
                        x=monthly["month"], y=monthly["late_pct"], name="Late %",
                        mode="lines+markers", connectgaps=False,
                        line=dict(color=charts.CRIMSON, width=3),
                        marker=dict(
                            size=[10 if p else 8 for p in partial],
                            color=[charts.AMBER if p else charts.CRIMSON for p in partial],
                            symbol=["x" if p else "circle" for p in partial],
                            line=dict(color="#0B0E14", width=1.2),
                        ),
                        hovertemplate="<b>%{x}</b><br>Late: %{y:.1f}%<extra></extra>",
                    ),
                    secondary_y=True,
                )
                avg_late = k.get("late_pct")
                if avg_late is not None:
                    fig.add_hline(
                        y=float(avg_late),
                        line_dash="dot",
                        line_color=charts.CYAN,
                        secondary_y=True,
                        annotation_text=f"Overall avg {avg_late:.1f}%",
                        annotation_position="top left",
                        annotation_font=dict(color=charts.CYAN, size=11),
                    )
                fig.update_layout(title="Monthly Late % and Order Volume  (✕ = incomplete month)")
                fig.update_xaxes(title="Purchase month", type="category")
                fig.update_yaxes(title="Orders", secondary_y=False, showgrid=False)
                fig.update_yaxes(title="Late (%)", secondary_y=True, rangemode="tozero", tickformat=".1f")
                charts.style_fig(fig, height=370)
                st.plotly_chart(fig, width="stretch")
            if peak_month_val != "n/a":
                theme.insight(f"Among complete months, {peak_month_val} had the highest late share ({peak_month_sub}).",
                              tone="orange", icon="trend")
            else:
                theme.insight("There are no complete months in this selection (need ≥ 100 orders and not first/last month).",
                              tone="slate", icon="info")
            with st.expander("View monthly data table"):
                charts.table(monthly.round(1), "monthly")

        col1, col2 = st.columns(2, gap="medium")
        with col1:
            with st.container(border=True):
                if not weekday.empty:
                    max_w = weekday["late_pct"].max()
                    bar_colors = [charts.CRIMSON if v == max_w and v > 0 else charts.BLUE for v in weekday["late_pct"]]
                    fig = go.Figure(go.Bar(
                        x=weekday["day"], y=weekday["late_pct"],
                        marker=dict(color=bar_colors, cornerradius=6),
                        text=[f"{v:.1f}%" for v in weekday["late_pct"]],
                        textposition="outside",
                        customdata=weekday["orders"],
                        hovertemplate="<b>%{x}</b><br>Late: %{y:.1f}%<br>Orders: %{customdata:,.0f}<extra></extra>",
                    ))
                    fig.update_traces(cliponaxis=False)
                    fig.update_layout(title="Late % by Purchase Weekday", xaxis_title="Weekday", yaxis_title="Late (%)")
                    charts.style_fig(fig, height=340, legend_top=False)
                    st.plotly_chart(fig, width="stretch")
                else:
                    theme.insight("No weekday data available.", tone="slate", icon="info")

        with col2:
            with st.container(border=True):
                stages = results["stages"].rename(columns={
                    "approval": "Approval",
                    "handover": "Handover",
                    "transit": "Carrier transit",
                })
                long = stages.melt(id_vars="result", var_name="stage", value_name="days")
                long["days"] = long["days"].astype("float64")
                longest = long.dropna(subset=["days"])
                if not longest.empty:
                    fig = px.bar(
                        longest, x="stage", y="days", color="result", barmode="group",
                        title="Average Days in Each Delivery Stage",
                        labels={"stage": "Stage", "days": "Days", "result": ""},
                        color_discrete_map={"On time": charts.EMERALD, "Late": charts.CRIMSON},
                        text_auto=".1f",
                    )
                    fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
                    charts.style_fig(fig, height=340)
                    st.plotly_chart(fig, width="stretch")
                else:
                    theme.insight("No stage timestamps available for this selection.", tone="slate", icon="info")

        st.subheader("Promised Delivery Window vs Actual Late Rate")
        bb = results.get("buffer_buckets")
        if bb is not None and not bb.empty:
            bb_idx = bb.set_index("buffer_bucket")
            ordered = [b for b in config.BUFFER_BUCKETS if b in bb_idx.index]
            bb_plot = bb_idx.loc[ordered].reset_index()
            with st.container(border=True):
                fig = make_subplots(specs=[[{"secondary_y": True}]])
                fig.add_bar(
                    x=bb_plot["buffer_bucket"], y=bb_plot["late_pct"], name="Late %",
                    marker=dict(color=charts.CRIMSON, cornerradius=4),
                    text=[f"{v:.1f}%" for v in bb_plot["late_pct"]],
                    textposition="outside",
                    customdata=bb_plot[["orders", "avg_promised", "avg_actual"]].to_numpy(),
                    hovertemplate=(
                        "<b>Promised window: %{x} days</b><br>"
                        "Late: %{y:.1f}%<br>"
                        "Orders: %{customdata[0]:,.0f}<br>"
                        "Avg promised: %{customdata[1]:.1f}d · Avg actual: %{customdata[2]:.1f}d<extra></extra>"
                    ),
                )
                fig.add_trace(
                    go.Scatter(
                        x=bb_plot["buffer_bucket"], y=bb_plot["orders"], name="Orders",
                        mode="lines+markers",
                        line=dict(color=charts.CYAN, width=2.5),
                        marker=dict(size=8, color=charts.CYAN),
                        hovertemplate="<b>%{x} days</b><br>Orders: %{y:,.0f}<extra></extra>",
                    ),
                    secondary_y=True,
                )
                fig.update_layout(title="Late % by Promised Delivery Window (calendar days from purchase)")
                fig.update_xaxes(title="Promised days window", type="category")
                fig.update_yaxes(title="Late (%)", secondary_y=False, rangemode="tozero")
                fig.update_yaxes(title="Orders", secondary_y=True, showgrid=False, rangemode="tozero")
                charts.style_fig(fig, height=340)
                st.plotly_chart(fig, width="stretch")
            top_bb = bb_plot.loc[bb_plot["late_pct"].idxmax()]
            theme.insight(
                f"Tightest/riskiest promised window here: '{top_bb['buffer_bucket']}' days "
                f"({top_bb['late_pct']:.1f}% late across {int(top_bb['orders']):,} orders; "
                f"avg actual delivery {metrics.fmt(top_bb['avg_actual'], 'days')}).",
                tone="blue",
                icon="clock",
            )
            with st.expander("View promised-window table"):
                charts.table(bb_plot.round(1), "buffer_buckets", column_config=charts.late_table_config(bb_plot))
        else:
            theme.insight("No promised-window data available for this selection.", tone="slate", icon="info")
