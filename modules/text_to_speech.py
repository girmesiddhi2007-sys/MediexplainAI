"""
Text-to-speech module.

Primary path: gTTS (Google Text-to-Speech, needs internet).
Fallback: if gTTS fails (no internet, blocked, etc.), we return a clear
failure result instead of a broken audio file. The UI shows a friendly
"audio unavailable" message and still displays the full text, so the
Listen feature degrades gracefully rather than breaking the demo.
"""
import os
import uuid
from dataclasses import dataclass
from typing import Optional

from config.settings import OUTPUT_DIR, FORCE_OFFLINE_DEMO

LANG_TTS_CODES = {"en": "en", "hi": "hi", "mr": "mr"}


@dataclass
class TTSResult:
    success: bool
    audio_path: Optional[str] = None
    error: Optional[str] = None


def synthesize(text: str, lang_code: str) -> TTSResult:
    if FORCE_OFFLINE_DEMO:
        return TTSResult(success=False, error="Offline demo mode: audio generation is disabled.")

    if not text or not text.strip():
        return TTSResult(success=False, error="No text to speak.")

    tts_lang = LANG_TTS_CODES.get(lang_code, "en")

    try:
        from gtts import gTTS
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        filename = f"audio_{uuid.uuid4().hex}.mp3"
        filepath = os.path.join(OUTPUT_DIR, filename)
        gTTS(text=text, lang=tts_lang).save(filepath)
        return TTSResult(success=True, audio_path=filepath)
    except Exception as e:
        return TTSResult(success=False, error=f"Voice generation is unavailable right now ({e}).")
