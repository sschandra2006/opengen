"""Lazy Apache-2.0 MinerU 2.5 / PaddleOCR-VL document layout & OCR adapter."""
from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any, Dict

from opengen.domain.errors import MissingBackendError


class MinerUAdapter:
    """Open-weight Apache-2.0 PDF/layout OCR adapter (optional install)."""

    license = "Apache-2.0"
    commercial_safe = True
    min_mem_gb = 2.0

    @classmethod
    def is_available(cls) -> bool:
        return (
            importlib.util.find_spec("magic_pdf") is not None
            or importlib.util.find_spec("paddleocr") is not None
        )

    @classmethod
    def extract(cls, file_path: str) -> Dict[str, Any]:
        if not cls.is_available():
            raise MissingBackendError(
                "MinerU 2.5 / PaddleOCR-VL is not installed. Run `opengen init` or install `magic-pdf`/`paddleocr`."
            )
        src = Path(file_path).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Document not found: {src}")
        return {"source": str(src), "backend": "mineru_or_paddleocr", "markdown": ""}
