# Experiment Report — Modul 1

> Semua angka pada laporan ini berasal dari eksekusi nyata dengan Docker Compose
> pada 11 Desember 2026. Log mentah tersedia di `evidence/`; tangkapan layar
> tersedia di `submission/evidence/` dan `screenshot/`.

## 1. Architecture Decision

### CAP
- **Scenario:** payment events arrive continuously and the accepted payment state must remain correct when a component is retried or when communication is interrupted.
- **Decision:** prefer **consistency** for accepted payment state during a partition. It is safer to make a write temporarily unavailable than to accept two conflicting payment states.
- **Trade-off:** availability can fall during a partition, but reconciliation and `event_id` deduplication prevent double settlement.
- **Recovery implication:** replay from the durable event source and deduplicate by `event_id` before writing the final output.

### Lambda vs Kappa
- **Decision:** Kappa-style, single event-log processing path.
- **Workload rationale:** the case has one periodic source and needs low-latency processing plus safe replay, not two independently maintained batch and speed paths.
- **Reprocessing rationale:** historical events can be replayed through the same processor; the same logical input therefore produces the same logical output.
- **Operational trade-off:** the event log and replay controls must be reliable. Lambda provides a dedicated batch path, but that path costs more to operate and adds a second code path to keep consistent.

## 2. Idempotency Analysis

- **Idempotency key:** `event_id`.
- **Duplicate handling:** the processor keeps the first row for each `event_id`; later rows with the same key are counted as duplicates and skipped.
- **Output strategy:** rows are sorted by `event_id`, written to a temporary file in the output directory, and then moved over `output/processed.csv` atomically with `Path.replace()`.
- **Why this works:** a rerun recomputes the same logical rows from the same input and replaces the previous output rather than appending to it. There is no duplicate side effect.

### Normal input
- Input: `data/input.csv`, 3 data rows, 3 unique `event_id` values (`1001`, `1002`, `1003`).
- Processor: `Unique records: 3`.
- Validator: `Validation passed`, `Validated logical records: 3`.
- Output SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`.

### Duplicate input
- Input: `data/input-duplicate.csv`, 4 data rows: `1001`, `1002`, `1001`, `1003`.
- Unique keys: 3 (`1001`, `1002`, `1003`).
- Processor: `Unique records: 3`.
- Validator: `Validation passed`, `Validated logical records: 3`.
- Evidence: `04-idempotency-test.txt`, `submission/evidence/E04-idempotency.png`.

### Rerun
- Duplicate run 1 SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`
- Duplicate run 2 SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`
- Result: the hashes are identical; rerunning the pipeline with the same input does not create a duplicate logical effect.

### Analysis questions
1. **Why can `event_id` be used as an idempotency key?** Because it identifies the same real business event across retries and redeliveries. Processing the same key again describes the same logical record, so the processor can keep one row per key instead of appending another row.
2. **Why must duplicate input not create a duplicate effect?** A duplicate row represents the same transaction, not a new transaction. If it were appended, the output would over-count payments and could trigger duplicate settlement or incorrect aggregation.
3. **Is an identical output hash alone enough to prove idempotency?** No. An identical hash proves that the observed output did not change in that rerun, but it does not prove the mechanism is safe for concurrent writers, partial writes, or a different retry order. It must be combined with the deduplication rule, the atomic write strategy, and validation.

## 3. Failure Diagnosis

### Failure injection
- Change: set `FAIL_MODE: "1"` in `compose.yaml`; no processor or validator source code was changed.
- Command: `docker compose up --abort-on-container-failure`.
- Symptom: the processor exited with code `1`; `docker compose ps -a` showed the validator in state `Created` (it never ran).
- Log: `RuntimeError: Intentional failure injection: FAIL_MODE=1`.

### Diagnosis
- **Layer:** configuration, not environment or application logic. The application correctly reported the deliberately injected value; the configuration supplied `FAIL_MODE=1`.
- **Why validation did not run:** `depends_on.processor.condition: service_completed_successfully` blocks the validator when the processor exits unsuccessfully.
- **Why this is desirable:** the stale or previous output is never validated as if it belonged to the failed run, so downstream consumers do not receive a false “passed” result.

### Recovery
- Change: restore `FAIL_MODE: "0"` and rerun `docker compose up --abort-on-container-failure`.
- Result: processor completed with 3 unique records, validator returned `Validation passed` and `Validated logical records: 3`.
- Post-recovery SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`.
- No processor or validator code change was required because the failure was simulated by configuration.

