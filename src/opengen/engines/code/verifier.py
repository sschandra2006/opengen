"""Fast zero-LLM syntax verification reused by Code, Motion, 3D, and Spreadsheet studios."""
from __future__ import annotations

import ast
import json
from typing import Any, Dict


def verify_syntax(source: str, language: str = "python") -> Dict[str, Any]:
    """Validates syntax for Python, JSON, or lightweight brace/bracket balance."""
    lang = language.lower().strip()
    if lang in ("python", "py"):
        try:
            ast.parse(source)
            return {"valid": True, "language": "python", "error": None}
        except SyntaxError as exc:
            return {"valid": False, "language": "python", "error": f"line {exc.lineno}: {exc.msg}"}
    if lang == "json":
        try:
            json.loads(source)
            return {"valid": True, "language": "json", "error": None}
        except json.JSONDecodeError as exc:
            return {"valid": False, "language": "json", "error": f"line {exc.lineno}: {exc.msg}"}
    # Lightweight delimiter balance check for TS/JS/JSX/TSX/etc.
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = set(pairs.values())
    stack: list[str] = []
    for ch in source:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in closing:
            if not stack or stack.pop() != ch:
                return {"valid": False, "language": lang, "error": f"Unbalanced delimiter '{ch}'"}
    if stack:
        return {"valid": False, "language": lang, "error": f"Unclosed delimiter expecting '{stack[-1]}'"}
    return {"valid": True, "language": lang, "error": None}
