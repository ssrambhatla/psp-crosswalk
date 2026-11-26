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
- Confirmed mappings: original payment id → `e2eid` (path),
  refund amount → `valor`; refund statuses `EM_PROCESSAMENTO` and `DEVOLVIDO`.
- Mark everything else UNMAPPED for a human decision: the refund `id`,
  `natureza`, `descricao`, response-only fields, the `NAO_REALIZADO` status,
  most error types and all WU webhook events.
- Two HUMAN-REVIEW points: `e2eid` must be the Pix `endToEndId` of the
  received Pix (not the WU idempotency key or `txid`), and partial refunds
  make `DEVOLVIDO` → `REFUNDED` ambiguous.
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
  webhook mapping, and its UNMAPPED and HUMAN-REVIEW points.

### Modified Capabilities
None. `pix-charge-mapping` is unchanged.

## Impact

- New file at archive time: `openspec/specs/pix-refund-mapping/spec.md`.
- No code changes. Later, after approval, a refund mapper will be generated
  from this table in a separate `--approved` run. The WU template
  (`inputs/wu-template.md`) defines no refund fields, so WU-side refund field
  names stay descriptive until a human confirms them.
- Not in scope: `design.md` and `tasks.md`. They are deferred until the spec is
  reviewed, so `openspec status` will show this change as not ready to apply.
  Also not in scope: Pix Automático refunds (`DevolucaoPixAutomatico` schema)
  and MED refund natures (`MED_OPERACIONAL`, `MED_FRAUDE`, `MED_PIX_AUTOMATICO`),
  which appear only in responses.
