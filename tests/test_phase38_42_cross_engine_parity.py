"""Phases 38-42 cross-engine parity tests."""

from __future__ import annotations

import json
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from pydantic import BaseModel
from typer.testing import CliRunner

from opengen.cli.main import app as cli_app
from opengen.config import settings
from opengen.domain.image import ImageRequest
from opengen.engines.audio.engine import AudioEngine
from opengen.engines.audio.music_gen import GenerativeMusicAdapter
from opengen.engines.document.planner import DocumentPlanner
from opengen.engines.handwriting.glyph_bank import GlyphVariantBank
from opengen.engines.image.diagram_engine import DiagramEngine
from opengen.engines.image.engine import should_auto_ground_image
from opengen.engines.image.optical_director import OpticalPromptDirector
from opengen.engines.image.providers.local_diffusers import LocalDiffusersAdapter
from opengen.engines.motion.video_gen import GenerativeVideoAdapter
from opengen.engines.spreadsheet.engine import SpreadsheetEngine
from opengen.engines.ui.engine import UIEngine
from opengen.search.models import WebGroundingReport


def test_clip_compact_expansion_and_auto_grounding_entity_retention():
    expanded = OpticalPromptDirector.expand_prompt(
        "Kiyotaka Ayanokoji, light brown spiky hair, khaki golden eyes, red blazer",
        style="photorealistic",
        preset_type="portrait",
        compact=True,
    )
    assert expanded.startswith("Kiyotaka Ayanokoji")
    assert len(expanded.split()) <= 68
    # Named multi-word entity keeps auto-grounding active even with <=4 guessed attributes
    assert should_auto_ground_image("portrait of Kiyotaka Ayanokoji, brown hair, blue shirt", None, "png") is True
    assert should_auto_ground_image("Confidential prototype unit, hair eyes", None, "png") is False
    assert should_auto_ground_image("portrait of Kiyotaka Ayanokoji", False, "png") is False


def test_local_diffusers_uses_turbo_steps_and_seed(monkeypatch):
    import sys
    monkeypatch.setenv("OPENGEN_LOCAL_TURBO_STEPS", "4")
    fake_img = MagicMock()

    def _save(buf, format="PNG"):
        from PIL import Image
        Image.new("RGB", (64, 64), (20, 40, 60)).save(buf, format="PNG")

    fake_img.save.side_effect = _save
    fake_pipe = MagicMock(return_value=SimpleNamespace(images=[fake_img]))
    fake_torch = SimpleNamespace(
        cuda=SimpleNamespace(is_available=lambda: False),
        Generator=lambda device="cpu": SimpleNamespace(manual_seed=lambda s: f"gen:{device}:{s}"),
    )

    adapter = LocalDiffusersAdapter()
    adapter._pipe = fake_pipe
    req = ImageRequest(prompt="test portrait", aspect_ratio="1:1", seed=42)
    with patch.dict(sys.modules, {"torch": fake_torch}):
        raw, mime, cost = adapter.generate(req)
    assert mime == "image/png" and cost == 0.0 and len(raw) > 20
    call_kwargs = fake_pipe.call_args.kwargs
    assert call_kwargs["num_inference_steps"] == 4
    assert call_kwargs["guidance_scale"] == 0.0
    assert call_kwargs["generator"] == "gen:cpu:42"


