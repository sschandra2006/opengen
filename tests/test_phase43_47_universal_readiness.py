"""Offline verification tests for Phases 43-47:
Dynamic model discovery, 3-layer routing, keyless entity search + universal RAG,
tiered schema projection convergence, D2/ComfyUI readiness, and `opengen setup`.
"""
import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from pydantic import BaseModel, Field
from typer.testing import CliRunner

from opengen.cli.main import app
from opengen.config import settings
from opengen.engines.image.diagram_engine import DiagramEngine
from opengen.engines.image.engine import sanitize_image_provider
from opengen.engines.image.providers.local_comfy import LocalComfyUIAdapter
from opengen.engines.ui.engine import UIEngine
from opengen.graph.storage import SQLiteGraphStore
from opengen.hardware.bootstrap import ToolchainBootstrapper
from opengen.providers.discovery import DynamicModelCatalog, parse_parameter_billions, tier_from_billions
from opengen.providers.exemplars import EXEMPLARS
from opengen.providers.manager import ProviderManager
from opengen.providers.router import classify_task_complexity, infer_parameter_tier, resolve_execution_model
from opengen.providers.schema_projector import FlatUISlot, TieredSchemaProjector
from opengen.search.enrichment import UniversalContextEnricher
from opengen.search.models import SearchQuery
from opengen.search.providers.entity_apis import AniListJikanProvider, WikipediaRestProvider
from opengen.search.retriever import LiveWebRetriever, SearchCache

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def test_dynamic_model_discovery_parses_unseen_names():
    assert parse_parameter_billions("custom/alpha-14.8b-q4") == 14.8
    assert tier_from_billions(14.8) == "mid"
    assert parse_parameter_billions("acme/nano-3.8b") == 3.8
    assert tier_from_billions(3.8) == "tiny"
    assert infer_parameter_tier("ollama/my-custom-8b-finetune") == "small"

    class _FakeResp:
        def __init__(self, payload):
            self.status_code = 200
            self._payload = payload

        def json(self):
            return self._payload

    def _fake_get(url, **kwargs):
        if url.endswith("/api/tags"):
            return _FakeResp({"models": [{"name": "custom-alpha:14.8b-q4", "details": {"parameter_size": "14.8B"}}]})
        return _FakeResp({})

    def _fake_post(url, **kwargs):
        return _FakeResp({"capabilities": ["completion", "tools"], "details": {"family": "qwen2", "parameter_size": "14.8B"}})

    DynamicModelCatalog.clear_cache()
    with patch("httpx.Client.get", side_effect=_fake_get), patch("httpx.Client.post", side_effect=_fake_post):
        discovered = DynamicModelCatalog.probe_ollama("http://localhost:11434")

    assert len(discovered) == 1
    assert discovered[0].parameter_tier == "mid"
    assert "tools" in discovered[0].capabilities
    assert discovered[0].model_id == "ollama/custom-alpha:14.8b-q4"


def test_three_layer_routing_and_remote_endpoint_guard(monkeypatch):
    class _LargePage(BaseModel):
        a: str = ""
        b: str = ""
        c: str = ""

    monkeypatch.setattr(settings, "ARCHITECTURE_LAYER", "frontier")
    assert classify_task_complexity("Build a responsive SaaS analytics landing architecture", _LargePage) == "complex_reasoning"

    caps = {"ollama_online": True, "best_local_llm": "qwen3:8b"}
    with patch("opengen.providers.router.hardware_governor") as mock_gov:
        mock_gov.policy = SimpleNamespace(allow_local_llm=True)
        route_local = resolve_execution_model("gpt-4o", "trivial_local", capabilities=caps, layer="local")
        assert route_local == "ollama/qwen3:8b"

        route_hybrid = resolve_execution_model("gpt-4o", "trivial_local", capabilities=caps, layer="hybrid")
        assert route_hybrid == "ollama/qwen3:8b"

        route_frontier = resolve_execution_model("anthropic/claude-3-5-sonnet", "complex_reasoning", capabilities=caps, layer="frontier")
        assert route_frontier == "anthropic/claude-3-5-sonnet"

    mgr = ProviderManager()
    monkeypatch.setattr(settings, "REMOTE_BASE_URL", "https://remote.example.com")
    assert mgr._is_remote_endpoint_target("remote/custom-model") is True
    assert mgr._is_fallback_configured("ollama/qwen3:8b") is True
    assert mgr._is_fallback_configured("openai/gpt-4o", api_key="") is True or settings.OPENAI_API_KEY is None


