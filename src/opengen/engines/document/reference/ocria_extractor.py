"""
Lightweight Tier 0/1 CPU Document & Table Extractor (ocria nano-1 -> RapidOCR -> PyMuPDF).
Uses ~8.1M-parameter ocria nano-1 when installed, falls back to RapidOCR ONNX on
image inputs and low-text scanned PDFs, and uses PyMuPDFExtractor for native PDFs.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List

from opengen.hardware.capabilities import CapabilityMatrix

logger = logging.getLogger(__name__)
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}


class OcriaExtractor:
    """Capability-gated adapter for ultra-compact CPU document parsing and OCR."""

    _rapidocr_instance = None

    @classmethod
    def is_available(cls) -> bool:
        return bool(CapabilityMatrix.snapshot().get("packages", {}).get("ocria"))

    @classmethod
    def is_rapidocr_available(cls) -> bool:
        return bool(CapabilityMatrix.snapshot().get("packages", {}).get("rapidocr"))

    @classmethod
    def _ocr_with_rapidocr(cls, target_path: Path) -> Dict[str, Any]:
        from rapidocr import RapidOCR

        if cls._rapidocr_instance is None:
            cls._rapidocr_instance = RapidOCR()
        engine = cls._rapidocr_instance
        pages_out: List[Dict[str, Any]] = []
        if target_path.suffix.lower() in _IMAGE_EXTS:
            res = engine(str(target_path))
            txts = list(getattr(res, "txts", None) or [])
            scores = list(getattr(res, "scores", None) or [])
            conf = round(sum(scores) / len(scores), 3) if scores else 0.9
            pages_out.append({"page": 1, "text": "\n".join(str(t) for t in txts), "confidence": conf})
        else:
            import pymupdf
            with pymupdf.open(str(target_path)) as doc:
                for idx, page in enumerate(doc, start=1):
                    pix = page.get_pixmap(dpi=150)
                    res = engine(pix.tobytes("png"))
                    txts = list(getattr(res, "txts", None) or [])
                    scores = list(getattr(res, "scores", None) or [])
                    conf = round(sum(scores) / len(scores), 3) if scores else 0.9
                    pages_out.append({"page": idx, "text": "\n".join(str(t) for t in txts), "confidence": conf})

        full_text = "\n\n".join(p["text"] for p in pages_out if p["text"]).strip()
        return {
            "pages": pages_out,
            "tables": [],
            "headings": [],
            "full_text": full_text,
            "ocr_used": True,
            "extractor": "rapidocr_onnx",
            "total_pages": max(1, len(pages_out)),
        }

    @classmethod
    def extract_document(cls, file_path: str) -> Dict[str, Any]:
        p = Path(file_path).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Document not found: {p}")

        if cls.is_available():
            try:
                import ocria
                res = ocria.parse(str(p)) if hasattr(ocria, "parse") else {}
                text = res.get("text", "") if isinstance(res, dict) else str(res)
                return {
                    "pages": [{"page": 1, "text": text, "confidence": 0.94}],
                    "tables": res.get("tables", []) if isinstance(res, dict) else [],
                    "headings": res.get("headings", []) if isinstance(res, dict) else [],
                    "full_text": text,
                    "ocr_used": True,
                    "extractor": "ocria_nano_1",
                    "total_pages": res.get("pages", 1) if isinstance(res, dict) else 1,
                }
            except Exception as exc:
                logger.warning(f"ocria nano-1 parse skipped ({exc}); falling back.")

        if p.suffix.lower() in _IMAGE_EXTS and cls.is_rapidocr_available():
            return cls._ocr_with_rapidocr(p)

        from opengen.engines.document.reference.pymupdf_extractor import PyMuPDFExtractor
        pdf_res = PyMuPDFExtractor.extract_document(str(p))
        avg_chars = len(pdf_res.get("full_text", "").strip()) / max(1, int(pdf_res.get("total_pages", 1)))
        if avg_chars < 40 and cls.is_rapidocr_available():
            try:
                return cls._ocr_with_rapidocr(p)
            except Exception as exc:
                logger.warning(f"RapidOCR PDF scan skipped ({exc}); using PyMuPDF result.")
        return pdf_res
