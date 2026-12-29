"""Task 2a: Kokoro ONNX discovery must include data/models/kokoro/."""
from pathlib import Path

from opengen.engines.audio.kokoro_adapter import KokoroOnnxAdapter


def test_kokoro_discovers_data_models_kokoro(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENGEN_KOKORO_MODEL", raising=False)
    monkeypatch.delenv("OPENGEN_KOKORO_VOICES", raising=False)
    monkeypatch.chdir(tmp_path)

    kokoro_dir = tmp_path / "data" / "models" / "kokoro"
    kokoro_dir.mkdir(parents=True)
    m = kokoro_dir / "kokoro-v1.0.onnx"
    v = kokoro_dir / "voices-v1.0.bin"
    m.write_bytes(b"fake-onnx")
    v.write_bytes(b"fake-voices")

    got_m, got_v = KokoroOnnxAdapter.resolve_model_paths()
    assert got_m == m
    assert got_v == v
