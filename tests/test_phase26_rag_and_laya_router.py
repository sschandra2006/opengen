"""Phase 26 tests: Tool RAG Top-K pruning, Laya / DecisionSwitchRouter, and AIOrchestrator integration."""
from unittest.mock import MagicMock

from opengen.orchestrator.dispatcher import ToolExecutionResult
from opengen.orchestrator.orchestrator import AIOrchestrator
from opengen.orchestrator.pre_router import DecisionSwitchRouter, LayaDecisionAdapter, ToolRAGIndex
from opengen.orchestrator.tools import ENGINE_TOOLS


def test_tool_rag_prunes_to_top3_under_latency_budget():
    idx = ToolRAGIndex()
    pruned, scores = idx.retrieve_top_tools("Create an Excel spreadsheet workbook xlsx for Q4 budget", ENGINE_TOOLS, top_k=3)
    assert len(pruned) == 3
    names = [t["function"]["name"] for t in pruned]
    assert names[0] == "generate_spreadsheet"
    assert scores[0][1] >= 0.85

    router = DecisionSwitchRouter(rag_index=idx)
    dec = router.route("Create an Excel spreadsheet workbook xlsx for Q4 budget", ENGINE_TOOLS)
    assert dec.mode == "direct_switch"
    assert dec.selected_tool == "generate_spreadsheet"
    assert dec.latency_ms < 250.0


def test_compound_prompt_forces_rag_pruned_llm_not_direct_switch():
    router = DecisionSwitchRouter()
    dec = router.route(
        "Create a presentation pitch deck and then create a flowchart diagram from it",
        ENGINE_TOOLS,
        top_k=3,
    )
    assert dec.mode == "rag_pruned_llm"
    assert len(dec.pruned_tools) == 3
    assert dec.direct_tool_calls == []


def test_laya_adapter_override_dispatches_laya_switch():
    class _StubLaya(LayaDecisionAdapter):
        def classify(self, prompt, candidate_tools):
            return ("generate_ui", 0.96, "laya_stub")

    router = DecisionSwitchRouter(laya_adapter=_StubLaya())
    dec = router.route("Need a crisp SaaS UI dashboard page", ENGINE_TOOLS)
    assert dec.mode == "laya_switch"
    assert dec.selected_tool == "generate_ui"
    assert dec.backend == "laya_stub"
    assert dec.direct_tool_calls[0]["function"]["name"] == "generate_ui"


def test_ai_orchestrator_bypasses_turn1_on_direct_switch_and_prunes_on_complex():
    mock_prov = MagicMock()
    mock_disp = MagicMock()
    mock_disp.dispatch.return_value = ToolExecutionResult(
        tool_call_id="call_1",
        tool_name="generate_spreadsheet",
        engine="spreadsheet",
        success=True,
        files=[{"type": "xlsx", "path": "output/spreadsheets/budget.xlsx", "size": 2048}],
        message="Created budget workbook",
    )

    orch = AIOrchestrator(provider_mgr=mock_prov, dispatcher=mock_disp)
    res = orch.chat("Create an Excel spreadsheet xlsx for SaaS revenue forecast")
    assert res.success is True
    assert orch.last_route_decision.mode == "direct_switch"
    # Turn 1 skipped, only Turn 2 summary call made with tools=None
    assert mock_prov.chat_with_tools.call_count == 1
    assert mock_prov.chat_with_tools.call_args.kwargs["tools"] is None

    mock_prov.reset_mock()
    res2 = orch.chat("Create a presentation and then generate a diagram")
    assert orch.last_route_decision.mode == "rag_pruned_llm"
    assert mock_prov.chat_with_tools.call_count >= 1
    passed_tools = mock_prov.chat_with_tools.call_args_list[0].kwargs["tools"]
    assert len(passed_tools) == 3
