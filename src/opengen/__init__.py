"""
OpenGen: Modular, Open-Source, Self-Hostable AI Multi-Modal Generation Framework.
Model-agnostic across 1.5B-8B local models and frontier cloud APIs via lazy exports.
"""
from __future__ import annotations

import importlib
from typing import Any, Dict, Tuple

__version__ = "1.1.0"
__author__ = "OpenGen Maintainers"
__license__ = "Apache-2.0"

_LAZY_EXPORTS: Dict[str, Tuple[str, str]] = {
    "OpenGenClient": ("opengen.client", "OpenGenClient"),
    "DocumentResult": ("opengen.client", "DocumentResult"),
    "PresentationResult": ("opengen.client", "PresentationResult"),
    "ImageResult": ("opengen.client", "ImageResult"),
    "MotionResult": ("opengen.client", "MotionResult"),
    "HandwritingResult": ("opengen.client", "HandwritingResult"),
    "AudioResult": ("opengen.client", "AudioResult"),
    "UIResult": ("opengen.client", "UIResult"),
    "settings": ("opengen.config", "settings"),
    "CapabilityMatrix": ("opengen.hardware.capabilities", "CapabilityMatrix"),
    "ProviderManager": ("opengen.providers.manager", "ProviderManager"),
    "SkillOptimizer": ("opengen.skillopt", "SkillOptimizer"),
}

__all__ = [*_LAZY_EXPORTS.keys(), "__version__"]


def __getattr__(name: str) -> Any:
    if name in _LAZY_EXPORTS:
        mod_path, attr = _LAZY_EXPORTS[name]
        return getattr(importlib.import_module(mod_path), attr)
    raise AttributeError(f"module 'opengen' has no attribute {name!r}")
