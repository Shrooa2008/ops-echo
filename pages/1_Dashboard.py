"""
pages/1_Dashboard.py - Overview Dashboard for Ops ECHO.
Displays real metrics from data/*.csv, decisions_log.jsonl, and session-analyzed cases.
"""
import html
import streamlit as st
from echo.orchestrator import run_case
from services.dashboard import (
    get_contract_alerts,
    get_dashboard_metrics,
    load_assets,
    load_decisions_log,
)
from ui.components import DECISION_LABELS, RISK_COLOR, render_app_header, render_kpi_card

render_app_header("Overview Dashboard")

session_cases = st.session_state.get("analyzed_cases", [])
metrics = get_dashboard_metrics(session_cases)
decisions = load_decisions_log()
alerts = get_contract_alerts()
assets = load_assets()

# ==============================================================================
# 1. Top KPI Row (4 Cards — 100% Real Data)
# ==============================================================================
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        "Registered Assets",
        metrics["total_assets"],
        f"{metrics['high_criticality_assets']} High criticality · {metrics['total_historical_incidents']} past incidents",
        accent_color="var(--echo-primary)",
    )
with k2:
    render_kpi_card(
        "Session Analyzed Cases",
        metrics["session_analyzed_count"],
        f"{metrics['high_risk_cases_count']} High risk · {metrics['insufficient_or_blocked_count']} blocked/incomplete",
        accent_color="var(--echo-red)" if metrics["high_risk_cases_count"] > 0 else "var(--echo-primary)",
    )
with k3:
    render_kpi_card(
        "Pending Decisions",
        metrics["pending_decisions_count"],
        "Analyzed cases awaiting supervisor sign-off",
        accent_color="var(--echo-orange)" if metrics["pending_decisions_count"] > 0 else "var(--echo-green)",
    )
with k4:
    render_kpi_card(
        "Logged Decisions",
        metrics["logged_decisions_count"],
        "Persisted in decisions_log.jsonl",
        accent_color="var(--echo-green)",
    )

st.markdown("<br>", unsafe_allow_html=True)

# ==============================================================================
# 2. Quick Actions
# ==============================================================================
st.markdown("#### ⚡ Quick Actions")
qa1, qa2, qa3 = st.columns(3)
with qa1:
    if st.button("🔍 New Ticket Analysis", type="primary", use_container_width=True):
        st.switch_page("pages/2_Maintenance.py")
with qa2:
    if st.button("📜 Case & Decision History", use_container_width=True):
        st.switch_page("pages/3_History.py")
with qa3:
    if st.button("🧪 Run P-101 Seal Leak Demo", use_container_width=True):
        demo_ticket = (
            "Mechanical seal leak detected on pump P-101 near discharge, "
            "small drip, vibration slightly higher"
        )
        with st.spinner("Running P-101 demo analysis..."):
            state = run_case(demo_ticket)
            st.session_state.report = state["report"]
            st.session_state.case_id = state["case_id"]
            st.session_state.decision_logged = False
            st.session_state.pending_decision = None
            st.session_state.ticket_text = demo_ticket
            st.session_state.ticket_input = demo_ticket
            st.session_state.selected_asset = "Unspecified"
            st.session_state.asset_select = "Unspecified"
            st.session_state.analyzed_cases.insert(0, {
                "case_id": state["case_id"],
                "ticket_text": demo_ticket,
                "asset_id": state["report"].get("asset", {}).get("asset_id", "-"),
                "symptom": state["report"].get("symptom", "-"),
                "status": state["report"].get("status", "-"),
                "risk_level": state["report"].get("risk_level", "-"),
                "confidence": state["report"].get("confidence", {}),
                "escalation": state["report"].get("escalation", {}),
                "decision_logged": False,
                "report": state["report"],
            })
        st.switch_page("pages/2_Maintenance.py")

st.divider()

# ==============================================================================
# 3. Analytics & Alerts Row
# ==============================================================================
col_left, col_right = st.columns([1, 1])

