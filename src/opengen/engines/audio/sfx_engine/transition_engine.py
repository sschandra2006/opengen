"""
Module G: Centralized Transition Sound Engine.
Standardizes the default transition asset at assets/audio/sfx/transitions/default_whoosh.wav,
applies transitions selectively on meaningful scene/location changes, prevents dialogue
overlap and repetition, and supports duration/volume/default-asset customization.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from opengen.config import settings
from opengen.engines.audio.sfx_engine._audio_io import DEFAULT_SR, apply_fades, decode_audio, write_wav_pcm16
from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.models import AudioLayer, SceneDescription, TimelinePlacement


class TransitionSoundEngine:
    """Centralized transition SFX planner using default_whoosh.wav by default."""

    def __init__(
        self,
        asset_manager: Optional[SFXAssetManager] = None,
        min_transition_gap_sec: float = 3.2,
    ):
        self.asset_manager = asset_manager or SFXAssetManager()
        self.min_transition_gap_sec = min_transition_gap_sec
        self.default_path = self.asset_manager.sfx_dir / "transitions" / "default_whoosh.wav"
        self.config_path = self.asset_manager.sfx_dir / "transitions" / "transition_config.json"
        self.ensure_default_whoosh()

    @staticmethod
    def _synthesize_clean_whoosh(sr: int = DEFAULT_SR, dur: float = 0.45) -> np.ndarray:
        """Synthesize a pure, silky stereo air-whoosh with zero vocal bleed."""
        n = int(round(dur * sr))
        t = np.linspace(0.0, dur, n, endpoint=False, dtype=np.float32)
        rng = np.random.default_rng(17)
        white = rng.standard_normal(n).astype(np.float32)
        # Pink-ish smoothing + time-varying air sweep
        b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
        a = [1.0, -2.494956002, 2.017265875, -0.522189400]
        # Manual IIR/FIR-free 2-stage moving-average lowpass + difference bandpass
        lp_wide = np.convolve(white, np.ones(14, dtype=np.float32) / 14.0, mode="same")
        lp_narrow = np.convolve(white, np.ones(64, dtype=np.float32) / 64.0, mode="same")
        air = lp_wide - lp_narrow * 0.85

        # Smooth cosine bell envelope (0.0 -> 1.0 -> 0.0)
        env = (0.5 - 0.5 * np.cos(2.0 * np.pi * (t / dur))) ** 1.35
        mono = air * env
        peak = float(np.max(np.abs(mono))) + 1e-6
        mono = (mono / peak) * 0.65
        # Subtle L->R stereo glide
        pan = np.linspace(-0.22, 0.22, n, dtype=np.float32)
        left = mono * np.cos((pan + 1.0) * (np.pi / 4.0))
        right = mono * np.sin((pan + 1.0) * (np.pi / 4.0))
        return np.stack([left, right], axis=1).astype(np.float32)

    def ensure_default_whoosh(self) -> Path:
        """
        Ensure assets/audio/sfx/transitions/default_whoosh.wav exists as a pure,
        silky air-whoosh with zero background vocal bleed.
        """
        self.default_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.default_path.exists():
            arr = self._synthesize_clean_whoosh(sr=DEFAULT_SR, dur=0.45)
            write_wav_pcm16(self.default_path, arr, sr=DEFAULT_SR)

        if self.asset_manager.get_asset("sfx_default_whoosh") is None:
            self.asset_manager.register_asset(
                self.default_path,
                name="Default Transition Whoosh",
                category="transitions",
                subcategory="whoosh",
                tags=["transition", "whoosh", "default"],
                mood="energetic",
                recommended_volume=0.38,
                fade_in=0.02,
                fade_out=0.08,
                asset_id="sfx_default_whoosh",
            )
        return self.default_path

    def get_active_transition_asset_id(self) -> str:
        if self.config_path.exists():
            try:
                data = json.loads(self.config_path.read_text(encoding="utf-8"))
                aid = data.get("default_asset_id")
                if aid and self.asset_manager.get_asset(aid):
                    return aid
            except Exception:
                pass
        return "sfx_default_whoosh"

    def set_default_transition(self, asset_id: str, volume: Optional[float] = None) -> Dict[str, str | float]:
        """Update the active default transition SFX (or overwrite default_whoosh.wav)."""
        meta = self.asset_manager.get_asset(asset_id)
        if not meta:
            raise KeyError(f"Transition asset '{asset_id}' not found.")
        src = self.asset_manager.resolve_path(meta)
        if src.resolve() != self.default_path.resolve():
            arr, sr = decode_audio(src, target_sr=DEFAULT_SR, channels=2)
            write_wav_pcm16(self.default_path, arr, sr=sr)
        cfg = {
            "default_asset_id": asset_id,
            "volume": volume if volume is not None else meta.recommended_volume,
        }
        self.config_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return cfg

    @staticmethod
    def _overlaps_dialogue_onset(t: float, dur: float, dialogue_intervals: List[Tuple[float, float]]) -> bool:
        for s, e in dialogue_intervals:
            # Avoid starting or peaking right across speech onset/body
            if (t + dur * 0.35) > s and t < e:
                return True
        return False

    def plan_transitions(
        self,
        scenes: List[SceneDescription],
        dialogue_intervals: Optional[List[Tuple[float, float]]] = None,
        volume: Optional[float] = None,
        target_duration: Optional[float] = None,
    ) -> List[TimelinePlacement]:
        """
        Place transition SFX only on meaningful scene/location changes or time jumps,
        respecting dialogue timing and minimum spacing cooldown.
        """
        dialogue_intervals = dialogue_intervals or []
        asset_id = self.get_active_transition_asset_id()
        meta = self.asset_manager.get_asset(asset_id) or self.asset_manager.get_asset("sfx_default_whoosh")
        assert meta is not None

        eff_dur = min(target_duration or meta.duration, meta.duration, 0.55)
        eff_vol = volume if volume is not None else min(meta.recommended_volume, 0.42)
        placements: List[TimelinePlacement] = []
        last_t = -99.0

        for i in range(1, len(scenes)):
            prev_sc = scenes[i - 1]
            cur_sc = scenes[i]

            env_changed = cur_sc.environment != prev_sc.environment
            mood_changed = cur_sc.mood != prev_sc.mood and cur_sc.mood in ("dramatic", "comedic", "suspense")
            long_enough = (prev_sc.end - prev_sc.start) >= 2.2
            meaningful = env_changed or (mood_changed and long_enough) or cur_sc.transition_type in ("fade", "slide", "time_jump")

            if not meaningful:
                continue
            if (cur_sc.start - last_t) < self.min_transition_gap_sec:
                continue

            # Place transition just leading into the cut (-0.14s) unless dialogue is active there
            t_start = max(0.0, round(cur_sc.start - min(0.14, eff_dur * 0.35), 3))
            adj_vol = eff_vol
            if self._overlaps_dialogue_onset(t_start, eff_dur, dialogue_intervals):
                # Shift slightly earlier into pre-cut gap or attenuate cleanly
                candidate = max(0.0, round(cur_sc.start - eff_dur, 3))
                if not self._overlaps_dialogue_onset(candidate, eff_dur, dialogue_intervals):
                    t_start = candidate
                else:
                    adj_vol = round(eff_vol * 0.55, 3)

            placements.append(
                TimelinePlacement(
                    placement_id=f"tr_{i:02d}",
                    asset_id=meta.id,
                    file_path=meta.file_path,
                    start_time=t_start,
                    end_time=round(t_start + eff_dur, 3),
                    volume=adj_vol,
                    fade_in=0.02,
                    fade_out=0.08,
                    priority=3,
                    layer=AudioLayer.TRANSITION_SFX,
                    reason=f"Scene {prev_sc.scene_id}->{cur_sc.scene_id} ({prev_sc.environment} -> {cur_sc.environment})",
                )
            )
            last_t = cur_sc.start

        return placements
