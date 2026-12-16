"""
Module B: Automatic SFX Extraction Engine.
Analyzes compilation audio files (RMS energy, silence & valley detection),
extracts individual sound events cleanly with fades & safe normalization,
supports manual boundary overrides, and registers assets into SFXAssetManager.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np

from opengen.engines.audio.sfx_engine._audio_io import (
    DEFAULT_SR,
    apply_fades,
    decode_audio,
    write_wav_pcm16,
)
from opengen.engines.audio.sfx_engine.asset_manager import SFXAssetManager
from opengen.engines.audio.sfx_engine.classifier import SFXClassificationEngine
from opengen.engines.audio.sfx_engine.models import ExtractedSFXEvent


class SFXExtractionEngine:
    """Detects and extracts individual SFX events from multi-effect compilation audio."""

    def __init__(
        self,
        asset_manager: Optional[SFXAssetManager] = None,
        classifier: Optional[SFXClassificationEngine] = None,
    ):
        self.asset_manager = asset_manager or SFXAssetManager()
        self.classifier = classifier or SFXClassificationEngine()

    @staticmethod
    def detect_event_boundaries(
        audio: np.ndarray,
        sr: int = DEFAULT_SR,
        threshold_ratio: float = 0.015,
        min_silence_sec: float = 0.08,
        min_event_sec: float = 0.14,
        valley_dip_ratio: float = 0.08,
        merge_short_gaps_sec: float = 0.10,
    ) -> List[Tuple[float, float, float]]:
        """
        Detect (start_sec, end_sec, peak_rms) using RMS envelope + deep energy-valley splitting.
        Avoids splitting internal rhythmic pauses inside a single effect while still catching
        back-to-back effects separated by brief energy dips.
        """
        mono = np.mean(np.abs(audio), axis=1) if audio.ndim > 1 else np.abs(audio)
        if len(mono) == 0:
            return []

        win = max(1, int(0.020 * sr))
        env = np.convolve(mono, np.ones(win, dtype=np.float32) / win, mode="same")
        global_peak = float(np.max(env)) + 1e-6
        thresh = max(threshold_ratio * global_peak, 0.005)

        active = env > thresh
        min_gap_samples = int(min_silence_sec * sr)

        raw_spans: List[Tuple[int, int]] = []
        in_seg = False
        seg_start = 0
        last_on = 0
        for idx, on in enumerate(active):
            if on:
                if not in_seg:
                    seg_start = idx
                    in_seg = True
                last_on = idx
            elif in_seg and (idx - last_on) > min_gap_samples:
                raw_spans.append((seg_start, last_on))
                in_seg = False
        if in_seg:
            raw_spans.append((seg_start, last_on))

        # Check for deep valleys inside long spans (e.g. two adjacent back-to-back SFX < 80ms gap)
        split_spans: List[Tuple[int, int]] = []
        valley_thresh = thresh * (1.0 + valley_dip_ratio * 2.0)
        min_valley_len = int(0.025 * sr)
        for s_idx, e_idx in raw_spans:
            if (e_idx - s_idx) < int(1.6 * sr):
                split_spans.append((s_idx, e_idx))
                continue
            sub_env = env[s_idx:e_idx]
            low_mask = sub_env < valley_thresh
            cuts: List[int] = []
            run = 0
            run_start = 0
            for j, low in enumerate(low_mask):
                if low:
                    if run == 0:
                        run_start = j
                    run += 1
                else:
                    if run >= min_valley_len:
                        cuts.append(s_idx + run_start + run // 2)
                    run = 0
            prev = s_idx
            for c in cuts:
                if (c - prev) >= int(min_event_sec * sr) and (e_idx - c) >= int(min_event_sec * sr):
                    split_spans.append((prev, c))
                    prev = c
            split_spans.append((prev, e_idx))

        # Merge tiny accidental fragments separated by < merge_short_gaps_sec if below min_event_sec
        merged: List[Tuple[int, int]] = []
        for s_idx, e_idx in split_spans:
            if merged and (s_idx - merged[-1][1]) < int(merge_short_gaps_sec * sr):
                prev_dur = (merged[-1][1] - merged[-1][0]) / sr
                cur_dur = (e_idx - s_idx) / sr
                if prev_dur < min_event_sec or cur_dur < min_event_sec:
                    merged[-1] = (merged[-1][0], e_idx)
                    continue
            if (e_idx - s_idx) / sr >= min_event_sec:
                merged.append((s_idx, e_idx))

        pad = int(0.015 * sr)
        events: List[Tuple[float, float, float]] = []
        for s_idx, e_idx in merged:
            a = max(0, s_idx - pad)
            b = min(len(audio), e_idx + pad)
            seg = audio[a:b]
            peak_rms = float(np.sqrt(np.mean(seg ** 2)))
            events.append((round(a / sr, 3), round(b / sr, 3), round(peak_rms, 4)))
        return events

    def extract_from_file(
        self,
        source_path: Path | str,
        output_dir: Optional[Path] = None,
        manual_boundaries: Optional[List[Tuple[float, float]]] = None,
        name_prefix: Optional[str] = None,
        target_peak_db: float = -3.0,
        register_in_catalog: bool = True,
        sr: int = DEFAULT_SR,
    ) -> List[ExtractedSFXEvent]:
        """
        Extract individual SFX clips from a compilation file, trim silence,
        apply short fades, normalize safely, classify, and optionally register in catalog.
        """
        src = Path(source_path).resolve()
        audio, sr = decode_audio(src, target_sr=sr, channels=2)
        total_sec = len(audio) / sr

        if manual_boundaries:
            spans = [
                (
                    max(0.0, float(s)),
                    min(total_sec, float(e)),
                    float(np.sqrt(np.mean(audio[int(s * sr) : int(e * sr)] ** 2))),
                )
                for s, e in manual_boundaries
                if float(e) > float(s)
            ]
        else:
            spans = self.detect_event_boundaries(audio, sr=sr)

        prefix = re.sub(r"[^a-zA-Z0-9_]+", "_", (name_prefix or src.stem)).strip("_").lower()[:24]
        out_base = Path(output_dir) if output_dir else (self.asset_manager.sfx_dir / "extracted" / prefix)
        out_base.mkdir(parents=True, exist_ok=True)

        target_lin = 10.0 ** (target_peak_db / 20.0)
        results: List[ExtractedSFXEvent] = []

        for idx, (t0, t1, peak_rms) in enumerate(spans, 1):
            i0 = max(0, int(round(t0 * sr)))
            i1 = min(len(audio), int(round(t1 * sr)))
            clip = audio[i0:i1].copy()
            if len(clip) == 0:
                continue

            # Trim trailing near-zero silence inside boundaries
            mono_abs = np.max(np.abs(clip), axis=1)
            nz = np.where(mono_abs > 0.004)[0]
            if len(nz) > 0:
                a_trim = max(0, int(nz[0]) - int(0.005 * sr))
                b_trim = min(len(clip), int(nz[-1]) + int(0.012 * sr))
                clip = clip[a_trim:b_trim]

            # Safe peak normalization (do not over-boost quiet tails)
            cur_peak = float(np.max(np.abs(clip)))
            if cur_peak > 1e-4:
                clip = clip * min(target_lin / cur_peak, 4.0)

            clip = apply_fades(clip, sr=sr, fade_in_sec=0.006, fade_out_sec=0.015)

            wav_path = out_base / f"{prefix}_sfx_{idx:02d}.wav"
            write_wav_pcm16(wav_path, clip, sr=sr)

            cls_info = self.classifier.classify(wav_path)
            meta = None
            if register_in_catalog:
                cat = cls_info["category"]
                dest_cat = cat if cat != "ambience" else "environment"
                meta = self.asset_manager.register_asset(
                    wav_path,
                    name=f"{prefix.replace('_', ' ').title()} #{idx:02d}",
                    category=dest_cat,
                    subcategory=cls_info["subcategory"],
                    tags=cls_info["tags"] + ["extracted"],
                    mood=cls_info["mood"],
                    recommended_volume=cls_info["recommended_volume"],
                    fade_in=cls_info["fade_in"],
                    fade_out=cls_info["fade_out"],
                    copy_into_library=True,
                    save=False,
                )

            results.append(
                ExtractedSFXEvent(
                    event_id=f"ext_{idx:02d}",
                    start_sec=t0,
                    end_sec=t1,
                    duration_sec=round(len(clip) / sr, 3),
                    peak_rms=round(peak_rms, 4),
                    suggested_category=cls_info["category"],
                    suggested_mood=cls_info["mood"],
                    file_path=str(wav_path).replace("\\", "/"),
                    metadata=meta,
                )
            )

        if register_in_catalog:
            self.asset_manager.save_catalog()
        return results
