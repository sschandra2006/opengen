"""Tests for Phase 21: Word-boundary orchestrator routing, Pollinations privacy opt-in, DALL-E pricing, and edit honesty."""
from pathlib import Path
from unittest.mock import patch
from PIL import Image

from opengen.domain.image import ImageRequest
from opengen.engines.image.engine import ImageEngine
from opengen.engines.image.providers.public_ai import PublicAIDiffusionAdapter
from opengen.orchestrator.orchestrator import AIOrchestrator
from opengen.providers.registry import MODEL_REGISTRY


def test_orchestrator_word_boundary_prevents_false_ad_video_triggers():
    orch = AIOrchestrator()
    calls_read = orch._infer_tools_from_prompt("Read this document and summarize into a report")
    names_read = {c["function"]["name"] for c in calls_read}
    assert "generate_document" in names_read
    assert "generate_video" not in names_read

    calls_ss = orch._infer_tools_from_prompt("Create an Excel spreadsheet for Q4 SaaS metrics")
    names_ss = {c["function"]["name"] for c in calls_ss}
    assert "generate_spreadsheet" in names_ss
    assert "generate_video" not in names_ss


def test_public_ai_blocks_unsolicited_prompt_leakage():
    adapter = PublicAIDiffusionAdapter()
    req = ImageRequest(prompt="Confidential prototype circuit board")
    with patch.dict("os.environ", {"OPENGEN_ALLOW_PUBLIC_AI": "0"}):
        with patch("httpx.Client.get") as mock_get:
            raw, mime, cost = adapter.generate(req)
            mock_get.assert_not_called()
    assert len(raw) > 100 and mime == "image/png" and cost == 0.0


def test_image_edit_unsupported_semantic_instruction_reports_honest_reason(tmp_path):
    src = tmp_path / "img.png"
    Image.new("RGB", (40, 40), (100, 100, 100)).save(src)
    eng = ImageEngine()
    with patch.object(eng.local_comfy, "is_available", return_value=False):
        res = eng.edit_image(str(src), "remove the person on the left")
    assert res.is_fallback is True
    assert res.fallback_reason == "unsupported_semantic_edit_offline_comfy_required"


def test_registry_has_modern_frontier_models():
    assert "anthropic/claude-sonnet-4-20250514" in MODEL_REGISTRY
    assert "openai/gpt-4.1" in MODEL_REGISTRY
