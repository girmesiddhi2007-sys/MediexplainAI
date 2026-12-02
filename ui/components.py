"""Small reusable UI pieces shared across pages."""
import streamlit as st

from config.settings import SAFETY_DISCLAIMER
from modules.analysis import STATUS_LOW, STATUS_NORMAL, STATUS_HIGH, STATUS_UNKNOWN

STATUS_STYLE = {
    STATUS_LOW: ("#8a5a00", "#fff3cd", "⬇ Low"),
    STATUS_NORMAL: ("#0f5132", "#d1e7dd", "✔ Normal"),
    STATUS_HIGH: ("#842029", "#f8d7da", "⬆ High"),
    STATUS_UNKNOWN: ("#41464b", "#e2e3e5", "❓ Unable to determine"),
}


def safety_banner():
    st.warning(f"⚠️ **Safety notice:** {SAFETY_DISCLAIMER}")


def status_badge(status: str) -> str:
    color, bg, label = STATUS_STYLE.get(status, STATUS_STYLE[STATUS_UNKNOWN])
    return (
        f'<span style="background-color:{bg};color:{color};padding:3px 10px;'
        f'border-radius:12px;font-weight:600;font-size:0.85rem;">{label}</span>'
    )


def source_badge(source: str) -> str:
    """Small transparency tag: tells the user whether a piece of content
    came from a live external service or an offline fallback."""
    labels = {
        "llm": ("AI-generated", "#0a58ca", "#cfe2ff"),
        "offline-template": ("Offline template", "#41464b", "#e2e3e5"),
        "online": ("Online translation", "#0a58ca", "#cfe2ff"),
        "offline-fallback": ("Offline fallback", "#41464b", "#e2e3e5"),
        "original": ("Original", "#41464b", "#e2e3e5"),
    }
    label, color, bg = labels.get(source, (source, "#41464b", "#e2e3e5"))
    return (
        f'<span style="background-color:{bg};color:{color};padding:1px 8px;'
        f'border-radius:8px;font-size:0.72rem;">{label}</span>'
    )


def page_header(title: str, subtitle: str = ""):
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)
