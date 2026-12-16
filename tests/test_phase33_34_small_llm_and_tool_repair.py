"""Phases 33-34 tests: 8B stop-token safety, keep_alive, tier routing, inline arg extraction & tool-call repair."""
import json
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from pydantic import BaseModel

from opengen.config import settings
from opengen.orchestrator.pre_router import build_default_tool_call
from opengen.orchestrator.tools import ENGINE_TOOLS
from opengen.providers.exemplars import EXEMPLARS
from opengen.providers.manager import ProviderManager
from opengen.providers.router import infer_parameter_tier, resolve_execution_model


class _SixFieldSchema(BaseModel):
    a: str
    b: str
    c: str
    d: str
    e: str
    f: str


def test_stop_tokens_allow_fenced_json_and_all_8b_get_small_tier():
    assert "```" not in settings.MAX_STREAM_STOP_TOKENS
    for m in ("ollama/llama3.2:8b", "ollama/dolphin-llama3:8b", "ollama/hermes3:8b", "ollama/qwen3:8b"):
        assert infer_parameter_tier(m) == "small"
    assert infer_parameter_tier("ollama/qwen2.5:14b") == "mid"

    caps = {"ollama_online": True, "best_local_llm": "qwen3:8b"}
    with patch("opengen.providers.router.hardware_governor") as mock_gov:
        mock_gov.policy.allow_local_llm = True
        resolved = resolve_execution_model("gemini/gemini-2.5-flash", "structured_compact", capabilities=caps)
    assert resolved == "ollama/qwen3:8b"


def test_small_8b_keep_alive_and_xml_tool_call_repair():
    mgr = ProviderManager(default_model="ollama/qwen3:8b")
    fake_litellm = MagicMock()
    fake_litellm.completion.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content='{"a":"1","b":"2","c":"3","d":"4","e":"5","f":"6"}'))],
        usage=SimpleNamespace(prompt_tokens=20, completion_tokens=15),
    )
    with patch.dict(sys.modules, {"litellm": fake_litellm}):
        mgr.generate_structured("test", _SixFieldSchema, task_complexity="structured_compact")
    assert fake_litellm.completion.call_args.kwargs.get("keep_alive") == "90s"

    # chat_with_tools repairs <tool_call> text emissions from 8B models cleanly
    fake_litellm.completion.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(
            content='<tool_call>{"name": "generate_diagram", "arguments": {"title": "Flow", "nodes": [{"id": "n1", "label": "Start"}]}}</tool_call>',
            tool_calls=None,
        ))],
        usage=SimpleNamespace(prompt_tokens=30, completion_tokens=20),
    )
    with patch.dict(sys.modules, {"litellm": fake_litellm}):
        msg = mgr.chat_with_tools([{"role": "user", "content": "diagram"}], tools=ENGINE_TOOLS, timeout=15)
    assert fake_litellm.completion.call_args.kwargs.get("timeout") >= 45
    assert msg.tool_calls and msg.tool_calls[0].function.name == "generate_diagram"


def test_inline_spreadsheet_diagram_and_entity_arg_extraction():
    ss_call = build_default_tool_call("generate_spreadsheet", "Excel revenue forecast: Q1 $4k, Q2 $6k, Q3 $9k")
    ss_args = json.loads(ss_call["function"]["arguments"])
    assert len(ss_args["sheets"][0]["rows"]) == 3
    assert ss_args["sheets"][0]["rows"][0] == ["Q1", 4000.0]

    dg_call = build_default_tool_call("generate_diagram", "Client -> API Gateway -> Auth DB")
    dg_args = json.loads(dg_call["function"]["arguments"])
    assert [n["label"] for n in dg_args["nodes"]] == ["Client", "API Gateway", "Auth DB"]
    assert dg_args["nodes"][0]["connect_to"] == ["n2"]

    img_call = build_default_tool_call("generate_image", "portrait of Kiyotaka Ayanokoji")
    img_args = json.loads(img_call["function"]["arguments"])
    assert img_args.get("enable_web_grounding") is True
    assert "_AdCopyLines" in EXEMPLARS
    assert "_DeckOutlineSpec" in EXEMPLARS
