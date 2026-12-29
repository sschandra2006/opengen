"""
Public AI Diffusion & Procedural Image Provider.
Provides high-fidelity generative imagery without mandatory paid API keys:
1. Attempts remote public AI diffusion synthesis (e.g. Pollinations FLUX / SDXL backend).
2. Falls back to deterministic high-aesthetic Pillow procedural synthesis if offline.
"""
import io
import math
import random
import urllib.parse
import logging
from typing import Tuple
import httpx
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from opengen.domain.image import ImageRequest
from opengen.engines.image.providers.base import AbstractImageProvider

logger = logging.getLogger(__name__)

DIMENSION_MAP = {
    "1:1": (1024, 1024),
    "16:9": (1280, 720),
    "9:16": (720, 1280),
    "4:3": (1024, 768),
    "3:4": (768, 1024),
}


class PublicAIDiffusionAdapter(AbstractImageProvider):
    """Adapter for free public AI diffusion endpoints with aesthetic procedural fallback."""

    def __init__(self):
        self.endpoint_template = "https://image.pollinations.ai/prompt/{prompt}"

    def generate(self, request: ImageRequest) -> Tuple[bytes, str, float]:
        w, h = DIMENSION_MAP.get(request.aspect_ratio, (1024, 1024))
        seed = request.seed if request.seed is not None else random.randint(1, 999999)
        clean_prompt = request.prompt.strip()

        # 1. Attempt public diffusion generation ONLY when explicitly opted-in and not offline_only
        import os
        from opengen.config import is_offline_only
        if not is_offline_only() and os.environ.get("OPENGEN_ALLOW_PUBLIC_AI") == "1":
            try:
                encoded_prompt = urllib.parse.quote(clean_prompt)
                url = f"{self.endpoint_template.format(prompt=encoded_prompt)}?width={w}&height={h}&nologo=true&seed={seed}&model=flux"
                logger.info(f"Generating image via Public AI Diffusion: {url[:100]}...")
                with httpx.Client(timeout=45.0, follow_redirects=True) as client:
                    res = client.get(url)
                    if res.status_code == 200 and len(res.content) > 1000:
                        content_type = res.headers.get("content-type", "image/jpeg")
                        if "image" in content_type:
                            mime = "image/png" if "png" in content_type else "image/jpeg"
                            return res.content, mime, 0.0
            except Exception as e:
                logger.warning(f"Public AI diffusion remote request failed ({e}). Running aesthetic procedural renderer.")

        # 2. High-aesthetic procedural renderer fallback (deterministic, offline-safe, zero prompt leakage)
        img_bytes = self._generate_procedural_image(clean_prompt, w, h, seed, request.style)
        return img_bytes, "image/png", 0.0

    def _generate_procedural_image(self, prompt: str, width: int, height: int, seed: int, style: str) -> bytes:
        """Renders an aesthetic, high-resolution procedural composition with depth and lighting."""
        random.seed(seed)
        im = Image.new("RGBA", (width, height), (15, 23, 42, 255))
        draw = ImageDraw.Draw(im)

        # Generate smooth gradient background
        hue_shift = random.randint(0, 360)
        c1 = (int(20 + 30 * math.sin(hue_shift)), int(30 + 40 * math.cos(hue_shift)), int(60 + 50 * math.sin(hue_shift + 2)), 255)
        c2 = (int(5 + 15 * math.cos(hue_shift)), int(10 + 20 * math.sin(hue_shift)), int(20 + 30 * math.cos(hue_shift + 1)), 255)

        for y in range(height):
            t = y / max(1, height - 1)
            r = int(c1[0] * (1 - t) + c2[0] * t)
            g = int(c1[1] * (1 - t) + c2[1] * t)
            b = int(c1[2] * (1 - t) + c2[2] * t)
            draw.line([(0, y), (width, y)], fill=(r, g, b, 255))

        # Add luminous ambient orbs / bokeh circles
        for _ in range(6):
            cx = random.randint(width // 4, 3 * width // 4)
            cy = random.randint(height // 4, 3 * height // 4)
            radius = random.randint(min(width, height) // 6, min(width, height) // 3)
            orb = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            orb_draw = ImageDraw.Draw(orb)
            orb_color = (
                random.randint(60, 220),
                random.randint(80, 240),
                random.randint(180, 255),
                random.randint(40, 90)
            )
            orb_draw.ellipse(
                [(cx - radius, cy - radius), (cx + radius, cy + radius)],
                fill=orb_color
            )
            orb = orb.filter(ImageFilter.GaussianBlur(radius // 2))
            im = Image.alpha_composite(im, orb)

        # Draw glowing technological grid or geometric focal shapes
        grid_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        grid_draw = ImageDraw.Draw(grid_layer)
        accent_color = (56, 189, 248, 120)

        grid_spacing = 80
        for x in range(0, width, grid_spacing):
            grid_draw.line([(x, 0), (x, height)], fill=(255, 255, 255, 15), width=1)
        for y in range(0, height, grid_spacing):
            grid_draw.line([(0, y), (width, y)], fill=(255, 255, 255, 15), width=1)

        # Central geometric hero element
        cx, cy = width // 2, height // 2
        hero_radius = min(width, height) // 4
        grid_draw.ellipse(
            [(cx - hero_radius, cy - hero_radius), (cx + hero_radius, cy + hero_radius)],
            outline=(56, 189, 248, 180),
            width=3
        )
        grid_draw.ellipse(
            [(cx - hero_radius // 2, cy - hero_radius // 2), (cx + hero_radius // 2, cy + hero_radius // 2)],
            outline=(168, 85, 247, 200),
            width=2
        )

        im = Image.alpha_composite(im, grid_layer)

        # Render prompt overlay badge at the bottom
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        ol_draw = ImageDraw.Draw(overlay)
        badge_y = height - 120
        ol_draw.rectangle([(60, badge_y), (width - 60, badge_y + 80)], fill=(15, 23, 42, 200), outline=(56, 189, 248, 160), width=2)

        try:
            font = ImageFont.truetype("arial.ttf", 26)
            font_small = ImageFont.truetype("arial.ttf", 18)
        except Exception:
            font = ImageFont.load_default()
            font_small = font

        title_text = (prompt[:75] + "...") if len(prompt) > 75 else prompt
        ol_draw.text((80, badge_y + 16), title_text, fill=(241, 245, 249, 255), font=font)
        ol_draw.text((80, badge_y + 50), f"OpenGen Aesthetic Synthesis • Seed: {seed} • Style: {style}", fill=(148, 163, 184, 255), font=font_small)

        final_im = Image.alpha_composite(im, overlay).convert("RGB")
        buf = io.BytesIO()
        final_im.save(buf, format="PNG", quality=95)
        return buf.getvalue()
