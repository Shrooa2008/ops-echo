"""
llm.py - طبقة LLM اختيارية (IBM watsonx.ai).
إذا ما توفرت المفاتيح أو المكتبة، يرجع None ويشتغل النظام بالقواعد (Fallback).
الإعداد:  pip install ibm-watsonx-ai
          export WATSONX_APIKEY=...  WATSONX_URL=...  WATSONX_PROJECT_ID=...
"""
import os


def generate(prompt: str, max_tokens: int = 400):
    key, url, project = (os.getenv("WATSONX_APIKEY"), os.getenv("WATSONX_URL"),
                         os.getenv("WATSONX_PROJECT_ID"))
    if not (key and url and project):
        return None
    try:
        from ibm_watsonx_ai import Credentials
        from ibm_watsonx_ai.foundation_models import ModelInference

        model = ModelInference(
            model_id=os.getenv("WATSONX_MODEL", "ibm/granite-3-8b-instruct"),
            credentials=Credentials(url=url, api_key=key),
            project_id=project,
            params={"max_new_tokens": max_tokens, "temperature": 0},
        )
        return model.generate_text(prompt=prompt)
    except Exception as e:  # لا نكسر العرض بسبب الشبكة
        print(f"[llm] fallback to rules: {e}")
        return None
