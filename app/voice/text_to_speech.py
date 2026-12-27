"""Text-to-speech with Kokoro. Receives ONLY the final, redacted answer text. Model is freed after use.
Requires espeak-ng (brew install espeak-ng / apt install espeak-ng)."""
from __future__ import annotations

import gc
import io
import re

from app.config import get_settings
from app.voice.speech_to_text import VoiceUnavailable

SAMPLE_RATE = 24000


def _speakable(text: str) -> str:
    text = re.sub(r"https?://\S+", "the link shown on screen", text)
    text = re.sub(r"[*_`#>]+", "", text)
    return re.sub(r"\s+", " ", text).strip()[:1200]


def synthesize(text: str) -> bytes:
    """Return WAV bytes for `text`."""
    text = _speakable(text)
    if not text:
        return b""
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except ImportError as e:
        raise VoiceUnavailable("Voice output is not installed. Run: pip install '.[voice]'") from e
    pipe = None
    try:
        pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
        chunks = [np.asarray(audio) for _, _, audio in pipe(text, voice=get_settings().kokoro_voice)]
        if not chunks:
            return b""
        buf = io.BytesIO()
        sf.write(buf, np.concatenate(chunks), SAMPLE_RATE, format="WAV")
        return buf.getvalue()
    except Exception as e:  # noqa: BLE001
        raise VoiceUnavailable("I couldn't generate speech for that answer.") from e
    finally:
        del pipe
        gc.collect()
