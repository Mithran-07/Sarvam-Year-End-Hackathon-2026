"""Private, offline CP32 presentation. No worker, key access or network client."""
from uuid import uuid4

import streamlit as st

from conformaindic.private_demo.prism_preview import preview
from conformaindic.private_demo.prism_handoff import export_request, fixture_manifest, import_result
from conformaindic.private_demo.prism_request import Manifest, prompt, wire_bytes
from conformaindic.private_demo.prism_view import (
    Interpretation, PrismDemoRequest, PrismDemoView, Provenance, select, unsupported,
)

LANGUAGES = {"kn-IN": "Kannada", "ta-IN": "Tamil", "hi-IN": "Hindi", "en-US": "English"}


def intake() -> None:
    st.subheader("Prepare a request")
    st.caption("Enter new text in one of the four supported languages. Use non-sensitive text only.")
    language = st.selectbox("Language", LANGUAGES, format_func=LANGUAGES.get, index=3)
    text = st.text_area("Your request", max_chars=500, height=120, placeholder="Type a request in your own words")
    outside = st.checkbox("This request is outside the supported intent list")
    with st.expander("Supported intents"):
        st.text("\n".join(prompt()["criteria"].values()))
    if outside:
        st.session_state.pop("draft", None)
        try:
            st.warning(unsupported(PrismDemoRequest(uuid4(), language, text)).error.message)
        except ValueError as error:
            st.error(str(error))
        return
    draft = st.session_state.get("draft")
    if draft and (draft.request.text != text or draft.request.language != language):
        st.session_state.pop("draft")
        draft = None
    if st.button("Prepare for review", type="primary", disabled=draft is not None):
        st.session_state.pop("draft", None)
        try:
            request = PrismDemoRequest(uuid4(), language, text)
            st.session_state["draft"] = Manifest(request)
            st.rerun()
        except ValueError as error:
            st.error(str(error))
    draft = st.session_state.get("draft")
    if draft:
        st.info("Draft ready for operator review. Live execution is unavailable. No model scores were returned.")
        st.text(draft.request.text)
        if st.button("Edit request"):
            st.session_state.pop("draft")
            st.rerun()
        st.caption(f"{LANGUAGES[language]} · 60 intents · {len(wire_bytes(draft.request))} UTF-8 bytes")
        with st.expander("Inspect the unapproved manifest"):
            st.json(draft.payload())
            st.code(draft.digest, language=None)
            st.download_button("Download private draft (includes text)", export_request(draft),
                               file_name="private-draft.json", mime="application/json", on_click="ignore")
    st.button("Run Prism", disabled=True, help="A separate owner-approved worker is required.")


def walkthrough() -> None:
    st.subheader("Synthetic walkthrough")
    st.warning("Offline fixture only. These examples use invented probabilities and are separate from your draft.")
    kind = st.radio("Example", ["clear", "ambiguous"], horizontal=True,
                    format_func=lambda k: "Clear prediction" if k == "clear" else "Clarification")
    view = preview(kind)
    with st.expander("Offline worker handoff"):
        st.caption("Export this fixed example, run the offline worker separately, then import its synthetic receipt.")
        st.download_button("Download synthetic request", export_request(fixture_manifest(kind)),
                           file_name=f"{kind}-synthetic.json", mime="application/json", on_click="ignore")
        uploaded = st.file_uploader("Synthetic receipt", type=["json"], key=f"receipt-{kind}")
        if uploaded is not None:
            try:
                view = import_result(kind, uploaded.getvalue())
            except ValueError as error:
                st.error(str(error))
                return
            st.info("Synthetic receipt matched this example. No live provider evidence.")
    render_result(view)


def render_result(view: PrismDemoView) -> None:
    """Read-only presentation. The UI never initiates provider work."""
    st.text(view.request.text)
    if view.error:
        st.error(view.error.message)
        if view.decision:
            st.write(view.decision.outcome)
        return
    if view.probabilities is None or view.decision is None or view.receipt is None:
        st.info("No validated result is available.")
        return
    synthetic = view.provenance is Provenance.OFFLINE_FIXTURE
    if not synthetic:
        st.caption("Live Prism response · Model probabilities")
    st.markdown(f"**{view.decision.outcome} · No statistical certification**")
    st.caption("A calibration contract is unavailable. External execution is disabled.")
    if view.interpretation is Interpretation.CLEAR:
        st.write("The result has a clear leading intent. No clarification is needed.")
    elif view.interpretation is Interpretation.UNRESOLVED:
        st.info("The available evidence does not support a specific clarification. Edit the request or leave it unresolved.")
    elif view.clarification:
        question = view.clarification
        options = {option.key: option.label for option in question.options}
        selected = st.radio(question.question, list(options), format_func=options.get, index=None)
        selection_key = f"selection-{view.request.request_id}"
        if st.button("Record selection", disabled=selected is None):
            view = select(view, selected)
            st.session_state[selection_key] = view.clarification.human_selection
        if selected and selected == st.session_state.get(selection_key):
            st.success(f"Selection recorded: {options[selected]}. Original verdict: {view.decision.outcome}.")
    with st.expander(f"{'Synthetic' if synthetic else 'Model'} probabilities · 60 intents"):
        st.table([{"Intent": item.intent_id, "Probability": f"{item.probability:.4%}"}
                  for item in view.probabilities])
    with st.expander("Offline evidence receipt" if synthetic else "Live evidence receipt"):
        st.json({"source": view.provenance.value, "response_sha256": view.receipt.response_sha256,
                 "attempts": view.receipt.attempt, "reason_codes": list(view.decision.reason_codes)})


def main() -> None:
    st.set_page_config(page_title="Private Prism review", layout="centered")
    st.title("Private Prism review")
    st.caption("Offline preparation · No provider calls · Certification and external actions disabled")
    page = st.radio("Workspace", ["New request", "Offline examples"], horizontal=True,
                    label_visibility="collapsed")
    if page == "New request":
        intake()
    else:
        walkthrough()


if __name__ == "__main__":
    main()
