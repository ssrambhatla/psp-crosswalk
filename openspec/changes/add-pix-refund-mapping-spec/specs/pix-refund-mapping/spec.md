# Spec Delta

## Purpose
Source of truth for the Brazil Pix refund (devolução) processor mapping:
`PUT /pix/{e2eid}/devolucao/{id}` (request) and `GET /pix/{e2eid}/devolucao/{id}` (query).
Derived from Banco Central do Brasil's official Pix API OpenAPI spec
(github.com/bacen/pix-api, `openapi.yaml` release 2.10.0, commit `55b60d7`;
devolução definitions unchanged in 2.11.0-rc1).

Guardrails (apply to every requirement below):
- Unknown fields, statuses, errors, or events are marked UNMAPPED for a
  human decision — never guessed, never mapped to success.
- Unknown errors map to a generic decline in generated code — never to success.
- A refund status that is unknown or not final never maps to `REFUNDED`.
- A human approves these tables before any mapper code is generated from them.
- WU refund field names are not defined in `inputs/wu-template.md`; WU-side
  fields below use descriptive names until a human confirms them.

## ADDED Requirements

### Requirement: Field mapping — WU refund fields to Pix devolução request
The system SHALL map WU refund fields to the Pix devolução request as follows
and SHALL mark any field with no confirmed equivalent UNMAPPED.

- Original payment id maps to `e2eid` (path, 32 alphanumeric chars).
- Refund amount maps to `valor` (body, required, BRL string `\d{1,10}\.\d{2}`).
- `id`, `natureza`, `descricao` and currency are UNMAPPED.

#### Scenario: Original payment id maps to e2eid
- **WHEN** a WU refund is sent to Pix
- **THEN** the original payment id is sent as the `e2eid` path parameter

#### Scenario: e2eid is the Pix endToEndId — HUMAN-REVIEW POINT
- **WHEN** the mapper resolves the original payment id
- **THEN** it uses the received Pix's `endToEndId` (32 alphanumeric chars, assigned by the Pix system)
- **AND** it never uses the WU idempotency key or the charge `txid`; the team MUST confirm
  where WU stores the `endToEndId` before code is generated from this row

#### Scenario: Refund amount maps to valor
- **WHEN** a WU refund is sent to Pix
- **THEN** the refund amount is sent as `valor`, a BRL string with exactly 2 decimals (e.g. "7.89")

#### Scenario: Partial refunds are capped by the original Pix
- **WHEN** the refund amount plus all earlier refunds for the same `e2eid` exceeds the original Pix `valor`
- **THEN** Pix rejects it with `PixDevolucaoInvalida` (400), which the error mapping handles

#### Scenario: Refund id is a human decision
- **WHEN** the mapper encounters the `id` path parameter
- **THEN** it records UNMAPPED — `id` is required, client-generated, 1–35 alphanumeric chars,
  unique per `e2eid`; which WU field supplies it (e.g. a refund idempotency key) is a human decision

#### Scenario: Optional request fields stay unmapped
- **WHEN** the mapper encounters `natureza` (`ORIGINAL` / `RETIRADA`; absent means `ORIGINAL`)
  or `descricao` (message to the payer, max 140 chars)
- **THEN** it records UNMAPPED and generates no code for it until a human decides

#### Scenario: Currency has no Pix field
- **WHEN** the mapper encounters a WU refund currency
- **THEN** it records UNMAPPED — Pix is BRL-only and the devolução has no currency field

### Requirement: Response field mapping — Pix devolução response to WU
The system SHALL read `status` from the Pix devolução response (`Devolucao`
schema) for the status mapping, and SHALL mark all other response fields
UNMAPPED until a human assigns them a WU field.

#### Scenario: Response-only fields stay unmapped
- **WHEN** a devolução response contains `rtrId`, `horario.solicitacao`, `horario.liquidacao`,
  `motivo`, or a `natureza` value (including `MED_OPERACIONAL`, `MED_FRAUDE`, `MED_PIX_AUTOMATICO`)
- **THEN** each is recorded UNMAPPED and no code is generated for it

#### Scenario: Echoed id and valor are not re-mapped
- **WHEN** a devolução response echoes `id` and `valor`
- **THEN** they are treated as the request values and not mapped to new WU fields

