"""
Multi-Slide Social Media Carousel Studio for Engine 6 (Social Studio).
Compiles structured slide specs into 1:1 / 4:5 PNG slides and multi-page
LinkedIn PDF decks with continuous visual swipe bridges.
"""
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, Field

from opengen.config import settings


class CarouselAspectRatio(str, Enum):
    SQUARE_1_1 = "1:1"
    PORTRAIT_4_5 = "4:5"


class SlideArchetype(str, Enum):
    COVER = "cover"
    PROBLEM = "problem"
    STEP_BREAKDOWN = "step_breakdown"
    COMPARISON = "comparison"
    SUMMARY = "summary"
    OUTRO_CTA = "outro_cta"


class CarouselTheme(BaseModel):
    name: str = "obsidian_gold"
    bg_color: str = "#090D16"
    card_bg: str = "#131B2E"
    primary_accent: str = "#FFDF00"
    secondary_accent: str = "#22C55E"
    text_primary: str = "#FFFFFF"
    text_secondary: str = "#94A3B8"


class CarouselSlideSpec(BaseModel):
    slide_number: int
    archetype: SlideArchetype = SlideArchetype.STEP_BREAKDOWN
    tag_badge: Optional[str] = None
    headline: str
    body_text: Optional[str] = None
    bullet_points: List[str] = Field(default_factory=list)
    callout_box: Optional[str] = None
    author_handle: Optional[str] = "@opengen"
    show_swipe_indicator: bool = True


class CarouselProjectIR(BaseModel):
    id: str
    topic: str
    aspect_ratio: CarouselAspectRatio = CarouselAspectRatio.PORTRAIT_4_5
    theme: CarouselTheme = Field(default_factory=CarouselTheme)
    author_handle: str = "@opengen"
    author_name: str = "OpenGen Creator"
    slides: List[CarouselSlideSpec] = Field(default_factory=list)


