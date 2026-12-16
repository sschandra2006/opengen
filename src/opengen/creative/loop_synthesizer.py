"""
Seamless Loop Synthesizer & Cadence Bridge.
Inspired by viral retention loop mechanics (@kallawaymarketing, @forseth.ai).

Analyzes video endings to construct seamless audio and narrative loops,
ensuring the final phrase flows directly into the opening hook sentence
to drive Average Watch Time (AWT) above 100%.
"""
from __future__ import annotations

import re
from typing import Dict, Any, List, Optional
from dataclasses import dataclass


@dataclass
class LoopAuditReport:
    loop_score: float  # 0.0 to 10.0
    is_seamless: bool
    transition_type: str
    recommended_bridge: Optional[str]
    crossfade_duration_ms: int


class SeamlessLoopSynthesizer:
    """
    Evaluates and designs seamless script and audio loops for 9:16 short-form video.
    """

    BRIDGE_CONNECTORS = [
        "Which is why...",
        "And that brings us right back to...",
        "Because if you don't do this, you'll never understand...",
        "And the crazy part is...",
        "So whenever you're stuck, just remember..."
    ]

    def audit_loop(self, opening_sentence: str, closing_sentence: str) -> LoopAuditReport:
        """
        Analyzes the narrative and grammatical flow between video conclusion and opening hook.
        """
        clean_open = opening_sentence.strip()
        clean_close = closing_sentence.strip()

        open_lower = clean_open.lower()
        close_lower = clean_close.lower()

        score = 5.0
        transition_type = "abrupt_conclusion"

        # Check for open-ended trailing prepositions or conjunctions
        trailing_connectors = [r"\bto\b$", r"\bwhy\b$", r"\bbecause\b$", r"\bhow\b$", r"\bwith\b$", r"\bthat\b$"]
        has_trailing_connector = any(re.search(pat, close_lower.rstrip(".,!?")) for pat in trailing_connectors)

        if has_trailing_connector:
            score = 9.2
            transition_type = "grammatical_infinity_loop"
        elif any(b.lower() in close_lower for b in ["back to", "starts with", "start here", "all begins"]):
            score = 8.5
            transition_type = "semantic_bridge"
        elif close_lower.endswith((".", "!", "?")):
            # Standard sentence ending, moderate loop
            score = 6.0
            transition_type = "soft_punctuation_stop"

        is_seamless = score >= 8.0
        recommended_bridge = None
        if not is_seamless:
            recommended_bridge = f"End with: '...which is the exact reason why' -> Leads into: '{clean_open}'"

        return LoopAuditReport(
            loop_score=round(score, 1),
            is_seamless=is_seamless,
            transition_type=transition_type,
            recommended_bridge=recommended_bridge,
            crossfade_duration_ms=180
        )

    def generate_infinite_loop_script(self, core_script: str, hook_headline: str) -> Dict[str, str]:
        """
        Re-wraps a script so its closing sentence grammatically attaches to the hook headline.
        """
        cleaned_body = core_script.strip().rstrip(".!?")
        infinite_ending = f"{cleaned_body}... and that is the only reason why"
        return {
            "hook": hook_headline,
            "body": core_script,
            "infinite_ending": infinite_ending,
            "loop_preview": f"{infinite_ending} -> [{hook_headline}]"
        }
