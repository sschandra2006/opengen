"""Phase 5 tests: SkillOpt self-evolving rollout-reflect-edit-validate loop."""
from opengen.skillopt import SkillEvalCase, SkillOptimizer


def test_skillopt_accepts_pareto_improving_mutation(tmp_path):
    opt = SkillOptimizer(ledger_path=tmp_path / "ledger.json")
    cases = [SkillEvalCase(case_id="doc_1", engine="document", prompt="Summarize Q4 ops", target_max_tokens=100)]

    def simulated_model(skill_text: str, case: SkillEvalCase):
        if "BANNED WORDS" in skill_text:
            return {"payload": {"executive_summary": "Revenue rose 28% with 3x faster delivery."}, "output_tokens": 22}
        return {"payload": {"executive_summary": "Let us delve into this game-changer — a true testament to synergy."}, "output_tokens": 35}

    res = opt.step("document", cases, simulated_model)
    assert res["accepted"] is True
    assert res["candidate_score"] > res["baseline_score"]
    assert res["candidate_tokens"] < res["baseline_tokens"]
    assert "BANNED WORDS" in res["active_skill"]
    assert (tmp_path / "ledger.json").exists()
