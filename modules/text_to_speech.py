"""
Text-to-speech module.

Primary path: gTTS (Google Text-to-Speech, needs internet).
Fallback: if gTTS fails (no internet, blocked, etc.), we return a clear
failure result instead of a broken audio file. The UI shows a friendly
"audio unavailable" message and still displays the full text, so the
Listen feature degrades gracefully rather than breaking the demo.
"""
import io
import os
import uuid
from dataclasses import dataclass
from typing import Optional, Tuple

from config.settings import OUTPUT_DIR, FORCE_OFFLINE_DEMO

LANG_TTS_CODES = {"en": "en", "hi": "hi", "mr": "mr"}


@dataclass
class TTSResult:
    success: bool
    audio_path: Optional[str] = None
    error: Optional[str] = None


def synthesize_bytes(text: str, lang_code: str) -> Tuple[bool, Optional[bytes], Optional[str]]:
    """Synthesize spoken MP3 audio into memory (serverless-safe, no disk needed)."""
    if FORCE_OFFLINE_DEMO:
        return False, None, "Offline demo mode: audio generation is disabled."

    if not text or not text.strip():
        return False, None, "No text to speak."

    tts_lang = LANG_TTS_CODES.get(lang_code, "en")

    try:
        from gtts import gTTS

        buf = io.BytesIO()
        gTTS(text=text, lang=tts_lang).write_to_fp(buf)
        return True, buf.getvalue(), None
    except Exception as e:
        return False, None, f"Voice generation is unavailable right now ({e})."


def synthesize(text: str, lang_code: str) -> TTSResult:
    ok, audio_bytes, error = synthesize_bytes(text, lang_code)
    if not ok or audio_bytes is None:
        return TTSResult(success=False, error=error)

    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = f"audio_{uuid.uuid4().hex}.mp3"
        filepath = os.path.join(OUTPUT_DIR, filename)
        with open(filepath, "wb") as f:
            f.write(audio_bytes)
        return TTSResult(success=True, audio_path=filepath)
    except Exception as e:
        return TTSResult(success=False, error=f"Voice generation is unavailable right now ({e}).")
