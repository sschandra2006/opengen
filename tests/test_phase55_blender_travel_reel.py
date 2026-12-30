"""Phase 55 offline tests: parameterized Blender travel reel compiler, QA grid & axis fixes."""
from __future__ import annotations

import json
import py_compile
from pathlib import Path

from PIL import Image

from opengen.engines.motion.blender_scenes import build_qa_grid_sheet, build_three_pass_photo_scene_bpy
from opengen.engines.motion.blender_travel_reel import (
    TravelReelSpec,
    TravelStopSpec,
    compile_travel_reel_bpy,
    format_attribution,
)


def test_compile_travel_reel_bpy_is_valid_and_generic(tmp_path: Path) -> None:
    bundle = tmp_path / "bundle.json"
    bundle.write_text(json.dumps({
        "south_india_bbox": [11.5, 77.2, 19.2, 81.2],
        "south_india_world": [10.0, 19.9],
        "routes": {},
        "photos": {},
    }), encoding="utf-8")
    spec = TravelReelSpec(
        bundle_json=str(bundle),
        output_dir=str(tmp_path / "out"),
        stops=[
            TravelStopSpec("s1", "Stop One", vehicle="car", track_style="asphalt_road"),
            TravelStopSpec("s2", "Stop Two", vehicle="train", track_style="railway_track"),
        ],
        signature_text="creator",
        include_google_credit=True,
        include_osm_credit=True,
        frame_range=(100, 150),
    )
    res = compile_travel_reel_bpy(spec, tmp_path / "travel.bpy.py")
    py_compile.compile(res["script_path"], doraise=True)
    src = Path(res["script_path"]).read_text(encoding="utf-8")
    assert 'surface_render_method = "BLENDED"' in src
    assert 'forward_axis="Y", up_axis="Z"' in src
    assert "OPENGEN_FRAME_RANGE" in src
    assert "sschandra" not in src.lower()
    assert res["attribution_text"] == "Map data © Google · © OSM"
    assert format_attribution(False, True) == "© OSM"


def test_three_pass_script_sets_obj_import_axes(tmp_path: Path) -> None:
    cfg = tmp_path / "cfg.json"
    cfg.write_text(json.dumps({"output_dir": str(tmp_path), "frame_range": [10, 20]}), encoding="utf-8")
    py_path = build_three_pass_photo_scene_bpy(cfg, tmp_path / "scene.bpy.py")
    src = Path(py_path).read_text(encoding="utf-8")
    assert src.count('forward_axis="Y", up_axis="Z"') == 2
    assert "frame_range" in src


def test_build_qa_grid_sheet(tmp_path: Path) -> None:
    paths = []
    for i in range(4):
        p = tmp_path / f"f_{i:02d}.png"
        Image.new("RGB", (64, 96), (i * 40, 80, 140)).save(p)
        paths.append(p)
    out = build_qa_grid_sheet(paths, tmp_path / "grid.jpg", cols=2, cell_width=120, cell_height=180)
    with Image.open(out) as im:
        assert im.size == (240, 360)
