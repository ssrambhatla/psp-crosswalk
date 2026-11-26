# Pix refund (devolução) mapping table — APPROVED SPEC TRANSCRIPTION

Source of truth: `openspec/changes/add-pix-refund-mapping-spec/specs/pix-refund-mapping/spec.md`
(approved). Pix side: Banco Central do Brasil Pix API `openapi.yaml` 2.10.0,
`PUT /pix/{e2eid}/devolucao/{id}` (request) and `GET /pix/{e2eid}/devolucao/{id}` (query).

Rules for code generated from this table:
- Translate these rows exactly. Do not add mappings, fields, statuses or codes.
- UNMAPPED rows get no code. An unknown or UNMAPPED error maps to the generic
  decline `UNKNOWN`, never to success. An unknown status is UNMAPPED, never `REFUNDED`.
- Scope is mapping only: request fields, status and errors. The `balance` check,
  GET-first after a failed refund, and resend on `NOT_FOUND` belong to WU's refund
  service (see "Not generated" below).

## Field mapping

| WU field | PSP field | Notes |
|---|---|---|
| processor ref id | e2eid (path) | The received Pix's 32-character `endToEndId`, stored by WU with the `MTCN`. Format `[a-zA-Z0-9]{32}`. `MTCN` is never sent as `e2eid`, nor the WU idempotency key or the charge `txid` |
| MTCN (first refund) | id (path) | First refund for a payment: `id` = `MTCN` (16 letters). Format `[a-zA-Z0-9]{1,35}` |
| MTCN + 2-digit sequence (further refunds) | id (path) | Later refunds for the same payment (same `e2eid`): `MTCN01`, `MTCN02`, and so on (18 characters). The caller supplies the sequence number |
| payment.amount | valor (body, required) | The refund amount, not the original payment's amount. Always a decimal with exactly 2 places; sent as-is as a string, e.g. 7.50 → "7.50". No rounding, no minor-unit conversion. Format `\d{1,10}\.\d{2}` |
| UNMAPPED | natureza (body, optional) | `ORIGINAL` / `RETIRADA`; absent means `ORIGINAL`. Needs human decision |
| UNMAPPED | descricao (body, optional) | Message to the payer, max 140 chars. Needs human decision |
| currency (WU refund) | UNMAPPED | Pix is BRL-only; the devolução has no currency field |

### Response fields (`Devolucao` schema)

| WU field | PSP field | Notes |
|---|---|---|
| refund status | status | Translated with the status table below |
| (request values) | id, valor | Echoed request values; not mapped to new WU fields |
| UNMAPPED | rtrId | Needs human decision |
| UNMAPPED | horario.solicitacao | Needs human decision |
| UNMAPPED | horario.liquidacao | Needs human decision |
| UNMAPPED | motivo | Needs human decision |
| UNMAPPED | natureza (response, incl. MED_OPERACIONAL, MED_FRAUDE, MED_PIX_AUTOMATICO) | Needs human decision |

## Status mapping

| WU status | PSP status | Notes |
|---|---|---|
| NEW | EM_PROCESSAMENTO | Refund in processing |
| REFUNDED | DEVOLVIDO | Refund succeeded |
| REFUND_FAILED | NAO_REALIZADO | Refund failed; never `REFUNDED` or any success status |
| UNMAPPED | any other status | Never `REFUNDED` |

## Error mapping

Errors are `application/problem+json`, keyed by the `type` URI suffix.

| WU reason code | PSP error | Customer message | Notes |
|---|---|---|---|
| NOT_FOUND | PixDevolucaoNaoEncontrada (404, GET) | UNMAPPED | Refund not found for this `e2eid` + `id` |
| UNMAPPED | PixDevolucaoInvalida (400, PUT) | UNMAPPED | Covers invalid `valor`, total over the original Pix, `id` already used for this `e2eid`, or 90-day window passed. Generic decline `UNKNOWN` in code |
| UNMAPPED | NaoEncontrado (404) | UNMAPPED | Generic decline `UNKNOWN` in code |
| UNMAPPED | AcessoNegado (403) | UNMAPPED | Generic decline `UNKNOWN` in code |
| UNMAPPED | ServicoIndisponivel (503) | UNMAPPED | Whether 503 is retryable is a human decision. Generic decline `UNKNOWN` in code |
| UNKNOWN | any other error | UNMAPPED | Generic decline, never success |

## Webhook mapping

Source: Pix `listaPix` callback (`POST {webhookUrl}/pix`), refund nested in
`pix[].devolucoes[]`. BCB fires it only for final statuses (`DEVOLVIDO`,
`NAO_REALIZADO`) of a Pix linked to a `txid`.

| WU event | PSP event | Notes |
|---|---|---|
| UNMAPPED | refund reached DEVOLVIDO (callback) | WU template defines no events |
| UNMAPPED | refund reached NAO_REALIZADO (callback) | WU template defines no events |

## Not generated (WU refund service owns these)

- `balance` check: before each refund, WU checks the refund amount against the
  payment's `balance` (original amount minus earlier refunds); a refund over
  `balance` is not sent to Pix.
- Failed or unknown-outcome refund: first `GET /pix/{e2eid}/devolucao/{id}` with
  the same `e2eid` and `id`; do not resend or move to the next `MTCNnn` until the
  GET result is mapped.
- GET returns `PixDevolucaoNaoEncontrada` (`NOT_FOUND`): resend the `PUT` with the
  same `e2eid`, `id` and `valor`.
