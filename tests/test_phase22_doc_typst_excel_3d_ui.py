"""Tests for Phase 22: XML/Typst escaping, multi-sheet CSV preservation, hex shorthand safety, OBJ 3D fallback, and pattern-aware UI."""
from pathlib import Path
from unittest.mock import patch
from pptx.dml.color import RGBColor

from opengen.engines.document.creator import DocumentCreator
from opengen.engines.document.typst_compiler import TypstCompiler
from opengen.engines.image.model3d_adapter import Forma3DAdapter
from opengen.engines.presentation.builder import _hex_to_rgb
from opengen.engines.spreadsheet.engine import SpreadsheetEngine
from opengen.engines.ui.engine import UIEngine


def test_reportlab_and_typst_escape_special_characters(tmp_path):
    pdf_out = tmp_path / "ampersand_report.pdf"
    docx_out = tmp_path / "ampersand_report.docx"
    DocumentCreator.create_document(
        title="R&D Q1 < 10ms & Cloud [Growth]",
        executive_summary="Revenue > $5M & latency < 10ms across Asia & Europe.",
        sections=[{"heading": "A & B <Analysis>", "content": "- Latency < 5ms\n- Cost & SLA"}],
        tables=[{"title": "Q1 & Q2", "headers": ["Metric & Note", "Value < Target"], "rows": [["P&L", "< 2%"]]}],
        output_docx_path=str(docx_out),
        output_pdf_path=str(pdf_out),
    )
    assert pdf_out.exists() and pdf_out.stat().st_size > 1000

    typ = TypstCompiler.build_typst_source({"title": "Q1 [Test] #1", "subtitle": "A & B"})
    assert "\\[Test\\]" in typ and "\\#1" in typ


def test_spreadsheet_multi_sheet_csv_fallback_preserves_all_sheets(tmp_path):
    sheets = [
        {"name": "Revenue", "headers": ["Month", "USD"], "rows": [["Jan", 100]]},
        {"name": "Costs", "headers": ["Item", "USD"], "rows": [["GPU", 40]]},
    ]
    with patch.object(SpreadsheetEngine, "has_openpyxl", return_value=False):
        res = SpreadsheetEngine.create_workbook("Multi", sheets, output_path=str(tmp_path / "multi.xlsx"))
    assert res["format"] == "csv"
    assert res["sheet_count"] == 2
    assert len(res["csv_paths"]) == 2
    assert all(Path(p).exists() for p in res["csv_paths"])


def test_hex_rgb_3d_obj_and_pattern_aware_ui(tmp_path):
    assert _hex_to_rgb("#fff") == RGBColor(255, 255, 255)
    assert _hex_to_rgb("bad_hex") == RGBColor(15, 23, 42)

    with patch.object(Forma3DAdapter, "is_available", return_value=False):
        res_obj = Forma3DAdapter.build_model("cube(2.0)", str(tmp_path / "mesh.obj"), export_format="obj")
    assert Path(res_obj["file_path"]).suffix == ".obj"
    assert "v -1.0 -1.0" in Path(res_obj["file_path"]).read_text(encoding="utf-8")

    with patch("opengen.providers.manager.provider_manager.generate_structured", side_effect=RuntimeError("offline")):
        pricing_ui = UIEngine.generate_page("SaaS pricing tiers comparison table")
    assert "Starter" in pricing_ui["code"] and "Enterprise" in pricing_ui["code"]
