"""Speech-to-text with faster-whisper (CPU, int8). Optional extra: pip install .[voice]. Requires ffmpeg
for non-WAV input. The model is loaded per call and freed afterwards (8 GB RAM friendly)."""
from __future__ import annotations

import gc
import os
import tempfile

from app.config import get_settings


class VoiceUnavailable(Exception):
    pass


def transcribe(audio_bytes: bytes, suffix: str = ".wav") -> str:
    """Return the transcript ('' for silence). Raises VoiceUnavailable with a friendly message on failure."""
    if not audio_bytes or len(audio_bytes) < 1000:
        return ""
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise VoiceUnavailable("Voice input is not installed. Run: pip install '.[voice]'") from e
    path = None
    model = None
    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
            f.write(audio_bytes)
            path = f.name
        model = WhisperModel(get_settings().whisper_model, device="cpu", compute_type="int8")
        segments, _ = model.transcribe(path, language="en", vad_filter=True, beam_size=1)
        return " ".join(s.text.strip() for s in segments).strip()
    except VoiceUnavailable:
        raise
    except Exception as e:  # noqa: BLE001
        raise VoiceUnavailable("I couldn't read that audio. Please try again or type your question.") from e
    finally:
        if path and os.path.exists(path):
            os.remove(path)
        del model
        gc.collect()
