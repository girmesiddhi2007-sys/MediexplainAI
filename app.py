"""
MediExplain AI - FastAPI web application (Vercel & local ASGI entrypoint).

Vercel automatically detects the top-level `app` FastAPI instance in app.py.
Run locally with:
    uvicorn app:app --reload
"""
from datetime import datetime
import os
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

from config.settings import (
    ALLOWED_FILE_TYPES,
    ANTHROPIC_API_KEY,
    APP_NAME,
    APP_TAGLINE,
    FORCE_OFFLINE_DEMO,
    IS_VERCEL,
    MAX_FILE_SIZE_MB,
    SAFETY_DISCLAIMER,
    SAMPLE_REPORT_PATH,
    SUPPORTED_LANGUAGES,
)
from database import db
from modules import ai_explanation, analysis, extraction, ocr, text_to_speech, translation

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INDEX_HTML_PATH = os.path.join(BASE_DIR, "templates", "index.html")

app = FastAPI(title=APP_NAME, description=APP_TAGLINE)


def _ensure_db() -> None:
    try:
        db.init_db()
    except Exception:
        pass


def _normalize_language(language: Optional[str]) -> str:
    if language and language in SUPPORTED_LANGUAGES:
        return language
    return "English"


def _process_extracted_text(
    raw_text: str,
    filename: str,
    language_name: str,
    ocr_engine: str,
) -> Dict[str, Any]:
    """Run extraction -> classification -> explanation -> translation -> optional DB save."""
    language = _normalize_language(language_name)
    lang_code = SUPPORTED_LANGUAGES.get(language, "en")

    extracted = extraction.extract_tests(raw_text)
    if not extracted:
        return {
            "ok": False,
            "error": (
                "No test rows could be identified in this report. Try a clearer "
                "scan/photo, paste the report text directly, or use the sample report."
            ),
            "raw_text": raw_text,
            "ocr_engine": ocr_engine,
        }

    classified = analysis.classify_all(extracted)
    results: List[Dict[str, Any]] = []

    for test in classified:
        explanation = ai_explanation.explain(test)
        translated = translation.translate(explanation["text"], lang_code)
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
            }
        )

    analyzed_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    report_id = None
    _ensure_db()
    try:
        report_id = db.save_report(language, filename, results)
    except Exception:
        report_id = None

    return {
        "ok": True,
        "report_id": report_id,
        "filename": filename,
        "language": language,
        "analyzed_at": analyzed_at,
        "ocr_engine": ocr_engine,
        "raw_text": raw_text,
        "results": results,
    }


class SampleRequest(BaseModel):
    language: str = "English"


class AnalyzeTextRequest(BaseModel):
    text: str
    filename: str = "pasted_report.txt"
    language: str = "English"
    ocr_engine: str = "direct-text"


class TranslateRequest(BaseModel):
    results: List[Dict[str, Any]]
    language: str = "English"


class TTSRequest(BaseModel):
    text: str
    language: str = "English"


@app.get("/", response_class=HTMLResponse)
def serve_home():
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": APP_NAME,
        "tagline": APP_TAGLINE,
        "vercel": IS_VERCEL,
        "llm_enabled": bool(ANTHROPIC_API_KEY and not FORCE_OFFLINE_DEMO),
        "offline_demo": FORCE_OFFLINE_DEMO,
        "supported_languages": list(SUPPORTED_LANGUAGES.keys()),
        "allowed_file_types": ALLOWED_FILE_TYPES,
        "max_file_size_mb": MAX_FILE_SIZE_MB,
        "safety_disclaimer": SAFETY_DISCLAIMER,
    }


@app.post("/api/sample")
def analyze_sample(payload: SampleRequest):
    if not os.path.exists(SAMPLE_REPORT_PATH):
        return JSONResponse(status_code=404, content={"ok": False, "error": "Sample report file not found."})
    with open(SAMPLE_REPORT_PATH, "r", encoding="utf-8") as f:
        raw_text = f.read()
    return _process_extracted_text(raw_text, "sample_report.txt", payload.language, "sample-data")


