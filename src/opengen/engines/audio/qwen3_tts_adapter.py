"""Lazy Apache-2.0 Qwen3-TTS local voice-cloning adapter."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Optional

from opengen.domain.errors import MissingBackendError


class Qwen3TTSAdapter:
    """Open-weight Apache-2.0 TTS & voice cloning adapter (optional install)."""

    license = "Apache-2.0"
    commercial_safe = True
    min_mem_gb = 2.0

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("qwen_tts") is not None

    @classmethod
    def synthesize(
        cls,
        text: str,
        output_wav_path: str,
        ref_audio_path: Optional[str] = None,
    ) -> str:
        if not cls.is_available():
            raise MissingBackendError(
                "Qwen3-TTS is not installed. Run `opengen init` or install the optional `qwen_tts` package."
            )
        out = Path(output_wav_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        import qwen_tts  # type: ignore[import-not-found]
        return str(qwen_tts.synthesize(text=text, output_path=str(out), ref_audio=ref_audio_path))
