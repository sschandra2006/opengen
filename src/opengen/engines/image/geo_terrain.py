"""
Phase 50: Free No-API-Key 3D DEM Terrain Builder (`geo_terrain.py`).

Downloads AWS Terrarium elevation tiles (decoded natively in NumPy — no QGIS needed)
plus watermark-free Esri World Imagery base map tiles, caches them locally,
and exports a smoothed, UV-mapped Wavefront `.obj` relief mesh for Blender 5.3 / Three.js.
"""
from __future__ import annotations

import io
import math
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image


TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
ESRI_IMAGERY_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


def latlon_to_tile(lat: float, lon: float, zoom: int) -> Tuple[int, int]:
    """Converts WGS84 lat/lon to Web Mercator slippy tile indices (x, y)."""
    lat_c = max(-85.0511, min(85.0511, lat))
    n = 2 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    lat_r = math.radians(lat_c)
    y = int((1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n)
    return max(0, min(n - 1, x)), max(0, min(n - 1, y))


def tile_to_latlon(x: float, y: float, zoom: int) -> Tuple[float, float]:
    """Inverse Web Mercator slippy tile coordinates to WGS84 (lat, lon)."""
    n = 2 ** zoom
    lon = x / n * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * y / n))))
    return lat, lon


def decode_terrarium_rgb(rgb_array: np.ndarray) -> np.ndarray:
    """Decodes Mapzen/AWS Terrarium RGB PNG array into elevation in meters."""
    arr = rgb_array.astype(np.float32)
    return (arr[..., 0] * 256.0 + arr[..., 1] + arr[..., 2] / 256.0) - 32768.0


def _fetch_tile(url: str, cache_path: Path, timeout: float = 15.0) -> bytes:
    if cache_path.exists() and cache_path.stat().st_size > 100:
        return cache_path.read_bytes()
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "OpenGen/1.1 (3D Terrain Builder)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    cache_path.write_bytes(raw)
    return raw


def _stitch_tiles(
    bbox: Tuple[float, float, float, float],
    zoom: int,
    url_template: str,
    cache_dir: Path,
    prefix: str,
    flip_yx: bool = False,
) -> Tuple[Image.Image, Tuple[float, float, float, float]]:
    """Stitches slippy tiles covering bbox=(min_lat, min_lon, max_lat, max_lon)."""
    min_lat, min_lon, max_lat, max_lon = bbox
    x0, y0 = latlon_to_tile(max_lat, min_lon, zoom)
    x1, y1 = latlon_to_tile(min_lat, max_lon, zoom)
    cols, rows = (x1 - x0 + 1), (y1 - y0 + 1)
    mosaic = Image.new("RGB", (cols * 256, rows * 256))
    for ty in range(y0, y1 + 1):
        for tx in range(x0, x1 + 1):
            url = url_template.format(z=zoom, x=tx, y=ty)
            cpath = cache_dir / f"{prefix}_{zoom}_{tx}_{ty}.png"
            raw = _fetch_tile(url, cpath)
            with Image.open(io.BytesIO(raw)) as tile:
                mosaic.paste(tile.convert("RGB"), ((tx - x0) * 256, (ty - y0) * 256))
    n_lat, w_lon = tile_to_latlon(x0, y0, zoom)
    s_lat, e_lon = tile_to_latlon(x1 + 1, y1 + 1, zoom)
    return mosaic, (s_lat, w_lon, n_lat, e_lon)


