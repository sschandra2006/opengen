"""
Module C: Deterministic SFX Classification Engine.
Analyzes acoustic features (duration, spectral centroid, zero-crossing rate,
crest factor, pitch slope) + filename/folder hints, and caches results on disk.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from opengen.config import settings
from opengen.engines.audio.sfx_engine._audio_io import DEFAULT_SR, decode_audio

KEYWORD_RULES: List[TupleRule] if False else None  # type-free static list below
_SEMANTIC_RULES = [
    (["whoosh", "swish", "swoosh", "transition", "swipe"], "transitions", "whoosh", "energetic", 0.45),
    (["slap", "punch", "hit", "crash", "slam", "thud", "impact"], "impacts", "hit", "dramatic", 0.65),
    (["boom", "sub_drop", "drop", "bass"], "impacts", "sub_boom", "dramatic", 0.62),
    (["boing", "cartoon", "squeak", "pop", "bonk", "scratch", "record"], "cartoon", "comedy", "comedic", 0.60),
    (["fahh", "funny", "chalo", "laugh", "meme", "shout", "scream", "wow"], "funny", "reaction", "comedic", 0.62),
    (["footstep", "step", "walk", "run", "tile", "wood", "pavement"], "footsteps", "step", "neutral", 0.42),
    (["door", "sliding"], "doors", "door", "neutral", 0.55),
    (["lock", "padlock", "deadbolt", "gate", "latch"], "locks", "mechanical", "tense", 0.58),
    (["bell", "ding", "chime", "ping", "alert", "notify", "notification"], "notifications", "chime", "positive", 0.50),
    (["error", "negative", "buzzer", "fail", "scanner", "beep", "digital", "ui", "pluck"], "digital", "ui", "comedic", 0.52),
    (["rise", "riser", "suspense", "tension"], "suspense", "riser", "suspense", 0.45),
    (["fanfare", "reveal", "orchestral", "royal", "discovery"], "reveal", "fanfare", "epic", 0.58),
    (["sparkle", "magic", "shimmer", "fairy", "glimmer"], "magical", "shimmer", "magical", 0.50),
    (["receipt", "printer", "paper", "tear", "rustle", "cash", "register"], "objects", "retail", "neutral", 0.55),
    (["bakery", "supermarket", "outdoor", "room_tone", "space", "ambience", "crowd"], "ambience", "environment", "neutral", 0.25),
]


class SFXClassificationEngine:
    """Fast acoustic + semantic classifier with persistent file-hash caching."""

    def __init__(self, cache_path: Optional[Path] = None):
        self.cache_path = Path(cache_path or (settings.SFX_DIR / ".classification_cache.json"))
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, Dict[str, Any]] = self._load_cache()

    def _load_cache(self) -> Dict[str, Dict[str, Any]]:
        if self.cache_path.exists():
            try:
                return json.loads(self.cache_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_cache(self) -> None:
        self.cache_path.write_text(json.dumps(self._cache, indent=2), encoding="utf-8")

    @staticmethod
    def _file_fingerprint(path: Path) -> str:
        st = path.stat()
        raw = f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:20]

    @staticmethod
    def _acoustic_features(arr: np.ndarray, sr: int) -> Dict[str, float]:
        dur = len(arr) / max(sr, 1)
        if len(arr) < 16:
            return {"duration": dur, "centroid_hz": 1000.0, "zcr": 0.1, "crest": 1.0, "energy_slope": 0.0}

        peak = float(np.max(np.abs(arr)))
        rms = float(np.sqrt(np.mean(arr ** 2))) + 1e-6
        crest = peak / rms
        zcr = float(np.mean(np.abs(np.diff(np.signbit(arr)))))

        # FFT on up to 2.0s slice for speed
        slice_arr = arr[: min(len(arr), sr * 2)]
        mag = np.abs(np.fft.rfft(slice_arr * np.hanning(len(slice_arr))))
        freqs = np.fft.rfftfreq(len(slice_arr), 1.0 / sr)
        centroid = float(np.sum(freqs * mag) / (np.sum(mag) + 1e-6))

        half = len(arr) // 2
        e1 = float(np.mean(arr[:half] ** 2))
        e2 = float(np.mean(arr[half:] ** 2))
        slope = (e2 - e1) / (e1 + e2 + 1e-9)
        return {
            "duration": round(dur, 3),
            "centroid_hz": round(centroid, 1),
            "zcr": round(zcr, 4),
            "crest": round(crest, 2),
            "energy_slope": round(slope, 3),
        }

    def classify(
        self,
        file_path: Path | str,
        hint_category: Optional[str] = None,
        use_cache: bool = True,
    ) -> Dict[str, Any]:
        """Classify an audio file into category, subcategory, mood, tags, and mix defaults."""
        p = Path(file_path)
        fp = self._file_fingerprint(p)
        if use_cache and fp in self._cache:
            return self._cache[fp]

        arr, sr = decode_audio(p, target_sr=DEFAULT_SR, channels=1)
        feats = self._acoustic_features(arr, sr)
        stem_lower = p.stem.lower()

        matched = None
        for keywords, cat, sub, mood, vol in _SEMANTIC_RULES:
            if any(k in stem_lower for k in keywords):
                matched = (cat, sub, mood, vol)
                break

        if matched:
            cat, sub, mood, vol = matched
        elif hint_category and hint_category not in ("sfx", "objects"):
            cat, sub, mood, vol = hint_category, "general", "neutral", 0.55
        else:
            # Pure acoustic fallback classification
            dur = feats["duration"]
            cent = feats["centroid_hz"]
            crest = feats["crest"]
            slope = feats["energy_slope"]
            zcr = feats["zcr"]

            if dur >= 4.0 and crest < 4.5:
                cat, sub, mood, vol = "ambience", "environment", "neutral", 0.25
            elif slope > 0.25 and dur >= 0.9:
                cat, sub, mood, vol = "suspense", "riser", "suspense", 0.45
            elif zcr > 0.16 and dur <= 1.2:
                cat, sub, mood, vol = "transitions", "whoosh", "energetic", 0.45
            elif crest >= 5.0 and cent < 650:
                cat, sub, mood, vol = "impacts", "sub_hit", "dramatic", 0.65
            elif crest >= 4.5 and cent >= 1500:
                cat, sub, mood, vol = "cartoon", "impact", "comedic", 0.62
            elif cent >= 1800 and dur <= 1.5:
                cat, sub, mood, vol = "notifications", "chime", "positive", 0.50
            else:
                cat, sub, mood, vol = "objects", "foley", "neutral", 0.55

        tags = [cat, sub, mood]
        for token in stem_lower.replace("-", "_").split("_"):
            if len(token) >= 3 and not token.isdigit():
                tags.append(token)

        result = {
            "category": cat,
            "subcategory": sub,
            "mood": mood,
            "tags": list(dict.fromkeys(tags)),
            "recommended_volume": vol,
            "fade_in": 0.02 if cat != "ambience" else 0.30,
            "fade_out": 0.12 if cat != "ambience" else 0.40,
            "features": feats,
        }
        self._cache[fp] = result
        self._save_cache()
        return result
