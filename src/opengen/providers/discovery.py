"""
Zero-Hardcode Dynamic Model Discovery & Parameter-Tier Classifier.
Probes Ollama (/api/tags + /api/show), OpenAI-compatible endpoints (/v1/models),
and ComfyUI checkpoints dynamically without maintaining brittle name allowlists.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Dict, List, Optional
import httpx

from opengen.config import settings

_PARAM_RE = re.compile(r"(\d+(?:\.\d+)?)\s*([bm])\b", re.IGNORECASE)


@dataclass
class DiscoveredModel:
    model_id: str
    backend: str  # ollama | openai_compat | cloud
    param_billions: Optional[float] = None
    parameter_tier: str = "small"  # tiny | small | mid | frontier
    quantization: Optional[str] = None
    capabilities: List[str] = field(default_factory=list)
    context_window: int = 32000


def parse_parameter_billions(text: Optional[str]) -> Optional[float]:
    """Extracts parameter count in billions from strings like '14.8B', '8b', or '400M'."""
    if not text:
        return None
    matches = _PARAM_RE.findall(str(text))
    if not matches:
        return None
    val_str, unit = matches[-1]
    val = float(val_str)
    return round(val / 1000.0, 3) if unit.lower() == "m" else val


def tier_from_billions(billions: Optional[float], is_cloud_frontier: bool = False) -> str:
    """Maps parameter count cleanly into tiny (<=4.5B), small (<=10B), mid (10.1-40B), or frontier."""
    if billions is None:
        return "frontier" if is_cloud_frontier else "small"
    if billions <= 4.5:
        return "tiny"
    if billions <= 10.0:
        return "small"
    if billions <= 40.0:
        return "mid"
    return "frontier"


class DynamicModelCatalog:
    """Discovers live local & remote LLM metadata dynamically at runtime."""

    @classmethod
    def clear_cache(cls) -> None:
        cls.probe_ollama.cache_clear()

    @classmethod
    def _inspect_ollama_show(cls, client: httpx.Client, url: str, name: str) -> Dict[str, Any]:
        try:
            res = client.post(f"{url}/api/show", json={"name": name}, timeout=1.5)
            if res.status_code == 200:
                return res.json() or {}
        except Exception:
            pass
        return {}

    @classmethod
    @lru_cache(maxsize=4)
    def probe_ollama(cls, base_url: Optional[str] = None, inspect_details: bool = True) -> List[DiscoveredModel]:
        """Lists installed Ollama models and inspects parameter size + capabilities cleanly."""
        url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        try:
            with httpx.Client(timeout=1.5) as client:
                res = client.get(f"{url}/api/tags")
                if res.status_code != 200:
                    return []
                entries = res.json().get("models") or []
                discovered: List[DiscoveredModel] = []
                for entry in entries:
                    name = entry.get("name") or entry.get("model")
                    if not name:
                        continue
                    details = dict(entry.get("details") or {})
                    caps: List[str] = []
                    ctx = 32000
                    if inspect_details:
                        meta = cls._inspect_ollama_show(client, url, name)
                        details.update(meta.get("details") or {})
                        caps = list(meta.get("capabilities") or [])
                        for k, v in (meta.get("model_info") or {}).items():
                            if k.endswith(".context_length") and isinstance(v, int):
                                ctx = v
                    param_b = parse_parameter_billions(details.get("parameter_size")) or parse_parameter_billions(name)
                    discovered.append(
                        DiscoveredModel(
                            model_id=f"ollama/{name}",
                            backend="ollama",
                            param_billions=param_b,
                            parameter_tier=tier_from_billions(param_b),
                            quantization=details.get("quantization_level"),
                            capabilities=caps,
                            context_window=ctx,
                        )
                    )
                return discovered
        except Exception:
            return []

    @classmethod
    def probe_openai_compatible(cls, base_url: Optional[str] = None, api_key: Optional[str] = None) -> List[DiscoveredModel]:
        """Discovers models served on any OpenAI-compatible /v1/models endpoint (vLLM, LM Studio, remote)."""
        url = (base_url or settings.LOCAL_LLM_BASE_URL or "").rstrip("/")
        if not url:
            return []
        target = url if url.endswith("/v1") else f"{url}/v1"
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
        try:
            with httpx.Client(timeout=1.5, headers=headers) as client:
                res = client.get(f"{target}/models")
                if res.status_code != 200:
                    return []
                out: List[DiscoveredModel] = []
                for item in res.json().get("data") or []:
                    mid = str(item.get("id", "")).strip()
                    if not mid:
                        continue
                    param_b = parse_parameter_billions(mid)
                    prefixed = mid if "/" in mid else f"openai/{mid}"
                    out.append(
                        DiscoveredModel(
                            model_id=prefixed,
                            backend="openai_compat",
                            param_billions=param_b,
                            parameter_tier=tier_from_billions(param_b, is_cloud_frontier=param_b is None),
                        )
                    )
                return out
        except Exception:
            return []

    @classmethod
    def pick_best_local(cls, models: Optional[List[DiscoveredModel]] = None, max_billions: Optional[float] = None) -> Optional[DiscoveredModel]:
        """Selects the highest-parameter discovered local model within hardware ceiling."""
        pool = models if models is not None else cls.probe_ollama()
        if not pool:
            return None
        eligible = [m for m in pool if max_billions is None or (m.param_billions or 7.0) <= max_billions] or pool
        return max(eligible, key=lambda m: (m.param_billions or 0.0, "tools" in m.capabilities))
