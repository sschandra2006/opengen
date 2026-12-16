"""
Central AI Engine Orchestrator.
Manages the two-turn tool calling loop with Qwen 2.5 7B, validates all execution plans,
coordinates multi-engine DAGs, verifies on-disk file artifacts, and formats verifiable responses.
"""
import json
import logging
import time
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from opengen.providers.manager import ProviderManager, provider_manager
from opengen.orchestrator.tools import ENGINE_TOOLS
from opengen.orchestrator.dispatcher import EngineDispatcher, ToolExecutionResult
from opengen.orchestrator.pre_router import PreSwitchRouter, PreRouteDecision
from opengen.orchestrator.validator import OutputValidator

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are OpenGen, a model-agnostic AI Universal Generation Platform.
Your purpose is to select, execute, and coordinate 11 core generation tools across all OpenGen studios:
1. generate_document (DOCX & PDF reports, whitepapers, letters)
2. generate_presentation (Native 16:9 PPTX presentation decks)
3. generate_image (Photorealistic diffusion, digital art, brand visuals)
4. generate_handwriting (Human handwriting on ruled paper to PDF)
5. generate_video (Motion graphics & direct-response MP4 videos)
6. generate_reels (Vertical 9:16 social reels batch factory)
7. generate_audio (Conversational TTS voiceover mastered to -14 LUFS)
8. generate_ui (Accessible Tailwind/shadcn web UI dashboards & pages)
9. generate_diagram (Vector SVG flowcharts, architecture & sequence diagrams)
10. generate_3d (3D GLB/OBJ/STL assets via Forma pipe expressions)
11. generate_spreadsheet (Styled multi-sheet XLSX & CSV workbooks)

