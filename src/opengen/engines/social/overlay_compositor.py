"""
Procedural Visual Overlay Generator for Engine 6.
Renders analytical and educational screen overlay plates:
1. Green translucent safe-zone box (0x22C55E @ 0.22) with border
2. Red translucent danger-zone plates (0xEF4444 @ 0.25) at top and bottom
3. Yellow translucent horizontal highlight area (0xEAB308 @ 0.20)
4. Anti-aliased white dashed horizontal guide lines at y=220 and y=1560
"""
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List
from PIL import Image, ImageDraw


class ProceduralOverlayCompositor:
    """Renders pixel-perfect educational overlay plates for 9:16 vertical canvas."""

    CANVAS_WIDTH = 1080
    CANVAS_HEIGHT = 1920

    @classmethod
    def render_green_safezone_plate(
        cls,
        output_png_path: str,
        x: int = 140,
        y: int = 240,
        w: int = 800,
        h: int = 1300,
        border_width: int = 4
    ) -> str:
        """Renders green translucent safe-zone box with high-visibility border."""
        out_file = Path(output_png_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        img = Image.new("RGBA", (cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Fill: Green (#22C55E) @ ~22% opacity (alpha=56)
        fill_rgba = (34, 197, 94, 56)
        # Outline: Green (#22C55E) @ ~90% opacity (alpha=230)
        outline_rgba = (34, 197, 94, 230)

        draw.rectangle([x, y, x + w, y + h], fill=fill_rgba, outline=outline_rgba, width=border_width)

        img.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def render_red_danger_plate(
        cls,
        output_png_path: str,
        top_danger_h: int = 220,
        bottom_danger_y: int = 1560
    ) -> str:
        """Renders red translucent danger plates for top status and bottom controls."""
        out_file = Path(output_png_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        img = Image.new("RGBA", (cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Red (#EF4444) @ 25% opacity (alpha=64)
        danger_fill = (239, 68, 68, 64)

        # Top Danger Zone: 0 to top_danger_h
        draw.rectangle([0, 0, cls.CANVAS_WIDTH, top_danger_h], fill=danger_fill)

        # Bottom Danger Zone: bottom_danger_y to 1920
        draw.rectangle([0, bottom_danger_y, cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT], fill=danger_fill)

        img.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def render_dashed_guidelines_plate(
        cls,
        output_png_path: str,
        top_y: int = 220,
        bottom_y: int = 1560,
        dash_len: int = 14,
        gap_len: int = 10,
        line_width: int = 3
    ) -> str:
        """Renders crisp white dashed horizontal guide lines across canvas."""
        out_file = Path(output_png_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        img = Image.new("RGBA", (cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        white_rgba = (255, 255, 255, 220)  # 86% white

        for y_pos in [top_y, bottom_y]:
            x = 0
            while x < cls.CANVAS_WIDTH:
                x_end = min(x + dash_len, cls.CANVAS_WIDTH)
                draw.line([(x, y_pos), (x_end, y_pos)], fill=white_rgba, width=line_width)
                x += dash_len + gap_len

        img.save(str(out_file), "PNG")
        return str(out_file)

    @classmethod
    def render_yellow_highlight_plate(
        cls,
        output_png_path: str,
        y: int = 820,
        h: int = 160
    ) -> str:
        """Renders yellow translucent horizontal highlight band."""
        out_file = Path(output_png_path).resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)

        img = Image.new("RGBA", (cls.CANVAS_WIDTH, cls.CANVAS_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Yellow (#EAB308) @ 20% opacity (alpha=50)
        yellow_rgba = (234, 179, 8, 50)
        border_rgba = (234, 179, 8, 180)

        draw.rectangle([0, y, cls.CANVAS_WIDTH, y + h], fill=yellow_rgba, outline=border_rgba, width=2)

        img.save(str(out_file), "PNG")
        return str(out_file)
