import html

import pandas as pd
import streamlit as st

from app.components import charts, theme
from src import config, metrics

SORT_OPTIONS = {
    "Delay (High to Low)": "delay_desc",
    "Delay (Low to High)": "delay_asc",
    "Order Value (High to Low)": "value_desc",
    "Promise Window (Tightest)": "tightest_promise",
}

MODE_LABELS = {
    "orders": "Orders",
    "routes": "Routes",
    "regions": "Regions",
    "sellers": "Sellers",
}


def _set_mode(new_mode):
    if st.session_state.get("ct_mode") != new_mode:
        st.session_state["ct_mode"] = new_mode
        st.session_state["ct_selected_id"] = None
        st.session_state["ct_selected_route"] = None


def _pick_entity(entity_id, route_pair):
    st.session_state["ct_selected_id"] = entity_id
    st.session_state["ct_selected_route"] = route_pair


def _entity_id_for_row(mode, row):
    if mode == "orders":
        return str(row["order_id"])
    if mode == "routes":
        return f"{row['seller_state']}->{row['customer_state']}"
    if mode == "regions":
        return str(row["state"])
    return f"{row['seller_id']}|{row['seller_state']}"


def _entity_route_and_state(mode, row, focus_key):
    if mode == "orders":
        orig = str(row["main_seller_state"] or "Unknown")
        dest = str(row["customer_state"] or "Unknown")
        return (orig, dest), (dest if focus_key == "customer_state" else orig)
    if mode == "routes":
        orig = str(row["seller_state"] or "Unknown")
        dest = str(row["customer_state"] or "Unknown")
        return (orig, dest), (dest if focus_key == "customer_state" else orig)
    if mode == "regions":
        st_code = str(row["state"] or "Unknown")
        return None, st_code
    st_code = str(row["seller_state"] or "Unknown")
    return None, st_code


def _num_or_none(val):
    if val is None or pd.isna(val):
        return None
    return float(val)


def _baseline_stages(results):
    stages_df = results.get("stages")
    if stages_df is None or stages_df.empty or "result" not in stages_df.columns:
        return {}
    indexed = stages_df.set_index("result")
    if "On time" not in indexed.index:
        return {}
    row = indexed.loc["On time"]
    return {
        "baseline_approval": _num_or_none(row.get("approval")),
        "baseline_handover": _num_or_none(row.get("handover")),
        "baseline_transit": _num_or_none(row.get("transit")),
    }


def _weighted_avg(df, val_col, weight_col="orders"):
    if df is None or df.empty or val_col not in df.columns or weight_col not in df.columns:
        return None
    vals = pd.to_numeric(df[val_col], errors="coerce")
    weights = pd.to_numeric(df[weight_col], errors="coerce")
    mask = vals.notna() & weights.notna() & (weights > 0)
    if not mask.any():
        return None
    total_w = float(weights[mask].sum())
    if total_w <= 0:
        return None
    return float((vals[mask] * weights[mask]).sum() / total_w)


def _dataset_avg_stages(results, late_orders):
    stages_df = results.get("stages")
    monthly_df = results.get("monthly")
    row = None
    if stages_df is not None and not stages_df.empty and "result" in stages_df.columns:
        indexed = stages_df.set_index("result")
        if late_orders > 0 and "Late" in indexed.index:
            row = indexed.loc["Late"]
        elif "On time" in indexed.index:
            row = indexed.loc["On time"]
        else:
            row = indexed.iloc[0]

    actual_avg = _weighted_avg(monthly_df, "avg_actual")
    promised_avg = _weighted_avg(monthly_df, "avg_promised")
    if row is None and actual_avg is None and promised_avg is None:
        return None

    return {
        "approval_days": _num_or_none(row.get("approval")) if row is not None else None,
        "handover_days": _num_or_none(row.get("handover")) if row is not None else None,
        "transit_days": _num_or_none(row.get("transit")) if row is not None else None,
        "actual_days": actual_avg,
        "promised_days": promised_avg,
        "is_late": bool(late_orders > 0),
        **_baseline_stages(results),
    }


def _short_id(raw_id):
    text = str(raw_id or "Unknown")
    return text[:8] + "…" if len(text) > 10 else text


def _fmt_pair_days(actual, promised):
    a_txt = "n/a" if actual is None else f"{actual:.1f}d"
    p_txt = "n/a" if promised is None else f"{promised:.1f}d"
    return f"{a_txt} / {p_txt}"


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
    page_title="Control Tower",
)

