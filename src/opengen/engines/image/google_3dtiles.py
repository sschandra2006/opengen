"""
Phase 53: Key-Safe Google Photorealistic 3D Tiles Fetcher & Geometry Utils (`google_3dtiles.py`).

Uses a single billable root request per session (free tier: 7,000/month in India);
child tiles are free within the returned session token. Never prints, logs, or writes
the API key into JSON metadata or generated scripts.
"""
from __future__ import annotations

import json
import math
import os
import re
import struct
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

BASE_HOST = "https://tile.googleapis.com"
_SESSION_RE = re.compile(r"session=([A-Za-z0-9_\-]+)")


def load_google_maps_api_key(env_path: Optional[str | Path] = None) -> Optional[str]:
    """Reads GOOGLE_MAPS_API / GOOGLE_MAPS_API_KEY from env (or optional `.env` file)."""
    for env_name in ("GOOGLE_MAPS_API", "GOOGLE_MAPS_API_KEY"):
        val = (os.getenv(env_name) or "").strip().strip('"').strip("'")
        if val:
            return val
    if env_path and Path(env_path).exists():
        for line in Path(env_path).read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s.startswith(("GOOGLE_MAPS_API=", "GOOGLE_MAPS_API_KEY=")):
                return s.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def wgs84_to_ecef(lat_deg: float, lon_deg: float, alt_m: float = 0.0) -> Tuple[float, float, float]:
    """Converts WGS84 geodetic coordinates to ECEF meters."""
    a, f = 6378137.0, 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    n = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    return (
        (n + alt_m) * math.cos(lat) * math.cos(lon),
        (n + alt_m) * math.cos(lat) * math.sin(lon),
        (n * (1.0 - e2) + alt_m) * math.sin(lat),
    )


def ecef_to_enu_matrix(
    lat_deg: float,
    lon_deg: float,
    center_ecef: Tuple[float, float, float] | List[float],
) -> List[List[float]]:
    """Returns 4x4 row-major ECEF -> local ENU (East, North, Up) transform matrix."""
    lat, lon = math.radians(lat_deg), math.radians(lon_deg)
    slat, clat, slon, clon = math.sin(lat), math.cos(lat), math.sin(lon), math.cos(lon)
    r = [
        [-slon, clon, 0.0],
        [-slat * clon, -slat * slon, clat],
        [clat * clon, clat * slon, slat],
    ]
    cx, cy, cz = float(center_ecef[0]), float(center_ecef[1]), float(center_ecef[2])
    return [
        [r[0][0], r[0][1], r[0][2], -(r[0][0] * cx + r[0][1] * cy + r[0][2] * cz)],
        [r[1][0], r[1][1], r[1][2], -(r[1][0] * cx + r[1][1] * cy + r[1][2] * cz)],
        [r[2][0], r[2][1], r[2][2], -(r[2][0] * cx + r[2][1] * cy + r[2][2] * cz)],
        [0.0, 0.0, 0.0, 1.0],
    ]


def obb_dist_to_point(box: List[float], pt: Tuple[float, float, float]) -> float:
    """Computes Euclidean distance from an ECEF point to a 3D Tiles oriented bounding box."""
    cx, cy, cz = box[0], box[1], box[2]
    dx, dy, dz = pt[0] - cx, pt[1] - cy, pt[2] - cz
    dist2 = 0.0
    for i in (3, 6, 9):
        ax, ay, az = box[i], box[i + 1], box[i + 2]
        hlen = math.sqrt(ax * ax + ay * ay + az * az)
        if hlen < 1e-6:
            continue
        proj = (dx * ax + dy * ay + dz * az) / hlen
        if proj > hlen:
            dist2 += (proj - hlen) ** 2
        elif proj < -hlen:
            dist2 += (-hlen - proj) ** 2
    return math.sqrt(dist2)


def inspect_glb_header(glb_bytes: bytes) -> Dict[str, Any]:
    """Parses the JSON chunk of a GLB binary to extract copyright and vertex count."""
    if len(glb_bytes) < 20 or glb_bytes[:4] != b"glTF":
        return {"copyright": "", "vertex_count": 0, "extensions": []}
    jlen = struct.unpack_from("<I", glb_bytes, 12)[0]
    gltf = json.loads(glb_bytes[20:20 + jlen].decode("utf-8", errors="replace"))
    verts = 0
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pos_idx = prim.get("attributes", {}).get("POSITION")
            if pos_idx is not None and pos_idx < len(gltf.get("accessors", [])):
                verts += int(gltf["accessors"][pos_idx].get("count", 0))
    return {
        "copyright": str(gltf.get("asset", {}).get("copyright") or ""),
        "vertex_count": verts,
        "extensions": list(gltf.get("extensionsUsed") or []),
    }


