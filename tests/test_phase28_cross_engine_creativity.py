"""Phase 28 tests: Cross-engine creativity (SentenceRhythm, Document SVG, Excel KPI/Charts, 3D primitives, 5 UI archetypes, Human Audio)."""
from pathlib import Path

import pytest

from opengen.creative.humanizer import HumanizerFilter, SentenceRhythmChecker
from opengen.creative.onetake_cutter import OneTakeCutter
from opengen.engines.audio.f5_tts_adapter import F5TTSAdapter
from opengen.engines.audio.transcriber import LocalAudioTranscriber
from opengen.engines.document.creator import DocumentCreator
from opengen.engines.image.model3d_adapter import Forma3DAdapter
from opengen.engines.motion.sound_designer import SoundDesigner
from opengen.engines.spreadsheet.engine import SpreadsheetEngine
from opengen.engines.ui.engine import UIEngine


def test_sentence_rhythm_checker_catches_robotic_monotony():
    robotic = (
        "The model runs on CPU fast. "
        "Each card shows clear clean metrics. "
        "This layout avoids extra bloated code. "
        "Users export crisp native office decks."
    )
    audit = SentenceRhythmChecker.audit_rhythm(robotic)
    assert audit["is_monotonic"] is True
    assert not HumanizerFilter.audit_prose(robotic)["passed"]

    human = "Stop shipping blobs. When you inspect generated decks at runtime, clear hierarchy beats ornamental chrome every single time. Try it."
    assert SentenceRhythmChecker.audit_rhythm(human)["is_monotonic"] is False


def test_document_creator_auto_embeds_diagram_and_spreadsheet_kpis(tmp_path):
    doc_res = DocumentCreator.create_document(
        title="System Data Pipeline",
        sections=[
            {"heading": "Ingest", "content": "Load PDFs locally."},
            {"heading": "Graphify", "content": "Extract compact entity nodes."},
            {"heading": "Export", "content": "Compile DOCX and PDF."},
        ],
        output_docx_path=str(tmp_path / "doc.docx"),
        output_pdf_path=str(tmp_path / "doc.pdf"),
    )
    assert Path(doc_res["docx_path"]).exists()
    assert Path(doc_res["diagram_svg"]).exists()
    assert "<svg" in Path(doc_res["diagram_svg"]).read_text(encoding="utf-8")

    openpyxl = pytest.importorskip("openpyxl")
    xlsx_path = tmp_path / "metrics.xlsx"
    res = SpreadsheetEngine.create_workbook(
        title="Q4 Growth",
        sheets=[{"name": "Revenue", "headers": ["Quarter", "MRR", "Users"], "rows": [["Q1", 12000, 120], ["Q2", 18500, 210], ["Q3", 24000, 315]]}],
        output_path=str(xlsx_path),
    )
    assert Path(res["file_path"]).exists()
    wb = openpyxl.load_workbook(res["file_path"])
    ws = wb["Revenue"]
    vals = [ws.cell(row=r, column=1).value for r in range(1, ws.max_row + 1)]
    assert "KPI Total" in vals and "KPI Average" in vals
    assert str(ws.cell(row=5, column=2).value).startswith("=SUM(")
    assert len(ws._charts) >= 1
    assert len(ws.conditional_formatting) >= 1


def test_forma_3d_multi_primitive_and_ui_5_archetypes(tmp_path):
    r_tower = Forma3DAdapter.build_model("tall cylinder tower", str(tmp_path / "tower.obj"), export_format="obj")
    assert Path(r_tower["file_path"]).exists()
    assert r_tower["vertex_count"] >= 16

    for key, prompt in (
        ("pricing", "SaaS pricing tiers page"),
        ("form", "Secure user login form page"),
        ("article", "Technical engineering editorial blog article"),
        ("landing", "Product launch landing hero page"),
        ("dashboard", "Revenue analytics dashboard KPI"),
    ):
        res = UIEngine.generate_page(prompt=prompt)
        assert res["is_valid"] is True, f"Failed CriticGate for {key}: {res['critic_violations']}"
    # Verify distinct structural markers across archetypes
    assert "<form" in UIEngine._render_archetype_fallback("login form", "Login", "obsidian_fintech", "html")
    assert "<article" in UIEngine._render_archetype_fallback("blog article", "Essay", "obsidian_fintech", "html")
    assert "Get Started" in UIEngine._render_archetype_fallback("landing hero", "Launch", "obsidian_fintech", "html")


def test_human_audio_creativity_suite(tmp_path):
    wav = F5TTSAdapter.synthesize("Build crisp native files fast.", str(tmp_path / "clone.wav"))
    assert Path(wav["file_path"]).exists()

    retake = F5TTSAdapter.plan_phrase_retake(
        segments=[{"start": 0.0, "end": 1.4, "text": "Our revenue doubled this quarter"}],
        target_phrase="revenue doubled",
        replacement_text="revenue tripled this quarter",
    )
    assert retake["matched"] is True and retake["segment_index"] == 0

    words = LocalAudioTranscriber.align_words_syllable([{"start": 0.0, "end": 1.5, "text": "Go orchestration"}])
    assert len(words) == 2
    assert words[1]["end"] - words[1]["start"] > words[0]["end"] - words[0]["start"]

    padded = OneTakeCutter.pad_speech_ranges([(0.5, 1.5), (2.0, 3.0)], breath_pad_sec=0.14)
    assert padded[0][0] < 0.5 and padded[0][1] > 1.5 and padded[0][1] <= padded[1][0]

    sd = SoundDesigner(sfx_library_dir=str(tmp_path / "sfx"))
    room_wav = sd.synthesize_room_tone(1.0, str(tmp_path / "room.wav"))
    assert Path(room_wav).exists() and Path(room_wav).stat().st_size > 100
    cues = sd.build_beat_aligned_cues([1.12, 2.48], bpm=120.0)
    assert cues[0]["timestamp_sec"] == 1.0 and cues[1]["timestamp_sec"] == 2.5
