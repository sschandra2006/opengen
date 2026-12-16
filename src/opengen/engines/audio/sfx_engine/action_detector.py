"""
Module E: Action Detection Engine.
Maps visual motion peaks, scene transitions, and narrative/transcript cues into
structured Character, Object, Digital, and Emotional DetectedAction events with
frame-level timestamp refinement.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from opengen.engines.audio.sfx_engine.models import DetectedAction, SceneDescription

# Keyword -> (action_name, category, mood_hint, recommended_audio_tags)
_ACTION_PATTERNS: List[Tuple[str, str, str, str, List[str]]] = [
    # Character actions
    (r"\b(walk|walking|walked|stride|stroll)\b", "walking", "character", "neutral", ["footsteps"]),
    (r"\b(run|running|ran|sprint|dash)\b", "running", "character", "energetic", ["footsteps"]),
    (r"\b(jump|jumping|leaped|hop)\b", "jumping", "character", "energetic", ["cartoon", "footsteps"]),
    (r"\b(fall|falling|launched|tumble|ejected|kicked out)\b", "falling", "character", "comedic", ["cartoon", "impacts"]),
    (r"\b(turn|turned|spin|whip)\b", "turning_quickly", "character", "energetic", ["transitions"]),
    # Object actions
    (r"\b(automatic door|sliding door|held the door|door open|opened)\b", "door_opening", "object", "neutral", ["doors"]),
    (r"\b(door close|shut the door|closed behind)\b", "door_closing", "object", "tense", ["doors"]),
    (r"\b(lock|locked|locks you|padlock|deadbolt|gate)\b", "locking", "object", "tense", ["locks"]),
    (r"\b(receipt|printed)\b", "receipt_printing", "object", "neutral", ["objects"]),
    (r"\b(handed|paper|notes|pass history)\b", "paper_handling", "object", "neutral", ["objects"]),
    (r"\b(drop|dropped)\b", "object_dropping", "object", "dramatic", ["impacts"]),
    # Digital actions
    (r"\b(courtesy score|score of|ten million|points)\b", "score_appearing", "digital", "positive", ["notifications", "digital"]),
    (r"\b(drops straight to zero|drops to zero|negative nine hundred|negative 900|blacklisted)\b", "negative_score", "digital", "negative", ["digital", "impacts"]),
    (r"\b(checked|history|noticed|clue)\b", "new_information", "digital", "suspense", ["notifications", "suspense"]),
    (r"\b(scan|scanning|checkout|register)\b", "scanning", "digital", "neutral", ["digital", "objects"]),
    (r"\b(loading|processing)\b", "loading", "digital", "neutral", ["digital"]),
    # Emotional actions
    (r"\b(yelled|screamed|shocked|what\?!|report my score)\b", "surprise", "emotional", "dramatic", ["reactions", "impacts"]),
    (r"\b(discovered|realized|million)\b", "discovery", "emotional", "magical", ["reveal", "magical"]),
    (r"\b(until|every morning|thought he found)\b", "suspense", "emotional", "suspense", ["suspense"]),
    (r"\b(donut|sweetie|grandma smiled|smiled)\b", "final_punchline", "emotional", "comedic", ["comedic", "funny", "reveal"]),
    (r"\b(still waiting outside)\b", "comedy", "emotional", "comedic", ["cartoon", "funny"]),
]

_ENVIRONMENT_KEYWORDS: List[Tuple[str, str]] = [
    (r"\b(space|earth|world|orbit)\b", "space_cosmos"),
    (r"\b(bakery|donut|pastry|seniors)\b", "bakery_interior"),
    (r"\b(supermarket|checkout|receipt|kevin|gate)\b", "supermarket_checkout"),
    (r"\b(hallway|home|living room|front door)\b", "indoor_room"),
    (r"\b(street|outside|crosswalk|sidewalk)\b", "outdoor_street"),
]


class ActionDetectionEngine:
    """Detects semantic actions and refines timestamps to motion/cut boundaries."""

    @staticmethod
    def _refine_timestamp_to_motion(
        approx_t: float,
        window_start: float,
        window_end: float,
        motion_events: List[Tuple[float, float]],
    ) -> float:
        local = [(t, m) for t, m in motion_events if window_start <= t <= window_end]
        if not local:
            return round(approx_t, 3)
        # Snap to highest motion impulse near approx_t (within +-1.2s)
        near = [(t, m) for t, m in local if abs(t - approx_t) <= 1.2]
        if near:
            best_t, best_m = max(near, key=lambda x: x[1])
            if best_m > 0.018:
                return round(best_t, 3)
        return round(approx_t, 3)

    def detect_actions(
        self,
        analysis: Dict[str, Any],
        transcript_segments: Optional[List[Dict[str, Any]]] = None,
    ) -> List[SceneDescription]:
        """
        Populate each SceneDescription with detected Character/Object/Digital/Emotional
        actions and refined environments + moods.
        """
        scenes: List[SceneDescription] = [
            s.model_copy(deep=True) for s in analysis.get("scenes", [])
        ]
        motion_events: List[Tuple[float, float]] = analysis.get("motion_events", [])
        segments = transcript_segments or []

        # Also harvest storyboard beats if no external transcript_segments provided
        if not segments and analysis.get("storyboard_beats"):
            cur = 0.0
            total_dur = float(analysis.get("duration", 0.0))
            beats = analysis["storyboard_beats"]
            avg_beat = total_dur / max(len(beats), 1)
            for b in beats:
                segments.append({
                    "start": cur,
                    "end": cur + avg_beat,
                    "text": b.get("text", ""),
                    "place_id": b.get("place_id", ""),
                    "expression": b.get("expression", ""),
                })
                cur += avg_beat

        for sc in scenes:
            sc_actions: List[DetectedAction] = []
            rec_tags: List[str] = [sc.environment]

            # Match transcript / storyboard segments overlapping this scene
            overlapping_segs = [
                seg for seg in segments
                if float(seg.get("end", 0.0)) > sc.start and float(seg.get("start", 0.0)) < sc.end
            ]

            for seg in overlapping_segs:
                txt = str(seg.get("text", ""))
                seg_s = float(seg.get("start", sc.start))
                seg_e = float(seg.get("end", sc.end))
                seg_mid = (seg_s + seg_e) * 0.5

                # Refine environment only if segment center lies in this scene
                if sc.start <= seg_mid < sc.end or (sc == scenes[-1] and seg_mid <= sc.end):
                    place_txt = f"{seg.get('place_id', '')} {txt}".lower()
                    for pat, env_name in _ENVIRONMENT_KEYWORDS:
                        if re.search(pat, place_txt):
                            sc.environment = env_name
                            break

                for pat, act_name, cat, mood_h, tags in _ACTION_PATTERNS:
                    m = re.search(pat, txt.lower())
                    if m:
                        frac = m.start() / max(len(txt), 1)
                        approx_t = seg_s + frac * (seg_e - seg_s)
                        # Assign action strictly to the owning scene to avoid boundary duplicates
                        if not (sc.start <= approx_t < sc.end or (sc == scenes[-1] and abs(approx_t - sc.end) < 0.05)):
                            continue
                        refined_t = self._refine_timestamp_to_motion(approx_t, sc.start, sc.end, motion_events)
                        sc_actions.append(
                            DetectedAction(
                                action=act_name,
                                timestamp=refined_t,
                                end_timestamp=round(min(sc.end, refined_t + 0.9), 3),
                                confidence=0.92,
                                category=cat,
                                source="transcript+motion",
                                metadata={"phrase": m.group(0), "mood_hint": mood_h},
                            )
                        )
                        if mood_h in ("comedic", "dramatic", "suspense", "magical"):
                            sc.mood = mood_h
                        rec_tags.extend(tags)

            # Visual-only fallback if no transcript matched in this scene
            if not sc_actions and sc.motion_score > 0.035:
                t_peak = self._refine_timestamp_to_motion(
                    (sc.start + sc.end) * 0.5, sc.start, sc.end, motion_events
                )
                sc_actions.append(
                    DetectedAction(
                        action="visual_movement",
                        timestamp=t_peak,
                        confidence=0.72,
                        category="character",
                        source="visual_sampling",
                    )
                )

            # Deduplicate same action within 0.8s in the same scene
            deduped: List[DetectedAction] = []
            for act in sorted(sc_actions, key=lambda a: a.timestamp):
                if any(d.action == act.action and abs(d.timestamp - act.timestamp) < 0.8 for d in deduped):
                    continue
                deduped.append(act)

            sc.actions = deduped
            sc.recommended_audio = list(dict.fromkeys(rec_tags))

        return scenes