def test_audio_engine_wires_f5_tts_for_voice_cloning(tmp_path):
    ref_wav = tmp_path / "ref.wav"
    ref_wav.write_bytes(b"RIFF0000WAVEfmt ")
    cloned_wav = tmp_path / "cloned.wav"
    with wave.open(str(cloned_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(b"\x00\x00" * 2205)

    out_mp3 = tmp_path / "out.mp3"
    with (
        patch("opengen.engines.audio.chatterbox_adapter.ChatterboxAdapter.is_available", return_value=False),
        patch("opengen.engines.audio.f5_tts_adapter.F5TTSAdapter.is_available", return_value=True),
        patch(
            "opengen.engines.audio.f5_tts_adapter.F5TTSAdapter.synthesize",
            return_value={"file_path": str(cloned_wav), "backend": "f5_tts_cloned", "is_fallback": False, "fallback_reason": None},
        ) as mock_f5,
    ):
        res_path = AudioEngine.generate_speech(
            text="Hello world test.",
            output_path=str(out_mp3),
            apply_dsp_mastering=False,
            audio_prompt_path=str(ref_wav),
        )
        assert Path(res_path).exists()
        assert mock_f5.called
        assert AudioEngine.last_is_fallback is False


def test_multilayer_music_synth_fallback(tmp_path):
    out_audio = tmp_path / "bed.mp3"
    with patch.object(GenerativeMusicAdapter, "has_musicgen", return_value=False):
        res = GenerativeMusicAdapter.generate_music("upbeat synth", duration=2.0, mood="energetic", output_path=str(out_audio))
    assert Path(res["file_path"]).exists()
    assert Path(res["file_path"]).stat().st_size > 500


def test_ui_engine_preserves_non_dashboard_archetypes():
    class _Sec:
        def __init__(self, t, v, d, b):
            self.title, self.value, self.description, self.badge = t, v, d, b

    fake_page = SimpleNamespace(
        title="OpenGen Plans",
        archetype="pricing",
        headline="Transparent tiers",
        sections=[
            _Sec("Free", "$0", "Local CPU + Ollama", "Popular"),
            _Sec("Pro", "$19", "Cloud FLUX + 4K", "Best"),
        ],
    )
    with patch("opengen.providers.manager.provider_manager.generate_structured", return_value=(fake_page, {})):
        res = UIEngine.generate_page("Create a pricing page for OpenGen", design_world="obsidian_fintech")
    assert "Select Free plan" in res["code"]
    assert "$19" in res["code"]
    assert "Updated in real-time" not in res["code"]  # Did NOT collapse to Bento KPI cards


def test_diagram_engine_multirow_and_layered_topologies(tmp_path):
    nodes = [{"label": f"Node {i}", "sub": f"Layer description line wrapping check {i}"} for i in range(6)]
    svg_flow = DiagramEngine.render_svg(nodes, diagram_type="flowchart", title="Pipeline")
    assert svg_flow.count("<rect ") >= 7  # canvas + 6 wrapped nodes
    svg_arch = DiagramEngine.render_svg(nodes[:3], diagram_type="layered", output_svg_path=str(tmp_path / "arch.svg"))
    assert Path(tmp_path / "arch.svg").exists()
    assert 'height="' in svg_arch


def test_planner_grounding_spreadsheet_comfy_video_and_doctor(tmp_path, monkeypatch):
    mock_rep = WebGroundingReport(
        original_topic="EV Battery 2026",
        queries_executed=["EV Battery 2026 specs"],
        citations=[],
        factual_digest="Solid-state density hits 450 Wh/kg.",
        extracted_metrics={},
        visual_tags=[],
    )
    with (
        patch("opengen.search.retriever.live_web_retriever.ground_topic", return_value=mock_rep) as mock_gt,
        patch("opengen.providers.manager.provider_manager.generate_structured", side_effect=RuntimeError("offline")),
    ):
        doc_plan = DocumentPlanner.plan_report("EV Battery 2026", enable_web_grounding=True)
        assert mock_gt.called
        assert len(doc_plan["sections"]) >= 2

        wb = SpreadsheetEngine.plan_and_create("Q1 Budget", "Quarterly revenue tracker", output_path=str(tmp_path / "b.xlsx"))
        assert Path(wb["file_path"]).exists()

    # GlyphVariantBank checks data/fonts
    fonts_dir = settings.DATA_DIR / "fonts"
    fonts_dir.mkdir(parents=True, exist_ok=True)
    fake_ttf = fonts_dir / "custom_hand_test.ttf"
    fake_ttf.write_bytes(b"\x00\x01\x00\x00")
    try:
        resolved = GlyphVariantBank._discover_handwriting_font()
        assert resolved is not None
    finally:
        fake_ttf.unlink(missing_ok=True)

    # GenerativeVideoAdapter ComfyUI video endpoint bridge
    monkeypatch.setenv("OPENGEN_COMFY_VIDEO_URL", "http://127.0.0.1:8188/prompt")
    monkeypatch.setenv("OPENGEN_COMFY_VIDEO_WORKFLOW", json.dumps({"prompt": "__PROMPT__"}))
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"prompt_id": "vid-123"}
    fake_client = MagicMock()
    fake_client.__enter__.return_value.post.return_value = fake_resp
    with patch("httpx.Client", return_value=fake_client):
        vid = GenerativeVideoAdapter.generate_video("neon rain cityscape")
        assert vid["backend"] == "comfyui_video_queued"

    # CLI doctor command
    import re
    runner = CliRunner()
    res = runner.invoke(cli_app, ["doctor"], env={"NO_COLOR": "1", "TERM": "dumb"})
    assert res.exit_code == 0
    assert "OpenGen Environment Doctor" in re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", res.output)
