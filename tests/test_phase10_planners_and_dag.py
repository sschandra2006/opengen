"""Tests for Phase 10: Fallback telemetry, DocumentPlanner, KokoroOnnxAdapter, voice cloning, and DAG chaining."""
import importlib.util
from pathlib import Path
from unittest.mock import patch

from opengen.client import (
    AudioResult,
    DocumentResult,
    HandwritingResult,
    ImageResult,
    MotionResult,
    OpenGenClient,
    PresentationResult,
    UIResult,
)
from opengen.engines.audio.engine import AudioEngine
from opengen.engines.audio.kokoro_adapter import KokoroOnnxAdapter
from opengen.engines.document.planner import DocumentPlanner, PlannedDocumentOutline, PlannedSection
from opengen.orchestrator.orchestrator import AIOrchestrator, OrchestrationArtifact
from opengen.orchestrator.tools import ENGINE_TOOLS


def test_result_models_expose_fallback_telemetry_defaults():
    models = [
        DocumentResult(docx_path="a.docx"),
        PresentationResult(pptx_path="a.pptx", slide_count=3),
        ImageResult(file_path="a.png", mime_type="image/png", width=64, height=64),
        MotionResult(file_path="a.mp4", duration=5.0),
        HandwritingResult(file_path="a.pdf"),
        AudioResult(file_path="a.mp3"),
        UIResult(code="<div/>", is_valid=True, critic_score=95),
    ]
    for m in models:
        assert hasattr(m, "is_fallback")
        assert hasattr(m, "fallback_reason")
        assert m.is_fallback is False
        assert m.fallback_reason is None


def test_document_planner_llm_and_offline_fallback(tmp_path):
    fake_outline = PlannedDocumentOutline(
        executive_summary="Concise edge compute rollout.",
        sections=[
            PlannedSection(heading="Architecture", content="Zero-downtime edge nodes."),
            PlannedSection(heading="Costs", content="Delve into leverage paradigm synergies."),
        ],
    )
    with patch("opengen.providers.manager.provider_manager.generate_structured", return_value=(fake_outline, None)):
        plan = DocumentPlanner.plan_report("Edge AI 2026")
    assert plan["is_fallback"] is False
    assert len(plan["sections"]) == 2
    # Humanizer strips corporate AI slop words cleanly
    assert "delve" not in plan["sections"][1]["content"].lower()

    client = OpenGenClient()
    with patch.object(DocumentPlanner, "plan_report", return_value={
        "executive_summary": "Summary",
        "sections": [{"heading": "Overview", "content": "Details"}],
        "tables": [],
        "is_fallback": True,
        "fallback_reason": "offline_document_outline",
    }):
        doc_res = client.documents.create(
            title="Offline Plan Test",
            output_docx_path=tmp_path / "out.docx",
            output_pdf_path=tmp_path / "out.pdf",
        )
    assert Path(doc_res.docx_path).exists()
    assert Path(doc_res.pdf_path).exists()
    assert doc_res.is_fallback is True
    assert doc_res.fallback_reason == "offline_document_outline"


def test_kokoro_adapter_and_voice_cloning_plumbing(tmp_path):
    fake_model = tmp_path / "kokoro-v1.0.onnx"
    fake_voices = tmp_path / "voices-v1.0.bin"
    fake_model.write_bytes(b"onnx")
    fake_voices.write_bytes(b"bin")
    ref_wav = tmp_path / "ref.wav"
    ref_wav.write_bytes(b"RIFF")

    with patch.dict("os.environ", {
        "OPENGEN_KOKORO_MODEL": str(fake_model),
        "OPENGEN_KOKORO_VOICES": str(fake_voices),
    }):
        m, v = KokoroOnnxAdapter.resolve_model_paths()
        assert m == fake_model
        assert v == fake_voices

    # Voice cloning path should forward cleanly into ChatterboxAdapter when available
    with patch("opengen.engines.audio.chatterbox_adapter.ChatterboxAdapter.is_available", return_value=True), \
         patch("opengen.engines.audio.chatterbox_adapter.ChatterboxAdapter.synthesize") as mock_cb:
        def _write_cb(text, out_wav, **kwargs):
            Path(out_wav).write_bytes(b"RIFFdata")
            return out_wav
        mock_cb.side_effect = _write_cb
        AudioEngine.generate_speech(
            text="Clone check.",
            output_path=str(tmp_path / "cloned.mp3"),
            apply_dsp_mastering=False,
            audio_prompt_path=str(ref_wav),
        )
        assert mock_cb.call_args.kwargs["audio_prompt_path"] == str(ref_wav)
        assert AudioEngine.last_is_fallback is False


def test_orchestrator_dag_prev_refs_and_diagram_3d_tools(tmp_path):
    arts = [
        OrchestrationArtifact(engine="image", file_type="png", file_path="img_step1.png", file_size_bytes=123),
        OrchestrationArtifact(engine="audio", file_type="mp3", file_path="vo_step2.mp3", file_size_bytes=456),
    ]
    resolved = AIOrchestrator._resolve_artifact_refs(
        {"image": "$prev.image", "audio": "$prev.audio", "nested": ["$prev.file"]},
        arts,
    )
    assert resolved == {"image": "img_step1.png", "audio": "vo_step2.mp3", "nested": ["vo_step2.mp3"]}

    tool_names = {t["function"]["name"] for t in ENGINE_TOOLS}
    assert {"generate_diagram", "generate_3d"}.issubset(tool_names)

    orch = AIOrchestrator()
    res_diag = orch.dispatcher.dispatch("c1", "generate_diagram", {
        "title": "DAG Flow",
        "nodes": [{"id": "a", "label": "Input", "connect_to": ["b"]}, {"id": "b", "label": "Output"}],
    })
    assert res_diag.success and Path(res_diag.files[0]["path"]).exists()

    res_3d = orch.dispatcher.dispatch("c2", "generate_3d", {"pipe_expr": "cube(1.5)", "export_format": "obj"})
    assert res_3d.success and Path(res_3d.files[0]["path"]).exists()
