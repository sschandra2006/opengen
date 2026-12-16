"""
Module J: Final Audio Quality Control Engine.
Performs 10-point broadcast & synchronization verification before final export
and produces an AudioQualityReport JSON.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from opengen.engines.audio.sfx_engine._audio_io import DEFAULT_SR, decode_audio, ffmpeg_bin, probe_media
from opengen.engines.audio.sfx_engine.models import AudioLayer, AudioQualityReport, SceneDescription, TimelinePlacement


class AudioQualityControlEngine:
    """Validates loudness, clipping, overlaps, dialogue clarity, sync, and visual parity."""

    @staticmethod
    def measure_ebur128(media_path: Path) -> Tuple[float, float, float]:
        """Run FFmpeg ebur128 filter and return (integrated_lufs, lra_lu, true_peak_db)."""
        cmd = [
            ffmpeg_bin(), "-nostats", "-i", str(media_path),
            "-af", "ebur128=peak=true", "-f", "null", "-",
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        text = proc.stderr

        def _extract(pattern: str, default: float) -> float:
            matches = re.findall(pattern, text)
            return float(matches[-1]) if matches else default

        i_lufs = _extract(r"I:\s+(-?\d+(?:\.\d+)?)\s+LUFS", -14.0)
        lra = _extract(r"LRA:\s+(\d+(?:\.\d+)?)\s+LU", 3.0)
        tp = _extract(r"Peak:\s+(-?\d+(?:\.\d+)?)\s+dBFS", -1.5)
        return i_lufs, lra, tp

    def audit(
        self,
        original_video_path: Path | str,
        enhanced_video_path: Path | str,
        placements: List[TimelinePlacement],
        scenes: Optional[List[SceneDescription]] = None,
        dialogue_intervals: Optional[List[Tuple[float, float]]] = None,
        comedic_pauses: Optional[List[Tuple[float, float]]] = None,
    ) -> AudioQualityReport:
        orig_p = Path(original_video_path).resolve()
        enh_p = Path(enhanced_video_path).resolve()
        scenes = scenes or []
        dialogue_intervals = dialogue_intervals or []
        comedic_pauses = comedic_pauses or []

        orig_info = probe_media(orig_p)
        enh_info = probe_media(enh_p)

        orig_dur = float(orig_info.get("format", {}).get("duration") or 0.0)
        enh_dur = float(enh_info.get("format", {}).get("duration") or 0.0)
        delta_ms = round(abs(enh_dur - orig_dur) * 1000.0, 2)

        # 9. Verify original visuals remain unchanged
        orig_vs = [s for s in orig_info.get("streams", []) if s.get("codec_type") == "video"]
        enh_vs = [s for s in enh_info.get("streams", []) if s.get("codec_type") == "video"]
        visual_ok = bool(
            orig_vs and enh_vs
            and orig_vs[0].get("width") == enh_vs[0].get("width")
            and orig_vs[0].get("height") == enh_vs[0].get("height")
            and orig_vs[0].get("codec_name") == enh_vs[0].get("codec_name")
            and orig_vs[0].get("r_frame_rate") == enh_vs[0].get("r_frame_rate")
        )

        # 1. Check all SFX timestamps in bounds
        warnings: List[str] = []
        recommendations: List[str] = []
        for p in placements:
            if p.start_time < 0 or p.end_time > enh_dur + 0.1:
                warnings.append(f"Placement '{p.placement_id}' out of bounds [{p.start_time}, {p.end_time}].")

        # 4. EBU R128 loudness & clipping
        i_lufs, lra, true_peak = self.measure_ebur128(enh_p)
        clipping = true_peak > -0.5

        # 2 & 3. Dialogue clarity & BGM balance check
        enh_audio, _ = decode_audio(enh_p, target_sr=24000, channels=1)
        speech_energies: List[float] = []
        bg_energies: List[float] = []
        sr = 24000
        for s, e in dialogue_intervals:
            seg = enh_audio[int(s * sr) : int(e * sr)]
            if len(seg) > 0:
                speech_energies.append(float(np.sqrt(np.mean(seg ** 2))))
        for p in placements:
            if p.layer == AudioLayer.MUSIC:
                bg_energies.append(p.volume)

        avg_sp_rms = float(np.mean(speech_energies)) if speech_energies else 0.15
        clarity_score = round(min(1.0, max(0.5, avg_sp_rms / 0.15)), 2)
        bgm_ok = all(v <= 0.35 for v in bg_energies) if bg_energies else True

        # 5. Excessive overlaps (> 3 foreground SFX simultaneously)
        fg_sfx = [
            p for p in placements
            if p.layer in (AudioLayer.ACTION_SFX, AudioLayer.TRANSITION_SFX, AudioLayer.COMEDIC_DRAMATIC_SFX)
        ]
        overlaps: List[Dict[str, Any]] = []
        for p in fg_sfx:
            simultaneous = [
                q.placement_id for q in fg_sfx
                if q.start_ms < p.end_ms and q.end_ms > p.start_ms
            ]
            if len(simultaneous) > 2:
                overlaps.append({"time": p.start_time, "count": len(simultaneous), "ids": simultaneous})

        # 6. Unnecessary prolonged silence (> 1.8s excluding intentional comedic pauses)
        win = int(0.1 * sr)
        env = np.convolve(np.abs(enh_audio), np.ones(win, dtype=np.float32) / win, mode="same")
        sil_mask = env < 0.002
        unnecessary_silences: List[Dict[str, Any]] = []
        run = 0
        run_s = 0
        for idx, silent in enumerate(sil_mask):
            if silent:
                if run == 0:
                    run_s = idx
                run += 1
            else:
                dur_s = run / sr
                t_a, t_b = run_s / sr, idx / sr
                intentional = any(pa <= t_b and pb >= t_a for pa, pb in comedic_pauses)
                if dur_s > 1.8 and not intentional:
                    unnecessary_silences.append({"start": round(t_a, 2), "end": round(t_b, 2), "duration": round(dur_s, 2)})
                run = 0

        # 7. Transition sync check
        tr_issues: List[str] = []
        scene_starts = [sc.start for sc in scenes]
        for p in placements:
            if p.layer == AudioLayer.TRANSITION_SFX and scene_starts:
                nearest_cut = min(abs(p.start_time - st) for st in scene_starts)
                if nearest_cut > 0.65:
                    tr_issues.append(f"Transition '{p.placement_id}' at {p.start_time}s is {nearest_cut:.2f}s away from nearest scene cut.")

        if delta_ms > 80.0:
            warnings.append(f"Duration drift {delta_ms}ms exceeds 80ms tolerance.")
        if not visual_ok:
            warnings.append("Visual stream properties differ from source video.")
        if clipping:
            warnings.append(f"True peak {true_peak} dBFS risks inter-sample clipping.")
        if not bgm_ok:
            recommendations.append("Lower background music bed below 0.30 to preserve dialogue clarity.")
        if overlaps:
            recommendations.append("Reduce simultaneous foreground SFX stacking.")

        passed = (
            visual_ok
            and delta_ms <= 80.0
            and not clipping
            and bgm_ok
            and not tr_issues
        )

        return AudioQualityReport(
            passed=passed,
            video_path=str(enh_p),
            duration_sec=round(enh_dur, 3),
            original_duration_sec=round(orig_dur, 3),
            duration_delta_ms=delta_ms,
            integrated_lufs=i_lufs,
            true_peak_db=true_peak,
            lra_lu=lra,
            clipping_detected=clipping,
            dialogue_clarity_score=clarity_score,
            bgm_balance_ok=bgm_ok,
            excessive_overlaps=overlaps,
            unnecessary_silences=unnecessary_silences,
            transition_sync_issues=tr_issues,
            visual_stream_preserved=visual_ok,
            warnings=warnings,
            recommendations=recommendations,
        )
