"""
ui/theme.py - Dark Industrial & Light Enterprise themes for Ops ECHO.
Uses CSS variables so risk colors (High/Medium/Low) and cards remain consistent and legible.
"""
import streamlit as st

DARK_VARS = """
    --echo-bg:           #161616;
    --echo-surface:      #262626;
    --echo-surface2:     #393939;
    --echo-border:       #525252;
    --echo-text:         #f4f4f4;
    --echo-muted:        #a8a8a8;
    --echo-primary:      #0f62fe;
    --echo-primary-hov:  #0353e9;
    --echo-ev-active-bg: #0f3b8c;
    --echo-tbl-head-bg:  #0f3b8c;
    --echo-tbl-head-fg:  #ffffff;
    --echo-row-orange:   #3d1f00;
    --echo-demo-bg:      #473100;
    --echo-green:        #24a148;
    --echo-red:          #da1e28;
    --echo-orange:       #ff832b;
    --echo-yellow:       #f1c21b;
    --echo-card-shadow:  0 2px 6px rgba(0, 0, 0, 0.35);
"""

LIGHT_VARS = """
    --echo-bg:           #f4f7fb;
    --echo-surface:      #ffffff;
    --echo-surface2:     #edf2f7;
    --echo-border:       #cbd5e1;
    --echo-text:         #0f172a;
    --echo-muted:        #475569;
    --echo-primary:      #0f62fe;
    --echo-primary-hov:  #0353e9;
    --echo-ev-active-bg: #dbeafe;
    --echo-tbl-head-bg:  #1e3a8a;
    --echo-tbl-head-fg:  #ffffff;
    --echo-row-orange:   #ffedd5;
    --echo-demo-bg:      #fef3c7;
    --echo-green:        #15803d;
    --echo-red:          #dc2626;
    --echo-orange:       #ea580c;
    --echo-yellow:       #b45309;
    --echo-card-shadow:  0 2px 6px rgba(15, 23, 42, 0.08);
"""


def get_theme() -> str:
    """Returns current theme ('dark' or 'light'), initializing default to 'dark'."""
    if "theme" not in st.session_state:
        st.session_state["theme"] = "dark"
    return st.session_state["theme"]


def render_theme_toggle() -> str:
    """Renders a clean Dark / Light mode toggle in the sidebar."""
    current = get_theme()
    is_light = current == "light"
    use_light = st.sidebar.toggle(
        "☀️ Light Enterprise Mode" if is_light else "🌙 Dark Industrial Mode",
        value=is_light,
        key="theme_toggle_widget",
        help="Switch between Dark Industrial and Light Enterprise themes",
    )
    new_theme = "light" if use_light else "dark"
    if new_theme != current:
        st.session_state["theme"] = new_theme
        st.rerun()
    return new_theme


