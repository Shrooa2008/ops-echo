"""
app.py — واجهة Streamlit لنظام Ops ECHO
تشغيل: streamlit run app.py
"""
import streamlit as st
from echo.orchestrator import run_case
from echo import tools

# ── ثوابت ─────────────────────────────────────────────────────────────────────
DEFAULT_TICKET = (
    "Mechanical seal leak detected on pump P-101 near discharge, "
    "small drip, vibration slightly higher"
)
EXAMPLE_TICKETS = {
    "🔴 تسرب ميكانيكي — P-101": DEFAULT_TICKET,
    "🟡 اهتزاز مرتفع — P-101": (
        "High vibration alarm on pump P-101 drive end bearing, "
        "vibration above alert level"
    ),
    "⚠️ بلاغ ناقص (اختبار needs_info)": (
        "There is a leak near the discharge area, small drip observed"
    ),
}

RISK_COLOR = {"High": "🔴", "Medium": "🟠", "Low": "🟢"}

# ── إعداد الصفحة ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Ops ECHO",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🛠️ Ops ECHO — مساعد قرار الصيانة")

# ── Session State ─────────────────────────────────────────────────────────────
def _reset_state():
    st.session_state.report = None
    st.session_state.case_id = None
    st.session_state.decision_logged = False
    st.session_state.pending_decision = None  # زر القرار المضغوط

