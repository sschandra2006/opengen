"""
Pydantic data models for the Universal AI Sound Effects Engine.
Shared across all 10 independent modules, REST API, CLI, and Studio UI.
"""
from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AudioLayer(str, Enum):
    DIALOGUE = "dialogue"
    MUSIC = "music"
    AMBIENCE = "ambience"
    ACTION_SFX = "action_sfx"
    TRANSITION_SFX = "transition_sfx"
    COMEDIC_DRAMATIC_SFX = "comedic_dramatic_sfx"


SFXCategory = Literal[
    "transitions", "funny", "cartoon", "impacts", "footsteps", "doors",
    "locks", "notifications", "digital", "suspense", "reveal", "magical",
    "environment", "objects", "reactions", "music", "ambience", "narration",
]


class SFXMetadata(BaseModel):
    id: str
    name: str
    file_path: str
    category: str = "objects"
    subcategory: str = "general"
    duration: float = 0.0
    tags: List[str] = Field(default_factory=list)
    mood: str = "neutral"
    recommended_volume: float = Field(default=0.65, ge=0.0, le=1.5)
    fade_in: float = Field(default=0.02, ge=0.0)
    fade_out: float = Field(default=0.10, ge=0.0)
    reusable: bool = True
    sample_rate: int = 48000
    rms_db: float = -18.0
    peak_db: float = -3.0


class ExtractedSFXEvent(BaseModel):
    event_id: str
    start_sec: float
    end_sec: float
    duration_sec: float
    peak_rms: float
    suggested_category: str = "cartoon"
    suggested_mood: str = "comedic"
    file_path: Optional[str] = None
    metadata: Optional[SFXMetadata] = None


class DetectedAction(BaseModel):
    action: str
    timestamp: float
    end_timestamp: Optional[float] = None
    confidence: float = Field(default=0.85, ge=0.0, le=1.0)
    category: str = "object"
    source: str = "visual_sampling"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SceneDescription(BaseModel):
    scene_id: int
    start: float
    end: float
    environment: str = "indoor_room"
    transition_type: str = "cut"
    camera_motion: str = "static"
    motion_score: float = 0.0
    actions: List[DetectedAction] = Field(default_factory=list)
    mood: str = "neutral"
    recommended_audio: List[str] = Field(default_factory=list)


class RelevanceBreakdown(BaseModel):
    visual_match: float = 0.0
    mood_match: float = 0.0
    timing_match: float = 0.0
    audio_clarity: float = 0.0
    repetition_penalty: float = 0.0


class SFXRecommendation(BaseModel):
    asset_id: str
    asset_name: str
    action: str
    timestamp: float
    duration: float
    scores: RelevanceBreakdown
    relevance_score: float
    layer: AudioLayer = AudioLayer.ACTION_SFX
    reason: str = ""
    manual_override: bool = False


class TimelinePlacement(BaseModel):
    placement_id: str
    asset_id: str
    file_path: str
    start_time: float
    end_time: float
    volume: float = Field(default=0.65, ge=0.0, le=1.5)
    fade_in: float = Field(default=0.02, ge=0.0)
    fade_out: float = Field(default=0.10, ge=0.0)
    priority: int = Field(default=2, ge=1, le=6)
    layer: AudioLayer = AudioLayer.ACTION_SFX
    reason: str = ""
    locked: bool = False

    @property
    def start_ms(self) -> int:
        return int(round(self.start_time * 1000))

    @property
    def end_ms(self) -> int:
        return int(round(self.end_time * 1000))


class AudioQualityReport(BaseModel):
    passed: bool
    video_path: str
    duration_sec: float
    original_duration_sec: float
    duration_delta_ms: float
    integrated_lufs: float
    true_peak_db: float
    lra_lu: float
    clipping_detected: bool
    dialogue_clarity_score: float
    bgm_balance_ok: bool
    excessive_overlaps: List[Dict[str, Any]] = Field(default_factory=list)
    unnecessary_silences: List[Dict[str, Any]] = Field(default_factory=list)
    transition_sync_issues: List[str] = Field(default_factory=list)
    visual_stream_preserved: bool = True
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
