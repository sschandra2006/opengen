"""Phase 4 tests: Ocria nano-1 fallback, Forma 3D pipe-DSL, Blender/FreeMoCap & Explainer bridges."""
from pathlib import Path
from opengen.engines.document.reference.ocria_extractor import OcriaExtractor
from opengen.engines.image.model3d_adapter import Forma3DAdapter, BlenderFreeMoCapBridge
from opengen.engines.motion.explainer_bridges import ExplainerBridges


def test_ocria_extractor_fallback_on_sample_pdf():
    sample = Path("tests/fixtures/digital_reference.pdf")
    if sample.exists():
        res = OcriaExtractor.extract_document(str(sample))
        assert "full_text" in res and res["total_pages"] >= 1


def test_forma_pipe_fallback_and_blender_plan(tmp_path):
    res = Forma3DAdapter.build_model("box 10 10 10 | bevel 1.0 | shell 0.5", str(tmp_path / "cube.glb"))
    assert Path(res["file_path"]).exists()
    assert res["backend"] in {"forma_rust", "svg_wireframe"}

    plan = BlenderFreeMoCapBridge.build_turntable_plan("cube.glb", freemocap_bvh_or_fbx="walk.bvh")
    assert plan["mocap_rig"] == "walk.bvh" and plan["engine"] in {"CYCLES", "BLENDER_EEVEE"}


def test_explainer_bridges_compile_manim_and_motion_canvas(tmp_path):
    py_file = ExplainerBridges.compile_manim_scene("Attention Math", "Q * K^T / sqrt(d)", str(tmp_path / "scene.py"))
    ts_file = ExplainerBridges.compile_motion_canvas_scene("Latency -75%", output_ts_path=str(tmp_path / "scene.tsx"))
    assert "class OpenGenExplainer(Scene):" in Path(py_file).read_text(encoding="utf-8")
    assert "makeScene2D" in Path(ts_file).read_text(encoding="utf-8")
