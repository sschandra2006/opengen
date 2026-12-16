"""
Capability-Gated Generative Music Adapter for Engine 6 (Audio Studio).
Uses audiocraft/MusicGen on CUDA when installed, or synthesizes a clean
multi-harmonic ambient chord bed via NumPy + EBU R128 mastering on CPU.
"""
import importlib.util
from pathlib import Path
from typing import Any, Dict, Optional
import wave
import numpy as np

from opengen.config import settings


class GenerativeMusicAdapter:
    """Generates background music beds via MusicGen (GPU) or NumPy ambient synth (CPU)."""

    @staticmethod
    def has_musicgen() -> bool:
        return bool(importlib.util.find_spec("audiocraft") and importlib.util.find_spec("torch"))

    @classmethod
    def _synth_ambient_bed(cls, out_wav: Path, duration: float, mood: str) -> None:
        sr = 22050
        n = max(sr, int(sr * max(1.0, min(60.0, duration))))
        t = np.linspace(0.0, n / sr, n, endpoint=False)
        chords = {
            "energetic": (220.0, 277.18, 329.63, 440.0),
            "dramatic": (146.83, 174.61, 220.0, 293.66),
            "ambient": (174.61, 220.0, 261.63, 349.23),
        }
        freqs = chords.get(mood.lower(), chords["ambient"])
        sig = np.zeros_like(t)
        for idx, f in enumerate(freqs):
            lfo = 0.7 + 0.3 * np.sin(2.0 * np.pi * (0.18 + idx * 0.05) * t)
            sig += (0.22 / len(freqs)) * lfo * np.sin(2.0 * np.pi * f * t)

        fade_n = min(n // 4, int(sr * 0.4))
        if fade_n > 0:
            sig[:fade_n] *= np.linspace(0.0, 1.0, fade_n)
            sig[-fade_n:] *= np.linspace(1.0, 0.0, fade_n)

        pcm = (np.clip(sig, -0.95, 0.95) * 32767.0).astype("<i2")
        with wave.open(str(out_wav), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

    @classmethod
    def generate_music(
        cls,
        prompt: str,
        duration: float = 8.0,
        mood: str = "ambient",
        output_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        _, run_dir = settings.allocate_run_dir("audio")
        target = Path(output_path or (run_dir / "music_bed.mp3")).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        raw_wav = target.with_name(f"{target.stem}_raw.wav")

        is_fallback = False
        fallback_reason: Optional[str] = None
        generated = False

        if cls.has_musicgen():
            try:
                import torch
                from audiocraft.models import MusicGen
                from audiocraft.data.audio import audio_write

                model = MusicGen.get_pretrained("facebook/musicgen-small")
                model.set_generation_params(duration=duration)
                wav_tensor = model.generate([prompt]).cpu()[0]
                audio_write(str(raw_wav.with_suffix("")), wav_tensor, model.sample_rate, strategy="loudness")
                generated = raw_wav.exists()
                del model
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                generated = False

        if not generated:
            is_fallback = True
            fallback_reason = "musicgen_unavailable_numpy_ambient_synth"
            cls._synth_ambient_bed(raw_wav, duration=duration, mood=mood)

        from opengen.engines.audio.engine import AudioEngine
        mastered = AudioEngine.master_voice_track(str(raw_wav), str(target))
        if raw_wav.exists() and raw_wav != Path(mastered):
            raw_wav.unlink(missing_ok=True)
        return {
            "file_path": mastered,
            "duration": duration,
            "is_fallback": is_fallback,
            "fallback_reason": fallback_reason,
        }
