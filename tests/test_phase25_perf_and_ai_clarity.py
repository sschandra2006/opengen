"""Phase 25 tests: cold-start lazy imports, lossless MCP schemas, AI discoverability, and Graphify cache."""
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

from opengen.graph.codebase_graph import CodebaseGraphBuilder
from opengen.mcp.server import MCP_TOOLS, _build_tool_input_schema
from opengen.orchestrator.orchestrator import SYSTEM_PROMPT
from opengen.providers.exemplars import EXEMPLARS


def test_opengen_client_lazy_import_is_fast_and_complete():
    code = (
        "import time; t0 = time.perf_counter(); "
        "from opengen import OpenGenClient; t1 = time.perf_counter(); "
        "c = OpenGenClient(); t2 = time.perf_counter(); "
        "assert 'opengen.engines.document.engine' not in __import__('sys').modules; "
        "assert 'opengen.engines.social.engine' not in __import__('sys').modules; "
        "print(f'{t1-t0:.4f},{t2-t1:.4f}')"
    )
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    imp_s, init_s = [float(x) for x in res.stdout.strip().splitlines()[-1].split(",")]
    assert imp_s < 1.5, f"Cold import too slow: {imp_s:.3f}s"
    assert init_s < 0.05, f"Client init too slow: {init_s:.3f}s"


def test_mcp_schema_unwraps_optional_list_and_exposes_all_engines():
    def _sample_fn(
        title: str,
        count: Optional[int] = 5,
        items: List[Dict[str, str]] = (),
        active: bool = True,
    ) -> dict:
        return {}

    schema = _build_tool_input_schema(_sample_fn)
    props = schema["properties"]
    assert schema["required"] == ["title"]
    assert props["count"]["type"] == "integer"
    assert props["count"]["default"] == 5
    assert props["items"]["type"] == "array"
    assert props["active"]["type"] == "boolean"
    assert props["active"]["default"] is True

    expected_tools = {
        "experimental_image_generate",
        "generate_audio",
        "generate_ui",
        "generate_spreadsheet",
        "generate_3d",
        "create_carousel",
        "create_thumbnail",
        "create_meme",
    }
    assert expected_tools.issubset(set(MCP_TOOLS.keys()))


def test_ai_context_artifacts_and_exemplars():
    assert "PlannedDocumentOutline" in EXEMPLARS
    assert "_GeneratedPage" in EXEMPLARS
    for tool_name in ("generate_spreadsheet", "generate_audio", "generate_ui", "generate_3d"):
        assert tool_name in SYSTEM_PROMPT

    root = Path(__file__).resolve().parent.parent
    llms_txt = (root / "llms.txt").read_text(encoding="utf-8")
    assert len(llms_txt) < 4096
    assert "OpenGen" in llms_txt


def test_graphify_cache_minified_json_and_symbol_index(monkeypatch):
    builder = CodebaseGraphBuilder()

    def _fail_rebuild(*args, **kwargs):
        raise AssertionError("query() should load cached codebase_graph.json instead of rebuilding")

    monkeypatch.setattr(builder, "build", _fail_rebuild)
    res = builder.query("client")
    assert res.get("match_count", 0) >= 1

    root = Path(__file__).resolve().parent.parent
    raw_json = (root / ".planning" / "graphs" / "codebase_graph.json").read_text(encoding="utf-8")
    assert "\n  " not in raw_json  # Minified serialization
    data = json.loads(raw_json)
    assert len(data.get("nodes", {})) > 100

    kg_md = (root / ".planning" / "graphs" / "KNOWLEDGE_GRAPH.md").read_text(encoding="utf-8")
    assert "OpenGenClient" in kg_md

    rust_main = (root / "crates" / "opengen-mcp" / "src" / "main.rs").read_text(encoding="utf-8")
    assert '.get("nodes")' in rust_main
