"""
Test Suite for Cross-Engine Modernization Across Engines 1 through 5:
- Engine 1: HairlineGridBuilder (Typst/DOCX), HierarchicalContextCompressor (AST token compression), Major Third Scale
- Engine 2: ShadercnPostProcessor (procedural filters), LineArtVectorTracer (SVG contour tracing)
- Engine 3: WhiteboardStrokeAnimator (SVG animated path), PenPhysicsSimulator (0.25mm archival pen), ADHDVisualChunker (Cornell notes)
- Engine 4: ShotcraftCatalog (120+ shot recipes), FilmStyleEngine (100+ local film styles), BRollCutawayEngine (transcript alignment)
- Engine 5: PPTMasterDecomposer (12-column Bento decomposition), InteractiveBentoRenderer (EvilButtons), CubeMotionTransitions (WAAPI)
- Orchestrator: EngineDispatcher routing generate_reels and generate_social_campaign
"""
import pytest
from pathlib import Path
from PIL import Image

# Engine 1 imports
from opengen.engines.document.hairline_grid import HairlineGridBuilder
from opengen.engines.document.context_compressor import HierarchicalContextCompressor
from opengen.engines.document.typst_compiler import TypstCompiler

# Engine 2 imports
from opengen.engines.image.shaders import ShadercnPostProcessor
from opengen.engines.image.line_art import LineArtVectorTracer

# Engine 3 imports
from opengen.engines.handwriting.whiteboard_animator import WhiteboardStrokeAnimator
from opengen.engines.handwriting.chunking import ADHDVisualChunker
from opengen.engines.handwriting.physics import PenPhysicsSimulator

# Engine 4 imports
from opengen.engines.motion.shotcraft import ShotcraftCatalog
from opengen.engines.motion.film_stylist import FilmStyleEngine
from opengen.engines.motion.broll_cutaway import BRollCutawayEngine

# Engine 5 imports
from opengen.engines.presentation.ppt_master import PPTMasterDecomposer
from opengen.engines.presentation.interactive_bento import InteractiveBentoRenderer
from opengen.engines.presentation.cube_transitions import CubeMotionTransitions

# Orchestrator imports
from opengen.orchestrator.dispatcher import EngineDispatcher
from opengen.client import OpenGenClient


# =========================================================================
# Engine 1: Document Studio Upgrades
# =========================================================================

def test_engine_1_hairline_grid_builder():
    cols = ["Item", "Quantity", "Price"]
    rows = [["Obsidian Core", "10", "$4,500"], ["Hairline Grid", "5", "$1,200"]]
    typst_table = HairlineGridBuilder.render_typst_table(cols, rows)

    assert "#table(" in typst_table
    assert "0.35pt" in typst_table  # Hairline divider
    assert "Obsidian Core" in typst_table

    # Dot-leader list
    dot_list = HairlineGridBuilder.render_dot_leader_table([{"name": "SKU A", "value": "$99"}])
    assert "dotted" in dot_list
    assert "0.35pt" in dot_list


def test_engine_1_context_compressor():
    pages = [
        "Executive Summary: Revenue reached $12,400,000 in Q3 with 42% growth. Risk of supply chain disruption remains minimal.",
        "Detailed operations: We achieved total throughput of 85,000 units. Compliance regulatory standards met across all segments."
    ]
    ast = HierarchicalContextCompressor.compress_archive_chunks(pages)
    assert ast["total_source_pages"] == 2
    assert len(ast["financial_ledger"]) >= 2
    assert any("12,400,000" in item["value"] for item in ast["financial_ledger"])
    assert len(ast["governance_constraints"]) >= 1


def test_engine_1_typst_major_third_scale():
    src = TypstCompiler.build_typst_source({"title": "Test Title", "subtitle": "Test Subtitle"})
    assert "30.5pt" in src  # Title
    assert "24.4pt" in src  # H1
    assert "19.5pt" in src  # H2
    assert "15.6pt" in src  # H3
    assert "12.5pt" in src  # Body


# =========================================================================
# Engine 2: Image Studio Upgrades
# =========================================================================

def test_engine_2_shadercn_post_processing(tmp_path):
    img = Image.new("RGBA", (256, 256), color=(50, 100, 150, 255))
    out_path = tmp_path / "processed_shader.png"

    processed = ShadercnPostProcessor.process_pipeline(
        image_input=img,
        output_path=out_path,
        enable_grain=True,
        enable_chroma=True,
        enable_caustics=True
    )
    assert out_path.exists()
    assert processed.size == (256, 256)


def test_engine_2_line_art_vector_tracing(tmp_path):
    img = Image.new("L", (128, 128), color=255)
    # Draw simple dark box inside
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    d.rectangle([30, 30, 90, 90], fill=0)

    svg_out = tmp_path / "line_art.svg"
    svg_str = LineArtVectorTracer.trace_contours_to_svg(img, output_svg_path=svg_out)
    assert svg_out.exists()
    assert "<svg" in svg_str
    assert "path" in svg_str


