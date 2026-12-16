"""
3-Layer Complexity-Tiered Local-First Model Router for OpenGen.
Supports:
  - Layer 1 ('local'): built-in engines + <=8B local models (0 cloud credits)
  - Layer 2 ('hybrid'): 14B+ mid models paired with Layer-1 local tools/sub-tasks
  - Layer 3 ('frontier'): flagship models owning holistic reasoning + local offload for small tasks
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional, Type
from pydantic import BaseModel

from opengen.config import settings
from opengen.hardware.capabilities import CapabilityMatrix
from opengen.hardware.governor import hardware_governor
from opengen.providers.discovery import parse_parameter_billions, tier_from_billions
from opengen.providers.registry import MODEL_REGISTRY

TINY_HINTS = ("nano", "micro", "tiny", "1b", "1.5b", "2b", "3b", "4b")
SMALL_HINTS = ("mini", "haiku", "flash-lite", "flash", "7b", "8b", "9b")


def infer_parameter_tier(model_name: str, discovered_billions: Optional[float] = None) -> str:
    if discovered_billions is not None:
        return tier_from_billions(discovered_billions)
    cap = MODEL_REGISTRY.get(model_name)
    if cap is not None:
        return cap.parameter_tier
    parsed_b = parse_parameter_billions(model_name)
    if parsed_b is not None:
        return tier_from_billions(parsed_b)
    low = model_name.lower()
    if any(p in low for p in TINY_HINTS):
        return "tiny"
    if any(p in low for p in SMALL_HINTS):
        return "small"
    if model_name.startswith(("ollama/", "local/")):
        return "small"
    return "frontier"


def active_architecture_layer(requested_model: str = "", explicit_layer: Optional[str] = None) -> str:
    """Resolves active 3-layer operating mode: local | hybrid | frontier."""
    raw = (explicit_layer or os.environ.get("OPENGEN_LAYER") or settings.ARCHITECTURE_LAYER or "auto").lower().strip()
    if raw in {"local", "hybrid", "frontier"}:
        return raw
    tier = infer_parameter_tier(requested_model or settings.DEFAULT_PRIMARY_MODEL)
    if is_local_model(requested_model) and tier in {"tiny", "small"}:
        return "local"
    if tier == "mid":
        return "hybrid"
    if requested_model and not is_local_model(requested_model) and tier == "frontier":
        return "frontier"
    has_cloud = bool(settings.OPENAI_API_KEY or settings.ANTHROPIC_API_KEY or settings.GEMINI_API_KEY or settings.DEEPSEEK_API_KEY)
    return "frontier" if has_cloud else ("hybrid" if tier == "mid" else "local")


def classify_task_complexity(
    prompt: str,
    response_model: Type[BaseModel],
    explicit: str = "auto",
) -> str:
    if explicit in {"trivial_local", "structured_compact", "complex_reasoning"}:
        return explicit
    field_count = len(getattr(response_model, "model_fields", {}))
    creative_hint = any(k in prompt.lower() for k in ("landing", "architecture", "report", "whitepaper", "strategy", "pitch", "article"))
    if creative_hint and field_count >= 3:
        return "complex_reasoning"
    if len(prompt) < 1200 and field_count <= 5:
        return "trivial_local"
    if len(prompt) < 4000 and field_count <= 10:
        return "structured_compact"
    return "complex_reasoning"


def resolve_execution_model(
    requested_model: str,
    task_complexity: str,
    capabilities: Optional[Dict[str, Any]] = None,
    layer: Optional[str] = None,
) -> str:
    """Routes subtasks cleanly across Layer 1 (local), Layer 2 (14B+ hybrid), and Layer 3 (frontier)."""
    mode = active_architecture_layer(requested_model, explicit_layer=layer)
    caps = capabilities or CapabilityMatrix.snapshot()
    best_local = caps.get("best_local_llm")
    local_id = f"ollama/{best_local}" if (caps.get("ollama_online") and best_local) else None

    local_tier = infer_parameter_tier(local_id) if local_id else "frontier"

    if mode == "local":
        return local_id or requested_model

    if mode == "frontier":
        if local_id and task_complexity == "trivial_local" and (hardware_governor.policy.allow_local_llm or local_tier == "tiny"):
            return local_id
        if local_id and task_complexity == "structured_compact" and local_tier in {"small", "mid", "frontier"} and hardware_governor.policy.allow_local_llm:
            return local_id
        return requested_model

    # Hybrid (Layer 2 - 14B+): offload mechanical tiny jobs to smaller local if <=8B, keep structured/complex on requested 14B+
    req_tier = infer_parameter_tier(requested_model)
    if task_complexity == "complex_reasoning":
        if req_tier in {"tiny", "small"} and local_id and local_tier in {"mid", "frontier"}:
            return local_id
        return requested_model
    if local_id and task_complexity == "trivial_local" and (hardware_governor.policy.allow_local_llm or local_tier == "tiny"):
        return local_id
    if is_local_model(requested_model):
        return requested_model
    if local_id and task_complexity == "structured_compact" and local_tier in {"small", "mid", "frontier"} and hardware_governor.policy.allow_local_llm:
        return local_id
    return requested_model


def is_local_model(model_name: str) -> bool:
    return model_name.startswith(("ollama/", "local/", "vllm/"))