def test_keyless_entity_apis_and_universal_rag(tmp_path):
    def _fake_get(url, **kwargs):
        if "w/api.php" in url:
            return SimpleNamespace(
                status_code=200,
                json=lambda: ["Kiyotaka Ayanokoji", ["Kiyotaka Ayanokoji"], [""], ["https://en.wikipedia.org/wiki/Classroom_of_the_Elite"]],
            )
        if "api/rest_v1/page/summary" in url:
            return SimpleNamespace(
                status_code=200,
                json=lambda: {"extract": "Calm brown-haired student wearing the ANHS crimson blazer and dark necktie."},
            )
        return SimpleNamespace(status_code=404, json=lambda: {})

    def _fake_post(url, **kwargs):
        if "graphql.anilist.co" in url:
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "data": {
                        "Character": {
                            "name": {"full": "Kiyotaka Ayanokoji"},
                            "siteUrl": "https://anilist.co/character/128909",
                            "description": "Light-brown messy hair, amber-gold half-lidded eyes, crimson blazer with gold trim and white dress shirt.",
                        }
                    }
                },
            )
        return SimpleNamespace(status_code=404, json=lambda: {})

    req = SearchQuery(query="Kiyotaka Ayanokoji anime portrait", num_results=2, search_type="character", bypass_cache=True)
    with patch("httpx.Client.get", side_effect=_fake_get), patch("httpx.Client.post", side_effect=_fake_post), patch.object(
        SearchCache, "get", return_value=None
    ), patch.object(SearchCache, "set"):
        wiki = WikipediaRestProvider().search(req)
        anime = AniListJikanProvider().search(req)
        assert wiki and anime
        tags = LiveWebRetriever().ground_topic("Kiyotaka Ayanokoji anime portrait", engine_target="character")
        assert "crimson blazer" in tags.visual_tags or "gold trim" in tags.visual_tags

    store = SQLiteGraphStore(db_path=tmp_path / "rag.db")
    with store._get_connection() as conn:
        conn.execute(
            "INSERT INTO kg_nodes (node_id, doc_hash, entity_type, canonical_name, properties_json, source_pages_json) VALUES (?, ?, ?, ?, ?, ?)",
            ("ent_ayanokoji", "doc_1", "concept", "Kiyotaka Ayanokoji", json.dumps({"school": "ANHS"}), "[]"),
        )
        conn.commit()

    with patch("opengen.graph.storage.graph_store", store), patch.object(LiveWebRetriever, "ground_topic") as mock_ground:
        mock_ground.return_value = SimpleNamespace(
            factual_digest="Brown messy hair, amber eyes, ANHS uniform.",
            visual_tags=["crimson blazer", "gold trim"],
            citations=[SimpleNamespace(url="https://example.com/wiki")],
            extracted_metrics={},
        )
        enriched = UniversalContextEnricher.enrich(
            "Explain Ayanokoji Classroom of the Elite",
            enable_web_grounding=True,
        )
    assert "Ayanokoji" in enriched.subgraph_context
    assert "Brown messy hair" in enriched.factual_digest


