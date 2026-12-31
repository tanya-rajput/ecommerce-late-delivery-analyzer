import os

import streamlit as st
from dotenv import load_dotenv

from app.components import theme
from src import ai_summary, config, metrics

load_dotenv(config.ROOT / ".env")


def setting(name):
    try:
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:  # no secrets file is fine
        pass
    return os.getenv(name, "")


st.title("AI Report")
theme.hero_meta(
    "Generate a 3-bullet manager brief and export a full Markdown executive report.",
    [("🔒 Totals Only — No IDs Sent", "ai"), (f"Max {config.AI_MAX_CALLS} AI calls/session", "")],
)

results = st.session_state["results"]
k = metrics.kpis(results)
theme.kpi_grid([
    ("Eligible orders", metrics.fmt(k["orders"]), "Sent as aggregate total", "blue", "📦"),
    ("On-time / Late", f"{metrics.fmt(k['on_time_pct'], 'pct')} / {metrics.fmt(k['late_pct'], 'pct')}",
     f"{int(k['late_orders']):,} late orders", "orange", "⚖️"),
    ("Order value affected", metrics.fmt(k["late_value"], "money"),
     f"Avg delay {metrics.fmt(k['avg_delay'], 'days')}", "coral", "💰"),
], cols=3)

cache = st.session_state.setdefault("ai_cache", {})
calls = st.session_state.setdefault("ai_calls", 0)
key = st.session_state["filter_key"]
last_local = st.session_state.setdefault("ai_last_local", {})

btn_col, dl_col = st.columns([1.0, 1.0], gap="medium")
with btn_col:
    clicked = st.button("Write 3-bullet summary", type="primary", width="stretch")

if clicked:
    if key not in cache:
        payload = ai_summary.build_payload(results)
        api_key, model = setting("GEMINI_API_KEY"), setting("GEMINI_MODEL")
        if api_key and model and calls >= config.AI_MAX_CALLS:
            msg = "AI call limit for this session reached. Showing the rule-based summary."
            last_local[key] = (ai_summary.rule_summary(payload), msg)
            st.warning(msg)
        else:
            with st.spinner("Writing executive summary..."):
                text, message, used_ai = ai_summary.summarize(payload, api_key, model)
            if api_key and model:
                st.session_state["ai_calls"] = calls + 1
            if used_ai:
                cache[key] = (text, message)
                last_local.pop(key, None)
            else:
                last_local[key] = (text, message)

active_summary = cache.get(key) or last_local.get(key)
report_md = metrics.executive_report_md(
    results,
    incomplete=st.session_state.get("incomplete"),
    summary_text=active_summary[0] if active_summary else None,
    summary_note=active_summary[1] if active_summary else None,
)
with dl_col:
    st.download_button(
        "⬇ Download Executive Report (.md)",
        report_md.encode("utf-8"),
        "late_delivery_executive_report.md",
        "text/markdown",
        width="stretch",
        key="dl_exec_report",
    )

if key in cache:
    with st.container(border=True):
        st.info(cache[key][1])
        st.markdown(cache[key][0])
elif key in last_local:
    with st.container(border=True):
        st.info(last_local[key][1])
        st.markdown(last_local[key][0])
else:
    theme.insight(
        "Click 'Write 3-bullet summary' to generate a short brief (uses Gemini if configured, "
        "or a safe built-in rule-based summary otherwise). You can also download the full Markdown report anytime!",
        tone="blue",
        icon="🤖",
    )

with st.expander("Preview full Executive Report (.md)"):
    st.markdown(report_md)
