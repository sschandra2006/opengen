"""
Comprehensive Test Suite for Multi-Format Video Engine & Template Compositor.
Verifies:
1. Vector Pill Renderer (rounded corners, drop shadow, text scaling)
2. Kinetic Caption Engine (burst chunking, ASS karaoke styling, active yellow pills)
3. Screen Recording Scrubber (status bar removal, aspect ratio normalization)
4. Procedural Overlay Compositor (green safe zone, red danger, dashed lines, yellow band)
5. Multi-Format Template Router (7 visual archetypes auto-classification)
6. Quality Gauntlet Tier G6 (12 pre-flight checks: safe zones, face occlusion, contrast)
7. Universal Video Factory (multi-format reel compilation)
"""
import os
import subprocess
from pathlib import Path
import pytest
from PIL import Image

from opengen.engines.social.models import (
    VisualFormatType, PillStyleSpec, OverlaySpec, KineticWordToken, VideoProjectIR
)
from opengen.engines.social.pill_renderer import VectorPillRenderer
from opengen.engines.social.kinetic_captions import KineticCaptionEngine
from opengen.engines.social.ui_scrubber import ScreenRecordingScrubber
from opengen.engines.social.overlay_compositor import ProceduralOverlayCompositor
from opengen.engines.social.template_router import TemplateRouter
from opengen.engines.social.universal_video_factory import UniversalVideoFactory
from opengen.creative.quality_gauntlet import QualityGauntlet


@pytest.fixture
def synthetic_sample_video(tmp_path) -> str:
    """Generates a synthetic 2-second 1280x720 video for testing."""
    out_file = tmp_path / "sample_test_clip.mp4"
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "testsrc=duration=2:size=1280x720:rate=30",
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        str(out_file)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return str(out_file)


# =========================================================================
# 1. Vector Pill Renderer Tests
# =========================================================================

def test_vector_pill_renderer(tmp_path):
    out_png = tmp_path / "test_pill.png"
    spec = PillStyleSpec(
        fill_color="#FFDE00",
        text_color="#111827",
        corner_radius=44,
        font_size=46,
        drop_shadow=True
    )
    res_path = VectorPillRenderer.render_pill_image(
        text="SAFE ZONE SECRET",
        style=spec,
        output_png_path=str(out_png)
    )

    assert Path(res_path).exists()
    assert Path(res_path).stat().st_size > 1000

    img = Image.open(res_path)
    assert img.mode == "RGBA"
    assert img.width >= 560
    assert img.height >= 80


# =========================================================================
# 2. Kinetic Caption Engine Tests
# =========================================================================

def test_kinetic_captions_burst_chunking():
    tokens = [
        KineticWordToken(word="NEVER", start=0.5, end=0.8),
        KineticWordToken(word="place", start=0.85, end=1.1),
        KineticWordToken(word="captions", start=1.15, end=1.6),
        KineticWordToken(word="outside", start=1.65, end=2.0),
        KineticWordToken(word="safe", start=2.05, end=2.3),
        KineticWordToken(word="zones", start=2.35, end=2.8)
    ]

    bursts = KineticCaptionEngine.chunk_into_bursts(tokens, max_words_per_burst=4)
    assert len(bursts) == 2
    assert len(bursts[0]) == 4
    assert len(bursts[1]) == 2


def test_kinetic_captions_ass_generation(tmp_path):
    out_ass = tmp_path / "test_captions.ass"
    tokens = [
        KineticWordToken(word="NEVER", start=0.5, end=0.8, is_highlighted=True),
        KineticWordToken(word="PLACE", start=0.85, end=1.1),
        KineticWordToken(word="CAPTIONS", start=1.15, end=1.6)
    ]

    res_path = KineticCaptionEngine.generate_ass(tokens, str(out_ass))
    assert Path(res_path).exists()

    content = Path(res_path).read_text(encoding="utf-8")
    assert "[Script Info]" in content
    assert "PlayResX: 1080" in content
    assert "CaptionActivePill" in content
    assert "00DDFF" in content  # Yellow highlight BGR hex
    assert "Dialogue:" in content


# =========================================================================
# 3. Procedural Overlay Compositor Tests
# =========================================================================

def test_procedural_overlays(tmp_path):
    green_p = tmp_path / "green.png"
    red_p = tmp_path / "red.png"
    dashed_p = tmp_path / "dashed.png"
    yellow_p = tmp_path / "yellow.png"

    ProceduralOverlayCompositor.render_green_safezone_plate(str(green_p))
    ProceduralOverlayCompositor.render_red_danger_plate(str(red_p))
    ProceduralOverlayCompositor.render_dashed_guidelines_plate(str(dashed_p))
    ProceduralOverlayCompositor.render_yellow_highlight_plate(str(yellow_p))

    for p in [green_p, red_p, dashed_p, yellow_p]:
        assert p.exists()
        img = Image.open(str(p))
        assert img.size == (1080, 1920)
        assert img.mode == "RGBA"


