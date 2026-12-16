"""
Pre-Switch Semantic Router & Tool RAG Index (Phase 26).
Prunes `ENGINE_TOOLS` to Top-K candidates (<10ms) and dispatches high-confidence
single-engine intents via Laya / semantic gating without spending Turn-1 LLM tokens.
"""
import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from opengen.graph.semantic_ranker import OnnxSemanticRanker

_TOOL_KEYWORDS: Dict[str, Tuple[str, ...]] = {
    "generate_presentation": ("presentation", "slides", "slide deck", "pptx", "pitch deck", "powerpoint"),
    "generate_spreadsheet": ("spreadsheet", "excel", "xlsx", "csv", "workbook", "budget sheet"),
    "generate_diagram": ("diagram", "flowchart", "architecture diagram", "erd", "sequence diagram"),
    "generate_document": ("report", "document", "whitepaper", "docx", "pdf report", "letter", "proposal"),
    "generate_image": ("image", "picture", "photo", "artwork", "illustration", "poster", "logo"),
    "generate_handwriting": ("handwritten", "handwriting", "notebook", "lined paper", "cursive"),
    "generate_audio": ("voiceover", "audio", "speech", "narration", "tts", "podcast"),
    "generate_ui": ("dashboard", "webpage", "landing page", "web ui", "html page", "pricing page"),
    "generate_video": ("video", "animation", "motion graphics", "animated", "mp4", "ad", "commercial", "reel"),
    "generate_3d": ("3d", "obj", "stl", "mesh", "cad", "low-poly", "blender"),
    "create_carousel": ("carousel", "linkedin slides", "swipe deck"),
}


@dataclass
class PreRouteDecision:
    mode: str  # "direct_switch" | "laya_switch" | "rag_pruned_llm"
    selected_tool: Optional[str] = None
    confidence: float = 0.0
    pruned_tools: List[Dict[str, Any]] = field(default_factory=list)
    ranked_scores: List[Tuple[str, float]] = field(default_factory=list)
    direct_tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    latency_ms: float = 0.0
    backend: str = "semantic_hybrid"


def _smart_title(prompt: str, max_len: int = 60) -> str:
    clean = " ".join(prompt.strip().split())
    if len(clean) <= max_len:
        return clean
    cut = clean[:max_len].rsplit(" ", 1)[0].strip()
    return cut or clean[:max_len]


def _extract_spreadsheet_from_prompt(prompt: str) -> Dict[str, Any]:
    """Extracts inline key/metric pairs (e.g., 'Q1 $4k, Q2 $6k' or 'Jan: 1200') at 0 LLM tokens."""
    pairs = re.findall(r"([A-Za-z][A-Za-z0-9 _-]{1,24}?)\s*[:=]\s*[$€£]?\s*(\d[\d,\.]*[kKmM%]?)", prompt)
    if not pairs:
        pairs = re.findall(r"\b(Q[1-4]|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|[A-Z][a-z]{2,12})\s+[$€£]?(\d[\d,\.]*[kKmM%]?)", prompt)
    rows: List[List[Any]] = []
    for key, raw_val in pairs[:12]:
        val_str = raw_val.replace(",", "").strip()
        mult = 1000.0 if val_str.lower().endswith("k") else (1_000_000.0 if val_str.lower().endswith("m") else 1.0)
        num_part = val_str.rstrip("kKmM%")
        try:
            parsed: Any = round(float(num_part) * mult, 2) if ("." in num_part or mult > 1.0) else int(num_part)
        except Exception:
            parsed = raw_val
        rows.append([key.strip(), parsed])
    if not rows:
        rows = [[_smart_title(prompt, 36), "Generated"]]
    return {
        "title": _smart_title(prompt, 40),
        "sheets": [{"name": "Summary", "headers": ["Item", "Value"], "rows": rows}],
    }


def _extract_diagram_nodes_from_prompt(prompt: str) -> Dict[str, Any]:
    """Parses 'A -> B -> C' or delimited steps directly into connected DiagramEngine nodes."""
    arrow_parts = [p.strip(" .,:;") for p in re.split(r"\s*(?:->|-->|=>|→)\s*", prompt) if p.strip()]
    if len(arrow_parts) < 2:
        arrow_parts = ["Input", "Processor", "Output"]
    nodes: List[Dict[str, Any]] = []
    capped = arrow_parts[:7]
    for i, label in enumerate(capped):
        node: Dict[str, Any] = {"id": f"n{i + 1}", "label": label[:32]}
        if i + 1 < len(capped):
            node["connect_to"] = [f"n{i + 2}"]
        nodes.append(node)
    return {"title": _smart_title(prompt, 44), "nodes": nodes}