def classify_tile_coverage(glb_headers: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Honestly classifies whether fetched leaf tiles contain 3D photogrammetry or satellite terrain."""
    headers = list(glb_headers)
    if not headers:
        return {"tile_count": 0, "median_verts": 0, "has_photogrammetry": False, "coverage": "none"}
    counts = sorted(int(h.get("vertex_count", 0)) for h in headers)
    median_v = counts[len(counts) // 2]
    has_pg = median_v >= 1200
    return {
        "tile_count": len(headers),
        "median_verts": median_v,
        "has_photogrammetry": has_pg,
        "coverage": "photogrammetric_3d" if has_pg else "satellite_terrain_only",
    }


def _fetch_bytes(url: str, key: str, timeout: float = 20.0) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "OpenGen/1.1 (3D Tiles)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except Exception as exc:
        raise RuntimeError(str(exc).replace(key, "[REDACTED]")) from None


def _build_tile_url(uri: str, session: str, key: str) -> str:
    full = uri if uri.startswith("http") else (BASE_HOST + uri)
    sep = "&" if "?" in full else "?"
    if "session=" not in full and session:
        full += f"{sep}session={urllib.parse.quote(session)}"
        sep = "&"
    if "key=" not in full:
        full += f"{sep}key={urllib.parse.quote(key)}"
    return full


def fetch_region_tiles(
    name: str,
    lat: float,
    lon: float,
    alt_m: float,
    output_dir: str | Path,
    radius_m: float = 560.0,
    target_error: float = 4.0,
    max_tiles: int = 42,
    root_data: Optional[Dict[str, Any]] = None,
    session: str = "",
    api_key: Optional[str] = None,
    env_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Downloads bounded GLB tiles for one region and records copyright + coverage metadata."""
    key = api_key or load_google_maps_api_key(env_path)
    if not key:
        raise RuntimeError("GOOGLE_MAPS_API key not configured in environment.")
    if root_data is None:
        raw_root = _fetch_bytes(f"{BASE_HOST}/v1/3dtiles/root.json?key={urllib.parse.quote(key)}", key)
        root_data = json.loads(raw_root.decode("utf-8"))
        m = _SESSION_RE.search(json.dumps(root_data))
        session = m.group(1) if m else ""

    rdir = Path(output_dir).resolve() / name
    rdir.mkdir(parents=True, exist_ok=True)
    center = wgs84_to_ecef(lat, lon, alt_m)
    stack = [(0.0, float(root_data["root"].get("geometricError", 1e6)), root_data["root"])]
    visited: Set[str] = set()
    glbs: List[str] = []
    headers: List[Dict[str, Any]] = []
    copyrights: Set[str] = set()
    json_fetches = 0

    while stack and len(glbs) < max_tiles and json_fetches < 110:
        stack.sort(key=lambda t: (t[1] > target_error * 2.0, t[0], abs(t[1] - target_error)))
        dist, err, node = stack.pop(0)
        bv = node.get("boundingVolume", {}).get("box")
        if bv and len(bv) == 12 and obb_dist_to_point(bv, center) > radius_m:
            continue
        children = node.get("children") or []
        uri = str((node.get("content") or {}).get("uri") or "")
        if uri.endswith(".json") or ".json?" in uri:
            if uri not in visited:
                visited.add(uri)
                sub = json.loads(_fetch_bytes(_build_tile_url(uri, session, key), key).decode("utf-8"))
                json_fetches += 1
                if "root" in sub:
                    stack.append((dist, float(sub["root"].get("geometricError", err)), sub["root"]))
            continue
        if ".glb" in uri and (err <= target_error or not children):
            if uri not in visited:
                visited.add(uri)
                raw = _fetch_bytes(_build_tile_url(uri, session, key), key)
                hdr = inspect_glb_header(raw)
                if hdr["copyright"]:
                    copyrights.add(hdr["copyright"])
                out_p = rdir / f"tile_{len(glbs):03d}.glb"
                out_p.write_bytes(raw)
                glbs.append(str(out_p))
                headers.append(hdr)
            continue
        for ch in children:
            cb = ch.get("boundingVolume", {}).get("box")
            cd = obb_dist_to_point(cb, center) if (cb and len(cb) == 12) else 0.0
            if cd <= radius_m:
                stack.append((cd, float(ch.get("geometricError", 0.0)), ch))

    cov = classify_tile_coverage(headers)
    meta = {
        "name": name,
        "center_lat": lat,
        "center_lon": lon,
        "center_alt_m": alt_m,
        "center_ecef": list(center),
        "radius_m": radius_m,
        "tile_count": len(glbs),
        "json_fetches": json_fetches,
        "copyrights": sorted(copyrights),
        **cov,
        "tiles": glbs,
    }
    (rdir / "region_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def attribution_summary(metas: Iterable[Dict[str, Any]], include_osm: bool = False) -> str:
    """Formats a compact required credit string from fetched region metadata."""
    cps: Set[str] = set()
    for m in metas:
        for cp in m.get("copyrights", []):
            if cp:
                cps.add(str(cp).strip())
    parts: List[str] = []
    if cps:
        parts.append("Map data © " + ", ".join(sorted(cps)))
    if include_osm:
        parts.append("© OSM")
    return " · ".join(parts)
