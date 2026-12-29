"""Task 1: Ensure ImageEngine has zero paid SaaS generator adapters in the core path."""
from pathlib import Path
from unittest.mock import patch

import httpx

from opengen.domain.image import ImageRequest
from opengen.engines.image.engine import ImageEngine

PAID_DOMAINS = (
    "api.openai.com",
    "api.together.xyz",
    "external.api.recraft.ai",
)


def test_image_engine_source_has_no_paid_adapter_imports():
    src = Path("src/opengen/engines/image/engine.py").read_text(encoding="utf-8")
    for forbidden in (
        "TogetherFluxAdapter",
        "OpenAIDalleAdapter",
        "RecraftVectorAdapter",
        "together_flux",
        "openai_dalle",
        "recraft_vector",
    ):
        assert forbidden not in src, f"Core ImageEngine still references paid adapter '{forbidden}'"


def test_image_engine_never_calls_paid_domains_without_keys(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TOGETHER_API_KEY", raising=False)
    monkeypatch.delenv("RECRAFT_API_KEY", raising=False)
    monkeypatch.setenv("OPENGEN_ALLOW_PUBLIC_AI", "0")

    called_urls = []
    orig_request = httpx.Client.request

    def spy_request(self, method, url, *args, **kwargs):
        url_str = str(url)
        called_urls.append(url_str)
        for domain in PAID_DOMAINS:
            if domain in url_str:
                raise AssertionError(f"Paid generator domain invoked: {url_str}")
        raise httpx.ConnectError(f"Blocked outbound call in offline test: {url_str}")

    with patch.object(httpx.Client, "request", new=spy_request):
        engine = ImageEngine()
        for fmt in ("png", "svg"):
            for prov in (None, "flux", "dalle", "recraft"):
                req = ImageRequest(
                    prompt="minimalist geometric mountain",
                    output_format=fmt,
                    provider_preference=prov,
                    bypass_cache=True,
                )
                res = engine.generate_image(req, output_dir=tmp_path)
                assert Path(res.file_path).exists()
                assert res.cost_usd == 0.0

    for url in called_urls:
        for domain in PAID_DOMAINS:
            assert domain not in url