# Current interactive state (updated before query execution)
ct_mode = st.session_state.setdefault("ct_mode", "orders")
if ct_mode not in MODE_LABELS:
    ct_mode = "orders"
    st.session_state["ct_mode"] = ct_mode

geo_view_ui = st.session_state.get("ct_geo_view") or "Routes"
geo_view_key = "state_choropleth" if geo_view_ui == "Choropleth" else "route_network"

node_focus_ui = st.session_state.get("ct_node_focus") or "Customer"
focus_key = "seller_state" if node_focus_ui == "Seller" else "customer_state"

status_ui = st.session_state.get("ct_status") or "All"
status_key = {"All": "all", "Delayed": "late", "On Time": "on_time"}.get(status_ui, "all")

search_text = st.session_state.get("ct_search", "")
sort_ui = st.session_state.get("ct_sort") or "Delay (High to Low)"
sort_key = SORT_OPTIONS.get(sort_ui, "delay_desc")

load_cockpit = st.session_state["load_cockpit"]
db_path = st.session_state["db_path"]
db_modified = st.session_state["db_modified"]
active_filters = st.session_state.get("filters", {})
prev_route = st.session_state.get("ct_selected_route")

cockpit = load_cockpit(
    db_path,
    db_modified,
    active_filters,
    ct_mode,
    status_key,
    search_text,
    sort_key,
    focus_key,
    tuple(prev_route) if prev_route else None,
    50,
)

entities = cockpit["entities"]
seller_labels = (
    metrics.disambiguate_labels(entities["seller_id"].tolist())
    if (ct_mode == "sellers" and not entities.empty and "seller_id" in entities.columns)
    else []
)

# Resolve selected entity cleanly (auto-select first when empty or absent)
entity_rows = []
entity_ids = []
for idx, row in entities.iterrows():
    eid = _entity_id_for_row(ct_mode, row)
    entity_ids.append(eid)
    entity_rows.append((idx, eid, row))

selected_id = st.session_state.get("ct_selected_id")
selected_entry = None
if entity_rows:
    for item in entity_rows:
        if item[1] == selected_id:
            selected_entry = item
            break
    if selected_entry is None:
        selected_entry = entity_rows[0]
        selected_id = selected_entry[1]
        st.session_state["ct_selected_id"] = selected_id

sel_route, sel_state = (None, None)
if selected_entry is not None:
    sel_route, sel_state = _entity_route_and_state(ct_mode, selected_entry[2], focus_key)
    st.session_state["ct_selected_route"] = sel_route
    if sel_route and sel_route[0] != "Unknown" and sel_route[1] != "Unknown":
        routes_df = cockpit["map_routes"]
        already_in_routes = (
            not routes_df.empty
            and ((routes_df["seller_state"] == sel_route[0]) & (routes_df["customer_state"] == sel_route[1])).any()
        )
        if not already_in_routes:
            cockpit = load_cockpit(
                db_path,
                db_modified,
                active_filters,
                ct_mode,
                status_key,
                search_text,
                sort_key,
                focus_key,
                tuple(sel_route),
                50,
            )
else:
    st.session_state["ct_selected_route"] = None

total_orders = int(k.get("orders") or 0)
late_orders = int(k.get("late_orders") or 0)
on_time_orders = max(0, total_orders - late_orders)
late_pct = k.get("late_pct")

