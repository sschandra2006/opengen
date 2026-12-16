"""
Module A: Centralized SFX Asset Manager.
Manages the structured assets/audio/ library, JSON metadata catalog,
keyword/category/mood search, multi-format support, and lazy-loaded LRU caching.
"""
from __future__ import annotations

import json
import re
import shutil
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from opengen.config import settings
from opengen.engines.audio.sfx_engine._audio_io import (
    DEFAULT_SR,
    SUPPORTED_AUDIO_EXTS,
    audio_stats_db,
    decode_audio,
    probe_media,
)
from opengen.engines.audio.sfx_engine.models import SFXMetadata

SFX_SUBCATEGORIES = [
    "transitions", "funny", "cartoon", "impacts", "footsteps", "doors",
    "locks", "notifications", "digital", "suspense", "reveal", "magical",
    "environment", "objects", "reactions",
]


class SFXAssetManager:
    """Centralized lazy-loading SFX, ambience, music, and narration asset library."""

    def __init__(self, root_dir: Optional[Path] = None, max_cached_clips: int = 64):
        self.root_dir = Path(root_dir or settings.SFX_DIR).resolve()
        self.sfx_dir = self.root_dir / "sfx"
        self.music_dir = self.root_dir / "music"
        self.ambience_dir = self.root_dir / "ambience"
        self.narration_dir = self.root_dir / "narration"
        self.catalog_path = self.root_dir / "sfx_catalog.json"
        self.max_cached_clips = max(1, max_cached_clips)

        self._catalog: Dict[str, SFXMetadata] = {}
        self._audio_cache: "OrderedDict[Tuple[str, int, int], np.ndarray]" = OrderedDict()

        # Defer creating 18 empty SFX directories until assets are actually cataloged/stored
        self._load_catalog()

    def ensure_directory_structure(self) -> None:
        """Create the canonical assets/audio/ folder hierarchy."""
        for sub in SFX_SUBCATEGORIES:
            (self.sfx_dir / sub).mkdir(parents=True, exist_ok=True)
        for folder in (self.music_dir, self.ambience_dir, self.narration_dir):
            folder.mkdir(parents=True, exist_ok=True)

    def _load_catalog(self) -> None:
        if self.catalog_path.exists():
            try:
                raw = json.loads(self.catalog_path.read_text(encoding="utf-8"))
                self._catalog = {
                    item["id"]: SFXMetadata.model_validate(item)
                    for item in raw.get("assets", [])
                }
            except Exception:
                self._catalog = {}

    def save_catalog(self) -> None:
        payload = {
            "version": "1.0",
            "total_assets": len(self._catalog),
            "assets": [m.model_dump() for m in sorted(self._catalog.values(), key=lambda x: x.id)],
        }
        self.catalog_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _next_id(self, prefix: str = "sfx") -> str:
        idx = 1
        while f"{prefix}_{idx:03d}" in self._catalog:
            idx += 1
        return f"{prefix}_{idx:03d}"

    def register_asset(
        self,
        file_path: Path | str,
        name: Optional[str] = None,
        category: str = "objects",
        subcategory: str = "general",
        tags: Optional[List[str]] = None,
        mood: str = "neutral",
        recommended_volume: float = 0.65,
        fade_in: float = 0.02,
        fade_out: float = 0.10,
        reusable: bool = True,
        asset_id: Optional[str] = None,
        copy_into_library: bool = False,
        save: bool = True,
    ) -> SFXMetadata:
        """Register an audio file into the centralized catalog (without keeping samples in RAM)."""
        src = Path(file_path).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Audio asset not found: {src}")
        if src.suffix.lower() not in SUPPORTED_AUDIO_EXTS:
            raise ValueError(f"Unsupported audio format '{src.suffix}'. Supported: {sorted(SUPPORTED_AUDIO_EXTS)}")

        if copy_into_library:
            if category in ("music", "ambience", "narration"):
                dest_dir = self.root_dir / category
            elif category in SFX_SUBCATEGORIES:
                dest_dir = self.sfx_dir / category
            else:
                dest_dir = self.sfx_dir / "objects"
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / src.name
            if dest.resolve() != src:
                shutil.copy2(src, dest)
            src = dest.resolve()

        dur = 0.0
        sr = DEFAULT_SR
        try:
            info = probe_media(src)
            streams = [s for s in info.get("streams", []) if s.get("codec_type") == "audio"]
            if streams:
                sr = int(streams[0].get("sample_rate") or DEFAULT_SR)
            dur = round(float(info.get("format", {}).get("duration") or 0.0), 3)
        except Exception:
            pass

        # Quick stats on decode only if duration wasn't probed or stats requested
        arr, _ = decode_audio(src, target_sr=sr, channels=1)
        if dur <= 0.0:
            dur = round(len(arr) / max(sr, 1), 3)
        rms_db, peak_db = audio_stats_db(arr)

        aid = asset_id or self._next_id("sfx" if category not in ("music", "ambience", "narration") else category[:3])
        clean_name = name or re.sub(r"[_\-]+", " ", src.stem).strip().title()
        try:
            rel_or_abs = str(src.relative_to(settings.BASE_DIR)).replace("\\", "/")
        except ValueError:
            rel_or_abs = str(src).replace("\\", "/")

        meta = SFXMetadata(
            id=aid,
            name=clean_name,
            file_path=rel_or_abs,
            category=category,
            subcategory=subcategory,
            duration=dur,
            tags=list(dict.fromkeys([t.lower() for t in (tags or [category, subcategory]) if t])),
            mood=mood,
            recommended_volume=recommended_volume,
            fade_in=fade_in,
            fade_out=fade_out,
            reusable=reusable,
            sample_rate=sr,
            rms_db=rms_db,
            peak_db=peak_db,
        )
        self._catalog[aid] = meta
        if save:
            self.save_catalog()
        return meta

    def get_asset(self, asset_id: str) -> Optional[SFXMetadata]:
        return self._catalog.get(asset_id)

    def resolve_path(self, asset: SFXMetadata) -> Path:
        p = Path(asset.file_path)
        return p if p.is_absolute() else (settings.BASE_DIR / p).resolve()

    def list_assets(
        self,
        category: Optional[str] = None,
        mood: Optional[str] = None,
        tag: Optional[str] = None,
    ) -> List[SFXMetadata]:
        items = list(self._catalog.values())
        if category:
            items = [a for a in items if a.category.lower() == category.lower()]
        if mood:
            items = [a for a in items if a.mood.lower() == mood.lower()]
        if tag:
            tl = tag.lower()
            items = [a for a in items if any(tl in t.lower() for t in a.tags)]
        return sorted(items, key=lambda x: x.id)

    def search(self, query: str, category: Optional[str] = None, mood: Optional[str] = None) -> List[SFXMetadata]:
        """Search assets by keyword across id, name, category, subcategory, mood, and tags."""
        q = query.strip().lower()
        pool = self.list_assets(category=category, mood=mood)
        if not q:
            return pool
        terms = [t for t in re.split(r"[\s,;_]+", q) if t]
        scored: List[Tuple[int, SFXMetadata]] = []
        for asset in pool:
            haystack = " ".join([
                asset.id, asset.name, asset.category, asset.subcategory,
                asset.mood, " ".join(asset.tags),
            ]).lower()
            hits = sum(1 for t in terms if t in haystack)
            if hits > 0:
                scored.append((hits, asset))
        scored.sort(key=lambda x: (-x[0], x[1].id))
        return [a for _, a in scored]

    def remove_asset(self, asset_id: str, delete_file: bool = False) -> bool:
        meta = self._catalog.pop(asset_id, None)
        if not meta:
            return False
        for key in [k for k in self._audio_cache if k[0] == asset_id]:
            self._audio_cache.pop(key, None)
        if delete_file:
            self.resolve_path(meta).unlink(missing_ok=True)
        self.save_catalog()
        return True

    def load_audio(self, asset_id: str, sr: int = DEFAULT_SR, channels: int = 2) -> np.ndarray:
        """Lazy-load and LRU-cache decoded audio waveform for an asset."""
        key = (asset_id, sr, channels)
        if key in self._audio_cache:
            self._audio_cache.move_to_end(key)
            return self._audio_cache[key]

        meta = self._catalog.get(asset_id)
        if meta is None:
            raise KeyError(f"Asset '{asset_id}' not found in SFX catalog.")
        arr, _ = decode_audio(self.resolve_path(meta), target_sr=sr, channels=channels)
        self._audio_cache[key] = arr
        while len(self._audio_cache) > self.max_cached_clips:
            self._audio_cache.popitem(last=False)
        return arr

    def clear_cache(self) -> None:
        self._audio_cache.clear()

    def cache_size(self) -> int:
        return len(self._audio_cache)

    def scan_directory(self, classifier=None) -> List[SFXMetadata]:
        """Discover unregistered audio files under assets/audio/ and register them."""
        known_paths = {str(self.resolve_path(a)) for a in self._catalog.values()}
        added: List[SFXMetadata] = []
        for p in sorted(self.root_dir.rglob("*")):
            if not p.is_file() or p.suffix.lower() not in SUPPORTED_AUDIO_EXTS:
                continue
            rp = str(p.resolve())
            if rp in known_paths:
                continue
            rel_parts = p.relative_to(self.root_dir).parts
            folder_cat = rel_parts[1] if len(rel_parts) >= 3 and rel_parts[0] == "sfx" else rel_parts[0]
            if classifier is not None:
                info = classifier.classify(p, hint_category=folder_cat)
                meta = self.register_asset(
                    p,
                    category=info["category"],
                    subcategory=info["subcategory"],
                    tags=info["tags"],
                    mood=info["mood"],
                    recommended_volume=info["recommended_volume"],
                    fade_in=info["fade_in"],
                    fade_out=info["fade_out"],
                    save=False,
                )
            else:
                meta = self.register_asset(p, category=folder_cat, save=False)
            added.append(meta)
        if added:
            self.save_catalog()
        return added
