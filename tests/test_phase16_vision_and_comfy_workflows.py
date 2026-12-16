"""Tests for Phase 16: LocalVisionTagger keyframe annotation and ComfyUI multi-workflow / inpaint routing."""
import io
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image

from opengen.engines.image.engine import ImageEngine
from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter
from opengen.engines.motion.footage_auditor import FootageAuditor
from opengen.engines.motion.local_vision_tagger import LocalVisionTagger


def test_local_vision_tagger_vlm_and_opencv_fallback(tmp_path):
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (20, 30, 80)).save(buf, format="PNG")
    img_bytes = buf.getvalue()

    with patch.object(LocalVisionTagger, "pick_local_vlm", return_value=None):
        off = LocalVisionTagger.caption_frame(img_bytes)
    assert off["is_fallback"] is True
    assert off["backend"] == "opencv_heuristic"
    assert "moody" in off["caption"] or "palette" in off["caption"]

    with patch.object(LocalVisionTagger, "pick_local_vlm", return_value="qwen2.5vl:3b"), \
         patch("httpx.Client.post", return_value=SimpleNamespace(raise_for_status=lambda: None, json=lambda: {"response": "Dark studio product on obsidian desk"})):
        on = LocalVisionTagger.caption_frame(img_bytes)
    assert on["is_fallback"] is False
    assert on["backend"] == "ollama/qwen2.5vl:3b"
    assert "obsidian desk" in on["caption"]


def test_footage_auditor_keyframe_tagging_enrichment(tmp_path):
    import cv2
    import numpy as np

    vid = tmp_path / "clip.mp4"
    w = cv2.VideoWriter(str(vid), cv2.VideoWriter_fourcc(*"mp4v"), 10.0, (128, 72))
    for _ in range(10):
        w.write(np.full((72, 128, 3), 25, dtype=np.uint8))
    w.release()

    with patch.object(LocalVisionTagger, "caption_frame", return_value={"caption": "Low-key unboxing", "backend": "ollama/moondream", "is_fallback": False}):
        report = FootageAuditor().audit_footage(str(vid), tag_keyframes=True)
    assert "Low-key unboxing" in report.shots[0].action_summary


def test_comfy_inpaint_workflow_and_image_engine_edit_routing(tmp_path):
    adapter = LocalComfyUIAdapter()
    wf = adapter._build_inpaint_workflow(
        prompt="studio chrome finish",
        image_name="src.png",
        mask_name="mask.png",
        seed=7,
        profile={"steps": 6, "cfg": 2.0, "sampler_name": "dpmpp_sde", "scheduler": "karras"},
        checkpoint="Lightning.safetensors",
    )
    assert wf["13"]["class_type"] == "LoadImageMask"
    assert wf["14"]["class_type"] == "VAEEncodeForInpaint"

    src = tmp_path / "prod.png"
    buf = io.BytesIO()
    Image.new("RGB", (48, 48), (120, 120, 120)).save(buf, format="PNG")
    src.write_bytes(buf.getvalue())

    eng = ImageEngine()
    with patch.object(eng.local_comfy, "is_available", return_value=True), \
         patch.object(eng.local_comfy, "edit_image", return_value=(buf.getvalue(), "image/png", 0.0)):
        res_comfy = eng.edit_image(str(src), "replace background")
    assert res_comfy.provider_used == "local_comfy"
    assert res_comfy.is_fallback is False

    with patch.object(eng.local_comfy, "is_available", return_value=False):
        res_cpu = eng.edit_image(str(src), "brighten")
    assert res_cpu.provider_used == "pillow_editor"
    assert res_cpu.is_fallback is True
