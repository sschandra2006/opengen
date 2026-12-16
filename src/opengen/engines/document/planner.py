"""
LLM-backed Document Structure Planner for Engine 1 (Document Studio).
Uses ProviderManager structured outputs + HumanizerFilter when an LLM is
available, falling back cleanly to structured topic outlines offline.
"""
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from opengen.creative.humanizer import HumanizerFilter

logger = logging.getLogger(__name__)


class PlannedSection(BaseModel):
    heading: str = Field(..., description="Clear, natural section heading")
    content: str = Field(..., description="Substantive body paragraphs or bullets")


class PlannedTable(BaseModel):
    title: str = Field(..., description="Table caption")
    headers: List[str] = Field(default_factory=list, description="Column headers")
    rows: List[List[str]] = Field(default_factory=list, description="Row values")


class PlannedDocumentOutline(BaseModel):
    executive_summary: str = Field(..., description="Concise executive brief")
    sections: List[PlannedSection] = Field(default_factory=list)
    tables: List[PlannedTable] = Field(default_factory=list)


class DocumentPlanner:
    """Plans section hierarchy, executive summary, and data tables from a topic."""

    @staticmethod
    def _offline_plan(title: str, document_type: str) -> Dict[str, Any]:
        return {
            "executive_summary": f"Executive overview for '{title}' ({document_type}).",
            "sections": [
                {
                    "heading": "Context & Scope",
                    "content": (
                        f"This {document_type} defines objectives, operational constraints, "
                        f"and implementation priorities for {title}."
                    ),
                },
                {
                    "heading": "Key Findings & Architecture",
                    "content": (
                        f"- Establish measurable deliverables for {title}.\n"
                        "- Align hardware, software, and cost budgets.\n"
                        "- Validate outputs with deterministic quality checks."
                    ),
                },
                {
                    "heading": "Action Plan & Next Steps",
                    "content": (
                        f"Prioritize iterative rollout milestones for {title} "
                        "with continuous verification against acceptance metrics."
                    ),
                },
            ],
            "tables": [],
            "is_fallback": True,
            "fallback_reason": "offline_document_outline",
        }

    @classmethod
    def _gather_grounding_notes(
        cls,
        title: str,
        existing: Optional[str],
        enable_web_grounding: Optional[bool] = None,
        subgraph_context: Optional[str] = None,
    ) -> Optional[str]:
        try:
            from opengen.search.enrichment import UniversalContextEnricher
            enriched = UniversalContextEnricher.enrich(
                topic=title,
                engine_target="document",
                enable_web_grounding=enable_web_grounding,
                existing_notes=existing,
                existing_subgraph=subgraph_context,
            )
            return enriched.combined_notes or existing
        except Exception:
            return existing

    @classmethod
    def plan_report(
        cls,
        title: str,
        document_type: str = "report",
        page_target: int = 2,
        source_materials: Optional[str] = None,
        enable_web_grounding: Optional[bool] = None,
        subgraph_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generates structured document content via LLM with universal Web + Graph RAG enrichment."""
        source_materials = cls._gather_grounding_notes(
            title, source_materials, enable_web_grounding=enable_web_grounding, subgraph_context=subgraph_context
        )
        try:
            from opengen.providers.manager import provider_manager
            from opengen.providers.schema_projector import FlatDocumentSlot, TieredSchemaProjector
        except Exception as err:
            logger.debug(f"ProviderManager unavailable for DocumentPlanner: {err}")
            return cls._offline_plan(title, document_type)

        prompt = (
            f"Create a structured {document_type} outline titled '{title}' "
            f"targeting roughly {max(1, page_target)} page(s). "
            "Include 3 to 5 concrete sections, a crisp executive summary, and 1 comparison table if helpful. "
            "Write in direct, clear, human prose without corporate buzzwords."
        )
        if source_materials:
            prompt += f"\n\nSource notes:\n{source_materials[:2500]}"

        def _hydrate_doc(flat: FlatDocumentSlot) -> PlannedDocumentOutline:
            secs = [
                PlannedSection(
                    heading=t,
                    content=(flat.key_points[i] if i < len(flat.key_points) else f"Key operational priorities for {t}."),
                )
                for i, t in enumerate(flat.section_titles[:5])
            ]
            tbls = []
            if flat.metric_labels and flat.metric_values:
                rows = [[lbl, flat.metric_values[i] if i < len(flat.metric_values) else "N/A"] for i, lbl in enumerate(flat.metric_labels[:6])]
                tbls.append(PlannedTable(title="Key Metrics", headers=["Metric", "Value"], rows=rows))
            return PlannedDocumentOutline(executive_summary=flat.summary, sections=secs, tables=tbls)

        try:
            outline, _report, _tier = TieredSchemaProjector.generate_converged(
                provider_mgr=provider_manager,
                prompt=prompt,
                canonical_model=PlannedDocumentOutline,
                flat_model=FlatDocumentSlot,
                hydrator=_hydrate_doc,
                system_prompt="You are an editorial technical writer. Return accurate JSON matching the schema with concise human prose.",
                task_complexity="auto",
            )
            humanizer = HumanizerFilter()
            sections = [
                {
                    "heading": humanizer.humanize_text(sec.heading),
                    "content": humanizer.humanize_text(sec.content),
                }
                for sec in outline.sections
            ]
            if not sections:
                return cls._offline_plan(title, document_type)
            tables = [
                {"title": t.title, "headers": t.headers, "rows": t.rows}
                for t in outline.tables
            ]
            return {
                "executive_summary": humanizer.humanize_text(outline.executive_summary),
                "sections": sections,
                "tables": tables,
                "is_fallback": False,
                "fallback_reason": None,
            }
        except Exception as err:
            logger.info(f"DocumentPlanner LLM skipped ({err}); using offline outline.")
            return cls._offline_plan(title, document_type)
