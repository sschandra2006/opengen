"""Tests for Phase 17: Prebuilt Rust CLI & ONNX bootstrapper, SHA-256 verification, and CLI setup-tools."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from typer.testing import CliRunner

from opengen.cli.main import app
from opengen.hardware.bootstrap import ToolchainBootstrapper
from opengen.hardware.capabilities import CapabilityMatrix


def test_bootstrapper_plan_and_sha256_verification(tmp_path):
    plan = ToolchainBootstrapper.plan_install(["typst", "kokoro"], platform_override="linux-amd64")
    assert len(plan) == 2
    assert plan[0]["tool"] == "typst" and "linux-musl" in plan[0]["url"]
    assert plan[1]["tool"] == "kokoro" and plan[1]["kind"] == "onnx_model"

    good_file = tmp_path / "good.bin"
    payload = b"opengen-verified-bytes"
    import hashlib
    good_sha = hashlib.sha256(payload).hexdigest()

    with patch("httpx.Client.get", return_value=SimpleNamespace(raise_for_status=lambda: None, content=payload)):
        out = ToolchainBootstrapper.download_verified("https://example.com/tool.bin", good_file, expected_sha256=good_sha)
    assert out.exists() and out.read_bytes() == payload

    bad_file = tmp_path / "bad.bin"
    with patch("httpx.Client.get", return_value=SimpleNamespace(raise_for_status=lambda: None, content=payload)):
        with pytest.raises(ValueError, match="SHA-256 mismatch"):
            ToolchainBootstrapper.download_verified("https://example.com/tool.bin", bad_file, expected_sha256="0" * 64)
    assert not bad_file.exists()


def test_capability_matrix_detects_opengen_bin_directory(tmp_path):
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir(parents=True)
    exe_name = "typst.exe" if Path("C:/Windows").exists() else "typst"
    (fake_bin / exe_name).write_bytes(b"MZ")

    CapabilityMatrix.clear_cache()
    with patch.object(ToolchainBootstrapper, "bin_dir", return_value=fake_bin):
        resolved = ToolchainBootstrapper.resolve_binary("typst")
    assert resolved is not None and Path(resolved).exists()


def test_cli_setup_tools_dry_run():
    runner = CliRunner()
    res = runner.invoke(app, ["setup-tools", "--tools", "typst,vtracer", "--dry-run"])
    assert res.exit_code == 0
    assert "typst" in res.stdout and "vtracer" in res.stdout