def build_default_tool_call(tool_name: str, prompt: str, idx: int = 0) -> Dict[str, Any]:
    """Constructs a canonical OpenAI-style tool call payload with inline prompt extraction."""
    from opengen.engines.image.engine import should_auto_ground_image

    ts = int(time.time() * 1000) + idx
    low = prompt.lower()
    img_args: Dict[str, Any] = {"prompt": prompt, "aspect_ratio": "16:9" if "landscape" in low else ("9:16" if "portrait" in low else "1:1")}
    if should_auto_ground_image(prompt, None, "png"):
        img_args["enable_web_grounding"] = True
    shape_3d = "cylinder" if any(k in low for k in ("cyl", "tower", "pillar", "bottle")) else "box"
    args_map: Dict[str, Dict[str, Any]] = {
        "generate_presentation": {"topic": prompt, "slide_count": 10 if "10" in low else (8 if "8" in low else 5)},
        "generate_spreadsheet": _extract_spreadsheet_from_prompt(prompt),
        "generate_diagram": _extract_diagram_nodes_from_prompt(prompt),
        "generate_document": {"topic": prompt, "title": _smart_title(prompt, 60), "format": "both"},
        "generate_image": img_args,
        "generate_handwriting": {"text": prompt, "ruled_type": "college_ruled"},
        "generate_audio": {"text": prompt},
        "generate_ui": {"title": _smart_title(prompt, 50), "prompt": prompt},
        "generate_video": {"brief": prompt, "duration": 10.0, "aspect_ratio": "9:16"},
        "generate_3d": {"pipe_expr": shape_3d, "export_format": "obj" if "obj" in low else "glb"},
    }
    payload = args_map.get(tool_name, {"prompt": prompt, "topic": prompt})
    return {
        "id": f"call_pre_{tool_name}_{ts}",
        "type": "function",
        "function": {"name": tool_name, "arguments": json.dumps(payload)},
    }


class ToolRAGIndex:
    """Fast in-memory Tool RAG indexer backed by `OnnxSemanticRanker` embeddings."""

    def __init__(self) -> None:
        self._cache_key: Tuple[str, ...] = ()
        self._tool_texts: List[str] = []
        self._tool_vecs: Any = None

    def _ensure_index(self, tools: List[Dict[str, Any]]) -> None:
        names = tuple(t["function"]["name"] for t in tools)
        if names == self._cache_key and self._tool_vecs is not None:
            return
        texts = []
        for t in tools:
            fn = t["function"]
            name = fn["name"]
            desc = fn.get("description", "")
            kws = " ".join(_TOOL_KEYWORDS.get(name, ()))
            props = " ".join(fn.get("parameters", {}).get("properties", {}).keys())
            texts.append(f"{name.replace('_', ' ')}: {desc}. Keywords: {kws}. Params: {props}")
        self._tool_vecs, _ = OnnxSemanticRanker.embed_texts(texts)
        self._tool_texts = texts
        self._cache_key = names

    @staticmethod
    def _keyword_score(prompt_low: str, tool_name: str) -> float:
        kws = _TOOL_KEYWORDS.get(tool_name, ())
        hits = sum(1 for kw in kws if re.search(rf"\b{re.escape(kw)}\b", prompt_low))
        if hits == 0:
            return 0.0
        return min(0.92, 0.70 + 0.11 * min(hits, 2))

    def retrieve_top_tools(
        self,
        user_prompt: str,
        tools: List[Dict[str, Any]],
        top_k: int = 3,
    ) -> Tuple[List[Dict[str, Any]], List[Tuple[str, float]]]:
        """Ranks tools by hybrid cosine similarity + exact keyword resonance and returns Top-K."""
        if not tools:
            return [], []
        self._ensure_index(tools)
        q_vecs, _ = OnnxSemanticRanker.embed_texts([user_prompt])
        q_vec = q_vecs[0]
        p_low = user_prompt.lower()
        scored: List[Tuple[int, str, float]] = []
        for idx, t in enumerate(tools):
            name = t["function"]["name"]
            sem = max(0.0, float(q_vec @ self._tool_vecs[idx]))
            kw = self._keyword_score(p_low, name)
            blended = round(min(0.99, max(kw + 0.12 * sem, 0.72 * sem)), 4)
            scored.append((idx, name, blended))
        scored.sort(key=lambda x: x[2], reverse=True)
        k = max(1, min(top_k, len(tools)))
        return [tools[idx] for idx, _, _ in scored[:k]], [(name, sc) for _, name, sc in scored]


