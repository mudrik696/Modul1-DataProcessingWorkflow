# Evidence Index

Semua file di bawah ini dihasilkan dari eksekusi nyata pada 11 Desember 2026
dengan Docker 28.4.0 dan Docker Compose v2.39.4.

## Environment and normal run

| Activity | Evidence | Purpose |
|---|---|---|
| 3.1 | `01-environment.txt` | Docker CLI, Compose, engine, and `config -q` baseline |
| 3.2 | `05-compose.log` | Service output of the normal pipeline run |
| 3.2 | `05-container-status.txt` | `docker compose ps -a` and combined logs |
| 3.2 | `05-processor.log` | Processor service log |
| 3.2 | `05-validator.log` | Validator service log |
| 3.2 | `02-normal-output.txt` | Normal output CSV and its SHA-256 |
| 3.5 | `05-compose-config.txt` | Effective Compose configuration |

## Idempotency

| Activity | Evidence | Purpose |
|---|---|---|
| 3.4 | `04-duplicate-run.log` | Duplicate input run 1 and rerun |
| 3.4 | `04-idempotency-test.txt` | 4 physical rows → 3 logical records; output and hash comparison |
| 3.4 | `04-duplicate-output-run1.csv` | Output of duplicate run 1 |
| 3.4 | `04-duplicate-output-run2.csv` | Output of duplicate rerun |
| 3.4 | `04-run-1-hash.txt` | SHA-256 of duplicate run 1 |
| 3.4 | `04-run-2-hash.txt` | SHA-256 of duplicate rerun |
| 3.4 | `04-processor-duplicate.log` | Processor log for the duplicate run |
| 3.4 | `04-validator-duplicate.log` | Validator log for the duplicate run |

## Failure and recovery

| Activity | Evidence | Purpose |
|---|---|---|
| 3.6 | `06-failure-intentional.log` | `FAIL_MODE=1` failure output |
| 3.6 | `06-failure-evidence.txt` | Container status, logs, and diagnosis |
| 3.6 | `06-failure-missing-input.log` | Additional missing-input failure evidence |
| 3.6 | `06-recovery.log` | Successful rerun after restoring `FAIL_MODE=0` |
| 3.6 | `06-recovery-evidence.txt` | Recovery log, output, and hash |
| 3.6 | `06-hash-run-2.txt` | Post-recovery SHA-256 |

## Evidence chain images

| ID | Image | Purpose |
|---|---|---|
| E01 | `submission/evidence/E01-environment.png` | Environment verification |
| E02 | `submission/evidence/E02-successful-run.png` | Successful pipeline and `Validation passed` |
| E03 | `submission/evidence/E03-workflow.png` | Input → processor → output → validator |
| E04 | `submission/evidence/E04-idempotency.png` | Duplicate input and rerun proof |
| E05 | `submission/evidence/E05-failure.png` | Failure injection and diagnosis |
| E06 | `submission/evidence/E06-recovery.png` | Recovery and validation after fix |

## Diagram rendering evidence

For each diagram, the `.puml` source and the rendered `.png`/`.svg` are kept in
`diagrams/`:

- `01-workflow-architecture.puml` → `.png`, `.svg`
- `02-cap-analysis.puml` → `.png`, `.svg`
- `03-lambda-vs-kappa.puml` → `.png`, `.svg`
- `04-idempotency-design.puml` → `.png`, `.svg`

## Note on screenshots

The terminal evidence images were rendered from the actual UTF-8 log captures
in this folder because the automated environment cannot take an interactive
desktop screenshot. The rendered images contain the real command output, not
hand-written text; the raw logs remain available for verification.
