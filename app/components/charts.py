"""Shared chart and table helpers. Dark Obsidian Control Tower palette, edge-case resilient."""
import html
import json

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.components import theme
from src import config, metrics

BLUE = theme.BLUE
ORANGE = theme.ORANGE
TEAL = theme.TEAL
CORAL = theme.CORAL
SLATE = theme.SLATE
EMERALD = theme.EMERALD
CRIMSON = theme.CRIMSON
ROSE = theme.ROSE
CYAN = theme.CYAN
PURPLE = theme.PURPLE
AMBER = theme.AMBER

STATE_NAMES = getattr(config, "STATE_NAMES", config.BRAZIL_STATE_NAMES)


def disambiguate_seller_ids(values, prefix_len=8):
    """Shorten seller IDs while guaranteeing uniqueness when 8-char prefixes collide."""
    raw = [str(v) for v in values]
    unique_ids = list(dict.fromkeys(raw))
    short_by_id = {
        uid: (uid[:prefix_len] + "…" if len(uid) > prefix_len + 4 else uid)
        for uid in unique_ids
    }
    counts = {}
    for s in short_by_id.values():
        counts[s] = counts.get(s, 0) + 1
    seen = {}
    mapping = {}
    for uid in unique_ids:
        short = short_by_id[uid]
        if counts[short] > 1:
            seen[short] = seen.get(short, 0) + 1
            mapping[uid] = f"{short} ({seen[short]})"
        else:
            mapping[uid] = short
    return [mapping[v] for v in raw]