def inject_theme_css(theme: str | None = None) -> None:
    """Injects theme CSS variables and responsive component styles."""
    active = theme or get_theme()
    vars_block = LIGHT_VARS if active == "light" else DARK_VARS

    css = f"""
    <style>
    :root {{
        {vars_block}
    }}

    /* Global App & Text */
    html, body, [data-testid="stAppViewContainer"], [data-testid="stMain"], [class*="css"] {{
        font-family: 'IBM Plex Sans', system-ui, -apple-system, sans-serif !important;
        background-color: var(--echo-bg) !important;
        color: var(--echo-text) !important;
    }}

    [data-testid="stHeader"] {{
        background-color: var(--echo-bg) !important;
    }}

    /* Sidebar */
    section[data-testid="stSidebar"] {{
        background-color: var(--echo-surface) !important;
        border-right: 1px solid var(--echo-border) !important;
    }}
    section[data-testid="stSidebar"] * {{
        color: var(--echo-text);
    }}

    /* Metric Cards */
    div[data-testid="stMetric"] {{
        background-color: var(--echo-surface) !important;
        border: 1px solid var(--echo-border) !important;
        border-radius: 6px !important;
        padding: 12px 16px !important;
        box-shadow: var(--echo-card-shadow);
    }}
    div[data-testid="stMetric"] label, div[data-testid="stMetricLabel"] {{
        color: var(--echo-muted) !important;
    }}
    div[data-testid="stMetricValue"] {{
        color: var(--echo-text) !important;
        white-space: normal !important;
        overflow-wrap: anywhere !important;
    }}

    /* Primary Buttons */
    div[data-testid="stButton"] > button[kind="primary"],
    div[data-testid="stFormSubmitButton"] > button[kind="primary"] {{
        background-color: var(--echo-primary) !important;
        border-color: var(--echo-primary) !important;
        color: #ffffff !important;
        font-weight: 600 !important;
    }}
    div[data-testid="stButton"] > button[kind="primary"]:hover,
    div[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {{
        background-color: var(--echo-primary-hov) !important;
    }}

    /* Secondary Buttons */
    div[data-testid="stButton"] > button[kind="secondary"] {{
        background-color: var(--echo-surface) !important;
        border: 1px solid var(--echo-border) !important;
        color: var(--echo-text) !important;
    }}
    div[data-testid="stButton"] > button[kind="secondary"]:hover {{
        border-color: var(--echo-primary) !important;
    }}

    /* Divider */
    hr {{
        border-color: var(--echo-border) !important;
    }}

    /* Progress Bar */
    div[data-testid="stProgress"] > div > div {{
        background-color: var(--echo-primary) !important;
    }}

    /* Custom KPI Card */
    .echo-kpi-card {{
        background-color: var(--echo-surface);
        border: 1px solid var(--echo-border);
        border-radius: 8px;
        padding: 14px 16px;
        box-shadow: var(--echo-card-shadow);
        height: 100%;
    }}
    .echo-kpi-title {{
        font-size: 12px;
        font-weight: 600;
        color: var(--echo-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 6px;
    }}
    .echo-kpi-value {{
        font-size: 28px;
        font-weight: 700;
        color: var(--echo-text);
        line-height: 1.15;
    }}
    .echo-kpi-sub {{
        font-size: 12px;
        color: var(--echo-muted);
        margin-top: 6px;
    }}

    /* Non-truncating Asset & Context Cards */
    .echo-asset-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
        gap: 10px;
        margin-bottom: 8px;
    }}
    .echo-asset-card {{
        background-color: var(--echo-surface);
        border: 1px solid var(--echo-border);
        border-radius: 6px;
        padding: 12px 14px;
        box-shadow: var(--echo-card-shadow);
    }}
    .echo-asset-label {{
        font-size: 11px;
        font-weight: 600;
        color: var(--echo-muted);
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 4px;
    }}
    .echo-asset-val {{
        font-size: 15px;
        font-weight: 600;
        color: var(--echo-text);
        white-space: normal;
        word-break: break-word;
        line-height: 1.35;
    }}

    /* Agent Pipeline Workflow Badges */
    .agent-active {{
        background-color: var(--echo-primary);
        color: #ffffff !important;
        border-radius: 6px;
        padding: 10px 6px;
        text-align: center;
        font-size: 13px;
        box-shadow: var(--echo-card-shadow);
    }}
    .agent-active * {{
        color: #ffffff !important;
    }}
    .agent-inactive {{
        background-color: var(--echo-surface2);
        color: var(--echo-muted);
        border: 1px solid var(--echo-border);
        border-radius: 6px;
        padding: 10px 6px;
        text-align: center;
        font-size: 13px;
    }}
    .agent-status-pill {{
        display: inline-block;
        font-size: 10px;
        font-weight: 600;
        padding: 1px 6px;
        border-radius: 10px;
        margin-top: 4px;
        background-color: rgba(255, 255, 255, 0.18);
    }}

    /* Table Row Colors */
    .echo-table {{
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
        border: 1px solid var(--echo-border);
    }}
    .echo-table thead tr {{
        background-color: var(--echo-tbl-head-bg);
        color: var(--echo-tbl-head-fg);
    }}
    .echo-table th, .echo-table td {{
        padding: 8px 10px;
        border-bottom: 1px solid var(--echo-border);
        color: var(--echo-text);
    }}
    .echo-table th {{
        color: var(--echo-tbl-head-fg) !important;
    }}
    .tbl-row-normal {{ background-color: var(--echo-surface); }}
    .tbl-row-grey   {{ background-color: var(--echo-surface2); color: var(--echo-muted); }}
    .tbl-row-orange {{ background-color: var(--echo-row-orange); border-left: 3px solid var(--echo-orange); }}

    /* Evidence Cards */
    .ev-active {{
        background-color: var(--echo-ev-active-bg);
        border: 1px solid var(--echo-primary);
        border-radius: 6px;
        padding: 8px 4px;
        text-align: center;
        font-size: 12px;
        color: var(--echo-text);
    }}
    .ev-inactive {{
        background-color: var(--echo-surface2);
        border: 1px solid var(--echo-border);
        border-radius: 6px;
        padding: 8px 4px;
        text-align: center;
        font-size: 12px;
        color: var(--echo-muted);
    }}

    /* Data Demo Badge */
    .data-demo-badge {{
        display: inline-block;
        background-color: var(--echo-demo-bg);
        color: var(--echo-yellow);
        border: 1px solid var(--echo-yellow);
        border-radius: 4px;
        padding: 2px 10px;
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.04em;
        margin-left: 10px;
        vertical-align: middle;
    }}

    /* Risk Pills */
    .risk-pill {{
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 12px;
        font-weight: 600;
    }}
    .risk-high   {{ background-color: rgba(218, 30, 40, 0.18); color: var(--echo-red); border: 1px solid var(--echo-red); }}
    .risk-medium {{ background-color: rgba(255, 131, 43, 0.18); color: var(--echo-orange); border: 1px solid var(--echo-orange); }}
    .risk-low    {{ background-color: rgba(36, 161, 72, 0.18); color: var(--echo-green); border: 1px solid var(--echo-green); }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
