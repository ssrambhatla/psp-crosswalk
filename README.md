# PSP Crosswalk

Read-only-first assistant that drafts payment-processor mapping tables —
the first module of the PSP onboarding assistant. Pilot: Brazil Pix (direct
integration with Banco Central do Brasil's Pix API).

The agent drafts mapping tables. A human approves the table. Only then, in
a separate `--approved` run, does it generate Java mapper code from the
approved table. No auto-commit, no direct production changes.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Configuration (env vars only — never put keys in code or git)

| Var | Required | Default | Notes |
|---|---|---|---|
| `AGENT_API_KEY` | yes | — | Model API key |
| `AGENT_PROVIDER` | no | `gemini` | `gemini` or `openai` |
| `AGENT_MODEL` | no | `gemini-3.8-flash` / `gpt-4o-mini` | Model name |
| `AGENT_BASE_URL` | no | — | Only for `openai` provider, e.g. an Azure OpenAI endpoint |

Use the WU-approved model for team work. The free Gemini tier is fine for
learning on a personal machine only — never for WU data.

## Run — draft mode (tables only)

```bash
export AGENT_API_KEY=...
python agent.py "Draft the Pix field-mapping table from inputs/pix-charge-api-sample.md, using inputs/reference-psp-mapping-sample.md as the style reference"
```

Tables land in `outputs/` as `.md`. Review them. Fix the prompt if a table
is wrong — do not hand-edit the agent's output and call it verified.

## Run — approved mode (Java from an approved table)

Put the reviewed table in `inputs/` first, then:

```bash
python agent.py --approved "Generate the Java field mapper from the approved table inputs/field-mapping-approved.md"
```

Draft mode physically cannot write `.java` — `tools.write_file` refuses it
unless `--approved` is passed. The human gate is enforced in code, not just
in the prompt.

## Chat UI (Streamlit, local only)

Same agent loop, chat front-end. Draft mode by default; Approved mode is
a sidebar toggle.

```bash
source .venv/bin/activate
pip install -r requirements.txt
streamlit run chat_app.py
```

Then open http://localhost:8501 — ask it to draft a mapping, watch each
tool call in the progress panel, and download the generated table from
the sidebar. The chat adds no new powers: the agent still only reads
`inputs/` and writes `outputs/`.

## OpenSpec (spec-driven development)

The repo uses OpenSpec — specs first, code second. The Pix charge mapping
is a proper spec at `openspec/specs/pix-charge-mapping/spec.md` (4
requirements: field, status, error, webhook mapping). It validates with:

```bash
openspec validate --specs
```

Install the CLI (macOS/Linux, no Node needed):

```bash
curl -fsSL https://openspec.dev/cli/install.sh | sh
```

Scaffold was created with `openspec init --tools github-copilot,claude
--scope project` — Copilot/Claude skills live in `.agents/skills/` (and
`.claude/skills/`). Restart the IDE to refresh skills, then in the
assistant: `/openspec-propose "your idea"` to start a change,
`/openspec-apply-change` to implement it, `/openspec-archive-change` when
done.

### Pix refund mapping (devolução)

The refund spec is `openspec/specs/pix-refund-mapping/spec.md` (5
requirements: field, response, status, error, webhook mapping). Its change
`add-pix-refund-mapping-spec` (proposal, design, tasks) is archived in
`openspec/changes/archive/2026-12-01-add-pix-refund-mapping-spec/`. The human-approved table is
`inputs/pix-refund-mapping-approved.md`. Generate the mapper from it with:

```bash
python agent.py --approved "Generate the Java Pix refund mapper (request fields, status, errors) plus a dependency-free test class with a main that exits non-zero on failure, from the approved table inputs/pix-refund-mapping-approved.md. Name every file PixRefund*.java, all in the default package. Follow every Field mapping row: the request mapper takes processorRefId, mtcn, seq and payment.amount as a String, and returns e2eid = processorRefId (never MTCN), id = MTCN when seq is 0 else MTCN + 2-digit seq formatted with Locale.ROOT so the digits are always ASCII, and valor = the amount string unchanged (no double, no rounding, no reformatting). The test must also check that seq 1 gives MTCN01 when the default locale is ar-EG. Unknown statuses map to UNMAPPED, never REFUNDED; unknown errors map to the generic decline UNKNOWN. Do not generate response, balance, retry, HTTP or webhook code."
```

The first run used only the first sentence of this task. It produced a mapper with
no `e2eid` and a `valor` rounded through a `double`, so the task text was
tightened rather than hand-editing the output. The `Locale.ROOT` clause was
added after review found that a locale such as ar-EG formats `01` as `٠١`.

Compile and run the generated test (no build tool needed):

```bash
javac -d /tmp/pix-refund outputs/PixRefund*.java && java -cp /tmp/pix-refund PixRefundMapperTest
```

The generated mapper covers request fields (`e2eid`, `id`, `valor`), status
and error translation only. WU's refund service owns the `balance` check
before each refund and the retry flow (GET first after a failed or
unknown-outcome refund; resend with the same `id` on `NOT_FOUND`).

## Tests (no API key needed)

```bash
python test_tools.py
```

Covers: input listing, doc reads (including the approved refund table), path-traversal refusal, draft-mode
`.java` refusal, approved-mode `.java` write, directory refusal.

## Tools

| Tool | What it does |
|---|---|
| `list_inputs` | List files in `inputs/` |
| `read_doc` | Read a doc from `inputs/` (`.md`, `.txt`, `.pdf`) |
| `write_file` | Write into `outputs/` only (`.md` in draft mode, `.md`/`.java` approved) |

No shell, no network, no git. The agent can only read `inputs/` and write
`outputs/`.

## Files

- `agent.py` — think → call-tool → decide loop, max 5 turns
- `chat_app.py` — Streamlit chat UI for the same loop (local only)
- `openspec/specs/pix-charge-mapping/spec.md` — the Pix charge mapping as a proper OpenSpec spec (4 requirements)
- `openspec/specs/pix-refund-mapping/spec.md` — the Pix refund (devolução) mapping spec (5 requirements); its archived change is under `openspec/changes/archive/`
- `model_client.py` — one function, two providers; swap the model here only
- `tools.py` — the tools + the safety rules
- `prompts.py` — system prompts for draft and approved mode
- `config.py` — env-var config, fails closed without a key
- `inputs/` — sample Pix API excerpt, WU template, sample reference mapping, approved Pix refund table
- `outputs/` — generated tables and code land here

## What it does NOT do

- No PAN or full customer PII in prompts or logs.
- No commits, no deploys, no production writes.
- No guessing: unmapped codes/fields are marked UNMAPPED for a human.
- Unknown codes map to a generic decline in generated code — never to success.
