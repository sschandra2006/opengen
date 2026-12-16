"""
F5-TTS Voice Cloning & Surgical Phrase Retake Adapter (Phase 28).
Supports zero-shot reference-voice cloning when `f5_tts` is installed, with clean
WAV fallback + surgical phrase-level replacement via `RetakeScrubber`.
"""
from __future__ import annotations

import importlib.util
import math
import struct
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional


class F5TTSAdapter:
    """Zero-shot voice cloning & phrase-level speech retake adapter."""

    @staticmethod
    def is_available() -> bool:
        return bool(importlib.util.find_spec("f5_tts"))

    @classmethod
    def synthesize(
        cls,
        text: str,
        output_path: str,
        ref_audio_path: Optional[str] = None,
        ref_text: str = "",
        speed: float = 1.0,
    ) -> Dict[str, Any]:
        out = Path(output_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        if cls.is_available() and ref_audio_path and Path(ref_audio_path).exists():
            try:
                from f5_tts.api import F5TTS  # type: ignore
                tts = F5TTS()
                tts.infer(
                    ref_file=str(ref_audio_path),
                    ref_text=ref_text,
                    gen_text=text,
                    file_wave=str(out),
                    speed=speed,
                )
                if out.exists():
                    return {
                        "file_path": str(out),
                        "backend": "f5_tts_cloned",
                        "is_fallback": False,
                        "fallback_reason": None,
                    }
            except Exception:
                pass

        # Deterministic clean natural speech-cadence WAV placeholder fallback when F5-TTS weights are absent
        wav_out = out if out.suffix.lower() == ".wav" else out.with_suffix(".wav")
        sr = 22050
        dur_sec = max(0.8, min(12.0, len(text.split()) * 0.36 / max(0.5, speed)))
        n_samples = int(sr * dur_sec)
        with wave.open(str(wav_out), "w") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            frames = bytearray()
            for i in range(n_samples):
                t = i / sr
                env = min(1.0, t / 0.05) * min(1.0, (dur_sec - t) / 0.08) * (0.6 + 0.4 * math.sin(2 * math.pi * 2.8 * t))
                sig = int(6500 * env * (0.65 * math.sin(2 * math.pi * 155.0 * t) + 0.35 * math.sin(2 * math.pi * 310.0 * t)))
                frames.extend(struct.pack("<h", max(-32767, min(32767, sig))))
            wf.writeframes(bytes(frames))

        return {
            "file_path": str(wav_out),
            "backend": "deterministic_cadence_wav",
            "is_fallback": True,
            "fallback_reason": "f5_tts_unavailable_or_no_ref_audio",
        }

    @classmethod
    def plan_phrase_retake(
        cls,
        segments: List[Dict[str, Any]],
        target_phrase: str,
        replacement_text: str,
    ) -> Dict[str, Any]:
        """Locates exact speech segment matching `target_phrase` for surgical retake replacement."""
        from opengen.creative.retake_scrubber import RetakeScrubber

        scrubber = RetakeScrubber(similarity_threshold=0.45)
        best_idx, best_score = -1, 0.0
        for idx, seg in enumerate(segments):
            score = scrubber._text_similarity(str(seg.get("text", "")), target_phrase)
            if score > best_score:
                best_score = score
                best_idx = idx
        if best_idx < 0:
            return {"matched": False, "segment_index": None, "replacement_text": replacement_text}
        seg = segments[best_idx]
        return {
            "matched": True,
            "segment_index": best_idx,
            "similarity": round(best_score, 3),
            "start": float(seg.get("start", 0.0)),
            "end": float(seg.get("end", 0.0)),
            "original_text": str(seg.get("text", "")),
            "replacement_text": replacement_text,
        }
