"""Unified 100% open-source ProviderCatalog with entry_points plugin discovery."""
from __future__ import annotations

from dataclasses import dataclass, field
from importlib.metadata import entry_points
from typing import Dict, List, Optional


@dataclass(frozen=True)
class ProviderEntry:
    id: str
    modality: str
    license: str
    commercial_safe: bool = True
    offline_capable: bool = True
    min_mem_gb: float = 0.0
    notes: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


DEFAULT_OPEN_SOURCE_PROVIDERS: tuple[ProviderEntry, ...] = (
    # Local open-weight image & vector engines
    ProviderEntry("comfy_sd15_lora", "image", "CreativeML-OpenRAIL-M", True, True, 3.0, "Local SD 1.5 + LoRA"),
    ProviderEntry("comfy_sdxl_gguf", "image", "CreativeML-OpenRAIL++-M", True, True, 4.5, "Quantized GGUF SDXL"),
    ProviderEntry("comfy_illustrious_xl", "image", "Fair-AI-Public-License-1.0-SD", True, True, 6.0, "Anime SDXL"),
    ProviderEntry("comfy_noobai_xl", "image", "Fair-AI-Public-License-1.0-SD", True, True, 6.0, "Anime SDXL"),
    ProviderEntry("flux_open_weights", "image", "Apache-2.0", True, True, 8.0, "FLUX.1-schnell open weights"),
    ProviderEntry("diagram_engine", "diagram", "Apache-2.0", True, True, 0.0, "Pure-CPU branded SVG"),
    ProviderEntry("d2", "diagram", "MPL-2.0", True, True, 0.0, "Terrastruct D2 CLI"),
    ProviderEntry("vtracer", "image", "MIT", True, True, 0.0, "Raster-to-SVG vectorizer"),
    ProviderEntry("public_ai_optin", "image", "Service-Terms", True, False, 0.0, "Requires OPENGEN_ALLOW_PUBLIC_AI=1"),
    # Local audio, TTS, music & STT
    ProviderEntry("kokoro_82m", "audio", "Apache-2.0", True, True, 0.4, "82M CPU ONNX TTS"),
    ProviderEntry("qwen3_tts", "audio", "Apache-2.0", True, True, 2.0, "Voice cloning TTS"),
    ProviderEntry("f5_tts", "audio", "CC-BY-NC-4.0", False, True, 3.5, "Non-commercial research weights"),
    ProviderEntry("ace_step_1_5", "music", "Apache-2.0", True, True, 3.5, "<4GB VRAM full songs"),
    ProviderEntry("step_audio_editx", "audio", "Apache-2.0", True, True, 4.0, "Local audio editing"),
    ProviderEntry("faster_whisper", "stt", "MIT", True, True, 0.5, "Local int8/fp16 STT"),
    ProviderEntry("edge_tts", "audio", "Online-Free", True, False, 0.0, "Requires internet; blocked offline"),
    # Local video & explainer engines
    ProviderEntry("wan_2_2", "video", "Apache-2.0", True, True, 8.0, "Open-weight T2V/I2V"),
    ProviderEntry("ltx_2_5", "video", "Apache-2.0", True, True, 6.0, "Fast open-weight video"),
    ProviderEntry("manim", "motion", "MIT", True, True, 0.0, "Programmatic math/explainer video"),
    ProviderEntry("motion_canvas", "motion", "MIT", True, True, 0.0, "Programmatic TS explainer video"),
    # Documents & OCR
    ProviderEntry("typst", "document", "Apache-2.0", True, True, 0.0, "Sub-50ms Rust PDF typesetting"),
    ProviderEntry("docling", "ocr", "MIT", True, True, 1.0, "Structured document parsing"),
    ProviderEntry("paddleocr_vl", "ocr", "Apache-2.0", True, True, 1.5, "Vision-language OCR"),
    ProviderEntry("mineru_2_5", "ocr", "Apache-2.0", True, True, 2.0, "High-accuracy PDF/table OCR"),
    # 3D / CAD
    ProviderEntry("trellis_2", "model3d", "MIT", True, True, 6.0, "Image-to-3D mesh"),
    ProviderEntry("hunyuan3d", "model3d", "TENCENT-COMMUNITY", False, True, 6.0, "Region/commercial restrictions apply"),
    ProviderEntry("sculta", "model3d", "MIT", True, True, 0.0, "Zero-GPU parametric CAD"),
    ProviderEntry("freecad", "model3d", "LGPL-2.0", True, True, 0.0, "Open-source parametric CAD"),
    # BYO LLM Brain backends (orchestrator only)
    ProviderEntry("ollama_local", "llm", "MIT", True, True, 1.2, "Local Ollama server"),
    ProviderEntry("llamacpp_local", "llm", "MIT", True, True, 1.0, "Local llama.cpp GGUF server"),
    ProviderEntry("vllm_local", "llm", "Apache-2.0", True, True, 8.0, "Self-hosted vLLM server"),
    ProviderEntry("byo_llm_cloud", "llm", "BYOK", True, False, 0.0, "Optional BYO LLM brain API"),
)


class ProviderCatalog:
    """Registry of pure open-source generation engines plus optional entry_points plugins."""

    def __init__(self, load_plugins: bool = True) -> None:
        self._entries: Dict[str, ProviderEntry] = {e.id: e for e in DEFAULT_OPEN_SOURCE_PROVIDERS}
        if load_plugins:
            self._load_entry_point_plugins()

    def _load_entry_point_plugins(self) -> None:
        try:
            eps = entry_points(group="opengen.providers")
        except TypeError:
            eps = entry_points().get("opengen.providers", [])
        for ep in eps:
            try:
                factory = ep.load()
                loaded = factory() if callable(factory) else factory
                for item in loaded or []:
                    if isinstance(item, ProviderEntry):
                        self._entries[item.id] = item
            except Exception:
                continue

    @property
    def entries(self) -> List[ProviderEntry]:
        return list(self._entries.values())

    def filter(
        self,
        *,
        modality: Optional[str] = None,
        commercial_safe_only: bool = False,
        offline_only: bool = False,
        max_mem_gb: Optional[float] = None,
    ) -> List[ProviderEntry]:
        mod_low = modality.lower().strip() if modality else None
        out: List[ProviderEntry] = []
        for entry in self._entries.values():
            if mod_low and entry.modality.lower() != mod_low:
                continue
            if commercial_safe_only and not entry.commercial_safe:
                continue
            if offline_only and not entry.offline_capable:
                continue
            if max_mem_gb is not None and entry.min_mem_gb > max_mem_gb:
                continue
            out.append(entry)
        return out