# =========================================================================
# Engine 3: Handwriting Studio Upgrades
# =========================================================================

def test_engine_3_whiteboard_animator(tmp_path):
    paths = ["M 50 50 L 200 50 L 200 200", "M 250 50 L 400 200"]
    svg_out = tmp_path / "whiteboard.svg"
    svg_content = WhiteboardStrokeAnimator.generate_animated_svg(paths, output_svg_path=svg_out)

    assert svg_out.exists()
    assert "@keyframes drawStroke" in svg_content
    assert "stroke-dashoffset" in svg_content


def test_engine_3_archival_pen_physics():
    # Hairline 0.25mm archival pen physics: w(v) = w0 * (1 + v / v0)^(-alpha)
    w_slow = PenPhysicsSimulator.calculate_stroke_thickness(velocity=0.2, pen_type="archival_025mm")
    w_fast = PenPhysicsSimulator.calculate_stroke_thickness(velocity=3.0, pen_type="archival_025mm")
    assert w_slow > w_fast  # Physical velocity decay
    assert w_slow <= 1.0


def test_engine_3_adhd_visual_chunking():
    cues = ["Velocity", "Entropy"]
    notes = ["Calculated via gradient descent", "Measured in bits per token"]
    res = ADHDVisualChunker.layout_cornell_notes(cues, notes, summary="Keep visual entropy high.")

    assert res["layout"] == "cornell_chunked"
    assert len(res["rows"]) == 2
    assert res["summary_box"]["title"] == "KEY TAKEAWAY"


# =========================================================================
# Engine 4: Motion Graphics Studio Upgrades
# =========================================================================

def test_engine_4_shotcraft_recipes():
    seq = ShotcraftCatalog.build_shot_sequence("Test SaaS Blitz", total_duration=15.0)
    assert len(seq) == 5
    assert seq[0]["name"] == "Hero Punch-In"
    assert "zoompan" in seq[0]["ffmpeg_filter"]


def test_engine_4_film_styles():
    style = FilmStyleEngine.get_style("aura_obsidian")
    assert "curves=" in style["ffmpeg_filter"]

    all_styles = FilmStyleEngine.list_all_styles()
    assert "cyberpunk_neon" in all_styles
    assert "anime_cel_day" in all_styles
    assert "noir_gold" in all_styles


def test_engine_4_broll_cutaway_engine():
    words = [
        {"word": "our", "start": 0.0, "end": 0.3},
        {"word": "revenue", "start": 0.4, "end": 0.8},
        {"word": "grew", "start": 0.9, "end": 1.2}
    ]
    cutaways = BRollCutawayEngine.match_cutaways_to_transcript(words, ["broll_clip.mp4"])
    assert len(cutaways) >= 1
    assert cutaways[0]["theme"] == "finance"
    assert cutaways[0]["trigger_word"] == "revenue"


# =========================================================================
# Engine 5: Presentation Studio Upgrades
# =========================================================================

def test_engine_5_ppt_master_decomposition():
    text = "We achieved $14,000,000 in annual recurring revenue with 99.4% uptime and 15ms latency."
    slides = PPTMasterDecomposer.decompose_text_to_slides(text)
    assert len(slides) == 3
    assert slides[0].layout_type in ["stat_card_grid", "bento_grid"]
    assert slides[1].layout_type == "comparison_matrix"
    assert slides[2].layout_type == "roadmap_timeline"


def test_engine_5_interactive_bento_renderer():
    text = "Core KPIs: $5M revenue."
    slides = PPTMasterDecomposer.decompose_text_to_slides(text)
    deck_html = InteractiveBentoRenderer.render_interactive_deck(slides)

    assert "evil-button" in deck_html
    assert "0.5pt solid rgba(255, 255, 255, 0.08)" in deck_html
    assert "bento-box" in deck_html


def test_engine_5_cube_motion_waapi():
    script = CubeMotionTransitions.get_transition_script()
    assert "cubic-bezier" in script
    assert "applyCubeMotion" in script
    assert "morph" in CubeMotionTransitions.CURVES


# =========================================================================
# Orchestrator & Client Integration Tests
# =========================================================================

def test_orchestrator_dispatcher_routing():
    dispatcher = EngineDispatcher()
    # Dispatching unknown tool
    err_res = dispatcher.dispatch("call_99", "generate_unknown", {})
    assert err_res.success is False

    # Check client social namespace
    client = OpenGenClient()
    assert hasattr(client, "social")
    assert hasattr(client.social, "generate_batch")
    assert hasattr(client.social, "review")
    assert hasattr(client.social, "approve")
    assert hasattr(client.social, "publish")
