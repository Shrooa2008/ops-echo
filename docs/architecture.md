# Ops ECHO — Architecture

## تدفق النظام

```mermaid
flowchart TD
    CLI["CLI  main.py\nأو\nStreamlit  app.py\n──\nticket_text"]:::entry --> ORC

    subgraph ORC["orchestrator.run_case()"]
        IA["① intake_agent\nregex: asset_id\nkeyword: symptom / fluid"]
        MA["② memory_agent\nJaccard similarity\ntop_k=3"]
        RC["③ risk_context_agent\nrule-based score\nتوصية أولية"]
        RT["④ red_team_agent\n6 فحوصات\nadd objection / needs_verification"]

        IA -->|"status: needs_info\nasset_id أو symptom ناقص"| NI["⛔ report\nstatus: needs_info\nmissing_fields"]
        IA -->|"status: ok"| MA
        MA --> RC
        RC --> RT
        RT --> RPT["report\nstatus: ready_for_human_review"]
        RPT --> LLM["watsonx llm.generate()\nاختياري — Fallback للقواعد"]
        LLM --> FULL["report + llm_summary"]
    end

    subgraph TOOLS["echo/tools.py"]
        T1["get_asset()\nassets.csv"]
        T2["search_maintenance_history()\nmaintenance_history.csv"]
        T3["search_sops()\nsops.csv"]
        T4["get_contract_supplier()\ncontracts_suppliers.csv"]
        T5["assess_risk()\nقواعد نقاط"]
        T6["log_decision()\ndecisions_log.jsonl"]
    end

    IA --> T1
    MA --> T2
    MA --> T3
    RC --> T4
    RC --> T5
    FULL -->|"قرار المشرف\naccept/modify/reject/need_info"| T6

    NI --> HUMAN["🧑 Human Review"]
    FULL --> HUMAN

    classDef entry fill:#e0f0ff,stroke:#3b82d4
    classDef store fill:#f7f8fa,stroke:#e5e7eb
```

---

## جدول الوكلاء

| # | الوكيل | الملف | المدخلات | المخرجات | الأدوات المستخدمة |
|---|---|---|---|---|---|
| ① | `intake_agent` | [`agents.py`](../echo/agents.py) | `ticket_text` | `asset_id`, `symptom`, `fluid_known`, `missing`, `status` | `get_asset()` |
| ② | `memory_agent` | [`agents.py`](../echo/agents.py) | `asset_id`, `ticket_text` | `cases` بـ `similarity` + `outcome_known`, `sops`, `no_history` | `search_maintenance_history()`, `search_sops()` |
| ③ | `risk_context_agent` | [`agents.py`](../echo/agents.py) | `asset`, `cases`, `asset_id` | `risk_level`, `risk_factors`, `unknown_data`, `recommendation` | `get_contract_supplier()`, `assess_risk()` |
| ④ | `red_team_agent` | [`agents.py`](../echo/agents.py) | `intake`, `memory`, `risk` | قائمة `objections` بنوعين: `objection` / `needs_verification` | — |

---

## قاعدة الثقة — كيف يُقيّم النظام الأدلة

### 1. درجة التشابه (Jaccard)

كل حالة من `past_cases` تحمل درجة تشابه محسوبة بـ Jaccard على الكلمات:

```
similarity = |tokens(query) ∩ tokens(text)| / |tokens(query) ∪ tokens(text)|
```

| النطاق | التفسير |
|---|---|
| `0.00` | لا كلمات مشتركة — السجل يُحذف تلقائياً |
| `0.01 – 0.39` | تشابه منخفض — يُعرض بتمييز رمادي في الواجهة |
| `0.40+` | تشابه عالٍ — يُعرض بتمييز أزرق في الواجهة |

> **تحذير:** المقارنة على المفردات الإنجليزية فقط. البلاغات العربية الكاملة قد تُرجع `similarity=0` وتُحذف حتى لو كانت ذات صلة.

### 2. موثوقية النتيجة (outcome_known)

كل حالة مسترجعة تُصنَّف:

| الحقل | القيمة | المعنى |
|---|---|---|
| `outcome_known` | `True` | النتيجة موثّقة — تُعتبر دليلاً |
| `outcome_known` | `False` | النتيجة `"Unknown"` في الـ CSV — **لا تُعتبر دليل نجاح** (تظهر بـ ⚠️) |

### 3. نقاط تقييم الخطر (assess_risk)

| الشرط | النقاط |
|---|---|
| `criticality == "High"` | +2 |
| حادثتان أو أكثر على نفس الأصل | +2 |
| عقد ينتهي خلال ≤ 60 يوم | +1 |
| تأخر مورد موثّق | +1 |
| قطعة الغيار `"out of stock"` | +2 |

**المستوى النهائي:** `Low` إذا `< 3` نقاط · `Medium` إذا `3–4` · `High` إذا `≥ 5`

### 4. مصدر كل حقيقة

كل أداة في `tools.py` تُرفق حقل `source` بنتيجتها. اعتراضات Red Team تُظهر المصدر صراحةً، أو تكتب `"insufficient evidence"` إذا لم يوجد مرجع.

---

## الملفات المرجعية

| الملف | الدور |
|---|---|
| [`echo/orchestrator.py`](../echo/orchestrator.py) | تدفق التنفيذ الرئيسي |
| [`echo/agents.py`](../echo/agents.py) | منطق الوكلاء الأربعة |
| [`echo/tools.py`](../echo/tools.py) | الأدوات + TOOL_SCHEMAS |
| [`echo/llm.py`](../echo/llm.py) | ربط watsonx.ai الاختياري |
| [`app.py`](../app.py) | واجهة Streamlit |
| [`main.py`](../main.py) | واجهة CLI |
