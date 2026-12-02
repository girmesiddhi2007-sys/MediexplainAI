import streamlit as st

from config.settings import SAFETY_DISCLAIMER
from database import db
from ui.components import page_header


def render():
    page_header("Safety & Disclaimer")

    st.error(f"⚠️ {SAFETY_DISCLAIMER}")

    st.markdown(
        """
### What this tool does
- Reads the text of a lab report you upload.
- Compares each numeric result with the reference range **printed on that
  same report**.
- Labels each result Low, Normal, or High - or "Unable to determine" if the
  value or range can't be reliably read.
- Explains, in plain language, what a test generally measures and whether
  your value falls below, within, or above the range.
- Translates that explanation and can read it aloud.

### What this tool does **not** do
- It does **not** diagnose any disease or condition.
- It does **not** name a disease based on your results.
- It does **not** prescribe medicines, supplements, dosages, or treatment.
- It does **not** invent a reference range if one isn't printed or can't be read.
- It is **not** a substitute for a doctor, lab professional, or any
  qualified healthcare provider.

**Always consult a qualified healthcare professional** to interpret your
results and to make any medical decisions.

---

### Privacy
- This is a student prototype. Uploaded files are processed only to produce
  your results and are not shared with third parties beyond the OCR/AI/
  translation/voice services this app is configured to use.
- If report history is stored (SQLite, for this demo only), you can view and
  delete it below at any time.
- The app avoids collecting any personal information beyond what's on the
  report itself, and does not require you to create an account.
        """
    )

    st.write("")
    st.markdown("### Your stored report history (demo)")
    reports = db.list_reports()
    if not reports:
        st.caption("No reports stored yet.")
    else:
        for r in reports:
            cols = st.columns([1, 2, 2, 2, 1])
            cols[0].write(f"#{r['id']}")
            cols[1].write(r["created_at"])
            cols[2].write(r["language"])
            cols[3].write(r["source_filename"] or "-")
            if cols[4].button("🗑 Delete", key=f"del_{r['id']}"):
                db.delete_report(r["id"])
                st.rerun()

        if st.button("🗑 Delete ALL stored history"):
            db.delete_all_reports()
            st.rerun()
