"""Tests for Phase 13: Ported Carousel, Thumbnails + Harness, MemeGenerator, YouTube publisher, and neutral TweetReelConfig."""
from pathlib import Path
from PIL import Image

from opengen.client import OpenGenClient
from opengen.engines.social.meme_generator import MemeArchetypeCatalog, MemePlateGenerator
from opengen.engines.social.thumbnails import ThumbnailSelfImprovingHarness
from opengen.engines.social.tweet_reel_factory import TweetReelConfig


def test_neutral_tweet_reel_config_defaults():
    cfg = TweetReelConfig()
    assert "chandra" not in cfg.display_name.lower()
    assert "chandra" not in cfg.handle.lower()
    assert cfg.handle.startswith("@")


def test_carousel_and_thumbnail_and_harness_end_to_end(tmp_path):
    client = OpenGenClient()
    deck = client.social.create_carousel(
        topic="Local AI Agents",
        num_slides=3,
        aspect_ratio="4:5",
        output_dir=tmp_path / "carousel",
        generate_pdf=True,
    )
    assert deck["total_slides"] == 3
    assert len(deck["slide_images"]) == 3
    assert all(Path(p).exists() for p in deck["slide_images"])
    assert Path(deck["pdf_document"]).exists()

    bg = tmp_path / "bg.png"
    Image.new("RGB", (640, 360), (20, 24, 34)).save(bg)
    thumb = client.social.create_thumbnail(
        title_hook="Zero Cloud Cost Pipeline",
        subtitle_text="Tested on CPU",
        format_type="16:9",
        background_image_path=bg,
        output_png_path=tmp_path / "thumb.png",
    )
    assert Path(thumb).exists()
    audit = client.social.audit_thumbnail(thumb)
    assert "score" in audit and "dhash" in audit and len(audit["dhash"]) == 16

    harness = ThumbnailSelfImprovingHarness(memory_path=tmp_path / "mem.json")
    prompt, mods, seed = harness.propose_prompt("obsidian server rack", seed=42)
    assert "obsidian server rack" in prompt and isinstance(mods, dict) and seed == 42


def test_meme_archetypes_and_plate_and_sticker(tmp_path):
    client = OpenGenClient()
    match = MemeArchetypeCatalog.match_transcript_text("200 iq galaxy secret trap")
    assert match["archetype_id"] == "brain_melt"

    meme_path = client.social.create_meme(
        caption="Wait what just compiled?",
        output_path=tmp_path / "meme.png",
    )
    assert Path(meme_path).exists()
    sticker = MemePlateGenerator.create_reaction_sticker("Nice move!", str(tmp_path / "sticker.png"))
    assert Path(sticker).exists()


def test_youtube_probe_video_quality(tmp_path):
    import cv2
    import numpy as np

    vid = tmp_path / "short.mp4"
    writer = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 24.0, (180, 320))
    for _ in range(12):
        writer.write(np.zeros((320, 180, 3), dtype=np.uint8))
    writer.release()

    client = OpenGenClient()
    info = client.social.validate_youtube_video(vid)
    assert info["width"] == 180 and info["height"] == 320
