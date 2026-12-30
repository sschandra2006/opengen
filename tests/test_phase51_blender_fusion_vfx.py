"""Phase 51 unit & live smoke tests: VFX studies, Fusion .comp/.fcpxml, & Blender 5.3 3-pass QA."""
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from opengen.engines.image.model3d_adapter import BlenderFreeMoCapBridge
from opengen.engines.image.shaders import ShadercnPostProcessor
from opengen.engines.image.vfx_studies import (
    VFX_STUDY_CATALOG,
    fbm_noise_2d,
    generate_dust_particles,
    golden_hour_nishita_bpy,
    projectile_arc,
)
from opengen.engines.motion.blender_scenes import run_blender_scene, scaffold_astra_workspace
from opengen.engines.motion.fusion_comp_builder import build_fusion_photo_comp, build_resolve_fcpxml


def test_vfx_studies_cover_all_13_buzzwords() -> None:
    expected = {
        "blockout", "procedural_noise", "golden_hour", "particle_dust", "detailed_building",
        "projectile_physics", "raymarched_fire", "voronoi_fracture", "procedural_grass",
        "photoscanned_assets", "skeletal_animation", "inverse_kinematics", "stylized_person",
    }
    assert expected.issubset(set(VFX_STUDY_CATALOG.keys()))
    pos = projectile_arc((0.0, 0.0, 1.0), (1.0, 0.0, 5.0), 0.5)
    assert pos[0] == pytest.approx(0.5)
    assert pos[2] == pytest.approx(1.0 + 2.5 - 0.5 * 9.81 * 0.25)
    assert fbm_noise_2d(32, 32).shape == (32, 32)
    assert len(generate_dust_particles(20)) == 20
    assert "NISHITA" in golden_hour_nishita_bpy()


def test_shadercn_runs_raymarched_fire_and_noise() -> None:
    fire = ShadercnPostProcessor.render_vfx_study("raymarched_fire", width=64, height=64, time_sec=0.4)
    assert fire["frame"].shape == (64, 64, 3)
    assert fire["backend"] in ("moderngl_glsl", "numpy_fallback")
    noise = ShadercnPostProcessor.render_vfx_study("procedural_noise", width=32, height=32, time_sec=0.2)
    assert noise["frame"].shape == (32, 32)


def test_fusion_comp_and_fcpxml_structure(tmp_path: Path) -> None:
    photos = []
    for i in range(4):
        p = tmp_path / f"p{i}.jpg"
        Image.fromarray(np.full((64, 64, 3), (40 + i * 40, 100, 180), dtype=np.uint8)).save(p)
        photos.append(p)
    comp = build_fusion_photo_comp(photos, tmp_path / "trip01.comp", duration_sec=4.0, fps=30)
    txt = Path(comp["comp_path"]).read_text(encoding="utf-8")
    assert comp["lane_count"] == 4
    assert txt.count("{") == txt.count("}")
    assert "Merge3D_Main" in txt and "Camera3D_Main" in txt and "Renderer3D_Main" in txt

    xml_res = build_resolve_fcpxml(
        [{"path": str(tmp_path / "trip01.mp4"), "duration_sec": 4.0, "name": "Trip01"}],
        tmp_path / "reel.fcpxml",
        music_path=tmp_path / "music.mp3",
    )
    root = ET.parse(xml_res["fcpxml_path"]).getroot()
    assert root.tag == "fcpxml"
    assert xml_res["music_attached"] is True


def test_astra_workspace_and_live_blender_three_pass(tmp_path: Path) -> None:
    ws = scaffold_astra_workspace(tmp_path, "smoke_reel", "Test 3-pass upright photo field", duration_sec=4.0)
    assert Path(ws["brief_path"]).exists() and Path(ws["qa_path"]).exists()

    if not BlenderFreeMoCapBridge.is_blender_available():
        pytest.skip("blender not installed")

    photos = []
    for i, col in enumerate(((220, 140, 60), (60, 180, 220), (220, 80, 150))):
        p = tmp_path / f"card_{i}.jpg"
        Image.fromarray(np.full((128, 128, 3), col, dtype=np.uint8)).save(p)
        photos.append({"path": str(p), "aspect": 1.0, "width": 1.1, "location": [(i - 1) * 0.9, i * 0.8, 1.0]})

    res = run_blender_scene(
        {
            "mode": "three_pass",
            "width": 270,
            "height": 480,
            "photos": photos,
            "route_points_xyz": [[-1.5, -0.5, 0.1], [0.0, 0.5, 0.1], [1.5, 1.5, 0.1]],
            "dust": generate_dust_particles(8),
        },
        tmp_path / "blender_out",
        timeout_sec=120,
    )
    assert res["rendered"] is True, res
    for key in ("final_png", "clay_png", "wireframe_png", "qa_sheet_jpg"):
        p = Path(res[key])
        assert p.exists() and p.stat().st_size > 1000
