# Design

## Context

The approved spec is `specs/pix-refund-mapping/spec.md`; see `proposal.md` for why.
This repo turns a mapping into code in two steps, and enforces them in code:

1. A human-approved mapping table is placed in `inputs/`.
2. `python agent.py --approved "<task>"` reads that table and writes Java
   (mapper classes, enums, a unit test) into `outputs/`. `tools.write_file`
   refuses `.java` without `--approved`, and the agent reads only `inputs/`.

Constraints that shape the approach:
- No refund input exists yet. `inputs/wu-template.md` has no refund rows.
- The agent loop is capped at 5 turns and 5 tool calls per turn.
- `SYSTEM_PROMPT_APPROVED` allows only "mapper classes + enums + a unit test".
- The repo has no Java build or JUnit. The VM has `java`/`javac`.
- Running the agent needs `AGENT_API_KEY` for the WU-approved model.

## Goals / Non-Goals

**Goals:**
- Generate a Pix refund mapper from the approved spec, with no new mappings:
  request fields (`e2eid`, `id`, `valor`), status translation and error translation.
- Keep the human gate: the table is checked against the spec before any Java is generated.
- Make the generated code verifiable on the VM with `javac`/`java` only.

**Non-Goals:**
- Refund flow logic: the `balance` check, GET-first after a failed refund and
  resend on `NOT_FOUND`. WU's refund service owns these. The mapper only provides
  the values and translations they use.
- HTTP client, auth (mTLS/OAuth) or transport to the PSP.
- Webhook handling. Every WU event is UNMAPPED.
- Mapping `natureza`, `descricao`, currency or response-only fields.
- Changes to `agent.py`, `tools.py` or `prompts.py`.
- Moving generated Java into a WU service codebase.

## Decisions

**D1. Write the approved table from the approved spec, not from a new draft run.**
`inputs/pix-refund-mapping-approved.md` transcribes the spec's field, status, error
and webhook rules into the WU template's table shape, UNMAPPED rows included.
*Alternative:* run draft mode on a BCB excerpt and have a human approve the output.
Rejected because the spec is already approved, and a second draft could drift
from it and need a second review.

**D2. Generate with the existing `agent.py --approved`, unchanged.**
The mapping-only scope fits the approved-mode prompt as it is.
*Alternative:* write the Java by hand. Rejected because the repo's contract is
"Java comes only from an approved table through approved mode".

**D3. The mapper's inputs come from WU.**
The request mapper takes `processor ref id`, `MTCN`, a refund sequence number
and `payment.amount`, and returns the `e2eid` and `id` path parameters and the
`valor` body field:
```
e2eid = processorRefId            // never MTCN
id    = seq == 0 ? MTCN : MTCN + 2-digit seq   // MTCN, MTCN01, MTCN02, ...
valor = payment.amount as-is      // always 2 decimals, e.g. "7.50"; no rounding
```
The caller supplies `seq` and does the `balance` check before calling the mapper.
*Alternative:* the mapper looks up earlier refunds itself. Rejected because that
needs WU storage access and belongs to the refund flow (Non-Goals).

**D4. Status and error translation are total functions with safe defaults.**
- Status: `EM_PROCESSAMENTO`→`NEW`, `DEVOLVIDO`→`REFUNDED`,
  `NAO_REALIZADO`→`REFUND_FAILED`. Any other value returns an explicit
  `UNMAPPED` result and never `REFUNDED`.
- Errors: keyed by the `type` URI suffix of `application/problem+json`.
  `PixDevolucaoNaoEncontrada`→`NOT_FOUND`. Every other error, listed UNMAPPED
  or unknown, returns the generic decline (`UNKNOWN`) and never success.

*Alternative:* throw an exception on unknown values. Rejected because the charge
spec and the approved-mode prompt both require a generic decline.

**D5. The unit test is plain Java with no dependencies.**
The `--approved` task text asks for a test class with a `main` that exits
non-zero on failure. Then `javac` + `java` verify it with no build tool.
*Alternative:* add Maven/Gradle and JUnit. Rejected because it adds a build
system to a Python repo just to check generated code.

**D6. Generated Java stays in `outputs/` and is committed for review.**
If the output is wrong, re-run with a corrected task text instead of
hand-editing. This follows the README rule about agent output.

## Risks / Trade-offs

- [The agent drops or invents a mapping] → Run the compile/test step, then check
  the generated Java against the approved table row by row before accepting it.
- [The 5-turn cap is too short for all the files] → Read in turn 1 and write up to
  5 files in turn 2. If the agent stops early, re-run with `--max-turns`.
- [No `AGENT_API_KEY` on the VM] → Generation is blocked until the WU-approved
  model key is provided. Writing the table and its test do not need it.
- [`payment.amount` arrives with more or fewer than 2 decimals] → The spec says
  it always has 2. The mapper passes the value through without rounding, so a
  bad value surfaces as Pix's `PixDevolucaoInvalida` (generic decline), not a
  silently changed amount.

## Migration Plan

Additive only: one new input table, generated Java in `outputs/`, a README note
and one tool test. Rollback means deleting those files. Nothing is deployed.
