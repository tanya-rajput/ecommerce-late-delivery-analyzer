"""Logistics Control Tower visual design system (color-blind safe, high contrast)."""
import html

import pandas as pd
import streamlit as st

NAVY = "#0F172A"
SLATE_DARK = "#1E293B"
ICE_BG = "#F4F6FA"
CARD_BG = "#FFFFFF"
BORDER = "#E2E8F0"
TEXT = "#0F172A"
MUTED = "#64748B"

BLUE = "#0072B2"
SKY = "#38BDF8"
ORANGE = "#D55E00"
TEAL = "#0F9D8A"
CORAL = "#DC2626"
SLATE = "#94A3B8"

TONE_COLORS = {
    "blue": BLUE,
    "orange": ORANGE,
    "teal": TEAL,
    "coral": CORAL,
    "slate": "#475569",
}

CSS = f"""
<style>
  /* Main canvas */
  [data-testid="stAppViewContainer"] {{
    background: {ICE_BG};
    color: {TEXT};
  }}
  [data-testid="stHeader"] {{
    background: rgba(244, 246, 250, 0.88);
    backdrop-filter: blur(8px);
  }}
  .block-container {{
    padding-top: 1.5rem;
    padding-bottom: 2.5rem;
    max-width: 1320px;
  }}
  /* Keep st.title crisp and integrated */
  h1 {{
    color: {NAVY} !important;
    font-weight: 800 !important;
    letter-spacing: -0.025em !important;
    font-size: 1.95rem !important;
    margin-bottom: 0.15rem !important;
    padding-top: 0.25rem !important;
  }}
  h2, h3 {{
    color: {NAVY} !important;
    font-weight: 700 !important;
    letter-spacing: -0.015em !important;
  }}

  /* Deep Navy Control Tower Sidebar */
  [data-testid="stSidebar"] {{
    background: linear-gradient(180deg, #0B1222 0%, {NAVY} 60%, #13203A 100%);
    border-right: 1px solid rgba(148, 163, 184, 0.18);
  }}
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
  [data-testid="stSidebar"] h1,
  [data-testid="stSidebar"] h2,
  [data-testid="stSidebar"] h3,
  [data-testid="stSidebar"] label,
  [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
    color: #E2E8F0 !important;
  }}
  [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
    color: #94A3B8 !important;
    font-size: 0.74rem;
    line-height: 1.35;
  }}
  /* Sidebar navigation items */
  [data-testid="stSidebarNav"] a {{
    border-radius: 10px;
    margin: 2px 6px;
    padding: 0.45rem 0.75rem;
    transition: background 0.15s ease;
  }}
  [data-testid="stSidebarNav"] a span {{
    color: #CBD5E1 !important;
    font-weight: 500;
  }}
  [data-testid="stSidebarNav"] a:hover {{
    background: rgba(56, 189, 248, 0.12);
  }}
  [data-testid="stSidebarNav"] a[aria-current="page"] {{
    background: linear-gradient(90deg, rgba(0, 114, 178, 0.50), rgba(0, 114, 178, 0.18));
    border-left: 3px solid {SKY};
  }}
  [data-testid="stSidebarNav"] a[aria-current="page"] span {{
    color: #FFFFFF !important;
    font-weight: 700;
  }}
  /* Keep sidebar inputs high-contrast white surface with dark text */
  [data-testid="stSidebar"] input,
  [data-testid="stSidebar"] [data-baseweb="select"] > div,
  [data-testid="stSidebar"] [data-baseweb="input"] > div {{
    background-color: #FFFFFF !important;
    color: {NAVY} !important;
    border-radius: 8px !important;
  }}
  [data-testid="stSidebar"] [data-baseweb="tag"] {{
    background-color: {BLUE} !important;
    color: #FFFFFF !important;
  }}
  [data-testid="stSidebar"] [data-baseweb="tag"] span {{
    color: #FFFFFF !important;
  }}
  [data-testid="stSidebar"] button {{
    background: rgba(255, 255, 255, 0.10) !important;
    border: 1px solid rgba(226, 232, 240, 0.25) !important;
    color: #F8FAFC !important;
    border-radius: 9px !important;
    font-weight: 600 !important;
    width: 100%;
  }}
  [data-testid="stSidebar"] button:hover {{
    background: rgba(56, 189, 248, 0.25) !important;
    border-color: {SKY} !important;
  }}
  [data-testid="stSidebar"] [data-testid="stNumberInputStepDown"],
  [data-testid="stSidebar"] [data-testid="stNumberInputStepUp"] {{
    background: #E2E8F0 !important;
    color: {NAVY} !important;
    border: none !important;
    width: auto !important;
  }}

  /* Control Tower Brand Header in Sidebar */
  .ct-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 8px 10px 14px 10px;
    margin-bottom: 6px;
    border-bottom: 1px solid rgba(148, 163, 184, 0.20);
  }}
  .ct-brand-icon {{
    width: 38px;
    height: 38px;
    border-radius: 10px;
    background: linear-gradient(135deg, {BLUE}, {SKY});
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
    flex-shrink: 0;
    box-shadow: 0 4px 12px rgba(0, 114, 178, 0.35);
  }}
  .ct-brand-title {{
    color: #FFFFFF;
    font-weight: 800;
    font-size: 0.96rem;
    line-height: 1.15;
  }}
  .ct-brand-sub {{
    color: #94A3B8;
    font-size: 0.72rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    margin-top: 2px;
  }}

  /* Hero meta strip under st.title */
  .ct-hero-meta {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-bottom: 1.1rem;
    padding-bottom: 0.85rem;
    border-bottom: 1px solid {BORDER};
  }}
  .ct-hero-sub {{
    color: {MUTED};
    font-size: 0.95rem;
  }}
  .ct-badges {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }}
  .ct-badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.02em;
    background: #FFFFFF;
    color: {NAVY};
    border: 1px solid {BORDER};
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
  }}
  .ct-badge-live {{
    background: #ECFDF5;
    color: #065F46;
    border-color: #A7F3D0;
  }}
  .ct-badge-filter {{
    background: #FFF7ED;
    color: #9A3412;
    border-color: #FED7AA;
  }}
  .ct-badge-ai {{
    background: #EFF6FF;
    color: #1E40AF;
    border-color: #BFDBFE;
  }}

  /* KPI Grid */
  .ct-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px;
    margin-bottom: 1rem;
  }}
  .ct-kpi-grid-4 {{
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }}
  @media (max-width: 960px) {{
    .ct-kpi-grid, .ct-kpi-grid-4 {{
      grid-template-columns: repeat(2, minmax(0, 1fr));
    }}
  }}
  @media (max-width: 560px) {{
    .ct-kpi-grid, .ct-kpi-grid-4 {{
      grid-template-columns: 1fr;
    }}
  }}
  .ct-kpi {{
    background: {CARD_BG};
    border: 1px solid {BORDER};
    border-radius: 14px;
    padding: 16px 18px 14px 18px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05), 0 6px 16px rgba(15, 23, 42, 0.03);
    border-top: 4px solid var(--accent, {BLUE});
    min-width: 0;
  }}
  .ct-kpi-top {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
    margin-bottom: 6px;
  }}
  .ct-kpi-label {{
    color: {MUTED};
    font-size: 0.78rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }}
  .ct-kpi-icon {{
    font-size: 1.05rem;
    opacity: 0.9;
  }}
  .ct-kpi-value {{
    color: {NAVY};
    font-size: 1.72rem;
    font-weight: 800;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.02em;
    overflow-wrap: anywhere;
  }}
  .ct-kpi-sub {{
    color: {MUTED};
    font-size: 0.79rem;
    margin-top: 5px;
    line-height: 1.3;
  }}

  /* Card wrappers via st.container(border=True) */
  [data-testid="stVerticalBlockBorderWrapper"] {{
    background: {CARD_BG};
    border: 1px solid {BORDER} !important;
    border-radius: 14px !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 4px 12px rgba(15, 23, 42, 0.025);
  }}

  /* Insight callout */
  .ct-insight {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-left: 4px solid var(--accent, {BLUE});
    border-radius: 10px;
    padding: 10px 14px;
    margin: 6px 0 14px 0;
    font-size: 0.9rem;
    color: #1E293B;
    display: flex;
    gap: 9px;
    align-items: flex-start;
    line-height: 1.45;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
  }}
  .ct-insight-icon {{
    font-size: 1rem;
    line-height: 1.3;
    flex-shrink: 0;
  }}

  /* 3-Step Delivery Pipeline */
  .ct-pipeline {{
    display: grid;
    grid-template-columns: 1fr auto 1fr auto 1fr;
    gap: 10px;
    align-items: stretch;
    margin: 8px 0 14px 0;
  }}
  @media (max-width: 820px) {{
    .ct-pipeline {{
      grid-template-columns: 1fr;
    }}
    .ct-arrow {{
      display: none;
    }}
  }}
  .ct-stage {{
    background: {CARD_BG};
    border: 1px solid {BORDER};
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
  }}
  .ct-stage-hot {{
    border: 2px solid {ORANGE};
    background: linear-gradient(180deg, #FFF7ED 0%, #FFFFFF 45%);
  }}
  .ct-stage-title {{
    font-size: 0.78rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: {MUTED};
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }}
  .ct-hot-pill {{
    background: {ORANGE};
    color: #FFFFFF;
    font-size: 0.65rem;
    font-weight: 800;
    padding: 2px 7px;
    border-radius: 999px;
    letter-spacing: 0.03em;
  }}
  .ct-stage-vals {{
    display: flex;
    justify-content: space-between;
    gap: 10px;
    margin-top: 10px;
    font-variant-numeric: tabular-nums;
  }}
  .ct-stage-num {{
    font-size: 1.28rem;
    font-weight: 800;
    color: {NAVY};
  }}
  .ct-stage-num-late {{
    color: {ORANGE};
  }}
  .ct-stage-lbl {{
    font-size: 0.72rem;
    color: {MUTED};
    text-transform: uppercase;
    font-weight: 600;
  }}
  .ct-stage-gap {{
    margin-top: 8px;
    font-size: 0.78rem;
    font-weight: 700;
    color: {MUTED};
  }}
  .ct-stage-hot .ct-stage-gap {{
    color: {ORANGE};
  }}
  .ct-arrow {{
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.2rem;
    color: #94A3B8;
    font-weight: 800;
  }}

  /* Action cards */
  .ct-actions {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin: 8px 0 8px 0;
  }}
  @media (max-width: 900px) {{
    .ct-actions {{
      grid-template-columns: 1fr;
    }}
  }}
  .ct-action {{
    background: {CARD_BG};
    border: 1px solid {BORDER};
    border-top: 3px solid var(--accent, {BLUE});
    border-radius: 12px;
    padding: 14px 16px;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    font-size: 0.89rem;
    line-height: 1.45;
    color: #1E293B;
  }}
  .ct-action-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 7px;
    background: var(--accent, {BLUE});
    color: #FFFFFF;
    font-size: 0.76rem;
    font-weight: 800;
    margin-bottom: 8px;
  }}

  /* Empty state */
  .ct-empty {{
    background: {CARD_BG};
    border: 2px dashed #CBD5E1;
    border-radius: 16px;
    padding: 40px 24px;
    text-align: center;
    margin: 24px 0;
  }}
  .ct-empty-icon {{
    font-size: 2.3rem;
    margin-bottom: 8px;
  }}
  .ct-empty-title {{
    font-size: 1.15rem;
    font-weight: 800;
    color: {NAVY};
    margin-bottom: 6px;
  }}
  .ct-empty-msg {{
    font-size: 0.92rem;
    color: {MUTED};
  }}

  /* Tabs polish */
  [data-baseweb="tab-list"] {{
    gap: 6px;
    background: #E2E8F0;
    padding: 4px;
    border-radius: 11px;
    width: fit-content;
    margin-bottom: 10px;
  }}
  [data-baseweb="tab"] {{
    border-radius: 8px !important;
    padding: 6px 14px !important;
    font-weight: 600 !important;
    color: #334155 !important;
    height: auto !important;
  }}
  [aria-selected="true"][data-baseweb="tab"] {{
    background: #FFFFFF !important;
    color: {NAVY} !important;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.10);
  }}
  [data-baseweb="tab-highlight"] {{
    display: none !important;
  }}

  /* Download / primary buttons */
  [data-testid="stDownloadButton"] button {{
    border-radius: 9px !important;
    border: 1px solid {BORDER} !important;
    background: #FFFFFF !important;
    color: {BLUE} !important;
    font-weight: 600 !important;
    font-size: 0.82rem !important;
    padding: 0.35rem 0.9rem !important;
  }}
  [data-testid="stDownloadButton"] button:hover {{
    border-color: {BLUE} !important;
    background: #F0F9FF !important;
  }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        """
        <div class="ct-brand">
          <div class="ct-brand-icon">🚚</div>
          <div>
            <div class="ct-brand-title">Delivery<br/>Control Tower</div>
            <div class="ct-brand-sub">Olist Operations</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def hero_meta(subtitle, badges=None):
    """Render subtitle + crisp status pills directly beneath st.title()."""
    badge_html = ""
    for item in (badges or []):
        label = html.escape(str(item[0]))
        kind = item[1] if len(item) > 1 else ""
        cls = f"ct-badge ct-badge-{kind}" if kind else "ct-badge"
        badge_html += f'<span class="{cls}">{label}</span>'
    st.markdown(
        f'<div class="ct-hero-meta">'
        f'<div class="ct-hero-sub">{html.escape(str(subtitle))}</div>'
        f'<div class="ct-badges">{badge_html}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def kpi_grid(cards, cols=3):
    """Render a responsive grid of KPI cards: each item is (label, value, sub, tone, icon)."""
    cls = "ct-kpi-grid ct-kpi-grid-4" if cols == 4 else "ct-kpi-grid"
    parts = [f'<div class="{cls}">']
    for label, value, sub, tone, icon in cards:
        accent = TONE_COLORS.get(tone, BLUE)
        parts.append(
            f'<div class="ct-kpi" style="--accent:{accent}">'
            f'<div class="ct-kpi-top">'
            f'<span class="ct-kpi-label">{html.escape(str(label))}</span>'
            f'<span class="ct-kpi-icon">{html.escape(str(icon))}</span>'
            f'</div>'
            f'<div class="ct-kpi-value">{html.escape(str(value))}</div>'
            f'<div class="ct-kpi-sub">{html.escape(str(sub))}</div>'
            f'</div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def insight(text, tone="blue", icon="💡"):
    accent = TONE_COLORS.get(tone, BLUE)
    st.markdown(
        f'<div class="ct-insight" style="--accent:{accent}">'
        f'<span class="ct-insight-icon">{html.escape(str(icon))}</span>'
        f'<span>{html.escape(str(text))}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def pipeline_strip(stages_df, bottleneck):
    """Render the 3-step delivery journey strip, highlighting the worst bottleneck."""
    specs = [
        ("approval", "1. Payment Approval", "💳"),
        ("handover", "2. Seller Handover", "📦"),
        ("transit", "3. Carrier Transit", "🚛"),
    ]
    indexed = {}
    if stages_df is not None and not stages_df.empty:
        for row in stages_df.itertuples():
            indexed[row.result] = row

    def cell(res, col):
        row = indexed.get(res)
        if row is None:
            return None
        val = getattr(row, col, None)
        return None if val is None or pd.isna(val) else float(val)

    def fmt_d(val):
        return "n/a" if val is None else f"{val:.1f}d"

    hot_key = bottleneck[0] if bottleneck else None
    parts = ['<div class="ct-pipeline">']
    for idx, (col, label, icon) in enumerate(specs):
        on_val = cell("On time", col)
        late_val = cell("Late", col)
        is_hot = col == hot_key
        cls = "ct-stage ct-stage-hot" if is_hot else "ct-stage"
        pill = '<span class="ct-hot-pill">BOTTLENECK</span>' if is_hot else ""
        if on_val is not None and late_val is not None:
            diff = late_val - on_val
            sign = "+" if diff >= 0 else ""
            gap_txt = f"Gap: {sign}{diff:.1f} days (late vs on-time)"
        elif late_val is not None:
            gap_txt = "Late orders only in selection"
        elif on_val is not None:
            gap_txt = "On-time orders only in selection"
        else:
            gap_txt = "No stage timestamps available"
        parts.append(
            f'<div class="{cls}">'
            f'<div class="ct-stage-title"><span>{icon} {html.escape(label)}</span>{pill}</div>'
            f'<div class="ct-stage-vals">'
            f'<div><div class="ct-stage-lbl">On time</div><div class="ct-stage-num">{fmt_d(on_val)}</div></div>'
            f'<div><div class="ct-stage-lbl">Late</div><div class="ct-stage-num ct-stage-num-late">{fmt_d(late_val)}</div></div>'
            f'</div>'
            f'<div class="ct-stage-gap">{html.escape(gap_txt)}</div>'
            f'</div>'
        )
        if idx < 2:
            parts.append('<div class="ct-arrow">→</div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def action_cards(actions):
    accents = [ORANGE, CORAL, BLUE]
    parts = ['<div class="ct-actions">']
    for idx, text in enumerate(actions):
        accent = accents[idx % len(accents)]
        parts.append(
            f'<div class="ct-action" style="--accent:{accent}">'
            f'<div class="ct-action-num">{idx + 1}</div>'
            f'<div>{html.escape(str(text))}</div>'
            f'</div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def empty_state(title="No matching orders", message="Try widening the date range, clearing a filter, or pressing Reset filters."):
    st.markdown(
        f'<div class="ct-empty">'
        f'<div class="ct-empty-icon">📭</div>'
        f'<div class="ct-empty-title">{html.escape(str(title))}</div>'
        f'<div class="ct-empty-msg">{html.escape(str(message))}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
