# DPW Modul 1 — Lab Artifacts

Paket ini mendukung **Bagian 3 — Eksperimen & Analisis**.

## Jalur Implementasi

- Docker + Docker Compose
- Python 3.12 Alpine
- Python standard library
- CSV
- Local bind-mounted filesystem

## Quick Start

```bash
docker compose config -q
docker compose up --abort-on-container-failure
docker compose ps
docker compose logs
```

## Failure Injection

Edit `compose.yaml`:

```yaml
FAIL_MODE: "1"
```

Kemudian jalankan kembali:

```bash
docker compose up --abort-on-container-failure
```

Kembalikan `FAIL_MODE` menjadi `"0"` setelah eksperimen.

## Duplicate Event Test

Ubah:

```yaml
INPUT_PATH: "/data/input-duplicate.csv"
```

Jalankan workflow. Processor harus menghasilkan 3 logical records dari 4 input rows.

## Cleanup

```bash
docker compose down
```

Jangan gunakan `docker system prune -a` untuk praktikum ini karena tidak diperlukan.


## Diagram Source

Diagram architecture is provided as PlantUML source in `diagrams/*.puml`.
For evidence and Word/PDF conversion, render the `.puml` files to SVG or PNG
using a PlantUML-compatible renderer. Keep the `.puml` source together with
the rendered image so the evidence remains reproducible.
