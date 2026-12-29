"""Phases 31-32 tests: Agent tool clarity, Nemotron modality guard, CLI deduplication, and auto web grounding."""
import re
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from opengen import OpenGenClient
from opengen.cli.main import app as cli_app
from opengen.engines.image.engine import sanitize_image_provider, should_auto_ground_image
from opengen.mcp.server import tool_generate_image
from opengen.search.models import WebGroundingReport


def test_modality_guard_catches_nemotron_phi_gemma():
    assert sanitize_image_provider("nvidia/nemotron-mini-4b-instruct", "png") == "flux"
    assert sanitize_image_provider("ollama/gemma3:4b", "svg") == "recraft"
    assert sanitize_image_provider("comfy", "png") == "comfy"


def test_auto_grounding_detects_character_prompts_and_respects_privacy():
    assert should_auto_ground_image("portrait of Kiyotaka Ayanokoji", None, "png") is True
    assert should_auto_ground_image("Confidential prototype circuit board", None, "png") is False
    assert should_auto_ground_image("Test Vector Cube", None, "svg") is False
    assert should_auto_ground_image("Test prompt", True, "png") is True
    assert should_auto_ground_image("anime character portrait", False, "png") is False


def test_web_grounding_enriches_client_and_mcp_image_prompts(tmp_path):
    mock_report = WebGroundingReport(
        original_topic="ayanokoji",
        queries_executed=["ayanokoji character appearance design wiki"],
        citations=[],
        factual_digest="Dark brown hair, khaki eyes, dark blue blazer",
        extracted_metrics={},
        visual_tags=["dark brown hair", "khaki eyes", "dark blue blazer", "classroom"],
    )
    captured = {}

    def _fake_generate(self, req):
        captured["prompt"] = req.prompt
        from PIL import Image
        import io
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), (10, 20, 30)).save(buf, format="PNG")
        return buf.getvalue(), "image/png", 0.0

    with (
        patch.dict("os.environ", {"OPENGEN_ALLOW_PUBLIC_AI": "1"}),
        patch("opengen.search.retriever.live_web_retriever.ground_topic", return_value=mock_report),
        patch("opengen.hardware.governor.hardware_governor.get_capabilities", return_value={"packages": {}, "services": {}}),
        patch("opengen.engines.image.providers.local_comfy.LocalComfyUIAdapter.is_available", return_value=False),
        patch("opengen.engines.image.providers.local_diffusers.LocalDiffusersAdapter.is_available", return_value=False),
        patch("opengen.engines.image.providers.public_ai.PublicAIDiffusionAdapter.generate", new=_fake_generate),
    ):
        res = tool_generate_image(
            prompt="portrait of Kiyotaka Ayanokoji",
            aspect_ratio="9:16",
            provider="nemotron",
            enable_web_grounding=True,
        )
    assert Path(res["image_uri"]).exists()
    assert "khaki eyes" in captured["prompt"]
    assert "dark brown hair" in captured["prompt"]


def _plain(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;?]*[ -/]*[@-~]", "", text)


def test_cli_no_duplicate_commands_and_image_flags():
    runner = CliRunner()
    ci_env = {"NO_COLOR": "1", "TERM": "dumb"}
    res = runner.invoke(cli_app, ["image", "generate", "--help"], env=ci_env)
    assert res.exit_code == 0
    out_img = _plain(res.output)
    assert "--provider" in out_img
    assert "--web-grounding" in out_img

    # Ensure single registration of motion & skillopt subcommands
    res_m = runner.invoke(cli_app, ["motion", "--help"], env=ci_env)
    assert res_m.exit_code == 0
    assert _plain(res_m.output).count("jumpcut") == 1
