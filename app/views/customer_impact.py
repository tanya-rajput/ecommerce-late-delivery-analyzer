import pandas as pd
import plotly.express as px
import streamlit as st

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
    page_title="Customer Impact",
)

with main_col:
    theme.hero_meta(
        "Compare review scores, 1★–5★ ratings, and repeat purchases across on-time vs late deliveries.",
        [("Correlation ≠ Cause", "")],
    )

    if int(k.get("orders") or 0) == 0:
        theme.empty_state()
    else:
        by_result = results["review_by_result"]
        indexed_rev = by_result.set_index("result") if not by_result.empty else pd.DataFrame()

        def _rev(res, col):
            if res not in indexed_rev.index:
                return None
            val = indexed_rev.loc[res, col]
            return None if pd.isna(val) else float(val)

        on_score, late_score = _rev("On time", "avg_score"), _rev("Late", "avg_score")
        score_drop = (on_score - late_score) if (on_score is not None and late_score is not None) else None

        repeats = results.get("repeat_customers")
        idx_rep = repeats.set_index("first_result") if repeats is not None and not repeats.empty else pd.DataFrame()

        def _rep(res, col):
            if res not in idx_rep.index:
                return None
            val = idx_rep.loc[res, col]
            return None if pd.isna(val) else float(val)

        on_rep, late_rep = _rep("On time", "repeat_pct"), _rep("Late", "repeat_pct")
        rep_gap = (f"{on_rep - late_rep:+.1f} pp" if (on_rep is not None and late_rep is not None) else "n/a")

        theme.kpi_grid([
            ("On-time avg review", f"{on_score:.2f} / 5" if on_score is not None else "n/a",
             f"{int(_rev('On time', 'reviewed_orders') or 0):,} reviewed orders", "teal", "star"),
            ("Late avg review", f"{late_score:.2f} / 5" if late_score is not None else "n/a",
             f"{int(_rev('Late', 'reviewed_orders') or 0):,} reviewed orders", "coral", "alert"),
            ("Review score gap", f"-{score_drop:.2f}" if score_drop is not None else "n/a",
             "On-time minus late stars", "coral" if (score_drop and score_drop > 0) else "slate", "trend_down"),
            ("Repeat rate diff", rep_gap,
             "On-time vs late 1st order", "blue", "repeat"),
        ], cols=4)

        theme.insight(
            "This page shows links in historical data between lateness, review scores, and repeat purchases. "
            "It does not prove that lateness alone caused them.",
            tone="blue",
            icon="info",
        )

        if by_result["reviewed_orders"].sum() == 0:
            theme.empty_state("No review scores available", "None of the selected orders have a valid 1–5 review score.")
        else:
            col1, col2 = st.columns([1.0, 1.35], gap="medium")
            with col1:
                with st.container(border=True):
                    fig = px.bar(
                        by_result, x="result", y="avg_score",
                        color="result",
                        color_discrete_map={"On time": charts.EMERALD, "Late": charts.CRIMSON},
                        title="Average Review Score: On Time vs Late",
                        labels={"result": "", "avg_score": "Score (1–5)"},
                        text_auto=".2f",
                        hover_data={"reviewed_orders": ":,"},
                    )
                    fig.update_traces(marker_cornerradius=8, textposition="outside", cliponaxis=False)
                    fig.update_yaxes(range=[0, 5.55])
                    fig.update_layout(showlegend=False)
                    charts.style_fig(fig, height=340, legend_top=False)
                    st.plotly_chart(fig, width="stretch")

            with col2:
                with st.container(border=True):
                    dist = results.get("review_dist")
                    if dist is not None and not dist.empty:
                        dist = dist.copy()
                        totals = dist.groupby("result")["orders"].transform("sum")
                        dist["share"] = 100.0 * dist["orders"] / totals
                        dist["stars"] = dist["score"].astype(int).astype(str) + "★"
                        star_order = ["1★", "2★", "3★", "4★", "5★"]
                        star_colors = {
                            "1★": charts.CRIMSON,
                            "2★": charts.AMBER,
                            "3★": "#8B949E",
                            "4★": charts.CYAN,
                            "5★": charts.EMERALD,
                        }
                        fig = px.bar(
                            dist, x="share", y="result", color="stars",
                            orientation="h",
                            category_orders={"stars": star_order},
                            color_discrete_map=star_colors,
                            title="Star Rating Distribution (1★ to 5★ Share)",
                            labels={"share": "Share of reviewed orders (%)", "result": "", "stars": "Rating"},
                            hover_data={"orders": ":,"},
                            text=dist["share"].map(lambda v: f"{v:.0f}%" if v >= 8 else ""),
                        )
                        fig.update_layout(barmode="stack", xaxis=dict(range=[0, 100]))
                        charts.style_fig(fig, height=340)
                        st.plotly_chart(fig, width="stretch")
                    else:
                        theme.insight("No star breakdown available.", tone="slate", icon="info")

            by_bucket = results["review_by_bucket"].set_index("delay_bucket")
            by_bucket = by_bucket.reindex(config.BUCKETS).dropna(subset=["orders"]).reset_index()
            with st.container(border=True):
                color_map = {
                    "On time/Early": charts.EMERALD,
                    "1-3": charts.CYAN,
                    "4-7": charts.BLUE,
                    "8-14": charts.AMBER,
                    "15+": charts.CRIMSON,
                }
                fig = px.bar(
                    by_bucket, x="delay_bucket", y="avg_score",
                    color="delay_bucket", color_discrete_map=color_map,
                    title="Average Review Score by Delay Group",
                    labels={"delay_bucket": "Days late", "avg_score": "Score (1–5)"},
                    text_auto=".2f",
                    hover_data={"reviewed_orders": ":,"},
                )
                fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
                fig.update_yaxes(range=[0, 5.55])
                fig.update_layout(showlegend=False)
                charts.style_fig(fig, height=330, legend_top=False)
                st.plotly_chart(fig, width="stretch")

            low = by_bucket.dropna(subset=["avg_score"])
            if not low.empty:
                row = low.loc[low["avg_score"].idxmin()]
                theme.insight(
                    f"Lowest average rating is in '{row['delay_bucket']}' "
                    f"({row['avg_score']:.2f}/5 across {int(row['reviewed_orders']):,} reviewed orders).",
                    tone="coral",
                    icon="star",
                )
            with st.expander("View review tables"):
                charts.table(by_result.round(2), "review_by_result")
                charts.table(by_bucket.round(2), "review_by_bucket")

        st.subheader("Repeat Purchase Rate (First Order Outcome)")
        if repeats is None or repeats.empty:
            theme.insight("No customer IDs available to compute repeat purchases.", tone="slate", icon="info")
        else:
            with st.container(border=True):
                fig = px.bar(
                    repeats, x="first_result", y="repeat_pct",
                    color="first_result",
                    color_discrete_map={"On time": charts.EMERALD, "Late": charts.CRIMSON},
                    title="Customers Who Ordered Again (by First Order Delivery)",
                    labels={"first_result": "First order result", "repeat_pct": "Repeat customers (%)"},
                    text_auto=".1f",
                    hover_data={"customers": ":,", "repeat_customers": ":,"},
                )
                fig.update_traces(marker_cornerradius=8, textposition="outside", cliponaxis=False)
                max_rep = float(repeats["repeat_pct"].max()) if repeats["repeat_pct"].notna().any() else 0.0
                fig.update_yaxes(range=[0, max(5.0, max_rep * 1.28)])
                fig.update_layout(showlegend=False)
                charts.style_fig(fig, height=320, legend_top=False)
                st.plotly_chart(fig, width="stretch")
            if on_rep is not None and late_rep is not None:
                theme.insight(
                    f"Within the current filters, {on_rep:.1f}% of customers whose first order arrived on time "
                    f"placed another order, vs {late_rep:.1f}% after a late first order.",
                    tone="blue",
                    icon="repeat",
                )
            else:
                theme.insight("Only one delivery outcome exists in this selection — widen filters to compare repeat rates.",
                              tone="slate", icon="info")
            st.caption("Computed using `customer_unique_id` inside the selected filters. Same-day ties broken by order ID.")
            with st.expander("View repeat-customer table"):
                charts.table(repeats.round(2), "repeat_customers")
