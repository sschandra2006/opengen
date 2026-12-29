"""Phase 1 tests: CapabilityMatrix, complexity-tiered local-first routing, and small-LLM parity."""
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from pydantic import BaseModel

from opengen.hardware.capabilities import _pick_best_ollama
from opengen.providers.exemplars import build_compact_schema_json, get_exemplar_for_model
from opengen.providers.router import classify_task_complexity, infer_parameter_tier, resolve_execution_model
from opengen.providers.manager import ProviderManager
from opengen.domain.presentation import PresentationDeckSpec


class TinyOut(BaseModel):
    title: str
    hook: str


def test_pick_best_ollama_prefers_compact_qwen():
    assert _pick_best_ollama(["llama3.2:1b", "qwen3:4b", "qwen2.5:7b"]) == "qwen3:4b"
    assert _pick_best_ollama(["custom:latest"]) == "custom:latest"
    assert _pick_best_ollama([]) is None


def test_compact_schema_strips_descriptions_and_selects_exemplar():
    compact = build_compact_schema_json(PresentationDeckSpec, compact=True)
    full = build_compact_schema_json(PresentationDeckSpec, compact=False)
    assert len(compact) < len(full)
    assert get_exemplar_for_model(PresentationDeckSpec) is not None


def test_complexity_router_routes_small_tasks_to_local_ollama():
    caps = {"ollama_online": True, "best_local_llm": "qwen3:4b"}
    c = classify_task_complexity("Write a punchy hook for AI ops", TinyOut)
    assert c == "trivial_local"
    assert resolve_execution_model("gemini/gemini-2.5-flash", c, capabilities=caps) == "ollama/qwen3:4b"
    assert resolve_execution_model("gemini/gemini-2.5-flash", "complex_reasoning", capabilities=caps) == "gemini/gemini-2.5-flash"
    assert infer_parameter_tier("ollama/qwen3:4b") == "tiny"
    assert infer_parameter_tier("anthropic/claude-3-7-sonnet") == "frontier"


def test_provider_manager_injects_exemplar_and_zero_cost_for_local():
    mgr = ProviderManager(default_model="gemini/gemini-2.5-flash")
    fake_resp = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"title":"Fast","hook":"Ship 3x"}'))],
        usage=SimpleNamespace(prompt_tokens=40, completion_tokens=15),
    )
    fake_litellm = MagicMock()
    fake_litellm.completion.return_value = fake_resp
    with patch.dict(sys.modules, {"litellm": fake_litellm}):
        with patch("opengen.providers.router.CapabilityMatrix.snapshot", return_value={"ollama_online": True, "best_local_llm": "qwen3:4b"}):
            out, report = mgr.generate_structured("Make a hook", TinyOut)
    assert out.title == "Fast"
    assert report.model_used == "ollama/qwen3:4b"
    assert report.cost_usd == 0.0
    assert report.local_operations_count == 1
    fmt = fake_litellm.completion.call_args.kwargs.get("format")
    assert fmt == "json" or (isinstance(fmt, dict) and fmt.get("type") == "object" and fmt.get("title") == "TinyOut")
    assert fake_litellm.completion.call_args.kwargs.get("keep_alive") == "0s"
