"""Tests for Phase 14: SpreadsheetEngine (.xlsx/.csv), GenerativeVideoAdapter (T2V), and GenerativeMusicAdapter."""
from pathlib import Path
from unittest.mock import patch

from opengen.client import OpenGenClient
from opengen.orchestrator.orchestrator import AIOrchestrator
from opengen.orchestrator.tools import ENGINE_TOOLS


def test_spreadsheet_creation_and_orchestrator_dispatch(tmp_path):
    client = OpenGenClient()
    res = client.spreadsheets.create(
        title="Q4 Budget",
        sheets=[
            {
                "name": "Summary",
                "headers": ["Category", "Q3", "Q4"],
                "rows": [["Compute", 1200, 1450], ["Storage", 300, 320], ["Total", "=SUM(B2:B3)", "=SUM(C2:C3)"]],
            }
        ],
        output_path=tmp_path / "budget.xlsx",
    )
    assert Path(res["file_path"]).exists()
    assert res["format"] in ("xlsx", "csv")

    assert any(t["function"]["name"] == "generate_spreadsheet" for t in ENGINE_TOOLS)
    orch = AIOrchestrator()
    exec_res = orch.dispatcher.dispatch("s1", "generate_spreadsheet", {
        "title": "KPIs",
        "sheets": [{"name": "Metrics", "headers": ["Metric", "Value"], "rows": [["MRR", 42000]]}],
    })
    assert exec_res.success and Path(exec_res.files[0]["path"]).exists()


def test_generative_music_adapter_cpu_synth_and_mastering(tmp_path):
    client = OpenGenClient()
    with patch("opengen.engines.audio.music_gen.GenerativeMusicAdapter.has_musicgen", return_value=False):
        res = client.audio.generate_music(
            prompt="Calm dark synth backdrop",
            duration=2.0,
            mood="ambient",
            output_path=tmp_path / "ambient.mp3",
        )
    assert Path(res.file_path).exists()
    assert Path(res.file_path).stat().st_size > 1000
    assert res.is_fallback is True
    assert res.fallback_reason == "musicgen_unavailable_numpy_ambient_synth"


def test_generative_video_adapter_kinetic_fallback(tmp_path):
    client = OpenGenClient()
    with patch.dict("os.environ", {"OPENGEN_VIDEO_API_URL": ""}):
        res = client.motion.generate_video(
            prompt="Launch fast local pipelines",
            duration=3.0,
            aspect_ratio="9:16",
            output_mp4_path=tmp_path / "kinetic.mp4",
        )
    assert Path(res.file_path).exists()
    assert Path(res.file_path).stat().st_size > 1000
    assert res.is_fallback is True
