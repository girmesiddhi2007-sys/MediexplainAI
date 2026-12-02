"""
Orchestrates the end-to-end flow:
OCR -> extraction -> classification -> AI explanation -> translation -> TTS

Exposed as a generator so the UI can show live progress states
(Uploading -> OCR -> Extracting -> Comparing -> Explaining -> Translating -> Voice).
"""
from config.settings import SUPPORTED_LANGUAGES
from modules import ocr, extraction, analysis, ai_explanation, translation, text_to_speech


def run_pipeline(file_bytes: bytes, filename: str, language_name: str):
    """
    Generator yielding progress dicts: {"stage": str, "message": str}
    and finally {"stage": "done", "results": [...], "raw_text": str} or
    {"stage": "error", "message": str}.
    """
    lang_code = SUPPORTED_LANGUAGES.get(language_name, "en")

    yield {"stage": "ocr", "message": "Reading the document (OCR)..."}
    ocr_result = ocr.extract_text(file_bytes, filename)
    if not ocr_result.success:
        yield {"stage": "error", "message": ocr_result.error}
        return

    yield {"stage": "extracting", "message": "Extracting test names, values and reference ranges..."}
    extracted = extraction.extract_tests(ocr_result.text)
    if not extracted:
        yield {
            "stage": "error",
            "message": (
                "No test rows could be identified in this report. Try a clearer "
                "scan/photo, or use the sample report to see a working example."
            ),
        }
        return

    yield {"stage": "comparing", "message": "Comparing each result with its reference range..."}
    classified = analysis.classify_all(extracted)

    results = []
    total = len(classified)
    for i, test in enumerate(classified, start=1):
        yield {
            "stage": "explaining",
            "message": f"Generating a simple explanation ({i}/{total}): {test.test_name}...",
        }
        explanation = ai_explanation.explain(test)

        yield {"stage": "translating", "message": f"Translating explanation for {test.test_name}..."}
        translated = translation.translate(explanation["text"], lang_code)

        yield {"stage": "voice", "message": f"Preparing audio for {test.test_name}..."}
        tts_result = text_to_speech.synthesize(translated["text"], lang_code)

        results.append(
            {
                "test_name": test.test_name,
                "value": test.value,
                "unit": test.unit,
                "reference_text": test.reference_text,
                "reference_low": test.reference_low,
                "reference_high": test.reference_high,
                "status": test.status,
                "explanation_en": explanation["text"],
                "explanation_source": explanation["source"],
                "explanation_local": translated["text"],
                "translation_source": translated["source"],
                "audio_path": tts_result.audio_path if tts_result.success else None,
                "audio_error": tts_result.error if not tts_result.success else None,
            }
        )

    yield {
        "stage": "done",
        "results": results,
        "raw_text": ocr_result.text,
        "ocr_engine": ocr_result.engine_used,
        "language": language_name,
    }
