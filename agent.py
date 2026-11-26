"""PSP Crosswalk — think -> call-tool -> decide loop.

Draft mode (default): writes mapping tables only (.md).
Approved mode (--approved): may also generate Java from an approved table.

Usage:
  export AGENT_API_KEY=...
  python agent.py "Draft the Pix field-mapping table from inputs/pix-charge-api-sample.md, using inputs/reference-psp-mapping-sample.md as the style reference"
  python agent.py --approved "Generate the Java field mapper from the approved table inputs/field-mapping-approved.md"
"""
import argparse
import json
import os
import re

from config import model, provider
from model_client import chat
from prompts import SYSTEM_PROMPT_APPROVED, SYSTEM_PROMPT_DRAFT
import tools

MAX_TURNS = 5
MAX_CALLS_PER_TURN = 5
TOOL_RE = re.compile(r"```json\s*(\{.*?\})\s*```", re.DOTALL)


def parse_tool_calls(text):
    """Return a list of (name, args) for every fenced json tool call."""
    calls = []
    for match in TOOL_RE.finditer(text or ""):
        try:
            call = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(call, dict) and "tool" in call:
            calls.append((call["tool"], call.get("args") or {}))
    return calls


def run(task, approved=False, max_turns=MAX_TURNS, on_event=None):
    """Run the loop. on_event(kind, *args) reports progress for UIs
    (e.g. the Streamlit chat app): ("turn", n), ("model", reply),
    ("tool", name, preview), ("done", reply), ("stopped", msg).
    CLI behaviour (prints) is unchanged when on_event is None."""
    system = SYSTEM_PROMPT_APPROVED if approved else SYSTEM_PROMPT_DRAFT

    def write_file(args):
        # Accept "name" or "path"; strip any outputs/ prefix the model adds.
        name = args.get("name") or args.get("path") or ""
        name = os.path.basename(name)
        if not name:
            raise ValueError("write_file needs a file 'name'.")
        return tools.write_file(name, args["content"], approved=approved)

    def read_doc(args):
        # Accept "name" or "path".
        name = args.get("name") or args.get("path") or ""
        if not name:
            raise ValueError("read_doc needs a file 'name'.")
        return tools.read_doc(name)

    funcs = {
        "list_inputs": lambda args: tools.list_inputs(),
        "read_doc": read_doc,
        "write_file": write_file,
    }

    messages = [{"role": "user", "content": system + "\n\nTask: " + task}]
    seen = set()
    for turn in range(1, max_turns + 1):
        print(f"--- turn {turn} ---")
        if on_event:
            on_event("turn", turn)
        reply = chat(messages)
        print(reply)
        if on_event:
            on_event("model", reply)
        messages.append({"role": "model", "content": reply})
        calls = parse_tool_calls(reply)[:MAX_CALLS_PER_TURN]
        if not calls:
            print("\nDone.")
            if on_event:
                on_event("done", reply)
            return reply
        results = []
        for name, args in calls:
            key = (name, json.dumps(args, sort_keys=True))
            if key in seen:
                results.append(f"({name}): Skipped repeat tool call.")
                continue
            seen.add(key)
            if name not in funcs:
                result = f"Error: unknown tool {name!r}. Available: {sorted(funcs)}"
            else:
                try:
                    out = funcs[name](args)
                    result = out if isinstance(out, str) else json.dumps(out, indent=2)
                except Exception as exc:
                    result = f"Error: {exc}"
            print(f"[tool {name} ->]\n{result}\n")
            if on_event:
                preview = result.replace("\n", " ")[:120]
                on_event("tool", name, preview)
            results.append(f"({name}):\n{result}")
        messages.append(
            {"role": "user", "content": "Tool results:\n" + "\n".join(results)}
        )
    print(f"\nStopped after {max_turns} turns without a final answer.")
    if on_event:
        on_event("stopped", f"Stopped after {max_turns} turns.")
    return "Stopped: max turns reached."


def main():
    parser = argparse.ArgumentParser(description="PSP Crosswalk")
    parser.add_argument("task", help="What to do, in plain words")
    parser.add_argument(
        "--approved",
        action="store_true",
        help="Allow .java code generation from an approved table",
    )
    parser.add_argument("--max-turns", type=int, default=MAX_TURNS)
    args = parser.parse_args()
    print(f"provider={provider()} model={model()} approved={args.approved}")
    run(args.task, approved=args.approved, max_turns=args.max_turns)


if __name__ == "__main__":
    main()