### Requirement: Status mapping — Pix devolução statuses to WU refund statuses
The system SHALL translate Pix devolução statuses to WU statuses as follows,
SHALL mark any status with no confirmed WU equivalent UNMAPPED, and SHALL
never map an unknown status to `REFUNDED`.

- `EM_PROCESSAMENTO` maps to `PENDING`.
- `DEVOLVIDO` maps to `REFUNDED` (see the HUMAN-REVIEW POINT below).
- `NAO_REALIZADO` is UNMAPPED.

#### Scenario: Refund in processing is pending
- **WHEN** Pix reports a devolução as `EM_PROCESSAMENTO`
- **THEN** the WU status is `PENDING`

#### Scenario: Refund returned is refunded — HUMAN-REVIEW POINT
- **WHEN** Pix reports a devolução as `DEVOLVIDO`
- **THEN** the mapping proposes `REFUNDED` AND flags it for human review, because Pix allows
  several partial refunds per payment and `DEVOLVIDO` means only this refund was returned,
  not that the whole payment was refunded

#### Scenario: Refund not performed stays unmapped
- **WHEN** Pix reports a devolução as `NAO_REALIZADO` (in the official status list, not in the change request)
- **THEN** the status is recorded UNMAPPED, no code is generated for it,
  and it never maps to `REFUNDED` or any success status

#### Scenario: Unknown refund status never succeeds
- **WHEN** Pix reports a devolução status with no mapping row
- **THEN** the status is recorded UNMAPPED and never maps to `REFUNDED`

### Requirement: Error mapping — Pix devolução errors to WU reason codes
The system SHALL translate Pix devolução errors (`application/problem+json`, keyed by
the `type` URI suffix) to WU reason codes as follows, and SHALL map any unknown error
to a generic decline — never to success.

- `PixDevolucaoNaoEncontrada` (404, GET) maps to `NOT_FOUND`.
- `PixDevolucaoInvalida` (400, PUT), `NaoEncontrado` (404), `AcessoNegado` (403)
  and `ServicoIndisponivel` (503) are UNMAPPED.

#### Scenario: Refund not found maps to NOT_FOUND
- **WHEN** Pix returns `PixDevolucaoNaoEncontrada` (404) for `GET /pix/{e2eid}/devolucao/{id}`
- **THEN** the WU reason code is `NOT_FOUND`

#### Scenario: Invalid refund request stays unmapped
- **WHEN** Pix returns `PixDevolucaoInvalida` (400) for `PUT /pix/{e2eid}/devolucao/{id}`
- **THEN** it is recorded UNMAPPED, because one error type covers four violations:
  `valor` breaks the schema, the refund total would exceed the original Pix,
  the `id` was already used for this `e2eid`, or the 90-day refund window has passed
- **AND** generated code treats it as a generic decline until a human maps it

#### Scenario: Generic API errors stay unmapped
- **WHEN** Pix returns `NaoEncontrado` (404), `AcessoNegado` (403) or `ServicoIndisponivel` (503)
- **THEN** each is recorded UNMAPPED; whether 503 is retryable is a human decision

#### Scenario: Unknown error never succeeds
- **WHEN** Pix returns an error with no mapping row
- **THEN** the translator returns a generic decline and never a success

### Requirement: Webhook mapping — Pix devolução events to WU events
The system SHALL treat the Pix `listaPix` callback (`POST {webhookUrl}/pix`) as the
refund event source. The WU template defines no events, so every WU event row is
UNMAPPED and no events are invented.

#### Scenario: Final refund statuses arrive by webhook
- **WHEN** a devolução for a Pix linked to a `txid` reaches `DEVOLVIDO` or `NAO_REALIZADO`
- **THEN** BCB requires the PSP to fire the callback, with the refund nested in `pix[].devolucoes[]`
- **AND** the WU event for it is recorded UNMAPPED

#### Scenario: Pending refunds are not assumed to arrive by webhook
- **WHEN** a devolução is `EM_PROCESSAMENTO`, or its Pix has no `txid`
- **THEN** the system does not depend on a webhook, because BCB requires the callback
  only for final statuses of Pix linked to a `txid`; the status is read with
  `GET /pix/{e2eid}/devolucao/{id}`
