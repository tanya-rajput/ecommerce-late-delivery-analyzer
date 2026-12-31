"""Control Tower matte dark design system (Linear / GitHub Dark inspired, color-blind safe, XSS-safe)."""
import html

import pandas as pd
import streamlit as st

# Matte Charcoal Surface & Hairline Tokens (no harsh OLED black or nested glow)
BG_CANVAS = "#0B0D10"
BG_HEADER = "#0E1115"
BG_PANEL = "#111418"
BG_CARD = "#151920"
BG_ELEVATED = "#1B2028"
BORDER = "#21262D"
BORDER_HOVER = "#30363D"
BORDER_ACTIVE = "#58A6FF"

# Backward-compatible theme aliases
NAVY = BG_HEADER
SLATE_DARK = BG_ELEVATED
ICE_BG = BG_CANVAS
CARD_BG = BG_CARD
TEXT = "#E6EDF3"
TEXT_STRONG = "#F0F6FC"
TEXT_SUB = "#8B949E"
MUTED = "#6E7681"

# Strict Semantic Accents (color = meaning, zero neon rainbow)
EMERALD = "#3FB950"      # healthy / on-time
CRIMSON = "#E5534B"      # delayed / late risk
ROSE = "#E5534B"         # unified calm crimson alias
BLUE = "#58A6FF"         # active / selected / actual data
SKY = "#79C0FF"          # secondary cool data series
CYAN = "#6E92B3"         # muted steel-blue (replaces neon cyan)
TEAL = "#56999E"         # restrained slate-teal
PURPLE = "#7E8FA6"       # restrained slate-blue (replaces neon purple)
AMBER = "#D29922"        # warning / watch
ORANGE = "#D29922"
CORAL = "#E5534B"
SLATE = "#8B949E"

TONE_COLORS = {
    "blue": BLUE,
    "orange": AMBER,
    "teal": EMERALD,
    "cyan": CYAN,
    "coral": CRIMSON,
    "purple": BLUE,
    "slate": SLATE,
}

# Crisp 1.5px monochrome outline SVG icons (Feather / Lucide style)
_SVG_PATHS = {
    "package": '<path d="M16.5 9.4 7.5 4.21"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
    "route": '<circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/>',
    "map": '<polygon points="1 6 1 22 8 18 16 22 23 18 23 2 16 6 8 2 1 6"/><line x1="8" y1="2" x2="8" y2="18"/><line x1="16" y1="6" x2="16" y2="22"/>',
    "store": '<path d="M3 9l1.5-5h15L21 9"/><path d="M4 9v11h16V9"/><path d="M9 20v-6h6v6"/>',
    "truck": '<rect x="1" y="3" width="15" height="13"/><polygon points="16 8 20 8 23 11 23 16 16 16 16 8"/><circle cx="5.5" cy="18.5" r="2.5"/><circle cx="18.5" cy="18.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15.5 14"/>',
    "check": '<circle cx="12" cy="12" r="9"/><polyline points="9 12 11.2 14.2 15.5 9.8"/>',
    "alert": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "info": '<circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "trend": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    "trend_down": '<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "card": '<rect x="1" y="4" width="22" height="16" rx="2"/><line x1="1" y1="10" x2="23" y2="10"/>',
    "dollar": '<line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "repeat": '<polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
    "filter": '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    "inbox": '<polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "arrow_r": '<line x1="4" y1="12" x2="20" y2="12"/><polyline points="14 6 20 12 14 18"/>',
    "cpu": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><line x1="9" y1="1" x2="9" y2="4"/><line x1="15" y1="1" x2="15" y2="4"/><line x1="9" y1="20" x2="9" y2="23"/><line x1="15" y1="20" x2="15" y2="23"/><line x1="20" y1="9" x2="23" y2="9"/><line x1="20" y1="14" x2="23" y2="14"/><line x1="1" y1="9" x2="4" y2="9"/><line x1="1" y1="14" x2="4" y2="14"/>',
}


def svg_icon(name, size=14, color="currentColor"):
    """Render a crisp monochrome outline SVG icon (safe static markup)."""
    body = _SVG_PATHS.get(str(name or "").lower())
    if not body:
        # Clean fallback if caller passed plain text or legacy icon string
        return f'<span aria-hidden="true">{html.escape(str(name))}</span>' if name else ""
    return (
        f'<svg width="{int(size)}" height="{int(size)}" viewBox="0 0 24 24" '
        f'fill="none" stroke="{html.escape(str(color))}" stroke-width="1.7" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" '
        f'style="display:inline-block;vertical-align:-2px;flex-shrink:0;">{body}</svg>'
    )


PAGE_ICONS = {
    "overview": ":material/map:",
    "where_it_fails": ":material/analytics:",
    "time_trends": ":material/trending_up:",
    "customer_impact": ":material/star:",
    "data_quality": ":material/fact_check:",
    "ai_report": ":material/description:",
}

