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


def _score_ollama_tag(tag: str) -> tuple:
    """Ranks compact Ollama tags algorithmically by parameter sweet-spot, generation, and size (zero hardcoded allowlists)."""
    import re
    from opengen.providers.discovery import parse_parameter_billions
    param_b = parse_parameter_billions(tag) or 0.0
    sweet_spot = 2 if 3.5 <= param_b <= 9.0 else (1 if param_b > 9.0 else 0)
    base = tag.split(":", 1)[0].lower()
    gen_match = re.findall(r"(\d+(?:\.\d+)?)", base)
    gen = float(gen_match[-1]) if gen_match else 0.0
    is_instruct = 1 if ("qwen" in base or "instruct" in base or "chat" in base) else 0
    return (sweet_spot, gen, is_instruct, param_b, tag)


def _pick_best_ollama(tags: List[str], discovered: Optional[List[Any]] = None) -> Optional[str]:
    if not tags:
        return None
    from opengen.providers.discovery import DynamicModelCatalog
    if discovered:
        best = DynamicModelCatalog.pick_best_local(discovered)
        if best is not None:
            return best.model_id.removeprefix("ollama/")
    return max(tags, key=_score_ollama_tag)


class CapabilityMatrix:
    """Cached capability prober for local LLMs, GPU encoders, and specialized tools."""

    @classmethod
    def clear_cache(cls) -> None:
        cls.snapshot.cache_clear()

    @classmethod
    @lru_cache(maxsize=1)
    def snapshot(cls) -> Dict[str, Any]:
        from opengen.hardware.bootstrap import ToolchainBootstrapper
        from opengen.providers.discovery import DynamicModelCatalog
        ollama_models = _probe_ollama()
        discovered_ollama = DynamicModelCatalog.probe_ollama(inspect_details=True) if ollama_models else []
        binaries = {
            name: (ToolchainBootstrapper.resolve_binary(name) is not None)
            for name in (
                "ffmpeg", "ffprobe", "typst", "d2", "bun", "node", "libreoffice", "soffice",
                "blender", "forma", "sculta", "hullyeah", "bonedry", "jolteon", "freecadcmd",
                "manim", "vtracer", "remotion",
            )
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
            "ollama_metadata": [
                {"id": m.model_id, "param_b": m.param_billions, "tier": m.parameter_tier, "capabilities": m.capabilities}
                for m in discovered_ollama
            ],
            "best_local_llm": _pick_best_ollama(ollama_models, discovered_ollama),
            "ffmpeg_nvenc": _probe_nvenc(),
            "binaries": binaries,
            "packages": packages,
            "services": services,
        }

    @classmethod
    def refresh(cls) -> Dict[str, Any]:
        cls.snapshot.cache_clear()
        return cls.snapshot()
