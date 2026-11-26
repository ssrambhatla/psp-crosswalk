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
- WU refund fields (not in `inputs/wu-template.md`; confirmed in review):
  `MTCN` (16 letters only; match/correlating id), the received Pix's 32-character
  `endToEndId` (stored by WU with the `MTCN` in `processor ref id`),
  `payment.amount` (same amount field as the original payment; on a refund it
  holds the refund amount, as a decimal with exactly 2 places), `balance` (remaining refundable amount per payment), and the
  refund status (`NEW` / `REFUNDED` / `REFUND_FAILED`).

## ADDED Requirements

### Requirement: Field mapping — WU refund fields to Pix devolução request
The system SHALL map WU refund fields to the Pix devolução request as follows
and SHALL mark any field with no confirmed equivalent UNMAPPED.

- `processor ref id` (the stored `endToEndId`) maps to `e2eid` (path, `[a-zA-Z0-9]{32}`); `MTCN` never does.
- `MTCN` plus an optional 2-digit refund sequence maps to `id` (path, `[a-zA-Z0-9]{1,35}`).
- `payment.amount` (the refund amount) maps to `valor` (body, required, `\d{1,10}\.\d{2}`).
- `natureza`, `descricao` and currency are UNMAPPED.

#### Scenario: processor ref id maps to e2eid
- **WHEN** a WU refund is sent to Pix
- **THEN** `processor ref id` (the received Pix's 32-character `endToEndId`, stored by WU
  with the `MTCN`) is sent as the `e2eid` path parameter

#### Scenario: MTCN is never sent as e2eid
- **WHEN** the mapper builds `e2eid`
- **THEN** it never sends `MTCN` (16 chars), the WU idempotency key or the charge `txid`,
  because BCB requires `e2eid` to be the received Pix's `endToEndId` (`[a-zA-Z0-9]{32}`)

#### Scenario: Missing endToEndId blocks the refund
- **WHEN** `processor ref id` is empty for the `MTCN` being refunded
- **THEN** the refund is not sent to Pix and is recorded UNMAPPED for a human decision

#### Scenario: First refund id is MTCN
- **WHEN** the first refund for a payment is sent to Pix
- **THEN** `id` is `MTCN`

#### Scenario: Refund id fits the BCB id format
- **WHEN** `id` is built from `MTCN` (16 letters) with or without a 2-digit sequence
- **THEN** it is 16 or 18 letters and digits, within BCB's `[a-zA-Z0-9]{1,35}`

#### Scenario: Further refunds append a 2-digit sequence
- **WHEN** another refund is sent for the same payment (same `e2eid`)
- **THEN** `id` is `MTCN` followed by the next 2-digit sequence: `MTCN01`, `MTCN02`, and so on
- **AND** a refund past `MTCN99` is UNMAPPED — the scheme has no 3-digit form

#### Scenario: Failed refund is checked with GET first
- **WHEN** a refund request fails or its outcome is unknown (error, timeout, no response)
- **THEN** the system first calls `GET /pix/{e2eid}/devolucao/{id}` with the same `e2eid` and `id`
- **AND** it does not resend the refund or move to the next `MTCNnn` until the GET result is
  mapped with the status and error tables below

#### Scenario: Refund not found on GET is resent with the same id
- **WHEN** that GET returns `PixDevolucaoNaoEncontrada` (`NOT_FOUND`)
- **THEN** the refund is resent with `PUT /pix/{e2eid}/devolucao/{id}` using the same `e2eid`, `id` and `valor`

#### Scenario: Refund id is unique per e2eid
- **WHEN** a refund reuses an `id` already used for the same `e2eid`
- **THEN** Pix rejects it with `PixDevolucaoInvalida` (400), which the error mapping handles

#### Scenario: Refund amount maps to valor
- **WHEN** a WU refund is sent to Pix
- **THEN** `payment.amount` on the refund — the refund amount, not the original payment's
  amount — is sent as `valor`, a BRL string with exactly 2 decimals (e.g. "7.89")

#### Scenario: Decimal amount is sent as-is
- **WHEN** `payment.amount` is sent (always a decimal with exactly 2 places, e.g. 7.50)
- **THEN** `valor` is that value as a string ("7.50"), with no rounding or minor-unit conversion

#### Scenario: WU checks balance before each refund
- **WHEN** a refund is initiated for a payment
- **THEN** WU checks the refund amount against the payment's `balance`
  (original amount minus earlier refunds) before sending anything to Pix
- **AND** only a refund amount within `balance` is sent as `valor`

#### Scenario: Refund over balance is not sent
- **WHEN** the refund amount exceeds the payment's `balance`
- **THEN** the refund is not sent to Pix

#### Scenario: Pix still enforces the original amount
- **WHEN** Pix finds the refund plus all earlier refunds for the same `e2eid` exceeds the original Pix `valor`
- **THEN** Pix rejects it with `PixDevolucaoInvalida` (400), which the error mapping handles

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

- `EM_PROCESSAMENTO` maps to `NEW`.
- `DEVOLVIDO` maps to `REFUNDED` (the refund succeeded).
- `NAO_REALIZADO` maps to `REFUND_FAILED` (the refund failed).

#### Scenario: Refund in processing is new
- **WHEN** Pix reports a devolução as `EM_PROCESSAMENTO`
- **THEN** the WU status is `NEW`

#### Scenario: Refund returned is refunded
- **WHEN** Pix reports a devolução as `DEVOLVIDO`
- **THEN** the WU status is `REFUNDED` — the refund succeeded

#### Scenario: Refund not performed is refund failed
- **WHEN** Pix reports a devolução as `NAO_REALIZADO`
- **THEN** the WU status is `REFUND_FAILED` — the refund failed
- **AND** it never maps to `REFUNDED` or any success status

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