for key, default in {
    "report": None,
    "case_id": None,
    "decision_logged": False,
    "pending_decision": None,
    "ticket_text": DEFAULT_TICKET,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── الشريط الجانبي ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 البلاغ")

    # أزرار الأمثلة السريعة
    st.caption("أمثلة سريعة:")
    for label, text in EXAMPLE_TICKETS.items():
        if st.button(label, use_container_width=True):
            st.session_state.ticket_text = text
            _reset_state()

    st.divider()

    ticket = st.text_area(
        "نص البلاغ",
        value=st.session_state.ticket_text,
        height=160,
        key="ticket_input",
    )

    analyze = st.button("🔍 تحليل البلاغ", type="primary", use_container_width=True)

    if analyze:
        with st.spinner("جارٍ التحليل..."):
            _reset_state()
            state = run_case(ticket)
            st.session_state.report = state["report"]
            st.session_state.case_id = state["case_id"]
            st.session_state.ticket_text = ticket

    st.divider()
    st.caption("decisions_log.jsonl يُكتب في جذر المشروع.")

# ── المحتوى الرئيسي ────────────────────────────────────────────────────────────
rep = st.session_state.report

if rep is None:
    st.info("اختر مثالاً سريعاً أو أدخل بلاغاً في الشريط الجانبي واضغط **تحليل البلاغ**.")
    st.stop()

# ── حالة needs_info ────────────────────────────────────────────────────────────
if rep["status"] == "needs_info":
    st.error("⛔ البلاغ ناقص — لا يمكن إصدار تقرير.")
    st.write(rep["message"])
    st.write("**الحقول الناقصة:**")
    for f in rep["missing_fields"]:
        st.markdown(f"- `{f}`")
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# ① بطاقة الأصل
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("① الأصل والسياق")
a = rep["asset"]
crit = a.get("criticality", "")
crit_badge = f"{RISK_COLOR.get(crit, '⚪')} {crit}"

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("معرّف الأصل", a.get("asset_id", "—"))
col2.metric("النوع", a.get("asset_type", "—"))
col3.metric("الموقع", a.get("location", "—"))
col4.metric("الحرجية", crit_badge)
col5.metric("العرض", rep.get("symptom") or "غير محدد")

st.caption(f"الحالة: {a.get('status', '—')}  |  معرّف الحالة: `{st.session_state.case_id}`")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ② الحالات السابقة وثقة الأدلة
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("② الحالات السابقة وثقة الأدلة")

past = rep["past_cases"]
if not past:
    st.warning("لا توجد سجلات مطابقة في تاريخ الأعطال.")
else:
    for c in past:
        sim_pct = int((c.get("similarity") or 0) * 100)
        # لون الحاوية حسب ثقة الأدلة
        if not c.get("outcome_known"):
            border_color = "#f59e0b"  # برتقالي — نتيجة غير معروفة
        elif sim_pct >= 40:
            border_color = "#3b82f6"  # أزرق — تشابه عالٍ
        else:
            border_color = "#6b7280"  # رمادي — تشابه منخفض

        with st.container(border=True):
            h1, h2, h3 = st.columns([2, 1, 1])
            with h1:
                st.markdown(
                    f"**{c.get('incident_id')}** — {c.get('date')}  "
                    f"&nbsp;&nbsp; `{c.get('similarity_note')}`"
                )
            with h2:
                st.markdown(f"**ثقة الأدلة:** {sim_pct}%")
                st.progress(sim_pct / 100)
            with h3:
                known = c.get("outcome_known")
                st.markdown("✅ نتيجة موثّقة" if known else "⚠️ نتيجة غير معروفة")

            st.markdown(f"**الإجراء:** {c.get('action_taken')}")
            st.markdown(f"**النتيجة:** {c.get('outcome')}")
            st.caption(f"المصدر: `{c.get('source')}`")
            if c.get("caution"):
                st.warning(f"تنبيه: {c['caution']}")

# SOPs المرجعية
if rep.get("sops"):
    with st.expander("📄 الإجراءات والدروس المستفادة المرجعية", expanded=False):
        for d in rep["sops"]:
            st.markdown(f"**[{d['id']}]** القسم {d['section']}")
            st.markdown(f"> {d['text']}")
            st.caption(f"المصدر: `{d['source']}`")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ③ مستوى الخطر
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("③ تقييم الخطر")

risk_lvl = rep["risk_level"]
risk_icon = RISK_COLOR.get(risk_lvl, "⚪")

r1, r2 = st.columns([1, 3])
with r1:
    st.metric("مستوى الخطر", f"{risk_icon} {risk_lvl}")
with r2:
    if rep["risk_factors"]:
        st.markdown("**عوامل الخطر المؤكدة:**")
        for f in rep["risk_factors"]:
            st.markdown(f"- ✅ {f}")
    if rep["unknown_data"]:
        st.markdown("**بيانات ناقصة:**")
        for u in rep["unknown_data"]:
            st.markdown(f"- ❓ {u}")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ④ اعتراضات Red Team
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("④ مراجعة Red Team")

objections = rep.get("red_team", [])
if not objections:
    st.success("لا اعتراضات من Red Team.")
else:
    for o in objections:
        is_objection = o["type"] == "objection"
        icon = "🔴" if is_objection else "🟡"
        label = "اعتراض" if is_objection else "يحتاج تحقق"
        with st.expander(f"{icon} [{label}] {o['title']}", expanded=is_objection):
            st.markdown(o["detail"])
            src = o.get("source") or "insufficient evidence"
            if src == "insufficient evidence":
                st.caption("⚠️ المصدر: لا يوجد دليل كافٍ")
            else:
                st.caption(f"المصدر: `{src}`")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ⑤ التوصية الأولية وملخص watsonx
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("⑤ التوصية والتصعيد")

st.warning(
    f"⚠️ **التوصية الأولية (قاعدة بسيطة — راجع Red Team أعلاه):**\n\n"
    f"{rep['initial_recommendation']}"
)

llm_summary = rep.get("llm_summary")
if llm_summary:
    with st.expander("🤖 ملخص watsonx", expanded=True):
        st.markdown(llm_summary)
else:
    st.caption("watsonx غير مفعّل — النظام يعمل بالقواعد فقط.")

st.divider()

# ══════════════════════════════════════════════════════════════════════════════
# ⑥ أزرار القرار
# ══════════════════════════════════════════════════════════════════════════════
st.subheader("⑥ قرار المشرف")

if st.session_state.decision_logged:
    st.success("✅ تم تسجيل القرار في `decisions_log.jsonl`.")
    st.stop()

DECISION_LABELS = {
    "accept":    "✅ قبول",
    "modify":    "✏️ تعديل",
    "reject":    "❌ رفض",
    "need_info": "❓ طلب معلومات",
}

cols = st.columns(4)
for col, (key, label) in zip(cols, DECISION_LABELS.items()):
    if col.button(label, use_container_width=True):
        st.session_state.pending_decision = key

# ── نموذج التأكيد ───────────────────────────────────────────────────────────
if st.session_state.pending_decision:
    chosen = st.session_state.pending_decision
    st.info(f"القرار المختار: **{DECISION_LABELS[chosen]}**")
    note = st.text_input("ملاحظة (اختيارية):", key="decision_note")
    if st.button("تأكيد القرار", type="primary"):
        tools.log_decision(
            case_id=st.session_state.case_id,
            decision=chosen,
            note=note,
            recommendation=rep["initial_recommendation"],
        )
        st.session_state.decision_logged = True
        st.session_state.pending_decision = None
        st.rerun()
