import streamlit as st

from ui.components import page_header


def render():
    page_header("About / How It Works")

    st.markdown(
        """
MediExplain AI takes a lab report you upload and walks it through six steps:

**1. OCR (Optical Character Recognition)**
The system reads the text out of your PDF or photo/scan using Tesseract OCR,
with image cleanup (OpenCV) to handle skewed or low-quality scans.

**2. Data Extraction**
The extracted text is parsed to identify each test's name, numeric result,
unit, and the reference range **exactly as printed on your report**.

**3. Analysis**
Your result is compared with that same printed reference range:
- Below the range → **Low**
- Within the range → **Normal**
- Above the range → **High**
- Range or value unclear → **Unable to determine** (never guessed)

**4. AI Explanation**
A short, plain-language explanation is generated for each test - what it
measures and whether your value sits below, within, or above the range.
The system is explicitly instructed **never** to name a disease, diagnose a
condition, or suggest medicines or treatment.

**5. Translation**
The explanation is translated into your chosen language (English, Marathi
or Hindi for this prototype - more Indian languages are planned).

**6. Text-to-Speech**
Each explanation can be read aloud with a Listen button, for accessibility.

---

### Why this exists
Lab reports are often full of jargon and are handed to patients with little
explanation. MediExplain AI is a **college project prototype** aimed at
making reports more understandable - especially for elderly, low-literacy,
rural, or non-English-speaking users - while staying strictly within a
safe, non-diagnostic boundary.
        """
    )
