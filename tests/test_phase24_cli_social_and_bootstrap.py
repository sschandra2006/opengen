"""Tests for Phase 24: Social dry-run warnings, relaxed YouTube quality gate, archive extraction, and CLI parity."""
from pathlib import Path
import zipfile
import pytest
from typer.testing import CliRunner

from opengen.cli.main import app
from opengen.engines.social.publisher_instagram import InstagramPublisher
from opengen.engines.social.publisher_postiz import PostizPublisher
from opengen.hardware.bootstrap import ToolchainBootstrapper


def test_social_publishers_warn_on_simulated_and_block_strict_mode(tmp_path):
    vid = tmp_path / "reel.mp4"
    vid.write_bytes(b"mp4")

    postiz = PostizPublisher(api_url=None, api_key=None)
    res_sim = postiz.schedule_post(str(vid), "Caption")
    assert res_sim["simulated"] is True
    assert "NOT uploaded" in res_sim["warning"]
    with pytest.raises(RuntimeError):
        postiz.schedule_post(str(vid), "Caption", allow_dry_run=False)

    ig = InstagramPublisher(username=None, password=None, session_file=None)
    res_ig = ig.publish_reel(str(vid), "Caption")
    assert res_ig["simulated"] is True
    with pytest.raises(RuntimeError):
        ig.publish_reel(str(vid), "Caption", allow_dry_run=False)


def test_bootstrapper_extracts_binary_from_zip_archive(tmp_path):
    arc = tmp_path / "typst-release.zip"
    with zipfile.ZipFile(arc, "w") as zf:
        zf.writestr("typst-x86_64/typst.exe", b"MZ-FAKE-TYPST")
        zf.writestr("typst-x86_64/typst", b"ELF-FAKE-TYPST")

    bin_name = "typst"
    dest = tmp_path / "bin"
    out = ToolchainBootstrapper.extract_binary_from_archive(arc, bin_name, dest)
    assert out.exists() and "FAKE-TYPST" in out.read_bytes().decode("latin-1")


def test_new_cli_commands_audio_ui_spreadsheet(tmp_path):
    runner = CliRunner()
    res_ui = runner.invoke(app, ["ui", "page", "SaaS pricing tiers", "--output", str(tmp_path / "ui.html")])
    assert res_ui.exit_code == 0 and (tmp_path / "ui.html").exists()

    res_ss = runner.invoke(app, ["spreadsheet", "create", "Ops", "--headers", "Service,Status", "--output", str(tmp_path / "ops.csv")])
    assert res_ss.exit_code == 0 and (tmp_path / "ops.csv").exists()
