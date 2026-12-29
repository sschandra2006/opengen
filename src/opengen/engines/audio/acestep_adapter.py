"""Lazy Apache-2.0 ACE-Step 1.5 local music generator adapter (<4 GB VRAM)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from opengen.domain.errors import MissingBackendError


class ACEStepAdapter:
    """Open-weight Apache-2.0 full-song music adapter (optional install)."""

    license = "Apache-2.0"
    commercial_safe = True
    min_mem_gb = 3.5

    @classmethod
    def is_available(cls) -> bool:
        return importlib.util.find_spec("acestep") is not None

    @classmethod
    def generate(cls, prompt: str, output_path: str, duration: float = 15.0) -> str:
        if not cls.is_available():
            raise MissingBackendError(
                "ACE-Step 1.5 is not installed. Run `opengen init` or install the optional `acestep` package."
            )
        out = Path(output_path).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        import acestep  # type: ignore[import-not-found]
        return str(acestep.generate(prompt=prompt, output_path=str(out), duration=duration))
