"""
Word-by-Word Kinetic Caption & Karaoke Pill Compositor for Engine 6.
Generates production-grade Advanced SubStation Alpha (.ass) subtitle files
with synchronized active-word yellow highlights, burst chunking (1-4 words),
and strict lower-middle safe-zone vertical placement (y = 1380 - 1540).
"""
from pathlib import Path
from typing import List, Dict, Any, Optional
import math

from opengen.engines.social.models import KineticWordToken


def _seconds_to_ass_time(seconds: float) -> str:
    """Converts seconds into ASS time format (H:MM:SS.cc)."""
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hrs}:{mins:02d}:{secs:05.2f}"


class KineticCaptionEngine:
    """Compiles word-level transcripts into synchronized kinetic subtitles."""

    ASS_HEADER = """[Script Info]
Title: OpenGen Kinetic Word Captions
ScriptType: v4.00+
WrapStyle: 0
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CaptionDefault,Inter,52,&H00FFFFFF,&H00000000,&H00111827,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,80,80,440,1
Style: CaptionActivePill,Inter,54,&H00111827,&H00000000,&H0000DDFF,&H0000DDFF,-1,0,0,0,100,100,0,0,3,14,0,2,80,80,440,1
Style: CaptionActiveYellow,Inter,54,&H00111827,&H00000000,&H0000DDFF,&H0000DDFF,-1,0,0,0,100,100,0,0,1,6,0,2,80,80,440,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

    @classmethod
    def chunk_into_bursts(
        cls,
        words: List[KineticWordToken],
        max_words_per_burst: int = 4,
        max_pause_sec: float = 0.45
    ) -> List[List[KineticWordToken]]:
        """Groups continuous word stream into concise 1-4 word display bursts."""
        if not words:
            return []

        bursts: List[List[KineticWordToken]] = []
        current: List[KineticWordToken] = []

        for i, w in enumerate(words):
            if not current:
                current.append(w)
                continue

            pause = w.start - current[-1].end
            if len(current) >= max_words_per_burst or pause > max_pause_sec:
                bursts.append(current)
                current = [w]
            else:
                current.append(w)

        if current:
            bursts.append(current)

        return bursts

    @classmethod
    def generate_ass(
        cls,
        word_tokens: List[KineticWordToken],
        output_ass_path: str,
        highlight_all_active: bool = True,
        y_position: int = 1440
    ) -> str:
        """
        Compiles word tokens into an ASS file with active word highlighting.
        During each word's spoken window, that word is emphasized with a yellow pill background.
        """
        out_file = Path(output_ass_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        bursts = cls.chunk_into_bursts(word_tokens)
        events: List[str] = []

        for burst in bursts:
            burst_start = burst[0].start
            burst_end = burst[-1].end

            # Create an event line for each active word in this burst
            for idx, active_word in enumerate(burst):
                w_start = _seconds_to_ass_time(active_word.start)
                w_end = _seconds_to_ass_time(active_word.end)

                # Assemble line with active word highlighted
                line_parts = []
                for j, token in enumerate(burst):
                    clean_word = token.word.strip().upper()
                    if j == idx:
                        # Active word receives rounded yellow highlight pill style
                        # In ASS: &H0000DDFF is BGR for #FFDD00 yellow
                        # BorderStyle=3 with Outline=12 creates a rounded rectangular pill background
                        line_parts.append(
                            f"{{\\rCaptionActivePill\\c&H00111827&\\3c&H0000DDFF&\\4c&H0000DDFF&\\bord12\\fscx105\\fscy105}} {clean_word} {{\\rCaptionDefault}}"
                        )
                    else:
                        line_parts.append(f"{clean_word}")

                formatted_line = " ".join(line_parts).strip()
                # Dialogue event: Layer 0, Start, End, Style, ...
                events.append(f"Dialogue: 0,{w_start},{w_end},CaptionDefault,,0,0,0,,{formatted_line}")

        full_content = cls.ASS_HEADER + "\n".join(events) + "\n"
        out_file.write_text(full_content, encoding="utf-8")
        return str(out_file)

    @classmethod
    def create_synthetic_tokens_from_text(
        cls,
        script_text: str,
        total_duration: float,
        start_offset: float = 1.0,
        highlight_keywords: Optional[List[str]] = None
    ) -> List[KineticWordToken]:
        """
        Generates synthetic word tokens with natural pacing when raw audio
        alignment is not available.
        """
        words = [w.strip() for w in script_text.split() if w.strip()]
        if not words:
            return []

        available_duration = max(2.0, total_duration - start_offset - 1.0)
        time_per_word = available_duration / len(words)

        tokens: List[KineticWordToken] = []
        curr_time = start_offset

        hl_set = {k.lower() for k in (highlight_keywords or [])}

        for w in words:
            w_clean = w.lower().strip(".,!?:;\"'")
            is_hl = (w_clean in hl_set) or (len(w_clean) >= 6 and len(tokens) % 4 == 0)
            end_t = curr_time + (time_per_word * 0.92)
            tokens.append(KineticWordToken(
                word=w,
                start=round(curr_time, 3),
                end=round(end_t, 3),
                is_highlighted=is_hl,
                acoustic_stress=0.85 if is_hl else 0.4
            ))
            curr_time += time_per_word

        return tokens