with main_col:
    left_col, center_col, right_col = st.columns([0.245, 0.495, 0.260], gap="small")

    # =========================================================================
    # ZONE 1 — LEFT OVERVIEW RAIL
    # =========================================================================
    with left_col:
        theme.section_header("Overview", badge=MODE_LABELS[ct_mode])
        st.markdown('<div class="ct-micro-lbl" style="margin-bottom:4px;">Quick Actions</div>', unsafe_allow_html=True)

        qa_specs = [
            ("orders", "Orders", "qa_orders"),
            ("routes", "Routes", "qa_routes"),
            ("regions", "Regions", "qa_regions"),
            ("sellers", "Sellers", "qa_sellers"),
        ]
        qa_cols = st.columns(4, gap="small")
        for col_w, (m_key, m_lbl, w_key) in zip(qa_cols, qa_specs):
            with col_w:
                is_active = ct_mode == m_key
                st.button(
                    m_lbl,
                    key=w_key,
                    type="primary" if is_active else "secondary",
                    on_click=_set_mode,
                    args=(m_key,),
                    use_container_width=True,
                )

        if total_orders == 0:
            delta_txt, is_risk = "", False
        elif late_orders > 0 and late_pct is not None:
            delta_txt, is_risk = f"+{late_pct:.1f}%", True
        else:
            delta_txt, is_risk = "0.0%", False

        theme.risk_metric_block("Late orders at risk", f"{late_orders:,}", delta_txt, is_risk=is_risk)
        monthly_filled = metrics.fill_months(results["monthly"])
        charts.stepped_sparkline(monthly_filled, late_pct, height=78)
        if not monthly_filled.empty and "month" in monthly_filled.columns:
            m_first = html.escape(str(monthly_filled["month"].iloc[0]))
            m_last = html.escape(str(monthly_filled["month"].iloc[-1]))
            st.markdown(
                f'<div style="display:flex;justify-content:space-between;color:#64748B;'
                f'font-size:0.68rem;margin:-4px 2px 6px 2px;">'
                f'<span>{m_first}</span><span>{m_last}</span></div>',
                unsafe_allow_html=True,
            )

        view_tab = st.segmented_control(
            "Overview Mode",
            ["Summary", "List"],
            default="List",
            key="ct_view_tab",
            label_visibility="collapsed",
        )
        view_tab = view_tab or "List"

        if view_tab == "Summary":
            st.markdown('<div class="ct-micro-lbl" style="margin:6px 0;">Fleet Delay Distribution</div>', unsafe_allow_html=True)
            buckets_df = (
                results["buckets"]
                .set_index("delay_bucket")
                .reindex(config.BUCKETS, fill_value=0)
                .reset_index()
            )
            summary_items = []
            for b_row in buckets_df.itertuples():
                pct_b = (100.0 * int(b_row.orders) / total_orders) if total_orders else 0.0
                dot = theme.EMERALD if b_row.delay_bucket == "On time/Early" else (
                    theme.CRIMSON if b_row.delay_bucket in ("8-14", "15+") else theme.AMBER
                )
                summary_items.append((str(b_row.delay_bucket), f"{int(b_row.orders):,} ({pct_b:.1f}%)", dot))
            summary_items.append(("AVG DELAY", metrics.fmt(k.get("avg_delay"), "days")))
            summary_items.append(("MEDIAN DELAY", metrics.fmt(k.get("median_delay"), "days")))
            summary_items.append(("VALUE AFFECTED", metrics.fmt(k.get("late_value"), "money")))
            theme.metadata_grid(summary_items)
        else:
            st.text_input(
                "Search",
                key="ct_search",
                placeholder="Search ID, state, category...",
                label_visibility="collapsed",
            )
            st.selectbox(
                "Sort",
                list(SORT_OPTIONS.keys()),
                key="ct_sort",
                label_visibility="collapsed",
            )
            with st.container(height=370):
                if entities.empty:
                    theme.empty_state(
                        "No matching records",
                        "No orders or entities match the current filters and search.",
                    )
                else:
                    for pos, (idx, eid, row) in enumerate(entity_rows):
                        is_sel = eid == selected_id
                        if ct_mode == "orders":
                            title = f"#{_short_id(row['order_id'])}"
                            origin = str(row["main_seller_state"] or "Unknown")
                            dest = str(row["customer_state"] or "Unknown")
                            is_late_e = bool(row["is_late"])
                            status_lbl = "Delayed" if is_late_e else "On Time"
                            sub = str(row["main_category"] or "Unknown")
                            d_late = int(row["days_late"] or 0)
                            act_d = _num_or_none(row["actual_days"])
                            prom_d = _num_or_none(row["promised_days"])
                            if is_late_e:
                                metric_txt = f"{d_late}d late"
                                ring_pct = 100.0 if (prom_d is None or prom_d <= 0) else min(100.0, 100.0 * (act_d or 0) / prom_d)
                            else:
                                metric_txt = f"On time ({int(act_d or 0)}d/{int(prom_d or 0)}d)"
                                ring_pct = 65.0 if (prom_d is None or prom_d <= 0) else min(100.0, max(15.0, 100.0 * (act_d or 0) / prom_d))
                            icon = "package"
                        elif ct_mode == "routes":
                            origin = str(row["seller_state"] or "Unknown")
                            dest = str(row["customer_state"] or "Unknown")
                            title = f"{origin} → {dest}"
                            l_ords = int(row["late_orders"] or 0)
                            l_pct = float(row["late_pct"] or 0.0)
                            is_late_e = l_ords > 0
                            status_lbl = "Delayed" if is_late_e else "On Time"
                            sub = f"{int(row['orders']):,} orders · {l_ords:,} late"
                            metric_txt = f"{l_pct:.1f}% late"
                            ring_pct = l_pct if is_late_e else 100.0
                            icon = "route"
                        elif ct_mode == "regions":
                            st_code = str(row["state"] or "Unknown")
                            st_name = config.STATE_NAMES.get(st_code, st_code)
                            title = f"{st_name} ({st_code})" if st_code != "Unknown" else "Unknown"
                            origin = st_code if focus_key == "seller_state" else "ALL"
                            dest = st_code if focus_key == "customer_state" else "ALL"
                            l_ords = int(row["late_orders"] or 0)
                            l_pct = float(row["late_pct"] or 0.0)
                            is_late_e = l_ords > 0
                            status_lbl = "Delayed" if is_late_e else "On Time"
                            sub = f"{int(row['orders']):,} orders · {l_ords:,} late"
                            metric_txt = f"{l_pct:.1f}% late"
                            ring_pct = l_pct if is_late_e else 100.0
                            icon = "map"
                        else:  # sellers
                            title = seller_labels[pos] if pos < len(seller_labels) else _short_id(row["seller_id"])
                            origin = str(row["seller_state"] or "Unknown")
                            dest = "ALL"
                            l_ords = int(row["late_orders"] or 0)
                            l_pct = float(row["late_pct"] or 0.0)
                            is_late_e = l_ords > 0
                            status_lbl = "Delayed" if is_late_e else "On Time"
                            sub = f"{int(row['orders']):,} orders · {l_ords:,} late"
                            metric_txt = f"{l_pct:.1f}% late"
                            ring_pct = l_pct if is_late_e else 100.0
                            icon = "store"

                        r_pair, _ = _entity_route_and_state(ct_mode, row, focus_key)
                        theme.ct_entity_card(
                            title=title,
                            status_label=status_lbl,
                            is_late=is_late_e,
                            origin=origin,
                            dest=dest,
                            subtitle=sub,
                            metric_text=metric_txt,
                            ring_pct=ring_pct,
                            selected=is_sel,
                            icon=icon,
                        )
                        st.button(
                            "Selected" if is_sel else "Inspect",
                            key=f"pick_{pos}",
                            on_click=_pick_entity,
                            args=(eid, r_pair),
                            use_container_width=True,
                        )

    # =========================================================================
    # ZONE 2 (TOP) & ZONE 3 (BOTTOM) — CENTER MAP & HORIZONTAL STAGE TIMELINE
    # =========================================================================
    with center_col:
        with st.container(border=True):
            map_hdr_l, map_hdr_r = st.columns([0.45, 0.55], vertical_alignment="center")
            with map_hdr_l:
                theme.section_header("Geospatial Network")
            with map_hdr_r:
                theme.status_pills(late_orders, on_time_orders)

            bar_c1, bar_c2, bar_c3 = st.columns([0.33, 0.29, 0.38], vertical_alignment="center")
            with bar_c1:
                st.markdown('<div class="ct-micro-lbl">Geospatial View</div>', unsafe_allow_html=True)
                st.segmented_control(
                    "Geospatial View",
                    ["Routes", "Choropleth"],
                    default="Routes",
                    key="ct_geo_view",
                    label_visibility="collapsed",
                )
            with bar_c2:
                st.markdown('<div class="ct-micro-lbl">Node Focus</div>', unsafe_allow_html=True)
                st.segmented_control(
                    "Node Focus",
                    ["Customer", "Seller"],
                    default="Customer",
                    key="ct_node_focus",
                    label_visibility="collapsed",
                )
            with bar_c3:
                st.markdown('<div class="ct-micro-lbl">Status</div>', unsafe_allow_html=True)
                st.segmented_control(
                    "Status",
                    ["All", "Delayed", "On Time"],
                    default="All",
                    key="ct_status",
                    label_visibility="collapsed",
                )

            map_state_df = (
                cockpit["map_seller_states"]
                if focus_key == "seller_state"
                else cockpit["map_customer_states"]
            )
            charts.control_tower_map(
                map_state_df,
                cockpit["map_routes"],
                view_mode=geo_view_key,
                node_focus=focus_key,
                selected_route=sel_route,
                selected_state=sel_state,
                height=385,
            )

        with st.container(border=True):
            tl_hdr, tl_ctrl = st.columns([0.58, 0.42], vertical_alignment="center")
            with tl_hdr:
                theme.section_header("Delivery Timeline", badge="4-Stage Span")
            with tl_ctrl:
                tl_mode = st.segmented_control(
                    "Timeline Mode",
                    ["Selected Entity", "Dataset Avg"],
                    default="Selected Entity",
                    key="ct_timeline_mode",
                    label_visibility="collapsed",
                )
                tl_mode = tl_mode or "Selected Entity"

            use_dataset_avg = view_tab == "Summary" or tl_mode == "Dataset Avg" or selected_entry is None
            if total_orders == 0:
                charts.stage_timeline(None, mode="avg", height=225)
            elif use_dataset_avg:
                charts.stage_timeline(_dataset_avg_stages(results, late_orders), mode="avg", height=225)
            else:
                sel_row = selected_entry[2]
                baselines = _baseline_stages(results)
                if ct_mode == "orders":
                    stage_payload = {
                        "approval_days": _num_or_none(sel_row.get("approval_days")),
                        "handover_days": _num_or_none(sel_row.get("handover_days")),
                        "transit_days": _num_or_none(sel_row.get("transit_days")),
                        "actual_days": _num_or_none(sel_row.get("actual_days")),
                        "promised_days": _num_or_none(sel_row.get("promised_days")),
                        "days_late": _num_or_none(sel_row.get("days_late")),
                        "is_late": bool(sel_row.get("is_late")),
                        **baselines,
                    }
                else:
                    l_ords = int(sel_row.get("late_orders") or 0)
                    avg_dl = _num_or_none(sel_row.get("avg_days_late")) or 0.0
                    stage_payload = {
                        "avg_approval": _num_or_none(sel_row.get("avg_approval")),
                        "avg_handover": _num_or_none(sel_row.get("avg_handover")),
                        "avg_transit": _num_or_none(sel_row.get("avg_transit")),
                        "avg_actual": _num_or_none(sel_row.get("avg_actual")),
                        "avg_promised": _num_or_none(sel_row.get("avg_promised")),
                        "avg_days_late": avg_dl,
                        "is_late": l_ords > 0 and avg_dl > 0,
                        **baselines,
                    }
                charts.stage_timeline(stage_payload, mode="selected", height=225)

    # =========================================================================
    # ZONE 4 — RIGHT DETAILS INSPECTOR DRAWER
    # =========================================================================
    with right_col:
        det_hdr, det_link = st.columns([0.62, 0.38], vertical_alignment="center")
        with det_hdr:
            theme.section_header("Details")
        with det_link:
            st.page_link("views/data_quality.py", label="Audit ↗")

        if total_orders == 0:
            theme.summary_banner(
                "No orders match the current filters. Widen the date range or reset sidebar filters.",
                tone="info",
            )
        elif view_tab == "Summary" or selected_entry is None:
            if entities.empty and view_tab == "List":
                theme.summary_banner("No records match the current search or status filter.", tone="info")
            else:
                bneck = metrics.stage_bottleneck(results)
                b_txt = f" Top bottleneck: {bneck[1]} (+{bneck[2]:.1f}d)." if bneck else ""
                theme.summary_banner(
                    f"Fleet summary across {total_orders:,} eligible orders: "
                    f"{metrics.fmt(k.get('on_time_pct'), 'pct')} on-time, "
                    f"{late_orders:,} late.{b_txt}",
                    tone="late" if late_orders > 0 else "ok",
                )
        else:
            sel_pos, _, sel_row = selected_entry
            if ct_mode == "orders":
                short_oid = _short_id(sel_row["order_id"])
                orig = str(sel_row["main_seller_state"] or "Unknown")
                dest = str(sel_row["customer_state"] or "Unknown")
                d_late = int(sel_row["days_late"] or 0)
                if bool(sel_row["is_late"]):
                    stages_map = {
                        "Payment Approval": _num_or_none(sel_row.get("approval_days")) or -1,
                        "Seller Handover": _num_or_none(sel_row.get("handover_days")) or -1,
                        "Carrier Transit": _num_or_none(sel_row.get("transit_days")) or -1,
                    }
                    top_stage, top_val = max(stages_map.items(), key=lambda item: item[1])
                    stage_note = f" Longest stage: {top_stage} ({top_val:.1f}d)." if top_val >= 0 else ""
                    theme.summary_banner(
                        f"Order #{short_oid} ({orig} → {dest}) arrived {d_late} day(s) late.{stage_note}",
                        tone="late",
                    )
                else:
                    early_txt = f"{abs(d_late)} day(s) early" if d_late < 0 else "on the promised day"
                    theme.summary_banner(
                        f"Order #{short_oid} ({orig} → {dest}) arrived {early_txt}.",
                        tone="ok",
                    )
            elif ct_mode == "routes":
                orig = str(sel_row["seller_state"] or "Unknown")
                dest = str(sel_row["customer_state"] or "Unknown")
                l_ords = int(sel_row["late_orders"] or 0)
                l_pct = float(sel_row["late_pct"] or 0.0)
                theme.summary_banner(
                    f"Route {orig} → {dest}: {l_pct:.1f}% late across {int(sel_row['orders']):,} orders ({l_ords:,} late).",
                    tone="late" if l_ords > 0 else "ok",
                )
            elif ct_mode == "regions":
                st_code = str(sel_row["state"] or "Unknown")
                st_name = config.STATE_NAMES.get(st_code, st_code)
                l_ords = int(sel_row["late_orders"] or 0)
                l_pct = float(sel_row["late_pct"] or 0.0)
                theme.summary_banner(
                    f"{st_name} ({st_code}): {l_pct:.1f}% late across {int(sel_row['orders']):,} orders ({l_ords:,} late).",
                    tone="late" if l_ords > 0 else "ok",
                )
            else:
                lbl = seller_labels[sel_pos] if sel_pos < len(seller_labels) else _short_id(sel_row["seller_id"])
                l_ords = int(sel_row["late_orders"] or 0)
                l_pct = float(sel_row["late_pct"] or 0.0)
                theme.summary_banner(
                    f"Seller {lbl} ({sel_row['seller_state']}): {l_pct:.1f}% late across {int(sel_row['orders']):,} orders.",
                    tone="late" if l_ords > 0 else "ok",
                )

        # Category Breakdown Donut Card
        with st.container(border=True):
            donut_count = late_orders if late_orders > 0 else total_orders
            donut_lbl = "Late" if late_orders > 0 else "Orders"
            theme.section_header("Contribution by Category", badge=f"{donut_count:,} {donut_lbl}")
            charts.category_donut(
                cockpit["category_breakdown"],
                total_count=donut_count,
                label=donut_lbl,
                height=175,
            )

        # Metadata Grid (Order / Entity / Fleet Detail)
        if total_orders == 0 or view_tab == "Summary" or selected_entry is None:
            bneck = metrics.stage_bottleneck(results)
            meta_items = [
                ("ELIGIBLE ORDERS", f"{total_orders:,}"),
                ("ON-TIME RATE", metrics.fmt(k.get("on_time_pct"), "pct")),
                ("LATE ORDERS", f"{late_orders:,}", theme.CRIMSON if late_orders else theme.EMERALD),
                ("AVG DELAY", metrics.fmt(k.get("avg_delay"), "days")),
                ("MEDIAN DELAY", metrics.fmt(k.get("median_delay"), "days")),
                ("VALUE AFFECTED", metrics.fmt(k.get("late_value"), "money")),
                ("FREIGHT AFFECTED", metrics.fmt(k.get("late_freight"), "money")),
                ("TOP BOTTLENECK", bneck[1] if bneck else "Balanced"),
            ]
        else:
            sel_pos, _, sel_row = selected_entry
            if ct_mode == "orders":
                is_late_e = bool(sel_row["is_late"])
                d_late = int(sel_row["days_late"] or 0)
                rev_val = _num_or_none(sel_row.get("review_score"))
                price_val = _num_or_none(sel_row.get("price"))
                act_d = _num_or_none(sel_row.get("actual_days"))
                prom_d = _num_or_none(sel_row.get("promised_days"))
                meta_items = [
                    ("ORDER ID", f"#{_short_id(sel_row['order_id'])}"),
                    ("CATEGORY", str(sel_row.get("main_category") or "Unknown")),
                    (
                        "DELIVERY STATUS",
                        f"Delayed (+{d_late}d)" if is_late_e else "On Time",
                        theme.CRIMSON if is_late_e else theme.EMERALD,
                    ),
                    ("ROUTE", f"{sel_row['main_seller_state']} → {sel_row['customer_state']}"),
                    ("PURCHASE DATE", str(sel_row.get("purchase_date") or "n/a")),
                    ("ACTUAL / PROMISED", _fmt_pair_days(act_d, prom_d)),
                    ("ORDER VALUE", metrics.fmt(price_val, "money")),
                    ("REVIEW SCORE", f"{rev_val:.0f} / 5" if rev_val is not None else "n/a"),
                ]
            elif ct_mode == "routes":
                l_ords = int(sel_row["late_orders"] or 0)
                meta_items = [
                    ("ROUTE LANE", f"{sel_row['seller_state']} → {sel_row['customer_state']}"),
                    ("ORDERS", f"{int(sel_row['orders']):,}"),
                    ("LATE RATE", f"{float(sel_row['late_pct'] or 0):.1f}%", theme.CRIMSON if l_ords else theme.EMERALD),
                    ("LATE ORDERS", f"{l_ords:,}"),
                    ("AVG DELAY", metrics.fmt(_num_or_none(sel_row.get("avg_days_late")), "days")),
                    ("ACTUAL / PROMISED", _fmt_pair_days(_num_or_none(sel_row.get("avg_actual")), _num_or_none(sel_row.get("avg_promised")))),
                    ("TOTAL VALUE", metrics.fmt(_num_or_none(sel_row.get("total_price")), "money")),
                    ("AVG TRANSIT", metrics.fmt(_num_or_none(sel_row.get("avg_transit")), "days")),
                ]
            elif ct_mode == "regions":
                st_code = str(sel_row["state"] or "Unknown")
                l_ords = int(sel_row["late_orders"] or 0)
                meta_items = [
                    ("REGION / STATE", f"{config.STATE_NAMES.get(st_code, st_code)} ({st_code})"),
                    ("NODE FOCUS", "Seller State" if focus_key == "seller_state" else "Customer State"),
                    ("LATE RATE", f"{float(sel_row['late_pct'] or 0):.1f}%", theme.CRIMSON if l_ords else theme.EMERALD),
                    ("ORDERS / LATE", f"{int(sel_row['orders']):,} / {l_ords:,}"),
                    ("AVG DELAY", metrics.fmt(_num_or_none(sel_row.get("avg_days_late")), "days")),
                    ("ACTUAL / PROMISED", _fmt_pair_days(_num_or_none(sel_row.get("avg_actual")), _num_or_none(sel_row.get("avg_promised")))),
                    ("TOTAL VALUE", metrics.fmt(_num_or_none(sel_row.get("total_price")), "money")),
                    ("AVG TRANSIT", metrics.fmt(_num_or_none(sel_row.get("avg_transit")), "days")),
                ]
            else:
                lbl = seller_labels[sel_pos] if sel_pos < len(seller_labels) else _short_id(sel_row["seller_id"])
                l_ords = int(sel_row["late_orders"] or 0)
                meta_items = [
                    ("SELLER ID", lbl),
                    ("ORIGIN STATE", str(sel_row.get("seller_state") or "Unknown")),
                    ("LATE RATE", f"{float(sel_row['late_pct'] or 0):.1f}%", theme.CRIMSON if l_ords else theme.EMERALD),
                    ("ORDERS / LATE", f"{int(sel_row['orders']):,} / {l_ords:,}"),
                    ("AVG DELAY", metrics.fmt(_num_or_none(sel_row.get("avg_days_late")), "days")),
                    ("ACTUAL / PROMISED", _fmt_pair_days(_num_or_none(sel_row.get("avg_actual")), _num_or_none(sel_row.get("avg_promised")))),
                    ("TOTAL VALUE", metrics.fmt(_num_or_none(sel_row.get("total_price")), "money")),
                    ("AVG HANDOVER", metrics.fmt(_num_or_none(sel_row.get("avg_handover")), "days")),
                ]

        theme.metadata_grid(meta_items)

        # Promised vs Actual Vertical Comparison Chart Card
        with st.container(border=True):
            theme.section_header("Promised vs Actual", badge="Window (days)")
            charts.promised_vs_actual_bars(results.get("buffer_buckets"), height=165)
