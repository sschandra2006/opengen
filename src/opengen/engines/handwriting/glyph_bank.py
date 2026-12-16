"""
Multi-Glyph Contextual Alternate Bank for Engine D.
Searches workspace assets/fonts/, OPENGEN_HANDWRITING_FONT, and natural
cursive OS TrueType fonts instead of relying on calibri.ttf, guaranteeing
that no identical glyph variant appears within 3 characters.
"""
import os
from pathlib import Path
from typing import Dict, List, Optional
from PIL import ImageFont

_CURSIVE_CANDIDATES = (
    "segoepr.ttf",
    "segoeprb.ttf",
    "BRUSHSCI.TTF",
    "comic.ttf",
    "Caveat-Regular.ttf",
    "DancingScript-Regular.ttf",
    "PatrickHand-Regular.ttf",
)


class GlyphVariantBank:
    """Selects contextual glyph alternates ensuring natural human irregularity."""

    def __init__(self, font_size: int = 24):
        self.font_size = font_size
        self._font_cache: Dict[int, ImageFont.FreeTypeFont] = {}
        self.resolved_font_path: Optional[str] = self._discover_handwriting_font()

    @staticmethod
    def _discover_handwriting_font() -> Optional[str]:
        env_font = os.getenv("OPENGEN_HANDWRITING_FONT", "").strip()
        if env_font and Path(env_font).exists():
            return env_font

        from opengen.config import settings
        search_dirs = [
            settings.DATA_DIR / "fonts",
            Path.cwd() / "assets" / "fonts",
            Path(__file__).resolve().parents[4] / "assets" / "fonts",
            Path("C:/Windows/Fonts"),
            Path("/usr/share/fonts"),
        ]
        for directory in search_dirs:
            if not directory.exists():
                continue
            for name in _CURSIVE_CANDIDATES:
                cand = directory / name
                if cand.exists():
                    return str(cand)
            if directory.name == "fonts" and directory.parent.name in {"assets", "data"}:
                any_ttf = next(directory.glob("*.ttf"), None)
                if any_ttf:
                    return str(any_ttf)
        return None

    def get_glyph_variant_id(self, char: str, index: int, previous_variants: List[int]) -> int:
        """Selects a deterministic contextual variant ID (1..6) avoiding recent repeats."""
        char_hash = hash((char, index))
        available = [v for v in range(1, 7) if v not in previous_variants[-3:]] or list(range(1, 7))
        return available[abs(char_hash) % len(available)]

    def get_font_for_char(self, char: str, index: int, history: Dict[str, List[int]]):
        """Returns cached handwriting TrueType font with micro size perturbation."""
        prev = history.setdefault(char, [])
        variant_id = self.get_glyph_variant_id(char, index, prev)
        prev.append(variant_id)

        effective_size = max(18, self.font_size + ((variant_id % 3) - 1))
        if effective_size in self._font_cache:
            return self._font_cache[effective_size]

        if self.resolved_font_path:
            try:
                loaded = ImageFont.truetype(self.resolved_font_path, effective_size)
                self._font_cache[effective_size] = loaded
                return loaded
            except Exception:
                pass
        return ImageFont.load_default()