def elevation_to_obj(
    height_m: np.ndarray,
    output_obj: str | Path,
    world_size_x: float = 10.0,
    world_size_y: float = 10.0,
    exaggeration: float = 2.2,
    texture_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Exports a 2D elevation array (meters) as a UV-mapped Wavefront `.obj` grid."""
    rows, cols = height_m.shape
    h_min = float(height_m.min())
    h_max = float(height_m.max())
    span = max(1.0, h_max - h_min)
    z_norm = ((height_m - h_min) / span) * (world_size_x * 0.08 * exaggeration)

    lines: List[str] = [f"# OpenGen DEM Terrain ({cols}x{rows}, elev={h_min:.1f}..{h_max:.1f}m)"]
    if texture_name:
        lines.append(f"# Base texture: {texture_name}")
    for r in range(rows):
        v = 1.0 - (r / max(1, rows - 1))
        y = (v - 0.5) * world_size_y
        for c in range(cols):
            u = c / max(1, cols - 1)
            x = (u - 0.5) * world_size_x
            z = float(z_norm[r, c])
            lines.append(f"v {x:.4f} {y:.4f} {z:.4f}")
    for r in range(rows):
        v = 1.0 - (r / max(1, rows - 1))
        for c in range(cols):
            u = c / max(1, cols - 1)
            lines.append(f"vt {u:.4f} {v:.4f}")
    for r in range(rows - 1):
        for c in range(cols - 1):
            i00 = r * cols + c + 1
            i10 = i00 + 1
            i01 = (r + 1) * cols + c + 1
            i11 = i01 + 1
            lines.append(f"f {i00}/{i00} {i10}/{i10} {i11}/{i11} {i01}/{i01}")

    out = Path(output_obj).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "obj_path": str(out),
        "cols": cols,
        "rows": rows,
        "elev_min_m": round(h_min, 1),
        "elev_max_m": round(h_max, 1),
        "vertex_count": cols * rows,
        "face_count": (cols - 1) * (rows - 1),
    }


def build_dem_terrain_asset(
    bbox: Tuple[float, float, float, float],
    output_dir: str | Path,
    name: str = "region",
    zoom: int = 8,
    grid_res: int = 96,
    world_width: float = 10.0,
    exaggeration: float = 2.2,
    smooth_sigma: float = 0.0,
    cache_dir: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Downloads Terrarium DEM + watermark-free Esri Imagery and builds `.obj` + texture."""
    out_dir = Path(output_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cdir = Path(cache_dir).resolve() if cache_dir else (out_dir / "_tile_cache")

    dem_img, full_bbox = _stitch_tiles(bbox, zoom, TERRARIUM_URL, cdir, "terrarium")
    sat_img, _ = _stitch_tiles(bbox, zoom, ESRI_IMAGERY_URL, cdir, "esri_sat")

    # Crop precisely to requested bbox inside the stitched tile bounds
    s_lat, w_lon, n_lat, e_lon = full_bbox
    min_lat, min_lon, max_lat, max_lon = bbox
    tw, th = dem_img.size
    px0 = int(max(0.0, (min_lon - w_lon) / max(1e-6, e_lon - w_lon)) * tw)
    px1 = int(min(1.0, (max_lon - w_lon) / max(1e-6, e_lon - w_lon)) * tw)
    py0 = int(max(0.0, (n_lat - max_lat) / max(1e-6, n_lat - s_lat)) * th)
    py1 = int(min(1.0, (n_lat - min_lat) / max(1e-6, n_lat - s_lat)) * th)
    crop_box = (px0, py0, max(px0 + 4, px1), max(py0 + 4, py1))

    dem_crop = dem_img.crop(crop_box)
    sat_crop = sat_img.crop(crop_box)

    # Watermark-free dark slate-navy grade from Esri World Imagery + DEM land/sea mask
    sat_arr = np.asarray(sat_crop, dtype=np.float32)
    lum = sat_arr.mean(axis=2, keepdims=True)
    dem_tex_res = decode_terrarium_rgb(np.asarray(dem_crop.resize(sat_crop.size, Image.Resampling.BILINEAR)))
    is_land = (dem_tex_res > 0.5)[..., None].astype(np.float32)
    land_tint = np.clip(lum * np.array([0.34, 0.48, 0.72]) + np.array([10.0, 18.0, 34.0]), 0, 255)
    sea_tint = np.clip(lum * np.array([0.16, 0.24, 0.42]) + np.array([5.0, 10.0, 22.0]), 0, 255)
    tex_arr = np.clip(land_tint * is_land + sea_tint * (1.0 - is_land), 0, 255).astype(np.uint8)
    tex_path = out_dir / f"{name}_terrain_base.png"
    Image.fromarray(tex_arr).resize((min(2048, tex_arr.shape[1]), min(2048, tex_arr.shape[0])), Image.Resampling.LANCZOS).save(tex_path)

    # Decode heightmap, clamp ocean floor flat at 0m, and optionally smooth DEM ridges
    dem_small = dem_crop.resize((grid_res, grid_res), Image.Resampling.BILINEAR)
    elev = np.maximum(0.0, decode_terrarium_rgb(np.asarray(dem_small)))
    if smooth_sigma > 0.0:
        try:
            from scipy.ndimage import gaussian_filter
            elev = np.maximum(0.0, gaussian_filter(elev, sigma=smooth_sigma))
        except Exception:
            pass
    lat_span = max(0.05, max_lat - min_lat)
    lon_span = max(0.05, max_lon - min_lon) * math.cos(math.radians((min_lat + max_lat) / 2.0))
    world_height = world_width * (lat_span / max(0.05, lon_span))

    obj_info = elevation_to_obj(
        elev,
        out_dir / f"{name}_terrain.obj",
        world_size_x=world_width,
        world_size_y=world_height,
        exaggeration=exaggeration,
        texture_name=tex_path.name,
    )
    return {
        **obj_info,
        "name": name,
        "bbox": list(bbox),
        "world_width": round(world_width, 3),
        "world_height": round(world_height, 3),
        "texture_path": str(tex_path),
    }