@app.post("/api/analyze-text")
def analyze_text(payload: AnalyzeTextRequest):
    text = (payload.text or "").strip()
    if not text:
        return JSONResponse(
            status_code=400,
            content={"ok": False, "error": "Please enter or extract some report text first."},
        )
    return _process_extracted_text(
        text,
        payload.filename or "pasted_report.txt",
        payload.language,
        payload.ocr_engine or "direct-text",
    )


@app.post("/api/analyze")
async def analyze_upload(
    file: UploadFile = File(...),
    language: str = Form("English"),
):
    filename = file.filename or "report"
    ext = os.path.splitext(filename)[1].lower().lstrip(".")
    allowed = set(ALLOWED_FILE_TYPES) | {"txt"}
    if ext not in allowed:
        return JSONResponse(
            status_code=400,
            content={
                "ok": False,
                "error": f"Unsupported file type '.{ext}'. Allowed types: {', '.join(ALLOWED_FILE_TYPES).upper()}.",
            },
        )

    file_bytes = await file.read()
    if not file_bytes:
        return JSONResponse(status_code=400, content={"ok": False, "error": "Uploaded file is empty."})

    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return JSONResponse(
            status_code=413,
            content={
                "ok": False,
                "error": f"File is {size_mb:.1f} MB. Please upload a file under {MAX_FILE_SIZE_MB} MB.",
            },
        )

    if ext == "txt":
        raw_text = file_bytes.decode("utf-8", errors="replace")
        return _process_extracted_text(raw_text, filename, language, "plain-text")

    ocr_result = ocr.extract_text(file_bytes, filename)
    if not ocr_result.success:
        return {
            "ok": False,
            "error": ocr_result.error,
            "needs_client_ocr": ocr_result.needs_client_ocr,
        }

    return _process_extracted_text(ocr_result.text, filename, language, ocr_result.engine_used)


@app.post("/api/translate")
def retranslate_results(payload: TranslateRequest):
    language = _normalize_language(payload.language)
    lang_code = SUPPORTED_LANGUAGES.get(language, "en")
    updated: List[Dict[str, Any]] = []
    for row in payload.results:
        item = dict(row)
        en_text = item.get("explanation_en") or item.get("explanation_local") or ""
        translated = translation.translate(en_text, lang_code)
        item["explanation_local"] = translated["text"]
        item["translation_source"] = translated["source"]
        updated.append(item)
    return {"ok": True, "language": language, "results": updated}


@app.post("/api/tts")
def text_to_speech_endpoint(payload: TTSRequest):
    language = _normalize_language(payload.language)
    lang_code = SUPPORTED_LANGUAGES.get(language, "en")
    ok, audio_bytes, error = text_to_speech.synthesize_bytes(payload.text, lang_code)
    if not ok or audio_bytes is None:
        return JSONResponse(status_code=422, content={"ok": False, "error": error})
    return Response(content=audio_bytes, media_type="audio/mpeg")


@app.get("/api/history")
def list_history():
    _ensure_db()
    try:
        rows = db.list_reports()
        return {"ok": True, "reports": [dict(r) for r in rows]}
    except Exception:
        return {"ok": True, "reports": []}


@app.get("/api/history/{report_id}")
def get_history_item(report_id: int):
    _ensure_db()
    try:
        item = db.get_report(report_id)
    except Exception:
        item = None
    if not item:
        return JSONResponse(status_code=404, content={"ok": False, "error": "Report not found."})
    return {"ok": True, "report": item}


@app.delete("/api/history/{report_id}")
def delete_history_item(report_id: int):
    _ensure_db()
    try:
        deleted = db.delete_report(report_id)
    except Exception:
        deleted = False
    return {"ok": True, "deleted": deleted}


@app.delete("/api/history")
def delete_all_history():
    _ensure_db()
    try:
        db.delete_all_reports()
    except Exception:
        pass
    return {"ok": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=int(os.getenv("PORT", "8000")), reload=False)
