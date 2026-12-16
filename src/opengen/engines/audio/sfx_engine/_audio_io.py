"""
Shared low-level audio I/O helpers for ContentAI Universal SFX Engine.
Supports WAV, MP3, OGG, AAC, and M4A via stdlib wave + FFmpeg without external audio deps.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Tuple

import numpy as np

SUPPORTED_AUDIO_EXTS = {".wav", ".mp3", ".ogg", ".aac", ".m4a"}
DEFAULT_SR = 48000


def ffmpeg_bin() -> str:
    return shutil.which("ffmpeg") or "ffmpeg"


def ffprobe_bin() -> str:
    return shutil.which("ffprobe") or "ffprobe"


def probe_media(path: Path) -> dict:
    """Return ffprobe JSON format + streams metadata."""
    cmd = [
        ffprobe_bin(), "-v", "error",
        "-show_format", "-show_streams", "-of", "json", str(path),
    ]
    out = subprocess.check_output(cmd, stderr=subprocess.PIPE).decode("utf-8", errors="ignore")
    return json.loads(out)


def decode_audio(path: Path, target_sr: int = DEFAULT_SR, channels: int = 2) -> Tuple[np.ndarray, int]:
    """Decode any supported audio/video file to float32 NumPy array at target_sr."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Audio file not found: {p}")

    # Fast path for native uncompressed PCM WAV matching sample rate & channels
    if p.suffix.lower() == ".wav":
        try:
            with wave.open(str(p), "rb") as wf:
                if wf.getsampwidth() == 2 and wf.getframerate() == target_sr and wf.getnchannels() == channels:
                    raw = wf.readframes(wf.getnframes())
                    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                    if channels > 1:
                        arr = arr.reshape(-1, channels)
                    return arr, target_sr
        except Exception:
            pass

    # FFmpeg decode to stdout raw f32le PCM (avoids temp disk files)
    cmd = [
        ffmpeg_bin(), "-v", "error", "-y",
        "-i", str(p),
        "-vn",
        "-ar", str(target_sr),
        "-ac", str(channels),
        "-f", "f32le",
        "pipe:1",
    ]
    raw = subprocess.check_output(cmd, stderr=subprocess.PIPE)
    arr = np.frombuffer(raw, dtype=np.float32).copy()
    if channels > 1:
        n_frames = len(arr) // channels
        arr = arr[: n_frames * channels].reshape(n_frames, channels)
    return arr, target_sr


def write_wav_pcm16(path: Path, data: np.ndarray, sr: int = DEFAULT_SR) -> Path:
    """Write mono or stereo float32 array [-1, 1] to 16-bit PCM WAV."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    arr = np.clip(data, -1.0, 1.0)
    pcm = (arr * 32767.0).astype(np.int16)
    ch = 1 if pcm.ndim == 1 else pcm.shape[1]
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(ch)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out


def apply_fades(arr: np.ndarray, sr: int, fade_in_sec: float = 0.01, fade_out_sec: float = 0.05) -> np.ndarray:
    """Apply smooth linear fade-in and fade-out without mutating input."""
    out = arr.copy()
    n = len(out)
    if n == 0:
        return out
    fi = min(int(round(fade_in_sec * sr)), n // 2)
    fo = min(int(round(fade_out_sec * sr)), n // 2)
    if fi > 1:
        ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)
        out[:fi] *= ramp[:, None] if out.ndim > 1 else ramp
    if fo > 1:
        ramp = np.linspace(1.0, 0.0, fo, dtype=np.float32)
        out[-fo:] *= ramp[:, None] if out.ndim > 1 else ramp
    return out


def audio_stats_db(arr: np.ndarray) -> Tuple[float, float]:
    """Return (rms_db, peak_db) for an array."""
    if arr.size == 0:
        return -90.0, -90.0
    rms = float(np.sqrt(np.mean(arr ** 2)))
    peak = float(np.max(np.abs(arr)))
    rms_db = round(20.0 * np.log10(max(rms, 1e-6)), 2)
    peak_db = round(20.0 * np.log10(max(peak, 1e-6)), 2)
    return rms_db, peak_db


def encode_audio_file(src_wav: Path, dest_path: Path, bitrate: str = "192k") -> Path:
    """Convert WAV to target format (.wav, .mp3, .ogg, .aac, .m4a)."""
    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    ext = dest.suffix.lower()
    if ext == ".wav":
        shutil.copy2(src_wav, dest)
        return dest
    codec_map = {
        ".mp3": ["-c:a", "libmp3lame", "-b:a", bitrate],
        ".ogg": ["-c:a", "libvorbis", "-b:a", bitrate],
        ".aac": ["-c:a", "aac", "-b:a", bitrate],
        ".m4a": ["-c:a", "aac", "-b:a", bitrate],
    }
    if ext not in codec_map:
        raise ValueError(f"Unsupported audio extension: {ext}")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / dest.name
        cmd = [ffmpeg_bin(), "-v", "error", "-y", "-i", str(src_wav), *codec_map[ext], str(tmp)]
        subprocess.run(cmd, check=True)
        shutil.move(str(tmp), str(dest))
    return dest
