"""
Deterministic Humanizer & Anti-Slop Engine (blader/humanizer + theclaymethod/unslop).
Strips LLM prose tells, em-dash spam, promotional puffery, and cliché UI patterns
at 0 tokens before final artifact rendering.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

AI_PROSE_TELLS = (
    r"\bdelve(?:s|d|ing)?\b",
    r"\btapestry\b",
    r"\btestament to\b",
    r"\bbeacon of\b",
    r"\bunleash(?:es|ed|ing)?\b",
    r"\belevate your\b",
    r"\brevolutioniz(?:e|es|ed|ing)\b",
    r"\bin today'?s fast-paced\b",
    r"\bit is worth noting that\b",
    r"\bgame-?changer\b",
    r"\bsynerg(?:y|ies|istic)\b",
    r"\bmoreover,\s*",
    r"\bfurthermore,\s*",
)

UI_SLOP_PATTERNS = {
    "PURPLE_PINK_GRADIENT_SLOP": r"from-(?:purple|indigo|violet)-\d+.*to-(?:pink|fuchsia|purple)-\d+",
    "GENERIC_PLACEHOLDER_COPY": r"(?:revolutionize your workflow|unlock your potential|seamless experience|lorem ipsum)",
    "INTER_ONLY_MONOTONY": r"font-family:\s*['\"]?Inter['\"]?\s*(?:,|;)",
}


class SentenceRhythmChecker:
    """Detects robotic uniform sentence length cadence across multi-sentence prose."""

    @classmethod
    def audit_rhythm(cls, text: str) -> Dict[str, Any]:
        sentences = [s.strip() for s in re.split(r"[.!?]+", text or "") if len(s.split()) >= 2]
        lengths = [len(s.split()) for s in sentences]
        monotonic = False
        if len(lengths) >= 4:
            for idx in range(len(lengths) - 3):
                win = lengths[idx : idx + 4]
                if max(win) - min(win) <= 2:
                    monotonic = True
                    break
        return {
            "sentence_count": len(lengths),
            "lengths": lengths,
            "is_monotonic": monotonic,
            "violation": (
                "ROBOTIC_CADENCE_MONOTONY: 4+ consecutive sentences share near-identical length; vary pacing."
                if monotonic
                else None
            ),
        }


class HumanizerFilter:
    """Zero-token prose humanizer and UI anti-slop auditor."""

    _TELL_RE = re.compile("|".join(AI_PROSE_TELLS), flags=re.IGNORECASE)

    @classmethod
    def audit_prose(cls, text: str) -> Dict[str, Any]:
        from opengen.native_bridge import native_scan_ai_tells

        native_hit = native_scan_ai_tells(text)
        if native_hit is not None:
            unique_tells, tells_count = native_hit
        else:
            tells = cls._TELL_RE.findall(text)
            tells_count = len(tells)
            unique_tells = sorted(set(t.lower().strip() for t in tells))

        em_dashes = text.count("—") + text.count("--")
        violations: List[str] = []
        if tells_count:
            violations.append(f"AI_PROSE_TELLS: Found {', '.join(unique_tells[:5])}")
        if em_dashes > max(2, len(text.split()) // 60):
            violations.append(f"EM_DASH_SPAM: {em_dashes} em-dashes detected; replace with natural punctuation.")
        rhythm = SentenceRhythmChecker.audit_rhythm(text)
        if rhythm["violation"]:
            violations.append(rhythm["violation"])
        return {
            "passed": len(violations) == 0,
            "tells_count": tells_count,
            "em_dashes": em_dashes,
            "rhythm": rhythm,
            "violations": violations,
        }

    @classmethod
    def humanize_text(cls, text: str) -> str:
        """Removes statistical AI tells and normalizes excessive em-dashes."""
        from opengen.native_bridge import native_humanize_prose

        fast = native_humanize_prose(text)
        if fast is not None:
            return fast
        cleaned = cls._TELL_RE.sub("", text)
        cleaned = re.sub(r"\s*—\s*", ", ", cleaned)
        cleaned = re.sub(r"\s{2,}", " ", cleaned)
        cleaned = re.sub(r"\s+([,.;!?])", r"\1", cleaned)
        return cleaned.strip()

    @classmethod
    def audit_ui_slop(cls, html_or_jsx: str) -> List[str]:
        hits: List[str] = []
        for code, pattern in UI_SLOP_PATTERNS.items():
            if re.search(pattern, html_or_jsx, flags=re.IGNORECASE):
                hits.append(f"UNSLOP_{code}: Generic AI UI cliché matched '{code}'.")
        return hits
