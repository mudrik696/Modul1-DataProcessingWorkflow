# Technical Justification

## 1. Architecture Decision

**Architecture Decision:** a single re-runnable processing path (Kappa-style event-log replay), not separate batch and speed paths. The workflow is `payment-events.csv → processor → processed.csv → validator`, with validation gated by processor success.

**Idempotency Decision:** `event_id` is the key. The processor keeps the first row per `event_id`, sorts records by key, writes to a temporary file, and atomically replaces `processed.csv`. A rerun therefore converges to the same logical output.

**Reason & Trade-off:** the case has one periodic source and only needs safe duplicate handling and replay, so a second batch path would add operational cost without value. The single path is simpler to test and operate; its trade-off is dependence on a reliable key and atomic output, and the local file store still cannot coordinate concurrent writers.

## 2. Implementation Changes

**File:** `processor/process.py`

**Perubahan:** required columns are checked and empty `event_id` is rejected before writing; records are deduplicated by `event_id` with physical/duplicate/unique counts; rows are sorted by `event_id`; output is written through a temporary file and atomically replaced.

**Alasan:** duplicate input must not produce duplicate logical records, and a failed or interrupted run must not leave a half-written output that a later run could mistake for a complete result.

**File:** `compose.yaml`

**Perubahan:** `INPUT_PATH`, `OUTPUT_PATH`, and `FAIL_MODE` now use environment variables with safe defaults (`${VAR:-default}`).

**Alasan:** duplicate-input and failure-injection experiments can be run without editing the workflow definition, so the tests are reproducible and the default production path stays unchanged.

**File:** `diagrams/starter-workflow.puml` → `submission/architecture.puml`

**Perubahan:** the diagram now shows the `event_id` deduplication point, the temp-file/atomic-replace step, the validator dependency, the processor failure point, and the rerun/recovery path.

**Alasan:** the diagram must match the implemented workflow and serve as a blueprint for the acceptance criteria.

The validator already met the required checks, so `validator/validate.py` was not changed.

## 3. Failure & Recovery

**Failure:** setting `FAIL_MODE=1` stopped the processor with exit code 1 before it wrote output; the validator stayed in `Created` and did not run.

**Diagnosis:** the processor log reported the intentional failure, and `docker compose ps -a` showed `Exited (1)` for the processor and `Created` for the validator. The failure is configuration-level, while the workflow dependency correctly blocked validation of stale output.

**Recovery:** after resetting `FAIL_MODE=0`, the rerun produced 4 unique records and the validator reported `Validation passed: 4 logical records`; the output SHA-256 was `cd3447d7149a5c5b8a7061ee8301903ed6430722a7171ca1698576d17d110c7d` before and after recovery.
