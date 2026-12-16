"""
Module F: Action-to-SFX Recommendation & Intelligence Engine.
Maps detected actions to library assets, scores relevance across 5 criteria
(visual_match, mood_match, timing_match, audio_clarity, repetition_penalty),
throttles audio density, and supports manual overrides.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple

from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.models import (
    AudioLayer,
    DetectedAction,
    RelevanceBreakdown,
    SFXMetadata,
    SFXRecommendation,
    SceneDescription,
)

# Canonical Action -> (preferred categories/keywords, target AudioLayer, default relevance boost)
ACTION_SFX_MAP: Dict[str, Tuple[List[str], AudioLayer, float]] = {
    # Character actions
    "walking": (["footsteps", "footstep", "step"], AudioLayer.ACTION_SFX, 0.85),
    "running": (["footsteps", "fast", "step"], AudioLayer.ACTION_SFX, 0.88),
    "jumping": (["cartoon", "boing", "footsteps"], AudioLayer.ACTION_SFX, 0.88),
    "falling": (["cartoon", "slap", "impact", "boing"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.94),
    "turning_quickly": (["transitions", "whoosh"], AudioLayer.TRANSITION_SFX, 0.78),
    "visual_movement": (["footsteps", "whoosh"], AudioLayer.ACTION_SFX, 0.60),
    # Object actions
    "door_opening": (["doors", "door", "bell", "shop_bell"], AudioLayer.ACTION_SFX, 0.92),
    "door_closing": (["doors", "door", "thud"], AudioLayer.ACTION_SFX, 0.92),
    "locking": (["locks", "lock", "gate", "deadbolt"], AudioLayer.ACTION_SFX, 0.95),
    "receipt_printing": (["objects", "receipt", "printer"], AudioLayer.ACTION_SFX, 0.95),
    "paper_handling": (["objects", "paper", "receipt"], AudioLayer.ACTION_SFX, 0.85),
    "object_dropping": (["impacts", "thud", "impact"], AudioLayer.ACTION_SFX, 0.86),
    # Digital actions
    "score_appearing": (["notifications", "digital", "chime", "ding"], AudioLayer.ACTION_SFX, 0.92),
    "negative_score": (["digital", "negative", "error", "buzzer"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.96),
    "new_information": (["notifications", "ding", "chime"], AudioLayer.ACTION_SFX, 0.88),
    "scanning": (["digital", "scanner", "beep"], AudioLayer.ACTION_SFX, 0.88),
    "loading": (["digital", "ui"], AudioLayer.ACTION_SFX, 0.76),
    # Emotional actions
    "surprise": (["reactions", "impacts", "sub_drop", "shock"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.93),
    "discovery": (["reveal", "magical", "sparkle", "fanfare"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.95),
    "suspense": (["suspense", "riser", "rise"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.89),
    "comedy": (["cartoon", "funny", "boing", "pop"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.90),
    "final_punchline": (["funny", "cartoon", "pluck", "sting", "reveal"], AudioLayer.COMEDIC_DRAMATIC_SFX, 0.97),
}


class SFXRecommendationEngine:
    """Evaluates relevance and selects context-aware SFX without over-stacking."""

    def __init__(
        self,
        asset_manager: Optional[SFXAssetManager] = None,
        relevance_threshold: float = 0.62,
        min_sfx_spacing_sec: float = 0.75,
        repetition_cooldown_sec: float = 8.0,
    ):
        self.asset_manager = asset_manager or SFXAssetManager()
        self.relevance_threshold = relevance_threshold
        self.min_sfx_spacing_sec = min_sfx_spacing_sec
        self.repetition_cooldown_sec = repetition_cooldown_sec

    @staticmethod
    def _is_dialogue_active(t: float, dialogue_intervals: List[Tuple[float, float]]) -> bool:
        return any(s <= t <= e for s, e in dialogue_intervals)

    def _find_best_asset(
        self,
        keywords: List[str],
        scene_mood: str,
        excluded_ids: Set[str],
    ) -> Optional[SFXMetadata]:
        candidates: List[SFXMetadata] = []
        for kw in keywords:
            for asset in self.asset_manager.search(kw):
                if asset.id not in excluded_ids and asset not in candidates:
                    candidates.append(asset)
        if not candidates:
            return None
        # Prefer exact mood match and category match
        def score_cand(a: SFXMetadata) -> Tuple[int, int, float]:
            cat_hit = 1 if a.category in keywords else 0
            mood_hit = 1 if a.mood == scene_mood else 0
            kw_hits = sum(1 for k in keywords if k in a.tags or k in a.name.lower() or k == a.category)
            return (cat_hit, mood_hit, float(kw_hits))

        candidates.sort(key=score_cand, reverse=True)
        return candidates[0]

    def score_candidate(
        self,
        action: DetectedAction,
        asset: SFXMetadata,
        scene: SceneDescription,
        dialogue_intervals: List[Tuple[float, float]],
        recent_uses: Dict[str, float],
        last_sfx_time: float,
    ) -> Tuple[float, RelevanceBreakdown]:
        """Compute the 5-factor relevance breakdown and aggregate score [0, 1]."""
        keywords, _, base_match = ACTION_SFX_MAP.get(
            action.action, ([action.category], AudioLayer.ACTION_SFX, 0.72)
        )
        visual_match = min(1.0, base_match * action.confidence)

        # Mood compatibility
        if asset.mood == scene.mood or asset.mood == "neutral":
            mood_match = 0.94
        elif {asset.mood, scene.mood} <= {"comedic", "playful", "positive", "magical"}:
            mood_match = 0.84
        elif {asset.mood, scene.mood} <= {"dramatic", "suspense", "tense", "negative"}:
            mood_match = 0.86
        else:
            mood_match = 0.60

        # Timing & spacing check
        gap_since_last = action.timestamp - last_sfx_time
        timing_match = 0.98 if gap_since_last >= self.min_sfx_spacing_sec else 0.45

        # Dialogue clarity check (longer/louder SFX during active speech gets penalized)
        in_speech = self._is_dialogue_active(action.timestamp, dialogue_intervals)
        if not in_speech:
            audio_clarity = 0.96
        elif asset.duration <= 1.2:
            audio_clarity = 0.82
        else:
            audio_clarity = 0.58

        # Repetition penalty
        last_used = recent_uses.get(asset.id, -999.0)
        rep_pen = 0.35 if (action.timestamp - last_used) < self.repetition_cooldown_sec else 0.0

        breakdown = RelevanceBreakdown(
            visual_match=round(visual_match, 3),
            mood_match=round(mood_match, 3),
            timing_match=round(timing_match, 3),
            audio_clarity=round(audio_clarity, 3),
            repetition_penalty=round(rep_pen, 3),
        )
        total = max(
            0.0,
            min(
                1.0,
                0.35 * visual_match
                + 0.25 * mood_match
                + 0.20 * timing_match
                + 0.20 * audio_clarity
                - rep_pen,
            ),
        )
        return round(total, 3), breakdown

    def recommend_for_scenes(
        self,
        scenes: List[SceneDescription],
        dialogue_intervals: Optional[List[Tuple[float, float]]] = None,
        manual_overrides: Optional[Dict[str, str]] = None,
        excluded_asset_ids: Optional[Set[str]] = None,
    ) -> List[SFXRecommendation]:
        """
        Recommend high-relevance SFX across scenes while respecting density and clarity.
        manual_overrides maps action_name -> asset_id.
        """
        dialogue_intervals = dialogue_intervals or []
        overrides = manual_overrides or {}
        excluded = set(excluded_asset_ids or set())

        recommendations: List[SFXRecommendation] = []
        recent_uses: Dict[str, float] = {}
        last_sfx_time = -99.0

        for scene in scenes:
            for action in scene.actions:
                override_id = overrides.get(action.action)
                asset: Optional[SFXMetadata] = None
                is_override = False
                if override_id:
                    asset = self.asset_manager.get_asset(override_id)
                    is_override = asset is not None

                keywords, layer, _ = ACTION_SFX_MAP.get(
                    action.action, ([action.category], AudioLayer.ACTION_SFX, 0.72)
                )
                if asset is None:
                    asset = self._find_best_asset(keywords, scene.mood, excluded)
                if asset is None:
                    continue

                score, breakdown = self.score_candidate(
                    action=action,
                    asset=asset,
                    scene=scene,
                    dialogue_intervals=dialogue_intervals,
                    recent_uses=recent_uses,
                    last_sfx_time=last_sfx_time,
                )

                if not is_override and score < self.relevance_threshold:
                    continue

                recommendations.append(
                    SFXRecommendation(
                        asset_id=asset.id,
                        asset_name=asset.name,
                        action=action.action,
                        timestamp=action.timestamp,
                        duration=asset.duration,
                        scores=breakdown,
                        relevance_score=1.0 if is_override else score,
                        layer=layer,
                        reason=f"{action.action.replace('_', ' ').title()} in {scene.environment}",
                        manual_override=is_override,
                    )
                )
                recent_uses[asset.id] = action.timestamp
                last_sfx_time = action.timestamp

        return recommendations
