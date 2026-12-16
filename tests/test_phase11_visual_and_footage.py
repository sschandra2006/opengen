"""Tests for Phase 11: LocalComfyUIAdapter, Recraft SVG DiagramEngine fallback, edit_image, handwriting cursive fonts/MP4, and FootageAuditor."""
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from opengen.client import OpenGenClient
from opengen.engines.handwriting.glyph_bank import GlyphVariantBank
from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter
from opengen.engines.motion.footage_auditor import FootageAuditor


def test_local_comfy_discovery_and_checkpoint_profile():
    adapter = LocalComfyUIAdapter(base_url="http://127.0.0.1:8188")
    assert adapter.base_url == "http://127.0.0.1:8188"
    assert adapter._native_latent_dims(1280, 720, "sdxl") == (1216, 832)
    assert adapter._native_latent_dims(720, 1280, "sd15") == (512, 896)


def test_recraft_svg_fallback_and_real_image_edit(tmp_path):
    client = OpenGenClient()
    with patch("opengen.engines.image.providers.recraft_vector.settings.RECRAFT_API_KEY", None):
        client_img = client.images.generate(
            prompt="microservice gateway pipeline",
            output_format="svg",
            bypass_cache=True,
        )
    assert Path(client_img.file_path).exists()
    svg_txt = Path(client_img.file_path).read_text(encoding="utf-8")
    assert "<polygon" in svg_txt.lower() and "#090d16" in svg_txt.lower()
    assert client_img.is_fallback is True

    # Real pixel editing preserves dimensions and modifies pixel data + respects mask
    src = tmp_path / "src.png"
    mask = tmp_path / "mask.png"
    Image.new("RGB", (64, 64), (100, 150, 200)).save(src)
    mask_im = Image.new("L", (64, 64), 0)
    mask_im.paste(255, (0, 0, 32, 64))
    mask_im.save(mask)

    edited = client.images.edit(src, instruction="invert colors and crisp contrast", mask_path=mask)
    assert Path(edited.file_path).exists()
    with Image.open(edited.file_path) as out_im:
        assert out_im.getpixel((10, 10))[:3] != out_im.getpixel((50, 10))[:3]


def test_glyph_bank_cursive_discovery_and_whiteboard_mp4(tmp_path):
    bank = GlyphVariantBank(font_size=28)
    assert bank.resolved_font_path is None or "calibri" not in bank.resolved_font_path.lower()
    font = bank.get_font_for_char("H", 0, {})
    assert font is not None

    client = OpenGenClient()
    mp4_path = client.handwriting.render_whiteboard_mp4(
        lines=["Step 1: Sketch locally", "Step 2: Export crisp MP4"],
        output_mp4_path=tmp_path / "wb.mp4",
        width=360,
        height=640,
        fps=12,
    )
    assert Path(mp4_path).exists()
    assert Path(mp4_path).stat().st_size > 1000


def test_footage_auditor_real_opencv_saliency(tmp_path):
    import cv2
    import numpy as np

    vid = tmp_path / "sample.mp4"
    writer = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (160, 90))
    for i in range(25):
        frame = np.zeros((90, 160, 3), dtype=np.uint8)
        if i < 12:
            cv2.rectangle(frame, (10 + i * 3, 20), (40 + i * 3, 70), (255, 255, 255), -1)
        else:
            cv2.circle(frame, (120, 45), 25, (0, 220, 120), -1)
        writer.write(frame)
    writer.release()

    report = FootageAuditor().audit_footage(str(vid))
    assert len(report.shots) >= 1
    assert report.shots[0].duration > 0
    assert 0.1 <= report.shots[0].focal_center_x <= 0.9
