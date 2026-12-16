"""Tests for Phase 23: Kokoro session caching, voice-clone fallback telemetry, lazy SFX dirs, A4 handwriting, piped whiteboard."""
from pathlib import Path
from unittest.mock import MagicMock, patch
import pymupdf

from opengen.domain.handwriting import RuledPaperSpecs
from opengen.engines.audio.engine import AudioEngine
from opengen.engines.audio.kokoro_adapter import KokoroOnnxAdapter
from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.handwriting.engine import HandwritingEngine
from opengen.engines.handwriting.whiteboard_animator import WhiteboardStrokeAnimator


def test_kokoro_caches_session_and_voice_clone_warns_when_skipped(tmp_path):
    fake_m = tmp_path / "k.onnx"
    fake_v = tmp_path / "v.bin"
    fake_m.write_bytes(b"m")
    fake_v.write_bytes(b"v")

    created = []
    class _FakeKokoro:
        def __init__(self, m, v):
            created.append((m, v))
        def create(self, text, **kw):
            import numpy as np
            return np.zeros(220, dtype=np.float32), 22050

    KokoroOnnxAdapter._session_cache.clear()
    with patch.object(KokoroOnnxAdapter, "resolve_model_paths", return_value=(fake_m, fake_v)), \
         patch.dict("sys.modules", {"kokoro_onnx": MagicMock(Kokoro=_FakeKokoro)}):
        KokoroOnnxAdapter.synthesize("First line", str(tmp_path / "a.wav"))
        KokoroOnnxAdapter.synthesize("Second line", str(tmp_path / "b.wav"))
    assert len(created) == 1

    with patch("opengen.engines.audio.chatterbox_adapter.ChatterboxAdapter.is_available", return_value=False), \
         patch.object(KokoroOnnxAdapter, "is_available", return_value=True), \
         patch.object(KokoroOnnxAdapter, "synthesize", side_effect=lambda t, p, **k: Path(p).write_bytes(b"RIFF") or p):
        AudioEngine.generate_speech("Hello", output_path=str(tmp_path / "clone.mp3"), apply_dsp_mastering=False, audio_prompt_path="ref.wav")
    assert AudioEngine.last_is_fallback is True
    assert AudioEngine.last_fallback_reason == "chatterbox_unavailable_voice_cloning_skipped"


def test_sfx_lazy_dir_creation(tmp_path):
    sfx_root = tmp_path / "sfx_empty"
    SFXAssetManager(root_dir=sfx_root)
    assert not (sfx_root / "sfx" / "transitions").exists()


def test_handwriting_a4_paper_size_and_raw_piped_whiteboard(tmp_path):
    specs_a4 = RuledPaperSpecs(paper_size="a4")
    eng = HandwritingEngine(specs=specs_a4)
    pdf_a4 = tmp_path / "a4_note.pdf"
    eng.generate_handwriting("International A4 page check.", str(pdf_a4))
    with pymupdf.open(pdf_a4) as doc:
        rect = doc[0].rect
        # 2481px x 3507px at 300 DPI matches A4 aspect (~0.707) vs Letter (0.773)
        assert round(rect.width / rect.height, 2) == 0.71

    mp4_out = tmp_path / "piped.mp4"
    WhiteboardStrokeAnimator.render_mp4(["Line 1 piped raw RGB"], str(mp4_out), width=240, height=426, fps=10)
    assert mp4_out.exists() and mp4_out.stat().st_size > 1000
