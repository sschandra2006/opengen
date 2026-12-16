"""
Universal AI Sound Effects Engine — Orchestration Pipeline.
Integrates Modules A-J into a single reusable engine supporting single-video
enhancement, audio-only regeneration from edited timelines, async processing,
and batch video sound-design rendering.
"""
from __future__ import annotations

import asyncio
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from opengen.config import settings
from opengen.engines.audio.sfx_engine._audio_io import DEFAULT_SR, apply_fades, decode_audio, write_wav_pcm16
from opengen.engines.audio.sfx_engine.action_detector import ActionDetectionEngine
from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.classifier import SFXClassificationEngine
from opengen.engines.audio.sfx_engine.extractor import SFXExtractionEngine
from opengen.engines.audio.sfx_engine.mixer import AudioMixingEngine
from opengen.engines.audio.sfx_engine.models import (
    AudioLayer,
    AudioQualityReport,
    SceneDescription,
    TimelinePlacement,
)
from opengen.engines.audio.sfx_engine.qc import AudioQualityControlEngine
from opengen.engines.audio.sfx_engine.recommender import SFXRecommendationEngine
from opengen.engines.audio.sfx_engine.scene_understanding import SceneUnderstandingEngine
from opengen.engines.audio.sfx_engine.timeline_sync import TimelineSynchronizationEngine
from opengen.engines.audio.sfx_engine.transition_engine import TransitionSoundEngine


