"""Task 13a: Conformance suite for ProviderCatalog, TOOL_CATALOG, and local open-source adapters."""
import re

from opengen.hardware.bootstrap import TOOL_CATALOG
from opengen.providers.catalog import ProviderCatalog

PAID_SAAS = ("openai_dalle", "together_flux", "recraft", "elevenlabs", "suno", "udio", "veo", "kling", "meshy", "tripo")


def test_provider_catalog_conformance():
    cat = ProviderCatalog(load_plugins=False)
    assert len(cat.entries) >= 20
    seen = set()
    for e in cat.entries:
        assert e.id not in seen, f"Duplicate provider id: {e.id}"
        seen.add(e.id)
        assert e.modality
        assert e.license
        assert isinstance(e.commercial_safe, bool)
        assert isinstance(e.offline_capable, bool)
        assert e.min_mem_gb >= 0.0
        for paid in PAID_SAAS:
            assert not re.search(rf"(^|_){re.escape(paid)}(_|$)", e.id.lower()), f"Paid provider leaked: {e.id}"


def test_tool_catalog_conformance():
    assert len(TOOL_CATALOG) >= 6
    for name, spec in TOOL_CATALOG.items():
        assert spec.get("kind") in {"binary", "asset_pack", "onnx_model"}
        assert spec.get("version")
        assert spec.get("license")
        assert isinstance(spec.get("commercial_safe"), bool)
        sha_map = spec.get("sha256", {})
        assert sha_map
        for key, digest in sha_map.items():
            assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest.lower()), (
                f"Invalid sha256 for {name}:{key}"
            )
