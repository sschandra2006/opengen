"""
Meme Plate & Reaction Overlay Generator for Engine 6 (Social Studio).
Renders 9:16 vertical meme plates, transparent corner reaction stickers,
and transcript-triggered meme archetype matches adhering to mobile safe zones.
"""
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from PIL import Image, ImageDraw, ImageFont


class MemeArchetypeCatalog:
    """Curated catalog of viral reaction meme archetypes matched to transcript context."""

    ARCHETYPES: Dict[str, Dict[str, Any]] = {
        "wait_what": {
            "name": "Wait What?",
            "category": "surprise",
            "trigger_keywords": ["what", "wait", "impossible", "blunder", "upset", "unexpected", "huh", "shocked"],
            "default_caption": "WAIT WHAT JUST HAPPENED?",
            "accent_color": (239, 68, 68),
        },
        "emotional_damage": {
            "name": "Emotional Damage",
            "category": "failure",
            "trigger_keywords": ["damage", "lost", "crushed", "rip", "ruined", "trapped", "fail", "defeated"],
            "default_caption": "EMOTIONAL DAMAGE",
            "accent_color": (185, 28, 28),
        },
        "to_be_continued": {
            "name": "To Be Continued",
            "category": "cliffhanger",
            "trigger_keywords": ["cliffhanger", "before", "sudden", "watch", "danger", "warning", "caught"],
            "default_caption": "<= TO BE CONTINUED",
            "accent_color": (234, 179, 8),
        },
        "brain_melt": {
            "name": "200 IQ Moment",
            "category": "strategy",
            "trigger_keywords": ["iq", "galaxy", "brain", "calculation", "theory", "secret", "trap", "tactic"],
            "default_caption": "200 IQ MOVE",
            "accent_color": (59, 130, 246),
        },
    }

    @classmethod
    def match_transcript_text(cls, text: str) -> Optional[Dict[str, Any]]:
        words = set(re.findall(r"\b\w+\b", text.lower()))
        best_match, highest = None, 0
        for arc_id, arc in cls.ARCHETYPES.items():
            overlap = words.intersection(set(arc["trigger_keywords"]))
            if len(overlap) > highest:
                highest = len(overlap)
                best_match = {"archetype_id": arc_id, **arc, "matched_triggers": list(overlap)}
        return best_match or ({"archetype_id": "wait_what", **cls.ARCHETYPES["wait_what"], "matched_triggers": []} if words else None)


class MemePlateGenerator:
    """Renders 1080x1920 safe-zone vertical meme plates and transparent reaction stickers."""

    WIDTH, HEIGHT = 1080, 1920
    SAFE_LEFT, SAFE_RIGHT = 100, 920

    @staticmethod
    def _get_font(size: int) -> ImageFont.ImageFont:
        for font_name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"):
            try:
                return ImageFont.truetype(font_name, size)
            except Exception:
                continue
        return ImageFont.load_default()

    @classmethod
    def create_meme_card(
        cls,
        caption_text: str,
        output_path: str,
        media_image_path: Optional[str] = None,
        archetype_id: str = "wait_what",
        card_theme: str = "dark",
    ) -> str:
        out_file = Path(output_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        arc = MemeArchetypeCatalog.ARCHETYPES.get(archetype_id, MemeArchetypeCatalog.ARCHETYPES["wait_what"])
        accent = arc.get("accent_color", (239, 68, 68))

        img = Image.new("RGBA", (cls.WIDTH, cls.HEIGHT), (15, 15, 20, 255) if card_theme == "dark" else (245, 245, 250, 255))
        draw = ImageDraw.Draw(img)
        card_w = cls.SAFE_RIGHT - cls.SAFE_LEFT
        card_bg = (28, 28, 36, 255) if card_theme == "dark" else (255, 255, 255, 255)
        draw.rounded_rectangle([cls.SAFE_LEFT, 400, cls.SAFE_RIGHT, 1450], radius=28, fill=card_bg, outline=accent, width=4)

        fb = cls._get_font(28)
        bw = int(draw.textlength(arc["name"].upper(), font=fb)) + 40
        bx = cls.SAFE_LEFT + (card_w - bw) // 2
        draw.rounded_rectangle([bx, 430, bx + bw, 474], radius=14, fill=accent)
        draw.text((bx + 20, 436), arc["name"].upper(), fill=(255, 255, 255), font=fb)

        caption = caption_text or arc["default_caption"]
        fc = cls._get_font(44)
        text_color = (255, 255, 255) if card_theme == "dark" else (20, 20, 25)
        lw = int(draw.textlength(caption[:36], font=fc))
        draw.text((cls.SAFE_LEFT + max(20, (card_w - lw) // 2), 515), caption[:36], fill=text_color, font=fc)

        if media_image_path and Path(media_image_path).exists():
            with Image.open(media_image_path) as m:
                media_img = m.convert("RGBA")
                media_img.thumbnail((card_w - 60, 760), Image.Resampling.LANCZOS)
                img.paste(media_img, (cls.SAFE_LEFT + (card_w - media_img.width) // 2, 620), media_img)
        else:
            draw.rounded_rectangle([cls.SAFE_LEFT + 30, 620, cls.SAFE_RIGHT - 30, 1380], radius=18, fill=(40, 40, 52, 255))

        img.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def create_reaction_sticker(cls, text: str, output_path: str, archetype_id: str = "wait_what") -> str:
        out_file = Path(output_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        arc = MemeArchetypeCatalog.ARCHETYPES.get(archetype_id, MemeArchetypeCatalog.ARCHETYPES["wait_what"])
        accent = arc.get("accent_color", (239, 68, 68))

        img = Image.new("RGBA", (500, 240), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([4, 4, 496, 236], radius=24, fill=(18, 18, 24, 230), outline=accent, width=4)
        draw.text((24, 22), arc["name"].upper(), fill=accent, font=cls._get_font(26))
        draw.text((24, 78), (text or arc["default_caption"])[:28], fill=(255, 255, 255), font=cls._get_font(32))
        img.save(str(out_file), "PNG")
        return str(out_file)
