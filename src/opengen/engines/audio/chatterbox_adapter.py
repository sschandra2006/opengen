"""
Resemble AI Chatterbox TTS & Paralinguistic Voice Cloning Adapter.
Provides human-grade emotional prosody ([laugh], [sigh], [chuckle]) gated by CapabilityMatrix.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Optional

from opengen.hardware.capabilities import CapabilityMatrix

logger = logging.getLogger(__name__)


def _map_paralinguistic_cues(text: str) -> str:
    """Normalizes AudioTimingDirector cues to Chatterbox-compatible inline tags."""
    cleaned = re.sub(r"\[gasp\]", "[gasp]", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\[pause\]", "...", cleaned, flags=re.IGNORECASE)
    return cleaned


class ChatterboxAdapter:
    """Lazy-loading Resemble AI Chatterbox adapter for expressive human TTS."""

    _model = None

    @classmethod
    def is_available(cls) -> bool:
        caps = CapabilityMatrix.snapshot()
        pkgs = caps.get("packages", {})
        return bool(pkgs.get("chatterbox") and pkgs.get("torch_cuda"))

    @classmethod
    def synthesize(
        cls,
        text: str,
        output_wav_path: str,
        audio_prompt_path: Optional[str] = None,
        exaggeration: float = 0.55,
        cfg_weight: float = 0.5,
    ) -> str:
        if not cls.is_available():
            raise RuntimeError("Chatterbox TTS requires chatterbox package + CUDA GPU.")
        import torch
        import torchaudio
        from chatterbox.tts import ChatterboxTTS

        if cls._model is None:
            cls._model = ChatterboxTTS.from_pretrained(device="cuda")

        script = _map_paralinguistic_cues(text)
        kwargs = {"exaggeration": exaggeration, "cfg_weight": cfg_weight}
        if audio_prompt_path and Path(audio_prompt_path).exists():
            kwargs["audio_prompt_path"] = audio_prompt_path

        wav = cls._model.generate(script, **kwargs)
        out = Path(output_wav_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        torchaudio.save(str(out), wav.cpu() if isinstance(wav, torch.Tensor) else wav, cls._model.sr)
        return str(out)