def style_fig(fig, height=340, legend_top=True):
    """Apply consistent Dark Obsidian Control Tower styling to any Plotly figure."""
    legend = (
        dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            title_text="",
            font=dict(color="#CBD5E1", size=11),
        )
        if legend_top
        else dict(title_text="", font=dict(color="#CBD5E1", size=11))
    )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color="#E6EDF3", size=12),
        title=dict(font=dict(size=13.5, color="#F0F6FC"), x=0, xanchor="left", pad=dict(b=6)),
        margin=dict(l=12, r=14, t=48, b=16),
        legend=legend,
        hoverlabel=dict(bgcolor="#151920", font_size=12, font_color="#F0F6FC", bordercolor="#30363D"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#21262D", tickfont=dict(color="#8B949E"))
    fig.update_yaxes(gridcolor="#1C2128", zerolinecolor="#21262D", tickfont=dict(color="#8B949E"))
    return fig


def _empty_dark_fig(message, height=200, bgcolor="rgba(0,0,0,0)"):
    fig = go.Figure()
    fig.add_annotation(
        text=html.escape(str(message)),
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        showarrow=False,
        font=dict(size=12, color="#64748B", family="Inter, sans-serif"),
    )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor=bgcolor,
        plot_bgcolor=bgcolor,
        margin=dict(l=8, r=8, t=8, b=8),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def bar(frame, x, y, title, x_label, y_label, fmt=".1f", color=ORANGE, height=330, **kwargs):
    if frame is None or frame.empty:
        theme.insight(f"No data available for '{title}'.", tone="slate", icon="info")
        return
    plot_df = frame.copy()
    if x == "seller_id" and "seller_id" in plot_df.columns:
        plot_df[x] = disambiguate_seller_ids(plot_df[x])
    if y == "seller_id" and "seller_id" in plot_df.columns:
        plot_df[y] = disambiguate_seller_ids(plot_df[y])
    fig = px.bar(
        plot_df,
        x=x,
        y=y,
        title=title,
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
        theme.insight("No order split available for this selection.", tone="slate", icon="info")
        return
    on_orders = max(0, int(total_orders) - int(late_orders))
    fig = go.Figure(
        go.Pie(
            labels=["On time / Early", "Late"],
            values=[on_orders, int(late_orders)],
            hole=0.68,
            sort=False,
            direction="clockwise",
            marker=dict(colors=[EMERALD, CRIMSON], line=dict(color=theme.BG_PANEL, width=3)),
            textinfo="none",
            hovertemplate="<b>%{label}</b><br>%{value:,} orders (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(
        text=f"<b style='font-size:26px;color:#F8FAFC'>{on_time_pct:.1f}%</b>"
        f"<br><span style='font-size:11px;color:#94A3B8'>ON TIME</span>",
        x=0.5,
        y=0.5,
        showarrow=False,
        align="center",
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


@st.cache_data(show_spinner=False)
def _load_geo_bundle(path_str, modified):
    """Cache parsed GeoJSON together with precomputed centroids and bounds for fast clicks."""
    geojson = _load_brazil_geojson(path_str, modified)
    if not isinstance(geojson, dict) or not geojson.get("features"):
        return None, {}, None
    return geojson, geojson_centroids(geojson), _geojson_bounds(geojson)


def _ring_centroid(ring):
    pts = [(float(p[0]), float(p[1])) for p in ring if isinstance(p, (list, tuple)) and len(p) >= 2]
    if not pts:
        return None
    if len(pts) < 3:
        lon = sum(p[0] for p in pts) / len(pts)
        lat = sum(p[1] for p in pts) / len(pts)
        return (lat, lon)
    area2 = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        cross = x0 * y1 - x1 * y0
        area2 += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    if abs(area2) > 1e-9:
        return (cy / (3.0 * area2), cx / (3.0 * area2))
    lon = sum(p[0] for p in pts) / len(pts)
    lat = sum(p[1] for p in pts) / len(pts)
    return (lat, lon)


def _ring_bbox_area(ring):
    pts = [(float(p[0]), float(p[1])) for p in ring if isinstance(p, (list, tuple)) and len(p) >= 2]
    if not pts:
        return -1.0
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (max(xs) - min(xs)) * (max(ys) - min(ys))


def _geojson_bounds(geojson):
    """Compute (min_lat, max_lat, min_lon, max_lon) dynamically from Polygon/MultiPolygon rings."""
    min_lon = float("inf")
    max_lon = float("-inf")
    min_lat = float("inf")
    max_lat = float("-inf")
    for feat in (geojson or {}).get("features", []):
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        rings = []
        if gtype == "Polygon":
            rings = coords
        elif gtype == "MultiPolygon":
            for poly in coords:
                rings.extend(poly or [])
        for ring in rings:
            for pt in ring or []:
                if isinstance(pt, (list, tuple)) and len(pt) >= 2:
                    lon, lat = float(pt[0]), float(pt[1])
                    if lon < min_lon:
                        min_lon = lon
                    if lon > max_lon:
                        max_lon = lon
                    if lat < min_lat:
                        min_lat = lat
                    if lat > max_lat:
                        max_lat = lat
    if min_lon == float("inf") or min_lat == float("inf"):
        return None
    return (min_lat, max_lat, min_lon, max_lon)


def geojson_centroids(geojson):
    """Extract {feature_id: (lat, lon)} supporting Polygon and MultiPolygon GeoJSON features."""
    centroids = {}
    for feat in (geojson or {}).get("features", []):
        fid = feat.get("id") or (feat.get("properties") or {}).get("sigla")
        if not fid:
            continue
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        ring = None
        if gtype == "Polygon" and coords:
            ring = coords[0]
        elif gtype == "MultiPolygon" and coords:
            candidates = [poly[0] for poly in coords if poly and poly[0]]
            if candidates:
                ring = max(candidates, key=_ring_bbox_area)
        if ring:
            center = _ring_centroid(ring)
            if center is not None:
                centroids[str(fid)] = center
    return centroids


def brazil_map(frame, state_col, title, height=430):
    """Offline regional choropleth map. Returns False gracefully if GeoJSON or data is unavailable."""
    if frame is None or frame.empty or not config.GEOJSON_PATH.is_file():
        return False
    valid_codes = set(STATE_NAMES) - {"Unknown"}
    plot_df = frame[frame[state_col].isin(valid_codes)].copy()
    if plot_df.empty:
        return False
    try:
        modified = config.GEOJSON_PATH.stat().st_mtime
        geojson = _load_brazil_geojson(str(config.GEOJSON_PATH), modified)
        if not isinstance(geojson, dict) or not geojson.get("features"):
            return False
    except Exception:
        return False

    plot_df["state_name"] = plot_df[state_col].map(lambda c: html.escape(str(STATE_NAMES.get(c, c))))
    max_pct = max(1.0, float(plot_df["late_pct"].max())) if plot_df["late_pct"].notna().any() else 1.0
    fig = px.choropleth(
        plot_df,
        geojson=geojson,
        locations=state_col,
        featureidkey="id",
        color="late_pct",
        range_color=[0.0, max_pct],
        color_continuous_scale=[[0.0, "#151920"], [0.35, "#1F3A52"], [0.7, AMBER], [1.0, CRIMSON]],
        hover_name="state_name",
        custom_data=[state_col, "orders", "late_orders", "late_pct"],
        title=title,
        labels={"late_pct": "Late %"},
    )
    fig.update_traces(
        marker_line_color="#262C36",
        marker_line_width=0.9,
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
        bgcolor="#0B0D10",
    )
    style_fig(fig, height=height, legend_top=False)
    fig.update_layout(
        margin=dict(l=0, r=0, t=46, b=4),
        coloraxis_colorbar=dict(title="Late %", thickness=10, len=0.72, tickfont=dict(color="#8B949E")),
    )
    st.plotly_chart(fig, width="stretch")
    return True


def stepped_sparkline(monthly_df, late_pct, height=78):
    """Zone 1 stepped sparkline (`hv`), handling 0-row, 1-row, and NaN gaps cleanly."""
    if monthly_df is None or monthly_df.empty:
        fig = _empty_dark_fig("No trend data", height=height)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    plot_df = monthly_df.copy()
    if "month" in plot_df.columns:
        plot_df = plot_df.sort_values("month")
    y_col = "late_pct" if "late_pct" in plot_df.columns else "orders"
    y_vals = pd.to_numeric(plot_df[y_col], errors="coerce").fillna(0.0).tolist()
    x_vals = plot_df["month"].astype(str).tolist() if "month" in plot_df.columns else list(range(len(y_vals)))

    is_healthy = late_pct is None or pd.isna(late_pct) or float(late_pct) <= 10.0
    line_color = EMERALD if is_healthy else CRIMSON
    fill_color = "rgba(34, 197, 94, 0.14)" if is_healthy else "rgba(239, 68, 68, 0.16)"
    mode = "lines+markers" if len(x_vals) == 1 else "lines"

    fig = go.Figure(
        go.Scatter(
            x=x_vals,
            y=y_vals,
            mode=mode,
            line=dict(shape="hv", color=line_color, width=2),
            marker=dict(size=7, color=line_color, line=dict(color="#0B0E14", width=1.5)),
            fill="tozeroy",
            fillcolor=fill_color,
            hovertemplate="<b>%{x}</b><br>Late: %{y:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=2, r=2, t=4, b=4),
        showlegend=False,
        hoverlabel=dict(bgcolor="#10141D", font_size=11, font_color="#F8FAFC", bordercolor="#283142"),
        xaxis=dict(visible=False, type="category"),
        yaxis=dict(visible=False, rangemode="tozero"),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return fig


def _control_tower_map_fallback(state_df, routes_df, node_focus, height):
    """Dark non-geo telemetry fallback when GeoJSON is unavailable or corrupt."""
    if state_df is not None and not state_df.empty:
        col = next((c for c in [node_focus, "state", "customer_state", "seller_state"] if c in state_df.columns), None)
        if col:
            top = state_df.sort_values(["late_pct", "orders"], ascending=[False, False]).head(10).iloc[::-1]
            colors = [PURPLE if float(v or 0) >= 10 else CYAN for v in top["late_pct"]]
            fig = go.Figure(
                go.Bar(
                    x=top["late_pct"],
                    y=top[col].astype(str),
                    orientation="h",
                    marker=dict(color=colors, cornerradius=4),
                    text=[f"{float(v or 0):.1f}%" for v in top["late_pct"]],
                    textposition="outside",
                    customdata=top[["orders", "late_orders"]].to_numpy(),
                    hovertemplate="<b>%{y}</b><br>Late: %{x:.1f}%<br>Orders: %{customdata[0]:,.0f}<br>Late orders: %{customdata[1]:,.0f}<extra></extra>",
                )
            )
            fig.update_layout(title="State Telemetry (Geospatial boundaries unavailable)")
            style_fig(fig, height=height, legend_top=False)
            fig.update_layout(paper_bgcolor="#07090D", plot_bgcolor="#07090D", margin=dict(l=46, r=24, t=42, b=20))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            return fig

    if routes_df is not None and not routes_df.empty:
        top_r = routes_df.head(10).iloc[::-1].copy()
        top_r["lane"] = top_r["seller_state"].astype(str) + " → " + top_r["customer_state"].astype(str)
        colors = [ROSE if float(v or 0) >= 10 else EMERALD for v in top_r["late_pct"]]
        fig = go.Figure(
            go.Bar(
                x=top_r["late_pct"],
                y=top_r["lane"],
                orientation="h",
                marker=dict(color=colors, cornerradius=4),
                text=[f"{float(v or 0):.1f}%" for v in top_r["late_pct"]],
                textposition="outside",
            )
        )
        fig.update_layout(title="Route Telemetry (Geospatial boundaries unavailable)")
        style_fig(fig, height=height, legend_top=False)
        fig.update_layout(paper_bgcolor="#07090D", plot_bgcolor="#07090D", margin=dict(l=72, r=24, t=42, b=20))
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    fig = _empty_dark_fig("No geospatial telemetry matches the current filters", height=height, bgcolor="#07090D")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return fig


def control_tower_map(
    state_df,
    routes_df,
    view_mode="route_network",
    node_focus="customer_state",
    selected_route=None,
    selected_state=None,
    height=385,
):
    """Zone 2 dark obsidian geospatial network & choropleth map. Zero country-specific text."""
    mode_norm = str(view_mode or "route_network").lower().replace(" ", "_")
    focus_norm = str(node_focus or "customer_state").lower().replace(" ", "_")

    geojson, centroids, bounds = None, {}, None
    if config.GEOJSON_PATH.is_file():
        try:
            modified = config.GEOJSON_PATH.stat().st_mtime
            geojson, centroids, bounds = _load_geo_bundle(str(config.GEOJSON_PATH), modified)
        except Exception:
            geojson, centroids, bounds = None, {}, None

    if geojson is None or not centroids:
        return _control_tower_map_fallback(state_df, routes_df, focus_norm, height)

    all_ids = list(centroids.keys())
    state_col = None
    if state_df is not None and not state_df.empty:
        state_col = next((c for c in [focus_norm, "state", "customer_state", "seller_state"] if c in state_df.columns), None)

    mappable_states = pd.DataFrame()
    if state_df is not None and not state_df.empty and state_col:
        mappable_states = state_df[state_df[state_col].astype(str).isin(centroids)].copy()

    has_routes = routes_df is not None and not routes_df.empty
    if mappable_states.empty and not has_routes:
        fig = _empty_dark_fig("No geospatial activity matches the current filters", height=height, bgcolor="#0E1115")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    fig = go.Figure()

    # Base polygons — calm matte slate (Flightradar24 / Linear aesthetic)
    if mode_norm == "state_choropleth" and not mappable_states.empty:
        lookup = mappable_states.set_index(state_col).to_dict("index")
        z_vals = []
        hover_texts = []
        line_colors = []
        line_widths = []
        for sid in all_ids:
            row = lookup.get(sid)
            sname = html.escape(str(STATE_NAMES.get(sid, sid)))
            if row:
                pct = float(row.get("late_pct") or 0.0)
                ords = int(row.get("orders") or 0)
                late_o = int(row.get("late_orders") or 0)
                z_vals.append(pct)
                hover_texts.append(f"<b>{sname} ({sid})</b><br>Late: {pct:.1f}%<br>Orders: {ords:,}<br>Late: {late_o:,}")
            else:
                z_vals.append(0.0)
                hover_texts.append(f"<b>{sname} ({sid})</b><br>No orders in selection")
            is_sel = selected_state and str(selected_state) == sid
            line_colors.append(BLUE if is_sel else "#262C36")
            line_widths.append(1.8 if is_sel else 0.8)
        max_z = max(1.0, max(z_vals)) if z_vals else 1.0
        fig.add_trace(
            go.Choropleth(
                geojson=geojson,
                locations=all_ids,
                featureidkey="id",
                z=z_vals,
                zmin=0.0,
                zmax=max_z,
                colorscale=[[0.0, "#151920"], [0.35, "#1F3A52"], [0.7, AMBER], [1.0, CRIMSON]],
                showscale=False,
                text=hover_texts,
                hovertemplate="%{text}<extra></extra>",
                marker=dict(line=dict(color=line_colors, width=line_widths)),
            )
        )
    else:
        fig.add_trace(
            go.Choropleth(
                geojson=geojson,
                locations=all_ids,
                featureidkey="id",
                z=[1 if (selected_state and str(selected_state) == sid) else 0 for sid in all_ids],
                zmin=0,
                zmax=1,
                colorscale=[[0.0, "#14181F"], [1.0, "#1D2430"]],
                showscale=False,
                hoverinfo="skip",
                marker=dict(
                    line=dict(
                        color=[BLUE if (selected_state and str(selected_state) == sid) else "#262C36" for sid in all_ids],
                        width=[1.8 if (selected_state and str(selected_state) == sid) else 0.75 for sid in all_ids],
                    )
                ),
            )
        )

    # Dashed route arcs — restrained semantic crimson / emerald
    if has_routes:
        late_lons, late_lats = [], []
        ok_lons, ok_lats = [], []
        sel_pair = (str(selected_route[0]), str(selected_route[1])) if (selected_route and len(selected_route) == 2) else None
        for row in routes_df.head(40).itertuples():
            orig = str(getattr(row, "seller_state", ""))
            dest = str(getattr(row, "customer_state", ""))
            if orig not in centroids or dest not in centroids or orig == dest:
                continue
            lat1, lon1 = centroids[orig]
            lat2, lon2 = centroids[dest]
            late_pct_r = float(getattr(row, "late_pct", 0.0) or 0.0)
            late_ord_r = int(getattr(row, "late_orders", 0) or 0)
            if late_ord_r > 0 and late_pct_r >= 10.0:
                late_lons.extend([lon1, lon2, None])
                late_lats.extend([lat1, lat2, None])
            else:
                ok_lons.extend([lon1, lon2, None])
                ok_lats.extend([lat1, lat2, None])
        if ok_lons:
            fig.add_trace(
                go.Scattergeo(
                    lon=ok_lons,
                    lat=ok_lats,
                    mode="lines",
                    line=dict(width=0.95, color="rgba(63, 185, 80, 0.28)", dash="dot"),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        if late_lons:
            fig.add_trace(
                go.Scattergeo(
                    lon=late_lons,
                    lat=late_lats,
                    mode="lines",
                    line=dict(width=1.15, color="rgba(229, 83, 75, 0.50)", dash="dot"),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )
        if sel_pair and sel_pair[0] in centroids and sel_pair[1] in centroids:
            o_lat, o_lon = centroids[sel_pair[0]]
            d_lat, d_lon = centroids[sel_pair[1]]
            if sel_pair[0] != sel_pair[1]:
                fig.add_trace(
                    go.Scattergeo(
                        lon=[o_lon, d_lon],
                        lat=[o_lat, d_lat],
                        mode="lines+markers",
                        line=dict(width=2.2, color=CRIMSON),
                        marker=dict(size=9, color=[BLUE, CRIMSON], line=dict(color="#F0F6FC", width=1.4)),
                        hovertemplate=f"<b>Selected Route: {html.escape(sel_pair[0])} → {html.escape(sel_pair[1])}</b><extra></extra>",
                        showlegend=False,
                    )
                )

    # Single crisp semantic nodes (zero double-layer neon purple glow)
    if not mappable_states.empty:
        lats, lons, sizes, colors, border_cols, border_w, hovers = [], [], [], [], [], [], []
        max_orders = max(1, int(mappable_states["orders"].max()))
        for row in mappable_states.itertuples():
            code = str(getattr(row, state_col))
            if code not in centroids:
                continue
            lat, lon = centroids[code]
            ords = int(getattr(row, "orders", 0) or 0)
            late_o = int(getattr(row, "late_orders", 0) or 0)
            pct = float(getattr(row, "late_pct", 0.0) or 0.0)
            sname = html.escape(str(STATE_NAMES.get(code, code)))
            if pct >= 10.0:
                node_color = CRIMSON
            elif late_o > 0 and pct > 0:
                node_color = AMBER
            else:
                node_color = EMERALD
            is_sel = selected_state and str(selected_state) == code
            sz = 6.5 + 7.0 * (ords / max_orders) ** 0.5
            lats.append(lat)
            lons.append(lon)
            sizes.append(sz)
            colors.append(node_color)
            border_cols.append("#F0F6FC" if is_sel else "#0B0D10")
            border_w.append(2.0 if is_sel else 1.2)
            hovers.append(f"<b>{sname} ({code})</b><br>Orders: {ords:,}<br>Late: {pct:.1f}% ({late_o:,})")

        if lats:
            fig.add_trace(
                go.Scattergeo(
                    lon=lons,
                    lat=lats,
                    mode="markers",
                    marker=dict(
                        size=sizes,
                        color=colors,
                        opacity=0.92,
                        line=dict(color=border_cols, width=border_w),
                    ),
                    text=hovers,
                    hovertemplate="%{text}<extra></extra>",
                    showlegend=False,
                )
            )

    if bounds is None:
        bounds = _geojson_bounds(geojson)
    if bounds is not None:
        min_lat, max_lat, min_lon, max_lon = bounds
        lat_span = max(1.0, max_lat - min_lat)
        lon_span = max(1.0, max_lon - min_lon)
        lat_pad = lat_span * 0.10
        lon_pad = lon_span * 0.16
        fig.update_geos(
            lataxis=dict(range=[min_lat - lat_pad, max_lat + lat_pad]),
            lonaxis=dict(range=[min_lon - lon_pad, max_lon + lon_pad]),
            center=dict(lat=(min_lat + max_lat) / 2.0, lon=(min_lon + max_lon) / 2.0),
            visible=False,
            showframe=False,
            bgcolor="#0E1115",
            projection_type="mercator",
        )
    else:
        fig.update_geos(
            fitbounds="locations",
            visible=False,
            showframe=False,
            bgcolor="#0E1115",
            projection_type="mercator",
        )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="#0E1115",
        plot_bgcolor="#0E1115",
        margin=dict(l=16, r=16, t=10, b=10),
        showlegend=False,
        uirevision=f"ct_map:{mode_norm}:{focus_norm}",
        dragmode="pan",
        hoverlabel=dict(bgcolor="#151920", font_size=12, font_color="#F0F6FC", bordercolor="#30363D"),
    )
    map_config = {
        "displayModeBar": True,
        "displaylogo": False,
        "scrollZoom": True,
        "doubleClick": "reset",
        "responsive": True,
        "modeBarButtonsToRemove": [
            "select2d", "lasso2d", "toImage", "toggleHover", "toggleSpikelines",
        ],
    }
    st.plotly_chart(fig, width="stretch", config=map_config)
    return fig


def _pick_num(val):
    return None if val is None or pd.isna(val) else float(val)


def _extract_stage_values(stages_data):
    """Normalize dict, Series, or DataFrame into stage durations and context."""
    if stages_data is None:
        return None
    if isinstance(stages_data, pd.DataFrame):
        if stages_data.empty:
            return None
        if "result" in stages_data.columns:
            idx = stages_data.set_index("result")
            selected_key = "Late" if "Late" in idx.index else str(idx.index[0])
            row = idx.loc[selected_key]
            if isinstance(row, pd.DataFrame):
                row = row.iloc[0]
            base_row = idx.loc["On time"] if "On time" in idx.index else None
            if isinstance(base_row, pd.DataFrame):
                base_row = base_row.iloc[0]
            return {
                "approval": _pick_num(row.get("approval")),
                "handover": _pick_num(row.get("handover")),
                "transit": _pick_num(row.get("transit")),
                "actual": _pick_num(row.get("actual_days")),
                "promised": _pick_num(row.get("promised_days")),
                "days_late": _pick_num(row.get("days_late")),
                "is_late": selected_key == "Late",
                "base_approval": _pick_num(base_row.get("approval")) if base_row is not None else None,
                "base_handover": _pick_num(base_row.get("handover")) if base_row is not None else None,
                "base_transit": _pick_num(base_row.get("transit")) if base_row is not None else None,
            }
        stages_data = stages_data.iloc[0].to_dict()
    elif isinstance(stages_data, pd.Series):
        stages_data = stages_data.to_dict()

    if not isinstance(stages_data, dict) or not stages_data:
        return None

    def pick(*keys):
        for k in keys:
            if k in stages_data:
                num = _pick_num(stages_data[k])
                if num is not None:
                    return num
        return None

    return {
        "approval": pick("approval_days", "avg_approval", "approval"),
        "handover": pick("handover_days", "avg_handover", "handover"),
        "transit": pick("transit_days", "avg_transit", "transit"),
        "actual": pick("actual_days", "avg_actual"),
        "promised": pick("promised_days", "avg_promised"),
        "days_late": pick("days_late", "avg_days_late"),
        "is_late": bool(stages_data.get("is_late", (pick("days_late", "avg_days_late") or 0) > 0)),
        "base_approval": pick("baseline_approval", "base_approval"),
        "base_handover": pick("baseline_handover", "base_handover"),
        "base_transit": pick("baseline_transit", "base_transit"),
    }


def stage_timeline(stages_data, mode="selected", height=225):
    """Zone 3 horizontal 4-stage delivery timeline with top day axis and warning triangles."""
    vals = _extract_stage_values(stages_data)
    if vals is None:
        fig = _empty_dark_fig("No stage timing data available", height=height, bgcolor="#0A0D14")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    stage_keys = [
        ("approval", "Payment Approval", "base_approval"),
        ("handover", "Seller Handover", "base_handover"),
        ("transit", "Carrier Transit", "base_transit"),
    ]
    labels = ["Payment Approval", "Seller Handover", "Carrier Transit", "Actual vs Promised Span"]

    # Determine bottleneck among first 3 stages
    first3_vals = {k: max(0.0, vals[k]) for k, _, _ in stage_keys if vals[k] is not None}
    if not first3_vals and vals["actual"] is None:
        fig = _empty_dark_fig("No stage timestamps available for this selection", height=height, bgcolor="#0A0D14")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    max_first3 = max(first3_vals.values()) if first3_vals else 0.0
    is_late = bool(vals["is_late"] or ((vals["days_late"] or 0.0) > 0))

    # Pass 1: compute extents before placing bars / warning markers
    cursor = 0.0
    max_extent = 2.0
    stage_bars = []
    na_rows = []
    for key, label, base_key in stage_keys:
        dur = vals[key]
        if dur is None:
            na_rows.append(label)
            continue
        d = max(0.0, float(dur))
        base_val = vals[base_key]
        exceeds_base = is_late and base_val is not None and d > max(0.5, float(base_val) * 1.15)
        is_bottleneck = is_late and (exceeds_base or (max_first3 > 0 and d == max_first3))
        stage_bars.append((label, cursor, d, is_bottleneck, False))
        cursor += d
        max_extent = max(max_extent, cursor)

    actual = vals["actual"]
    promised = vals["promised"]
    span_label = "Actual vs Promised Span"
    if actual is None:
        na_rows.append(span_label)
    else:
        act_d = max(0.0, float(actual))
        span_late = is_late
        stage_bars.append((span_label, 0.0, act_d, span_late, True))
        max_extent = max(max_extent, act_d)

    if promised is not None and float(promised) >= 0:
        max_extent = max(max_extent, float(promised))

    # Pass 2: render bars, n/a labels, and non-overlapping warning indicators
    fig = go.Figure()
    warn_x, warn_y, warn_hover = [], [], []

    for label in na_rows:
        fig.add_annotation(
            x=0.15,
            y=label,
            text="n/a",
            showarrow=False,
            xanchor="left",
            font=dict(size=11, color="#64748B"),
        )

    for label, start, d, is_delayed, is_span in stage_bars:
        if is_delayed:
            bar_color = CRIMSON
        elif is_span:
            bar_color = EMERALD
        else:
            bar_color = "#3D4654"

        wide_enough = d >= 0.14 * max_extent
        if is_delayed and not wide_enough:
            bar_text = f"▲ {d:.1f}d"
            txt_color = "#F08A84"
        else:
            bar_text = f"{d:.1f}d"
            txt_color = "#F0F6FC" if is_span else "#C9D1D9"

        hover_title = "Actual Delivery Span" if is_span else label
        fig.add_trace(
            go.Bar(
                y=[label],
                x=[max(d, 0.15)],
                base=[start],
                orientation="h",
                marker=dict(color=bar_color, cornerradius=3, line=dict(color="#111418", width=1)),
                text=[bar_text],
                textposition="outside",
                textfont=dict(color=txt_color, size=11),
                hovertemplate=f"<b>{hover_title}</b><br>Duration: {d:.1f} days<extra></extra>",
                showlegend=False,
            )
        )
        if is_delayed and wide_enough:
            warn_x.append(start + max(d, 0.15) / 2.0)
            warn_y.append(label)
            warn_hover.append(
                f"Exceeded promise ({d:.1f}d actual)" if is_span else f"Delayed / bottleneck stage: {label} ({d:.1f}d)"
            )

    if warn_x:
        fig.add_trace(
            go.Scatter(
                x=warn_x,
                y=warn_y,
                mode="markers",
                marker=dict(
                    symbol="triangle-up",
                    size=11,
                    color=CRIMSON,
                    line=dict(color="#FECACA", width=1.2),
                ),
                text=warn_hover,
                hovertemplate="%{text}<extra></extra>",
                showlegend=False,
            )
        )

    if promised is not None:
        p_val = float(promised)
        if p_val < 0:
            fig.add_vline(x=0.0, line_dash="dot", line_color=AMBER, line_width=1.5)
            fig.add_annotation(
                x=0.02,
                y=1.06,
                xref="paper",
                yref="paper",
                text=f"Tight/negative promise ({p_val:.1f}d)",
                showarrow=False,
                xanchor="left",
                font=dict(size=10, color=AMBER),
            )
        else:
            fig.add_vline(x=p_val, line_dash="dot", line_color="#94A3B8", line_width=1.4)
            fig.add_annotation(
                x=p_val,
                y=span_label,
                text=f"Promised {p_val:.1f}d",
                showarrow=False,
                xanchor="left",
                xshift=6,
                yshift=-14,
                font=dict(size=10, color="#94A3B8"),
            )

    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        barmode="overlay",
        margin=dict(l=8, r=36, t=30, b=10),
        showlegend=False,
        hoverlabel=dict(bgcolor="#151920", font_size=11, font_color="#F0F6FC", bordercolor="#30363D"),
        xaxis=dict(
            side="top",
            range=[0, max(2.0, max_extent * 1.22)],
            ticksuffix="d",
            gridcolor="#1C2128",
            zerolinecolor="#262C36",
            tickfont=dict(color="#6E7681", size=11, family="JetBrains Mono, monospace"),
        ),
        yaxis=dict(
            categoryorder="array",
            categoryarray=labels[::-1],
            showgrid=True,
            gridcolor="#171B22",
            tickfont=dict(color="#C9D1D9", size=11),
        ),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return fig


def category_donut(cat_df, total_count, label="Orders", height=175):
    """Zone 4 glowing category donut (top 4 + Other, XSS-safe)."""
    if cat_df is None or cat_df.empty or not total_count:
        fig = _empty_dark_fig("No category breakdown available", height=height, bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    val_col = "orders"
    if str(label).lower().startswith("late") and "late_orders" in cat_df.columns and cat_df["late_orders"].sum() > 0:
        val_col = "late_orders"
    elif "orders" not in cat_df.columns and "late_orders" in cat_df.columns:
        val_col = "late_orders"

    work = cat_df.copy()
    work[val_col] = pd.to_numeric(work[val_col], errors="coerce").fillna(0)
    work = work[work[val_col] > 0].sort_values(val_col, ascending=False)
    if work.empty:
        fig = _empty_dark_fig("No category volume in selection", height=height, bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    top4 = work.head(4).copy()
    rest_val = int(work.iloc[4:][val_col].sum()) if len(work) > 4 else 0
    labels = [html.escape(str(c))[:22] for c in top4["category"].tolist()]
    values = [int(v) for v in top4[val_col].tolist()]
    if rest_val > 0:
        labels.append("Other")
        values.append(rest_val)

    palette = [CRIMSON, AMBER, BLUE, "#6E92B3", "#3B424C"]
    fig = go.Figure(
        go.Pie(
            labels=labels,
            values=values,
            hole=0.72,
            sort=False,
            direction="clockwise",
            marker=dict(colors=palette[: len(labels)], line=dict(color=theme.BG_PANEL, width=2.5)),
            textinfo="none",
            hovertemplate="<b>%{label}</b><br>%{value:,} (%{percent})<extra></extra>",
        )
    )
    fig.add_annotation(
        text=f"<b style='font-size:19px;font-family:JetBrains Mono,monospace;color:#F0F6FC'>{int(total_count):,}</b>"
        f"<br><span style='font-size:10px;color:#8B949E'>{html.escape(str(label))}</span>",
        x=0.5,
        y=0.5,
        showarrow=False,
        align="center",
    )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=4, r=4, t=6, b=6),
        showlegend=True,
        legend=dict(
            orientation="v",
            yanchor="middle",
            y=0.5,
            xanchor="left",
            x=1.02,
            font=dict(size=10.5, color="#C9D1D9"),
        ),
        hoverlabel=dict(bgcolor="#151920", font_size=11, font_color="#F0F6FC", bordercolor="#30363D"),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return fig


def promised_vs_actual_bars(buffer_df, height=165):
    """Zone 4 vertical paired comparison bars (Promised vs Actual across BUFFER_BUCKETS)."""
    if buffer_df is None or buffer_df.empty:
        fig = _empty_dark_fig("No promised vs actual window data", height=height, bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    idx = buffer_df.set_index("buffer_bucket")
    ordered = [b for b in config.BUFFER_BUCKETS if b in idx.index]
    if not ordered:
        fig = _empty_dark_fig("No promised vs actual window data", height=height, bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        return fig

    plot_df = idx.loc[ordered].reset_index()
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Promised",
            x=plot_df["buffer_bucket"],
            y=pd.to_numeric(plot_df["avg_promised"], errors="coerce").fillna(0.0),
            marker=dict(color="#484F58", cornerradius=2),
            hovertemplate="<b>Window %{x}d</b><br>Promised: %{y:.1f}d<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Actual",
            x=plot_df["buffer_bucket"],
            y=pd.to_numeric(plot_df["avg_actual"], errors="coerce").fillna(0.0),
            marker=dict(color=BLUE, cornerradius=2),
            hovertemplate="<b>Window %{x}d</b><br>Actual: %{y:.1f}d<extra></extra>",
        )
    )
    fig.update_layout(
        height=height,
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        barmode="group",
        bargap=0.35,
        bargroupgap=0.18,
        margin=dict(l=28, r=8, t=22, b=24),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(size=10.5, color="#C9D1D9"),
        ),
        hoverlabel=dict(bgcolor="#151920", font_size=11, font_color="#F0F6FC", bordercolor="#30363D"),
        xaxis=dict(type="category", showgrid=False, linecolor="#21262D", tickfont=dict(color="#8B949E", size=10.5, family="JetBrains Mono, monospace")),
        yaxis=dict(gridcolor="#1C2128", zerolinecolor="#21262D", tickfont=dict(color="#8B949E", size=10.5, family="JetBrains Mono, monospace"), ticksuffix="d"),
    )
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    return fig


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
        "Download CSV",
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
    label = top[column]
    if column == "seller_id":
        label = disambiguate_seller_ids(frame[column])[0]
    return (
        f"{label} has the highest late share: {top['late_pct']:.1f}% "
        f"across {int(top['orders']):,} orders ({int(top['late_orders']):,} late)."
    )
