"""
Local Speech-to-Text & Timestamp Transcriber for Audio/Motion Studios.
Runs faster-whisper (int8 CTranslate2 on CPU or CUDA) before LLM planners so
spoken clips feed compact transcripts + timestamps without cloud Whisper fees.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from opengen.hardware.capabilities import CapabilityMatrix


class LocalAudioTranscriber:
    """Capability-gated local faster-whisper transcriber with graceful fallback."""

    _model_cache: Dict[str, Any] = {}

    @classmethod
    def is_available(cls) -> bool:
        return bool(CapabilityMatrix.snapshot().get("packages", {}).get("faster_whisper"))

    @classmethod
    def transcribe(
        cls,
        media_path: str,
        model_size: str = "base",
        language: Optional[str] = "en",
    ) -> Dict[str, Any]:
        src = Path(media_path).resolve()
        if not src.exists():
            raise FileNotFoundError(f"Media file not found for transcription: {src}")

        if not cls.is_available():
            from opengen.config import is_strict_no_placeholder
            from opengen.domain.errors import MissingBackendError

            if is_strict_no_placeholder():
                raise MissingBackendError(
                    "Local transcription backend `faster-whisper` is not installed. Run `opengen init` or `pip install opengen[media]`."
                )
            return {
                "full_text": "",
                "segments": [],
                "backend": "unavailable",
                "is_fallback": True,
                "fallback_reason": "faster_whisper_not_installed",
            }

        from faster_whisper import WhisperModel
        caps = CapabilityMatrix.snapshot()
        device = "cuda" if caps.get("packages", {}).get("torch_cuda") else "cpu"
        compute_type = "float16" if device == "cuda" else "int8"
        key = f"{model_size}:{device}:{compute_type}"
        model = cls._model_cache.get(key)
        if model is None:
            model = WhisperModel(model_size, device=device, compute_type=compute_type)
            cls._model_cache[key] = model

        seg_iter, info = model.transcribe(str(src), language=language, word_timestamps=True)
        segments: List[Dict[str, Any]] = []
        texts: List[str] = []
        native_words: List[Dict[str, Any]] = []
        for seg in seg_iter:
            txt = str(getattr(seg, "text", "")).strip()
            if txt:
                texts.append(txt)
            segments.append({
                "start": round(float(getattr(seg, "start", 0.0)), 2),
                "end": round(float(getattr(seg, "end", 0.0)), 2),
                "text": txt,
            })
            for w in getattr(seg, "words", None) or []:
                wtxt = str(getattr(w, "word", "")).strip()
                if wtxt:
                    native_words.append({
                        "word": wtxt,
                        "start": round(float(getattr(w, "start", 0.0)), 3),
                        "end": round(float(getattr(w, "end", 0.0)), 3),
                    })
        lang = getattr(info, "language", language) or "en"
        words = cls._align_words_whisperx(str(src), segments, lang, device, caps)
        if not words:
            words = native_words or cls.align_words_syllable(segments)
        return {
            "full_text": " ".join(texts).strip(),
            "segments": segments,
            "words": words,
            "language": lang,
            "backend": f"faster_whisper_{compute_type}",
            "is_fallback": False,
            "fallback_reason": None,
        }

    @classmethod
    def _align_words_whisperx(
        cls,
        audio_path: str,
        segments: List[Dict[str, Any]],
        language_code: str,
        device: str,
        caps: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        """Refines word boundaries using WhisperX forced phoneme alignment when installed."""
        if not segments or not caps.get("packages", {}).get("whisperx"):
            return []
        try:
            import whisperx
            align_model, metadata = whisperx.load_align_model(language_code=language_code, device=device)
            audio = whisperx.load_audio(audio_path)
            aligned = whisperx.align(segments, align_model, metadata, audio, device, return_char_alignments=False)
            out: List[Dict[str, Any]] = []
            for seg in aligned.get("segments", []):
                for w in seg.get("words", []):
                    wtxt = str(w.get("word", "")).strip()
                    if wtxt and "start" in w and "end" in w:
                        out.append({
                            "word": wtxt,
                            "start": round(float(w["start"]), 3),
                            "end": round(float(w["end"]), 3),
                        })
            return out
        except Exception:
            return []

    @staticmethod
    def _syllable_weight(word: str) -> int:
        import re
        vowels = re.findall(r"[aeiouyAEIOUY]+", word)
        return max(1, len(vowels))

    @classmethod
    def align_words_syllable(cls, segments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Forces natural syllable-weighted word timestamps across segment intervals."""
        aligned: List[Dict[str, Any]] = []
        for seg in segments:
            text = str(seg.get("text", "")).strip()
            if not text:
                continue
            words = text.split()
            start = float(seg.get("start", 0.0))
            end = max(start + 0.08 * len(words), float(seg.get("end", start + 0.4)))
            span = max(0.05, end - start)
            weights = [cls._syllable_weight(w) for w in words]
            total_w = max(1, sum(weights))
            cursor = start
            for w, weight in zip(words, weights):
                dur = span * (weight / total_w)
                aligned.append({
                    "word": w,
                    "start": round(cursor, 3),
                    "end": round(cursor + dur, 3),
                    "syllables": weight,
                })
                cursor += dur
        return aligned
