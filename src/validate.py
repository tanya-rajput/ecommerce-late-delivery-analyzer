"""Clean the tables and count every problem found."""
import pandas as pd

from src import config

DATE_COLUMNS = {
    "orders": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
               "order_delivered_customer_date", "order_estimated_delivery_date"],
    "reviews": ["review_creation_date", "review_answer_timestamp"],
}


def clean(tables):
    """Return (clean_tables, quality). quality is a list of (section, name, value)."""
    out, quality = {}, []

    def note(section, name, value):
        quality.append((section, name, int(value)))

    for name, frame in tables.items():
        df = frame.apply(lambda s: s.str.strip()).replace("", pd.NA)
        note("Raw rows", name, len(df))

        for column in DATE_COLUMNS.get(name, []):
            parsed = pd.to_datetime(df[column], errors="coerce", format="ISO8601")
            note("Bad dates", column, (df[column].notna() & parsed.isna()).sum())
            df[column] = parsed

        keys = config.TABLES[name][2]
        before = len(df)
        df = df.drop_duplicates()
        note("Exact duplicates removed", name, before - len(df))
        before = len(df)
        df = df.dropna(subset=keys).drop_duplicates(subset=keys)
        note("Missing or repeated ID removed", name, before - len(df))
        out[name] = df.copy()

    items = out["items"]
    for column in ["order_item_id", "price", "freight_value"]:
        number = pd.to_numeric(items[column], errors="coerce").astype("float64")
        bad = items[column].notna() & (number.isna() | (number < 0) | (number == float("inf")))
        note("Invalid values set to empty", column, bad.sum())
        items[column] = number.mask(bad)

    reviews = out["reviews"]
    score = pd.to_numeric(reviews["review_score"], errors="coerce").astype("float64")
    bad = reviews["review_score"].notna() & ~score.isin([1, 2, 3, 4, 5])
    note("Invalid values set to empty", "review_score", bad.sum())
    reviews["review_score"] = score.mask(bad)

    orders = out["orders"]
    orders["order_status"] = orders["order_status"].str.lower()
    out["customers"]["customer_state"] = out["customers"]["customer_state"].str.upper()
    out["sellers"]["seller_state"] = out["sellers"]["seller_state"].str.upper()
    for name, frame in out.items():
        note("Clean rows", name, len(frame))

    # Exclusions: each order is counted under one reason only
    purchase = orders["order_purchase_timestamp"]
    delivered = orders["order_delivered_customer_date"]
    remaining = pd.Series(True, index=orders.index)
    for reason, rule in [
        ("Status is not delivered", orders["order_status"].ne("delivered").fillna(True).astype(bool)),
        ("No delivery date", delivered.isna()),
        ("No promised date", orders["order_estimated_delivery_date"].isna()),
        ("No purchase date", purchase.isna()),
        ("Delivered before purchase", delivered < purchase),
    ]:
        hit = remaining & rule
        note("Excluded orders", reason, hit.sum())
        remaining &= ~hit

    eligible = orders[remaining]
    note("Totals", "All orders", len(orders))
    note("Totals", "Eligible orders", len(eligible))

    approved = eligible["order_approved_at"]
    carrier = eligible["order_delivered_carrier_date"]
    for label, start, end in [
        ("Approval stage", eligible["order_purchase_timestamp"], approved),
        ("Handover stage", approved, carrier),
        ("Transit stage", carrier, eligible["order_delivered_customer_date"]),
    ]:
        note("Stage time left empty", label, (start.isna() | end.isna() | (end < start)).sum())

    ids = eligible["order_id"]
    note("Flags", "Orders without items", (~ids.isin(items["order_id"])).sum())
    note("Flags", "Orders without a review score",
         (~ids.isin(reviews.dropna(subset=["review_score"])["order_id"])).sum())
    late = (eligible["order_delivered_customer_date"].dt.normalize()
            - eligible["order_estimated_delivery_date"].dt.normalize()).dt.days
    note("Flags", f"Delays over {config.EXTREME_DAYS} days", (late > config.EXTREME_DAYS).sum())
    return out, quality
