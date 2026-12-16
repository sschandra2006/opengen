"""
I-Have-ADHD Visual Chunking & Cornell Note Layouts for Engine 3 (Handwriting Studio).
Transforms dense unstructured handwriting pages into chunked visual learning cards:
- Cornell Left Cue Column (30%)
- Central Body Notes (70%)
- Bottom Summary Takeaway Box
- Pastel Highlighter Margins (#FEF08A, #BAE6FD, #BBF7D0)
"""
from typing import List, Dict, Any, Optional


class ADHDVisualChunker:
    """Structures handwritten notes into high-retention chunked Cornell cards."""

    PASTEL_HIGHLIGHTERS = {
        "yellow": "#fef08a",
        "blue": "#bae6fd",
        "green": "#bbf7d0",
        "pink": "#fbcfe8",
        "purple": "#e9d5ff"
    }

    @classmethod
    def layout_cornell_notes(
        cls,
        cues: List[str],
        notes: List[str],
        summary: str,
        highlight_color: str = "yellow"
    ) -> Dict[str, Any]:
        """
        Organizes note items into Cornell 3-Zone Geometry:
        - Zone A: Cue / Keyword Margin (Left)
        - Zone B: Main Explanatory Notes (Right)
        - Zone C: Grounded Synthesis Card (Bottom)
        """
        hl_hex = cls.PASTEL_HIGHLIGHTERS.get(highlight_color, cls.PASTEL_HIGHLIGHTERS["yellow"])

        paired_rows = []
        max_len = max(len(cues), len(notes))
        for i in range(max_len):
            c_text = cues[i] if i < len(cues) else ""
            n_text = notes[i] if i < len(notes) else ""
            paired_rows.append({
                "cue": c_text,
                "note": n_text,
                "highlight": hl_hex if i == 0 else None
            })

        return {
            "layout": "cornell_chunked",
            "highlight_color": hl_hex,
            "cue_column_width_pct": 30,
            "note_column_width_pct": 70,
            "rows": paired_rows,
            "summary_box": {
                "title": "KEY TAKEAWAY",
                "content": summary,
                "border_accent": "#0f172a"
            }
        }
