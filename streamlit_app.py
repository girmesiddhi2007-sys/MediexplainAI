"""
MediExplain AI - optional local Streamlit application.

Run locally with:
    pip install -r requirements-streamlit.txt
    streamlit run streamlit_app.py
"""
import streamlit as st

from config.settings import APP_NAME
from database import db
from ui import home, upload, results, report_details, about, safety

st.set_page_config(page_title=APP_NAME, page_icon="🩺", layout="wide")

db.init_db()

if "page" not in st.session_state:
    st.session_state["page"] = "Home"
if "language" not in st.session_state:
    st.session_state["language"] = "English"

PAGES = {
    "Home": home,
    "Upload Report": upload,
    "Results Dashboard": results,
    "Report Details": report_details,
    "About / How It Works": about,
    "Safety & Disclaimer": safety,
}

with st.sidebar:
    st.markdown(f"## 🩺 {APP_NAME}")
    st.caption("Multilingual Medical Report Simplifier with Voice Assistance")
    st.write("")
    choice = st.radio("Navigate", list(PAGES.keys()), index=list(PAGES.keys()).index(st.session_state["page"]))
    st.session_state["page"] = choice
    st.write("---")
    st.caption(
        "🔒 Educational prototype only - not a diagnostic tool. "
        "Always consult a qualified healthcare professional."
    )

PAGES[st.session_state["page"]].render()
