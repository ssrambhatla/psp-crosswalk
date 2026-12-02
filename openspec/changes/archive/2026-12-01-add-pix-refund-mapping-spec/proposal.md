# Proposal

## Why

The Pix charge mapping (`pix-charge-mapping`) covers money in, but the Pix
pilot cannot go live without a way to send money back. The Pix refund
(devolução) is the next queued change. It needs an approved mapping table
before any mapper code is generated, the same as the charge mapping.

## What Changes

- Add a new spec, `pix-refund-mapping`, for the Pix refund endpoint
  `PUT /pix/{e2eid}/devolucao/{id}` and its read endpoint
  `GET /pix/{e2eid}/devolucao/{id}`. It follows the structure of
  `pix-charge-mapping`: field, status, error and webhook mapping.
- Confirmed mappings: `processor ref id` (the received Pix's 32-character
  `endToEndId`, stored by WU with the 16-character `MTCN`) → `e2eid` (path); `MTCN`, then `MTCN01`,
  `MTCN02`, … for further refunds → `id` (path); `payment.amount` on the refund
  (the refund amount, checked by WU against the payment's `balance` before
  sending) → `valor`;
  statuses `EM_PROCESSAMENTO` → `NEW`, `DEVOLVIDO` → `REFUNDED`,
  `NAO_REALIZADO` → `REFUND_FAILED`.
- Mark everything else UNMAPPED for a human decision: `natureza`,
  `descricao`, response-only fields, every error except
  `PixDevolucaoNaoEncontrada` → `NOT_FOUND`, and all WU webhook events.
- No code, prompt or input-file changes. This change is the proposal and spec only.

Source: Banco Central do Brasil, official Pix API OpenAPI spec
(https://github.com/bacen/pix-api, `openapi.yaml`, release **2.10.0**, the
latest stable release, commit `55b60d7`). The devolução definitions are the same
in the newer `2.11.0-rc1`. Schemas used: `DevolucaoSolicitada`, `Devolucao`,
`DevolucaoId`, `EndToEndId`, `DevolucaoSolicitadaNatureza`, the "Tag Pix" error
catalogue, and the `listaPix` webhook callback.

## Capabilities

### New Capabilities
- `pix-refund-mapping`: WU ↔ Pix refund (devolução) field, status, error and
  webhook mapping, and its UNMAPPED points.

### Modified Capabilities
None. `pix-charge-mapping` is unchanged.

## Impact

- New file at archive time: `openspec/specs/pix-refund-mapping/spec.md`.
- No code changes. Later, after approval, a refund mapper will be generated
  from this table in a separate `--approved` run.
- `design.md` and `tasks.md` describe the later generation step: an approved
  table in `inputs/`, then a mapping-only Java mapper from `agent.py --approved`.
  The `balance` check and retry logic stay in WU's refund service.
- Not in scope: Pix Automático refunds (`DevolucaoPixAutomatico` schema)
  and MED refund natures (`MED_OPERACIONAL`, `MED_FRAUDE`, `MED_PIX_AUTOMATICO`),
  which appear only in responses.
