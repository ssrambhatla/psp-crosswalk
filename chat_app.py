"""PSP Crosswalk — Streamlit chat UI.

Local chat front-end for the same agent loop in agent.py. Draft mode by
default (writes .md tables only); Approved mode is a sidebar toggle.

Run:
  source .venv/bin/activate
  pip install -r requirements.txt
  streamlit run chat_app.py
Then open http://localhost:8501

The agent only reads inputs/ and writes outputs/ — the chat UI adds no
new powers. Approved mode still needs a human to toggle it on.
"""
import os

import streamlit as st

import agent
from config import INPUTS_DIR, OUTPUTS_DIR, model, provider


st.set_page_config(page_title="PSP Crosswalk", page_icon="🗺️")
st.title("PSP Crosswalk")
st.caption("Chat with the mapping assistant — tables first, code only after approval.")

with st.sidebar:
    st.header("Settings")
    st.write(f"Provider: **{provider()}**")
    st.write(f"Model: **{model()}**")
    approved = st.checkbox(
        "Approved mode (allow .java codegen)",
        value=False,
        help="Off = draft mode: the agent writes .md mapping tables only.",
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