with col_left:
    st.markdown("#### 📊 Maintenance & Risk Analytics")
    if metrics["ready_cases_count"] > 0:
        st.caption("Risk distribution across analyzed cases in this session:")
        risk_dist = metrics["session_risk_distribution"]
        st.bar_chart(risk_dist, color="#0f62fe")
    else:
        st.caption("No tickets analyzed in this session yet — showing Asset Criticality distribution from `assets.csv`:")
        crit_dist = metrics["asset_criticality_distribution"]
        st.bar_chart(crit_dist, color="#0f62fe")

    st.markdown("**Recorded Supervisor Decisions (`decisions_log.jsonl`)**")
    if metrics["logged_decisions_count"] > 0:
        dec_dist = metrics["decision_distribution"]
        d_cols = st.columns(4)
        for col, (k, lbl) in zip(d_cols, DECISION_LABELS.items()):
            col.metric(lbl, dec_dist.get(k, 0))
    else:
        st.info("No human decisions have been logged to `decisions_log.jsonl` yet.")

with col_right:
    st.markdown("#### 🚨 Contract & Spare Part Alerts (`contracts_suppliers.csv`)")
    if not alerts:
        st.success("No active contract or spare part alerts.")
    else:
        for a in alerts:
            sev = a["severity"]
            icon = RISK_COLOR.get(sev, "⚪")
            if sev == "High":
                st.error(f"{icon} **{a['asset_id']}** (`{a['contract_id']}`): {a['message']}")
            else:
                st.warning(f"{icon} **{a['asset_id']}** (`{a['contract_id']}`): {a['message']}")

st.divider()

# ==============================================================================
# 4. Recent Session Cases & Registered Assets
# ==============================================================================
st.markdown("#### 🕒 Recent Analyzed Cases (Current Session)")
if not session_cases:
    st.info("Analyze a ticket in **Maintenance Analysis** (or click **Run P-101 Seal Leak Demo** above) to see live session cases here.")
else:
    for idx, c in enumerate(session_cases[:5]):
        cid = c.get("case_id", "-")
        status = c.get("status", "-")
        risk = c.get("risk_level", "-")
        risk_badge = f"{RISK_COLOR.get(risk, '⚪')} {risk}" if risk != "-" else status
        dec_status = "✅ Decided" if c.get("decision_logged") else ("⏳ Pending" if status == "ready_for_human_review" else status)

        c1, c2, c3, c4, c5 = st.columns([1.4, 1.2, 1.4, 1.4, 1.2])
        c1.markdown(f"**`{cid}`**")
        c2.markdown(f"Asset: **{c.get('asset_id', '-')}**")
        c3.markdown(f"Risk: {risk_badge}")
        c4.markdown(dec_status)
        if c5.button("Open Report", key=f"dash_open_{cid}_{idx}", use_container_width=True):
            st.session_state.report = c["report"]
            st.session_state.case_id = cid
            st.session_state.decision_logged = c.get("decision_logged", False)
            st.session_state.pending_decision = None
            st.session_state.ticket_text = c.get("ticket_text", "")
            st.session_state.ticket_input = c.get("ticket_text", "")
            st.switch_page("pages/2_Maintenance.py")

st.markdown("#### 🏭 Asset Registry (`assets.csv`)")
if assets:
    rows_html = "".join(
        f'<tr class="tbl-row-normal">'
        f'<td><code>{html.escape(r.get("asset_id", "-"))}</code></td>'
        f'<td>{html.escape(r.get("asset_type", "-"))}</td>'
        f'<td>{html.escape(r.get("location", "-"))}</td>'
        f'<td>{RISK_COLOR.get(r.get("criticality", ""), "⚪")} {html.escape(r.get("criticality", "-"))}</td>'
        f'<td>{html.escape(r.get("status", "-"))}</td>'
        f'<td>{html.escape(r.get("fluid_type", "-"))}</td>'
        f'</tr>'
        for r in assets
    )
    st.markdown(
        '<div style="overflow-x:auto;">'
        '<table class="echo-table">'
        '<thead><tr>'
        '<th>Asset ID</th><th>Type</th><th>Location</th><th>Criticality</th><th>Status</th><th>Fluid</th>'
        '</tr></thead>'
        f'<tbody>{rows_html}</tbody>'
        '</table></div>',
        unsafe_allow_html=True,
    )
