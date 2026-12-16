"""
Universal AI Sound Effects Engine for ContentAI.
Exposes all 10 independent modules plus the unified UniversalSoundEngine pipeline.
"""
from opengen.engines.audio.sfx_engine.models import (
    AudioLayer,
    AudioQualityReport,
    DetectedAction,
    ExtractedSFXEvent,
    RelevanceBreakdown,
    SFXMetadata,
    SFXRecommendation,
    SceneDescription,
    TimelinePlacement,
)
from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.extractor import SFXExtractionEngine
from opengen.engines.audio.sfx_engine.classifier import SFXClassificationEngine
from opengen.engines.audio.sfx_engine.scene_understanding import SceneUnderstandingEngine
from opengen.engines.audio.sfx_engine.action_detector import ActionDetectionEngine
from opengen.engines.audio.sfx_engine.recommender import SFXRecommendationEngine
from opengen.engines.audio.sfx_engine.transition_engine import TransitionSoundEngine
from opengen.engines.audio.sfx_engine.timeline_sync import TimelineSynchronizationEngine
from opengen.engines.audio.sfx_engine.mixer import AudioMixingEngine
from opengen.engines.audio.sfx_engine.qc import AudioQualityControlEngine
from opengen.engines.audio.sfx_engine.pipeline import UniversalSoundEngine

__all__ = [
    "AudioLayer",
    "AudioQualityReport",
    "DetectedAction",
    "ExtractedSFXEvent",
    "RelevanceBreakdown",
    "SFXMetadata",
    "SFXRecommendation",
    "SceneDescription",
    "TimelinePlacement",
    "SFXAssetManager",
    "SFXExtractionEngine",
    "SFXClassificationEngine",
    "SceneUnderstandingEngine",
    "ActionDetectionEngine",
    "SFXRecommendationEngine",
    "TransitionSoundEngine",
    "TimelineSynchronizationEngine",
    "AudioMixingEngine",
    "AudioQualityControlEngine",
    "UniversalSoundEngine",
]