CSS = f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

  html, body, [class*="css"], [data-testid="stAppViewContainer"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    font-variant-numeric: tabular-nums;
    -webkit-font-smoothing: antialiased;
    scroll-behavior: smooth;
  }}

  /* Matte Charcoal Canvas */
  [data-testid="stAppViewContainer"], .stApp {{
    background: {BG_CANVAS};
    color: {TEXT};
    overflow-x: clip !important;
  }}
  /* Prevent harsh Streamlit 33% white-out flash on click reruns */
  [data-stale="true"], .stale-element {{
    opacity: 0.92 !important;
    transition: opacity 150ms cubic-bezier(0.22, 1, 0.36, 1) !important;
  }}
  /* Smooth dark custom scrollbars */
  * {{
    scrollbar-width: thin;
    scrollbar-color: {BORDER_HOVER} transparent;
  }}
  ::-webkit-scrollbar {{
    width: 6px;
    height: 6px;
  }}
  ::-webkit-scrollbar-track {{
    background: transparent;
  }}
  ::-webkit-scrollbar-thumb {{
    background: {BORDER_HOVER};
    border-radius: 999px;
  }}
  ::-webkit-scrollbar-thumb:hover {{
    background: #484F58;
  }}
  /* Smooth hover-only dark Plotly map toolbar */
  [data-testid="stPlotlyChart"] {{
    width: 100% !important;
    max-width: 100% !important;
    overflow: hidden !important;
  }}
  [data-testid="stPlotlyChart"] .modebar-container {{
    opacity: 0;
    transition: opacity 160ms ease;
    top: 6px !important;
    right: 6px !important;
  }}
  [data-testid="stPlotlyChart"]:hover .modebar-container {{
    opacity: 1;
  }}
  [data-testid="stPlotlyChart"] .modebar-group {{
    background: rgba(21, 25, 32, 0.92) !important;
    border: 1px solid {BORDER_HOVER} !important;
    border-radius: 6px !important;
    padding: 2px 4px !important;
    backdrop-filter: blur(6px);
  }}
  [data-testid="stPlotlyChart"] .modebar-btn path {{
    fill: {TEXT_SUB} !important;
  }}
  [data-testid="stPlotlyChart"] .modebar-btn:hover path,
  [data-testid="stPlotlyChart"] .modebar-btn.active path {{
    fill: {TEXT_STRONG} !important;
  }}
  [data-testid="stHeader"] {{
    background: transparent !important;
    height: 1.75rem !important;
    pointer-events: none;
  }}
  /* Hide Streamlit chrome ("Deploy ⋮" button & menu) so UI feels bespoke */
  [data-testid="stAppDeployButton"],
  [data-testid="stMainMenu"],
  [data-testid="stToolbarActions"],
  [data-testid="stDecoration"] {{
    display: none !important;
    visibility: hidden !important;
  }}
  [data-testid="stToolbar"] {{
    right: 0.75rem;
    pointer-events: auto;
  }}

  /* Keep Sidebar Collapse/Expand Control Visible, Crisp, and Never Overlapping Rail */
  [data-testid="stSidebarCollapsedControl"],
  [data-testid="collapsedControl"] {{
    visibility: visible !important;
    opacity: 1 !important;
    pointer-events: auto !important;
    z-index: 1000000 !important;
    top: 0.7rem !important;
    left: 0.6rem !important;
  }}
  [data-testid="stSidebarCollapsedControl"] button,
  [data-testid="collapsedControl"] button {{
    background: {BG_CARD} !important;
    color: {TEXT} !important;
    border: 1px solid {BORDER_HOVER} !important;
    border-radius: 6px !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35) !important;
    transition: border-color 140ms ease, background-color 140ms ease !important;
  }}
  [data-testid="stSidebarCollapsedControl"] button:hover,
  [data-testid="collapsedControl"] button:hover {{
    border-color: {BLUE} !important;
    background: {BG_ELEVATED} !important;
  }}
  [data-testid="stSidebarCollapsedControl"] svg,
  [data-testid="collapsedControl"] svg {{
    color: {TEXT} !important;
    fill: {TEXT} !important;
  }}

  .block-container {{
    padding-top: 1.05rem !important;
    padding-bottom: 1.5rem !important;
    padding-left: 2.85rem !important;
    padding-right: 1.1rem !important;
    max-width: 100% !important;
  }}

  /* Prevent flex columns from squeezing or clipping left/right at any zoom */
  [data-testid="stColumn"] {{
    min-width: 0 !important;
  }}
  /* Keep slim left icon rail crisp & unclipped on desktop/zoomed viewports */
  [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:first-child [data-testid="stPageLink"]):not(:has(.st-key-qa_orders)) > [data-testid="stColumn"]:first-child {{
    min-width: 44px !important;
    flex: 0 0 44px !important;
  }}
  /* Responsive reflow for 3-zone Control Tower cockpit (never hide left/right on zoom!) */
  @media (max-width: 1240px) {{
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-qa_orders) {{
      flex-wrap: wrap !important;
      row-gap: 12px !important;
    }}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-qa_orders) > [data-testid="stColumn"]:nth-child(1) {{
      flex: 1 1 300px !important;
      min-width: 280px !important;
    }}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-qa_orders) > [data-testid="stColumn"]:nth-child(2) {{
      flex: 2 1 500px !important;
      min-width: 340px !important;
    }}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-qa_orders) > [data-testid="stColumn"]:nth-child(3) {{
      flex: 1 1 100% !important;
      min-width: 280px !important;
    }}
  }}
  @media (max-width: 780px) {{
    .block-container {{
      padding-left: 0.75rem !important;
      padding-right: 0.75rem !important;
    }}
    [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-qa_orders) > [data-testid="stColumn"] {{
      flex: 1 1 100% !important;
      min-width: 100% !important;
    }}
  }}
  @keyframes ctFadeIn {{
    from {{ opacity: 0.65; transform: translateY(2px); }}
    to {{ opacity: 1; transform: translateY(0); }}
  }}
  .ct-ecard, .ct-kpi, .ct-summary-banner, .ct-meta-grid, .ct-insight {{
    animation: ctFadeIn 160ms cubic-bezier(0.22, 1, 0.36, 1);
    transition: border-color 140ms ease, background-color 140ms ease;
  }}
  .ct-mono {{
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace !important;
    font-variant-numeric: tabular-nums;
  }}

  /* Calm, Human-Engineered Typography */
  h1 {{
    color: {TEXT_STRONG} !important;
    font-weight: 600 !important;
    letter-spacing: -0.02em !important;
    font-size: 1.18rem !important;
    line-height: 1.25 !important;
    margin: 0 !important;
    padding: 0 !important;
  }}
  h2, h3 {{
    color: {TEXT} !important;
    font-weight: 600 !important;
    letter-spacing: -0.015em !important;
    font-size: 0.96rem !important;
  }}
  [data-testid="stCaptionContainer"] p {{
    color: {MUTED} !important;
    font-size: 0.75rem;
    line-height: 1.4;
  }}

  /* Sidebar */
  [data-testid="stSidebar"] {{
    background: {BG_HEADER};
    border-right: 1px solid {BORDER};
  }}
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
  [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span,
  [data-testid="stSidebar"] h1,
  [data-testid="stSidebar"] h2,
  [data-testid="stSidebar"] h3,
  [data-testid="stSidebar"] label,
  [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{
    color: {TEXT} !important;
    font-size: 0.82rem;
  }}
  [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {{
    color: {MUTED} !important;
    font-size: 0.72rem;
    line-height: 1.35;
  }}
  [data-testid="stSidebar"] input,
  [data-testid="stSidebar"] [data-baseweb="select"] > div,
  [data-testid="stSidebar"] [data-baseweb="input"] > div {{
    background-color: {BG_CARD} !important;
    color: {TEXT} !important;
    border: 1px solid {BORDER_HOVER} !important;
    border-radius: 6px !important;
    font-size: 0.8rem !important;
  }}
  [data-testid="stSidebar"] [data-baseweb="tag"] {{
    background-color: {BG_ELEVATED} !important;
    border: 1px solid {BORDER_HOVER} !important;
    color: {TEXT_STRONG} !important;
    border-radius: 4px !important;
  }}
  [data-testid="stSidebar"] [data-baseweb="tag"] span {{
    color: {TEXT_STRONG} !important;
  }}
  [data-testid="stSidebar"] button {{
    background: {BG_CARD} !important;
    border: 1px solid {BORDER_HOVER} !important;
    color: {TEXT} !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 0.8rem !important;
    width: 100%;
  }}
  [data-testid="stSidebar"] button:hover {{
    background: {BG_ELEVATED} !important;
    border-color: {BLUE} !important;
  }}
  [data-testid="stSidebar"] [data-testid="stNumberInputStepDown"],
  [data-testid="stSidebar"] [data-testid="stNumberInputStepUp"] {{
    background: {BG_ELEVATED} !important;
    color: {TEXT} !important;
    border: none !important;
    width: auto !important;
  }}

  /* Main-area Inputs, Selectboxes, Segmented Controls, Popovers */
  [data-testid="stMain"] input,
  [data-testid="stMain"] [data-baseweb="select"] > div,
  [data-testid="stMain"] [data-baseweb="input"] > div {{
    background-color: {BG_PANEL} !important;
    color: {TEXT} !important;
    border: 1px solid {BORDER} !important;
    border-radius: 6px !important;
    font-size: 0.8rem !important;
  }}
  [data-testid="stMain"] input:focus {{
    border-color: {BORDER_HOVER} !important;
  }}
  [data-testid="stPopover"] > button {{
    background: {BG_PANEL} !important;
    border: 1px solid {BORDER} !important;
    color: {TEXT} !important;
    border-radius: 6px !important;
    font-size: 0.78rem !important;
    font-weight: 500 !important;
    padding: 0.28rem 0.7rem !important;
  }}
  [data-testid="stPopover"] > button:hover {{
    border-color: {BORDER_HOVER} !important;
    background: {BG_ELEVATED} !important;
  }}

  /* Crisp Segmented Controls */
  [data-testid="stSegmentedControl"] [data-baseweb="button-group"],
  [data-testid="stMain"] [data-baseweb="button-group"] {{
    display: flex !important;
    flex-wrap: wrap !important;
    gap: 2px !important;
  }}
  [data-testid="stSegmentedControl"] button,
  [data-testid="stMain"] [data-baseweb="button-group"] button {{
    padding: 3px 9px !important;
    font-size: 11px !important;
    font-weight: 500 !important;
    line-height: 1.25 !important;
    min-height: 1.7rem !important;
    border-radius: 5px !important;
    white-space: nowrap !important;
  }}

  /* Clean Underline Quick Action Tabs (.st-key-qa_*) — Zero Neon Circles */
  [class*="st-key-qa_"] button {{
    background: transparent !important;
    border: none !important;
    border-bottom: 2px solid {BORDER} !important;
    border-radius: 0 !important;
    color: {TEXT_SUB} !important;
    padding: 0.4rem 0.15rem 0.42rem 0.15rem !important;
    font-size: 0.76rem !important;
    font-weight: 500 !important;
    min-height: 2rem !important;
    transition: color 0.15s ease, border-color 0.15s ease;
  }}
  [class*="st-key-qa_"] button:hover {{
    background: transparent !important;
    color: {TEXT_STRONG} !important;
    border-bottom-color: {BORDER_HOVER} !important;
  }}
  [class*="st-key-qa_"] button[kind="primary"] {{
    background: transparent !important;
    color: {TEXT_STRONG} !important;
    font-weight: 600 !important;
    border-bottom: 2px solid {BLUE} !important;
  }}

  /* Scoped Card Selection Buttons (.st-key-pick_*) — Flat Subtle Bar */
  [class*="st-key-pick_"] button {{
    background: transparent !important;
    border: none !important;
    border-bottom: 1px solid {BORDER} !important;
    color: {TEXT_SUB} !important;
    border-radius: 0 !important;
    padding: 0.22rem 0.35rem 0.35rem 0.35rem !important;
    font-size: 0.72rem !important;
    font-weight: 500 !important;
    min-height: 1.55rem !important;
    margin-top: -6px !important;
    margin-bottom: 6px !important;
    text-align: left !important;
  }}
  [class*="st-key-pick_"] button:hover {{
    background: {BG_CARD} !important;
    color: {BLUE} !important;
  }}

  /* Slim Left Icon Rail via st.page_link */
  [data-testid="stPageLink"] a {{
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    border-radius: 6px !important;
    padding: 0.48rem 0.3rem !important;
    margin-bottom: 3px !important;
    color: {MUTED} !important;
    transition: all 0.12s ease;
  }}
  [data-testid="stPageLink"] a:hover {{
    background: {BG_CARD} !important;
    color: {TEXT} !important;
  }}
  [data-testid="stPageLink"] a[aria-current="page"] {{
    background: {BG_CARD} !important;
    border: 1px solid {BORDER} !important;
    border-left: 2px solid {BLUE} !important;
    color: {TEXT_STRONG} !important;
  }}

  /* Brand Header in Sidebar — Calm Monochrome Mark */
  .ct-brand {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 8px 12px 8px;
    margin-bottom: 6px;
    border-bottom: 1px solid {BORDER};
  }}
  .ct-brand-icon {{
    width: 30px;
    height: 30px;
    border-radius: 6px;
    background: {BG_CARD};
    border: 1px solid {BORDER_HOVER};
    display: flex;
    align-items: center;
    justify-content: center;
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600;
    font-size: 0.72rem;
    letter-spacing: 0.04em;
    flex-shrink: 0;
  }}
  .ct-brand-title {{
    color: {TEXT_STRONG};
    font-weight: 600;
    font-size: 0.88rem;
    line-height: 1.15;
  }}
  .ct-brand-sub {{
    color: {MUTED};
    font-size: 0.7rem;
    margin-top: 2px;
  }}

  /* Top Shell Header */
  .ct-shell-emblem {{
    width: 26px;
    height: 26px;
    border-radius: 6px;
    background: {BG_CARD};
    border: 1px solid {BORDER_HOVER};
    display: inline-flex;
    align-items: center;
    justify-content: center;
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.66rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    flex-shrink: 0;
  }}
  .ct-shell-divider {{
    border-bottom: 1px solid {BORDER};
    margin: 0.45rem 0 0.7rem 0;
  }}
  .ct-telemetry-bar {{
    display: flex;
    flex-wrap: wrap;
    justify-content: flex-end;
    align-items: center;
    gap: 12px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
  }}
  .ct-tpill {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: {TEXT_SUB};
    white-space: nowrap;
  }}
  .ct-tpill-dot {{
    width: 6px;
    height: 6px;
    border-radius: 999px;
    display: inline-block;
    background: {MUTED};
  }}
  .ct-tpill-live {{
    color: {TEXT};
  }}
  .ct-tpill-live .ct-tpill-dot {{
    background: {EMERALD};
  }}
  .ct-tpill-filter {{
    color: {BLUE};
    padding: 2px 7px;
    border-radius: 4px;
    background: rgba(88, 166, 255, 0.10);
    border: 1px solid rgba(88, 166, 255, 0.25);
  }}

  /* Hero meta strip under st.title (secondary pages) */
  .ct-hero-meta {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: 0.2rem;
    margin-bottom: 0.9rem;
    padding-bottom: 0.7rem;
    border-bottom: 1px solid {BORDER};
  }}
  .ct-hero-sub {{
    color: {TEXT_SUB};
    font-size: 0.86rem;
  }}
  .ct-badges {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }}
  .ct-badge {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 2px 8px;
    border-radius: 4px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 500;
    background: {BG_CARD};
    color: {TEXT_SUB};
    border: 1px solid {BORDER};
  }}
  .ct-badge-live {{
    color: {EMERALD};
    border-color: rgba(63, 185, 80, 0.30);
    background: rgba(63, 185, 80, 0.08);
  }}
  .ct-badge-filter {{
    color: {AMBER};
    border-color: rgba(210, 153, 34, 0.30);
    background: rgba(210, 153, 34, 0.08);
  }}
  .ct-badge-ai {{
    color: {BLUE};
    border-color: rgba(88, 166, 255, 0.30);
    background: rgba(88, 166, 255, 0.08);
  }}

  /* Section Header & Calm Sentence/Muted Labels */
  .ct-sec-hdr {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 8px;
  }}
  .ct-sec-title {{
    color: {TEXT_STRONG};
    font-size: 0.84rem;
    font-weight: 600;
    letter-spacing: -0.01em;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .ct-sec-badge {{
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.68rem;
    font-weight: 500;
    color: {TEXT_SUB};
    background: {BG_CARD};
    border: 1px solid {BORDER};
    padding: 1px 7px;
    border-radius: 4px;
  }}
  .ct-micro-lbl {{
    color: {MUTED};
    font-size: 0.7rem;
    font-weight: 500;
    letter-spacing: 0.01em;
  }}

  /* Zone 1 Risk Metric — Clean Open Hairline Layout (No Heavy Box) */
  .ct-risk-block {{
    background: transparent;
    border: none;
    border-top: 1px solid {BORDER};
    padding: 10px 2px 2px 2px;
    margin: 8px 0 2px 0;
  }}
  .ct-risk-row {{
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 8px;
    margin-top: 3px;
  }}
  .ct-risk-val {{
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.5rem;
    font-weight: 600;
    line-height: 1.15;
    letter-spacing: -0.02em;
  }}
  .ct-risk-delta-bad {{
    color: {CRIMSON};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
  }}
  .ct-risk-delta-ok {{
    color: {EMERALD};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
  }}

  /* Zone 1 Entity Row Card — Flat Hairline Aesthetic */
  .ct-ecard {{
    background: transparent;
    border: none;
    border-left: 2px solid transparent;
    border-radius: 4px 6px 6px 4px;
    padding: 9px 10px 6px 10px;
    margin-bottom: 2px;
  }}
  .ct-ecard-sel {{
    background: {BG_CARD};
    border-left: 2px solid {BLUE};
  }}
  .ct-ecard-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
  }}
  .ct-ecard-id {{
    display: flex;
    align-items: center;
    gap: 6px;
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 500;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }}
  .ct-pill-late {{
    background: rgba(229, 83, 75, 0.12);
    color: #F08A84;
    border: 1px solid rgba(229, 83, 75, 0.30);
    border-radius: 4px;
    padding: 1px 6px;
    font-family: 'Inter', sans-serif;
    font-size: 0.66rem;
    font-weight: 500;
    flex-shrink: 0;
  }}
  .ct-pill-ok {{
    background: rgba(63, 185, 80, 0.10);
    color: #7EE787;
    border: 1px solid rgba(63, 185, 80, 0.28);
    border-radius: 4px;
    padding: 1px 6px;
    font-family: 'Inter', sans-serif;
    font-size: 0.66rem;
    font-weight: 500;
    flex-shrink: 0;
  }}
  .ct-ecard-route {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-bottom: 6px;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 500;
    color: {TEXT};
  }}
  .ct-ecard-dash {{
    flex: 1;
    display: flex;
    align-items: center;
    color: {MUTED};
  }}
  .ct-ecard-line {{
    flex: 1;
    height: 1px;
    background: {BORDER_HOVER};
  }}
  .ct-ecard-bot {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 0.72rem;
    color: {TEXT_SUB};
  }}
  .ct-ecard-cat {{
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    max-width: 55%;
  }}
  .ct-ecard-metric {{
    display: inline-flex;
    align-items: center;
    gap: 5px;
    color: {TEXT};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.7rem;
    font-weight: 500;
    flex-shrink: 0;
  }}

  /* Zone 4 Summary Banner & Flat Hairline Metadata Grid */
  .ct-summary-banner {{
    background: {BG_PANEL};
    border: none;
    border-left: 2px solid {BLUE};
    padding: 8px 12px;
    font-size: 0.8rem;
    line-height: 1.45;
    color: {TEXT};
    margin: 4px 0 12px 0;
  }}
  .ct-summary-banner-late {{
    border-left-color: {CRIMSON};
  }}
  .ct-summary-banner-ok {{
    border-left-color: {EMERALD};
  }}
  .ct-meta-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px 14px;
    border-top: 1px solid {BORDER};
    border-bottom: 1px solid {BORDER};
    padding: 12px 2px;
    margin: 10px 0 12px 0;
  }}
  .ct-meta-item {{
    min-width: 0;
  }}
  .ct-meta-lbl {{
    color: {MUTED};
    font-size: 0.68rem;
    font-weight: 500;
    margin-bottom: 2px;
  }}
  .ct-meta-val {{
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.76rem;
    font-weight: 500;
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-wrap: anywhere;
  }}
  .ct-dot {{
    width: 6px;
    height: 6px;
    border-radius: 999px;
    display: inline-block;
    flex-shrink: 0;
  }}

  /* Status Pills Row (Zone 2) */
  .ct-status-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    justify-content: flex-end;
  }}

  /* KPI Grid — Clean Tonal Surface, Subtle Hairline Top Accent */
  .ct-kpi-grid {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin-bottom: 0.9rem;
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
    background: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 14px 16px 12px 16px;
    border-top: 2px solid var(--accent, {BORDER_HOVER});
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
    color: {TEXT_SUB};
    font-size: 0.74rem;
    font-weight: 500;
  }}
  .ct-kpi-icon {{
    color: {MUTED};
    display: inline-flex;
    align-items: center;
  }}
  .ct-kpi-value {{
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.46rem;
    font-weight: 600;
    line-height: 1.2;
    letter-spacing: -0.02em;
    overflow-wrap: anywhere;
  }}
  .ct-kpi-sub {{
    color: {MUTED};
    font-size: 0.74rem;
    margin-top: 4px;
    line-height: 1.3;
  }}

  /* Card wrappers via st.container(border=True) — Crisp Technical Corners */
  [data-testid="stVerticalBlockBorderWrapper"] {{
    background: {BG_PANEL};
    border: 1px solid {BORDER} !important;
    border-radius: 8px !important;
  }}

  /* Insight callout */
  .ct-insight {{
    background: {BG_PANEL};
    border: none;
    border-left: 2px solid var(--accent, {BLUE});
    padding: 9px 13px;
    margin: 6px 0 12px 0;
    font-size: 0.84rem;
    color: {TEXT};
    display: flex;
    gap: 9px;
    align-items: flex-start;
    line-height: 1.45;
  }}
  .ct-insight-icon {{
    color: var(--accent, {BLUE});
    line-height: 1.35;
    flex-shrink: 0;
    margin-top: 2px;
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
    background: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 13px 15px;
  }}
  .ct-stage-hot {{
    border-color: rgba(229, 83, 75, 0.55);
    background: linear-gradient(180deg, rgba(229, 83, 75, 0.08) 0%, {BG_PANEL} 60%);
  }}
  .ct-stage-title {{
    font-size: 0.76rem;
    font-weight: 500;
    color: {TEXT_SUB};
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
  }}
  .ct-hot-pill {{
    background: rgba(229, 83, 75, 0.14);
    color: #F08A84;
    border: 1px solid rgba(229, 83, 75, 0.35);
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.64rem;
    font-weight: 600;
    padding: 1px 6px;
    border-radius: 4px;
  }}
  .ct-stage-vals {{
    display: flex;
    justify-content: space-between;
    gap: 10px;
    margin-top: 10px;
    font-family: 'JetBrains Mono', monospace;
  }}
  .ct-stage-num {{
    font-size: 1.2rem;
    font-weight: 600;
    color: {TEXT_STRONG};
  }}
  .ct-stage-num-late {{
    color: {CRIMSON};
  }}
  .ct-stage-lbl {{
    font-family: 'Inter', sans-serif;
    font-size: 0.7rem;
    color: {MUTED};
    font-weight: 500;
  }}
  .ct-stage-gap {{
    margin-top: 8px;
    font-size: 0.74rem;
    font-weight: 500;
    color: {TEXT_SUB};
  }}
  .ct-stage-hot .ct-stage-gap {{
    color: #F08A84;
  }}
  .ct-arrow {{
    display: flex;
    align-items: center;
    justify-content: center;
    color: {MUTED};
  }}

  /* Action cards */
  .ct-actions {{
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 12px;
    margin: 8px 0;
  }}
  @media (max-width: 900px) {{
    .ct-actions {{
      grid-template-columns: 1fr;
    }}
  }}
  .ct-action {{
    background: {BG_PANEL};
    border: 1px solid {BORDER};
    border-top: 2px solid var(--accent, {BORDER_HOVER});
    border-radius: 8px;
    padding: 13px 15px;
    font-size: 0.84rem;
    line-height: 1.45;
    color: {TEXT};
  }}
  .ct-action-num {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 22px;
    height: 22px;
    border-radius: 4px;
    background: {BG_ELEVATED};
    border: 1px solid {BORDER_HOVER};
    color: {TEXT_STRONG};
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.72rem;
    font-weight: 600;
    margin-bottom: 8px;
  }}

  /* Empty state */
  .ct-empty {{
    background: {BG_PANEL};
    border: 1px dashed {BORDER_HOVER};
    border-radius: 8px;
    padding: 26px 20px;
    text-align: center;
    margin: 10px 0;
  }}
  .ct-empty-icon {{
    color: {MUTED};
    margin-bottom: 8px;
    display: flex;
    justify-content: center;
  }}
  .ct-empty-title {{
    font-size: 0.92rem;
    font-weight: 600;
    color: {TEXT_STRONG};
    margin-bottom: 4px;
  }}
  .ct-empty-msg {{
    font-size: 0.8rem;
    color: {TEXT_SUB};
  }}

  /* Tabs polish */
  [data-baseweb="tab-list"] {{
    gap: 4px;
    background: transparent;
    border-bottom: 1px solid {BORDER};
    padding: 0;
    border-radius: 0;
    width: 100%;
    margin-bottom: 12px;
  }}
  [data-baseweb="tab"] {{
    border-radius: 0 !important;
    padding: 7px 14px !important;
    font-weight: 500 !important;
    font-size: 0.82rem !important;
    color: {TEXT_SUB} !important;
    height: auto !important;
    background: transparent !important;
    border: none !important;
  }}
  [aria-selected="true"][data-baseweb="tab"] {{
    background: transparent !important;
    color: {TEXT_STRONG} !important;
    font-weight: 600 !important;
    border-bottom: 2px solid {BLUE} !important;
  }}
  [data-baseweb="tab-highlight"] {{
    display: none !important;
  }}

  /* Download buttons */
  [data-testid="stDownloadButton"] button {{
    border-radius: 6px !important;
    border: 1px solid {BORDER_HOVER} !important;
    background: {BG_CARD} !important;
    color: {TEXT} !important;
    font-weight: 500 !important;
    font-size: 0.78rem !important;
    padding: 0.35rem 0.9rem !important;
  }}
  [data-testid="stDownloadButton"] button:hover {{
    border-color: {BLUE} !important;
    background: {BG_ELEVATED} !important;
    color: {TEXT_STRONG} !important;
  }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown(
        """
        <div class="ct-brand">
          <div class="ct-brand-icon">CT</div>
          <div>
            <div class="ct-brand-title">Control Tower</div>
            <div class="ct-brand-sub">Delivery Operations</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _icon_for_page(page):
    url_path = str(getattr(page, "url_path", "") or "").lower()
    title = str(getattr(page, "title", "") or "").lower()
    for key, icon in PAGE_ICONS.items():
        if key in url_path or key.replace("_", " ") in title:
            return icon
    if "overview" in title or "control tower" in title:
        return PAGE_ICONS["overview"]
    if "where" in title or "region" in title or "route" in title:
        return PAGE_ICONS["where_it_fails"]
    if "trend" in title or "time" in title:
        return PAGE_ICONS["time_trends"]
    if "customer" in title or "review" in title:
        return PAGE_ICONS["customer_impact"]
    if "quality" in title or "audit" in title:
        return PAGE_ICONS["data_quality"]
    if "ai" in title or "brief" in title or "report" in title:
        return PAGE_ICONS["ai_report"]
    return ":material/dashboard:"


def render_shell(pages, active_page, kpis, filter_count=0, date_span="", page_title="Control Tower"):
    """Render shared Control Tower top header bar + slim left icon rail.

    Never invokes st.button so at.button[0] stays strictly 'Reset filters'.
    Returns (rail_col, main_container).
    """
    orders = int((kpis or {}).get("orders") or 0)
    live_cls = "ct-tpill ct-tpill-live" if orders > 0 else "ct-tpill"
    pills = [f'<span class="{live_cls}"><span class="ct-tpill-dot"></span>{orders:,} orders</span>']
    if date_span:
        pills.append(f'<span class="ct-tpill">{html.escape(str(date_span))}</span>')
    if filter_count and int(filter_count) > 0:
        n = int(filter_count)
        pills.append(
            f'<span class="ct-tpill ct-tpill-filter">{n} filter{"s" if n != 1 else ""}</span>'
        )

    hdr_left, hdr_mid, hdr_right = st.columns([0.44, 0.44, 0.12], vertical_alignment="center")
    with hdr_left:
        emblem_col, title_col = st.columns([0.09, 0.91], vertical_alignment="center")
        with emblem_col:
            st.markdown('<div class="ct-shell-emblem">CT</div>', unsafe_allow_html=True)
        with title_col:
            st.title(page_title)
    with hdr_mid:
        st.markdown(f'<div class="ct-telemetry-bar">{"".join(pills)}</div>', unsafe_allow_html=True)
    with hdr_right:
        with st.popover("Filters", use_container_width=True):
            st.caption(
                f"Active filters: {int(filter_count or 0)}"
                + (f" · Span: {date_span}" if date_span else "")
            )
            st.caption("Open the left sidebar (top-left button) to adjust date, state, category, and delay filters.")

    st.markdown('<div class="ct-shell-divider"></div>', unsafe_allow_html=True)

    rail_col, main_container = st.columns([0.042, 0.958], gap="small")
    with rail_col:
        for page in (pages or []):
            title = str(getattr(page, "title", "") or "Page")
            st.page_link(page, label="", help=title, icon=_icon_for_page(page))
    return rail_col, main_container


def section_header(title, badge=None, icon=None):
    prefix = svg_icon(icon, size=14, color=TEXT_SUB) if icon else ""
    badge_html = f'<span class="ct-sec-badge">{html.escape(str(badge))}</span>' if badge else ""
    st.markdown(
        f'<div class="ct-sec-hdr">'
        f'<span class="ct-sec-title">{prefix}{html.escape(str(title))}</span>'
        f'{badge_html}'
        f'</div>',
        unsafe_allow_html=True,
    )


def risk_metric_block(label, value, delta_text="", is_risk=True):
    delta_cls = "ct-risk-delta-bad" if is_risk else "ct-risk-delta-ok"
    delta_html = f'<span class="{delta_cls}">{html.escape(str(delta_text))}</span>' if delta_text else ""
    st.markdown(
        f'<div class="ct-risk-block">'
        f'<div class="ct-micro-lbl">{html.escape(str(label))}</div>'
        f'<div class="ct-risk-row">'
        f'<span class="ct-risk-val">{html.escape(str(value))}</span>'
        f'{delta_html}'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def delay_ring_svg(pct, is_late=True, size=20):
    clamped = max(0.0, min(100.0, float(pct or 0.0)))
    r = 8.5
    circ = 2.0 * 3.14159 * r
    dash = circ * (clamped / 100.0)
    color = CRIMSON if is_late else EMERALD
    return (
        f'<svg width="{int(size)}" height="{int(size)}" viewBox="0 0 24 24" aria-hidden="true">'
        f'<circle cx="12" cy="12" r="{r}" fill="none" stroke="{BORDER_HOVER}" stroke-width="2.4"/>'
        f'<circle cx="12" cy="12" r="{r}" fill="none" stroke="{color}" stroke-width="2.4" '
        f'stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-linecap="round" '
        f'transform="rotate(-90 12 12)"/>'
        f'</svg>'
    )


def ct_entity_card(
    title,
    status_label,
    is_late,
    origin,
    dest,
    subtitle,
    metric_text,
    ring_pct=50.0,
    selected=False,
    icon="package",
):
    """Render a flat, human-engineered Zone 1 entity card (XSS-safe, monochrome SVG icons)."""
    card_cls = "ct-ecard ct-ecard-sel" if selected else "ct-ecard"
    pill_cls = "ct-pill-late" if is_late else "ct-pill-ok"
    ring_html = delay_ring_svg(ring_pct, is_late=is_late)
    icon_html = svg_icon(icon, size=13, color=TEXT_SUB)
    st.markdown(
        f'<div class="{card_cls}">'
        f'<div class="ct-ecard-top">'
        f'<span class="ct-ecard-id">{icon_html}'
        f'<span>{html.escape(str(title))}</span></span>'
        f'<span class="{pill_cls}">{html.escape(str(status_label))}</span>'
        f'</div>'
        f'<div class="ct-ecard-route">'
        f'<span>{html.escape(str(origin))}</span>'
        f'<span class="ct-ecard-dash"><span class="ct-ecard-line"></span>{svg_icon("arrow_r", size=12, color=MUTED)}</span>'
        f'<span>{html.escape(str(dest))}</span>'
        f'</div>'
        f'<div class="ct-ecard-bot">'
        f'<span class="ct-ecard-cat">{html.escape(str(subtitle))}</span>'
        f'<span class="ct-ecard-metric">{ring_html}<span>{html.escape(str(metric_text))}</span></span>'
        f'</div>'
        f'</div>',
        unsafe_allow_html=True,
    )


def summary_banner(text, tone="info"):
    cls = "ct-summary-banner"
    if tone == "late":
        cls += " ct-summary-banner-late"
    elif tone == "ok":
        cls += " ct-summary-banner-ok"
    st.markdown(f'<div class="{cls}">{html.escape(str(text))}</div>', unsafe_allow_html=True)


def metadata_grid(items):
    """Render a clean 2-column hairline key-value grid. Each item is (label, value[, dot_color])."""
    parts = ['<div class="ct-meta-grid">']
    for item in (items or []):
        label = item[0]
        value = item[1]
        dot_color = item[2] if len(item) > 2 else None
        dot_html = (
            f'<span class="ct-dot" style="background:{html.escape(str(dot_color))}"></span>'
            if dot_color
            else ""
        )
        parts.append(
            f'<div class="ct-meta-item">'
            f'<div class="ct-meta-lbl">{html.escape(str(label))}</div>'
            f'<div class="ct-meta-val">{dot_html}<span>{html.escape(str(value))}</span></div>'
            f'</div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def status_pills(late_count, on_time_count):
    st.markdown(
        f'<div class="ct-status-pills">'
        f'<span class="ct-pill-late"><span class="ct-dot" style="background:{CRIMSON};margin-right:5px;"></span>Delayed ({int(late_count):,})</span>'
        f'<span class="ct-pill-ok"><span class="ct-dot" style="background:{EMERALD};margin-right:5px;"></span>On time ({int(on_time_count):,})</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def hero_meta(subtitle, badges=None):
    """Render subtitle + clean status tags directly beneath st.title()."""
    badge_html = ""
    for item in (badges or []):
        label = html.escape(str(item[0]))
        kind = item[1] if len(item) > 1 else ""
        cls = f"ct-badge ct-badge-{html.escape(str(kind))}" if kind else "ct-badge"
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
        accent = TONE_COLORS.get(tone, BORDER_HOVER)
        icon_html = svg_icon(icon, size=14, color=MUTED)
        parts.append(
            f'<div class="ct-kpi" style="--accent:{accent}">'
            f'<div class="ct-kpi-top">'
            f'<span class="ct-kpi-label">{html.escape(str(label))}</span>'
            f'<span class="ct-kpi-icon">{icon_html}</span>'
            f'</div>'
            f'<div class="ct-kpi-value">{html.escape(str(value))}</div>'
            f'<div class="ct-kpi-sub">{html.escape(str(sub))}</div>'
            f'</div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def insight(text, tone="blue", icon="info"):
    accent = TONE_COLORS.get(tone, BLUE)
    icon_html = svg_icon(icon, size=14, color=accent)
    st.markdown(
        f'<div class="ct-insight" style="--accent:{accent}">'
        f'<span class="ct-insight-icon">{icon_html}</span>'
        f'<span>{html.escape(str(text))}</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


def pipeline_strip(stages_df, bottleneck):
    """Render the 3-step delivery journey strip, highlighting the worst bottleneck."""
    specs = [
        ("approval", "1. Payment approval", "card"),
        ("handover", "2. Seller handover", "package"),
        ("transit", "3. Carrier transit", "truck"),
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
        pill = '<span class="ct-hot-pill">Bottleneck</span>' if is_hot else ""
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
            f'<div class="ct-stage-title"><span style="display:inline-flex;align-items:center;gap:6px;">{svg_icon(icon, size=13, color=TEXT_SUB)}{html.escape(label)}</span>{pill}</div>'
            f'<div class="ct-stage-vals">'
            f'<div><div class="ct-stage-lbl">On time</div><div class="ct-stage-num">{fmt_d(on_val)}</div></div>'
            f'<div><div class="ct-stage-lbl">Late</div><div class="ct-stage-num ct-stage-num-late">{fmt_d(late_val)}</div></div>'
            f'</div>'
            f'<div class="ct-stage-gap">{html.escape(gap_txt)}</div>'
            f'</div>'
        )
        if idx < 2:
            parts.append(f'<div class="ct-arrow">{svg_icon("arrow_r", size=14, color=MUTED)}</div>')
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def action_cards(actions):
    accents = [CRIMSON, AMBER, BLUE]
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
        f'<div class="ct-empty-icon">{svg_icon("inbox", size=24, color=MUTED)}</div>'
        f'<div class="ct-empty-title">{html.escape(str(title))}</div>'
        f'<div class="ct-empty-msg">{html.escape(str(message))}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )
