"""Lazy open-weight neural image-to-3D adapter (TRELLIS.2 MIT default; Hunyuan3D flagged)."""
from __future__ import annotations

import importlib.util
from typing import Any, Dict

from opengen.domain.errors import MissingBackendError

_BACKENDS: Dict[str, Dict[str, Any]] = {
    "trellis2": {
        "module": "trellis",
        "license": "MIT",
        "commercial_safe": True,
        "region_notes": "",
        "min_mem_gb": 6.0,
    },
    "hunyuan3d": {
        "module": "hy3dgen",
        "license": "TENCENT-COMMUNITY",
        "commercial_safe": False,
        "region_notes": "Subject to Tencent Community License regional & commercial restrictions.",
        "min_mem_gb": 6.0,
    },
}


class NeuralMeshAdapter:
    """Capability-gated open-weight 3D mesh generator adapter."""

    @classmethod
    def metadata(cls, backend: str = "trellis2") -> Dict[str, Any]:
        key = backend.lower().strip()
        if key not in _BACKENDS:
            raise ValueError(f"Unknown neural 3D backend: {backend}")
        return dict(_BACKENDS[key])

    @classmethod
    def is_available(cls, backend: str = "trellis2") -> bool:
        meta = cls.metadata(backend)
        return importlib.util.find_spec(meta["module"]) is not None

    @classmethod
    def generate_mesh(cls, image_path: str, output_path: str, backend: str = "trellis2") -> str:
        meta = cls.metadata(backend)
        if not cls.is_available(backend):
            raise MissingBackendError(
                f"Neural 3D backend '{backend}' is not installed. Run `opengen init` or use zero-GPU Sculta/FreeCAD."
            )
        raise MissingBackendError(f"Neural 3D backend '{backend}' runtime bridge pending weights ({meta['license']}).")
