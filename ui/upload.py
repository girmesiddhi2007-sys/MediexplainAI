import os
from datetime import datetime

import streamlit as st

from config.settings import ALLOWED_FILE_TYPES, MAX_FILE_SIZE_MB, SUPPORTED_LANGUAGES, SAMPLE_REPORT_PATH
from database import db
from modules.pipeline import run_pipeline
from ui.components import safety_banner, page_header

STAGE_LABELS = {
    "ocr": "🔎 OCR",
    "extracting": "🧩 Extracting",
    "comparing": "📊 Comparing with reference range",
    "explaining": "💬 Generating explanation",
    "translating": "🌐 Translating",
    "voice": "🔊 Preparing voice",
}


def _run_and_show_progress(file_bytes: bytes, filename: str, language: str):
    progress_box = st.status("Uploading file...", expanded=True)
    final_payload = None

    for event in run_pipeline(file_bytes, filename, language):
        stage = event["stage"]
        if stage == "error":
            progress_box.update(label="Something went wrong", state="error")
            progress_box.write(f"❌ {event['message']}")
            return None
        if stage == "done":
            progress_box.update(label="Analysis complete!", state="complete")
            final_payload = event
            break
        label = STAGE_LABELS.get(stage, stage)
        progress_box.update(label=label)
        progress_box.write(event["message"])

    return final_payload


def render():
    page_header("Upload Report", "PDF, JPG, JPEG or PNG - your file is analyzed only in this session.")
    safety_banner()

    language = st.selectbox(
        "Language for explanation",
        list(SUPPORTED_LANGUAGES.keys()),
        index=list(SUPPORTED_LANGUAGES.keys()).index(st.session_state.get("language", "English")),
    )
    st.session_state["language"] = language

    st.write("")
    uploaded_file = st.file_uploader(
        "Drag and drop your lab report here, or click to browse",
        type=ALLOWED_FILE_TYPES,
        help=f"Accepted formats: {', '.join(ALLOWED_FILE_TYPES).upper()}. Max size: {MAX_FILE_SIZE_MB} MB.",
    )

    file_bytes = None
    filename = None

    if uploaded_file is not None:
        size_mb = uploaded_file.size / (1024 * 1024)
        if size_mb > MAX_FILE_SIZE_MB:
            st.error(f"File is {size_mb:.1f} MB. Please upload a file under {MAX_FILE_SIZE_MB} MB.")
        else:
            file_bytes = uploaded_file.getvalue()
            filename = uploaded_file.name
            st.success(f"✅ {filename} ({size_mb:.2f} MB) ready for analysis.")
            ext = os.path.splitext(filename)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                st.image(file_bytes, caption="Preview", width=350)
            else:
                st.caption("📄 PDF selected - preview shown after analysis.")

    st.write("")
    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        analyze_clicked = st.button("🧪 Analyze", type="primary", disabled=file_bytes is None)
    with col2:
        sample_clicked = st.button("▶ Try Sample Report")
    with col3:
        if uploaded_file is not None and st.button("🗑 Remove file"):
            st.rerun()

    if sample_clicked:
        with open(SAMPLE_REPORT_PATH, "rb") as f:
            file_bytes = f.read()
        filename = "sample_report.txt"
        analyze_clicked = True
        st.info("Using the built-in sample report for this demo run.")

    if analyze_clicked and file_bytes:
        # sample_report.txt is plain text - route it straight past OCR for the demo
        if filename.endswith(".txt"):
            from modules import extraction, analysis as analysis_mod, ai_explanation, translation, text_to_speech
            from config.settings import SUPPORTED_LANGUAGES as LANGS

            progress_box = st.status("Reading sample report...", expanded=True)
            raw_text = file_bytes.decode("utf-8")
            progress_box.write("🧩 Extracting test rows...")
            extracted = extraction.extract_tests(raw_text)
            progress_box.write("📊 Comparing with reference range...")
            classified = analysis_mod.classify_all(extracted)

            lang_code = LANGS.get(language, "en")
            results = []
            for test in classified:
                progress_box.write(f"💬 Explaining {test.test_name}...")
                explanation = ai_explanation.explain(test)
                translated = translation.translate(explanation["text"], lang_code)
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
            progress_box.update(label="Analysis complete!", state="complete")
            payload = {"results": results, "raw_text": raw_text, "ocr_engine": "sample-data", "language": language}
        else:
            payload = _run_and_show_progress(file_bytes, filename, language)

        if payload:
            st.session_state["last_results"] = payload["results"]
            st.session_state["last_raw_text"] = payload["raw_text"]
            st.session_state["last_filename"] = filename
            st.session_state["analyzed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M")
            try:
                db.save_report(language, filename, payload["results"])
            except Exception:
                pass  # storage is optional; never block the demo on DB errors
            st.session_state["page"] = "Results Dashboard"
            st.rerun()