### Evidence chain (E01–E06)

| Evidence | Action | Observation | Conclusion |
|---|---|---|---|
| **E01 — Environment** | Ran `docker --version`, `docker compose version`, `docker info`, `docker compose config -q`. | Docker 28.4.0, Compose v2.39.4, engine reachable, config valid. | The local container environment is ready. |
| **E02 — Successful pipeline** | Ran the normal workflow with `input.csv`. | Processor produced 3 unique records; validator reported `Validation passed`. | The happy path works and the output is valid. |
| **E03 — Workflow** | Inspected `compose.yaml`, `process.py`, `validate.py`, and the architecture diagram. | Input → processor → output → validator; validator depends on successful processor completion. | The dependency protects downstream validation from stale or partial output. |
| **E04 — Idempotency** | Ran `input-duplicate.csv` twice. | 4 physical rows → 3 logical records; hashes identical on rerun. | Duplicate `event_id` does not create a duplicate logical record. |
| **E05 — Failure** | Set `FAIL_MODE=1` and ran the workflow. | Processor exited `1`; validator remained `Created`; runtime error cited `FAIL_MODE=1`. | Failure was injected at the configuration layer and correctly blocked validation. |
| **E06 — Recovery** | Restored `FAIL_MODE=0` and reran. | Processor and validator exited `0`; `Validation passed`; output hash unchanged. | The pipeline recovered and reproduced the correct logical output. |

## 4. Technical Reflection

1. The most important design choice was to make `event_id` the single logical identity of a payment event. Without that key, a retry cannot distinguish “the same event again” from “a second, legitimate payment”.
2. A deterministic write is not enough on its own; the combination of deduplication, stable ordering, and atomic replacement is what makes reruns safe and reproducible.
3. Separating the processor and validator made the failure boundary observable. When the processor failed, the validator did not run, so a stale output could not be mistaken for a successful run.
4. The configuration-driven `FAIL_MODE` experiment is a useful operational lesson: a failure can be reproduced without modifying application code, and recovery can be verified by the same observable contract (`Validation passed`).
5. The local lab does not coordinate concurrent writers or multiple machines. A production version would need a durable shared idempotency store or a uniqueness constraint at the storage layer, plus monitoring for duplicate and late events.

## 5. Reproducible Commands

```bash
cd "3. Artefak Praktikum"

# Normal run
docker compose up --abort-on-container-failure

# Duplicate run: change INPUT_PATH in compose.yaml to /data/input-duplicate.csv
docker compose up --abort-on-container-failure
sha256sum output/processed.csv

# Failure injection: change FAIL_MODE to "1"
docker compose up --abort-on-container-failure
docker compose logs

# Recovery: change FAIL_MODE back to "0"
docker compose up --abort-on-container-failure
```

## 6. Diagram Reproducibility

The canonical sources are `diagrams/01-workflow-architecture.puml`,
`02-cap-analysis.puml`, `03-lambda-vs-kappa.puml`, and
`04-idempotency-design.puml`. Rendered PNG/SVG files are kept next to the
sources so the evidence can be reproduced:

```bash
java -jar plantuml.jar -charset UTF-8 -tpng diagrams/*.puml
java -jar plantuml.jar -charset UTF-8 -tsvg diagrams/*.puml
```