def _synth_essential_foley(mgr: SFXAssetManager) -> None:
    """Seed missing procedural foley & ambience assets into assets/audio/ using pure NumPy."""
    sr = DEFAULT_SR
    rng = np.random.default_rng(42)

    def _save_if_missing(sub: str, fname: str, mono: np.ndarray, cat: str, subcat: str, mood: str, vol: float, tags: List[str]) -> None:
        dest = (mgr.ambience_dir if cat == "ambience" else mgr.sfx_dir / sub) / fname
        if not dest.exists():
            stereo = np.stack([mono, mono], axis=1).astype(np.float32)
            write_wav_pcm16(dest, stereo, sr=sr)
        if not any(mgr.resolve_path(a) == dest.resolve() for a in mgr.list_assets()):
            mgr.register_asset(
                dest, category=cat, subcategory=subcat, mood=mood,
                recommended_volume=vol, tags=tags, save=False,
            )

    # 1. Footsteps (tile / wood)
    t_f = np.linspace(0, 0.14, int(0.14 * sr), endpoint=False, dtype=np.float32)
    step = np.sin(2 * np.pi * 135 * np.exp(-16 * t_f) * t_f) * np.exp(-34 * t_f) * 0.7
    step += rng.standard_normal(len(t_f)).astype(np.float32) * np.exp(-52 * t_f) * 0.3
    _save_if_missing("footsteps", "footstep_tile.wav", apply_fades(step, sr, 0.004, 0.02), "footsteps", "tile", "neutral", 0.35, ["footsteps", "walking", "step"])

    # 2. Automatic door open + lock
    t_d = np.linspace(0, 0.9, int(0.9 * sr), endpoint=False, dtype=np.float32)
    door = np.sin(2 * np.pi * (240 + 80 * t_d) * t_d) * np.exp(-((t_d - 0.35) ** 2) / (2 * 0.18 ** 2)) * 0.5
    _save_if_missing("doors", "auto_door_open.wav", apply_fades(door, sr, 0.01, 0.08), "doors", "automatic", "neutral", 0.45, ["doors", "door_opening", "door"])

    # 3. Mechanical gate / door lock
    t_l = np.linspace(0, 0.75, int(0.75 * sr), endpoint=False, dtype=np.float32)
    l_hit = (t_l >= 0.35) * np.sin(2 * np.pi * 190 * np.maximum(0, t_l - 0.35)) * np.exp(-28 * np.maximum(0, t_l - 0.35)) * 0.75
    l_clink = (t_l >= 0.48) * np.sin(2 * np.pi * 1750 * np.maximum(0, t_l - 0.48)) * np.exp(-55 * np.maximum(0, t_l - 0.48)) * 0.45
    _save_if_missing("locks", "mechanical_gate_lock.wav", apply_fades(l_hit + l_clink, sr, 0.005, 0.05), "locks", "mechanical", "tense", 0.55, ["locks", "locking", "gate", "deadbolt"])

    # 4. Receipt printing & paper tear
    t_r = np.linspace(0, 1.2, int(1.2 * sr), endpoint=False, dtype=np.float32)
    pulse = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 26 * t_r))
    rec = (t_r < 0.85) * rng.standard_normal(len(t_r)).astype(np.float32) * (0.25 + 0.3 * pulse)
    rec += (t_r >= 0.9) * rng.standard_normal(len(t_r)).astype(np.float32) * np.exp(-15 * np.maximum(0, t_r - 0.9)) * 0.7
    _save_if_missing("objects", "receipt_printer_paper.wav", apply_fades(rec, sr, 0.01, 0.06), "objects", "retail", "neutral", 0.48, ["receipt", "printer", "paper", "receipt_printing", "paper_handling"])

    # 5. Digital notifications (positive & negative)
    t_n = np.linspace(0, 0.45, int(0.45 * sr), endpoint=False, dtype=np.float32)
    pos = np.sin(2 * np.pi * 1046.5 * t_n) * np.exp(-9 * t_n) * 0.5 + (t_n >= 0.1) * np.sin(2 * np.pi * 1480 * np.maximum(0, t_n - 0.1)) * np.exp(-10 * np.maximum(0, t_n - 0.1)) * 0.5
    _save_if_missing("notifications", "score_positive_chime.wav", apply_fades(pos, sr, 0.005, 0.04), "notifications", "chime", "positive", 0.45, ["notifications", "digital", "score_appearing", "chime"])

    neg_f = 520 * np.exp(-2.8 * t_n) + 120
    neg = np.sin(2 * np.pi * np.cumsum(neg_f) / sr) * np.exp(-5.0 * t_n) * 0.7
    _save_if_missing("digital", "score_negative_error.wav", apply_fades(neg, sr, 0.005, 0.04), "digital", "error", "negative", 0.50, ["digital", "negative", "error", "negative_score"])

    # 6. Cartoon boing / pop
    t_b = np.linspace(0, 0.38, int(0.38 * sr), endpoint=False, dtype=np.float32)
    boing = np.sin(2 * np.pi * np.cumsum(260 + 380 * (1 - np.exp(-12 * t_b))) / sr) * np.exp(-9 * t_b) * 0.75
    _save_if_missing("cartoon", "cartoon_boing_pop.wav", apply_fades(boing, sr, 0.004, 0.04), "cartoon", "comedy", "comedic", 0.52, ["cartoon", "funny", "boing", "pop", "comedy"])

    # 7. Ambience beds (6s loopable beds)
    n_amb = 6 * sr
    noise = rng.standard_normal(n_amb).astype(np.float32)
    smooth = np.convolve(noise, np.ones(48, dtype=np.float32) / 48.0, mode="same")
    smooth /= np.max(np.abs(smooth)) + 1e-6
    t_a = np.linspace(0, 6.0, n_amb, endpoint=False, dtype=np.float32)

    _save_if_missing("ambience", "ambience_outdoor_street.wav", apply_fades(smooth * 0.35, sr, 0.3, 0.3), "ambience", "outdoor", "neutral", 0.16, ["ambience", "outdoor_street", "outdoor"])
    _save_if_missing("ambience", "ambience_bakery_interior.wav", apply_fades(smooth * 0.38, sr, 0.3, 0.3), "ambience", "bakery", "neutral", 0.16, ["ambience", "bakery_interior", "bakery"])
    sup = smooth * 0.25 + 0.05 * np.sin(2 * np.pi * 120 * t_a)
    _save_if_missing("ambience", "ambience_supermarket.wav", apply_fades(sup, sr, 0.3, 0.3), "ambience", "supermarket", "neutral", 0.15, ["ambience", "supermarket_checkout", "supermarket"])
    _save_if_missing("ambience", "ambience_indoor_room.wav", apply_fades(smooth * 0.22, sr, 0.3, 0.3), "ambience", "indoor", "neutral", 0.12, ["ambience", "indoor_room", "indoor"])
    space = smooth * 0.25 + 0.06 * np.sin(2 * np.pi * 220 * t_a)
    _save_if_missing("ambience", "ambience_space_cosmos.wav", apply_fades(space, sr, 0.3, 0.3), "ambience", "space", "dramatic", 0.15, ["ambience", "space_cosmos", "space"])


