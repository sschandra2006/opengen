"""
Kokoro ONNX Local CPU Text-to-Speech Adapter for Engine 6 (Audio Studio).
Discovers kokoro-v1.0.onnx and voices-v1.0.bin via environment variables or
workspace/package relative paths without hardcoding external machine directories.
"""
import importlib.util
import os
import wave
from pathlib import Path
from typing import Optional, Tuple

_VOICE_MAP = {
    "narrator": "am_adam",
    "male": "am_adam",
    "female": "af_heart",
    "conversational": "af_bella",
    "authoritative": "am_michael",
}


class KokoroOnnxAdapter:
    """Fast local neural TTS adapter powered by kokoro-onnx and ONNX Runtime."""

    _session_cache: dict = {}

    @classmethod
    def resolve_model_paths(cls) -> Tuple[Optional[Path], Optional[Path]]:
        """Resolves ONNX model and voice pack locations from env or relative dirs."""
        env_model = os.getenv("OPENGEN_KOKORO_MODEL", "").strip()
        env_voices = os.getenv("OPENGEN_KOKORO_VOICES", "").strip()
        if env_model and env_voices:
            m_p, v_p = Path(env_model), Path(env_voices)
            if m_p.exists() and v_p.exists():
                return m_p, v_p

        roots = [
            Path.cwd(),
            Path(__file__).resolve().parents[4],
            Path(__file__).resolve().parents[3],
        ]
        for root in roots:
            for sub in ("data/models/kokoro", "models/kokoro", "assets/models/kokoro", "kokoro"):
                m_cand = root / sub / "kokoro-v1.0.onnx"
                v_cand = root / sub / "voices-v1.0.bin"
                if m_cand.exists() and v_cand.exists():
                    return m_cand, v_cand
        return None, None

    @classmethod
    def is_available(cls) -> bool:
        """True when kokoro_onnx and ONNX weights are locally present."""
        if not importlib.util.find_spec("kokoro_onnx"):
            return False
        m_p, v_p = cls.resolve_model_paths()
        return m_p is not None and v_p is not None

    @classmethod
    def _write_wav(cls, out_path: Path, samples, sample_rate: int) -> None:
        try:
            import soundfile as sf
            sf.write(str(out_path), samples, sample_rate)
            return
        except Exception:
            import numpy as np
            pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
            with wave.open(str(out_path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(pcm.tobytes())

    @classmethod
    def synthesize(
        cls,
        text: str,
        output_wav_path: str,
        voice: str = "narrator",
        speed: float = 1.0,
        lang: str = "en-us",
    ) -> str:
        """Generates natural speech WAV from text via Kokoro ONNX."""
        m_p, v_p = cls.resolve_model_paths()
        if not m_p or not v_p:
            raise FileNotFoundError("Kokoro ONNX model weights not configured.")

        from kokoro_onnx import Kokoro
        key = (str(m_p), str(v_p))
        kokoro = cls._session_cache.get(key)
        if kokoro is None:
            kokoro = Kokoro(str(m_p), str(v_p))
            cls._session_cache[key] = kokoro
        resolved_voice = _VOICE_MAP.get(voice.lower(), voice if "_" in voice else "af_heart")
        samples, sr = kokoro.create(text, voice=resolved_voice, speed=speed, lang=lang)

        out = Path(output_wav_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        cls._write_wav(out, samples, int(sr))
        return str(out)
