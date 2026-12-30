"""Phase 49 unit tests: privacy-safe geo timeline parsing & neat photo curation."""
import json
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from opengen.engines.motion.geo_timeline import (
    TripWindow,
    build_trip_manifest,
    curate_trip_photos,
    parse_timeline_trips,
)


def _make_photo(path: Path, color: tuple[int, int, int], sharp: bool, dt_str: str) -> None:
    arr = np.full((256, 256, 3), color, dtype=np.uint8)
    img = Image.fromarray(arr)
    if sharp:
        d = ImageDraw.Draw(img)
        for i in range(0, 256, 16):
            d.line([(i, 0), (i, 256)], fill=(255, 255, 255), width=2)
            d.line([(0, i), (256, i)], fill=(30, 30, 30), width=2)
    exif = Image.Exif()
    exif[306] = dt_str
    img.save(path, "JPEG", exif=exif.tobytes())


def test_parse_timeline_masks_privacy_and_excludes_trip3(tmp_path: Path) -> None:
    home_lat, home_lon = 17.4321, 78.3456
    segs = []
    for _ in range(12):
        segs.append({
            "startTime": "2026-10-01T01:00:00Z",
            "visit": {"topCandidate": {"placeLocation": {"latLng": f"{home_lat}°, {home_lon}°"}}},
        })
    # Trip 1 segment (home point + away point)
    segs.append({
        "startTime": "2026-10-04T06:00:00Z",
        "activity": {"distanceMeters": 120000, "topCandidate": {"type": "IN_TRAIN"}},
    })
    segs.append({
        "startTime": "2026-10-04T06:10:00Z",
        "timelinePath": [
            {"point": f"{home_lat}°, {home_lon}°"},
            {"point": "17.3112°, 77.8614°"},
        ],
    })
    # Trip 3 segment (must be excluded)
    segs.append({
        "startTime": "2026-11-15T10:00:00Z",
        "activity": {"distanceMeters": 389000, "topCandidate": {"type": "IN_PASSENGER_VEHICLE"}},
    })
    tl = tmp_path / "Timeline.json"
    tl.write_text(json.dumps({"semanticSegments": segs}), encoding="utf-8")

    trips = [TripWindow("trip01", "Ananthagiri", "2026-10-04", "2026-10-04", hero_count=2)]
    out = parse_timeline_trips(tl, trips)
    assert out["privacy_safe"] is True
    assert out["masked_zone_count"] == 1
    assert len(out["trips"]) == 1
    t1 = out["trips"][0]
    assert t1["distance_km"] == 120.0
    assert [round(home_lat, 2), round(home_lon, 2)] not in t1["route_points"]
    assert [17.31, 77.86] in t1["route_points"]


def test_curate_neat_photos_drops_blurry_and_burst_dups(tmp_path: Path) -> None:
    pdir = tmp_path / "photos"
    pdir.mkdir()
    _make_photo(pdir / "IMG_20261004_060000.jpg", (40, 80, 120), sharp=False, dt_str="2026:10:04 06:00:00")
    _make_photo(pdir / "IMG_20261004_060002.jpg", (40, 80, 120), sharp=True, dt_str="2026:10:04 06:00:02")
    _make_photo(pdir / "IMG_20261004_061000.jpg", (200, 120, 40), sharp=True, dt_str="2026:10:04 06:10:00")
    # Excluded day (Trip 3)
    _make_photo(pdir / "IMG_20261115_100000.jpg", (20, 200, 120), sharp=True, dt_str="2026:11:15 10:00:00")

    trips = [TripWindow("trip01", "Ananthagiri", "2026-10-04", "2026-10-04", hero_count=2)]
    curated = curate_trip_photos(pdir, trips, proxy_dir=tmp_path / "proxies", proxy_max_px=128)
    picks = curated["trip01"]
    assert len(picks) == 2
    assert [p["file_name"] for p in picks] == ["IMG_20261004_060002.jpg", "IMG_20261004_061000.jpg"]
    assert Path(picks[0]["proxy_path"]).exists()


def test_build_trip_manifest_writes_sheet_and_json(tmp_path: Path) -> None:
    pdir = tmp_path / "photos"
    pdir.mkdir()
    _make_photo(pdir / "IMG_20261004_070000.jpg", (90, 140, 190), sharp=True, dt_str="2026:10:04 07:00:00")
    tl = tmp_path / "Timeline.json"
    tl.write_text(json.dumps({"semanticSegments": []}), encoding="utf-8")
    trips = [TripWindow("trip01", "Ananthagiri", "2026-10-04", "2026-10-04", hero_count=1)]
    manifest = build_trip_manifest(tl, pdir, trips, tmp_path / "work", proxy_max_px=128)
    assert manifest["total_curated_photos"] == 1
    assert Path(manifest["manifest_path"]).exists()
    assert Path(manifest["contact_sheet_path"]).exists()
