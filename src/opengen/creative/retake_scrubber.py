"""
Smart Retake Scrubber & False-Start Cutter.
Inspired by Ghost Editor & Herk Edit Kit.

Analyzes transcript segments to detect repeated speech, stuttered false starts,
and botched takes, outputting an optimal edit decision list (EDL) retaining only
the cleanest sentence delivery.
"""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple, Optional


@dataclass
class TranscriptTake:
    """Represents a spoken phrase or sentence with timing."""
    text: str
    start: float
    end: float
    confidence: float = 1.0
    is_retained: bool = True
    rejection_reason: Optional[str] = None


@dataclass
class ScrubberReport:
    """Detailed audit of discarded false starts and retained segments."""
    total_takes: int
    retained_takes: int
    discarded_takes: int
    saved_duration_sec: float
    retained_timeline: List[Tuple[float, float]]
    takes: List[TranscriptTake] = field(default_factory=list)


class RetakeScrubber:
    """
    Detects and eliminates aborted takes, stammering restarts, and repetitive phrase retakes.
    Uses SequenceMatcher for zero-dependency AST/text analysis.
    """

    def __init__(self, similarity_threshold: float = 0.65, max_retry_gap_sec: float = 8.0):
        self.similarity_threshold = similarity_threshold
        self.max_retry_gap_sec = max_retry_gap_sec

    def _clean_words(self, text: str) -> List[str]:
        """Extracts normalized words without punctuation."""
        return re.findall(r"\b\w+\b", text.lower())

    def _text_similarity(self, a: str, b: str) -> float:
        """Calculates normalized sequence similarity between two phrases."""
        clean_a = " ".join(self._clean_words(a))
        clean_b = " ".join(self._clean_words(b))
        if not clean_a or not clean_b:
            return 0.0
        return difflib.SequenceMatcher(None, clean_a, clean_b).ratio()

    def scrub_transcript(self, segments: List[Dict[str, Any]]) -> ScrubberReport:
        """
        Processes a list of transcript segments ({'text': str, 'start': float, 'end': float})
        and flags earlier botched takes in favor of the successful final attempt.
        """
        takes: List[TranscriptTake] = []
        for s in segments:
            takes.append(TranscriptTake(
                text=s.get("text", s.get("word", "")).strip(),
                start=float(s.get("start", 0.0)),
                end=float(s.get("end", 0.0)),
                confidence=float(s.get("confidence", 1.0))
            ))

        n = len(takes)
        total_original_duration = (takes[-1].end - takes[0].start) if n > 0 else 0.0

        # Scan for consecutive or near-consecutive phrases that retry the same thought
        for i in range(n):
            if not takes[i].is_retained:
                continue

            for j in range(i + 1, min(i + 5, n)):
                gap = takes[j].start - takes[i].end
                if gap > self.max_retry_gap_sec:
                    break

                sim = self._text_similarity(takes[i].text, takes[j].text)

                # Check if phrase J is a retry / expansion of phrase I
                # e.g., Take I: "The secret to..." Take J: "The secret to growing your audience..."
                is_prefix = False
                words_i = self._clean_words(takes[i].text)
                words_j = self._clean_words(takes[j].text)
                if len(words_i) >= 2 and len(words_j) >= len(words_i):
                    if words_i == words_j[:len(words_i)]:
                        is_prefix = True

                # Also check filler retries ("wait, no", "let me restart", etc.)
                is_filler_reset = False
                filler_patterns = ["wait", "no", "sorry", "let me restart", "cut", "hold on"]
                if len(words_i) <= 3 and any(w in words_i for w in filler_patterns):
                    is_filler_reset = True

                if (sim >= self.similarity_threshold or is_prefix or is_filler_reset) and takes[j].is_retained:
                    # Mark earlier attempt as discarded false start
                    takes[i].is_retained = False
                    takes[i].rejection_reason = f"False start superseded by take at {takes[j].start:.2f}s"
                    break

        # Compute retained intervals
        retained = [t for t in takes if t.is_retained]
        retained_timeline: List[Tuple[float, float]] = []
        saved_duration = 0.0

        for t in takes:
            if not t.is_retained:
                saved_duration += (t.end - t.start)
            else:
                retained_timeline.append((t.start, t.end))

        # Merge adjacent overlapping intervals
        merged_timeline: List[Tuple[float, float]] = []
        for start, end in retained_timeline:
            if not merged_timeline:
                merged_timeline.append((start, end))
            else:
                prev_start, prev_end = merged_timeline[-1]
                if start <= prev_end + 0.15:  # within 150ms speech cadence
                    merged_timeline[-1] = (prev_start, max(prev_end, end))
                else:
                    merged_timeline.append((start, end))

        return ScrubberReport(
            total_takes=len(takes),
            retained_takes=len(retained),
            discarded_takes=len(takes) - len(retained),
            saved_duration_sec=round(saved_duration, 2),
            retained_timeline=merged_timeline,
            takes=takes
        )

    def generate_edl(self, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Produces a JSON-serializable Edit Decision List (EDL) for automated video stitching."""
        report = self.scrub_transcript(segments)
        edl = []
        for idx, (start, end) in enumerate(report.retained_timeline):
            edl.append({
                "clip_index": idx,
                "in_point": round(start, 3),
                "out_point": round(end, 3),
                "duration": round(end - start, 3)
            })
        return edl
