"""
Engine 5: Motion Graphics Studio.
AI animated video ads, kinetic typography, 3D scenes, and dynamic reframe engine.
"""
from opengen.engines.motion.engine import MotionEngine
from opengen.engines.motion.adapter import MotionSubprocessAdapter
from opengen.engines.motion.ad_director import AdDirectorAgent
from opengen.engines.motion.ad_critic import AdCriticAgent
from opengen.engines.motion.footage_auditor import FootageAuditor
from opengen.engines.motion.smart_reframer import SmartReframer
from opengen.engines.motion.sound_designer import SoundDesigner
from opengen.engines.motion.templates import MotionTemplateRegistry
from opengen.engines.motion.geo_timeline import TripWindow, build_trip_manifest, curate_trip_photos, parse_timeline_trips
from opengen.engines.motion.fusion_comp_builder import build_fusion_photo_comp, build_resolve_fcpxml
from opengen.engines.motion.blender_scenes import build_qa_grid_sheet, run_blender_scene, scaffold_astra_workspace
from opengen.engines.motion.beat_sync import analyze_audio_onsets, build_multi_act_music_loop
from opengen.engines.motion.blender_travel_reel import (
    TravelReelSpec,
    TravelStopSpec,
    compile_travel_reel_bpy,
    run_travel_reel_blender,
)
from opengen.engines.motion.models import (
    MotionProjectIR,
    FootageAuditReport,
    ScoredMicroShot,
    AdCriticResult,
    FoleyCue
)

__all__ = [
    "MotionEngine",
    "MotionSubprocessAdapter",
    "AdDirectorAgent",
    "AdCriticAgent",
    "FootageAuditor",
    "SmartReframer",
    "SoundDesigner",
    "MotionTemplateRegistry",
    "MotionProjectIR",
    "FootageAuditReport",
    "ScoredMicroShot",
    "AdCriticResult",
    "FoleyCue",
]
