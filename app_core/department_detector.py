
from typing import Dict

DEPARTMENT_KEYWORDS: Dict[str, list] = {
    "HR": [
        "employee", "leave", "notice", "payroll",
        "hr", "policy", "termination"
    ],
    "Finance": [
        "invoice", "payment", "salary", "tax",
        "gst", "finance", "accounts"
    ],
    "Legal": [
        "contract", "agreement", "clause",
        "compliance", "legal", "law"
    ],
    "Operations": [
        "process", "workflow", "operations",
        "procedure", "sop"
    ],
}


def detect_department(text: str) -> str:
    """
    Detects most likely department from document text.
    Returns department name or 'General'.
    """
    text_lower = text.lower()
    scores = {dept: 0 for dept in DEPARTMENT_KEYWORDS}

    for dept, keywords in DEPARTMENT_KEYWORDS.items():
        for kw in keywords:
            scores[dept] += text_lower.count(kw)

    best_match = max(scores, key=scores.get)

    if scores[best_match] == 0:
        return "General"

    return best_match
