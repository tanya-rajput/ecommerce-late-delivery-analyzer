import plotly.graph_objects as go
import streamlit as st

from app.components import charts, theme
from src import metrics

quality = st.session_state["quality"]
st.title("Data Quality")
theme.hero_meta(
    "Full audit of the raw dataset before analysis — filters do not apply on this page.",
    [("WHOLE DATASET", "live")],
)

warnings = quality[quality["section"].str.startswith("Warning: ")]
for message in warnings["section"]:
    st.warning(message.removeprefix("Warning: "))

totals = quality[quality["section"] == "Totals"].set_index("name")["value"]
all_orders = int(totals["All orders"]) if "All orders" in totals else 0
eligible_orders = int(totals["Eligible orders"]) if "Eligible orders" in totals else 0
excluded = max(0, all_orders - eligible_orders)
elig_pct = (100.0 * eligible_orders / all_orders) if all_orders else 0.0

flags_df = quality[quality["section"] == "Flags"]
extreme_row = flags_df[flags_df["name"].astype(str).str.startswith("Delays over")] if not flags_df.empty else flags_df
extreme_count = int(extreme_row["value"].iloc[0]) if not extreme_row.empty else 0

theme.kpi_grid([
    ("Raw total orders", f"{all_orders:,}", "Loaded from Olist orders CSV", "blue", "📥"),
    ("Eligible orders", f"{eligible_orders:,}", f"{elig_pct:.1f}% passed all checks", "teal", "✅"),
    ("Excluded orders", f"{excluded:,}", "Each counted under 1 reason", "orange", "🧹"),
    ("Extreme delays (>30d)", f"{extreme_count:,}", "Flagged for inspection", "coral", "🚩"),
], cols=4)

funnel_df = metrics.quality_funnel(quality)
if not funnel_df.empty:
    with st.container(border=True):
        fig = go.Figure(go.Funnel(
            y=funnel_df["stage"],
            x=funnel_df["orders"],
            textinfo="value+percent initial",
            marker=dict(color=[charts.BLUE] + ["#38BDF8"] * max(0, len(funnel_df) - 2) + [charts.TEAL]),
            connector=dict(line=dict(color="#CBD5E1", width=1.5)),
        ))
        fig.update_layout(title="Order Cleaning Funnel (Raw → Eligible)")
        charts.style_fig(fig, height=max(300, 52 * len(funnel_df)), legend_top=False)
        st.plotly_chart(fig, width="stretch")

clean_q = quality.drop(warnings.index)
sections = list(clean_q.groupby("section", sort=False))
left_col, right_col = st.columns(2, gap="medium")
for index, (section, group) in enumerate(sections):
    target = left_col if index % 2 == 0 else right_col
    with target:
        with st.container(border=True):
            st.subheader(section)
            charts.table(group[["name", "value"]], f"quality_{index}")
