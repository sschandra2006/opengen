"""Tests for Phase 15: RapidOCR/Ocria image+PDF extraction, LocalAudioTranscriber, and OnnxSemanticRanker."""
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image, ImageDraw

from opengen.engines.audio.transcriber import LocalAudioTranscriber
from opengen.engines.document.reference.ocria_extractor import OcriaExtractor
from opengen.engines.motion.engine import MotionEngine
from opengen.graph.pruner import SubgraphPruner
from opengen.graph.semantic_ranker import OnnxSemanticRanker


def test_ocria_extractor_rapidocr_image_and_scanned_fallback(tmp_path):
    img_p = tmp_path / "receipt.png"
    im = Image.new("RGB", (320, 100), (255, 255, 255))
    ImageDraw.Draw(im).text((20, 35), "INVOICE TOTAL 420 USD", fill=(0, 0, 0))
    im.save(img_p)

    with patch.object(OcriaExtractor, "is_available", return_value=False), \
         patch.object(OcriaExtractor, "is_rapidocr_available", return_value=True):
        res = OcriaExtractor.extract_document(str(img_p))
    assert res["ocr_used"] is True
    assert res["extractor"] == "rapidocr_onnx"
    assert isinstance(res["full_text"], str)


def test_local_audio_transcriber_and_meme_trigger_matching(tmp_path):
    fake_wav = tmp_path / "speech.wav"
    fake_wav.write_bytes(b"RIFF")

    # Graceful fallback when faster_whisper not installed
    with patch.object(LocalAudioTranscriber, "is_available", return_value=False):
        res_off = LocalAudioTranscriber.transcribe(str(fake_wav))
    assert res_off["is_fallback"] is True
    assert res_off["fallback_reason"] == "faster_whisper_not_installed"

    # Mocked faster_whisper transcription wired into MotionEngine meme triggers
    class _FakeWhisper:
        def __init__(self, *a, **kw):
            pass

        def transcribe(self, *a, **kw):
            segs = [SimpleNamespace(start=0.5, end=2.1, text="200 iq galaxy trap move")]
            return iter(segs), SimpleNamespace(language="en")

    with patch.object(LocalAudioTranscriber, "is_available", return_value=True), \
         patch.dict(sys.modules, {"faster_whisper": SimpleNamespace(WhisperModel=_FakeWhisper)}):
        LocalAudioTranscriber._model_cache.clear()
        out = MotionEngine().transcribe_and_match_memes(str(fake_wav))
    assert out["is_fallback"] is False
    assert "galaxy trap" in out["full_text"]
    assert out["meme_triggers"][0]["archetype"] == "brain_melt"


def test_semantic_ranker_and_deduplication():
    ranked = SubgraphPruner.rank_entities(
        query="cloud GPU pricing",
        candidates=["quarterly marketing budget", "cloud GPU spot pricing", "office snack list"],
        top_k=2,
    )
    assert ranked[0]["text"] == "cloud GPU spot pricing"

    deduped = OnnxSemanticRanker.deduplicate_texts(
        ["Deploy local AI agents fast", "Deploy local AI agents fast!", "Render clean SVG vector diagrams"],
        threshold=0.80,
    )
    assert len(deduped) == 2
