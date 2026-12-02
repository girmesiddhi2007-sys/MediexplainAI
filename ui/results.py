import io
from datetime import datetime

import pandas as pd
import streamlit as st

from config.settings import SUPPORTED_LANGUAGES
from modules import translation, text_to_speech
from ui.components import safety_banner, status_badge, source_badge, page_header


def _build_download_text(results, language, analyzed_at, filename):
    lines = [
        "MediExplain AI - Simplified Report Summary",
        f"Source file: {filename}",
        f"Analyzed: {analyzed_at}",
        f"Language: {language}",
        "",
        "For educational / report-understanding purposes only. This does not provide",
        "diagnosis or treatment. Consult a qualified healthcare professional.",
        "=" * 60,
        "",
    ]
    for r in results:
        lines.append(f"{r['test_name']}")
        value_str = f"{r['value']:g} {r['unit']}".strip() if r["value"] is not None else "N/A"
        lines.append(f"  Result: {value_str}   Reference: {r['reference_text']}   Status: {r['status']}")
        lines.append(f"  Explanation: {r['explanation_local']}")
        lines.append("")
    return "\n".join(lines)


def render():
    page_header("Results Dashboard")

    results = st.session_state.get("last_results")
    if not results:
        st.info("No analyzed report yet. Go to **Upload Report** to get started.")
        if st.button("📤 Go to Upload Report"):
            st.session_state["page"] = "Upload Report"
            st.rerun()
        return

    language = st.session_state.get("last_language_used", st.session_state.get("language", "English"))
    filename = st.session_state.get("last_filename", "uploaded report")
    analyzed_at = st.session_state.get("analyzed_at", datetime.now().strftime("%Y-%m-%d %H:%M"))

    st.success(f"✅ Report analyzed successfully — **{filename}**")
    meta_cols = st.columns(3)
    meta_cols[0].metric("Language", language)
    meta_cols[1].metric("Analyzed", analyzed_at)
    meta_cols[2].metric("Tests found", len(results))

    safety_banner()

    # --- Test table ---
    st.markdown("### Test Results")
    table_rows = []
    for r in results:
        value_str = f"{r['value']:g}" if r["value"] is not None else "N/A"
        table_rows.append(
            {
                "Test Name": r["test_name"],
                "Result": value_str,
                "Unit": r["unit"] or "-",
                "Reference Range": r["reference_text"],
                "Status": r["status"],
            }
        )
    df = pd.DataFrame(table_rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.write("")
    st.markdown("### Explanations")

    # Re-translate on the fly if the user switches language after analysis
    lang_options = list(SUPPORTED_LANGUAGES.keys())
    selected_lang = st.selectbox(
        "Switch explanation language",
        lang_options,
        index=lang_options.index(language) if language in lang_options else 0,
        key="results_lang_switch",
    )

    if selected_lang != language:
        lang_code = SUPPORTED_LANGUAGES[selected_lang]
        with st.spinner("Re-translating explanations..."):
            for r in results:
                translated = translation.translate(r["explanation_en"], lang_code)
                r["explanation_local"] = translated["text"]
                r["translation_source"] = translated["source"]
                r["audio_path"] = None  # force regeneration on next Listen click
        st.session_state["last_language_used"] = selected_lang
        language = selected_lang

    for i, r in enumerate(results):
        color, _, badge_label = None, None, None
        with st.container(border=True):
            top = st.columns([3, 1])
            with top[0]:
                st.markdown(f"**{r['test_name']}**")
            with top[1]:
                st.markdown(status_badge(r["status"]), unsafe_allow_html=True)

            if r["status"] == "Unable to determine":
                st.caption(
                    "⚠️ Uncertain: the value or reference range for this test could not be "
                    "reliably read, so no Low/Normal/High classification is shown."
                )

            st.write(r["explanation_local"])
            st.markdown(source_badge(r["explanation_source"]), unsafe_allow_html=True)

            listen_col, _ = st.columns([1, 4])
            with listen_col:
                if st.button("🔊 Listen", key=f"listen_{i}"):
                    lang_code = SUPPORTED_LANGUAGES[language]
                    with st.spinner("Preparing audio..."):
                        tts_result = text_to_speech.synthesize(r["explanation_local"], lang_code)
                    if tts_result.success:
                        r["audio_path"] = tts_result.audio_path
                    else:
                        st.warning(f"Audio unavailable: {tts_result.error}")

            if r.get("audio_path"):
                try:
                    with open(r["audio_path"], "rb") as f:
                        st.audio(f.read(), format="audio/mp3")
                except FileNotFoundError:
                    st.caption("Audio file expired for this session - click Listen again.")

    st.write("")
    st.markdown("### Actions")
    action_cols = st.columns(3)
    with action_cols[0]:
        if st.button("🔁 Analyze another report"):
            st.session_state["page"] = "Upload Report"
            st.rerun()
    with action_cols[1]:
        summary_text = _build_download_text(results, language, analyzed_at, filename)
        st.download_button(
            "⬇ Download summary (.txt)",
            data=summary_text.encode("utf-8"),
            file_name="mediexplain_summary.txt",
            mime="text/plain",
        )
    with action_cols[2]:
        if st.button("📄 View Report Details"):
            st.session_state["page"] = "Report Details"
            st.rerun()
