# Tasks

## 1. Approved refund mapping table

- [ ] 1.1 Write `inputs/pix-refund-mapping-approved.md` from the approved spec in the `inputs/wu-template.md` table shape (field, status, error and webhook tables, UNMAPPED rows included). Verify every mapping in `specs/pix-refund-mapping/spec.md` appears exactly once and the table has no mapping the spec lacks.
- [ ] 1.2 Add `test_read_refund_table` to `test_tools.py`. It reads the table with `tools.read_doc` and checks for `processor ref id`, `EM_PROCESSAMENTO`, `REFUND_FAILED` and `PixDevolucaoNaoEncontrada`. Verify `python test_tools.py` reports all tests passing.
- [ ] 1.3 Get the human sign-off on the table (the repo's human gate). Verify the approval is recorded on the PR before any Java is generated.

## 2. Generated refund mapper

- [ ] 2.1 Run `python agent.py --approved "Generate the Java Pix refund mapper (request fields, status, errors) plus a dependency-free test class with a main that exits non-zero on failure, from the approved table inputs/pix-refund-mapping-approved.md"`. Verify `outputs/` contains the `PixRefund*` mapper, enum and test `.java` files.
- [ ] 2.2 Compile and run the generated test: `javac -d /tmp/pix-refund outputs/PixRefund*.java && java -cp /tmp/pix-refund <TestClass>`. Verify it compiles cleanly and exits 0.
- [ ] 2.3 Check the generated Java against the approved table. `e2eid` comes from `processor ref id` (never `MTCN`). `id` is `MTCN`, then `MTCN01`, `MTCN02`. `valor` is `payment.amount` as-is. The 3 status rows and `PixDevolucaoNaoEncontrada`→`NOT_FOUND` are present. Unknown statuses never return `REFUNDED`, and unknown errors return the generic decline. If anything is wrong, re-run 2.1 with a corrected task text instead of hand-editing. Verify by recording the row-by-row check on the PR.
- [ ] 2.4 Update `README.md`: list the refund spec and approved table under Files, replace "Next change queued: Pix refund mapping" with the refund approved-mode command from 2.1, and note that the `balance` check and retry belong to WU's refund service. Verify the documented command matches the one run in 2.1.

## Workflow follow-up

- Archive the change after review: `openspec archive add-pix-refund-mapping-spec --yes`.
- Verify `openspec/specs/pix-refund-mapping/spec.md` exists and `openspec validate --specs` passes.
