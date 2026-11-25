# Pix Charge API — SAMPLE (abridged, for testing the assistant)

Field names follow the public Pix API. Error names below are illustrative —
confirm against Banco Central do Brasil's official Pix API docs before use.

Create a Pix charge (POST /v2/cob). A charge is a request for payment.

## Request fields

| Field | Required | Description |
|---|---|---|
| calendario.expiracao | yes | Expiry in seconds from creation (e.g. 3600) |
| valor.original | yes | Amount in BRL, 2 decimals, e.g. "10.00" |
| chave | yes | Receiver Pix key: CPF, CNPJ, email, phone or EVP |
| txid | yes | Transaction ID, 26-35 chars, unique per charge |
| infoAdicionais | no | Extra name/value pairs shown to the payer |

## Statuses

| Status | Meaning |
|---|---|
| ATIVA | Charge created, awaiting payment |
| CONCLUIDA | Charge paid |
| REMOVIDA_PELO_USUARIO_RECEBEDOR | Removed by the receiver |
| REMOVIDA_PELO_PSP | Removed by the PSP |

## Errors (examples, illustrative)

| HTTP | Error | Meaning |
|---|---|---|
| 400 | valor_invalido | Amount invalid |
| 400 | txid_invalido | txid invalid or already used |
| 404 | cob_nao_encontrada | Charge not found |
| 400 | qr_code_expirado | QR code expired |
