"""
Anime Framed Reel Compositor (Ported from content-ai).
Renders a rounded 1000x1000 centered card over a 1080x1920 vertical canvas with
multi-colored word hooks, playback status icons, and outlined dialogue captions.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

from opengen.config import settings


class AnimeFramedCompositor:
    """Renders 1080x1920 rounded-card vertical reels via PIL + FFmpeg alphamerge."""

    CANVAS_WIDTH = 1080
    CANVAS_HEIGHT = 1920
    WORD_COLOR_PALETTE: Dict[str, Tuple[int, int, int]] = {
        "red": (255, 65, 65),
        "yellow": (255, 224, 51),
        "lavender": (212, 180, 255),
        "cyan": (86, 232, 255),
        "pink": (255, 130, 188),
        "white": (255, 255, 255),
        "green": (80, 255, 160),
    }

    @staticmethod
    def _get_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
        candidates = (
            ["arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
            if bold
            else ["arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
        )
        for name in candidates:
            try:
                return ImageFont.truetype(name, size)
            except Exception:
                continue
        return ImageFont.load_default()

    @classmethod
    def _draw_top_controls(cls, draw: ImageDraw.ImageDraw, y: int = 140) -> None:
        draw.rounded_rectangle([120, y, 128, y + 26], radius=2, fill=(255, 255, 255, 220))
        draw.rounded_rectangle([134, y, 142, y + 26], radius=2, fill=(255, 255, 255, 220))
        draw.polygon(
            [(220, y + 7), (228, y + 7), (238, y), (238, y + 26), (228, y + 19), (220, y + 19)],
            fill=(255, 255, 255, 220),
        )
        draw.arc([234, y - 4, 254, y + 30], start=300, end=60, fill=(255, 255, 255, 220), width=3)
        for dy in (y + 2, y + 12, y + 22):
            draw.ellipse([950, dy, 955, dy + 5], fill=(255, 255, 255, 220))

    @classmethod
    def render_overlay_frame(
        cls,
        hook_lines: List[List[Tuple[str, str]]],
        card_rect: Tuple[int, int, int, int],
        output_png_path: str,
        dialogue_subtitle: Optional[str] = None,
    ) -> str:
        out_file = Path(output_png_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        img = Image.new("RGBA", (cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        cls._draw_top_controls(draw, y=140)

        font_hook = cls._get_font(52, bold=True)
        cur_y = 210
        for line in hook_lines:
            total_w = sum(int(draw.textlength(word + " ", font=font_hook)) for word, _ in line)
            cur_x = (cls.CANVAS_WIDTH - total_w) // 2
            for word, color_name in line:
                rgb = cls.WORD_COLOR_PALETTE.get(color_name.lower(), (255, 255, 255))
                draw.text((cur_x, cur_y), word, fill=rgb + (255,), font=font_hook)
                cur_x += int(draw.textlength(word + " ", font=font_hook))
            cur_y += 68

        x1, y1, x2, y2 = card_rect
        draw.rounded_rectangle([x1, y1, x2, y2], radius=32, outline=(255, 255, 255, 55), width=2)

        if dialogue_subtitle:
            font_sub = cls._get_font(44, bold=True)
            sub_clean = dialogue_subtitle.upper()
            sub_w = int(draw.textlength(sub_clean, font=font_sub))
            sub_x, sub_y = (cls.CANVAS_WIDTH - sub_w) // 2, y2 - 110
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    if dx or dy:
                        draw.text((sub_x + dx, sub_y + dy), sub_clean, fill=(0, 0, 0, 255), font=font_sub)
            draw.text((sub_x, sub_y), sub_clean, fill=(255, 255, 255, 255), font=font_sub)

        img.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def render_rounded_mask(
        cls,
        width: int,
        height: int,
        corner_radius: int = 32,
        output_png_path: Optional[str] = None,
    ) -> str:
        out_file = Path(output_png_path or (settings.OUTPUT_DIR / "social" / "rounded_mask.png")).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        mask = Image.new("L", (width, height), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, width, height], radius=corner_radius, fill=255)
        mask.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def composite_anime_reel(
        cls,
        source_clip_path: str,
        output_mp4_path: str,
        hook_lines: Optional[List[List[Tuple[str, str]]]] = None,
        dialogue_subtitle: Optional[str] = None,
        duration: float = 10.0,
        card_width: int = 1000,
        card_height: int = 1000,
        center_y: int = 960,
    ) -> Dict[str, Any]:
        src = Path(source_clip_path).resolve()
        out = Path(output_mp4_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)

        lines = hook_lines or [
            [("Why", "white"), ("Top", "cyan"), ("Creators", "yellow"), ("Switch", "pink")],
            [("To", "white"), ("Clean", "green"), ("Modular", "lavender"), ("Pipelines", "white")],
        ]
        card_x = (cls.CANVAS_WIDTH - card_width) // 2
        card_y = center_y - (card_height // 2)
        overlay_png = out.parent / f"{out.stem}_overlay.png"
        mask_png = out.parent / f"{out.stem}_mask.png"

        cls.render_overlay_frame(lines, (card_x, card_y, card_x + card_width, card_y + card_height), str(overlay_png), dialogue_subtitle)
        cls.render_rounded_mask(card_width, card_height, corner_radius=32, output_png_path=str(mask_png))

        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin and src.exists():
            fg = (
                f"color=c=black:s={cls.CANVAS_WIDTH}x{cls.CANVAS_HEIGHT}:d={duration}[bg];"
                f"[0:v]scale={card_width}:{card_height}:force_original_aspect_ratio=increase,"
                f"crop={card_width}:{card_height}[scaled];"
                f"[scaled][1:v]alphamerge[masked];"
                f"[bg][masked]overlay={card_x}:{card_y}[with_card];"
                f"[with_card][2:v]overlay=0:0:shortest=1[final]"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-i", str(src),
                "-loop", "1", "-t", str(duration), "-i", str(mask_png),
                "-loop", "1", "-t", str(duration), "-i", str(overlay_png),
                "-filter_complex", fg,
                "-map", "[final]", "-map", "0:a?",
                "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-t", str(duration),
                str(out),
            ]
            res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
            if res.returncode == 0 and out.exists():
                return {"status": "completed", "file_path": str(out), "overlay_png": str(overlay_png), "mask_png": str(mask_png)}

        if src.exists() and not out.exists():
            shutil.copy2(str(src), str(out))
        return {"status": "overlay_fallback", "file_path": str(out), "overlay_png": str(overlay_png), "mask_png": str(mask_png)}
