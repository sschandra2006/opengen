"""
Deterministic Multi-Engine Evaluator for SkillOpt.
Scores model outputs across CreativeCriticGate, HumanizerFilter, ViralHookScorer,
and token budgets to enable small-LLM parity without cloud judge costs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from opengen.creative.humanizer import HumanizerFilter
from opengen.creative.quality_gate import CreativeCriticGate


@dataclass
class SkillEvalCase:
    case_id: str
    engine: str
    prompt: str
    target_max_tokens: int = 400


def evaluate_candidate_output(
    engine: str,
    payload: Dict[str, Any],
    output_tokens: int = 0,
    target_max_tokens: int = 400,
) -> Dict[str, Any]:
    critic = CreativeCriticGate.audit_any(engine=engine, payload=payload)
    prose = HumanizerFilter.audit_prose(str(payload))
    violations: List[str] = list(critic.get("violations", [])) + list(prose.get("violations", []))

    base_score = float(critic.get("score", 100))
    if not prose["passed"]:
        base_score -= min(30.0, prose["tells_count"] * 10.0)
    if output_tokens > target_max_tokens:
        violations.append(f"TOKEN_BLOAT: {output_tokens} > {target_max_tokens}")
        base_score -= min(20.0, (output_tokens - target_max_tokens) / 25.0)

    final_score = round(max(0.0, min(100.0, base_score)), 2)
    return {
        "score": final_score,
        "passed": len(violations) == 0,
        "output_tokens": output_tokens,
        "violations": violations,
    }
