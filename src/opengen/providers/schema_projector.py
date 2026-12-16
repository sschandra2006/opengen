"""
Capability-Scaled Typed Schema Projector (Phase 45).
Lets small (<=8B), mid (14B+), and frontier LLMs converge onto identical canonical
OpenGen output contracts without overloading small models or crippling frontier models.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple, Type, TypeVar
from pydantic import BaseModel, Field

from opengen.domain.provider import TokenCostReport
from opengen.providers.router import infer_parameter_tier, resolve_execution_model, classify_task_complexity

T = TypeVar("T", bound=BaseModel)


class FlatDocumentSlot(BaseModel):
    """5-field compact projection for <=8B models, hydrated into PlannedDocumentOutline."""
    summary: str = Field(..., description="One-paragraph executive summary")
    section_titles: List[str] = Field(default_factory=list, description="3 to 5 section titles")
    key_points: List[str] = Field(default_factory=list, description="One key paragraph per section title")
    metric_labels: List[str] = Field(default_factory=list, description="Optional KPI names")
    metric_values: List[str] = Field(default_factory=list, description="Matching KPI values")


class FlatUISlot(BaseModel):
    """5-field compact UI projection for <=8B models."""
    title: str = Field(..., description="Page title")
    archetype: str = Field("dashboard", description="dashboard, pricing, auth_form, editorial_article, or landing_hero")
    headline: str = Field("", description="Short subheadline")
    item_titles: List[str] = Field(default_factory=list, description="3 to 4 card/plan/section names")
    item_details: List[str] = Field(default_factory=list, description="Short description per item")


class FlatWorkbookSlot(BaseModel):
    """4-field compact workbook projection for <=8B models."""
    sheet_name: str = Field("Overview")
    headers: List[str] = Field(default_factory=list)
    rows: List[List[Any]] = Field(default_factory=list)


class TieredSchemaProjector:
    """Projects canonical schemas cleanly across small (8B), mid (14B+), and frontier models."""

    @classmethod
    def generate_converged(
        cls,
        provider_mgr: Any,
        prompt: str,
        canonical_model: Type[T],
        flat_model: Optional[Type[BaseModel]] = None,
        hydrator: Optional[Callable[[BaseModel], T]] = None,
        system_prompt: str = "Return strictly valid compact JSON matching the schema.",
        task_complexity: str = "auto",
    ) -> Tuple[T, TokenCostReport, str]:
        """
        Runs flat schema on <=8B models (hydrating deterministically into `canonical_model`)
        and full `canonical_model` on mid (14B+) / frontier models.
        Returns: (canonical_instance, cost_report, tier_used)
        """
        from opengen.config import settings
        base = getattr(provider_mgr, "default_model", None) or settings.DEFAULT_PRIMARY_MODEL
        comp = classify_task_complexity(prompt, canonical_model, explicit=task_complexity)
        target = resolve_execution_model(base, comp)
        tier = infer_parameter_tier(target)

        if tier in {"tiny", "small"} and flat_model is not None and hydrator is not None:
            flat_obj, report = provider_mgr.generate_structured(
                prompt=prompt,
                response_model=flat_model,
                system_prompt=system_prompt,
                model=target,
                task_complexity="trivial_local",
                prefer_local_for_small=False,
            )
            if isinstance(flat_obj, flat_model):
                return hydrator(flat_obj), report, tier
            return flat_obj, report, "canonical"

        full_obj, report = provider_mgr.generate_structured(
            prompt=prompt,
            response_model=canonical_model,
            system_prompt=system_prompt,
            model=target,
            task_complexity=comp,
            prefer_local_for_small=False,
        )
        return full_obj, report, tier
