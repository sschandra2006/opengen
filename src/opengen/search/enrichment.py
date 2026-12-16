"""
Universal Pre-Generation Web Grounding + Knowledge Graph RAG Middleware.
Provides a single shared entry point so all 11 OpenGen engines automatically enrich
prompts with grounded facts, entity subgraphs, metrics, and visual tags before synthesis.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from opengen.config import settings

logger = logging.getLogger(__name__)

_PRIVACY_RE = re.compile(r"\b(confidential|secret|private|internal|prototype|proprietary|nda)\b", re.I)
_FACTUAL_HINT_RE = re.compile(r"\b(202\d|latest|current|report|market|trend|benchmark|pricing|architecture|character|anime|bio|overview|study|research)\b", re.I)
_NAMED_ENTITY_RE = re.compile(r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})+\b")


@dataclass
class EnrichedContext:
    factual_digest: str = ""
    subgraph_context: str = ""
    visual_tags: List[str] = field(default_factory=list)
    extracted_metrics: Dict[str, Any] = field(default_factory=dict)
    diagram_nodes: List[Dict[str, str]] = field(default_factory=list)
    combined_notes: str = ""


class UniversalContextEnricher:
    """Fetches Knowledge Graph subgraphs and optional live Web facts cleanly before engine execution."""

    @staticmethod
    def should_ground_web(topic: str, enable_web_grounding: Optional[bool]) -> bool:
        if enable_web_grounding is False:
            return False
        if _PRIVACY_RE.search(topic):
            return False
        if enable_web_grounding is True:
            return True
        mode = (settings.WEB_GROUNDING_MODE or "auto").lower().strip()
        if mode == "off":
            return False
        if mode == "always":
            return True
        return bool(_FACTUAL_HINT_RE.search(topic) or _NAMED_ENTITY_RE.search(topic))

    @classmethod
    def query_matching_graph_nodes(cls, topic: str, doc_hash: Optional[str] = None, limit: int = 8) -> Tuple[str, List[Dict[str, str]]]:
        """Queries persisted SQLiteGraphStore when cached entity nodes match the topic."""
        try:
            from opengen.graph.storage import graph_store
            if not graph_store.db_path.exists():
                return "", []
            with graph_store._get_connection() as conn:
                if doc_hash:
                    rows = conn.execute("SELECT canonical_name, entity_type, properties_json FROM kg_nodes WHERE doc_hash = ? LIMIT ?", (doc_hash, limit)).fetchall()
                else:
                    terms = [t.lower() for t in re.findall(r"[A-Za-z0-9]{3,}", topic) if len(t) >= 3][:4]
                    rows = []
                    for term in terms:
                        rows.extend(conn.execute("SELECT canonical_name, entity_type, properties_json FROM kg_nodes WHERE lower(canonical_name) LIKE ? LIMIT 4", (f"%{term}%",)).fetchall())
            seen = set()
            lines: List[str] = []
            nodes: List[Dict[str, str]] = []
            for r in rows:
                name = str(r["canonical_name"])
                if name in seen:
                    continue
                seen.add(name)
                etype = str(r["entity_type"])
                lines.append(f"- [{etype}] {name}")
                nodes.append({"label": name[:36], "sub": etype[:28]})
                if len(nodes) >= limit:
                    break
            return ("\n".join(lines), nodes)
        except Exception as err:
            logger.debug(f"Graph RAG lookup skipped: {err}")
            return "", []

    @classmethod
    def enrich(
        cls,
        topic: str,
        engine_target: str = "general",
        enable_web_grounding: Optional[bool] = None,
        existing_notes: Optional[str] = None,
        existing_subgraph: Optional[str] = None,
        doc_hash: Optional[str] = None,
    ) -> EnrichedContext:
        ctx = EnrichedContext(subgraph_context=existing_subgraph or "")
        if not ctx.subgraph_context:
            sub_txt, nodes = cls.query_matching_graph_nodes(topic, doc_hash=doc_hash)
            ctx.subgraph_context = sub_txt
            ctx.diagram_nodes = nodes

        if cls.should_ground_web(topic, enable_web_grounding):
            try:
                from opengen.search.retriever import live_web_retriever
                rep = live_web_retriever.ground_topic(topic, engine_target=engine_target, num_results=3)
                ctx.factual_digest = rep.factual_digest or ""
                ctx.visual_tags = list(rep.visual_tags or [])
                ctx.extracted_metrics = dict(rep.extracted_metrics or {})
            except Exception as err:
                logger.debug(f"Web grounding enrichment skipped: {err}")

        blocks = [b for b in (existing_notes or "", ctx.subgraph_context, ctx.factual_digest) if b and b.strip()]
        ctx.combined_notes = "\n\n".join(blocks).strip()
        return ctx
