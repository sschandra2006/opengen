"""
Vector-Rounded Pill Overlay Renderer for Engine 6.
Generates anti-aliased rounded rectangular pill assets with configurable radius,
vibrant yellow (#FFDE00) fill, ambient drop shadow, and contrast typography.
Outputs transparent RGBA PNG assets for title hooks and graphic annotations.
"""
from pathlib import Path
from typing import Tuple, Optional
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from opengen.engines.social.models import PillStyleSpec


def _hex_to_rgba(hex_str: str, alpha: int = 255) -> Tuple[int, int, int, int]:
    """Converts hex color string to (R, G, B, A) tuple."""
    hex_str = hex_str.lstrip("#")
    if len(hex_str) == 3:
        hex_str = "".join([c * 2 for c in hex_str])
    if len(hex_str) == 6:
        r, g, b = (int(hex_str[i:i + 2], 16) for i in (0, 2, 4))
        return (r, g, b, alpha)
    elif len(hex_str) == 8:
        r, g, b, a = (int(hex_str[i:i + 2], 16) for i in (0, 2, 4, 6))
        return (r, g, b, a)
    return (255, 222, 0, alpha)


class VectorPillRenderer:
    """Renders pixel-perfect rounded pill elements with typography and drop shadows."""

    @classmethod
    def _get_font(cls, size: int) -> ImageFont.ImageFont:
        """Attempts to load high-legibility sans-serif fonts with fallback."""
        candidates = [
            "Inter-Bold.ttf", "Montserrat-Bold.ttf", "Arial-Bold.ttf",
            "arialbd.ttf", "Arial.ttf", "DejaVuSans-Bold.ttf"
        ]
        for c in candidates:
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                continue
        return ImageFont.load_default()

    @classmethod
    def render_pill_image(
        cls,
        text: str,
        style: Optional[PillStyleSpec] = None,
        min_width: int = 560,
        max_width: int = 860,
        fixed_height: Optional[int] = None,
        output_png_path: Optional[str] = None
    ) -> str:
        """
        Renders a standalone transparent RGBA PNG containing the rounded pill and text.
        """
        spec = style or PillStyleSpec()
        clean_text = text.strip()

        # Supersampling scale factor for anti-aliased edge smoothing
        scale = 2
        font_size = spec.font_size * scale
        font = cls._get_font(font_size)

        # Measure text dimensions
        dummy_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        dummy_draw = ImageDraw.Draw(dummy_img)
        bbox = dummy_draw.textbbox((0, 0), clean_text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        # Downscale font if text exceeds max_width
        allowed_text_w = (max_width - spec.padding_x * 2) * scale
        if text_w > allowed_text_w and allowed_text_w > 0:
            reduction = allowed_text_w / text_w
            font_size = max(18 * scale, int(font_size * reduction))
            font = cls._get_font(font_size)
            bbox = dummy_draw.textbbox((0, 0), clean_text, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]

        # Pill geometry
        pill_w = max(min_width * scale, text_w + (spec.padding_x * 2 * scale))
        pill_h = (fixed_height * scale) if fixed_height else (text_h + (spec.padding_y * 2 * scale))
        radius = min(spec.corner_radius * scale, pill_h // 2)

        # Canvas with margin for drop shadow
        shadow_blur = 12 * scale if spec.drop_shadow else 0
        shadow_offset_y = 6 * scale if spec.drop_shadow else 0
        margin = shadow_blur * 2

        canvas_w = pill_w + margin * 2
        canvas_h = pill_h + margin * 2 + shadow_offset_y

        img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

        # 1. Render soft ambient drop shadow
        if spec.drop_shadow:
            shadow_img = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
            shadow_draw = ImageDraw.Draw(shadow_img)
            s_x0 = margin
            s_y0 = margin + shadow_offset_y
            s_x1 = s_x0 + pill_w
            s_y1 = s_y0 + pill_h
            shadow_draw.rounded_rectangle(
                [s_x0, s_y0, s_x1, s_y1],
                radius=radius,
                fill=(0, 0, 0, 48)  # ~18% black
            )
            shadow_img = shadow_img.filter(ImageFilter.GaussianBlur(shadow_blur // 2))
            img = Image.alpha_composite(img, shadow_img)

        # 2. Render rounded pill body
        pill_draw = ImageDraw.Draw(img)
        p_x0 = margin
        p_y0 = margin
        p_x1 = p_x0 + pill_w
        p_y1 = p_y0 + pill_h

        fill_rgba = _hex_to_rgba(spec.fill_color)
        outline_rgba = _hex_to_rgba(spec.border_color) if spec.border_color else None

        pill_draw.rounded_rectangle(
            [p_x0, p_y0, p_x1, p_y1],
            radius=radius,
            fill=fill_rgba,
            outline=outline_rgba,
            width=spec.border_width * scale
        )

        # 3. Render centered typography
        text_rgba = _hex_to_rgba(spec.text_color)
        t_x = p_x0 + (pill_w - text_w) / 2 - bbox[0]
        t_y = p_y0 + (pill_h - text_h) / 2 - bbox[1]
        pill_draw.text((t_x, t_y), clean_text, font=font, fill=text_rgba)

        # 4. Downsample to target resolution for crisp anti-aliasing
        final_w = canvas_w // scale
        final_h = canvas_h // scale
        final_img = img.resize((final_w, final_h), Image.Resampling.LANCZOS)

        if output_png_path:
            out_file = Path(output_png_path).resolve()
            out_file.parent.mkdir(parents=True, exist_ok=True)
            final_img.save(str(out_file), "PNG")
            return str(out_file)

        import tempfile
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        final_img.save(tmp.name, "PNG")
        tmp.close()
        return tmp.name
