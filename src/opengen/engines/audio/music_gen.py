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
        progressions = {
            "energetic": ([110.0, 130.81, 146.83, 164.81], 2.0),
            "dramatic": ([98.0, 110.0, 87.31, 82.41], 1.5),
            "ambient": ([110.0, 146.83, 130.81, 123.47], 1.0),
        }
        roots, pulse_hz = progressions.get(mood.lower(), progressions["ambient"])
        bar_len = max(1, n // len(roots))
        sig = np.zeros_like(t)
        for idx, root in enumerate(roots):
            s_i, e_i = idx * bar_len, (idx + 1) * bar_len if idx < len(roots) - 1 else n
            seg_t = t[s_i:e_i]
            bass = 0.24 * np.sin(2.0 * np.pi * root * seg_t)
            chord = sum(0.10 * np.sin(2.0 * np.pi * (root * mult) * seg_t) for mult in (2.0, 2.5, 3.0))
            arp_env = 0.65 + 0.35 * np.sin(2.0 * np.pi * pulse_hz * seg_t)
            sig[s_i:e_i] = bass + chord * arp_env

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
            from opengen.config import is_strict_no_placeholder
            from opengen.domain.errors import MissingBackendError

            if is_strict_no_placeholder():
                raise MissingBackendError(
                    "No local music generator backend (ACE-Step/MusicGen) is installed. Run `opengen init` to configure one."
                )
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
