import plotly.express as px
import streamlit as st

from app.components import charts, theme
from app.components.kpi_cards import show_kpis
from src import config, metrics

results = st.session_state["results"]
k = metrics.kpis(results)
first, last = st.session_state.get("date_span", (None, None))
n_filters = st.session_state.get("active_filters", 0)

st.title("Late Delivery Overview")
badges = [("● LIVE SNAPSHOT", "live")]
if first and last:
    badges.append((f"📅 {first} → {last}", ""))
badges.append((f"🔎 {n_filters} filter{'s' if n_filters != 1 else ''} active", "filter" if n_filters else ""))
theme.hero_meta("How often orders arrive late, where delays build up, and what to fix first.", badges)

show_kpis(k)

col_left, col_right = st.columns([1.0, 1.55], gap="medium")
with col_left:
    with st.container(border=True):
        charts.donut_on_time(k.get("on_time_pct"), k.get("late_pct"), k.get("late_orders", 0), k.get("orders", 0))

with col_right:
    with st.container(border=True):
        buckets = (
            results["buckets"]
            .set_index("delay_bucket")
            .reindex(config.BUCKETS, fill_value=0)
            .reset_index()
        )
        color_map = {
            "On time/Early": charts.TEAL,
            "1-3": "#60A5FA",
            "4-7": charts.BLUE,
            "8-14": charts.ORANGE,
            "15+": charts.CORAL,
        }
        fig = px.bar(
            buckets, x="delay_bucket", y="orders",
            title="Orders by Delay Group",
            labels={"delay_bucket": "Days late", "orders": "Orders"},
            color="delay_bucket",
            color_discrete_map=color_map,
            text_auto=",.0f",
        )
        fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
        fig.update_layout(showlegend=False)
        charts.style_fig(fig, height=330, legend_top=False)
        st.plotly_chart(fig, width="stretch")

theme.insight(
    f"{int(k['late_orders']):,} of {int(k['orders']):,} eligible orders ({metrics.fmt(k['late_pct'], 'pct')}) "
    "arrived after the promised calendar day.",
    tone="orange" if k["late_orders"] else "teal",
    icon="🎯",
)

st.subheader("Delivery Journey Stages")
bottleneck = metrics.stage_bottleneck(results)
theme.pipeline_strip(results.get("stages"), bottleneck)

buffer_df = results.get("buffer_by_result")
if buffer_df is not None and not buffer_df.empty:
    parts = []
    for row in buffer_df.itertuples():
        if row.avg_promised is not None and row.avg_actual is not None:
            parts.append(
                f"{row.result}: promised {row.avg_promised:.1f}d vs actual {row.avg_actual:.1f}d"
            )
    if parts:
        theme.insight("Promised vs actual calendar days — " + "  |  ".join(parts) + ".", tone="blue", icon="📆")

st.subheader("Recommended Actions")
theme.action_cards(metrics.recommendations(results))
st.caption("These actions reflect patterns in historical data. They do not prove cause.")
