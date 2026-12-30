"""Phase 52 tests: MAP_RECAP_3D archetype, music-only/no-SFX FFmpeg builder, duration guard & CLI."""
from pathlib import Path

import pytest
from typer.testing import CliRunner

from opengen.cli.main import app
from opengen.engines.social.models import VisualFormatType
from opengen.engines.social.universal_video_factory import UniversalVideoFactory


def test_map_recap_3d_enum_and_music_only_ffmpeg(tmp_path: Path) -> None:
    assert VisualFormatType.MAP_RECAP_3D.value == "map_recap_3d"

    # Silent mode (music_only=True, no track): must strip audio (-an)
    cmd_silent = UniversalVideoFactory.build_map_recap_ffmpeg_cmd(
        "in.mp4", str(tmp_path / "out.mp4"), duration=38.0, max_duration_sec=40.0, music_only=True
    )
    assert "-an" in cmd_silent
    assert "38.000" in cmd_silent

    # Single music track mode: must map 1:a:0, normalize -14 LUFS, no SFX inputs
    music = tmp_path / "bgm.mp3"
    music.write_bytes(b"fake")
    cmd_music = UniversalVideoFactory.build_map_recap_ffmpeg_cmd(
        "in.mp4", str(tmp_path / "out2.mp4"), duration=38.0, max_duration_sec=40.0, music_track_path=str(music)
    )
    assert "1:a:0" in cmd_music
    assert "-an" not in cmd_music
    assert any("loudnorm=I=-14" in tok for tok in cmd_music)


def test_map_recap_3d_rejects_over_duration(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="exceeds max_duration_sec"):
        UniversalVideoFactory._render_map_recap_3d(
            source_video_path=str(tmp_path / "missing.mp4"),
            output_mp4_path=str(tmp_path / "out.mp4"),
            duration=45.0,
            max_duration_sec=40.0,
        )


def test_cli_motion_travel_reel_help() -> None:
    runner = CliRunner()
    res = runner.invoke(app, ["motion", "travel-reel", "--help"])
    assert res.exit_code == 0
    assert "Timeline.json" in res.output
