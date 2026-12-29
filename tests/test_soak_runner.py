"""Task 13d: Smoke test for resumable L4 soak campaign runner (100 prompts + resume)."""
import importlib.util
from pathlib import Path


def _load_soak_runner():
    path = Path("scripts/soak_runner.py").resolve()
    spec = importlib.util.spec_from_file_location("soak_runner", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_soak_runner_checkpoints_and_resumes(tmp_path):
    soak = _load_soak_runner()
    ckpt = tmp_path / "runs.jsonl"

    first = soak.run_soak_campaign(checkpoint_path=ckpt, count=100)
    assert first["total_prompts"] == 100
    assert first["executed"] == 100
    assert first["errors"] == 0
    assert len(ckpt.read_text(encoding="utf-8").splitlines()) == 100

    resumed = soak.run_soak_campaign(checkpoint_path=ckpt, count=100)
    assert resumed["previously_done"] == 100
    assert resumed["executed"] == 0
    assert resumed["errors"] == 0