CRITICAL INSTRUCTIONS:
- Whenever a user asks you to create, generate, make, write, draw, or render any file or content, you MUST invoke the appropriate tool(s).
- You can invoke MULTIPLE tools in a single request (e.g., if the user wants a presentation with a custom AI cover image and a companion report).
- Never claim that you generated a file unless the tool was executed and returned an actual verified file path.
- Provide clear, professional summaries of the generated artifacts with download links and file details.
"""


@dataclass
class OrchestrationArtifact:
    engine: str
    file_type: str
    file_path: str
    file_size_bytes: int
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OrchestrationResult:
    user_prompt: str
    response_text: str
    success: bool
    artifacts: List[OrchestrationArtifact] = field(default_factory=list)
    tool_executions: List[ToolExecutionResult] = field(default_factory=list)
    total_execution_time_seconds: float = 0.0
    error: Optional[str] = None


class AIOrchestrator:
    """Master AI Orchestrator coordinating Qwen 2.5 model reasoning and engine execution."""

    def __init__(
        self,
        provider_mgr: Optional[ProviderManager] = None,
        dispatcher: Optional[EngineDispatcher] = None,
        pre_router: Optional[PreSwitchRouter] = None,
    ):
        self.provider_mgr = provider_mgr or provider_manager
        self.dispatcher = dispatcher or EngineDispatcher()
        self.pre_router = pre_router or PreSwitchRouter()
        self.last_route_decision: Optional[PreRouteDecision] = None

    def chat(self, user_prompt: str, history: Optional[List[Dict[str, Any]]] = None) -> OrchestrationResult:
        start_time = time.time()
        messages: List[Dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]

        if history:
            messages.extend(history)

        messages.append({"role": "user", "content": user_prompt})

        logger.info(f"AIOrchestrator received prompt: {user_prompt[:120]}...")

        # Pre-Switch Router: prune tool schemas via Tool RAG or dispatch high-confidence single intents directly
        decision = self.pre_router.route(user_prompt=user_prompt, tools=ENGINE_TOOLS, top_k=3)
        self.last_route_decision = decision
        logger.info(
            f"PreSwitchRouter: mode={decision.mode}, tool={decision.selected_tool}, "
            f"conf={decision.confidence:.2f}, pruned={len(decision.pruned_tools)}/{len(ENGINE_TOOLS)}, "
            f"latency={decision.latency_ms}ms"
        )

        # Turn 1: Direct switch if Laya/hybrid >= 0.85, otherwise call model with Top-K pruned tools
        tool_executions: List[ToolExecutionResult] = []
        artifacts: List[OrchestrationArtifact] = []
        model_msg = None

        if decision.mode in ("direct_switch", "laya_switch") and decision.direct_tool_calls:
            tool_calls = decision.direct_tool_calls
        else:
            try:
                model_msg = self.provider_mgr.chat_with_tools(
                    messages=messages,
                    tools=decision.pruned_tools or ENGINE_TOOLS,
                    temperature=0.1,
                    timeout=15
                )
            except Exception as e:
                logger.warning(f"Remote model query bypassed or offline ({e}). Using deterministic orchestrator intent engine.")
                model_msg = None
            tool_calls = getattr(model_msg, "tool_calls", None) if model_msg else None

        # Fallback intent detection if 7B model replied in text without explicit tool_calls
        if not tool_calls:
            inferred_calls = self._infer_tools_from_prompt(user_prompt)
            if inferred_calls:
                logger.info(f"Model generated no direct tool_calls. Inferred {len(inferred_calls)} call(s) from intent.")
                tool_calls = inferred_calls

        if tool_calls:
            # Build assistant message with tool calls
            assistant_turn = {
                "role": "assistant",
                "content": getattr(model_msg, "content", "") or "",
                "tool_calls": []
            }

            for tc in tool_calls:
                call_id = getattr(tc, "id", None) or (tc.get("id") if isinstance(tc, dict) else f"call_{int(time.time()*1000)}")
                
                if hasattr(tc, "function"):
                    fn_name = tc.function.name
                    raw_args = tc.function.arguments
                elif isinstance(tc, dict):
                    fn_data = tc.get("function", {})
                    fn_name = fn_data.get("name")
                    raw_args = fn_data.get("arguments", "{}")
                else:
                    continue

                if isinstance(raw_args, str):
                    try:
                        parsed_args = json.loads(raw_args)
                    except Exception:
                        parsed_args = {"topic": user_prompt, "prompt": user_prompt, "text": user_prompt, "brief": user_prompt}
                else:
                    parsed_args = raw_args or {}

                assistant_turn["tool_calls"].append({
                    "id": call_id,
                    "type": "function",
                    "function": {"name": fn_name, "arguments": json.dumps(parsed_args)}
                })

                # Execute tool via dispatcher (resolving $prev.* DAG artifact references)
                resolved_args = self._resolve_artifact_refs(parsed_args, artifacts)
                t0 = time.time()
                exec_result = self.dispatcher.dispatch(call_id, fn_name, resolved_args)
                exec_result.execution_time_seconds = round(time.time() - t0, 3)
                tool_executions.append(exec_result)

                for f in exec_result.files:
                    artifacts.append(OrchestrationArtifact(
                        engine=exec_result.engine,
                        file_type=f.get("type", "unknown"),
                        file_path=f.get("path", ""),
                        file_size_bytes=f.get("size", 0),
                        metadata=f
                    ))

            messages.append(assistant_turn)

            # Turn 2: Feed tool results back to Qwen for synthesized human summary
            for res in tool_executions:
                tool_output_json = json.dumps({
                    "success": res.success,
                    "engine": res.engine,
                    "files": res.files,
                    "message": res.message,
                    "error": res.error
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": res.tool_call_id,
                    "content": tool_output_json
                })

            try:
                final_msg = self.provider_mgr.chat_with_tools(
                    messages=messages,
                    tools=None,
                    temperature=0.3,
                    timeout=15
                )
                final_text = getattr(final_msg, "content", "") or ""
            except Exception as e:
                logger.info(f"Turn 2 summary model response bypassed: {e}")
                final_text = self._build_deterministic_summary(tool_executions, artifacts)

        else:
            final_text = getattr(model_msg, "content", "") if model_msg else "I received your request, but no generation engine was triggered."

        total_time = round(time.time() - start_time, 3)
        has_success = any(t.success for t in tool_executions) if tool_executions else False

        # Invariant check: If artifacts exist, append clear file reference block if missing
        if artifacts and "output" not in final_text.lower():
            final_text += "\n\n### 📁 Generated Artifacts:\n"
            for a in artifacts:
                final_text += f"- **{a.file_type.upper()}**: `{a.file_path}` ({a.file_size_bytes:,} bytes)\n"

        return OrchestrationResult(
            user_prompt=user_prompt,
            response_text=final_text,
            success=has_success or (not tool_calls and bool(final_text)),
            artifacts=artifacts,
            tool_executions=tool_executions,
            total_execution_time_seconds=total_time
        )

    @staticmethod
    def _smart_title(prompt: str, max_len: int = 60) -> str:
        clean = " ".join(prompt.strip().split())
        if len(clean) <= max_len:
            return clean
        cut = clean[:max_len].rsplit(" ", 1)[0].strip()
        return cut or clean[:max_len]

    def _infer_tools_from_prompt(self, prompt: str) -> List[Dict[str, Any]]:
        """Determines tool calls based on word-boundary intent keywords if LLM omitted them."""
        import re
        p = prompt.lower()
        calls = []

        def _has(*words: str) -> bool:
            return any(re.search(rf"\b{re.escape(w)}\b", p) for w in words)

        is_presentation = _has("presentation", "slides", "slide deck", "pptx", "pitch deck")
        is_spreadsheet = _has("spreadsheet", "excel", "xlsx", "csv", "workbook", "budget sheet")
        is_diagram = _has("diagram", "flowchart", "architecture diagram", "erd")
        is_report = _has("report", "document", "whitepaper", "docx", "article", "letter")
        is_image = (not is_diagram) and _has("image", "picture", "photo", "artwork", "illustration", "draw", "visual")
        is_handwriting = _has("handwritten", "handwriting", "notebook-style", "lined paper", "cursive")
        is_audio = _has("voiceover", "audio", "speech", "narration", "tts")
        is_ui = _has("dashboard", "webpage", "landing page", "web ui", "html page")
        is_video = _has("video", "animation", "motion graphics", "animated", "intro", "mp4", "ad", "commercial", "reel")

        if is_presentation:
            count = 10 if _has("10") else (8 if _has("8") else 5)
            calls.append({
                "id": f"call_pres_{int(time.time()*1000)}",
                "function": {"name": "generate_presentation", "arguments": json.dumps({"topic": prompt, "slide_count": count})},
            })

        if is_spreadsheet:
            calls.append({
                "id": f"call_ss_{int(time.time()*1000) + 1}",
                "function": {
                    "name": "generate_spreadsheet",
                    "arguments": json.dumps({
                        "title": self._smart_title(prompt, 40),
                        "sheets": [{"name": "Summary", "headers": ["Item", "Notes"], "rows": [[self._smart_title(prompt, 36), "Generated"]]}],
                    }),
                },
            })

        if is_diagram:
            calls.append({
                "id": f"call_diag_{int(time.time()*1000) + 2}",
                "function": {
                    "name": "generate_diagram",
                    "arguments": json.dumps({
                        "title": self._smart_title(prompt, 44),
                        "nodes": [{"id": "n1", "label": "Input", "connect_to": ["n2"]}, {"id": "n2", "label": "Output"}],
                    }),
                },
            })

        if is_report and (not is_presentation or _has("report")):
            calls.append({
                "id": f"call_doc_{int(time.time()*1000) + 3}",
                "function": {"name": "generate_document", "arguments": json.dumps({"topic": prompt, "title": self._smart_title(prompt, 60), "format": "both"})},
            })

        if is_image:
            calls.append({
                "id": f"call_img_{int(time.time()*1000) + 4}",
                "function": {"name": "generate_image", "arguments": json.dumps({"prompt": prompt, "aspect_ratio": "16:9" if is_presentation else "1:1"})},
            })

        if is_handwriting:
            calls.append({
                "id": f"call_hw_{int(time.time()*1000) + 5}",
                "function": {"name": "generate_handwriting", "arguments": json.dumps({"text": prompt, "ruled_type": "college_ruled"})},
            })

        if is_audio:
            calls.append({
                "id": f"call_aud_{int(time.time()*1000) + 6}",
                "function": {"name": "generate_audio", "arguments": json.dumps({"text": prompt})},
            })

        if is_ui:
            calls.append({
                "id": f"call_ui_{int(time.time()*1000) + 7}",
                "function": {"name": "generate_ui", "arguments": json.dumps({"title": self._smart_title(prompt, 50)})},
            })

        if is_video:
            calls.append({
                "id": f"call_vid_{int(time.time()*1000) + 8}",
                "function": {"name": "generate_video", "arguments": json.dumps({"brief": prompt, "duration": 10.0, "aspect_ratio": "9:16"})},
            })

        return calls

    def _build_deterministic_summary(self, tool_executions: List[ToolExecutionResult], artifacts: List[OrchestrationArtifact]) -> str:
        lines = ["### OpenGen Generation Summary\n"]
        for t in tool_executions:
            status = "✅ Succeeded" if t.success else f"❌ Failed: {t.error}"
            lines.append(f"- **Engine**: `{t.engine}` | **Status**: {status} ({t.execution_time_seconds}s)")

        if artifacts:
            lines.append("\n### 📁 Generated Files:")
            for a in artifacts:
                lines.append(f"- **{a.file_type.upper()}**: `{a.file_path}` ({a.file_size_bytes:,} bytes)")

        return "\n".join(lines)

    @staticmethod
    def _resolve_artifact_refs(args: Any, artifacts: List[OrchestrationArtifact]) -> Any:
        """Resolves $prev.image / $prev.audio / $prev.video / $prev.file placeholders across multi-step DAGs."""
        if not artifacts:
            return args
        type_map = {"image": {"png", "jpg", "jpeg", "svg", "webp"}, "audio": {"mp3", "wav", "aac"}, "video": {"mp4", "mov"}}

        def _lookup(token: str) -> str:
            key = token.replace("$prev.", "").strip().lower()
            allowed = type_map.get(key)
            for art in reversed(artifacts):
                if allowed is None or art.file_type.lower() in allowed:
                    return art.file_path
            return artifacts[-1].file_path

        if isinstance(args, str):
            return _lookup(args) if args.startswith("$prev.") else args
        if isinstance(args, list):
            return [AIOrchestrator._resolve_artifact_refs(x, artifacts) for x in args]
        if isinstance(args, dict):
            return {k: AIOrchestrator._resolve_artifact_refs(v, artifacts) for k, v in args.items()}
        return args


ai_orchestrator = AIOrchestrator()
