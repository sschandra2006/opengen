"""
Live Device & Software Capability Matrix for OpenGen.
Probes local runtimes, Ollama models, NVENC encoding, and optional engines once
so generators route small tasks locally at 0 cloud credits without crashing.
"""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
from functools import lru_cache
from typing import Any, Dict, List, Optional
import httpx

from opengen.config import settings

OLLAMA_RANK = (
    "qwen3:8b", "qwen3:4b", "qwen2.5:7b", "qwen2.5:3b",
    "qwen2.5:1.5b", "llama3.2:3b", "llama3.2:1b", "deepseek-r1:7b", "deepseek-r1:1.5b",
)


def _probe_nvenc() -> bool:
    from opengen.hardware.bootstrap import ToolchainBootstrapper
    ffmpeg_bin = ToolchainBootstrapper.resolve_binary("ffmpeg")
    if not ffmpeg_bin:
        return False
    try:
        res = subprocess.run(
            [ffmpeg_bin, "-nostdin", "-f", "lavfi", "-i", "nullsrc=s=64x64:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5,
        )
        return res.returncode == 0
    except Exception:
        return False


def _probe_ollama(base_url: Optional[str] = None) -> List[str]:
    url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
    try:
        with httpx.Client(timeout=1.0) as client:
            res = client.get(f"{url}/api/tags")
            if res.status_code == 200:
                return [m["name"] for m in (res.json().get("models") or []) if m.get("name")]
    except Exception:
        pass
    return []


def _probe_http(url: str) -> bool:
    try:
        with httpx.Client(timeout=0.6) as client:
            return client.get(url).status_code < 500
    except Exception:
        return False


def _has_pkg(name: str) -> bool:
    import sys
    if name in sys.modules:
        return sys.modules[name] is not None
    try:
        return importlib.util.find_spec(name) is not None
    except ValueError:
        return True


def _has_cuda() -> bool:
    try:
        import torch
        return bool(torch.cuda.is_available())
    except Exception:
        return False


def _pick_best_ollama(tags: List[str]) -> Optional[str]:
    if not tags:
        return None
    for cand in OLLAMA_RANK:
        if cand in tags:
            return cand
    return tags[0]


class CapabilityMatrix:
    """Cached capability prober for local LLMs, GPU encoders, and specialized tools."""

    @classmethod
    def clear_cache(cls) -> None:
        cls.snapshot.cache_clear()

    @classmethod
    @lru_cache(maxsize=1)
    def snapshot(cls) -> Dict[str, Any]:
        from opengen.hardware.bootstrap import ToolchainBootstrapper
        ollama_models = _probe_ollama()
        binaries = {
            name: (ToolchainBootstrapper.resolve_binary(name) is not None)
            for name in ("ffmpeg", "ffprobe", "typst", "bun", "node", "libreoffice", "soffice", "blender", "forma", "manim", "vtracer", "remotion")
        }
        packages = {
            "torch_cuda": _has_cuda(),
            "diffusers": _has_pkg("diffusers"),
            "faster_whisper": _has_pkg("faster_whisper"),
            "whisperx": _has_pkg("whisperx"),
            "rapidocr": _has_pkg("rapidocr") or _has_pkg("rapidocr_onnxruntime"),
            "docling": _has_pkg("docling"),
            "chatterbox": _has_pkg("chatterbox"),
            "f5_tts": _has_pkg("f5_tts"),
            "vtracer_py": _has_pkg("vtracer"),
            "ocria": _has_pkg("ocria"),
            "unlimitedsvg": _has_pkg("unlimitedsvg"),
            "manim_py": _has_pkg("manim"),
        }
        services = {
            "ollama": len(ollama_models) > 0,
            "voicestudio": _probe_http("http://127.0.0.1:3900/health"),
            "comfyui": _probe_http("http://127.0.0.1:8188/system_stats"),
        }
        return {
            "ollama_online": services["ollama"],
            "ollama_models": ollama_models,
            "best_local_llm": _pick_best_ollama(ollama_models),
            "ffmpeg_nvenc": _probe_nvenc(),
            "binaries": binaries,
            "packages": packages,
            "services": services,
        }

    @classmethod
    def refresh(cls) -> Dict[str, Any]:
        cls.snapshot.cache_clear()
        return cls.snapshot()
