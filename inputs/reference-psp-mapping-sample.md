# Reference PSP mapping — SAMPLE (fictional PSP "ExamplePay")

## Field mapping

| WU field | ExamplePay field | Notes |
|---|---|---|
| payment.amount | amount.value | Minor units, 2 decimals |
| payment.currency | amount.currency | ISO 4217 |
| payment.idempotency_key | request_id | Unique per request |

## Status mapping

| WU status | ExamplePay status | Notes |
|---|---|---|
| AUTHORIZED | approved | |
| DECLINED | rejected | |
| PENDING | processing | |
| REFUNDED | refunded | |

## Error mapping

| WU reason code | ExamplePay error | Customer message | Notes |
|---|---|---|---|
| INVALID_AMOUNT | amount_invalid | The amount is invalid. | |
| NOT_FOUND | payment_not_found | We couldn't find this payment. | |
| UNKNOWN | unknown_error | Something went wrong. | Generic decline, never success |
