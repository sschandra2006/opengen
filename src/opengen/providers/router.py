"""
Complexity-Tiered Local-First Model Router for OpenGen.
Routes trivial/small tasks to verified local Ollama models (0 cloud credits)
and preserves frontier models strictly for complex multi-step reasoning.
"""
from __future__ import annotations

from typing import Any, Dict, Optional, Type
from pydantic import BaseModel

from opengen.hardware.capabilities import CapabilityMatrix
from opengen.hardware.governor import hardware_governor
from opengen.providers.registry import MODEL_REGISTRY

SMALL_PATTERNS = ("1b", "1.5b", "3b", "4b", "7b", "8b", "mini", "haiku", "flash")
TINY_PATTERNS = ("1b", "1.5b", "3b", "4b")


def infer_parameter_tier(model_name: str) -> str:
    cap = MODEL_REGISTRY.get(model_name)
    if cap is not None:
        return cap.parameter_tier
    low = model_name.lower()
    if any(p in low for p in TINY_PATTERNS):
        return "tiny"
    if any(p in low for p in SMALL_PATTERNS):
        return "small"
    if "ollama/" in low or "local/" in low:
        return "small"
    return "frontier"


def classify_task_complexity(
    prompt: str,
    response_model: Type[BaseModel],
    explicit: str = "auto",
) -> str:
    if explicit in {"trivial_local", "structured_compact", "complex_reasoning"}:
        return explicit
    field_count = len(getattr(response_model, "model_fields", {}))
    if len(prompt) < 1200 and field_count <= 5:
        return "trivial_local"
    if len(prompt) < 4000 and field_count <= 10:
        return "structured_compact"
    return "complex_reasoning"


def resolve_execution_model(
    requested_model: str,
    task_complexity: str,
    capabilities: Optional[Dict[str, Any]] = None,
) -> str:
    """Routes trivial and compact-structured tasks to live local Ollama if hardware policy permits."""
    if requested_model.startswith(("ollama/", "local/", "vllm/")):
        return requested_model
    if task_complexity == "complex_reasoning":
        return requested_model
    caps = capabilities or CapabilityMatrix.snapshot()
    best_local = caps.get("best_local_llm")
    if not (caps.get("ollama_online") and best_local):
        return requested_model
    local_id = f"ollama/{best_local}"
    local_tier = infer_parameter_tier(local_id)
    if task_complexity == "trivial_local":
        if hardware_governor.policy.allow_local_llm or local_tier == "tiny":
            return local_id
    elif task_complexity == "structured_compact" and local_tier in {"small", "mid", "frontier"}:
        if hardware_governor.policy.allow_local_llm:
            return local_id
    return requested_model


def is_local_model(model_name: str) -> bool:
    return model_name.startswith(("ollama/", "local/", "vllm/"))