class LayaDecisionAdapter:
    """Optional external Laya / Arch-Router / micro-router hook with zero-cost offline fallback."""

    def classify(self, prompt: str, candidate_tools: List[str]) -> Optional[Tuple[str, float, str]]:
        endpoint = os.environ.get("OPENGEN_LAYA_ENDPOINT", "").strip()
        if endpoint:
            try:
                import urllib.request
                req = urllib.request.Request(
                    endpoint,
                    data=json.dumps({"prompt": prompt, "candidates": candidate_tools}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=1.5) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    tool = str(data.get("tool", ""))
                    conf = float(data.get("confidence", 0.0))
                    if tool in candidate_tools:
                        return tool, conf, "laya_http"
            except Exception:
                return None

        micro_model = os.environ.get("OPENGEN_MICRO_ROUTER_MODEL", "").strip()
        if micro_model:
            try:
                import urllib.request
                payload = {
                    "model": micro_model,
                    "stream": False,
                    "format": "json",
                    "keep_alive": "0s",
                    "prompt": f"Pick best tool from {candidate_tools} for: {prompt}. Return JSON {{tool, confidence}}.",
                }
                req = urllib.request.Request(
                    os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/") + "/api/generate",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    inner = json.loads(body.get("response", "{}"))
                    tool = str(inner.get("tool", ""))
                    conf = float(inner.get("confidence", 0.0))
                    if tool in candidate_tools:
                        return tool, conf, f"micro_router:{micro_model}"
            except Exception:
                return None
        return None


class DecisionSwitchRouter:
    """Pre-routes user prompts before LLM invocation via Tool RAG + Laya/confidence gating."""

    _COMPOUND_RE = re.compile(r"\b(and then|then create|then generate|\$prev\.|followed by|also make)\b", re.I)

    def __init__(
        self,
        rag_index: Optional[ToolRAGIndex] = None,
        laya_adapter: Optional[LayaDecisionAdapter] = None,
    ) -> None:
        self.rag_index = rag_index or ToolRAGIndex()
        self.laya_adapter = laya_adapter or LayaDecisionAdapter()

    def route(
        self,
        user_prompt: str,
        tools: Optional[List[Dict[str, Any]]] = None,
        top_k: int = 3,
        direct_threshold: float = 0.85,
    ) -> PreRouteDecision:
        from opengen.orchestrator.tools import ENGINE_TOOLS

        t0 = time.perf_counter()
        all_tools = tools if tools is not None else ENGINE_TOOLS
        pruned, ranked = self.rag_index.retrieve_top_tools(user_prompt, all_tools, top_k=top_k)
        is_compound = bool(self._COMPOUND_RE.search(user_prompt))

        laya_hit = self.laya_adapter.classify(user_prompt, [t["function"]["name"] for t in pruned])
        if laya_hit and laya_hit[1] >= direct_threshold and not is_compound:
            tool_name, conf, backend = laya_hit
            return PreRouteDecision(
                mode="laya_switch",
                selected_tool=tool_name,
                confidence=round(conf, 4),
                pruned_tools=pruned,
                ranked_scores=ranked,
                direct_tool_calls=[build_default_tool_call(tool_name, user_prompt)],
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                backend=backend,
            )

        top_name, top_score = ranked[0] if ranked else (None, 0.0)
        second_score = ranked[1][1] if len(ranked) > 1 else 0.0
        strong_multi = len(ranked) >= 2 and second_score >= 0.72 and (top_score - second_score) < 0.10
        if top_name and top_score >= direct_threshold and not is_compound and not strong_multi:
            return PreRouteDecision(
                mode="direct_switch",
                selected_tool=top_name,
                confidence=top_score,
                pruned_tools=pruned,
                ranked_scores=ranked,
                direct_tool_calls=[build_default_tool_call(top_name, user_prompt)],
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                backend="semantic_hybrid",
            )

        return PreRouteDecision(
            mode="rag_pruned_llm",
            selected_tool=top_name,
            confidence=top_score,
            pruned_tools=pruned,
            ranked_scores=ranked,
            direct_tool_calls=[],
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            backend="tool_rag",
        )


PreSwitchRouter = DecisionSwitchRouter
