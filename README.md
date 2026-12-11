# Praktikum Data Processing Workflow — Modul 1

Repositori hasil pengerjaan **Modul 1: Pengenalan Data Processing Workflow**
(Bagian 3 — Eksperimen & Analisis dan Bagian 4 — Tantangan Mandiri).

## Mulai dari sini

- **Dokumentasi lengkap:** [`DOKUMENTASI-MODUL-1.md`](DOKUMENTASI-MODUL-1.md)
- **Laporan eksperimen Bagian 3:** [`3. Artefak Praktikum/docs/experiment-report.md`](3.%20Artefak%20Praktikum/docs/experiment-report.md)
- **Technical justification Bagian 4:** [`4. Artefak Studi Kasus/submission/technical-justification.md`](4.%20Artefak%20Studi%20Kasus/submission/technical-justification.md)

## Submission

```text
3. Artefak Praktikum/submission/
├── evidence/          # E01–E06 (PNG)
├── diagrams/          # 4 diagram PlantUML
└── experiment-report.md

4. Artefak Studi Kasus/submission/
├── architecture.puml
├── architecture.png
├── changed-files/
├── evidence/          # E01–E03 (PNG)
└── technical-justification.md
```

## Ringkasan hasil

- Pipeline Bagian 3 berjalan dengan Docker Compose dan menghasilkan
  `Validation passed` (3 logical records).
- Duplicate input `1001, 1002, 1001, 1003` menghasilkan 3 logical record;
  rerun menghasilkan hash yang identik.
- `FAIL_MODE=1` berhasil menggagalkan processor dan memblokir validator;
  setelah `FAIL_MODE=0`, pipeline pulih dan validation kembali lulus.
- Solusi Bagian 4 memakai `event_id` sebagai idempotency key, deduplikasi di
  processor, output deterministik, dan penulisan atomik.
- Duplicate input Bagian 4 (5 baris) menghasilkan 4 logical record; rerun
  menghasilkan hash yang identik.

## Menjalankan ulang

Lihat bagian **6. Cara Menjalankan Ulang** pada
[`DOKUMENTASI-MODUL-1.md`](DOKUMENTASI-MODUL-1.md).
