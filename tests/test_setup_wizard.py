"""Task 5: Cross-platform opengen init wizard (dry-run safety & .env backup)."""
import json
from pathlib import Path

from opengen.hardware.setup_wizard import apply_setup_plan, build_setup_plan


def test_setup_wizard_dry_run_makes_no_writes(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("USER_CUSTOM_KEY=keep_me\n", encoding="utf-8")

    plan = build_setup_plan(mode="auto", commercial_safe_only=True, work_dir=tmp_path)
    assert plan.mode == "auto"
    assert plan.commercial_safe_only is True
    assert plan.budget.usable_mem_gb > 0

    result = apply_setup_plan(plan, dry_run=True, work_dir=tmp_path)
    assert result["applied"] is False
    assert not (tmp_path / "opengen.profile.json").exists()
    assert not list(tmp_path.glob(".env.bak*"))
    assert env_file.read_text(encoding="utf-8") == "USER_CUSTOM_KEY=keep_me\n"


def test_setup_wizard_apply_backs_up_env_and_merges_additively(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("USER_CUSTOM_KEY=keep_me\nOPENGEN_PRIVACY_MODE=strict\n", encoding="utf-8")

    plan = build_setup_plan(mode="local", commercial_safe_only=True, work_dir=tmp_path)
    result = apply_setup_plan(plan, dry_run=False, work_dir=tmp_path)
    assert result["applied"] is True

    backups = list(tmp_path.glob(".env.bak*"))
    assert len(backups) == 1
    assert "USER_CUSTOM_KEY=keep_me" in backups[0].read_text(encoding="utf-8")

    merged = env_file.read_text(encoding="utf-8")
    assert "USER_CUSTOM_KEY=keep_me" in merged
    assert "OPENGEN_PRIVACY_MODE=strict" in merged  # existing user key NOT clobbered
    assert "OPENGEN_COMMERCIAL_SAFE_ONLY=1" in merged

    prof_path = tmp_path / "opengen.profile.json"
    assert prof_path.exists()
    prof = json.loads(prof_path.read_text(encoding="utf-8"))
    assert prof["mode"] == "local"
    assert prof["commercial_safe_only"] is True
