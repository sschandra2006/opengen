"""Phase 36 tests: Auto-wired SDK harness telemetry, REST web-grounding parity, and Web UI CSAT controls."""
from pathlib import Path
from fastapi.testclient import TestClient

from opengen import OpenGenClient
from opengen.api.app import app as api_app


def test_sdk_client_attaches_harness_telemetry_on_completed_jobs(tmp_path):
    client = OpenGenClient()
    doc_res = client.documents.create(
        title="Edge Runtime Audit",
        sections=[
            {"heading": "Architecture", "content": "Clean local-first modular design."},
            {"heading": "Validation", "content": "Offline deterministic exports pass."},
        ],
        output_docx_path=tmp_path / "doc.docx",
        output_pdf_path=tmp_path / "doc.pdf",
    )
    job = client.jobs.get(doc_res.job_id)
    assert job is not None
    assert "harness" in job.telemetry
    assert job.telemetry["harness"]["composite_score"] > 0

    pres_res = client.presentations.create(topic="Local Routing", slide_count=3, output_pptx_path=tmp_path / "deck.pptx")
    pres_job = client.jobs.get(pres_res.job_id)
    assert "harness" in pres_job.telemetry


def test_api_image_grounding_field_and_web_ui_controls():
    api = TestClient(api_app)
    resp = api.post(
        "/api/v1/images/generate",
        json={"prompt": "Test abstract card", "provider": "public", "enable_web_grounding": False},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "is_fallback" in body
    assert "fallback_reason" in body

    root = Path(__file__).resolve().parent.parent
    index_html = (root / "app" / "web" / "static" / "index.html").read_text(encoding="utf-8")
    app_js = (root / "app" / "web" / "static" / "app.js").read_text(encoding="utf-8")
    assert "img-provider" in index_html and "img-grounding" in index_html
    assert "/api/v1/images/generate" in app_js and "submitJobCsat" in app_js
