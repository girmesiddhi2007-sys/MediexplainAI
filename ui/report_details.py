import streamlit as st

from ui.components import page_header, status_badge


def render():
    page_header("Report Details", "Full extracted information for every test row.")

    results = st.session_state.get("last_results")
    if not results:
        st.info("No analyzed report yet. Go to **Upload Report** to get started.")
        return

    for r in results:
        with st.container(border=True):
            cols = st.columns([2, 1, 1, 2, 1])
            cols[0].markdown(f"**Test name**\n\n{r['test_name']}")
            value_str = f"{r['value']:g}" if r["value"] is not None else "N/A"
            cols[1].markdown(f"**Value**\n\n{value_str}")
            cols[2].markdown(f"**Unit**\n\n{r['unit'] or '-'}")
            cols[3].markdown(f"**Reference range**\n\n{r['reference_text']}")
            with cols[4]:
                st.markdown("**Status**")
                st.markdown(status_badge(r["status"]), unsafe_allow_html=True)
            st.markdown("**Explanation (English)**")
            st.write(r["explanation_en"])
            st.markdown("**Explanation (selected language)**")
            st.write(r["explanation_local"])

    with st.expander("Show raw extracted text (debug / transparency)"):
        st.text(st.session_state.get("last_raw_text", "No raw text available."))
