"""Phase 35 tests: Chunked slide planning, typed UI schema compilation, and semantic template mapping."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from opengen.domain.document import ExtractedField, ExtractedInformation, PlaceholderProfile, TemplateProfile
from opengen.domain.presentation import PresentationDeckSpec, SlideSpec
from opengen.engines.document.mapping.mapper import IntelligentMapper
from opengen.engines.presentation.planner import PresentationPlanner
from opengen.engines.ui.engine import UIEngine


def test_chunked_presentation_planner_splits_large_decks():
    mock_prov = MagicMock()
    outline = SimpleNamespace(
        topic="Edge AI",
        slides=[SimpleNamespace(slide_number=i, title=f"Slide {i}", layout_type="three_column") for i in range(1, 8)],
    )
    chunk1 = SimpleNamespace(slides=[SlideSpec(slide_number=i, title=f"Slide {i}") for i in range(1, 4)])
    chunk2 = SimpleNamespace(slides=[SlideSpec(slide_number=i, title=f"Slide {i}") for i in range(4, 7)])
    chunk3 = SimpleNamespace(slides=[SlideSpec(slide_number=7, title="Slide 7")])
    mock_prov.generate_structured.side_effect = [(outline, None), (chunk1, None), (chunk2, None), (chunk3, None)]

    planner = PresentationPlanner(provider_mgr=mock_prov)
    deck = planner.plan_deck(topic="Edge AI", slide_count=7)
    assert isinstance(deck, PresentationDeckSpec)
    assert len(deck.slides) == 7
    assert mock_prov.generate_structured.call_count == 4


def test_ui_generate_page_typed_blueprint_compiles_clean_tailwind():
    typed_page = SimpleNamespace(
        title="Ops Control",
        archetype="dashboard",
        headline="Live telemetry metrics",
        sections=[SimpleNamespace(title="Latency", value="12ms", description="Edge route", badge="-40%")],
    )
    with patch("opengen.providers.manager.provider_manager.generate_structured", return_value=(typed_page, None)):
        res = UIEngine.generate_page("Ops Control dashboard")
    assert res["is_valid"] is True
    assert res["critic_score"] == 100
    assert "Ops Control" in res["code"]
    assert "12ms" in res["code"]


def test_intelligent_mapper_resolves_unmatched_fields_via_semantic_llm_and_onnx():
    tpl = TemplateProfile(placeholders=[
        PlaceholderProfile(raw_key="{{tax_identification_code}}", field_name="tax_identification_code"),
        PlaceholderProfile(raw_key="{{applicant_email_contact}}", field_name="applicant_email_contact"),
    ])
    ref = ExtractedInformation(
        document_id="doc1",
        file_hash="hash1",
        filename="kyc.pdf",
        raw_text="Applicant Tax Identification Code: TX-99402\nContact Email: founder@acme.dev",
        fields=[
            ExtractedField(field="tax_id", value="TX-99402", source="kyc.pdf", page=1, confidence=0.95),
            ExtractedField(field="applicant_email", value="founder@acme.dev", source="kyc.pdf", page=1, confidence=0.95),
        ],
    )
    mock_prov = MagicMock()
    mock_prov.generate_structured.return_value = (
        SimpleNamespace(matches={"tax_identification_code": "tax_id"}),
        None,
    )
    with patch("opengen.hardware.capabilities.CapabilityMatrix.snapshot", return_value={"ollama_online": True}):
        mapper = IntelligentMapper(provider_mgr=mock_prov)
        report = mapper.map_document(tpl, [ref])
    assert report.mappings["tax_identification_code"].mapped_value == "TX-99402"
    assert report.mappings["applicant_email_contact"].mapped_value == "founder@acme.dev"
