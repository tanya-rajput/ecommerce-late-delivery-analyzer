from app.components import theme
from src import metrics


def show_kpis(k):
    late_orders = int(k.get("late_orders") or 0)
    orders = int(k.get("orders") or 0)
    on_time_orders = max(0, orders - late_orders)
    late_pct = k.get("late_pct")
    late_tone = "coral" if (late_pct is not None and late_pct >= 15) else ("orange" if late_orders > 0 else "teal")
    cards = [
        ("Eligible orders", metrics.fmt(orders), "Delivered with valid dates", "blue", "📦"),
        ("On time", metrics.fmt(k.get("on_time_pct"), "pct"), f"{on_time_orders:,} orders on/before promise", "teal", "✅"),
        ("Late rate", metrics.fmt(late_pct, "pct"), f"{late_orders:,} orders after promise", late_tone, "⏰"),
        ("Avg delay (late)", metrics.fmt(k.get("avg_delay"), "days"), "Mean days past promised date", "orange", "📈"),
        ("Median delay (late)", metrics.fmt(k.get("median_delay"), "days"), "Typical late order (50th pct)", "slate", "🎯"),
        ("Order value affected", metrics.fmt(k.get("late_value"), "money"),
         f"Freight: {metrics.fmt(k.get('late_freight'), 'money')} · not money lost", "coral", "💰"),
    ]
    theme.kpi_grid(cards, cols=3)
