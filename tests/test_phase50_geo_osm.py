"""Phase 50 unit tests: AWS Terrarium DEM terrain builder & keyless OSM 3D buildings."""
from pathlib import Path

import numpy as np

from opengen.engines.image.geo_terrain import (
    decode_terrarium_rgb,
    elevation_to_obj,
    latlon_to_tile,
    tile_to_latlon,
)
from opengen.engines.image.osm_context import overpass_roads_to_obj, overpass_to_obj


def test_terrarium_rgb_decode_roundtrip_math() -> None:
    # Elevation 500.0 m -> raw = 33268 -> R=129, G=244, B=0
    rgb = np.array([[[129, 244, 0], [128, 0, 0]]], dtype=np.uint8)
    elev = decode_terrarium_rgb(rgb)
    assert abs(float(elev[0, 0]) - 500.0) < 0.01
    assert abs(float(elev[0, 1]) - 0.0) < 0.01


def test_slippy_tile_roundtrip() -> None:
    tx, ty = latlon_to_tile(17.4, 78.4, 8)
    lat, lon = tile_to_latlon(tx + 0.5, ty + 0.5, 8)
    assert abs(lat - 17.4) < 1.5
    assert abs(lon - 78.4) < 1.5


def test_elevation_to_obj_writes_uv_mesh(tmp_path: Path) -> None:
    elev = np.linspace(100.0, 600.0, 25, dtype=np.float32).reshape(5, 5)
    res = elevation_to_obj(elev, tmp_path / "dem.obj", world_size_x=8.0, world_size_y=6.0, texture_name="base.png")
    txt = Path(res["obj_path"]).read_text(encoding="utf-8")
    assert res["vertex_count"] == 25
    assert res["face_count"] == 16
    assert "vt " in txt and "f 1/1 " in txt


def test_overpass_to_obj_extrudes_valid_buildings(tmp_path: Path) -> None:
    sample = {
        "elements": [
            {"type": "node", "id": 1, "lat": 17.4000, "lon": 78.4000},
            {"type": "node", "id": 2, "lat": 17.4000, "lon": 78.4005},
            {"type": "node", "id": 3, "lat": 17.4005, "lon": 78.4005},
            {"type": "node", "id": 4, "lat": 17.4005, "lon": 78.4000},
            {
                "type": "way",
                "id": 100,
                "nodes": [1, 2, 3, 4, 1],
                "tags": {"building": "yes", "building:levels": "5"},
            },
        ]
    }
    res = overpass_to_obj(sample, 17.40025, 78.40025, tmp_path / "bldgs.obj", scale=0.01)
    assert res["building_count"] == 1
    assert res["vertex_count"] == 8
    assert res["face_count"] == 5  # 4 walls + 1 roof
    assert abs(res["max_height_m"] - 17.0) < 0.1
    assert Path(res["obj_path"]).exists()


def test_overpass_roads_to_obj_creates_flat_ribbons(tmp_path: Path) -> None:
    sample = {
        "elements": [
            {"type": "node", "id": 1, "lat": 18.750, "lon": 79.470},
            {"type": "node", "id": 2, "lat": 18.752, "lon": 79.472},
            {"type": "way", "id": 200, "nodes": [1, 2], "tags": {"highway": "primary"}},
        ]
    }
    res = overpass_roads_to_obj(sample, 18.751, 79.471, tmp_path / "roads.obj", scale=0.01)
    assert res["road_count"] == 1
    assert res["face_count"] == 1
    assert Path(res["obj_path"]).exists()
