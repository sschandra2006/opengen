"""Task 7: Unified open-source ProviderCatalog and entry_points plugin loader."""
from unittest.mock import MagicMock, patch

from opengen.providers.catalog import ProviderCatalog, ProviderEntry


def test_catalog_excludes_paid_generators():
    import re
    catalog = ProviderCatalog()
    ids = {e.id.lower() for e in catalog.entries}
    for paid in ("openai_dalle", "together_flux", "recraft", "elevenlabs", "suno", "udio", "veo", "kling", "meshy", "tripo"):
        pat = re.compile(rf"(^|_){re.escape(paid)}(_|$)")
        assert not any(pat.search(eid) for eid in ids), f"Paid generator leaked into ProviderCatalog: {paid}"


def test_catalog_filters_commercial_safe_and_offline():
    catalog = ProviderCatalog()
    comm_safe = catalog.filter(commercial_safe_only=True)
    assert all(e.commercial_safe for e in comm_safe)
    assert any("f5_tts" in e.id for e in catalog.entries)
    assert not any("f5_tts" in e.id for e in comm_safe)
    assert not any("hunyuan3d" in e.id for e in comm_safe)

    offline = catalog.filter(offline_only=True)
    assert all(e.offline_capable for e in offline)
    assert not any("edge_tts" in e.id for e in offline)


def test_catalog_loads_external_entry_points():
    ext_entry = ProviderEntry(
        id="custom_local_tts",
        modality="audio",
        license="MIT",
        commercial_safe=True,
        offline_capable=True,
        min_mem_gb=0.5,
    )
    fake_ep = MagicMock()
    fake_ep.load.return_value = lambda: [ext_entry]

    with patch("opengen.providers.catalog.entry_points", return_value=[fake_ep]):
        catalog = ProviderCatalog(load_plugins=True)
    assert any(e.id == "custom_local_tts" for e in catalog.entries)
