"""Dedicated sandboxed CodeEngine (11th studio): path-guarded writes, udiff patches, syntax & opt-in tests."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from opengen.engines.code.patcher import apply_unified_diff
from opengen.engines.code.sandbox import run_sandboxed
from opengen.engines.code.verifier import verify_syntax


class CodeEngine:
    """Sandboxed code generation & patching engine scoped strictly inside allowed_root."""

    def __init__(self, allowed_root: Optional[Path] = None) -> None:
        self.allowed_root = Path(allowed_root or Path.cwd()).resolve()

    def _safe_path(self, rel_or_abs: str | Path) -> Path:
        raw_str = str(rel_or_abs)
        if "\x00" in raw_str:
            raise ValueError(f"Path '{rel_or_abs}' contains null byte")
        # Normalize backslashes so Windows-style traversal ('..\\..\\etc\\passwd') fails on POSIX too.
        normalized = raw_str.replace("\\", "/")
        if os.name != "nt" and len(normalized) >= 2 and normalized[1] == ":" and normalized[0].isalpha():
            raise ValueError(f"Path '{rel_or_abs}' escapes outside allowed_root '{self.allowed_root}'")
        raw = Path(normalized)
        target = (raw if raw.is_absolute() else (self.allowed_root / raw)).resolve()
        if not target.is_relative_to(self.allowed_root):
            raise ValueError(f"Path '{rel_or_abs}' escapes outside allowed_root '{self.allowed_root}'")
        return target

    def write_file(self, path: str | Path, content: str, *, language: str = "python") -> Dict[str, Any]:
        target = self._safe_path(path)
        syntax = verify_syntax(content, language=language)
        if not syntax["valid"]:
            raise ValueError(f"Syntax error in {target.name}: {syntax['error']}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return {"file_path": str(target), "bytes": len(content.encode("utf-8")), "syntax": syntax}

    def patch_file(self, path: str | Path, diff_text: str, *, language: str = "python") -> Dict[str, Any]:
        target = self._safe_path(path)
        if not target.exists():
            raise FileNotFoundError(f"Target file not found: {target}")
        updated = apply_unified_diff(target.read_text(encoding="utf-8"), diff_text)
        syntax = verify_syntax(updated, language=language)
        if not syntax["valid"]:
            raise ValueError(f"Patched syntax error in {target.name}: {syntax['error']}")
        target.write_text(updated, encoding="utf-8")
        return {"file_path": str(target), "syntax": syntax}

    def run_command(
        self,
        cmd: List[str],
        *,
        allow_execution: bool = False,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        return run_sandboxed(cmd, cwd=self.allowed_root, allow_execution=allow_execution, timeout_sec=timeout_sec)

    @classmethod
    def verify_syntax(cls, source: str, language: str = "python") -> Dict[str, Any]:
        return verify_syntax(source, language=language)
