"""Self-evolving SkillOpt anti-slop prompt optimization example."""
from opengen import SkillOptimizer
from opengen.skillopt import SkillEvalCase

opt = SkillOptimizer()
cases = [SkillEvalCase(case_id="doc_1", engine="document", prompt="Summarize Q4 metrics", target_max_tokens=80)]


def mock_small_llm(skill: str, case: SkillEvalCase):
    if "BANNED WORDS" in skill:
        return {"payload": {"executive_summary": "Net revenue rose 24% while latency fell 38%."}, "output_tokens": 18}
    return {"payload": {"executive_summary": "Let us delve into this game-changer — a testament to synergy."}, "output_tokens": 30}


res = opt.step("document", cases, mock_small_llm)
print("Accepted mutation:", res["accepted"], "| Score:", res["baseline_score"], "->", res["candidate_score"])
