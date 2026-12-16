"""Phase 37 tests: unified ToolchainBootstrapper binary resolution and optional adapter paths."""

from __future__ import annotations

import builtins
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from opengen.engines.audio.transcriber import LocalAudioTranscriber
from opengen.engines.document.typst_compiler import TypstCompiler
from opengen.engines.image.model3d_adapter import BlenderFreeMoCapBridge, Forma3DAdapter
from opengen.engines.image.vectorizer import RasterVectorizer
from opengen.engines.motion.explainer_bridges import ExplainerBridges
from opengen.hardware.capabilities import CapabilityMatrix


def test_typst_compiler_resolves_local_bootstrap_binary(tmp_path):
    fake_typst = tmp_path / "typst.exe"
    fake_typst.write_text("bin", encoding="utf-8")

    with patch("opengen.hardware.bootstrap.ToolchainBootstrapper.resolve_binary", return_value=str(fake_typst)) as mock_resolve:
        assert TypstCompiler.is_typst_cli_installed() is True
        mock_resolve.assert_called_with("typst")

        out_pdf = tmp_path / "report.pdf"
        with patch("opengen.engines.document.typst_compiler.subprocess.run") as mock_run:
            mock_run.return_value = SimpleNamespace(returncode=0, stderr="")
            result = TypstCompiler.compile_document({"title": "Q1 Test"}, str(out_pdf))
            assert result == str(out_pdf)
            assert mock_run.call_args[0][0][0] == str(fake_typst)


def test_vectorizer_uses_vtracer_cli_fallback_via_bootstrapper(tmp_path):
    inp = tmp_path / "sample.png"
    inp.write_bytes(b"fake")
    out_svg = tmp_path / "sample.svg"

    def _fake_run(cmd, capture_output=True, text=True, timeout=30):
        out_svg.write_text('<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0h10v10z"/></svg>', encoding="utf-8")
        return SimpleNamespace(returncode=0, stderr="")

    real_import = builtins.__import__

    def _no_vtracer(name, *args, **kwargs):
        if name == "vtracer":
            raise ImportError("forced cli fallback")
        return real_import(name, *args, **kwargs)

    with (
        patch("builtins.__import__", side_effect=_no_vtracer),
        patch("opengen.hardware.bootstrap.ToolchainBootstrapper.resolve_binary", return_value="/local/bin/vtracer"),
        patch("subprocess.run", side_effect=_fake_run) as mock_run,
    ):
        svg = RasterVectorizer.vectorize_to_svg(str(inp), output_svg_path=str(out_svg))
        assert "<svg" in svg
        assert mock_run.call_args[0][0][0] == "/local/bin/vtracer"


def test_3d_and_explainer_bridges_use_bootstrapper_resolution(tmp_path):
    CapabilityMatrix.clear_cache()
    fake_caps = {
        "binaries": {"forma": True, "blender": True, "manim": True, "bun": False, "node": False, "remotion": True},
        "packages": {"manim_py": False},
    }
    with (
        patch("opengen.hardware.capabilities.CapabilityMatrix.snapshot", return_value=fake_caps),
        patch("opengen.hardware.bootstrap.ToolchainBootstrapper.resolve_binary", side_effect=lambda name: f"/opt/opengen/bin/{name}"),
        patch("subprocess.run") as mock_run,
    ):
        obj_out = tmp_path / "part.obj"
        obj_out.write_text("v 0 0 0\n", encoding="utf-8")
        mock_run.return_value = SimpleNamespace(returncode=0, stdout="", stderr="")

        Forma3DAdapter.build_model("pipe.add(1)", str(obj_out))
        assert mock_run.call_args_list[0][0][0][0] == "/opt/opengen/bin/forma"

        mp4_out = tmp_path / "turn.mp4"
        BlenderFreeMoCapBridge.render_turntable(str(obj_out), str(mp4_out))
        assert mock_run.call_args_list[1][0][0][0] == "/opt/opengen/bin/blender"

        ExplainerBridges.render_manim_if_available(str(tmp_path / "scene.py"))
        assert mock_run.call_args_list[2][0][0][0] == "/opt/opengen/bin/manim"

        assert ExplainerBridges.can_run_remotion() is True
        tsx = tmp_path / "RemotionScene.tsx"
        tsx.write_text("export const S = () => null;", encoding="utf-8")
        ExplainerBridges.render_remotion_if_available(str(tsx), str(tmp_path / "out.mp4"))
        assert mock_run.call_args_list[3][0][0][0] == "/opt/opengen/bin/remotion"


def test_transcriber_prefers_whisperx_then_native_words_then_syllables(tmp_path):
    wav = tmp_path / "clip.wav"
    wav.write_bytes(b"RIFF0000WAVEfmt ")

    seg = SimpleNamespace(
        text="hello world",
        start=0.0,
        end=1.0,
        words=[SimpleNamespace(word="hello", start=0.0, end=0.4), SimpleNamespace(word="world", start=0.5, end=0.95)],
    )
    fake_model = MagicMock()
    fake_model.transcribe.return_value = ([seg], SimpleNamespace(language="en"))
    fake_fw = SimpleNamespace(WhisperModel=MagicMock(return_value=fake_model))

    fake_wx = SimpleNamespace(
        load_align_model=MagicMock(return_value=("m", {"meta": 1})),
        load_audio=MagicMock(return_value=[0.0]),
        align=MagicMock(return_value={"segments": [{"words": [{"word": "hello", "start": 0.05, "end": 0.42}]}]}),
    )

    LocalAudioTranscriber._model_cache.clear()
    with (
        patch.dict(sys.modules, {"faster_whisper": fake_fw, "whisperx": fake_wx}),
        patch("opengen.engines.audio.transcriber.CapabilityMatrix.snapshot", return_value={"packages": {"faster_whisper": True, "whisperx": True, "torch_cuda": False}}),
    ):
        res = LocalAudioTranscriber.transcribe(str(wav))
        assert res["words"] == [{"word": "hello", "start": 0.05, "end": 0.42}]

    with (
        patch.dict(sys.modules, {"faster_whisper": fake_fw}),
        patch("opengen.engines.audio.transcriber.CapabilityMatrix.snapshot", return_value={"packages": {"faster_whisper": True, "whisperx": False, "torch_cuda": False}}),
    ):
        res_native = LocalAudioTranscriber.transcribe(str(wav))
        assert [w["word"] for w in res_native["words"]] == ["hello", "world"]
        assert res_native["words"][0]["start"] == 0.0


def test_capability_matrix_exposes_extended_optional_keys():
    CapabilityMatrix.clear_cache()
    snap = CapabilityMatrix.snapshot()
    assert "remotion" in snap["binaries"]
    for key in ("whisperx", "f5_tts", "vtracer_py"):
        assert key in snap["packages"]
