"""Tests for Phase 12: UIEngine.generate_page with auto-heal, ExplainerBridges wiring, and headless Blender bridge."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from opengen.client import OpenGenClient
from opengen.engines.image.model3d_adapter import BlenderFreeMoCapBridge
from opengen.engines.ui.engine import UIEngine


def test_ui_generate_page_auto_heal_and_offline_fallback(tmp_path):
    # Force LLM output with inline style & missing <main> so _auto_heal_html kicks in cleanly
    bad_page = SimpleNamespace(
        title="Delve Into Cloud Metrics",
        html_body='<section><button style="color:red">Deploy</button></section>',
    )
    with patch("opengen.providers.manager.provider_manager.generate_structured", return_value=(bad_page, None)):
        res = UIEngine.generate_page(
            prompt="Cloud deployment status panel",
            design_world="nordic_minimal",
            output_html_path=str(tmp_path / "healed.html"),
        )
    assert res["is_fallback"] is False
    assert "<main" in res["code"]
    assert 'style="' not in res["code"]
    assert res["is_valid"] is True
    assert Path(tmp_path / "healed.html").exists()

    # Offline fallback returns valid Bento page with is_fallback telemetry
    client = OpenGenClient()
    with patch("opengen.providers.manager.provider_manager.generate_structured", side_effect=RuntimeError("offline")):
        ui_res = client.ui.generate_page("Analytics Ops", output_path=tmp_path / "offline.html")
    assert ui_res.is_valid is True
    assert ui_res.is_fallback is True
    assert Path(ui_res.file_path).exists()


def test_motion_explainer_manim_and_motion_canvas(tmp_path):
    client = OpenGenClient()
    manim_res = client.motion.generate_explainer(
        title="Gradient Descent",
        body="theta = theta - lr * grad",
        engine_target="manim",
        output_dir=tmp_path / "manim_out",
    )
    assert Path(manim_res["script_path"]).exists()
    assert Path(manim_res["script_path"]).suffix == ".py"

    mc_res = client.motion.generate_explainer(
        title="Event Loop",
        body="Task queue dispatch",
        engine_target="motion_canvas",
        output_dir=tmp_path / "mc_out",
    )
    assert Path(mc_res["script_path"]).exists()
    assert Path(mc_res["script_path"]).suffix == ".tsx"


def test_blender_turntable_script_generation_and_mocked_exec(tmp_path):
    out_mp4 = tmp_path / "turn.mp4"
    with patch.object(BlenderFreeMoCapBridge, "is_blender_available", return_value=False):
        res_off = BlenderFreeMoCapBridge.render_turntable("mesh.glb", str(out_mp4), samples=16)
    assert res_off["rendered"] is False
    assert Path(res_off["script_path"]).exists()

    def _fake_run(cmd, **kwargs):
        out_mp4.write_bytes(b"ftypmp42")
        return SimpleNamespace(returncode=0, stderr="")

    with patch.object(BlenderFreeMoCapBridge, "is_blender_available", return_value=True), \
         patch("opengen.engines.image.model3d_adapter.subprocess.run", side_effect=_fake_run):
        res_on = BlenderFreeMoCapBridge.render_turntable("mesh.glb", str(out_mp4), samples=16)
    assert res_on["rendered"] is True
    assert out_mp4.exists()