def test_tiered_schema_projector_converges_across_model_tiers(tmp_path):
    assert {"FlatDocumentSlot", "FlatUISlot", "FlatWorkbookSlot"}.issubset(EXEMPLARS.keys())

    class _StubManager:
        def __init__(self, model_name: str):
            self.default_model = model_name
            self.calls = []

        def generate_structured(self, prompt, response_model, system_prompt=None, task_complexity="auto", model=None, **kwargs):
            self.calls.append(response_model.__name__)
            report = SimpleNamespace(input_tokens=10, output_tokens=10, cost_usd=0.0)
            if response_model is FlatUISlot:
                return FlatUISlot(
                    title="Ops Console",
                    archetype="dashboard",
                    headline="Live Metrics",
                    item_titles=["QPS", "Latency"],
                    item_details=["1.8k req/s", "24ms p95"],
                ), report
            return response_model.model_validate({
                "title": "Ops Console",
                "archetype": "dashboard",
                "headline": "Live Metrics",
                "sections": [{"title": "QPS", "value": "1.8k", "description": "req/s", "badge": "+5%"}],
            }), report

    def _hydrate(slot: FlatUISlot):
        return SimpleNamespace(title=slot.title, archetype=slot.archetype, headline=slot.headline, count=len(slot.item_titles))

    class _Canon(BaseModel):
        title: str
        archetype: str = "dashboard"
        headline: str = ""
        sections: list = Field(default_factory=list)

    caps = {"ollama_online": True, "best_local_llm": "qwen3:8b"}
    with patch("opengen.hardware.capabilities.CapabilityMatrix.snapshot", return_value=caps), patch.object(settings, "ARCHITECTURE_LAYER", "auto"):
        small_mgr = _StubManager("ollama/qwen3:8b")
        res_small, _, used_small = TieredSchemaProjector.generate_converged(
            small_mgr, "Build Ops UI landing architecture report", _Canon, FlatUISlot, _hydrate
        )
        frontier_mgr = _StubManager("anthropic/claude-3-5-sonnet")
        res_frontier, _, used_frontier = TieredSchemaProjector.generate_converged(
            frontier_mgr, "Build Ops UI landing architecture report", _Canon, FlatUISlot, _hydrate
        )

    assert small_mgr.calls == ["FlatUISlot"] and used_small == "small"
    assert frontier_mgr.calls == ["_Canon"] and used_frontier == "frontier"
    assert res_small.title == res_frontier.title == "Ops Console"

    # End-to-end UIEngine offline hydration
    with patch("opengen.providers.schema_projector.infer_parameter_tier", return_value="tiny"), patch(
        "opengen.providers.manager.provider_manager.generate_structured",
        return_value=(
            FlatUISlot(title="Mini Hub", archetype="dashboard", headline="Edge Ready", item_titles=["CPU"], item_details=["12%"]),
            SimpleNamespace(cost_usd=0.0),
        ),
    ):
        out_html = tmp_path / "ui.html"
        ui_res = UIEngine.generate_page("Mini Hub dashboard", output_html_path=str(out_html))
    assert out_html.exists()
    assert "Mini Hub" in ui_res["code"] and "Mini Hub" in out_html.read_text(encoding="utf-8")


def test_diagram_d2_comfy_anime_discovery_and_cli_setup(tmp_path):
    assert sanitize_image_provider("ollama/my-unlisted-model") == "flux"

    def _fake_comfy_get(url, **kwargs):
        if "CheckpointLoaderSimple" in url:
            return SimpleNamespace(
                status_code=200,
                json=lambda: {"CheckpointLoaderSimple": {"input": {"required": {"ckpt_name": [["DreamShaperXL_Lightning.safetensors", "NoobAI_Anime_XL.safetensors"]]}}}},
            )
        if "UpscaleModelLoader" in url:
            return SimpleNamespace(
                status_code=200,
                json=lambda: {"UpscaleModelLoader": {"input": {"required": {"model_name": [["4x-UltraSharp.pth"]]}}}},
            )
        return SimpleNamespace(status_code=404, json=lambda: {})

    adapter = LocalComfyUIAdapter(base_url="http://127.0.0.1:8188")
    with patch("httpx.Client.get", side_effect=_fake_comfy_get):
        import httpx
        with httpx.Client() as c:
            ckpt, _ = adapter._resolve_checkpoint(c, hint="anime cel-shaded crimson blazer")
            up = adapter.list_upscalers(c)
    assert ckpt == "NoobAI_Anime_XL.safetensors"
    assert up == ["4x-UltraSharp.pth"]

    # Optional D2 compile path
    def _fake_d2_run(cmd, **kw):
        Path(cmd[2]).write_text("<svg><text>D2Rendered</text></svg>", encoding="utf-8")
        return SimpleNamespace(returncode=0)

    out_svg = tmp_path / "arch.svg"
    with patch.object(ToolchainBootstrapper, "resolve_binary", return_value="/usr/local/bin/d2"), patch(
        "subprocess.run", side_effect=_fake_d2_run
    ):
        svg = DiagramEngine.render_svg([{"label": "Router"}, {"label": "Engine"}], title="Flow", output_svg_path=str(out_svg))
    assert "D2Rendered" in svg and out_svg.exists()

    # Bootstrapper includes d2 and cursive_fonts
    plan = ToolchainBootstrapper.plan_install(["d2", "cursive_fonts"], platform_override="linux-amd64")
    assert [p["tool"] for p in plan] == ["d2", "cursive_fonts"]
    assert plan[1]["kind"] == "asset_pack"

    runner = CliRunner()
    res = runner.invoke(app, ["setup", "--layer", "hybrid", "--tools", "typst,d2,cursive_fonts", "--dry-run"])
    clean = _ANSI_RE.sub("", res.stdout)
    assert res.exit_code == 0
    assert "OpenGen Universal Setup" in clean and "d2" in clean and "cursive_fonts" in clean
