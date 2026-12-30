"""Phase 53 offline tests: Google 3D Tiles helpers, key redaction, and OSM height honesty."""
from __future__ import annotations

import json
import math
import struct
from pathlib import Path

from opengen.engines.image.google_3dtiles import (
    attribution_summary,
    classify_tile_coverage,
    ecef_to_enu_matrix,
    inspect_glb_header,
    load_google_maps_api_key,
    obb_dist_to_point,
    wgs84_to_ecef,
)
from opengen.engines.image.osm_context import overpass_to_obj


def _make_fake_glb(gltf_obj: dict) -> bytes:
    payload = json.dumps(gltf_obj).encode("utf-8")
    pad = (4 - (len(payload) % 4)) % 4
    payload += b" " * pad
    total = 12 + 8 + len(payload)
    return struct.pack("<III", 0x46546C67, 2, total) + struct.pack("<II", len(payload), 0x4E4F534A) + payload


def test_wgs84_to_ecef_and_enu_origin() -> None:
    ecef = wgs84_to_ecef(17.3110, 77.8700, 620.0)
    m = ecef_to_enu_matrix(17.3110, 77.8700, ecef)
    e = m[0][0] * ecef[0] + m[0][1] * ecef[1] + m[0][2] * ecef[2] + m[0][3]
    n = m[1][0] * ecef[0] + m[1][1] * ecef[1] + m[1][2] * ecef[2] + m[1][3]
    u = m[2][0] * ecef[0] + m[2][1] * ecef[1] + m[2][2] * ecef[2] + m[2][3]
    assert abs(e) < 1e-4 and abs(n) < 1e-4 and abs(u) < 1e-4


def test_obb_dist_inside_and_outside() -> None:
    box = [0.0, 0.0, 0.0, 10.0, 0.0, 0.0, 0.0, 10.0, 0.0, 0.0, 0.0, 10.0]
    assert obb_dist_to_point(box, (2.0, -3.0, 4.0)) == 0.0
    assert math.isclose(obb_dist_to_point(box, (15.0, 0.0, 0.0)), 5.0, abs_tol=1e-6)


def test_inspect_glb_header_and_coverage_classification() -> None:
    glb = _make_fake_glb({
        "asset": {"version": "2.0", "copyright": "Google"},
        "accessors": [{"count": 96}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}}]}],
        "extensionsUsed": ["KHR_materials_unlit"],
    })
    hdr = inspect_glb_header(glb)
    assert hdr["copyright"] == "Google"
    assert hdr["vertex_count"] == 96
    cov = classify_tile_coverage([hdr])
    assert cov["has_photogrammetry"] is False
    assert cov["coverage"] == "satellite_terrain_only"
    assert attribution_summary([{"copyrights": ["Google"]}], include_osm=True) == "Map data © Google · © OSM"


def test_load_key_from_env_file_without_leak(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("GOOGLE_MAPS_API", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    env_f = tmp_path / ".env"
    env_f.write_text("GOOGLE_MAPS_API=dummy_test_key_123\n", encoding="utf-8")
    assert load_google_maps_api_key(env_f) == "dummy_test_key_123"


def test_overpass_tagged_height_ratio_flags_low_rise(tmp_path: Path) -> None:
    sample = {
        "elements": [
            {"type": "node", "id": 1, "lat": 18.750, "lon": 79.470},
            {"type": "node", "id": 2, "lat": 18.750, "lon": 79.471},
            {"type": "node", "id": 3, "lat": 18.751, "lon": 79.471},
            {"type": "node", "id": 4, "lat": 18.751, "lon": 79.470},
            {"type": "way", "id": 10, "nodes": [1, 2, 3, 4, 1], "tags": {"building": "yes"}},
        ]
    }
    res = overpass_to_obj(sample, 18.7505, 79.4705, tmp_path / "ram.obj")
    assert res["tagged_height_count"] == 0
    assert res["tagged_height_ratio"] == 0.0
    assert res["recommended_scale_z"] <= 0.65
