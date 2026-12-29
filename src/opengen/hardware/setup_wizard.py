"""Cross-platform hardware-adaptive `opengen init` setup wizard."""
from __future__ import annotations

import json
import shutil
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from opengen.hardware.auditor import HardwareAuditor
from opengen.hardware.budget import ModelCandidate, ResourceBudget, compute_resource_budget, select_best_candidate
from opengen.hardware.classifier import TierClassifier

_DEFAULT_LLM_CANDIDATES: tuple[ModelCandidate, ...] = (
    ModelCandidate(id="ollama/qwen2.5:1.5b", modality="llm", min_mem_gb=1.2, min_disk_gb=1.1, quality=62, license="Apache-2.0"),
    ModelCandidate(id="ollama/qwen3:4b", modality="llm", min_mem_gb=2.8, min_disk_gb=2.6, quality=80, license="Apache-2.0"),
    ModelCandidate(id="ollama/qwen3:8b", modality="llm", min_mem_gb=5.4, min_disk_gb=5.0, quality=88, license="Apache-2.0"),
    ModelCandidate(id="ollama/qwen3:14b", modality="llm", min_mem_gb=9.5, min_disk_gb=9.0, quality=93, license="Apache-2.0"),
    ModelCandidate(id="ollama/qwen3:32b", modality="llm", min_mem_gb=20.0, min_disk_gb=19.0, quality=97, license="Apache-2.0"),
)


@dataclass
class SetupPlan:
    mode: str
    commercial_safe_only: bool
    budget: ResourceBudget
    recommended_llm: str
    tools: List[str] = field(default_factory=list)
    env_defaults: Dict[str, str] = field(default_factory=dict)

    def to_profile_dict(self) -> Dict[str, Any]:
        return {
            "mode": self.mode,
            "commercial_safe_only": self.commercial_safe_only,
            "recommended_llm": self.recommended_llm,
            "budget": {
                "accelerator": self.budget.accelerator.value,
                "usable_mem_gb": self.budget.usable_mem_gb,
                "usable_ram_gb": self.budget.usable_ram_gb,
                "max_disk_gb": self.budget.max_disk_gb,
                "is_unified_memory": self.budget.is_unified_memory,
                "is_battery_powered": self.budget.is_battery_powered,
            },
            "tools": list(self.tools),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }


def _free_disk_gb(target_dir: Path) -> float:
    try:
        usage = shutil.disk_usage(str(target_dir if target_dir.exists() else Path.cwd()))
        return round(usage.free / (1024 ** 3), 2)
    except Exception:
        return 20.0


def build_setup_plan(
    *,
    mode: str = "auto",
    commercial_safe_only: bool = False,
    work_dir: Optional[Path] = None,
) -> SetupPlan:
    """Computes a hardware-adaptive, open-source setup plan without writing to disk."""
    root = Path(work_dir) if work_dir else Path.cwd()
    profile = HardwareAuditor.audit()
    profile.assigned_tier = TierClassifier.classify(profile)
    budget = compute_resource_budget(profile, free_disk_gb=_free_disk_gb(root))

    picked_llm = select_best_candidate(
        _DEFAULT_LLM_CANDIDATES,
        budget,
        modality="llm",
        allow_offload=False,
        commercial_safe_only=commercial_safe_only,
        offline_only=(mode == "local"),
    )
    rec_llm = picked_llm.id if picked_llm else "ollama/qwen2.5:1.5b"
    tools = ["typst", "vtracer", "d2", "cursive_fonts", "minilm", "kokoro"]

    privacy_mode = "offline_only" if mode == "local" else "local_default"
    env_defaults = {
        "OPENGEN_DEFAULT_LOCAL_MODEL": rec_llm,
        "OPENGEN_PRIVACY_MODE": privacy_mode,
        "OPENGEN_ALLOW_PUBLIC_AI": "0",
        "OPENGEN_COMMERCIAL_SAFE_ONLY": "1" if commercial_safe_only else "0",
        "OPENGEN_STRICT_NO_PLACEHOLDER": "0",
    }
    return SetupPlan(
        mode=mode,
        commercial_safe_only=commercial_safe_only,
        budget=budget,
        recommended_llm=rec_llm,
        tools=tools,
        env_defaults=env_defaults,
    )


def _merge_env_additively(env_path: Path, defaults: Dict[str, str]) -> Optional[Path]:
    backup_path: Optional[Path] = None
    existing_lines: List[str] = []
    existing_keys = set()
    if env_path.exists():
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = env_path.with_name(f".env.bak.{ts}")
        shutil.copy2(str(env_path), str(backup_path))
        existing_lines = env_path.read_text(encoding="utf-8").splitlines()
        for line in existing_lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and "=" in stripped:
                existing_keys.add(stripped.split("=", 1)[0].strip())

    additions = [f"{k}={v}" for k, v in defaults.items() if k not in existing_keys]
    if additions or not env_path.exists():
        merged = existing_lines + (["# Added by opengen init"] + additions if additions else [])
        env_path.write_text("\n".join(merged).rstrip() + "\n", encoding="utf-8")
    return backup_path


def apply_setup_plan(
    plan: SetupPlan,
    *,
    dry_run: bool = True,
    work_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Applies setup plan additively, backing up `.env` and writing `opengen.profile.json`."""
    root = Path(work_dir) if work_dir else Path.cwd()
    profile_path = root / "opengen.profile.json"
    env_path = root / ".env"

    if dry_run:
        return {
            "applied": False,
            "dry_run": True,
            "profile_path": str(profile_path),
            "env_path": str(env_path),
            "plan": plan.to_profile_dict(),
            "env_defaults": dict(plan.env_defaults),
        }

    root.mkdir(parents=True, exist_ok=True)
    backup_path = _merge_env_additively(env_path, plan.env_defaults)
    profile_path.write_text(json.dumps(plan.to_profile_dict(), indent=2), encoding="utf-8")
    return {
        "applied": True,
        "dry_run": False,
        "profile_path": str(profile_path),
        "env_path": str(env_path),
        "env_backup": str(backup_path) if backup_path else None,
        "plan": plan.to_profile_dict(),
    }
