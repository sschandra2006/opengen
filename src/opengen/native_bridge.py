"""
Optional Native Rust PyO3 Bridge (`opengen._native`).
Provides transparent zero-crash fallback to pure Python when the compiled
opengen-core wheel is absent on disk.
"""
from __future__ import annotations

from typing import Any, List, Optional, Tuple


def load_native_module() -> Optional[Any]:
    try:
        from opengen import _native
        return _native
    except Exception:
        return None


def has_native_rust() -> bool:
    return load_native_module() is not None


def native_humanize_prose(text: str) -> Optional[str]:
    mod = load_native_module()
    if mod and hasattr(mod, "humanize_prose"):
        return str(mod.humanize_prose(text))
    return None


def native_scan_ai_tells(text: str) -> Optional[Tuple[List[str], int]]:
    mod = load_native_module()
    if mod and hasattr(mod, "scan_ai_tells"):
        tells, count = mod.scan_ai_tells(text)
        return list(tells), int(count)
    return None
