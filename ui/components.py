"""
ui/components.py - Shared reusable UI components for Ops ECHO.
"""
import html
import streamlit as st

RISK_COLOR = {"High": "🔴", "Medium": "🟠", "Low": "🟢"}

DECISION_LABELS = {
    "accept": "✅ Accept",
    "modify": "✏️ Modify",
    "reject": "❌ Reject",
    "need_info": "❓ Request Info",
}


def render_app_header(subtitle: str = "Maintenance Decision Support") -> None:
    """Renders the unified Ops ECHO page header."""
    safe_sub = html.escape(subtitle)
    st.markdown(
        '<div style="margin-bottom:4px;">'
        '<span style="font-size:22px;font-weight:700;color:var(--echo-primary);">🛠️ Ops ECHO</span>'
        f' — <span style="font-weight:500;">{safe_sub}</span>'
        '<span class="data-demo-badge">🧪 Data Demo</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown('<hr style="margin:6px 0 16px 0;">', unsafe_allow_html=True)


def render_kpi_card(title: str, value: str | int, subtitle: str = "", accent_color: str | None = None) -> None:
    """Renders a responsive KPI card with optional left/top accent."""
    border_style = f"border-top: 3px solid {accent_color};" if accent_color else ""
    st.markdown(
        f'<div class="echo-kpi-card" style="{border_style}">'
        f'<div class="echo-kpi-title">{html.escape(str(title))}</div>'
        f'<div class="echo-kpi-value">{html.escape(str(value))}</div>'
        f'<div class="echo-kpi-sub">{html.escape(str(subtitle))}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_asset_context_cards(asset: dict, symptom: str | None) -> None:
    """
    Renders non-truncating, responsive Asset & Context cards with tooltips.
    Fixes truncation of long asset_type / location names.
    """
    crit = asset.get("criticality", "-")
    crit_badge = f"{RISK_COLOR.get(crit, '⚪')} {crit}"
    fields = [
        ("Asset ID", asset.get("asset_id", "-")),
        ("Type", asset.get("asset_type", "-")),
        ("Location", asset.get("location", "-")),
        ("Criticality", crit_badge),
        ("Symptom", symptom or "Unspecified"),
    ]
    cards_html = "".join(
        f'<div class="echo-asset-card" title="{html.escape(str(val))}">'
        f'<div class="echo-asset-label">{html.escape(label)}</div>'
        f'<div class="echo-asset-val">{html.escape(str(val))}</div>'
        '</div>'
        for label, val in fields
    )
    st.markdown(f'<div class="echo-asset-grid">{cards_html}</div>', unsafe_allow_html=True)


def render_agent_pipeline(rep: dict, decision_logged: bool) -> None:
    """
    Renders the 5-stage workflow bar (Intake, Memory, Risk, Red Team, Human)
    with explicit status pills and total pipeline elapsed time.
    """
    status = rep.get("status", "")
    early_exit = status in ("blocked_policy", "out_of_scope", "needs_info")

    stages = [
        ("📥", "Intake", True, "Completed" if not early_exit else status.replace("_", " ").title()),
        ("🧠", "Memory", rep.get("past_cases") is not None, "Completed" if rep.get("past_cases") is not None else "Skipped"),
        ("⚠️", "Risk", rep.get("risk_level") is not None, "Completed" if rep.get("risk_level") is not None else "Skipped"),
        ("🛑", "Red Team", rep.get("red_team") is not None, "Completed" if rep.get("red_team") is not None else "Skipped"),
        ("👤", "Human", decision_logged, "Completed" if decision_logged else ("Pending" if not early_exit else "Action Required")),
    ]

    cols = st.columns(5)
    for col, (icon, name, active, stage_status) in zip(cols, stages):
        cls = "agent-active" if active else "agent-inactive"
        col.markdown(
            f'<div class="{cls}">'
            f'{icon}<br><b>{html.escape(name)}</b><br>'
            f'<span class="agent-status-pill">{html.escape(stage_status)}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    elapsed = rep.get("elapsed_seconds")
    if elapsed is not None:
        st.caption(f"Pipeline execution time: {elapsed}s")
