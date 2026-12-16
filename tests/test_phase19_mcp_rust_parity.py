"""Tests for Phase 19: Rust crate structure, MCP stdio worker RPC parity, and CI wheel workflow validation."""
from pathlib import Path
import yaml

from opengen.mcp.server import MCP_TOOLS, _handle_jsonrpc_request


def test_rust_crates_and_ci_workflow_present():
    root = Path(__file__).resolve().parent.parent
    core_toml = root / "crates" / "opengen-core" / "Cargo.toml"
    core_rs = root / "crates" / "opengen-core" / "src" / "lib.rs"
    mcp_toml = root / "crates" / "opengen-mcp" / "Cargo.toml"
    mcp_rs = root / "crates" / "opengen-mcp" / "src" / "main.rs"
    wf_yml = root / ".github" / "workflows" / "rust-wheels.yml"

    for p in (core_toml, core_rs, mcp_toml, mcp_rs, wf_yml):
        assert p.exists(), f"Missing Rust deliverable: {p}"

    assert "opengen._native" in (root / "crates" / "opengen-core" / "pyproject.toml").read_text(encoding="utf-8")
    assert "humanize_prose_native" in mcp_rs.read_text(encoding="utf-8")
    wf = yaml.safe_load(wf_yml.read_text(encoding="utf-8"))
    assert "rust-unit-tests" in wf["jobs"] and "build-pyo3-wheels" in wf["jobs"]


def test_python_mcp_worker_jsonrpc_initialize_and_tools_list():
    init_resp = _handle_jsonrpc_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp["result"]["protocolVersion"] == "2024-11-05"

    list_resp = _handle_jsonrpc_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    listed_names = {t["name"] for t in list_resp["result"]["tools"]}
    assert set(MCP_TOOLS.keys()) == listed_names
    assert {"generate_diagram", "edit_image", "query_subgraph"}.issubset(listed_names)
