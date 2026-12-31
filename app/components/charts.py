"""Shared chart and table helpers. Branded, colour-blind safe, edge-case resilient."""
import json

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components import theme
from src import config, metrics

BLUE, ORANGE, TEAL, CORAL, SLATE = (
    theme.BLUE, theme.ORANGE, theme.TEAL, theme.CORAL, theme.SLATE,
)


def style_fig(fig, height=340, legend_top=True):
    """Apply consistent Logistics Control Tower styling to any Plotly figure."""
    legend = (
        dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, title_text="")
        if legend_top else dict(title_text="")
    )
    fig.update_layout(
        height=height,
        template="plotly_white",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color=theme.TEXT, size=12),
        title=dict(font=dict(size=15, color=theme.NAVY), x=0, xanchor="left", pad=dict(b=6)),
        margin=dict(l=12, r=14, t=54, b=16),
        legend=legend,
        hoverlabel=dict(bgcolor=theme.NAVY, font_size=12, font_color="#FFFFFF", bordercolor=theme.NAVY),
    )
    fig.update_xaxes(showgrid=False, linecolor=theme.BORDER, tickfont=dict(color="#334155"))
    fig.update_yaxes(gridcolor="#E8EDF3", zerolinecolor=theme.BORDER, tickfont=dict(color="#334155"))
    return fig


def bar(frame, x, y, title, x_label, y_label, fmt=".1f", color=ORANGE, height=330, **kwargs):
    if frame is None or frame.empty:
        theme.insight(f"No data available for '{title}'.", tone="slate", icon="ℹ️")
        return
    fig = px.bar(
        frame, x=x, y=y, title=title,
        labels={x: x_label, y: y_label},
        text_auto=fmt,
        color_discrete_sequence=[color, BLUE],
        **kwargs,
    )
    fig.update_traces(marker_cornerradius=6, textposition="outside", cliponaxis=False)
    style_fig(fig, height=height)
    st.plotly_chart(fig, width="stretch")


def donut_on_time(on_time_pct, late_pct, late_orders, total_orders):
    """On-time vs Late donut gauge handling 0%, 100%, and NaN cleanly."""
    if not total_orders or on_time_pct is None or late_pct is None:
        theme.insight("No order split available for this selection.", tone="slate", icon="ℹ️")
        return
    on_orders = max(0, int(total_orders) - int(late_orders))
    fig = go.Figure(go.Pie(
        labels=["On time / Early", "Late"],
        values=[on_orders, int(late_orders)],
        hole=0.68,
        sort=False,
        direction="clockwise",
        marker=dict(colors=[TEAL, ORANGE], line=dict(color="#FFFFFF", width=3)),
        textinfo="none",
        hovertemplate="<b>%{label}</b><br>%{value:,} orders (%{percent})<extra></extra>",
    ))
    fig.add_annotation(
        text=f"<b style='font-size:26px;color:{theme.NAVY}'>{on_time_pct:.1f}%</b>"
             f"<br><span style='font-size:11px;color:{theme.MUTED}'>ON TIME</span>",
        x=0.5, y=0.5, showarrow=False, align="center",
    )
    fig.update_layout(title="On-Time vs Late Split")
    style_fig(fig, height=330)
    fig.update_layout(
        showlegend=True,
        legend=dict(orientation="h", yanchor="top", y=-0.04, xanchor="center", x=0.5),
        margin=dict(l=12, r=12, t=50, b=34),
    )
    st.plotly_chart(fig, width="stretch")


@st.cache_data(show_spinner=False)
def _load_brazil_geojson(path_str, modified):
    with open(path_str, "r", encoding="utf-8") as fh:
        return json.load(fh)


def brazil_map(frame, state_col, title, height=430):
    """Offline Brazil choropleth map. Returns False gracefully if GeoJSON or data is unavailable."""
    if frame is None or frame.empty or not config.GEOJSON_PATH.is_file():
        return False
    valid_codes = set(config.BRAZIL_STATE_NAMES) - {"Unknown"}
    plot_df = frame[frame[state_col].isin(valid_codes)].copy()
    if plot_df.empty:
        return False
    try:
        modified = config.GEOJSON_PATH.stat().st_mtime
        geojson = _load_brazil_geojson(str(config.GEOJSON_PATH), modified)
    except Exception:
        return False

    plot_df["state_name"] = plot_df[state_col].map(lambda c: config.BRAZIL_STATE_NAMES.get(c, c))
    max_pct = max(1.0, float(plot_df["late_pct"].max())) if plot_df["late_pct"].notna().any() else 1.0
    fig = px.choropleth(
        plot_df,
        geojson=geojson,
        locations=state_col,
        featureidkey="id",
        color="late_pct",
        range_color=[0.0, max_pct],
        color_continuous_scale=[[0.0, "#E0F2FE"], [0.35, "#38BDF8"], [0.65, BLUE], [1.0, ORANGE]],
        hover_name="state_name",
        custom_data=[state_col, "orders", "late_orders", "late_pct"],
        title=title,
        labels={"late_pct": "Late %"},
    )
    fig.update_traces(
        marker_line_color="#FFFFFF",
        marker_line_width=1.0,
        hovertemplate=(
            "<b>%{hovertext} (%{customdata[0]})</b><br>"
            "Late: %{customdata[3]:.1f}%<br>"
            "Late orders: %{customdata[2]:,.0f}<br>"
            "Total orders: %{customdata[1]:,.0f}<extra></extra>"
        ),
    )
    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="rgba(0,0,0,0)",
    )
    style_fig(fig, height=height, legend_top=False)
    fig.update_layout(
        margin=dict(l=0, r=0, t=48, b=4),
        coloraxis_colorbar=dict(title="Late %", thickness=12, len=0.72),
    )
    st.plotly_chart(fig, width="stretch")
    return True


def late_table_config(frame):
    """Add progress bar for late_pct and crisp formatting on ranking tables."""
    cfg = {}
    if "late_pct" in frame.columns:
        max_pct = float(frame["late_pct"].max()) if not frame.empty and frame["late_pct"].notna().any() else 100.0
        cfg["late_pct"] = st.column_config.ProgressColumn(
            "Late %",
            format="%.1f%%",
            min_value=0.0,
            max_value=max(10.0, min(100.0, round(max_pct + 5.0, 0))),
        )
    if "orders" in frame.columns:
        cfg["orders"] = st.column_config.NumberColumn("Orders", format="%d")
    if "late_orders" in frame.columns:
        cfg["late_orders"] = st.column_config.NumberColumn("Late Orders", format="%d")
    return cfg


def table(frame, name, column_config=None):
    st.dataframe(frame, width="stretch", hide_index=True, column_config=column_config)
    st.download_button(
        "⬇ Download CSV",
        metrics.safe_csv(frame),
        f"{name}.csv",
        "text/csv",
        key=f"dl_{name}",
    )


def worst(frame, column, noun):
    """Plain takeaway for a ranking (safe on empty frames)."""
    if frame is None or frame.empty:
        return f"No {noun} meets the minimum orders threshold."
    if frame.iloc[0]["late_pct"] == 0:
        return f"No {noun} shown here has late orders."
    top = frame.iloc[0]
    return (f"{top[column]} has the highest late share: {top['late_pct']:.1f}% "
            f"across {int(top['orders']):,} orders ({int(top['late_orders']):,} late).")
