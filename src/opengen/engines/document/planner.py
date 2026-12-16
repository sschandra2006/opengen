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
    def _gather_grounding_notes(cls, title: str, existing: Optional[str]) -> Optional[str]:
        try:
            from opengen.search.retriever import live_web_retriever
            rep = live_web_retriever.ground_topic(title, engine_target="document", num_results=3)
            if rep and rep.factual_digest:
                return f"{existing or ''}\n\n[Web Grounding Digest]\n{rep.factual_digest}".strip()
        except Exception:
            pass
        return existing

    @classmethod
    def plan_report(
        cls,
        title: str,
        document_type: str = "report",
        page_target: int = 2,
        source_materials: Optional[str] = None,
        enable_web_grounding: bool = False,
    ) -> Dict[str, Any]:
        """Generates structured document content via LLM with optional live web grounding."""
        if enable_web_grounding:
            source_materials = cls._gather_grounding_notes(title, source_materials)
        try:
            from opengen.providers.manager import provider_manager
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

        try:
            outline, _report = provider_manager.generate_structured(
                prompt=prompt,
                response_model=PlannedDocumentOutline,
                system_prompt=(
                    "You are an editorial technical writer. Return accurate JSON matching "
                    "PlannedDocumentOutline with concise, humanly written prose."
                ),
                task_complexity="small",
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
