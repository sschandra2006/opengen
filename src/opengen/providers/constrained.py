"""Native constrained decoding (JSON Schema / GBNF), Qwen3 /no_think & Chain of Draft helpers."""
from __future__ import annotations

from typing import Any, Dict, Type

from pydantic import BaseModel


def build_constrained_decode_kwargs(model: str, response_model: Type[BaseModel]) -> Dict[str, Any]:
    """Returns backend-native JSON schema decoding kwargs for Ollama or OpenAI-compatible servers."""
    low = (model or "").lower()
    schema = response_model.model_json_schema()
    if "ollama" in low:
        return {"format": schema}
    if any(p in low for p in ("openai/", "deepseek/", "openrouter/", "vllm/", "remote/")):
        return {
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": schema,
                    "strict": False,
                },
            }
        }
    return {}


def maybe_apply_no_think(model: str, prompt: str, *, structured: bool = True) -> str:
    """Prepends Qwen3 `/no_think` directive on deterministic structured extraction turns."""
    low = (model or "").lower()
    if not structured or "qwen3" not in low:
        return prompt
    if prompt.lstrip().startswith("/no_think"):
        return prompt
    return f"/no_think\n{prompt}"


def build_chain_of_draft_instruction(max_words_per_step: int = 5) -> str:
    """Returns compact Chain-of-Draft instruction capping intermediate reasoning."""
    limit = max(3, int(max_words_per_step))
    return f"Think briefly using at most {limit} words per step, then emit final JSON only."
