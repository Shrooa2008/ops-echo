"""
app.py - Main entry point & multipage router for Ops ECHO.
Run: streamlit run app.py
"""
import streamlit as st
from ui.theme import get_theme, inject_theme_css, render_theme_toggle

DEFAULT_TICKET = (
    "Mechanical seal leak detected on pump P-101 near discharge, "
    "small drip, vibration slightly higher"
)

st.set_page_config(
    page_title="Ops ECHO — Maintenance Decision Support",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    st.session_state.setdefault("theme", "dark")
    st.session_state.setdefault("report", None)
    st.session_state.setdefault("case_id", None)
    st.session_state.setdefault("decision_logged", False)
    st.session_state.setdefault("pending_decision", None)
    st.session_state.setdefault("selected_asset", "Unspecified")
    st.session_state.setdefault("ticket_text", DEFAULT_TICKET)
    st.session_state.setdefault("analyzed_cases", [])


_init_session_state()

# Sidebar theme toggle & global CSS
render_theme_toggle()
inject_theme_css(get_theme())

if hasattr(st, "navigation") and hasattr(st, "Page"):
    pg = st.navigation([
        st.Page("pages/1_Dashboard.py", title="Overview Dashboard", icon="📊", default=True),
        st.Page("pages/2_Maintenance.py", title="Maintenance Analysis", icon="🔍"),
        st.Page("pages/3_History.py", title="Case & Decision History", icon="📜"),
    ])
    pg.run()
else:
    # Graceful fallback for older Streamlit versions (< 1.36)
    st.info("Use the sidebar page selector to navigate between Dashboard, Maintenance Analysis, and History.")
