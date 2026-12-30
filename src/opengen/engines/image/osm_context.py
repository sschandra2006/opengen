"""
Phase 50: Keyless OpenStreetMap 3D Building Context Fetcher (`osm_context.py`).

OpenGen's native, zero-API-key answer to Concept Studio OSM (Reel #5):
queries Overpass API for building footprints & heights inside a bounded radius
(<= 1.2 km for RTX 3050 4 GB VRAM safety) and extrudes clean `.obj` massing meshes.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


OVERPASS_URL = "https://overpass-api.de/api/interpreter"
MAX_RADIUS_KM = 1.2


def _parse_height_m(tags: Dict[str, Any], default_m: float = 9.0) -> float:
    raw_h = str(tags.get("height") or "").strip().lower().replace("m", "").strip()
    if raw_h:
        try:
            return max(3.0, min(320.0, float(raw_h)))
        except ValueError:
            pass
    raw_lvl = str(tags.get("building:levels") or "").strip()
    if raw_lvl:
        try:
            return max(3.0, min(320.0, float(raw_lvl) * 3.4))
        except ValueError:
            pass
    return default_m


def _latlon_to_local_m(lat: float, lon: float, center_lat: float, center_lon: float) -> Tuple[float, float]:
    cos_lat = math.cos(math.radians(center_lat))
    x = (lon - center_lon) * 111320.0 * cos_lat
    y = (lat - center_lat) * 110540.0
    return x, y


def fetch_overpass_buildings(
    center_lat: float,
    center_lon: float,
    radius_km: float = 0.6,
    cache_path: Optional[str | Path] = None,
    timeout: float = 25.0,
) -> Dict[str, Any]:
    """Queries Overpass API for building ways inside a clamped radius (<= 1.2 km)."""
    clamped_km = max(0.1, min(MAX_RADIUS_KM, float(radius_km)))
    radius_m = int(clamped_km * 1000)
    if cache_path and Path(cache_path).exists():
        return json.loads(Path(cache_path).read_text(encoding="utf-8"))

    query = (
        f'[out:json][timeout:20];'
        f'way["building"](around:{radius_m},{center_lat:.5f},{center_lon:.5f});'
        f'out body;>;out skel qt;'
    )
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(OVERPASS_URL, data=data, headers={"User-Agent": "OpenGen/1.1 (OSM 3D Context)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if cache_path:
        cp = Path(cache_path).resolve()
        cp.parent.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps(payload), encoding="utf-8")
    return payload


def overpass_to_obj(
    overpass_json: Dict[str, Any],
    center_lat: float,
    center_lon: float,
    output_obj: str | Path,
    scale: float = 0.01,
    max_buildings: int = 350,
) -> Dict[str, Any]:
    """Extrudes Overpass building polygon JSON into a clean Wavefront `.obj` massing mesh."""
    nodes: Dict[int, Tuple[float, float]] = {}
    ways: List[Dict[str, Any]] = []
    for el in overpass_json.get("elements", []):
        if el.get("type") == "node":
            nodes[int(el["id"])] = (float(el["lat"]), float(el["lon"]))
        elif el.get("type") == "way" and el.get("tags", {}).get("building"):
            ways.append(el)

    verts: List[str] = []
    faces: List[str] = []
    heights: List[float] = []
    tagged_heights = 0
    built = 0

    for way in ways:
        if built >= max_buildings:
            break
        nids = way.get("nodes", [])
        if len(nids) < 4:
            continue
        ring = [nodes[int(i)] for i in nids if int(i) in nodes]
        if len(ring) >= 2 and ring[0] == ring[-1]:
            ring = ring[:-1]
        if len(ring) < 3:
            continue

        tags = way.get("tags", {})
        if tags.get("height") or tags.get("building:levels"):
            tagged_heights += 1
        h_m = _parse_height_m(tags)
        h_s = h_m * scale
        base = len(verts) + 1
        pts_xy = [_latlon_to_local_m(lat, lon, center_lat, center_lon) for lat, lon in ring]
        for x_m, y_m in pts_xy:
            verts.append(f"v {x_m * scale:.4f} {y_m * scale:.4f} 0.0000")
        for x_m, y_m in pts_xy:
            verts.append(f"v {x_m * scale:.4f} {y_m * scale:.4f} {h_s:.4f}")

        n = len(pts_xy)
        for i in range(n):
            j = (i + 1) % n
            faces.append(f"f {base + i} {base + j} {base + n + j} {base + n + i}")
        roof = " ".join(str(base + n + i) for i in range(n))
        faces.append(f"f {roof}")
        heights.append(round(h_m, 1))
        built += 1

    out = Path(output_obj).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    header = f"# OpenGen OSM 3D Buildings ({built} footprints, scale={scale})\n"
    out.write_text(header + "\n".join(verts) + "\n" + "\n".join(faces) + "\n", encoding="utf-8")
    ratio = round(tagged_heights / max(1, built), 4)
    return {
        "obj_path": str(out),
        "building_count": built,
        "tagged_height_count": tagged_heights,
        "tagged_height_ratio": ratio,
        "recommended_scale_z": 1.0 if ratio >= 0.10 else 0.62,
        "vertex_count": len(verts),
        "face_count": len(faces),
        "max_height_m": max(heights) if heights else 0.0,
    }


def fetch_osm_3d_context(
    center_lat: float,
    center_lon: float,
    output_obj: str | Path,
    radius_km: float = 0.6,
    scale: float = 0.01,
    max_buildings: int = 350,
    cache_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """One-call keyless Overpass fetch + `.obj` extrusion."""
    payload = fetch_overpass_buildings(center_lat, center_lon, radius_km=radius_km, cache_path=cache_path)
    return overpass_to_obj(payload, center_lat, center_lon, output_obj, scale=scale, max_buildings=max_buildings)


def overpass_roads_to_obj(
    overpass_json: Dict[str, Any],
    center_lat: float,
    center_lon: float,
    output_obj: str | Path,
    scale: float = 0.01,
    road_half_width: float = 0.012,
    max_ways: int = 240,
) -> Dict[str, Any]:
    """Converts Overpass `highway=*` ways into thin flat ribbon quads for grounded city street grids."""
    nodes: Dict[int, Tuple[float, float]] = {}
    ways: List[Dict[str, Any]] = []
    for el in overpass_json.get("elements", []):
        if el.get("type") == "node":
            nodes[int(el["id"])] = (float(el["lat"]), float(el["lon"]))
        elif el.get("type") == "way" and el.get("tags", {}).get("highway"):
            ways.append(el)

    verts: List[str] = []
    faces: List[str] = []
    built = 0
    for way in ways:
        if built >= max_ways:
            break
        pts = [_latlon_to_local_m(*nodes[int(i)], center_lat, center_lon) for i in way.get("nodes", []) if int(i) in nodes]
        if len(pts) < 2:
            continue
        for i in range(len(pts) - 1):
            x0, y0 = pts[i][0] * scale, pts[i][1] * scale
            x1, y1 = pts[i + 1][0] * scale, pts[i + 1][1] * scale
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy)
            if ln < 1e-4:
                continue
            nx, ny = -dy / ln * road_half_width, dx / ln * road_half_width
            base = len(verts) + 1
            verts.extend([
                f"v {x0 - nx:.4f} {y0 - ny:.4f} 0.0020",
                f"v {x0 + nx:.4f} {y0 + ny:.4f} 0.0020",
                f"v {x1 + nx:.4f} {y1 + ny:.4f} 0.0020",
                f"v {x1 - nx:.4f} {y1 - ny:.4f} 0.0020",
            ])
            faces.append(f"f {base} {base + 1} {base + 2} {base + 3}")
        built += 1

    out = Path(output_obj).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    header = f"# OpenGen OSM Roads ({built} ways, scale={scale})\n"
    out.write_text(header + "\n".join(verts) + "\n" + "\n".join(faces) + "\n", encoding="utf-8")
    return {"obj_path": str(out), "road_count": built, "vertex_count": len(verts), "face_count": len(faces)}


def fetch_osm_roads(
    center_lat: float,
    center_lon: float,
    output_obj: str | Path,
    radius_km: float = 0.9,
    scale: float = 0.01,
    max_ways: int = 240,
    cache_path: Optional[str | Path] = None,
    timeout: float = 25.0,
) -> Dict[str, Any]:
    """Keyless Overpass fetch for `highway=*` road ribbons inside <= 1.2 km radius."""
    clamped_km = max(0.1, min(MAX_RADIUS_KM, float(radius_km)))
    radius_m = int(clamped_km * 1000)
    if cache_path and Path(cache_path).exists():
        payload = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    else:
        query = (
            f'[out:json][timeout:20];'
            f'way["highway"~"^(primary|secondary|tertiary|residential|trunk|unclassified)$"](around:{radius_m},{center_lat:.5f},{center_lon:.5f});'
            f'out body;>;out skel qt;'
        )
        data = urllib.parse.urlencode({"data": query}).encode("utf-8")
        req = urllib.request.Request(OVERPASS_URL, data=data, headers={"User-Agent": "OpenGen/1.1 (OSM Roads)"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        if cache_path:
            cp = Path(cache_path).resolve()
            cp.parent.mkdir(parents=True, exist_ok=True)
            cp.write_text(json.dumps(payload), encoding="utf-8")
    return overpass_roads_to_obj(payload, center_lat, center_lon, output_obj, scale=scale, max_ways=max_ways)
