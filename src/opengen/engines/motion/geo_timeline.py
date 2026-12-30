"""
Phase 49: Privacy-Safe Geo-Photo Timeline Curator (`geo_timeline.py`).

Parses Google Maps `Timeline.json` semantic segments + photo EXIF timestamps/GPS,
filters to explicitly selected trips, strips/rounds home/work coordinates for privacy,
ranks representative "neat" photos (sharpness + exposure + burst/color-histogram dedup),
exports `<=1024px` GPU proxy textures, and generates a review contact sheet.
"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, ImageOps


_COORD_RE = re.compile(r"-?\d+\.\d+")
_FNAME_TS_RE = re.compile(r"(20\d{2})(\d{2})(\d{2})[_-](\d{2})(\d{2})(\d{2})")


@dataclass(frozen=True)
class TripWindow:
    trip_id: str
    label: str
    start_date: str  # YYYY-MM-DD
    end_date: str    # YYYY-MM-DD
    accent_hex: str = "#f5b942"
    hero_count: int = 12
    mood: str = "neutral"


def parse_lat_lon(raw: Optional[str]) -> Optional[Tuple[float, float]]:
    if not raw:
        return None
    nums = _COORD_RE.findall(str(raw))
    if len(nums) < 2:
        return None
    return float(nums[0]), float(nums[1])


def round_hub(lat: float, lon: float, decimals: int = 1) -> Tuple[float, float]:
    return (round(lat, decimals), round(lon, decimals))


def _is_within_privacy_zone(
    lat: float,
    lon: float,
    privacy_zones: Sequence[Tuple[float, float, float]],
) -> bool:
    for z_lat, z_lon, radius_km in privacy_zones:
        dlat = math.radians(lat - z_lat)
        dlon = math.radians(lon - z_lon)
        a = (
            math.sin(dlat / 2.0) ** 2
            + math.cos(math.radians(z_lat)) * math.cos(math.radians(lat)) * math.sin(dlon / 2.0) ** 2
        )
        dist_km = 6371.0 * 2.0 * math.asin(math.sqrt(min(1.0, a)))
        if dist_km <= radius_km:
            return True
    return False


def _detect_home_privacy_zones(
    segments: Sequence[Dict[str, Any]],
    radius_km: float = 1.5,
) -> List[Tuple[float, float, float]]:
    """Auto-detects top frequent night/repeat visit hubs to mask for privacy."""
    counts: Dict[Tuple[float, float], int] = {}
    for seg in segments:
        visit = seg.get("visit")
        if not visit:
            continue
        loc = parse_lat_lon(visit.get("topCandidate", {}).get("placeLocation", {}).get("latLng"))
        if not loc:
            continue
        bucket = (round(loc[0], 2), round(loc[1], 2))
        counts[bucket] = counts.get(bucket, 0) + 1
    top = [k for k, v in sorted(counts.items(), key=lambda kv: kv[1], reverse=True) if v >= 10][:2]
    return [(lat, lon, radius_km) for lat, lon in top]


def parse_timeline_trips(
    timeline_json_path: str | Path,
    trips: Sequence[TripWindow],
    privacy_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
    round_route_decimals: int = 2,
) -> Dict[str, Any]:
    """Extracts privacy-scrubbed trip statistics and rounded route polylines."""
    data = json.loads(Path(timeline_json_path).read_text(encoding="utf-8"))
    segments = data.get("semanticSegments", [])
    zones = list(privacy_zones) if privacy_zones is not None else _detect_home_privacy_zones(segments)

    results: List[Dict[str, Any]] = []
    for trip in trips:
        dist_km = 0.0
        visits = 0
        modes: Dict[str, int] = {}
        route_pts: List[List[float]] = []
        hubs: set[Tuple[float, float]] = set()
        lats: List[float] = []
        lons: List[float] = []

        for seg in segments:
            st = str(seg.get("startTime", ""))
            d = st[:10]
            if not (trip.start_date <= d <= trip.end_date):
                continue
            if "activity" in seg:
                act = seg["activity"]
                dist_km += float(act.get("distanceMeters") or 0.0) / 1000.0
                m = str(act.get("topCandidate", {}).get("type") or "UNKNOWN")
                modes[m] = modes.get(m, 0) + 1
            if "visit" in seg:
                visits += 1
                ll = parse_lat_lon(seg["visit"].get("topCandidate", {}).get("placeLocation", {}).get("latLng"))
                if ll and not _is_within_privacy_zone(ll[0], ll[1], zones):
                    hubs.add(round_hub(ll[0], ll[1], 1))
            if "timelinePath" in seg:
                for p in seg["timelinePath"]:
                    ll = parse_lat_lon(p.get("point"))
                    if not ll or _is_within_privacy_zone(ll[0], ll[1], zones):
                        continue
                    rlat, rlon = round(ll[0], round_route_decimals), round(ll[1], round_route_decimals)
                    if not route_pts or route_pts[-1] != [rlat, rlon]:
                        route_pts.append([rlat, rlon])
                        lats.append(rlat)
                        lons.append(rlon)

        bbox = [min(lats), min(lons), max(lats), max(lons)] if lats else None
        results.append({
            "trip_id": trip.trip_id,
            "label": trip.label,
            "start_date": trip.start_date,
            "end_date": trip.end_date,
            "accent_hex": trip.accent_hex,
            "mood": trip.mood,
            "hero_count": trip.hero_count,
            "distance_km": round(dist_km, 1),
            "visits": visits,
            "modes": modes,
            "hub_count": len(hubs),
            "hubs": [[h[0], h[1]] for h in sorted(hubs)],
            "bbox": bbox,
            "route_points": route_pts,
            "privacy_masked_zones": len(zones),
        })

    return {
        "schema": "opengen.geo_timeline.v1",
        "privacy_safe": True,
        "masked_zone_count": len(zones),
        "trips": results,
    }


def _extract_exif_time_and_meta(path: Path) -> Tuple[Optional[datetime], int, int, Optional[Tuple[float, float]]]:
    dt: Optional[datetime] = None
    gps_ll: Optional[Tuple[float, float]] = None
    w = h = 0
    with Image.open(path) as im:
        im_t = ImageOps.exif_transpose(im)
        w, h = im_t.size
        ex = im.getexif()
        sub = ex.get_ifd(34665) if hasattr(ex, "get_ifd") else {}
        dt_raw = sub.get(36867) or ex.get(306)
        if dt_raw:
            try:
                dt = datetime.strptime(str(dt_raw)[:19], "%Y:%m:%d %H:%M:%S")
            except ValueError:
                dt = None
        gps = ex.get_ifd(34853) if hasattr(ex, "get_ifd") else {}
        if gps and 2 in gps and 4 in gps:
            try:
                def _to_deg(v: Any) -> float:
                    return float(v[0]) + float(v[1]) / 60.0 + float(v[2]) / 3600.0
                lat = _to_deg(gps[2]) * (-1.0 if gps.get(1) == "S" else 1.0)
                lon = _to_deg(gps[4]) * (-1.0 if gps.get(3) == "W" else 1.0)
                if lat != 0.0 or lon != 0.0:
                    gps_ll = (lat, lon)
            except Exception:
                gps_ll = None
    if dt is None:
        m = _FNAME_TS_RE.search(path.stem)
        if m:
            dt = datetime(*[int(g) for g in m.groups()])
    return dt, w, h, gps_ll


def score_photo_neatness(path: Path) -> Dict[str, Any]:
    """Scores sharpness, exposure balance, saturation (penalizing flat docs/screens) & color sig."""
    with Image.open(path) as im:
        im_t = ImageOps.exif_transpose(im).convert("RGB")
        im_t.thumbnail((512, 512))
        arr = np.asarray(im_t, dtype=np.uint8)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean_luma = float(gray.mean()) / 255.0
    exposure_score = max(0.0, 1.0 - abs(mean_luma - 0.48) * 2.2)
    clip_dark = float((gray < 10).mean())
    clip_bright = float((gray > 245).mean())
    clip_penalty = max(0.0, 1.0 - (clip_dark + clip_bright) * 1.4)
    contrast = float(gray.std()) / 64.0
    sharp_norm = min(1.0, math.log1p(sharpness) / 6.8)
    # Penalize flat low-saturation white/gray document/screen photos
    mean_sat = float(hsv[..., 1].mean()) / 255.0
    low_sat_frac = float((hsv[..., 1] < 28).mean())
    sat_score = min(1.0, mean_sat / 0.28)
    doc_penalty = 0.35 if (low_sat_frac > 0.78 and sharpness < 600.0) else 0.0
    score = max(
        0.0,
        round(
            0.40 * sharp_norm + 0.25 * exposure_score + 0.15 * min(1.0, contrast)
            + 0.10 * clip_penalty + 0.10 * sat_score - doc_penalty,
            4,
        ),
    )

    hist = cv2.calcHist([hsv], [0, 1], None, [12, 8], [0, 180, 0, 256]).flatten()
    norm = float(np.linalg.norm(hist)) or 1.0
    sig = (hist / norm).astype(np.float32)

    return {
        "score": score,
        "sharpness": round(sharpness, 2),
        "exposure": round(exposure_score, 3),
        "mean_luma": round(mean_luma, 3),
        "low_sat_frac": round(low_sat_frac, 3),
        "signature": sig,
    }


def _select_diverse_neat(
    candidates: List[Dict[str, Any]],
    target_count: int,
    burst_gap_sec: float = 5.0,
    max_hist_sim: float = 0.88,
) -> List[Dict[str, Any]]:
    """Groups rapid bursts, drops near-duplicate scenes, keeps top diverse moments in time order."""
    if not candidates:
        return []
    ordered = sorted(candidates, key=lambda c: c["timestamp"])
    # 1. Keep sharpest photo inside each <= burst_gap_sec burst
    burst_kept: List[Dict[str, Any]] = []
    cur_group: List[Dict[str, Any]] = [ordered[0]]
    for item in ordered[1:]:
        dt_sec = (item["_dt"] - cur_group[-1]["_dt"]).total_seconds()
        if dt_sec <= burst_gap_sec:
            cur_group.append(item)
        else:
            burst_kept.append(max(cur_group, key=lambda x: x["score"]))
            cur_group = [item]
    burst_kept.append(max(cur_group, key=lambda x: x["score"]))

    # 2. Greedy quality + visual diversity selection
    selected: List[Dict[str, Any]] = []
    for item in sorted(burst_kept, key=lambda x: x["score"], reverse=True):
        if len(selected) >= target_count:
            break
        sig = item["_sig"]
        if any(float(np.dot(sig, s["_sig"])) > max_hist_sim for s in selected):
            continue
        selected.append(item)

    # 3. Backfill if diversity filter was too strict
    if len(selected) < min(target_count, len(burst_kept)):
        seen = {s["file_name"] for s in selected}
        for item in sorted(burst_kept, key=lambda x: x["score"], reverse=True):
            if len(selected) >= target_count:
                break
            if item["file_name"] not in seen:
                selected.append(item)
                seen.add(item["file_name"])

    return sorted(selected, key=lambda c: c["timestamp"])


def curate_trip_photos(
    photos_dir: str | Path,
    trips: Sequence[TripWindow],
    proxy_dir: Optional[str | Path] = None,
    proxy_max_px: int = 1024,
    burst_gap_sec: float = 5.0,
    max_hist_sim: float = 0.88,
    privacy_zones: Optional[Sequence[Tuple[float, float, float]]] = None,
    exclude_files: Optional[Sequence[str]] = None,
) -> Dict[str, List[Dict[str, Any]]]:
    """Scans photos, assigns to selected TripWindows only, selects neat diverse photos + proxies."""
    pdir = Path(photos_dir)
    excluded = {str(x) for x in (exclude_files or ())}
    img_paths = sorted(
        p for p in pdir.iterdir()
        if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and p.name not in excluded
    )
    zones = list(privacy_zones or [])
    buckets: Dict[str, List[Dict[str, Any]]] = {t.trip_id: [] for t in trips}

    for p in img_paths:
        dt, w, h, gps_ll = _extract_exif_time_and_meta(p)
        if dt is None:
            continue
        day = dt.strftime("%Y-%m-%d")
        matched_trip = next((t for t in trips if t.start_date <= day <= t.end_date), None)
        if matched_trip is None:
            continue
        metrics = score_photo_neatness(p)
        hub = None
        if gps_ll and not _is_within_privacy_zone(gps_ll[0], gps_ll[1], zones):
            hub = list(round_hub(gps_ll[0], gps_ll[1], 1))
        buckets[matched_trip.trip_id].append({
            "file_name": p.name,
            "source_path": str(p.resolve()),
            "timestamp": dt.isoformat(),
            "hour": dt.hour,
            "width": w,
            "height": h,
            "aspect": round(w / max(1, h), 3),
            "hub": hub,
            "score": metrics["score"],
            "sharpness": metrics["sharpness"],
            "exposure": metrics["exposure"],
            "mean_luma": metrics["mean_luma"],
            "_dt": dt,
            "_sig": metrics["signature"],
        })

    out_proxy = Path(proxy_dir).resolve() if proxy_dir else None
    if out_proxy:
        out_proxy.mkdir(parents=True, exist_ok=True)

    curated: Dict[str, List[Dict[str, Any]]] = {}
    for trip in trips:
        picks = _select_diverse_neat(
            buckets[trip.trip_id],
            target_count=trip.hero_count,
            burst_gap_sec=burst_gap_sec,
            max_hist_sim=max_hist_sim,
        )
        cleaned: List[Dict[str, Any]] = []
        for idx, item in enumerate(picks):
            proxy_path = None
            if out_proxy:
                dst = out_proxy / f"{trip.trip_id}_{idx:02d}_{Path(item['file_name']).stem}.jpg"
                with Image.open(item["source_path"]) as im:
                    im_t = ImageOps.exif_transpose(im).convert("RGB")
                    im_t.thumbnail((proxy_max_px, proxy_max_px), Image.Resampling.LANCZOS)
                    im_t.save(dst, "JPEG", quality=92)
                proxy_path = str(dst)
            row = {k: v for k, v in item.items() if not k.startswith("_")}
            row["proxy_path"] = proxy_path
            cleaned.append(row)
        curated[trip.trip_id] = cleaned
    return curated


def build_contact_sheet(
    curated: Dict[str, List[Dict[str, Any]]],
    output_jpg: str | Path,
    cols: int = 7,
    cell_px: int = 240,
) -> str:
    """Renders a clean visual contact sheet of curated photos grouped in order."""
    items: List[Tuple[str, str]] = []
    for trip_id, rows in curated.items():
        for r in rows:
            p = r.get("proxy_path") or r.get("source_path")
            if p and Path(p).exists():
                items.append((trip_id, p))
    if not items:
        raise ValueError("No curated photos available to build contact sheet.")
    rows_n = math.ceil(len(items) / cols)
    pad = 12
    canvas = Image.new("RGB", (cols * (cell_px + pad) + pad, rows_n * (cell_px + pad) + pad), (9, 13, 22))
    for i, (_, img_path) in enumerate(items):
        r, c = divmod(i, cols)
        with Image.open(img_path) as im:
            thumb = ImageOps.fit(ImageOps.exif_transpose(im).convert("RGB"), (cell_px, cell_px))
        canvas.paste(thumb, (pad + c * (cell_px + pad), pad + r * (cell_px + pad)))
    out = Path(output_jpg).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, "JPEG", quality=90)
    return str(out)


def build_trip_manifest(
    timeline_json_path: str | Path,
    photos_dir: str | Path,
    trips: Sequence[TripWindow],
    work_dir: str | Path,
    proxy_max_px: int = 1024,
    write_contact_sheet: bool = True,
    exclude_files: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    """End-to-end Phase 49 pipeline: parse Timeline.json, curate neat photos, save manifest & sheet."""
    wdir = Path(work_dir).resolve()
    wdir.mkdir(parents=True, exist_ok=True)
    raw_segs = json.loads(Path(timeline_json_path).read_text(encoding="utf-8")).get("semanticSegments", [])
    zones = _detect_home_privacy_zones(raw_segs)
    tl_summary = parse_timeline_trips(timeline_json_path, trips, privacy_zones=zones)
    curated = curate_trip_photos(
        photos_dir,
        trips,
        proxy_dir=wdir / "proxies",
        proxy_max_px=proxy_max_px,
        privacy_zones=zones,
        exclude_files=exclude_files,
    )
    for t_entry in tl_summary["trips"]:
        t_entry["photos"] = curated.get(t_entry["trip_id"], [])
        t_entry["photo_count"] = len(t_entry["photos"])

    contact_path = None
    if write_contact_sheet and any(curated.values()):
        contact_path = build_contact_sheet(curated, wdir / "neat_contact_sheet.jpg")

    manifest = {
        **tl_summary,
        "total_curated_photos": sum(len(v) for v in curated.values()),
        "contact_sheet_path": contact_path,
    }
    manifest_path = wdir / "trip_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest["manifest_path"] = str(manifest_path)
    return manifest
