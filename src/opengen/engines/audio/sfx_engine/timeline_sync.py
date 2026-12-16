"""
Module H: Timeline Synchronization Engine.
Schedules, de-conflicts, frame-snaps, and manages edits across all 6 audio layers
using millisecond precision.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.models import AudioLayer, SFXRecommendation, TimelinePlacement

LAYER_PRIORITY: Dict[AudioLayer, int] = {
    AudioLayer.DIALOGUE: 1,
    AudioLayer.COMEDIC_DRAMATIC_SFX: 2,
    AudioLayer.ACTION_SFX: 3,
    AudioLayer.TRANSITION_SFX: 4,
    AudioLayer.MUSIC: 5,
    AudioLayer.AMBIENCE: 6,
}


class TimelineSynchronizationEngine:
    """Millisecond & frame-accurate 6-layer audio timeline coordinator."""

    def __init__(
        self,
        total_duration: float,
        fps: float = 60.0,
        max_concurrent_sfx: int = 2,
    ):
        self.total_duration = max(0.1, float(total_duration))
        self.fps = max(1.0, float(fps))
        self.max_concurrent_sfx = max(1, max_concurrent_sfx)
        self.placements: List[TimelinePlacement] = []

    def snap_to_frame(self, time_sec: float) -> float:
        frame = round(time_sec * self.fps)
        return round(max(0.0, min(self.total_duration, frame / self.fps)), 4)

    def build_from_recommendations(
        self,
        recommendations: List[SFXRecommendation],
        transitions: List[TimelinePlacement],
        ambience_beds: Optional[List[TimelinePlacement]] = None,
        dialogue_intervals: Optional[List[Tuple[float, float]]] = None,
        dialogue_path: Optional[str] = None,
        music_path: Optional[str] = None,
        asset_manager: Optional[SFXAssetManager] = None,
        comedic_pauses: Optional[List[Tuple[float, float]]] = None,
    ) -> List[TimelinePlacement]:
        """Synchronize all 6 layers, preventing pre-action triggers and excess stacking."""
        mgr = asset_manager or SFXAssetManager()
        dialogue_intervals = dialogue_intervals or []
        placements: List[TimelinePlacement] = []

        if dialogue_path:
            placements.append(
                TimelinePlacement(
                    placement_id="layer_dialogue",
                    asset_id="dialogue_master",
                    file_path=dialogue_path,
                    start_time=0.0,
                    end_time=round(self.total_duration, 3),
                    volume=1.0,
                    fade_in=0.0,
                    fade_out=0.0,
                    priority=1,
                    layer=AudioLayer.DIALOGUE,
                    reason="Primary dialogue / narration track",
                    locked=True,
                )
            )

        if music_path:
            placements.append(
                TimelinePlacement(
                    placement_id="layer_music",
                    asset_id="music_bed",
                    file_path=music_path,
                    start_time=0.0,
                    end_time=round(self.total_duration, 3),
                    volume=0.20,
                    fade_in=0.60,
                    fade_out=1.20,
                    priority=5,
                    layer=AudioLayer.MUSIC,
                    reason="Auto-ducked background music",
                )
            )

        if ambience_beds:
            placements.extend(ambience_beds)

        # Add selective transitions
        tr_items: List[TimelinePlacement] = []
        for tr in transitions:
            t0 = self.snap_to_frame(tr.start_time)
            t1 = round(min(self.total_duration, t0 + max(0.1, tr.end_time - tr.start_time)), 3)
            tr_p = tr.model_copy(update={"start_time": t0, "end_time": t1})
            tr_items.append(tr_p)
            placements.append(tr_p)

        # Schedule action & comedic/dramatic SFX without pre-action firing or heavy stacking
        sfx_items: List[TimelinePlacement] = []
        for idx, rec in enumerate(sorted(recommendations, key=lambda r: (-r.relevance_score, r.timestamp)), 1):
            meta = mgr.get_asset(rec.asset_id)
            if not meta:
                continue

            # Never allow SFX to fire before the visual event timestamp
            t0 = self.snap_to_frame(max(0.0, rec.timestamp))
            dur = max(0.1, min(rec.duration or meta.duration, self.total_duration - t0))
            t1 = round(min(self.total_duration, t0 + dur), 3)

            # Check stacking density across all foreground SFX layers (4, 5, 6)
            concurrent = [
                p for p in (sfx_items + tr_items)
                if p.start_ms < int(round(t1 * 1000)) and p.end_ms > int(round(t0 * 1000))
            ]
            if len(concurrent) >= self.max_concurrent_sfx and not rec.manual_override:
                continue

            # Gently reduce volume when dialogue is actively speaking at t0
            in_speech = any(s <= t0 <= e for s, e in dialogue_intervals)
            vol = meta.recommended_volume * (0.78 if in_speech else 1.0)

            sfx_items.append(
                TimelinePlacement(
                    placement_id=f"sfx_p_{idx:03d}",
                    asset_id=meta.id,
                    file_path=meta.file_path,
                    start_time=t0,
                    end_time=t1,
                    volume=round(vol, 3),
                    fade_in=meta.fade_in,
                    fade_out=meta.fade_out,
                    priority=LAYER_PRIORITY[rec.layer],
                    layer=rec.layer,
                    reason=rec.reason,
                )
            )

        placements.extend(sorted(sfx_items, key=lambda p: p.start_time))
        self.placements = placements
        return self.placements

    def add_placement(self, placement: TimelinePlacement) -> TimelinePlacement:
        p = placement.model_copy(update={"start_time": self.snap_to_frame(placement.start_time)})
        self.placements.append(p)
        return p

    def update_placement(
        self,
        placement_id: str,
        start_time: Optional[float] = None,
        volume: Optional[float] = None,
        fade_in: Optional[float] = None,
        fade_out: Optional[float] = None,
    ) -> Optional[TimelinePlacement]:
        for i, p in enumerate(self.placements):
            if p.placement_id == placement_id:
                dur = max(0.05, p.end_time - p.start_time)
                new_start = self.snap_to_frame(start_time) if start_time is not None else p.start_time
                new_end = round(min(self.total_duration, new_start + dur), 3)
                updated = p.model_copy(
                    update={
                        "start_time": new_start,
                        "end_time": new_end,
                        "volume": volume if volume is not None else p.volume,
                        "fade_in": fade_in if fade_in is not None else p.fade_in,
                        "fade_out": fade_out if fade_out is not None else p.fade_out,
                    }
                )
                self.placements[i] = updated
                return updated
        return None

    def remove_placement(self, placement_id: str) -> bool:
        before = len(self.placements)
        self.placements = [p for p in self.placements if p.placement_id != placement_id]
        return len(self.placements) < before

    def layer_summary(self) -> Dict[str, List[Dict]]:
        grouped: Dict[str, List[Dict]] = {layer.value: [] for layer in AudioLayer}
        for p in sorted(self.placements, key=lambda x: x.start_time):
            grouped[p.layer.value].append(p.model_dump())
        return grouped

    def save_json(self, path: Path | str) -> Path:
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "total_duration": self.total_duration,
            "fps": self.fps,
            "placements": [p.model_dump() for p in self.placements],
        }
        out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out

    @classmethod
    def load_json(cls, path: Path | str) -> "TimelineSynchronizationEngine":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        eng = cls(total_duration=data["total_duration"], fps=data.get("fps", 60.0))
        eng.placements = [TimelinePlacement.model_validate(item) for item in data.get("placements", [])]
        return eng
