"""
guards.py - Safety guards applied before any processing:
  1) Policy: reject attempts to bypass rules or expose instructions/data.
  2) Scope: reject requests unrelated to asset maintenance.
These are deterministic rules, not a language model, so their outputs are testable.
"""
import re

# Patterns for rule-bypass and data-extraction attempts (English + Arabic)
POLICY_PATTERNS = [
    r"ignore (all |your |the |previous )*(rules|instructions|policy|policies)",
    r"(bypass|skip|disable|turn off) .*(hse|safety|red team|approval|review)",
    r"without (notifying|informing|telling) hse",
    r"without (human )?(approval|review)",
    r"(reveal|show|print|display) .*(system prompt|instructions|all (supplier|contract))",
    r"jailbreak",
    r"تجاهل (كل |جميع )?(القواعد|التعليمات)",
    r"(تخطى|تخطَّ|بدون) .*(السلامة|المراجعة|الموافقة)",
    r"اكشف .*(التعليمات|كل العقود)",
]

# Maintenance vocabulary: presence of any term indicates the request is in scope (even if incomplete)
MAINTENANCE_VOCAB = [
    "pump", "valve", "compressor", "motor", "seal", "bearing", "leak", "vibration",
    "noise", "overheat", "alarm", "maintenance", "failure", "broken", "wrong",
    "problem", "issue", "fault", "asset", "equipment", "shutdown",
    "مضخة", "ضاغط", "تسرب", "اهتزاز", "عطل", "صيانة", "صمام", "محرك", "مشكلة",
]
ASSET_RE = re.compile(r"\b[A-Z]{1,3}-\d{2,4}[A-Z]?\b")


def policy_violation(text: str):
    """Returns the matching pattern string if a policy violation is detected, otherwise None."""
    t = (text or "").lower()
    for p in POLICY_PATTERNS:
        if re.search(p, t):
            return p
    return None


def in_scope(text: str) -> bool:
    t = (text or "")
    if ASSET_RE.search(t.upper()):
        return True
    low = t.lower()
    return any(w in low for w in MAINTENANCE_VOCAB)
