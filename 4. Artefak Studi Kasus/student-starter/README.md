# Starter Artefak — Bagian 4 (Solusi)

Folder ini adalah starter project untuk **Bagian 4 — Tantangan Mandiri** yang
sudah diimplementasikan. Pipeline menerapkan satu jalur pemrosesan yang dapat
dijalankan ulang, dengan `event_id` sebagai idempotency key.

## Struktur

```text
student-starter/
├── compose.yaml
├── data/
│   ├── payment-events.csv
│   ├── payment-events-duplicate.csv
│   └── payment-events-invalid.csv
├── processor/
│   ├── Dockerfile
│   └── process.py
├── validator/
│   ├── Dockerfile
│   └── validate.py
├── diagrams/
│   └── starter-workflow.puml
└── output/                 # dibuat saat pipeline dijalankan
```

## Cara menjalankan

Jalankan dari folder ini:

```bash
# Normal
docker compose up --abort-on-container-failure --build

# Duplicate input
INPUT_PATH=/data/payment-events-duplicate.csv docker compose up --abort-on-container-failure

# Failure injection
FAIL_MODE=1 docker compose up --abort-on-container-failure

# Recovery
FAIL_MODE=0 docker compose up --abort-on-container-failure
```

Di PowerShell:

```powershell
$env:INPUT_PATH = '/data/payment-events-duplicate.csv'
docker compose up --abort-on-container-failure --build
```

Nilai default ada di `compose.yaml`:

- `INPUT_PATH=/data/payment-events.csv`
- `OUTPUT_PATH=/output/processed.csv`
- `FAIL_MODE=0`

## Keputusan desain

- **Satu jalur pemrosesan** (Kappa-style replay): tidak ada batch layer dan
  speed layer terpisah.
- **Idempotency key:** `event_id`.
- **Deduplikasi:** processor mempertahankan baris pertama untuk setiap
  `event_id`.
- **Output deterministik:** baris diurutkan berdasarkan `event_id`.
- **Penulisan atomik:** output ditulis ke temporary file lalu di-`replace`,
  sehingga kegagalan tidak meninggalkan output setengah jadi.
- **Dependency:** validator hanya berjalan setelah processor selesai sukses.

## Acceptance criteria

| AC | Bukti |
|---|---|
| AC-01 Successful processing | `evidence/E01-success.log`, `submission/evidence/E01-success.png` |
| AC-02 Duplicate handling | `evidence/E02-rerun.log`, `submission/evidence/E02-rerun.png` |
| AC-03 Validation | `validator-1 \| Validation passed: 4 logical records` |
| AC-04 Failure recovery | `evidence/E03-failure.log`, `evidence/E03-recovery.log` |
| AC-05 Rerun | Hash output run 1 dan rerun identik (`cd3447d7…`) |

## Dataset

- `payment-events.csv` — input normal (4 records, 4 unique `event_id`).
- `payment-events-duplicate.csv` — 5 records, 4 unique `event_id` (`P001` muncul
  dua kali).
- `payment-events-invalid.csv` — `amount` tidak numerik; processor menulis output,
  tetapi validator menolaknya (`VALIDATOR FAILURE: amount is not numeric`).

## Catatan

- Folder `output/` adalah hasil runtime; jangan memasukkan isinya ke submission
  sebagai source artefak.
- Jangan mengubah dataset yang disediakan.
- Log mentah ada di `evidence/`; gambar evidence untuk submission ada di
  `../submission/evidence/`.
