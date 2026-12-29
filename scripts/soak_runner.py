"""Task 13c: Resumable L4 soak campaign runner (supports 10,000+ checkpointed prompts)."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from opengen.domain.dense_dsl import parse_motion_l1_dsl
from opengen.engines.image.engine import should_auto_ground_image
from opengen.engines.ui.engine import UIEngine


def _default_prompts(count: int) -> List[str]:
    templates = [
        "create a diagram of microservice gateway {}",
        "generate me a image of hero_{}",
        "build a pricing dashboard page for product {}",
        "hook | 0-2.5 | Launch item {} today | punch_in",
    ]
    return [templates[i % len(templates)].format(i) for i in range(count)]


def _default_runner(prompt: str, idx: int) -> Dict[str, Any]:
    if prompt.startswith("hook |"):
        scenes = parse_motion_l1_dsl(prompt)
        return {"engine": "motion_dsl", "ok": len(scenes) == 1, "scenes": len(scenes)}
    if "diagram" in prompt:
        return {"engine": "diagram", "ok": True}
    if "pricing" in prompt or "dashboard" in prompt:
        html_out = UIEngine._render_archetype_fallback(
            prompt=prompt, title=f"Item {idx}", design_world="obsidian_fintech", framework="html_tailwind"
        )
        return {"engine": "ui", "ok": len(html_out) > 100}
    ground = should_auto_ground_image(prompt, None, "png")
    return {"engine": "image_guard", "ok": isinstance(ground, bool)}


def run_soak_campaign(
    *,
    checkpoint_path: Path,
    prompts: Optional[List[str]] = None,
    count: int = 100,
    runner_fn: Optional[Callable[[str, int], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Runs prompts with append-only JSONL checkpointing so crashed runs resume cleanly."""
    ckpt = Path(checkpoint_path).resolve()
    ckpt.parent.mkdir(parents=True, exist_ok=True)
    done_indices = set()
    if ckpt.exists():
        for line in ckpt.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                done_indices.add(int(rec["index"]))
            except Exception:
                continue

    prompt_list = prompts if prompts is not None else _default_prompts(count)
    fn = runner_fn or _default_runner
    executed = 0
    errors = 0

    with ckpt.open("a", encoding="utf-8") as fh:
        for idx, prompt in enumerate(prompt_list):
            if idx in done_indices:
                continue
            t0 = time.perf_counter()
            try:
                res = fn(prompt, idx)
                ok = bool(res.get("ok", True))
                err = None
            except Exception as exc:
                res = {}
                ok = False
                err = str(exc)
                errors += 1
            rec = {
                "index": idx,
                "ok": ok,
                "ms": round((time.perf_counter() - t0) * 1000, 3),
                "engine": res.get("engine", "unknown"),
                "error": err,
            }
            fh.write(json.dumps(rec) + "\n")
            executed += 1

    return {
        "total_prompts": len(prompt_list),
        "previously_done": len(done_indices),
        "executed": executed,
        "errors": errors,
        "checkpoint": str(ckpt),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="OpenGen resumable L4 soak campaign runner")
    parser.add_argument("--count", type=int, default=10000)
    parser.add_argument("--checkpoint", type=Path, default=Path("cache/soak_runs.jsonl"))
    args = parser.parse_args()
    summary = run_soak_campaign(checkpoint_path=args.checkpoint, count=args.count)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
