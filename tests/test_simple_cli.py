"""Task 12: Unified `opengen generate` CLI entrypoint."""
import json
from typer.testing import CliRunner

from opengen.cli.main import app


def test_cli_generate_routes_diagram_offline_json(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENGEN_PRIVACY_MODE", "offline_only")
    runner = CliRunner()
    res = runner.invoke(app, ["generate", "create a diagram of api gateway architecture", "--offline", "--json"])
    assert res.exit_code == 0, res.output
    data = json.loads(res.output)
    assert "engine" in data
    assert "artifacts" in data
    assert "provider_used" in data
    assert "is_fallback" in data
