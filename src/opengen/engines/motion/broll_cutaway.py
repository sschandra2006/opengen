"""
Motion B-Roll Transcript Cutaways Engine for Engine 4 (Motion Graphics Studio).
Aligns visual B-roll cutaway footage over talking-head explainers based on
word-level speech transcript timings and keyword triggers.
"""
from typing import List, Dict, Any, Optional
from pathlib import Path


class BRollCutawayEngine:
    """Synchronizes B-roll video cutaways against spoken transcript timestamps."""

    TRIGGER_KEYWORDS = {
        "finance": ["revenue", "profit", "growth", "margin", "dollars", "kpi"],
        "technology": ["ai", "software", "algorithm", "cloud", "code", "model"],
        "speed": ["instant", "fast", "seconds", "rapid", "velocity"],
        "struggle": ["broken", "problem", "legacy", "manual", "chaos"],
        "security": ["compliance", "risk", "firewall", "safe", "guard"]
    }

    @classmethod
    def match_cutaways_to_transcript(
        cls,
        transcript_words: List[Dict[str, Any]],
        available_broll_clips: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Scans timestamped words for conceptual triggers and produces cutaway overlay directives.
        """
        cutaways = []
        clip_idx = 0

        for word_info in transcript_words:
            w_text = word_info.get("word", "").lower().strip()
            w_start = word_info.get("start", 0.0)
            w_end = word_info.get("end", w_start + 1.5)

            # Check for keyword trigger
            matched_theme = None
            for theme, keywords in cls.TRIGGER_KEYWORDS.items():
                if w_text in keywords:
                    matched_theme = theme
                    break

            if matched_theme and available_broll_clips:
                clip_path = available_broll_clips[clip_idx % len(available_broll_clips)]
                cutaways.append({
                    "theme": matched_theme,
                    "trigger_word": w_text,
                    "start_time": w_start,
                    "duration": 2.2,
                    "broll_clip_path": clip_path,
                    "overlay_mode": "cutaway_pip",  # Picture-in-picture or full-screen cutaway
                    "transition": "fade_in_0.2s"
                })
                clip_idx += 1

        return cutaways