class UniversalSoundEngine:
    """End-to-end Universal AI Sound Effects Engine coordinating Modules A-J."""

    def __init__(self, assets_root: Optional[Path] = None, platform: str = "youtube_shorts"):
        self.asset_manager = SFXAssetManager(root_dir=assets_root)
        self.classifier = SFXClassificationEngine(
            cache_path=self.asset_manager.root_dir / ".classification_cache.json"
        )
        self.extractor = SFXExtractionEngine(self.asset_manager, self.classifier)
        self.scene_engine = SceneUnderstandingEngine()
        self.action_engine = ActionDetectionEngine()
        self.recommender = SFXRecommendationEngine(self.asset_manager)
        self.transition_engine = TransitionSoundEngine(self.asset_manager)
        self.mixer = AudioMixingEngine(platform=platform)
        self.qc_engine = AudioQualityControlEngine()

    def bootstrap_library(self) -> int:
        """Populate assets/audio/ with existing project SFX + essential foley & ambience."""
        _synth_essential_foley(self.asset_manager)
        # Import existing Channel 1 whooshes/sfx if present and not yet cataloged
        existing_dirs = [
            settings.BASE_DIR / "channels" / "channel_1_roblox" / "assets" / "whooshes",
            settings.BASE_DIR / "channels" / "channel_1_roblox" / "assets" / "sfx_library",
            settings.BASE_DIR / "channels" / "channel_1_roblox" / "assets" / "sfx_library" / "user_10_pack",
        ]
        known_paths = {self.asset_manager.resolve_path(a) for a in self.asset_manager.list_assets()}
        known_names = {p.name for p in known_paths}
        for d in existing_dirs:
            if not d.exists():
                continue
            for wav in sorted(d.glob("*.wav")):
                if wav.resolve() in known_paths or wav.name in known_names:
                    continue
                known_names.add(wav.name)
                info = self.classifier.classify(wav)
                self.asset_manager.register_asset(
                    wav,
                    category=info["category"],
                    subcategory=info["subcategory"],
                    tags=info["tags"],
                    mood=info["mood"],
                    recommended_volume=info["recommended_volume"],
                    fade_in=info["fade_in"],
                    fade_out=info["fade_out"],
                    copy_into_library=True,
                    save=False,
                )
        self.asset_manager.save_catalog()
        return len(self.asset_manager.list_assets())

    def _plan_ambience_beds(self, scenes: List[SceneDescription]) -> List[TimelinePlacement]:
        placements: List[TimelinePlacement] = []
        amb_assets = self.asset_manager.list_assets(category="ambience")
        if not amb_assets:
            return placements

        for idx, sc in enumerate(scenes, 1):
            matches = self.asset_manager.search(sc.environment, category="ambience")
            asset = matches[0] if matches else amb_assets[0]
            placements.append(
                TimelinePlacement(
                    placement_id=f"amb_{idx:02d}",
                    asset_id=asset.id,
                    file_path=asset.file_path,
                    start_time=sc.start,
                    end_time=sc.end,
                    volume=min(asset.recommended_volume, 0.16),
                    fade_in=0.25,
                    fade_out=0.25,
                    priority=6,
                    layer=AudioLayer.AMBIENCE,
                    reason=f"Ambience for {sc.environment}",
                )
            )
        return placements

    def process_video(
        self,
        video_path: Path | str,
        output_path: Path | str,
        storyboard_path: Optional[Path | str] = None,
        transcript_segments: Optional[List[Dict[str, Any]]] = None,
        music_path: Optional[Path | str] = None,
        dialogue_path: Optional[Path | str] = None,
        manual_overrides: Optional[Dict[str, str]] = None,
        comedic_pauses: Optional[List[Tuple[float, float]]] = None,
        timeline_json_out: Optional[Path | str] = None,
        report_json_out: Optional[Path | str] = None,
    ) -> Dict[str, Any]:
        """Full end-to-end AI sound design enhancement without altering video visuals."""
        if not self.asset_manager.list_assets():
            self.bootstrap_library()

        src_v = Path(video_path).resolve()
        out_v = Path(output_path).resolve()
        analysis = self.scene_engine.analyze_video(
            src_v, storyboard_path=storyboard_path, transcript_segments=transcript_segments
        )
        scenes = self.action_engine.detect_actions(analysis, transcript_segments=transcript_segments)
        dialogue_intervals = analysis.get("dialogue_intervals", [])

        # Infer comedic pauses automatically right before final_punchline if not explicitly provided
        pauses = list(comedic_pauses or [])
        if not pauses:
            for sc in scenes:
                for act in sc.actions:
                    if act.action == "final_punchline" and act.timestamp > 0.4:
                        pauses.append((round(max(0.0, act.timestamp - 0.35), 3), act.timestamp))

        recommendations = self.recommender.recommend_for_scenes(
            scenes,
            dialogue_intervals=dialogue_intervals,
            manual_overrides=manual_overrides,
        )
        transitions = self.transition_engine.plan_transitions(
            scenes, dialogue_intervals=dialogue_intervals
        )
        ambience_beds = self._plan_ambience_beds(scenes)

        total_dur = float(analysis["duration"])
        fps = float(analysis["fps"])
        timeline = TimelineSynchronizationEngine(total_duration=total_dur, fps=fps)

        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            # Preserve original narration/dialogue from source video if no separate file given
            eff_dialogue = str(dialogue_path) if dialogue_path else None
            orig_audio_for_mix = src_v if eff_dialogue is None else None

            placements = timeline.build_from_recommendations(
                recommendations=recommendations,
                transitions=transitions,
                ambience_beds=ambience_beds,
                dialogue_intervals=dialogue_intervals,
                dialogue_path=eff_dialogue,
                music_path=str(music_path) if music_path else None,
                asset_manager=self.asset_manager,
                comedic_pauses=pauses,
            )

            mixed_wav = td_p / "enhanced_master.wav"
            self.mixer.mix_to_wav(
                placements=placements,
                total_duration=total_dur,
                output_wav_path=mixed_wav,
                original_video_audio_path=orig_audio_for_mix,
                comedic_pauses=pauses,
            )
            self.mixer.remux_video_preserve_visuals(
                source_video_path=src_v,
                mixed_audio_wav=mixed_wav,
                output_video_path=out_v,
                exact_duration=total_dur,
            )

        qc_report = self.qc_engine.audit(
            original_video_path=src_v,
            enhanced_video_path=out_v,
            placements=timeline.placements,
            scenes=scenes,
            dialogue_intervals=dialogue_intervals,
            comedic_pauses=pauses,
        )

        tl_path = Path(timeline_json_out) if timeline_json_out else out_v.with_suffix(".timeline.json")
        timeline.save_json(tl_path)
        rpt_path = Path(report_json_out) if report_json_out else out_v.with_suffix(".qc_report.json")
        rpt_path.write_text(qc_report.model_dump_json(indent=2), encoding="utf-8")

        return {
            "status": "SUCCESS" if qc_report.passed else "WARNING",
            "output_video": str(out_v),
            "timeline_path": str(tl_path),
            "report_path": str(rpt_path),
            "scenes": [s.model_dump() for s in scenes],
            "recommendations": [r.model_dump() for r in recommendations],
            "timeline": timeline.layer_summary(),
            "qc_report": qc_report.model_dump(),
        }

    def regenerate_audio_only(
        self,
        source_video_path: Path | str,
        timeline_json_path: Path | str,
        output_video_path: Path | str,
        comedic_pauses: Optional[List[Tuple[float, float]]] = None,
    ) -> Dict[str, Any]:
        """Re-mix and remux audio from an edited timeline JSON without re-running scene analysis."""
        src_v = Path(source_video_path).resolve()
        out_v = Path(output_video_path).resolve()
        tl = TimelineSynchronizationEngine.load_json(timeline_json_path)

        with tempfile.TemporaryDirectory() as td:
            mixed_wav = Path(td) / "regen_master.wav"
            has_diag = any(p.layer == AudioLayer.DIALOGUE for p in tl.placements)
            self.mixer.mix_to_wav(
                placements=tl.placements,
                total_duration=tl.total_duration,
                output_wav_path=mixed_wav,
                original_video_audio_path=None if has_diag else src_v,
                comedic_pauses=comedic_pauses,
            )
            self.mixer.remux_video_preserve_visuals(
                source_video_path=src_v,
                mixed_audio_wav=mixed_wav,
                output_video_path=out_v,
                exact_duration=tl.total_duration,
            )

        qc_report = self.qc_engine.audit(
            original_video_path=src_v,
            enhanced_video_path=out_v,
            placements=tl.placements,
        )
        return {
            "status": "SUCCESS" if qc_report.passed else "WARNING",
            "output_video": str(out_v),
            "qc_report": qc_report.model_dump(),
        }

    async def process_video_async(self, *args, **kwargs) -> Dict[str, Any]:
        """Async wrapper executing sound design in a worker thread."""
        return await asyncio.to_thread(self.process_video, *args, **kwargs)

    def batch_process(self, jobs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process multiple videos sequentially or via job specs."""
        return [self.process_video(**job) for job in jobs]
