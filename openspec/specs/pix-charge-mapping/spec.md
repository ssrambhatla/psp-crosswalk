# Pix Charge Mapping

## Purpose
Source of truth for the Brazil Pix charge (POST /v2/cob) processor mapping.
Derived from `outputs/pix-charge-mapping.md`, drafted by the PSP Crosswalk
agent and live-tested Nov 24, 2026 (personal Mac, gemini-3.5-flash) on the
Pix API sample, the ExamplePay reference mapping, and the WU template.

Guardrails (apply to every requirement below):
- Unknown fields, statuses, errors, or events are marked UNMAPPED for a
  human decision — never guessed, never mapped to success.
- Unknown errors map to a generic decline in generated code — never to success.
- A human approves these tables before any mapper code is generated from them.

## Requirements

### Requirement: Field mapping — WU payment fields to Pix charge fields
The system SHALL map WU payment fields to Pix charge request fields and
SHALL mark any field with no Pix equivalent UNMAPPED.

- `payment.amount` maps to `valor.original`.
- `payment.idempotency_key` maps to `txid` (26–35 chars).
- `payment.currency` is UNMAPPED — Pix is BRL-only.
- `payment.expires_at` maps to `calendario.expiracao` — HUMAN-REVIEW POINT
  (see scenario).
- `chave` is UNMAPPED — merchant routing config, a human decision.
- `infoAdicionais` is UNMAPPED.

#### Scenario: Amount maps to valor.original
- **WHEN** a WU payment is sent to Pix as a charge
- **THEN** `payment.amount` is sent as `valor.original`

#### Scenario: Idempotency key maps to txid
- **WHEN** a WU payment is sent to Pix as a charge
- **THEN** `payment.idempotency_key` is sent as `txid` (26–35 chars); txid IS
  the idempotency key

#### Scenario: Expiry maps to calendario.expiracao
- **WHEN** a WU payment is sent to Pix as a charge
- **THEN** `payment.expires_at` is sent as `calendario.expiracao`, which Pix
  defines as seconds from charge creation
- **AND** a human MUST confirm whether `payment.expires_at` is a timestamp or
  a number of seconds, and any conversion, before code is generated from this row

#### Scenario: Currency has no Pix field
- **WHEN** the mapper encounters `payment.currency`
- **THEN** it records UNMAPPED and generates no code for it until a human decides

#### Scenario: Receiver key is a human decision
- **WHEN** the mapper encounters `chave`
- **THEN** it records UNMAPPED — the receiver Pix key is merchant routing
  config, not a mappable field

### Requirement: Status mapping — WU payment statuses to Pix charge statuses
The system SHALL translate Pix charge statuses to WU payment statuses and
SHALL mark any status with no WU equivalent UNMAPPED.

- `ATIVA` maps to `PENDING`.
- `CONCLUIDA` maps to `AUTHORIZED` — HUMAN-REVIEW POINT: CONCLUIDA means
  paid, AUTHORIZED means not yet captured (see scenario).
- `DECLINED` is UNMAPPED.
- `REFUNDED` is UNMAPPED.
- `REMOVIDA_PELO_USUARIO_RECEBEDOR` is UNMAPPED — removals need a human call.
- `REMOVIDA_PELO_PSP` is UNMAPPED — removals need a human call.

#### Scenario: Active charge is pending
- **WHEN** Pix reports a charge as `ATIVA`
- **THEN** the WU status is `PENDING`

#### Scenario: Concluded charge needs a human call
- **WHEN** Pix reports a charge as `CONCLUIDA`
- **THEN** the mapping proposes `AUTHORIZED` AND flags it for human review,
  because CONCLUIDA means paid and AUTHORIZED means authorised-not-yet-captured
- **AND** the team MUST confirm AUTHORIZED, or add a SUCCEEDED/CAPTURED status
  to the WU template, before code is generated from this row

#### Scenario: Removal statuses stay unmapped
- **WHEN** Pix reports `REMOVIDA_PELO_USUARIO_RECEBEDOR` or `REMOVIDA_PELO_PSP`
- **THEN** the status is recorded UNMAPPED and no code is generated for it

### Requirement: Error mapping — Pix charge errors to WU reason codes
The system SHALL translate Pix charge errors to WU reason codes as follows,
SHALL include the customer message from the mapping, and SHALL map any
unknown error to a generic decline — never to success.

- `valor_invalido` (400) maps to `INVALID_AMOUNT`.
- `cob_nao_encontrada` (404) maps to `NOT_FOUND`.
- `txid_invalido` is UNMAPPED.
- `qr_code_expirado` is UNMAPPED.
- Any error not listed here maps to a generic decline, never to success.

#### Scenario: Invalid amount maps to INVALID_AMOUNT
- **WHEN** Pix returns `valor_invalido` (400)
- **THEN** the WU reason code is `INVALID_AMOUNT`

#### Scenario: Charge not found maps to NOT_FOUND
- **WHEN** Pix returns `cob_nao_encontrada` (404)
- **THEN** the WU reason code is `NOT_FOUND`

#### Scenario: Unknown error never succeeds
- **WHEN** Pix returns an error with no mapping row
- **THEN** the translator returns a generic decline and never a success

### Requirement: Webhook mapping — Pix charge events to WU events
The system SHALL map Pix charge webhook events to WU events. The Pix API
sample contains no webhooks, so every webhook row is UNMAPPED and no events
are invented.

#### Scenario: No webhooks in the source doc
- **WHEN** the source API doc defines no webhook events
- **THEN** the webhook table records all rows UNMAPPED and invents no events