class CarouselSlideRenderer:
    """Renders individual carousel slides to PNGs."""

    @staticmethod
    def _get_font(size: int, bold: bool = True) -> ImageFont.ImageFont:
        candidates = (
            ["arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold else ["arial.ttf", "DejaVuSans.ttf"]
        )
        for name in candidates:
            try:
                return ImageFont.truetype(name, size)
            except Exception:
                continue
        return ImageFont.load_default()

    @classmethod
    def _wrap_lines(cls, text: str, font: ImageFont.ImageFont, max_w: int) -> List[str]:
        words = text.split()
        lines, curr = [], []
        for word in words:
            curr.append(word)
            bbox = font.getbbox(" ".join(curr))
            if (bbox[2] - bbox[0]) > max_w and len(curr) > 1:
                curr.pop()
                lines.append(" ".join(curr))
                curr = [word]
        if curr:
            lines.append(" ".join(curr))
        return lines

    @classmethod
    def render_slide(
        cls,
        slide: CarouselSlideSpec,
        theme: CarouselTheme,
        aspect_ratio: CarouselAspectRatio = CarouselAspectRatio.PORTRAIT_4_5,
        total_slides: int = 5,
        output_png_path: Optional[str] = None,
    ) -> str:
        w, h = 1080, (1080 if aspect_ratio == CarouselAspectRatio.SQUARE_1_1 else 1350)
        img = Image.new("RGBA", (w, h), theme.bg_color)
        draw = ImageDraw.Draw(img)

        for x in range(0, w, 90):
            draw.line([(x, 0), (x, h)], fill=(255, 255, 255, 8), width=1)
        is_last = slide.slide_number == total_slides
        is_first = slide.slide_number == 1
        by = int(h * 0.5)
        if not is_last:
            draw.ellipse([w - 36, by - 36, w + 36, by + 36], fill=theme.primary_accent)
        if not is_first:
            draw.ellipse([-36, by - 36, 36, by + 36], fill=theme.primary_accent)

        meta_f = cls._get_font(26, bold=False)
        draw.text((w - 180, 64), f"{slide.slide_number:02d} / {total_slides:02d}", font=meta_f, fill=theme.text_secondary)
        if slide.author_handle:
            handle = slide.author_handle if slide.author_handle.startswith("@") else f"@{slide.author_handle}"
            draw.text((80, 64), handle, font=cls._get_font(26, bold=True), fill=theme.text_secondary)

        cy = 148
        if slide.tag_badge:
            bf = cls._get_font(22, bold=True)
            bb = bf.getbbox(slide.tag_badge.upper())
            bw, bh = (bb[2] - bb[0]) + 32, (bb[3] - bb[1]) + 18
            draw.rounded_rectangle([80, cy, 80 + bw, cy + bh], radius=12, fill=theme.primary_accent)
            draw.text((96, cy + 8), slide.tag_badge.upper(), font=bf, fill="#111827")
            cy += bh + 32

        hf = cls._get_font(50 if is_first else 42, bold=True)
        for line in cls._wrap_lines(slide.headline, hf, w - 160)[:3]:
            draw.text((80, cy), line, font=hf, fill=theme.text_primary)
            cy += 62
        cy += 18

        card_h = max(240, h - cy - 130)
        draw.rounded_rectangle([80, cy, w - 80, cy + card_h], radius=24, fill=theme.card_bg)
        iy = cy + 36
        if slide.body_text:
            body_f = cls._get_font(30, bold=False)
            for bl in cls._wrap_lines(slide.body_text, body_f, w - 240)[:5]:
                draw.text((120, iy), bl, font=body_f, fill=theme.text_secondary)
                iy += 42
            iy += 16
        for pt in slide.bullet_points[:4]:
            draw.ellipse([120, iy + 10, 132, iy + 22], fill=theme.secondary_accent)
            draw.text((148, iy), pt[:64], font=cls._get_font(28, bold=False), fill=theme.text_primary)
            iy += 46

        footer_txt = "Save & Share" if is_last else ("Swipe ->" if slide.show_swipe_indicator else "")
        if footer_txt:
            draw.text((w - 260, h - 84), footer_txt, font=cls._get_font(24, bold=True), fill=theme.primary_accent)

        out_file = Path(output_png_path or f"slide_{slide.slide_number:02d}.png").resolve()
        out_file.parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGB").save(str(out_file), "PNG")
        return str(out_file)


class CarouselBuilder:
    """Orchestrates multi-slide social carousel rendering and LinkedIn PDF export."""

    @classmethod
    def create_project_outline(
        cls,
        topic: str,
        num_slides: int = 5,
        aspect_ratio: CarouselAspectRatio = CarouselAspectRatio.PORTRAIT_4_5,
        author_handle: str = "@opengen",
        author_name: str = "OpenGen Creator",
    ) -> CarouselProjectIR:
        total = max(2, num_slides)
        slides = [
            CarouselSlideSpec(
                slide_number=1, archetype=SlideArchetype.COVER, tag_badge="GUIDE",
                headline=f"Mastering {topic.title()}",
                body_text="A concise visual playbook broken down step by step.",
                author_handle=author_handle,
            )
        ]
        for i in range(1, total - 1):
            slides.append(CarouselSlideSpec(
                slide_number=len(slides) + 1, archetype=SlideArchetype.STEP_BREAKDOWN,
                tag_badge=f"STEP {i:02d}", headline=f"Key Principle #{i}",
                body_text=f"Execute step {i} of {topic} with measurable checkpoints.",
                bullet_points=["Keep scope focused", "Verify edge cases", "Ship iteratively"],
                author_handle=author_handle,
            ))
        slides.append(CarouselSlideSpec(
            slide_number=len(slides) + 1, archetype=SlideArchetype.OUTRO_CTA,
            tag_badge="NEXT STEPS", headline="Bookmark & Share",
            body_text=f"Save this deck on {topic} for quick team reference.",
            author_handle=author_handle, show_swipe_indicator=False,
        ))
        return CarouselProjectIR(
            id=f"carousel_{abs(hash(topic)) % 100000}",
            topic=topic, aspect_ratio=aspect_ratio,
            author_handle=author_handle, author_name=author_name, slides=slides,
        )

    @classmethod
    def render_carousel_deck(
        cls,
        project: CarouselProjectIR,
        output_dir: Optional[str] = None,
        generate_pdf: bool = True,
    ) -> Dict[str, Any]:
        out_d = Path(output_dir or settings.allocate_run_dir("social_carousel")[1]).resolve()
        out_d.mkdir(parents=True, exist_ok=True)
        slide_paths: List[str] = []
        pil_images = []
        total = len(project.slides)
        for s in project.slides:
            s_out = out_d / f"slide_{s.slide_number:02d}.png"
            rendered = CarouselSlideRenderer.render_slide(s, project.theme, project.aspect_ratio, total, str(s_out))
            slide_paths.append(rendered)
            with Image.open(rendered) as im:
                pil_images.append(im.convert("RGB"))

        pdf_path = None
        if generate_pdf and pil_images:
            pdf_file = out_d / f"{project.id}_carousel.pdf"
            pil_images[0].save(str(pdf_file), "PDF", resolution=100.0, save_all=True, append_images=pil_images[1:])
            pdf_path = str(pdf_file)

        return {
            "project_id": project.id,
            "topic": project.topic,
            "aspect_ratio": project.aspect_ratio.value,
            "total_slides": total,
            "output_directory": str(out_d),
            "slide_images": slide_paths,
            "pdf_document": pdf_path,
        }
