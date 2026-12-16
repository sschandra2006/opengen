"""
Compact Local Vision Tagger (Ollama VLM -> OpenCV Heuristic Fallback).
Annotates extracted keyframes locally ($0 cloud credits) so downstream
planners receive concise visual tags rather than raw image payloads.
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Dict, Optional
import httpx

from opengen.config import settings
from opengen.hardware.capabilities import CapabilityMatrix

_VISION_MODELS = ("qwen2.5vl:3b", "qwen2.5vl:7b", "llama3.2-vision:11b", "moondream:latest", "moondream", "llava:7b")


class LocalVisionTagger:
    """Annotates video frames or photos via local Ollama VLM or OpenCV color/contrast heuristics."""

    @classmethod
    def pick_local_vlm(cls) -> Optional[str]:
        caps = CapabilityMatrix.snapshot()
        if not caps.get("ollama_online"):
            return None
        tags = caps.get("ollama_models") or []
        for cand in _VISION_MODELS:
            if cand in tags:
                return cand
        for tag in tags:
            if any(k in tag.lower() for k in ("vl", "vision", "moondream", "llava")):
                return tag
        return None

    @classmethod
    def _opencv_descriptor(cls, image_bytes: bytes) -> Dict[str, Any]:
        import cv2
        import numpy as np

        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            return {"caption": "Unreadable visual frame", "backend": "opencv_heuristic", "is_fallback": True}

        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        luma = float(np.mean(gray))
        contrast = float(np.std(gray))
        tone = "dark moody" if luma < 75 else ("bright high-key" if luma > 175 else "balanced studio")
        depth = "high-contrast" if contrast > 55 else "soft contrast"
        b, g, r = [float(np.mean(img[:, :, i])) for i in range(3)]
        warmth = "warm palette" if r > b + 12 else ("cool palette" if b > r + 12 else "neutral tones")
        return {
            "caption": f"{tone}, {depth}, {warmth}",
            "backend": "opencv_heuristic",
            "is_fallback": True,
            "fallback_reason": "no_local_vlm_available",
        }

    @classmethod
    def caption_frame(
        cls,
        image_input: Any,
        prompt: str = "Describe subject, lighting, and background in <=18 words.",
    ) -> Dict[str, Any]:
        """Accepts Path/str or raw PNG/JPG bytes and returns compact visual caption."""
        raw_bytes = Path(image_input).read_bytes() if isinstance(image_input, (str, Path)) else bytes(image_input)
        vlm = cls.pick_local_vlm()
        if vlm:
            try:
                url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
                payload = {
                    "model": vlm,
                    "prompt": prompt,
                    "images": [base64.b64encode(raw_bytes).decode("ascii")],
                    "stream": False,
                    "keep_alive": "0s",
                }
                with httpx.Client(timeout=12.0) as client:
                    res = client.post(url, json=payload)
                    res.raise_for_status()
                    txt = str(res.json().get("response", "")).strip()
                    if txt:
                        return {"caption": txt[:200], "backend": f"ollama/{vlm}", "is_fallback": False, "fallback_reason": None}
            except Exception:
                pass
        return cls._opencv_descriptor(raw_bytes)
