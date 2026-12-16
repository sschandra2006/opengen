"""Phase 3 tests: Humanizer, Unslop, DesignWorlds, and DiagramEngine."""
from pathlib import Path
from fastapi.testclient import TestClient

from opengen.api.app import app
from opengen.creative.humanizer import HumanizerFilter
from opengen.creative.quality_gate import CreativeCriticGate
from opengen.engines.ui.design_worlds import get_design_world, wrap_device_frame
from opengen.engines.ui.engine import UIEngine
from opengen.engines.image.diagram_engine import DiagramEngine


def test_humanizer_and_unslop_critic():
    slop = "Moreover, let us delve into this game-changer — a true testament to — synergy — today."
    audit = HumanizerFilter.audit_prose(slop)
    assert audit["passed"] is False and audit["tells_count"] >= 3
    clean = HumanizerFilter.humanize_text(slop)
    assert "delve" not in clean.lower() and "—" not in clean

    doc_res = CreativeCriticGate.audit_document({"executive_summary": slop})
    assert not doc_res["passed"]

    ui_slop = '<div class="bg-gradient-to-r from-purple-600 to-pink-500">Revolutionize your workflow</div>'
    ui_res = CreativeCriticGate.audit_ui(ui_slop)
    assert not ui_res["passed"]


def test_design_worlds_and_diagram_engine(tmp_path):
    pal = get_design_world("swiss_editorial")
    assert pal["mode"] == "light"
    html = UIEngine.generate_bento_dashboard([{"title": "ARR", "value": "$4.2M"}], design_world="warm_paper")
    assert "#b45309" in html
    framed = wrap_device_frame(html, title="Demo", frame_type="browser")
    assert "Demo" in framed

    svg_file = tmp_path / "arch.svg"
    svg = DiagramEngine.render_svg(
        [{"label": "Router", "sub": "Local-First"}, {"label": "Compiler", "sub": "0 Tokens"}],
        design_world="nordic_slate", output_svg_path=str(svg_file),
    )
    assert "<svg" in svg and svg_file.exists()

    client = TestClient(app)
    resp = client.post("/api/v1/diagrams/generate", json={"nodes": [{"label": "A", "sub": "B"}]})
    assert resp.status_code == 200 and Path(resp.json()["svg_path"]).exists()
