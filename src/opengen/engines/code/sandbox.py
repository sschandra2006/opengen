"""Opt-in sandboxed subprocess runner with strict timeout & cwd boundary."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any, Dict, List


def run_sandboxed(
    cmd: List[str],
    *,
    cwd: Path,
    allow_execution: bool = False,
    timeout_sec: float = 10.0,
) -> Dict[str, Any]:
    """Runs a command ONLY when allow_execution=True, killing cleanly on timeout."""
    if not allow_execution:
        raise PermissionError("Sandboxed execution blocked; pass allow_execution=True to opt in.")
    work_dir = Path(cwd).resolve()
    if not work_dir.exists():
        raise FileNotFoundError(f"Sandbox working directory does not exist: {work_dir}")
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(work_dir),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout_sec,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": -1,
            "stdout": (exc.stdout or "") if isinstance(exc.stdout, str) else "",
            "stderr": (exc.stderr or "") if isinstance(exc.stderr, str) else "",
            "timed_out": True,
        }
