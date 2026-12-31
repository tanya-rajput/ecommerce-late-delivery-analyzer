"""Small calculations and text built from query results."""
import pandas as pd


def fmt(value, kind="number"):
    if value is None or pd.isna(value):
        return "n/a"
    if kind == "pct":
        return f"{value:.1f}%"
    if kind == "money":
        return f"R${value:,.2f}"
    if kind == "days":
        return f"{value:.1f} days"
    return f"{value:,.0f}"


def kpis(results):
    kpi_df = results["kpis"]
    if kpi_df.empty:
        return {
            "orders": 0, "on_time_pct": None, "late_pct": None,
            "late_orders": 0, "avg_delay": None, "late_value": None,
            "late_freight": None, "median_delay": None,
        }
    row = kpi_df.iloc[0].to_dict()
    days = results["late_days"]["days_late"]
    row["median_delay"] = None if days.empty else float(days.median())
    return row


def fill_months(monthly):
    """Show months with no orders as gaps."""
    if monthly.empty:
        return monthly
    valid = monthly.dropna(subset=["month"])
    if valid.empty:
        return monthly
    months = pd.period_range(valid["month"].min(), valid["month"].max(), freq="M").astype(str)
    out = valid.set_index("month").reindex(months).rename_axis("month").reset_index()
    out["orders"] = out["orders"].fillna(0)
    if "late_orders" in out.columns:
        out["late_orders"] = out["late_orders"].fillna(0)
    return out


def disambiguate_labels(values, prefix_len=8):
    """Shorten IDs to prefix_len chars, appending (1), (2), ... when distinct IDs share a prefix."""
    items = ["Unknown" if v is None or pd.isna(v) else str(v) for v in values]
    prefix_to_ids = {}
    for item in items:
        base = item[:prefix_len] if len(item) > prefix_len else item
        group = prefix_to_ids.setdefault(base, [])
        if item not in group:
            group.append(item)
    mapping = {}
    for base, group in prefix_to_ids.items():
        if len(group) == 1:
            mapping[group[0]] = base
        else:
            for idx, item in enumerate(group, 1):
                mapping[item] = f"{base} ({idx})"
    return [mapping[item] for item in items]


def recommendations(results):
    """Three rule-based actions. They show links in the data, not proven causes."""
    k = kpis(results)
    if not k["orders"]:
        return ["No orders match these filters. Widen the filters."]
    if not k["late_orders"]:
        return ["No late orders here. Keep the current process.",
                "Check that promised dates are not much longer than needed.",
                "Keep monitoring the late % every month."]
    actions = []
    sellers = results["seller_states"]
    if not sellers.empty and sellers.iloc[0]["late_pct"] > 0:
        top = sellers.iloc[0]
        actions.append(f"Review dispatch from sellers in {top['seller_state']}: "
                       f"{top['late_pct']:.1f}% late across {int(top['orders']):,} orders.")
    else:
        actions.append("Too few orders per seller state to rank. Lower the minimum orders filter.")
    stages = results["stages"].set_index("result")
    names = {"approval": "payment approval", "handover": "seller handover", "transit": "carrier transit"}
    if {"Late", "On time"} <= set(stages.index):
        gap = (stages.loc["Late"] - stages.loc["On time"]).astype("float64").dropna()
    else:
        gap = pd.Series(dtype="float64")
    if not gap.empty and gap.max() > 0:
        stage = gap.idxmax()
        actions.append(f"Investigate {names[stage]}: late orders spend {gap.max():.1f} more days "
                       "in this stage than on-time orders.")
    else:
        actions.append("Track the three delivery stages to find where time is lost.")
    customers = results["customer_states"]
    if not customers.empty and customers.iloc[0]["late_pct"] > 0:
        top = customers.iloc[0]
        actions.append(f"Check the promised delivery time for customers in {top['customer_state']}: "
                       f"{top['late_pct']:.1f}% late across {int(top['orders']):,} orders.")
    else:
        actions.append("Too few orders per customer state to rank. Lower the minimum orders filter.")
    return actions


def safe_csv(frame):
    """Stop spreadsheet programs from running text as a formula."""
    def escape(value):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value
    out = frame.copy()
    for column in out.columns:
        out[column] = out[column].map(escape)
    return out.to_csv(index=False).encode("utf-8")


def stage_bottleneck(results):
    """Return (stage_key, label, gap_days) for the biggest Late-vs-On-time stage gap, or None."""
    stages = results.get("stages")
    if stages is None or stages.empty:
        return None
    indexed = stages.set_index("result")
    if not {"Late", "On time"} <= set(indexed.index):
        return None
    gap = (indexed.loc["Late"] - indexed.loc["On time"]).astype("float64").dropna()
    if gap.empty or float(gap.max()) <= 0:
        return None
    names = {"approval": "Payment approval", "handover": "Seller handover", "transit": "Carrier transit"}
    key = str(gap.idxmax())
    return key, names.get(key, key), float(gap.max())


