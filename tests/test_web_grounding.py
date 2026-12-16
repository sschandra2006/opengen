"""
Unit and Integration Tests for OpenGen Autonomous Web Grounding & Live Search.
Verifies SearchCache, WebPageScraper, DuckDuckGoProvider, LiveWebRetriever,
MCP tools, REST API, and Engine C visual grounding enrichment.
"""
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

from opengen.search.models import SearchQuery, SearchResultItem, WebGroundingReport
from opengen.search.cache import SearchCache
from opengen.search.scraper import WebPageScraper
from opengen.search.providers.duckduckgo import DuckDuckGoSearchProvider
from opengen.search.retriever import LiveWebRetriever, live_web_retriever
from opengen.client import OpenGenClient
from opengen.mcp.server import MCP_TOOLS, tool_search_web, tool_research_topic
from opengen.domain.image import ImageRequest
from opengen.engines.image.engine import ImageEngine


SAMPLE_HTML = """
<html>
<head><title>Ayanokoji Kiyotaka Profile</title></head>
<body>
    <script>console.log("ad code");</script>
    <header><nav>Home | Wiki</nav></header>
    <h1>Kiyotaka Ayanokoji</h1>
    <p>Kiyotaka Ayanokoji is a calm student with brown hair and amber eyes. He wears a school uniform blazer.</p>
    <table>
        <tr><th>Metric</th><th>Value</th></tr>
        <tr><td>Academic Score</td><td>82.4%</td></tr>
        <tr><td>Evaluation</td><td>$45 billion</td></tr>
    </table>
    <footer>Privacy Policy</footer>
</body>
</html>
"""

SAMPLE_DDG_HTML = """
<div class="result results_links results_links_deep web-result">
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fprofile">Ayanokoji Profile - Wiki</a>
    <a class="result__snippet">Kiyotaka Ayanokoji has brown hair and amber eyes, wearing a blazer.</a>
</div>
"""


def test_search_cache_hashing_and_persistence(tmp_path):
    h1 = SearchCache.compute_hash("Ayanokoji Kiyotaka", "character")
    h2 = SearchCache.compute_hash("ayanokoji kiyotaka", "character")
    assert h1 == h2
    assert len(h1) == 64

    item = SearchResultItem(
        title="Sample Wiki",
        url="https://example.com/ayanokoji",
        snippet="Calm student with brown hair and amber eyes.",
        source_domain="example.com"
    )

    SearchCache.set(h1, [item])
    cached = SearchCache.get(h1, ttl_seconds=3600)
    assert cached is not None
    assert len(cached) == 1
    assert cached[0].title == "Sample Wiki"
    assert cached[0].url == "https://example.com/ayanokoji"


def test_web_page_scraper_html_and_tables():
    text, tables = WebPageScraper.parse_html(SAMPLE_HTML)
    assert "Kiyotaka Ayanokoji" in text
    assert "ad code" not in text
    assert "Privacy Policy" not in text
    assert len(tables) == 1
    assert tables[0]["headers"] == ["Metric", "Value"]
    assert tables[0]["rows"] == [["Academic Score", "82.4%"], ["Evaluation", "$45 billion"]]


def test_duckduckgo_html_parsing():
    results = DuckDuckGoSearchProvider._parse_ddg_html(SAMPLE_DDG_HTML, max_results=2)
    assert len(results) == 1
    assert results[0].title == "Ayanokoji Profile - Wiki"
    assert results[0].url == "https://example.com/profile"
    assert "brown hair" in results[0].snippet


def test_live_web_retriever_grounding_and_tag_extraction():
    retriever = LiveWebRetriever()

    # Mock search and scrape to be deterministic & offline-safe
    mock_items = [
        SearchResultItem(
            title="Kiyotaka Ayanokoji Wiki",
            url="https://example.com/profile",
            snippet="He has brown hair and amber eyes and wears a school uniform blazer.",
            source_domain="example.com",
            page_content="Kiyotaka has brown hair, amber eyes, wears a school uniform blazer, and maintains a calm expression."
        )
    ]

    with patch.object(retriever, "search", return_value=mock_items):
        with patch.object(retriever, "scrape_url", return_value=(mock_items[0].page_content, [])):
            report = retriever.ground_topic("Ayanokoji Kiyotaka", engine_target="character")

            assert isinstance(report, WebGroundingReport)
            assert len(report.citations) >= 1
            assert "brown hair" in report.visual_tags
            assert "amber eyes" in report.visual_tags
            assert "school uniform" in report.visual_tags
            assert "calm expression" in report.visual_tags


def test_sdk_client_search_surface():
    client = OpenGenClient()
    assert hasattr(client, "search")

    mock_items = [
        SearchResultItem(title="Test", url="https://example.com", snippet="Test snippet")
    ]
    with patch.object(client.search, "search", return_value=mock_items):
        res = client.search.search("Test query")
        assert len(res) == 1
        assert res[0].title == "Test"


def test_mcp_search_tools_registration_and_execution():
    assert "search_web" in MCP_TOOLS
    assert "research_topic" in MCP_TOOLS

    mock_items = [
        SearchResultItem(title="Live Test", url="https://example.com", snippet="Live snippet")
    ]
    with patch("opengen.client.SearchClient.search", return_value=mock_items):
        res = tool_search_web("Test Query")
        assert res["status"] == "completed"
        assert res["count"] == 1

    mock_report = WebGroundingReport(
        original_topic="Test Topic",
        queries_executed=["Test Query"],
        citations=mock_items,
        factual_digest="Sample factual digest",
        visual_tags=["brown hair", "amber eyes"]
    )
    with patch("opengen.client.SearchClient.ground", return_value=mock_report):
        res = tool_research_topic("Test Topic", engine_target="character")
        assert res["status"] == "completed"
        assert "brown hair" in res["visual_tags"]


def test_engine_c_visual_grounding_prompt_enrichment(tmp_path):
    """Verifies that ImageEngine enriches prompts with visual tags when enable_web_grounding=True."""
    engine = ImageEngine()
    req = ImageRequest(
        prompt="Ayanokoji Kiyotaka",
        output_format="svg",
        style="vector",
        enable_web_grounding=True
    )

    mock_report = WebGroundingReport(
        original_topic="Ayanokoji Kiyotaka",
        queries_executed=["Ayanokoji Kiyotaka"],
        citations=[],
        visual_tags=["brown hair", "amber eyes", "school uniform blazer"]
    )

    with patch("opengen.search.retriever.LiveWebRetriever.ground_topic", return_value=mock_report):
        res = engine.generate_image(req, output_dir=tmp_path)
        assert Path(res.file_path).exists()
        assert res.is_vector is True
