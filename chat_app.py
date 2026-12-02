"""PSP Crosswalk — Streamlit chat UI.

Local front-end for the same agent loop in agent.py. Two tabs:
- Chat: ask the agent to draft a mapping table. Draft mode by default
  (writes .md tables only); Approved mode is a sidebar toggle.
- Specs: read any OpenSpec spec as tables (Source -> Target, UNMAPPED and
  human-review rows called out) and approve it in the UI. Approving a spec
  records approval.json next to the spec and enables Approved mode, so the
  chat can then generate Java from that spec's approved table.

Run:
  source .venv/bin/activate
  pip install -r requirements.txt
  streamlit run chat_app.py
Then open http://localhost:8501

The agent only reads inputs/ and writes outputs/ — the chat UI adds no
new powers. Approved mode still needs a human approval.
"""
import os

import streamlit as st

import agent
import spec_view
from config import INPUTS_DIR, OUTPUTS_DIR, SPECS_DIR, model, provider


st.set_page_config(page_title="PSP Crosswalk", page_icon="🗺️")
st.title("PSP Crosswalk")
st.caption("Chat with the mapping assistant — tables first, code only after approval.")

STATUS_LABEL = {
    "Mapped": "✅ Mapped",
    "UNMAPPED": "⚠️ UNMAPPED",
    "REVIEW": "🔍 Human review",
}

with st.sidebar:
    st.header("Settings")
    st.write(f"Provider: **{provider()}**")
    st.write(f"Model: **{model()}**")
    st.checkbox(
        "Approved mode (allow .java codegen)",
        key="approved_mode",
        help="Off = draft mode: the agent writes .md mapping tables only. "
        "Approving a spec in the Specs tab turns this on.",
    )
    st.header("Inputs")
    try:
        for name in sorted(os.listdir(INPUTS_DIR)):
            st.write(f"- {name}")
    except FileNotFoundError:
        st.write("inputs/ folder not found.")
    st.header("Outputs")
    if os.path.isdir(OUTPUTS_DIR):
        for name in sorted(os.listdir(OUTPUTS_DIR)):
            path = os.path.join(OUTPUTS_DIR, name)
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    st.download_button(f"⬇ {name}", fh.read(), file_name=name)
    else:
        st.write("No outputs yet — ask the agent to draft a table.")

approved = st.session_state.get("approved_mode", False)

tab_chat, tab_specs = st.tabs(["💬 Chat", "📖 Specs"])

with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": (
                    "Hi — ask me to draft a mapping table, e.g. "
                    "'Draft the Pix charge mapping from the sample docs.' "
                    "I read files from inputs/ and write tables to outputs/."
                ),
            }
        ]

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask Crosswalk to draft a mapping...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            progress = st.status("Working...", expanded=True)
            log_box = progress.empty()
            log_lines = []

            def on_event(kind, *args):
                if kind == "turn":
                    log_lines.append(f"**Turn {args[0]}**")
                elif kind == "tool":
                    name, preview = args[0], args[1]
                    log_lines.append(f"🔧 `{name}` — {preview}")
                elif kind == "model":
                    log_lines.append("💭 model replied")
                log_box.markdown("\n\n".join(log_lines))

            try:
                reply = agent.run(prompt, approved=approved, on_event=on_event)
            except Exception as exc:  # noqa: BLE001 — show it in chat, plainly
                reply = (
                    f"Error: {exc}\n\n"
                    "Check AGENT_API_KEY is set in this terminal, then restart the app."
                )
                progress.update(label="Failed", state="error")
            else:
                progress.update(label="Done", state="complete")
            st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})

with tab_specs:
    specs = spec_view.list_specs(SPECS_DIR)
    if not specs:
        st.info("No specs yet — specs live in openspec/specs/<name>/spec.md.")
    else:
        picked = st.selectbox(
            "Spec",
            [s["name"] for s in specs],
            help="One spec per PSP flow, e.g. pix-charge-mapping.",
        )
        spec = next(s for s in specs if s["name"] == picked)
        with open(spec["path"]) as fh:
            parsed = spec_view.parse_spec(fh.read())

        st.header(parsed["title"] or picked)
        if parsed["purpose"]:
            st.markdown(parsed["purpose"])
        for guardrail in parsed["guardrails"]:
            st.warning(guardrail)
        with open(spec["path"], "rb") as fh:
            st.download_button("⬇ Raw spec.md", fh.read(), file_name="spec.md")

        status, approval = spec_view.approval_status(spec["dir"], spec["path"])
        if status == "approved":
            st.success(
                f"✅ Approved {approval['approved_at'][:10]} "
                f"by {approval.get('approved_by', 'local')} — codegen is enabled."
            )
        elif status == "stale":
            st.warning(
                "⚠️ This spec changed since it was approved "
                f"({approval['approved_at'][:10]}). Please review and re-approve."
            )
        else:
            st.info("Not approved yet — review the tables below, then approve.")
        def _approve_current_spec():
            # Runs as the button's on_click callback, before widgets are
            # instantiated on the rerun — that is the only place a widget's
            # session-state key may be set.
            spec_view.write_approval(spec["dir"], spec["path"])
            st.session_state.approved_mode = True

        if st.button(
            "✅ Approve this spec",
            disabled=(status == "approved"),
            on_click=_approve_current_spec,
        ):
            st.success("Approved — Approved mode is now on for codegen.")

        for req in parsed["requirements"]:
            st.subheader(req["name"])
            if req["intro"]:
                st.markdown("\n\n".join(req["intro"]))
            if req["rows"]:
                st.dataframe(
                    [
                        {
                            "Source": row["source"],
                            "Target": row["target"],
                            "Status": STATUS_LABEL[row["status"]],
                            "Notes": row["notes"],
                        }
                        for row in req["rows"]
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.caption("No mapping rows — nothing mapped for this requirement yet.")
            for note in req["notes"]:
                st.caption(f"Note: {note}")
            if req["scenarios"]:
                with st.expander("Checks (scenarios)"):
                    st.markdown("\n\n".join(req["scenarios"]))
