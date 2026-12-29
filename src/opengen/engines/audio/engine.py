"""
Unified Audio & Voiceover Generation Engine for OpenGen.
Provides zero-shot conversational speech synthesis, VoiceStudio integration,
dynamic punctuation timing, and broadcast EBU R128 (-14 LUFS) mastering.
"""
import os
import shutil
import subprocess
import logging
from pathlib import Path
from typing import Optional, Dict, Any

from opengen.config import settings
from opengen.engines.audio.timing import AudioTimingDirector

logger = logging.getLogger(__name__)

VOICESTUDIO_API = os.getenv("VOICESTUDIO_API_URL", "http://127.0.0.1:3900")


class AudioEngine:
    """Master generation engine for voiceover, narration, and audio mastering."""

    last_is_fallback: bool = False
    last_fallback_reason: Optional[str] = None

    @classmethod
    def generate_speech(
        cls,
        text: str,
        voice: str = "narrator",
        output_path: Optional[str] = None,
        apply_dsp_mastering: bool = True,
        style: str = "conversational",
        audio_prompt_path: Optional[str] = None,
    ) -> str:
        """
        Synthesizes speech using VoiceStudio local daemon, edge-tts, or procedural fallback,
        applying dynamic punctuation-based timing and broadcast EBU R128 DSP mastering.
        """
        if not text or not text.strip():
            raise ValueError("Speech synthesis text cannot be empty.")

        if output_path:
            out_file = Path(output_path).resolve()
            out_file.parent.mkdir(parents=True, exist_ok=True)
        else:
            _, run_dir = settings.allocate_run_dir("audio")
            out_file = run_dir / "voiceover.mp3"

        # Apply conversational prosody and punctuation timing
        script = AudioTimingDirector.format_conversational_script(text, style=style)
        raw_out = str(out_file.with_name(f"{out_file.stem}_raw.mp3"))

        generated = False
        cls.last_is_fallback = False
        cls.last_fallback_reason = None

        # Attempt 0: Chatterbox expressive human TTS -> F5-TTS zero-shot voice cloning
        clone_skipped = False
        try:
            from opengen.engines.audio.chatterbox_adapter import ChatterboxAdapter
            if ChatterboxAdapter.is_available():
                raw_wav = str(out_file.with_name(f"{out_file.stem}_cb.wav"))
                ChatterboxAdapter.synthesize(script, raw_wav, audio_prompt_path=audio_prompt_path)
                raw_out = raw_wav
                generated = True
                logger.info("Speech generated via Chatterbox expressive TTS.")
        except Exception as cb_err:
            logger.debug(f"Chatterbox skipped: {cb_err}")

        # Attempt 0.25: F5-TTS zero-shot voice cloning when reference audio exists
        if not generated and audio_prompt_path:
            if os.path.exists(audio_prompt_path):
                try:
                    from opengen.engines.audio.f5_tts_adapter import F5TTSAdapter
                    if F5TTSAdapter.is_available():
                        raw_wav = str(out_file.with_name(f"{out_file.stem}_f5.wav"))
                        f5_res = F5TTSAdapter.synthesize(script, raw_wav, ref_audio_path=audio_prompt_path)
                        if not f5_res.get("is_fallback") and os.path.exists(f5_res.get("file_path", "")):
                            raw_out = f5_res["file_path"]
                            generated = True
                            logger.info("Speech voice-cloned via F5-TTS adapter.")
                        else:
                            clone_skipped = True
                    else:
                        clone_skipped = True
                except Exception as f5_err:
                    clone_skipped = True
                    logger.debug(f"F5-TTS cloning skipped: {f5_err}")
            else:
                clone_skipped = True

        # Attempt 0.5: Kokoro ONNX fast local CPU TTS
        if not generated:
            try:
                from opengen.engines.audio.kokoro_adapter import KokoroOnnxAdapter
                if KokoroOnnxAdapter.is_available():
                    raw_wav = str(out_file.with_name(f"{out_file.stem}_kk.wav"))
                    KokoroOnnxAdapter.synthesize(script, raw_wav, voice=voice)
                    raw_out = raw_wav
                    generated = True
                    logger.info("Speech generated via Kokoro ONNX local TTS.")
            except Exception as kk_err:
                logger.debug(f"Kokoro ONNX skipped: {kk_err}")

        # Attempt 1: VoiceStudio REST API daemon
        if not generated:
            try:
                import httpx
                with httpx.Client(timeout=10.0) as client:
                    res = client.post(
                        f"{VOICESTUDIO_API}/v1/audio/speech",
                        json={"model": "kokoro", "input": script, "voice": voice}
                    )
                    if res.status_code == 200:
                        with open(raw_out, "wb") as f:
                            f.write(res.content)
                        generated = True
                        logger.info("Speech generated via VoiceStudio local daemon.")
            except Exception:
                pass

        # Attempt 2: edge-tts fallback (blocked under privacy_mode="offline_only")
        from opengen.config import is_offline_only, is_strict_no_placeholder
        from opengen.domain.errors import MissingBackendError

        if not generated and not is_offline_only():
            try:
                import edge_tts
                import asyncio
                edge_voice = "en-US-AriaNeural" if "female" in voice.lower() else "en-US-GuyNeural"
                async def _run():
                    comm = edge_tts.Communicate(script, edge_voice)
                    await comm.save(raw_out)
                asyncio.run(_run())
                if os.path.exists(raw_out) and os.path.getsize(raw_out) > 0:
                    generated = True
                    if clone_skipped:
                        cls.last_is_fallback = True
                        cls.last_fallback_reason = "chatterbox_unavailable_voice_cloning_skipped"
                    logger.info(f"Speech generated via edge-tts ({edge_voice}).")
            except Exception:
                pass

        # Attempt 3: Procedural FFmpeg tone for local test environments (blocked in strict mode)
        if not generated:
            if is_strict_no_placeholder():
                raise MissingBackendError(
                    "No local TTS backend (Kokoro/Chatterbox/VoiceStudio) is available. Run `opengen init` to install Kokoro."
                )
            cls.last_is_fallback = True
            cls.last_fallback_reason = "tts_providers_unavailable_using_ffmpeg_sine"
            ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
            words_count = max(1, len(text.split()))
            estimated_duration = max(2.0, words_count * 0.4)
            cmd = [
                ffmpeg_bin, "-nostdin", "-y",
                "-f", "lavfi",
                "-i", f"sine=frequency=220:duration={estimated_duration}",
                "-af", "afade=t=out:st=1.5:d=0.5",
                "-q:a", "2",
                raw_out
            ]
            try:
                subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                generated = True
            except Exception as ff_err:
                raise RuntimeError(f"Audio synthesis failed cleanly (no TTS backend and ffmpeg fallback errored: {ff_err})")

        if clone_skipped and not cls.last_is_fallback:
            cls.last_is_fallback = True
            cls.last_fallback_reason = "chatterbox_unavailable_voice_cloning_skipped"

        # DSP Mastering Chain: High-Pass 80Hz + EBU R128 (-14 LUFS, -1.5 dBTP)
        if apply_dsp_mastering and os.path.exists(raw_out) and os.path.getsize(raw_out) > 0:
            cls.master_voice_track(raw_out, str(out_file))
            try:
                if os.path.exists(raw_out) and raw_out != str(out_file):
                    os.remove(raw_out)
            except OSError:
                pass
        else:
            if raw_out != str(out_file):
                shutil.copy2(raw_out, str(out_file))

        return str(out_file)

    @classmethod
    def master_voice_track(cls, input_audio_path: str, output_audio_path: str) -> str:
        """
        Applies modern DSP voice chain:
        1. High-pass filter at 80 Hz (strips mic proximity boom and sub-bass rumble).
        2. EBU R128 Loudness Normalization to -14 LUFS with -1.5 dBTP ceiling.
        """
        ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
        cmd = [
            ffmpeg_bin, "-nostdin", "-y",
            "-i", input_audio_path,
            "-af", "highpass=f=80,loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:a", "libmp3lame" if output_audio_path.endswith(".mp3") else "aac",
            "-b:a", "192k",
            output_audio_path
        ]
        try:
            subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return output_audio_path
        except Exception:
            shutil.copy2(input_audio_path, output_audio_path)
            return output_audio_path


audio_engine = AudioEngine()
