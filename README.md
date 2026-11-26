# Ops ECHO - MVP (Data Demo)

تشغيل:
    python main.py                         # سيناريو المضخة P-101
    python main.py "your ticket text"      # بلاغ آخر
    python -m unittest -v                  # اختبارات معايير القبول

الهيكل:
    data/            بيانات تجريبية مترابطة (assets, history, contracts, sops)
    echo/tools.py    الأدوات (Tools) + TOOL_SCHEMAS لـ function calling
    echo/agents.py   الوكلاء الأربعة (Intake, Memory, Risk Context, Red Team)
    echo/orchestrator.py  المنسّق
    echo/llm.py      ربط اختياري بـ watsonx.ai (Fallback بالقواعد)