# =========================================================================
# 4. Screen Recording Scrubber Tests
# =========================================================================

def test_screen_recording_scrubber(synthetic_sample_video, tmp_path):
    scrubber = ScreenRecordingScrubber(use_nvenc=False)
    out_video = tmp_path / "scrubbed.mp4"

    res_path = scrubber.scrub_and_reframe(
        input_video_path=synthetic_sample_video,
        output_video_path=str(out_video),
        target_width=1080,
        target_height=1920,
        strip_status_bar=True
    )

    assert Path(res_path).exists()
    probe = scrubber.probe_video(res_path)
    assert probe["width"] == 1080
    assert probe["height"] == 1920


# =========================================================================
# 5. Template Router Tests
# =========================================================================

def test_template_router_classification():
    # 1. Explicit override
    res1 = TemplateRouter.route_format(explicit_format="code_velocity")
    assert res1["format_type"] == VisualFormatType.CODE_VELOCITY
    assert res1["confidence"] == 1.0

    # 2. Code syntax heuristics
    res2 = TemplateRouter.route_format(brief_or_text="How to run git clone and npm install for fastest build")
    assert res2["format_type"] == VisualFormatType.CODE_VELOCITY

    # 3. Financial metric heuristics
    res3 = TemplateRouter.route_format(brief_or_text="Our Q3 ARR hit $1,400,000 with 340% growth")
    assert res3["format_type"] == VisualFormatType.METRIC_EXPLAINER

    # 4. Tweet Card metadata
    res4 = TemplateRouter.route_format(data_payload={"handle": "@developer", "display_name": "Dev"})
    assert res4["format_type"] == VisualFormatType.TWEET_AURA

    # 5. Split comparison
    res5 = TemplateRouter.route_format(brief_or_text="Old way vs new way to automate video editing")
    assert res5["format_type"] == VisualFormatType.SPLIT_COMPARISON


# =========================================================================
# 6. Quality Gauntlet Tier G6 Verification Tests
# =========================================================================

def test_quality_gauntlet_g6_checks():
    # Compliant Project
    good_project = {
        "aspect_ratio": "9:16",
        "title_y": 260,
        "caption_y": 1440,
        "text_max_x": 880,
        "face_exclusion_zone": [300, 480, 480, 480],  # Face at y=480..960
        "title_pill_style": {"corner_radius": 40},
        "overlays": [{"type": "safe_zone", "opacity": 0.22}]
    }
    audit_good = QualityGauntlet.audit_video_project_ir(good_project)
    assert audit_good["passed"] is True
    assert audit_good["score"] == 100

    # Faulty Project (Face occlusion + safe zone breach + invalid aspect)
    bad_project = {
        "aspect_ratio": "16:9",  # Bad aspect
        "title_y": 100,          # Collides with top status bar (<160)
        "caption_y": 1650,       # Collides with platform ticker (>1560)
        "text_max_x": 980,       # Collides with right rail engagement (>940)
        "face_exclusion_zone": [300, 200, 480, 300],  # Face at y=200..500 collides with title at y=100..200
        "title_pill_style": {"corner_radius": 10},    # Sharp corners (<20)
        "overlays": [{"type": "safe_zone", "opacity": 0.70}]  # Too opaque (>0.45)
    }
    audit_bad = QualityGauntlet.audit_video_project_ir(bad_project)
    assert audit_bad["passed"] is False
    assert len(audit_bad["violations"]) >= 5
    assert any("G6_SAFE_ZONE_BREACH" in v for v in audit_bad["violations"])
    assert any("G6_RIGHT_RAIL" in v for v in audit_bad["violations"])
    assert any("G6_PILL_GEOMETRY" in v for v in audit_bad["violations"])


# =========================================================================
# 7. Universal Video Factory Compilation Test
# =========================================================================

def test_universal_video_factory(synthetic_sample_video, tmp_path):
    factory = UniversalVideoFactory(use_nvenc=False)
    out_mp4 = tmp_path / "factory_reel.mp4"

    res_path = factory.render_reel(
        format_type=VisualFormatType.HUMAN_EDUCATIONAL,
        source_video_path=synthetic_sample_video,
        output_mp4_path=str(out_mp4),
        title_hook="UNIVERSAL FACTORY TEST",
        duration=2.0
    )

    assert Path(res_path).exists()
    assert Path(res_path).stat().st_size > 1000

    # Probe resolution
    probe = ScreenRecordingScrubber.probe_video(res_path)
    assert probe["width"] == 1080
    assert probe["height"] == 1920
