# rag_pipeline/answer_generator.py

import re
from typing import List, Optional

from app_core.app_logger import get_logger

logger = get_logger("ANSWER_GENERATOR")


class AnswerGenerator:
    """
    Generates clean, grounded answers from retrieved contexts.
    Uses deterministic rules (no hallucination).
    """

    # --- Simple Hinglish detection keywords ---
    HINGLISH_KEYWORDS = [
        "kitna", "kitne", "din", "ka", "ki", "kya", "kaise",
        "chhod", "chhodu", "company", "notice", "period"
    ]

    def generate(
        self,
        query: str,
        contexts: List[str],
    ) -> str:
        if not contexts:
            return self._fallback(query)

        language = self._detect_language(query)

        # Try extracting known facts
        notice_days = self._extract_notice_period(contexts)
        leave_days = self._extract_leave_days(contexts)

        if notice_days is not None:
            return self._format_notice_answer(notice_days, language)

        if leave_days is not None:
            return self._format_leave_answer(leave_days, language)

        # If nothing matched, safe fallback
        return self._fallback(query, language)

    # ---------- Extraction Logic ----------

    def _extract_notice_period(self, contexts: List[str]) -> Optional[int]:
        """
        Extracts notice period in days if present.
        """
        pattern = re.compile(r"notice period.*?(\d+)\s*days", re.IGNORECASE)

        for text in contexts:
            match = pattern.search(text)
            if match:
                days = int(match.group(1))
                logger.info("Extracted notice period: %d days", days)
                return days

        return None

    def _extract_leave_days(self, contexts: List[str]) -> Optional[int]:
        """
        Extracts paid leave count if present.
        """
        pattern = re.compile(r"(\d+)\s*paid leaves", re.IGNORECASE)

        for text in contexts:
            match = pattern.search(text)
            if match:
                days = int(match.group(1))
                logger.info("Extracted paid leaves: %d days", days)
                return days

        return None

    # ---------- Formatting ----------

    def _format_notice_answer(self, days: int, language: str) -> str:
        if language == "hinglish":
            return (
                f"Agar aap company chhodna chahte ho, "
                f"to aapko {days} din ka notice period serve karna hota hai."
            )
        return f"You are required to serve a notice period of {days} days."

    def _format_leave_answer(self, days: int, language: str) -> str:
        if language == "hinglish":
            return f"Employees ko total {days} paid leaves milte hain."
        return f"Employees are entitled to {days} paid leaves."

    # ---------- Utilities ----------

    def _detect_language(self, query: str) -> str:
        q = query.lower()
        for word in self.HINGLISH_KEYWORDS:
            if word in q:
                return "hinglish"
        return "english"

    def _fallback(self, query: str, language: str = "english") -> str:
        logger.warning("Falling back for query: %s", query)
        if language == "hinglish":
            return (
                "Mujhe is question ka exact answer documents me nahi mila. "
                "Kripya thoda aur clear poochiye."
            )
        return (
            "I could not find an exact answer in the provided documents. "
            "Please try rephrasing your question."
        )