def quality_funnel(quality):
    """Build ordered (stage, count) rows from the quality table for the cleaning funnel."""
    if quality is None or quality.empty:
        return pd.DataFrame(columns=["stage", "orders"])
    totals = quality[quality["section"] == "Totals"].set_index("name")["value"]
    if "All orders" not in totals or "Eligible orders" not in totals:
        return pd.DataFrame(columns=["stage", "orders"])
    remaining = int(totals["All orders"])
    rows = [("All raw orders", remaining)]
    exclusions = quality[quality["section"] == "Excluded orders"]
    for row in exclusions.itertuples():
        count = int(row.value)
        if count > 0:
            remaining = max(0, remaining - count)
            rows.append((f"After removing: {row.name}", remaining))
    rows.append(("Eligible delivered orders", int(totals["Eligible orders"])))
    return pd.DataFrame(rows, columns=["stage", "orders"])


def executive_report_md(results, incomplete=None, summary_text=None, summary_note=None):
    """Generate a clean, safe Markdown executive report for any filter state (even 0 orders)."""
    k = kpis(results)
    lines = ["# Late Delivery Tracker — Executive Report", ""]
    if not k["orders"]:
        lines += ["No orders match the current filters. Widen the filters and regenerate.", ""]
        return "\n".join(lines)

    lines += [
        "## Snapshot KPIs",
        "| Measure | Value |",
        "|---|---|",
        f"| Eligible orders | {fmt(k['orders'])} |",
        f"| On-time % | {fmt(k['on_time_pct'], 'pct')} |",
        f"| Late % | {fmt(k['late_pct'], 'pct')} ({fmt(k['late_orders'])} orders) |",
        f"| Average delay (late orders) | {fmt(k['avg_delay'], 'days')} |",
        f"| Median delay (late orders) | {fmt(k['median_delay'], 'days')} |",
        f"| Order value affected (items) | {fmt(k['late_value'], 'money')} |",
        f"| Freight on late orders | {fmt(k['late_freight'], 'money')} |",
        "",
    ]

    if summary_text:
        lines += ["## Executive Summary"]
        if summary_note:
            lines += [f"_{summary_note}_", ""]
        lines += [summary_text.strip(), ""]

    lines += ["## Key Hotspots"]
    for key, label, col in [
        ("seller_states", "Worst seller state", "seller_state"),
        ("customer_states", "Worst customer state", "customer_state"),
        ("categories", "Worst product category", "category"),
    ]:
        frame = results.get(key)
        if frame is not None and not frame.empty:
            top = frame.iloc[0]
            lines.append(f"- **{label}:** {top[col]} ({top['late_pct']:.1f}% late across {int(top['orders']):,} orders)")
        else:
            lines.append(f"- **{label}:** Not enough orders for current minimum threshold.")

    routes = results.get("routes")
    if routes is not None and not routes.empty:
        top = routes.sort_values(["late_pct", "orders"], ascending=False).iloc[0]
        lines.append(
            f"- **Worst route:** {top['seller_state']} → {top['customer_state']} "
            f"({top['late_pct']:.1f}% late across {int(top['orders']):,} orders)"
        )

    bneck = stage_bottleneck(results)
    if bneck:
        lines.append(f"- **Biggest stage gap:** {bneck[1]} (+{bneck[2]:.1f} days on late vs on-time orders)")

    reviews = results.get("review_by_result")
    if reviews is not None and not reviews.empty and reviews["reviewed_orders"].sum() > 0:
        parts = [f"{r.result}: {r.avg_score:.2f}/5 ({int(r.reviewed_orders):,} reviewed)"
                 for r in reviews.itertuples() if r.reviewed_orders]
        if parts:
            lines.append(f"- **Review scores:** " + " · ".join(parts))

    repeats = results.get("repeat_customers")
    if repeats is not None and not repeats.empty:
        parts = [f"First order {r.first_result.lower()}: {r.repeat_pct:.1f}% repeat ({int(r.customers):,} customers)"
                 for r in repeats.itertuples() if r.customers]
        if parts:
            lines.append(f"- **Repeat purchases (within filters):** " + " · ".join(parts))

    monthly = results.get("monthly")
    if monthly is not None and not monthly.empty:
        inc = set(incomplete or ())
        full = monthly[~monthly["month"].isin(inc)].dropna(subset=["late_pct"])
        if not full.empty:
            top = full.loc[full["late_pct"].idxmax()]
            lines.append(f"- **Peak complete month:** {top['month']} ({top['late_pct']:.1f}% late)")

    lines += ["", "## Recommended Actions"]
    for i, action in enumerate(recommendations(results), 1):
        lines.append(f"{i}. {action}")

    lines += [
        "",
        "## Caveats",
        "- Patterns show links in historical delivery data, not proven causes.",
        "- Order value affected is item price on late orders, not money lost.",
        "- Always verify numbers before sharing externally.",
        "",
    ]
    return "\n".join(lines)
