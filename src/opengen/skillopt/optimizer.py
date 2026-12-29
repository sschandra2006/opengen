"""
SkillOpt Self-Evolving Skill Optimizer (rollout -> reflect -> bounded edit -> validate).
Persists Pareto-improving prompt mutations per engine/model into a JSON ledger.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from opengen.config import settings
from opengen.skillopt.evaluator import SkillEvalCase, evaluate_candidate_output

MUTATION_RULES: Dict[str, str] = {
    "AI_PROSE_TELLS": "BANNED WORDS: Never use 'delve', 'tapestry', 'testament', 'beacon', 'unleash', or 'game-changer'.",
    "EM_DASH_SPAM": "PUNCTUATION: Replace em-dashes with periods or commas; keep sentences crisp and human.",
    "BUZZWORD_ANTI_PATTERN": "EDITORIAL: Use concrete metrics and plain verbs instead of corporate buzzwords.",
    "BULLET_POINT_DISEASE": "LAYOUT: Emit compact Bento cards/stat metrics, never raw bullet lists.",
    "UNSLOP_": "DESIGN: Bind strictly to design_world tokens; forbid purple-pink gradients and filler copy.",
    "TOKEN_BLOAT": "BREVITY: Output concise Dense DSL or minimal JSON values under target token cap.",
}

DEFAULT_SKILLS: Dict[str, str] = {
    "document": "Generate concise, factual, human-toned Swiss editorial document JSON.",
    "presentation": "Generate structured 16:9 Bento Grid slides without raw bullet lists.",
    "image": "Compose subject-centered prompts with copy-aware negative space and physical light.",
    "handwriting": "Synthesize varied human glyph slants, organic baseline drift, and crisp ruled spacing.",
    "motion": "Generate <30s direct-response video IR with <=2.0s punch-in hook.",
    "social": "Generate contrarian or metric-backed vertical reel hooks in <=65 chars.",
    "audio": "Write natural spoken phrasing with varied breath pauses; master to -14 LUFS.",
    "ui": "Generate accessible Tailwind UI bound to design_world tokens.",
    "spreadsheet": "Build structured XLSX workbooks with KPI summary cards and dynamic SUM/AVERAGE formulas.",
    "model3d": "Compose multi-primitive watertight 3D OBJ meshes with clean normals.",
    "diagram": "Build directed architectural node-edge graphs with clear hierarchy and labels.",
    "code": "Emit minimal syntax-verified diffs or modules with explicit error handling and tests.",
}


class SkillOptimizer:
    """Runs bounded SkillOpt self-evolution cycles backed by a persistent JSON ledger."""

    def __init__(self, ledger_path: Optional[Path] = None):
        self.ledger_path = Path(ledger_path or (settings.DATA_DIR / "skillopt" / "ledger.json")).resolve()

    def load_ledger(self) -> Dict[str, Any]:
        if not self.ledger_path.exists():
            return {"skills": dict(DEFAULT_SKILLS), "history": []}
        try:
            data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            data.setdefault("skills", dict(DEFAULT_SKILLS))
            data.setdefault("history", [])
            return data
        except Exception:
            return {"skills": dict(DEFAULT_SKILLS), "history": []}

    def _save_ledger(self, ledger: Dict[str, Any]) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        ledger["history"] = ledger["history"][-100:]
        self.ledger_path.write_text(json.dumps(ledger, indent=2), encoding="utf-8")

    def rollout(
        self,
        skill_text: str,
        cases: List[SkillEvalCase],
        generator_fn: Callable[[str, SkillEvalCase], Dict[str, Any]],
    ) -> Dict[str, Any]:
        results: List[Dict[str, Any]] = []
        for case in cases:
            gen = generator_fn(skill_text, case)
            payload = gen.get("payload", gen)
            toks = int(gen.get("output_tokens", len(str(payload).split()) * 2))
            ev = evaluate_candidate_output(case.engine, payload, output_tokens=toks, target_max_tokens=case.target_max_tokens)
            results.append({"case_id": case.case_id, **ev})
        avg_score = round(sum(r["score"] for r in results) / max(1, len(results)), 2)
        total_tokens = sum(r["output_tokens"] for r in results)
        all_violations = [v for r in results for v in r["violations"]]
        return {"avg_score": avg_score, "total_tokens": total_tokens, "violations": all_violations, "cases": results}

    def propose_edit(self, current_skill: str, violations: List[str], max_words: int = 120) -> str:
        """Applies bounded replace-and-prune mutation so prompt instructions stay <= max_words."""
        additions: List[str] = []
        for v in violations:
            for key, rule in MUTATION_RULES.items():
                if key in v and rule not in current_skill and rule not in additions:
                    additions.append(rule)
        if not additions:
            return current_skill
        merged = f"{current_skill.strip()} {' '.join(additions[:2])}".strip()
        words = merged.split()
        if len(words) > max_words:
            # Prune redundant middle clauses while keeping base objective and newest mutation rules
            head = " ".join(current_skill.strip().split()[:20])
            tail = " ".join(additions[:2])
            merged = f"{head} {tail}".strip()
            merged = " ".join(merged.split()[:max_words])
        return merged

    def step_stratified(
        self,
        engine: str,
        train_cases: List[SkillEvalCase],
        val_cases: List[SkillEvalCase],
        generator_fn: Callable[[str, SkillEvalCase], Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Anti-bias evolution: accepts edit ONLY if it improves train AND never degrades held-out val_cases."""
        ledger = self.load_ledger()
        baseline_skill = ledger["skills"].get(engine, DEFAULT_SKILLS.get(engine, ""))
        base_train = self.rollout(baseline_skill, train_cases, generator_fn)
        base_val = self.rollout(baseline_skill, val_cases, generator_fn) if val_cases else base_train
        candidate_skill = self.propose_edit(baseline_skill, base_train["violations"])

        accepted = False
        cand_train, cand_val = base_train, base_val
        if candidate_skill != baseline_skill:
            cand_train = self.rollout(candidate_skill, train_cases, generator_fn)
            cand_val = self.rollout(candidate_skill, val_cases, generator_fn) if val_cases else cand_train
            train_ok = cand_train["avg_score"] >= base_train["avg_score"]
            val_ok = cand_val["avg_score"] >= base_val["avg_score"]
            strictly_better = (
                cand_val["avg_score"] > base_val["avg_score"]
                or (val_ok and cand_train["avg_score"] > base_train["avg_score"])
                or (val_ok and train_ok and cand_val["total_tokens"] < base_val["total_tokens"])
            )
            if train_ok and val_ok and strictly_better:
                ledger["skills"][engine] = candidate_skill
                accepted = True

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "engine": engine,
            "accepted": accepted,
            "baseline_score": base_val["avg_score"],
            "candidate_score": cand_val["avg_score"],
            "baseline_tokens": base_val["total_tokens"],
            "candidate_tokens": cand_val["total_tokens"],
            "stratified_val_cases": len(val_cases),
        }
        ledger["history"].append(entry)
        self._save_ledger(ledger)
        return {**entry, "active_skill": ledger["skills"].get(engine, baseline_skill)}

    def step(
        self,
        engine: str,
        cases: List[SkillEvalCase],
        generator_fn: Callable[[str, SkillEvalCase], Dict[str, Any]],
    ) -> Dict[str, Any]:
        ledger = self.load_ledger()
        baseline_skill = ledger["skills"].get(engine, DEFAULT_SKILLS.get(engine, ""))
        base_eval = self.rollout(baseline_skill, cases, generator_fn)
        candidate_skill = self.propose_edit(baseline_skill, base_eval["violations"])

        accepted = False
        cand_eval = base_eval
        if candidate_skill != baseline_skill:
            cand_eval = self.rollout(candidate_skill, cases, generator_fn)
            pareto_better = (
                cand_eval["avg_score"] > base_eval["avg_score"]
                or (cand_eval["avg_score"] >= base_eval["avg_score"] and cand_eval["total_tokens"] < base_eval["total_tokens"])
            )
            if pareto_better:
                ledger["skills"][engine] = candidate_skill
                accepted = True

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "engine": engine,
            "accepted": accepted,
            "baseline_score": base_eval["avg_score"],
            "candidate_score": cand_eval["avg_score"],
            "baseline_tokens": base_eval["total_tokens"],
            "candidate_tokens": cand_eval["total_tokens"],
        }
        ledger["history"].append(entry)
        self._save_ledger(ledger)
        return {**entry, "active_skill": ledger["skills"].get(engine, baseline_skill)}
