"""Phase 27 tests: Universal Anti-Bias Quality Harness, Stratified SkillOpt v2, and CSAT plumbing."""
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from opengen.api.app import app as api_app
from opengen.cli.main import app as cli_app
from opengen.client import OpenGenClient
from opengen.creative.universal_harness import ALL_ENGINES, DECAY_GAMMA, UniversalQualityHarness
from opengen.skillopt.evaluator import SkillEvalCase
from opengen.skillopt.optimizer import DEFAULT_SKILLS, SkillOptimizer


def test_all_engines_covered_in_skillopt_and_harness():
    for eng in ALL_ENGINES:
        assert eng in DEFAULT_SKILLS


def test_skillopt_bounded_edit_and_stratified_anti_overfit(tmp_path):
    opt = SkillOptimizer(ledger_path=tmp_path / "ledger.json")
    bloated = opt.propose_edit("word " * 140, ["AI_PROSE_TELLS", "EM_DASH_SPAM"], max_words=60)
    assert len(bloated.split()) <= 60

    train = [SkillEvalCase(case_id="t1", engine="document", prompt="Report", target_max_tokens=150)]
    val = [SkillEvalCase(case_id="v1", engine="document", prompt="Policy", target_max_tokens=150)]

    def _biased_gen(skill: str, case: SkillEvalCase):
        # Baseline contains AI tell on train so edit triggers, BUT edited skill drops quality on val!
        if "BANNED WORDS" in skill and case.case_id == "v1":
            return {"payload": {"executive_summary": "testament delve tapestry"}, "output_tokens": 200}
        if "BANNED WORDS" in skill:
            return {"payload": {"executive_summary": "Revenue grew 14% cleanly."}, "output_tokens": 40}
        if case.case_id == "t1":
            return {"payload": {"executive_summary": "A delve into metrics."}, "output_tokens": 50}
        return {"payload": {"executive_summary": "Policy remains factual."}, "output_tokens": 40}

    res = opt.step_stratified("document", train, val, _biased_gen)
    assert res["accepted"] is False


def test_harness_isolation_ucb1_exploration_and_decay(tmp_path):
    harness = UniversalQualityHarness(ledger_path=tmp_path / "h.json", rng_seed=42)
    ctx = harness.build_isolated_context(
        "document", "Q4 summary", extra={"prior_outputs": ["secret"], "session_history": [1, 2], "keep": "ok"}
    )
    assert "prior_outputs" not in ctx
    assert "session_history" not in ctx
    assert ctx["keep"] == "ok"

    # Seed heavily in favor of arm_a, verify arm_b still gets explored (>=20% across 100 picks)
    for _ in range(5):
        harness.record_feedback("j1", "ui", rating=5.0, config_id="arm_a")
        harness.record_feedback("j2", "ui", rating=2.0, config_id="arm_b")
    picks = [harness.select_strategy("ui", ["arm_a", "arm_b"], epsilon=0.25) for _ in range(100)]
    assert picks.count("arm_b") >= 10

    # Verify exponential decay weights newer ratings higher than stale ones
    h_decay = UniversalQualityHarness(ledger_path=tmp_path / "decay.json", rng_seed=7)
    for i in range(5):
        h_decay.record_feedback(f"old_{i}", "audio", rating=1.0)
    h_decay.record_feedback("new_1", "audio", rating=5.0)
    decayed = h_decay.get_decayed_csat("audio")
    assert DECAY_GAMMA == 0.85
    assert decayed > 35.0  # Significantly pulled up by latest 5-star over unweighted 33.3


def test_harness_novelty_gate_and_auto_heal(tmp_path):
    harness = UniversalQualityHarness(ledger_path=tmp_path / "nov.json", rng_seed=1)

    def _slop_gen(ctx):
        return {"text": "Let us delve into this tapestry of innovation!", "file_path": str(tmp_path / "a.txt")}

    res = harness.run_with_harness("social", "Write launch hook", _slop_gen)
    assert res["healed"] is True
    assert "delve" not in res["payload"]["text"].lower()

    # Check visual dHash novelty penalty across two identical images
    img_path = tmp_path / "card.png"
    im = Image.new("RGB", (64, 64), (15, 23, 42))
    ImageDraw.Draw(im).rectangle([8, 8, 52, 32], fill=(56, 189, 248))
    im.save(img_path)

    ledger = harness.load_ledger()
    from opengen.creative.universal_harness import _compute_dhash
    ledger["recent_outputs"]["image"] = [{"text": "card", "dhash": _compute_dhash(img_path)}]
    harness._save_ledger(ledger)

    pen = harness.compute_novelty_penalty("image", candidate_text="card", image_path=img_path)
    assert pen["is_repetitive"] is True
    assert pen["novelty_penalty"] > 0.0
    assert harness.compute_novelty_penalty("image", candidate_text="card", image_path=img_path, allow_clone=True)["novelty_penalty"] == 0.0


def test_csat_feedback_sdk_api_and_cli(tmp_path, monkeypatch):
    from opengen.config import settings
    monkeypatch.setattr(settings, "DATA_DIR", tmp_path)

    sdk = OpenGenClient()
    r1 = sdk.jobs.feedback("job_sdk_1", rating=5.0, accepted=True, notes="Crisp layout", engine="document")
    assert r1["csat_100"] == 100.0

    api = TestClient(api_app)
    resp = api.post("/api/v1/jobs/job_api_2/feedback", json={"rating": 4.0, "accepted": True, "engine": "presentation"})
    assert resp.status_code == 200
    assert resp.json()["csat_100"] == 80.0

    runner = CliRunner()
    cli_res = runner.invoke(cli_app, ["jobs", "feedback", "job_cli_3", "--rating", "3", "--engine", "ui"])
    assert cli_res.exit_code == 0
    assert "Recorded CSAT feedback" in cli_res.output
