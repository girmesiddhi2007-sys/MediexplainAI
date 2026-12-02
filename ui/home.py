import streamlit as st

from config.settings import APP_NAME, APP_TAGLINE, SUPPORTED_LANGUAGES
from ui.components import safety_banner, page_header


def render():
    st.markdown(
        f"""
        <div style="text-align:center;padding:1.5rem 0 0.5rem 0;">
            <h1 style="margin-bottom:0;">🩺 {APP_NAME}</h1>
            <p style="font-size:1.1rem;color:#555;">{APP_TAGLINE}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    safety_banner()

    st.markdown("### How it works")
    cols = st.columns(6)
    steps = [
        ("📤", "Upload"),
        ("🔎", "OCR"),
        ("🧩", "Extract"),
        ("📊", "Classify"),
        ("💬", "Explain"),
        ("🔊", "Listen"),
    ]
    for col, (icon, label) in zip(cols, steps):
        with col:
            st.markdown(
                f'<div style="text-align:center;font-size:1.8rem;">{icon}</div>'
                f'<div style="text-align:center;font-size:0.85rem;">{label}</div>',
                unsafe_allow_html=True,
            )

    st.write("")
    st.markdown(
        "Upload a lab report as **PDF, JPG, JPEG or PNG**. MediExplain AI reads it, "
        "compares each result against the reference range **printed on your own report**, "
        "labels it Low / Normal / High, explains it in plain language, translates it into "
        "your chosen language, and reads it aloud."
    )

    st.write("")
    left, right = st.columns([2, 1])
    with left:
        lang = st.selectbox(
            "Choose your language",
            list(SUPPORTED_LANGUAGES.keys()),
            index=list(SUPPORTED_LANGUAGES.keys()).index(st.session_state.get("language", "English")),
        )
        st.session_state["language"] = lang
    with right:
        st.write("")
        st.write("")
        if st.button("📤 Upload Report", use_container_width=True, type="primary"):
            st.session_state["page"] = "Upload Report"
            st.rerun()

    st.write("")
    st.info(
        "New to MediExplain AI? Try the **built-in sample report** from the Upload page - "
        "no file needed - to see the full flow end-to-end."
    )
