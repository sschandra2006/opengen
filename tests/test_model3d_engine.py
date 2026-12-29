"""Tests for OpenGen Model3DEngine, Hard-Surface Kernel, and Orizine ATM 3D Twin."""
import struct
from pathlib import Path

from opengen.client import OpenGenClient
from opengen.engines.model3d import (
    Model3DEngine,
    OrizineAtmBlueprint,
    Viewer3DBuilder,
)
from opengen.engines.model3d.geometry import (
    build_beveled_box,
    compute_hard_surface_normals,
    validate_assembly_hardness,
)
from opengen.hardware.capabilities import CapabilityMatrix


def test_beveled_box_and_hard_normals_split():
    verts, tris = build_beveled_box(0.4, 0.3, 0.2, bevel=0.002)
    out_v, out_n, out_uv, out_t = compute_hard_surface_normals(verts, tris, sharp_angle_deg=35.0)
    assert len(out_v) == len(out_n) == len(out_uv)
    assert len(out_t) == len(tris)
    assert len(out_t) > 12  # includes chamfer edge & corner triangles


def test_orizine_atm_blueprint_hardness_and_clearances():
    asm = OrizineAtmBlueprint.build(input_tier="custom_elevator")
    report = validate_assembly_hardness(asm)
    assert report["passed"] is True, f"Clearance/Hardness failed: {report}"
    assert report["mesh_parts_count"] >= 30
    node_ids = {n.node_id for n in asm.nodes}
    assert {"Output_Drive_Belt", "Input_Guide_Rail_L", "Printer_MA4000x_Body_OPC_Drum", "Backplane_DIN_Rail_1"} <= node_ids
    nema17 = next(n for n in asm.nodes if n.node_id == "Output_NEMA17_Motor")
    assert nema17.anatomy_group == "exit_diverter"
    assert nema17.callout_label


def test_model3d_engine_build_orizine_atm_and_client(tmp_path):
    res = Model3DEngine.build_orizine_atm(output_dir=tmp_path, input_tier="custom_elevator", export_viewer=True)
    assert res["status"] == "completed"
    assert res["hardness_validation"]["passed"] is True

    glb_p = Path(res["glb_path"])
    assert glb_p.exists()
    raw = glb_p.read_bytes()
    magic, version, total_len = struct.unpack("<III", raw[:12])
    assert magic == 0x46546C67 and version == 2 and total_len == len(raw)

    for key in ("obj_path", "mtl_path", "stl_path", "sculta_recipe_path", "freecad_macro_path", "diagram_svg_path", "manifest_path", "viewer_html_path"):
        assert Path(res[key]).exists(), f"Missing output for {key}"

    svg_txt = Path(res["diagram_svg_path"]).read_text(encoding="utf-8")
    assert "ZONE E" in svg_txt and "ESP32-S3" in svg_txt

    html = Path(res["viewer_html_path"]).read_text(encoding="utf-8")
    assert "GLTFLoader" in html and "anime.min.js" in html and "OrizinePrintATM_MA4000x" in html
    assert "CSS2DRenderer" in html and "EdgesGeometry" in html and "airflowGroup" in html

    client = OpenGenClient()
    quick = client.model3d.build_quick_glb("Test Flange", output_path=tmp_path / "flange.glb")
    assert Path(quick["file_path"]).exists()
    assert quick["triangle_count"] >= 12


def test_capability_matrix_includes_new_3d_tools():
    CapabilityMatrix.clear_cache()
    snap = CapabilityMatrix.snapshot()
    for tool_name in ("sculta", "hullyeah", "bonedry", "jolteon", "freecadcmd"):
        assert tool_name in snap["binaries"]
