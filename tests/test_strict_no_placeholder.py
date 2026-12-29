"""Task 8: strict_no_placeholder, offline_only, and zero cdn.tailwindcss.com leaks."""
from pathlib import Path
from unittest.mock import patch

import pytest

from opengen.domain.errors import MissingBackendError
from opengen.domain.image import ImageRequest
from opengen.engines.audio.engine import AudioEngine
from opengen.engines.audio.music_gen import GenerativeMusicAdapter
from opengen.engines.audio.transcriber import LocalAudioTranscriber
from opengen.engines.image.engine import ImageEngine
from opengen.engines.motion.video_gen import GenerativeVideoAdapter
from opengen.engines.ui.engine import UIEngine


def test_strict_no_placeholder_raises_missing_backend(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENGEN_STRICT_NO_PLACEHOLDER", "1")
    monkeypatch.setenv("OPENGEN_PRIVACY_MODE", "offline_only")
    monkeypatch.setenv("OPENGEN_ALLOW_PUBLIC_AI", "0")

    # ImageEngine: missing comfy/diffusers must raise MissingBackendError, not Pillow/SVG card
    img_engine = ImageEngine()
    with patch.object(img_engine.local_comfy, "is_available", return_value=False), \
         patch.object(img_engine.local_diffusers, "is_available", return_value=False):
        with pytest.raises(MissingBackendError, match="opengen init"):
            img_engine.generate_image(
                ImageRequest(prompt="sunset over ocean", output_format="png", bypass_cache=True),
                output_dir=tmp_path,
            )

    # AudioEngine: missing local TTS in offline+strict mode must raise, not 220 Hz sine wave
    with patch("opengen.engines.audio.chatterbox_adapter.ChatterboxAdapter.is_available", return_value=False), \
         patch("opengen.engines.audio.kokoro_adapter.KokoroOnnxAdapter.is_available", return_value=False), \
         patch("httpx.Client.post", side_effect=OSError("offline")):
        with pytest.raises(MissingBackendError, match="opengen init"):
            AudioEngine.generate_speech("Hello strict mode", output_path=str(tmp_path / "vo.mp3"))

    # GenerativeMusicAdapter: missing MusicGen must raise, not NumPy chord loop
    with patch.object(GenerativeMusicAdapter, "has_musicgen", return_value=False):
        with pytest.raises(MissingBackendError, match="opengen init"):
            GenerativeMusicAdapter.generate_music("chill synth", output_path=str(tmp_path / "m.mp3"))

    # LocalAudioTranscriber: missing faster-whisper must raise, not empty transcript
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF")
    with patch.object(LocalAudioTranscriber, "is_available", return_value=False):
        with pytest.raises(MissingBackendError, match="opengen init"):
            LocalAudioTranscriber.transcribe(str(wav))

    # GenerativeVideoAdapter: missing T2V backend must raise, not kinetic fallback
    monkeypatch.delenv("OPENGEN_VIDEO_API_URL", raising=False)
    monkeypatch.delenv("OPENGEN_COMFY_VIDEO_WORKFLOW", raising=False)
    with pytest.raises(MissingBackendError, match="opengen init"):
        GenerativeVideoAdapter.generate_video("ocean waves", output_mp4_path=str(tmp_path / "v.mp4"))


def test_offline_only_ui_engine_emits_zero_tailwind_cdn(monkeypatch):
    monkeypatch.setenv("OPENGEN_PRIVACY_MODE", "offline_only")

    dash = UIEngine.generate_bento_dashboard(cards=[{"title": "CPU", "value": "12%"}], title="Local Dash")
    healed = UIEngine._auto_heal_html("<div><button>Go</button></div>", "Healed", {"bg": "#090d16", "text": "#f8fafc"})
    arch = UIEngine._render_archetype_fallback(
        prompt="pricing page", title="Plans", design_world="obsidian_fintech", framework="html_tailwind"
    )
    for label, html_out in (("dashboard", dash), ("auto_heal", healed), ("archetype", arch)):
        assert "cdn.tailwindcss.com" not in html_out, f"CDN leak in UIEngine.{label}"
        assert "<style" in html_out, f"Missing inline CSS fallback in UIEngine.{label}"


def test_offline_only_blocks_public_ai(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENGEN_PRIVACY_MODE", "offline_only")
    monkeypatch.setenv("OPENGEN_ALLOW_PUBLIC_AI", "1")
    monkeypatch.setenv("OPENGEN_STRICT_NO_PLACEHOLDER", "0")

    from opengen.engines.image.providers.public_ai import PublicAIDiffusionAdapter
    with patch("httpx.Client.get") as mock_get:
        raw, mime, cost = PublicAIDiffusionAdapter().generate(ImageRequest(prompt="test offline"))
        mock_get.assert_not_called()
        assert len(raw) > 100 and cost == 0.0
