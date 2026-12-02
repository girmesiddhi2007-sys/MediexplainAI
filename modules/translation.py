"""
Translation module.

Primary path: deep-translator's GoogleTranslator (needs internet).
Fallback path (default / offline demo / any failure): a small built-in
phrase-substitution dictionary covering the fixed vocabulary this app
generates (status words, common connective phrases). This does not attempt
full machine translation offline - it keeps the demo functional and clearly
labels itself as a fallback rather than pretending to be a full translation.
"""
from config.settings import FORCE_OFFLINE_DEMO

# Minimal offline phrase table for Hindi / Marathi covering words our own
# templates in ai_explanation.py actually produce, so the offline fallback
# still reads naturally for the fixed sentence patterns we generate.
_OFFLINE_PHRASES = {
    "hi": {
        "Low": "कम (Low)",
        "Normal": "सामान्य (Normal)",
        "High": "अधिक (High)",
        "Unable to determine": "निर्धारित नहीं किया जा सका",
        "This is not a diagnosis - please consult a qualified healthcare "
        "professional to understand what this means for you.": (
            "यह एक निदान (diagnosis) नहीं है - कृपया इसका अर्थ समझने के लिए "
            "किसी योग्य स्वास्थ्य विशेषज्ञ से सलाह लें।"
        ),
    },
    "mr": {
        "Low": "कमी (Low)",
        "Normal": "सामान्य (Normal)",
        "High": "जास्त (High)",
        "Unable to determine": "निश्चित करता आले नाही",
        "This is not a diagnosis - please consult a qualified healthcare "
        "professional to understand what this means for you.": (
            "हे निदान (diagnosis) नाही - कृपया याचा अर्थ समजून घेण्यासाठी "
            "योग्य आरोग्य तज्ञांचा सल्ला घ्या."
        ),
    },
}


def _offline_translate(text: str, target_lang_code: str) -> str:
    table = _OFFLINE_PHRASES.get(target_lang_code)
    if not table:
        return text
    translated = text
    for en_phrase, local_phrase in table.items():
        translated = translated.replace(en_phrase, local_phrase)
    return translated


def _online_translate(text: str, target_lang_code: str) -> str:
    from deep_translator import GoogleTranslator
    return GoogleTranslator(source="en", target=target_lang_code).translate(text)


def translate(text: str, target_lang_code: str) -> dict:
    """
    Returns {"text": str, "source": "online" | "offline-fallback" | "original"}
    """
    if target_lang_code == "en":
        return {"text": text, "source": "original"}

    if not FORCE_OFFLINE_DEMO:
        try:
            translated = _online_translate(text, target_lang_code)
            if translated and translated.strip():
                return {"text": translated, "source": "online"}
        except Exception:
            pass

    return {"text": _offline_translate(text, target_lang_code), "source": "offline-fallback"}
