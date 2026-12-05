"""
pages/3_History.py - Case & Decision History page for Ops ECHO.
Allows searching, filtering, exporting decisions_log.jsonl, and reopening session reports.
"""
import csv
import html
import io
import streamlit as st
from services.dashboard import filter_decisions, load_decisions_log
from ui.components import DECISION_LABELS, RISK_COLOR, render_app_header

render_app_header("Case & Decision History")

tab_decisions, tab_session = st.tabs([
    "📜 Persisted Supervisor Decisions",
    "🧪 Session Analyzed Cases",
])

# ==============================================================================
# Tab 1: Persisted Decisions (decisions_log.jsonl)
# ==============================================================================
with tab_decisions:
    all_decisions = load_decisions_log()

    f1, f2, f3 = st.columns([2, 1.2, 1])
    with f1:
        search_q = st.text_input(
            "Search by Case ID, recommendation, or note",
            placeholder="e.g. CASE- or seal",
            key="hist_search",
        )
    with f2:
        dec_filter = st.selectbox(
            "Filter by Decision",
            options=["All", "accept", "modify", "reject", "need_info"],
            format_func=lambda x: "All Decisions" if x == "All" else DECISION_LABELS.get(x, x),
            key="hist_filter",
        )
    with f3:
        st.markdown("<br>", unsafe_allow_html=True)
        if all_decisions:
            buf = io.StringIO()
            writer = csv.DictWriter(
                buf,
                fieldnames=["case_id", "timestamp", "decision", "recommendation", "note", "actual_outcome"],
            )
            writer.writeheader()
            for row in all_decisions:
                writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
            st.download_button(
                "⬇️ Export CSV",
                data=buf.getvalue(),
                file_name="ops_echo_decisions.csv",
                mime="text/csv",
                use_container_width=True,
            )

    filtered = filter_decisions(all_decisions, search_query=search_q, decision_filter=dec_filter)

    if not all_decisions:
        st.info("No decisions recorded in `decisions_log.jsonl` yet. Analyze a ticket and confirm a decision to see it here.")
    elif not filtered:
        st.warning("No decisions match your current search/filter.")
    else:
        st.caption(f"Showing **{len(filtered)}** of **{len(all_decisions)}** recorded decisions (newest first).")
        rows_html = ""
        for d in filtered:
            dec_key = d.get("decision", "-")
            dec_label = DECISION_LABELS.get(dec_key, dec_key)
            rows_html += f"""
            <tr class="tbl-row-normal">
                <td><code>{html.escape(str(d.get('case_id', '-')))}</code></td>
                <td>{html.escape(str(d.get('timestamp', '-')))}</td>
                <td><b>{html.escape(dec_label)}</b></td>
                <td>{html.escape(str(d.get('recommendation', '-')))}</td>
                <td>{html.escape(str(d.get('note') or '—'))}</td>
            </tr>"""

        st.markdown(
            '<div style="overflow-x:auto;">'
            '<table class="echo-table">'
            '<thead><tr>'
            '<th>Case ID</th><th>Timestamp</th><th>Decision</th><th>Initial Recommendation</th><th>Supervisor Note</th>'
            '</tr></thead>'
            f'<tbody>{rows_html}</tbody>'
            '</table></div>',
            unsafe_allow_html=True,
        )

# ==============================================================================
# Tab 2: Session Analyzed Cases
# ==============================================================================
with tab_session:
    session_cases = st.session_state.get("analyzed_cases", [])
    if not session_cases:
        st.info("No cases analyzed in this session yet.")
    else:
        for idx, c in enumerate(session_cases):
            cid = c.get("case_id", "-")
            status = c.get("status", "-")
            risk = c.get("risk_level", "-")
            conf = c.get("confidence", {})
            conf_str = f"{conf.get('found', 0)}/{conf.get('total', 6)}" if conf else "—"
            risk_badge = f"{RISK_COLOR.get(risk, '⚪')} {risk}" if risk != "-" else status

            with st.container(border=True):
                col1, col2, col3, col4, col5 = st.columns([1.3, 1.1, 1.3, 1.2, 1.2])
                col1.markdown(f"**`{cid}`**")
                col2.markdown(f"Asset: **{c.get('asset_id', '-')}**")
                col3.markdown(f"Risk: {risk_badge}")
                col4.markdown(f"Evidence: **{conf_str}**")
                if col5.button("Open Report", key=f"hist_open_{cid}_{idx}", use_container_width=True):
                    st.session_state.report = c["report"]
                    st.session_state.case_id = cid
                    st.session_state.decision_logged = c.get("decision_logged", False)
                    st.session_state.pending_decision = None
                    st.session_state.ticket_text = c.get("ticket_text", "")
                    st.session_state.ticket_input = c.get("ticket_text", "")
                    st.switch_page("pages/2_Maintenance.py")
                st.caption(f"Ticket: {c.get('ticket_text', '-')}")
