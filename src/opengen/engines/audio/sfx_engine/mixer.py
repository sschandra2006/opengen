"""
Module I: 6-Layer Audio Mixing & Mastering Engine.
Combines Dialogue, Auto-Ducked Music, Crossfaded Ambience, Action SFX,
Transition SFX, and Comedic/Dramatic SFX with EBU R128 loudness normalization,
peak limiting, comedic pause ducking, and video-stream-preserving FFmpeg muxing.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

from opengen.config import settings
from opengen.engines.audio.sfx_engine._audio_io import (
    DEFAULT_SR,
    apply_fades,
    decode_audio,
    ffmpeg_bin,
    write_wav_pcm16,
)
from opengen.engines.audio.sfx_engine.models import AudioLayer, TimelinePlacement

PLATFORM_LUFS_TARGETS: Dict[str, Tuple[float, float]] = {
    "youtube_shorts": (-14.0, -1.5),
    "instagram_reels": (-14.0, -1.5),
    "tiktok": (-14.0, -1.5),
    "podcast": (-16.0, -1.5),
    "standard": (-14.0, -1.5),
}


class AudioMixingEngine:
    """Six-layer broadcast-grade audio mixer and video-preserving FFmpeg muxer."""

    def __init__(self, sr: int = DEFAULT_SR, platform: str = "youtube_shorts"):
        self.sr = sr
        self.platform = platform
        self.target_lufs, self.target_tp = PLATFORM_LUFS_TARGETS.get(platform, (-14.0, -1.5))

    @staticmethod
    def _resolve_file(path_str: str) -> Path:
        p = Path(path_str)
        return p if p.is_absolute() else (settings.BASE_DIR / p).resolve()

    def _compute_speech_duck_curve(
        self, dialogue: np.ndarray, comedic_pauses: Optional[List[Tuple[float, float]]] = None
    ) -> np.ndarray:
        """Compute smooth music/ambience gain envelope from dialogue RMS + comedic pauses."""
        n = len(dialogue)
        mono = np.mean(np.abs(dialogue), axis=1) if dialogue.ndim > 1 else np.abs(dialogue)
        win = max(1, int(0.28 * self.sr))
        env = np.convolve(mono, np.ones(win, dtype=np.float32) / win, mode="same")
        peak = float(np.max(env))
        if peak > 1e-4:
            norm_env = np.clip((env / peak) * 2.8, 0.0, 1.0)
        else:
            norm_env = np.zeros(n, dtype=np.float32)

        # Duck music smoothly from 1.0 down to 0.42 (-7.5 dB extra) when speech is active
        gain = 1.0 - 0.58 * norm_env

        if comedic_pauses:
            fade_n = int(0.04 * self.sr)
            for t0, t1 in comedic_pauses:
                i0 = max(0, int(round(t0 * self.sr)))
                i1 = min(n, int(round(t1 * self.sr)))
                gain[i0:i1] = 0.0
                if i0 >= fade_n:
                    gain[i0 - fade_n : i0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
                if i1 + fade_n <= n:
                    gain[i1 : i1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        return gain

    def mix_to_wav(
        self,
        placements: List[TimelinePlacement],
        total_duration: float,
        output_wav_path: Path | str,
        original_video_audio_path: Optional[Path | str] = None,
        music_offset_sec: float = 0.0,
        comedic_pauses: Optional[List[Tuple[float, float]]] = None,
    ) -> Path:
        """Mix all 6 layers into a mastered stereo WAV file."""
        n_total = max(1, int(round(total_duration * self.sr)))
        layers: Dict[AudioLayer, np.ndarray] = {
            layer: np.zeros((n_total, 2), dtype=np.float32) for layer in AudioLayer
        }

        has_dialogue_placement = any(p.layer == AudioLayer.DIALOGUE for p in placements)
        if not has_dialogue_placement and original_video_audio_path:
            try:
                orig_arr, _ = decode_audio(Path(original_video_audio_path), target_sr=self.sr, channels=2)
                copy_n = min(n_total, len(orig_arr))
                layers[AudioLayer.DIALOGUE][:copy_n] = orig_arr[:copy_n]
            except Exception:
                pass

        for p in placements:
            src = self._resolve_file(p.file_path)
            if not src.exists():
                continue
            arr, _ = decode_audio(src, target_sr=self.sr, channels=2)

            if p.layer == AudioLayer.MUSIC:
                off = int(round(music_offset_sec * self.sr))
                if off < len(arr):
                    arr = arr[off:]
                if len(arr) < n_total and len(arr) > 0:
                    reps = (n_total // len(arr)) + 1
                    arr = np.tile(arr, (reps, 1))[:n_total]

            start_i = max(0, int(round(p.start_time * self.sr)))
            max_dur_n = max(1, int(round((p.end_time - p.start_time) * self.sr)))
            clip = arr[:max_dur_n]
            clip = apply_fades(clip, sr=self.sr, fade_in_sec=p.fade_in, fade_out_sec=p.fade_out)

            # Peak-normalize individual SFX slightly only if overly hot (>0.95)
            pk = float(np.max(np.abs(clip)))
            if pk > 0.95:
                clip = clip * (0.95 / pk)

            end_i = min(n_total, start_i + len(clip))
            if end_i > start_i:
                layers[p.layer][start_i:end_i] += clip[: end_i - start_i] * p.volume

        # Auto-duck Layer 2 (Music) & Layer 3 (Ambience) against Layer 1 (Dialogue)
        duck_curve = self._compute_speech_duck_curve(layers[AudioLayer.DIALOGUE], comedic_pauses)
        music_mix = layers[AudioLayer.MUSIC] * duck_curve[:, None]
        ambience_mix = layers[AudioLayer.AMBIENCE] * (0.65 + 0.35 * duck_curve)[:, None]

        # Prioritize Dialogue > Action/Comedic SFX > Transition > Music > Ambience
        composite = (
            layers[AudioLayer.DIALOGUE] * 0.92
            + music_mix
            + ambience_mix
            + layers[AudioLayer.ACTION_SFX]
            + layers[AudioLayer.TRANSITION_SFX]
            + layers[AudioLayer.COMEDIC_DRAMATIC_SFX]
        )

        # Soft-knee headroom limiter before loudnorm
        peak = float(np.max(np.abs(composite)))
        if peak > 0.92:
            composite = composite * (0.92 / peak)

        out_wav = Path(output_wav_path).resolve()
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td:
            raw_wav = Path(td) / "pre_loudnorm.wav"
            write_wav_pcm16(raw_wav, composite, sr=self.sr)
            tp_guard = min(self.target_tp, -2.0)
            cmd = [
                ffmpeg_bin(), "-v", "error", "-y",
                "-i", str(raw_wav),
                "-af", f"highpass=f=75,loudnorm=I={self.target_lufs}:TP={tp_guard}:LRA=8",
                "-ar", str(self.sr), "-ac", "2", "-c:a", "pcm_s16le",
                str(out_wav),
            ]
            try:
                subprocess.run(cmd, check=True)
            except Exception:
                shutil.copy2(raw_wav, out_wav)
        return out_wav

    def remux_video_preserve_visuals(
        self,
        source_video_path: Path | str,
        mixed_audio_wav: Path | str,
        output_video_path: Path | str,
        exact_duration: Optional[float] = None,
    ) -> Path:
        """
        Replace audio stream on source video using -c:v copy (zero video re-encoding,
        preserving exact resolution, frame rate, subtitles, and duration).
        """
        src_v = Path(source_video_path).resolve()
        aud = Path(mixed_audio_wav).resolve()
        out_v = Path(output_video_path).resolve()
        out_v.parent.mkdir(parents=True, exist_ok=True)

        cmd = [
            ffmpeg_bin(), "-v", "error", "-y",
            "-i", str(src_v),
            "-i", str(aud),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "256k",
            "-movflags", "+faststart",
        ]
        if exact_duration is not None and exact_duration > 0:
            cmd.extend(["-t", f"{exact_duration:.6f}"])
        else:
            cmd.append("-shortest")
        cmd.append(str(out_v))
        subprocess.run(cmd, check=True)
        return out_v
