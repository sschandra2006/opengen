"""Phase 54 offline tests: beat onset detection, tempo estimation & multi-act FFmpeg loop."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from opengen.engines.motion.beat_sync import analyze_onset_array, build_multi_act_music_loop


def _make_click_track(bpm: float = 120.0, dur_sec: float = 4.0, sr: int = 22050) -> np.ndarray:
    y = np.zeros(int(dur_sec * sr), dtype=np.float32)
    step = 60.0 / bpm
    t = 0.1
    while t < dur_sec - 0.1:
        i0 = int(t * sr)
        n = min(int(0.06 * sr), len(y) - i0)
        tt = np.arange(n, dtype=np.float32) / sr
        y[i0 : i0 + n] += np.sin(2.0 * math.pi * 440.0 * tt) * np.exp(-tt * 45.0) * 0.8
        t += step
    return y


def test_analyze_onset_array_detects_bpm_and_peaks() -> None:
    y = _make_click_track(bpm=120.0, dur_sec=5.0, sr=22050)
    res = analyze_onset_array(y, sample_rate=22050, hop=512, fps=30, bucket_sec=1.0)
    assert 110.0 <= res["bpm"] <= 132.0
    assert abs(res["duration_sec"] - 5.0) < 0.05
    assert len(res["peaks"]) >= 4


def test_build_multi_act_music_loop_exact_duration(tmp_path: Path) -> None:
    import shutil, wave

    if not shutil.which("ffmpeg"):
        return
    src_wav = tmp_path / "click.wav"
    pcm = (np.clip(_make_click_track(140.0, 2.5, 22050), -1.0, 1.0) * 32767).astype(np.int16)
    with wave.open(str(src_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(22050)
        wf.writeframes(pcm.tobytes())

    res = build_multi_act_music_loop(src_wav, tmp_path / "loop3x.m4a", passes=3, target_sec=6.8, crossfade_sec=0.15)
    assert Path(res["audio_path"]).exists()
    assert res["passes"] == 3
    assert abs(res["duration_sec"] - 6.8) < 0.08
