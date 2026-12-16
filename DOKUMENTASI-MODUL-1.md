# Dokumentasi Modul 1 — Pengenalan Data Processing Workflow

Dokumen ini merangkum pengerjaan **Bagian 3 (Eksperimen & Analisis)** dan
**Bagian 4 (Tantangan Mandiri)** pada `Modul 1.pdf`, termasuk keputusan
arsitektur, implementasi, bukti eksekusi, jawaban checkpoint, dan cara
mereproduksi hasil.

**Status:** seluruh task Bagian 3 dan Bagian 4 selesai dan dijalankan dengan
Docker Compose. Evidence berasal dari eksekusi nyata pada 11 Desember 2026.

---

## 1. Ringkasan Artefak

| Lokasi | Isi |
|---|---|
| `3. Artefak Praktikum/submission/` | `experiment-report.md`, `diagrams/*.puml`, `evidence/E01–E06.png` |
| `3. Artefak Praktikum/evidence/` | Log mentah, output CSV, hash, index evidence |
| `3. Artefak Praktikum/diagrams/` | Source PlantUML + hasil render PNG/SVG |
| `4. Artefak Studi Kasus/submission/` | `architecture.puml`, `architecture.png`, `changed-files/`, `evidence/E01–E03.png`, `technical-justification.md` |
| `4. Artefak Studi Kasus/student-starter/` | Implementasi pipeline + log mentah di `evidence/` |
| `screenshot/` | Galeri evidence M1 dan M4 (PNG) + transcript UTF-8 |

Evidence gambar terminal dibuat dari **log UTF-8 hasil eksekusi nyata** yang
dirender menjadi PNG. Log mentah tetap disimpan agar dapat diverifikasi.

---

## 2. Environment

Perangkat yang digunakan:

| Komponen | Versi / Status |
|---|---|
| Docker CLI | 28.4.0 |
| Docker Compose | v2.39.4-desktop.1 |
| Docker Engine | 28.4.0 (READY) |
| Python (host, untuk render bukti) | 3.10.11 |
| PlantUML | 1.2024.7 + Graphviz 2.44.1 |
| OS | Windows (PowerShell) |

Verifikasi yang dijalankan:

```powershell
docker --version
docker compose version
docker info
docker compose config -q
```

Hasil: `docker compose config -q` selesai tanpa error. Detail ada di
`3. Artefak Praktikum/evidence/01-environment.txt` dan
`screenshot/M1-E01-environment.png`.

---

## 3. Bagian 3 — Eksperimen & Analisis

### 3.1 Verifikasi Environment

**Action:** menjalankan `docker --version`, `docker compose version`,
`docker info`, dan `docker compose config -q` pada folder praktikum.

**Observation:** Docker CLI, Compose, dan engine dapat diakses; konfigurasi
Compose valid.

**Conclusion:** environment siap untuk menjalankan pipeline. Status:
`Docker Environment = READY`.

### 3.2 Menjalankan Pipeline

**Command:**

```bash
docker compose up --abort-on-container-failure
```

**Hasil:**

```text
processor-1  | Input: /data/input.csv
processor-1  | Unique records: 3
processor-1  | Output: /output/processed.csv
processor-1 exited with code 0
validator-1  | Validation passed
validator-1  | Validated logical records: 3
validator-1 exited with code 0
```

Jawaban pertanyaan singkat:

- Service yang membaca dan memproses data: **`processor`** (`processor/process.py`).
- File output: **`output/processed.csv`**.
- Service yang memvalidasi output: **`validator`** (`validator/validate.py`).
- Urutan: **processor → validator**.

**Mengapa validator tidak boleh memvalidasi output sebelum processor selesai
sukses?** Karena output bisa belum ada, masih parsial, atau merupakan hasil run
lama. Validasi sebelum processor sukses akan memberi status “lulus” pada data
yang bukan hasil run saat ini, sehingga melanggar makna validation gate.

### 3.3 Eksplorasi Workflow

| Pertanyaan | Jawaban |
|---|---|
| A. File lokal yang menjadi input processor? | `data/input.csv`, di-mount ke `/data/input.csv` (read-only). |
| B. File yang dihasilkan processor? | `output/processed.csv` (ditulis atomik melalui temporary file). |
| C. Apa yang harus terjadi pada processor sebelum validator berjalan? | Processor harus selesai dengan exit code `0`; Compose memakai `depends_on` dengan `condition: service_completed_successfully`. |

Alur: **Input → Processor → Output → Validator**. Diagram source:
`diagrams/01-workflow-architecture.puml`; hasil render:
`diagrams/01-workflow-architecture.png`.

### 3.4 CAP & Lambda vs Kappa Challenge

**Challenge A — CAP.** Ketika terjadi network partition, sistem harus memilih
apakah tetap **consistent** dengan menolak sebagian write, atau tetap
**available** dengan menerima write yang berpotensi konflik. Untuk transaksi
pembayaran, consistency lebih penting karena dua state pembayaran yang saling
bertentangan lebih berbahaya daripada write yang sementara tidak tersedia.

**Challenge B — Lambda.**

- **Keuntungan:** dapat melayani kebutuhan batch/historis dan near-real-time
  secara bersamaan melalui batch layer dan speed layer.
- **Biaya/kompleksitas:** dua jalur pemrosesan harus dipelihara dan dijaga agar
  hasilnya konsisten, sehingga biaya operasional dan risiko divergensi lebih
  tinggi.

**Challenge C — Kappa.**

- **Keuntungan:** hanya satu jalur streaming; arsitektur lebih sederhana karena
  tidak perlu memelihara batch layer terpisah.
- **Keterbatasan:** sangat bergantung pada event log yang andal, strategi replay,
  dan pengelolaan event; reprocessing historis membebani jalur streaming.

**Challenge D — Architecture Decision.**

Pilihan: **Kappa**.

Alasan: kasus ini menggunakan satu sumber event periodik dan membutuhkan replay
yang aman, sehingga satu jalur yang dapat dijalankan ulang lebih sederhana
daripada dua jalur. Trade-off-nya adalah correctness bergantung pada event log,
idempotency key, dan kemampuan replay yang terkontrol.

### 3.5 Idempotency Experiment

**Prediksi sebelum melihat hasil:** input duplicate memiliki 4 baris data
(`1001`, `1002`, `1001`, `1003`), sehingga output seharusnya berisi **3 logical
record** unik: `1001`, `1002`, `1003`.

**Eksperimen A — normal input**

- Input: `data/input.csv` (3 baris).
- Output: 3 record; validator: `Validation passed`, 3 logical records.
- SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`.

**Eksperimen B — duplicate input**

- Input: `data/input-duplicate.csv` (4 baris data, 3 `event_id` unik).
- Output: 3 record (`1001`, `1002`, `1003`); tidak ada `event_id` ganda.
- Validator: `Validation passed`, 3 logical records.

**Eksperimen C — rerun**

- Run 1 SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`
- Run 2 SHA-256: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`
- Hasil: hash identik; rerun tidak menghasilkan duplicate effect.

**Pertanyaan analisis:**

1. **Mengapa `event_id` dapat menjadi idempotency key?** Karena `event_id`
   mengidentifikasi satu kejadian bisnis yang sama. Retry atau pengiriman ulang
   dengan `event_id` yang sama merujuk pada record logis yang sama, sehingga
   processor dapat mempertahankan satu record per key.
2. **Mengapa duplicate input tidak boleh menghasilkan duplicate effect?**
   Duplikat adalah transaksi yang sama, bukan transaksi baru. Jika ditambahkan,
   output akan over-count dan dapat memicu settlement atau agregasi yang salah.
3. **Apakah hash output yang sama sendirian cukup membuktikan idempotency?**
   Tidak. Hash yang sama hanya membuktikan output pengamatan tersebut tidak
   berubah. Idempotency juga membutuhkan aturan deduplikasi, penulisan atomik,
   dan perilaku yang aman terhadap retry, partial write, serta concurrency.

### 3.6 Failure Injection

**Step 1 — Break:** ubah `FAIL_MODE: "0"` menjadi `FAIL_MODE: "1"` pada
`compose.yaml`.

**Step 2 — Run:** `docker compose up --abort-on-container-failure`.

**Step 3 — Observe:**

```text
processor-1  | Traceback (most recent call last):
processor-1  |   File "/processor/process.py", line 13, in <module>
processor-1  |     raise RuntimeError("Intentional failure injection: FAIL_MODE=1")
processor-1  | RuntimeError: Intentional failure injection: FAIL_MODE=1
```

`docker compose ps -a` menunjukkan processor `Exited (1)` dan validator
`Created` (tidak pernah berjalan).

**Step 4 — Diagnose:**

- Layer: **Configuration**. Nilai `FAIL_MODE=1` sengaja diberikan melalui
  konfigurasi; kode aplikasi bekerja sesuai instruksi.
- Bukti: pesan `RuntimeError` menyebut `FAIL_MODE=1`; validator tidak berjalan
  karena dependency `service_completed_successfully` tidak terpenuhi.

**Step 5 — Fix:** kembalikan `FAIL_MODE: "0"`; tidak mengubah kode processor
maupun validator.

**Step 6 — Prove:** jalankan ulang. Hasil: processor sukses (3 unique records),
validator `Validation passed` (3 logical records), dan hash output kembali
`dc0a81…2790`.

### 3.7 Evidence Chain

| ID | Action | Observation | Conclusion |
|---|---|---|---|
| **E01 — Environment** | Verifikasi Docker CLI, Compose, engine, `config -q`. | Semua tersedia; config valid. | Environment READY. |
| **E02 — Successful Pipeline** | Menjalankan `input.csv`. | 3 record; `Validation passed`. | Pipeline normal berhasil. |
| **E03 — Workflow** | Membaca Compose, processor, validator, diagram. | Input → processor → output → validator; dependency jelas. | Validator aman dari output stale/parsial. |
| **E04 — Idempotency** | Menjalankan `input-duplicate.csv` dua kali. | 4 baris → 3 record; hash identik. | Duplicate `event_id` tidak menghasilkan duplicate logical record. |
| **E05 — Failure** | `FAIL_MODE=1`. | Processor exit 1; validator tidak berjalan. | Failure berhasil diinjeksi dan terdeteksi. |
| **E06 — Recovery** | `FAIL_MODE=0`, rerun. | Processor dan validator sukses; `Validation passed`. | Pipeline pulih dan output benar. |

### 3.8 Final Checkpoint

1. **Mengapa processor dan validator dipisahkan?** Agar tanggung jawab jelas:
   processor mengubah data, validator memeriksa kontrak output. Pemisahan ini
   membuat kegagalan mudah diisolasi dan mencegah validasi dilakukan oleh pihak
   yang menghasilkan data.
2. **Mengapa validator menunggu processor selesai dengan sukses?** Karena
   validator harus memeriksa output final dari run saat ini, bukan output lama
   atau output yang belum lengkap.
3. **Apa fungsi `event_id`?** Sebagai identitas logis dan idempotency key untuk
   mencegah satu event diproses menjadi lebih dari satu record.
4. **Apa yang terjadi ketika `event_id` yang sama muncul dua kali?** Processor
   mempertahankan baris pertama dan mengabaikan duplikat; output tetap satu
   record untuk key tersebut.
5. **Apa trade-off utama CAP saat partition?** Memilih consistency berarti
   sebagian request bisa gagal/tidak tersedia; memilih availability berarti
   berisiko mengembalikan atau menerima state yang tidak konsisten.
6. **Satu trade-off Lambda dan satu trade-off Kappa.** Lambda: fleksibel untuk
   batch dan real-time, tetapi kompleks karena dua jalur. Kappa: lebih sederhana,
   tetapi bergantung pada event log dan replay yang andal.
7. **Saat `FAIL_MODE=1`, layer apa yang gagal dan apa buktinya?** Layer
   configuration; buktinya processor exit 1 dengan `RuntimeError: Intentional
   failure injection: FAIL_MODE=1`, sedangkan validator tetap `Created`.
8. **Bagaimana membuktikan pipeline sudah pulih?** Setelah `FAIL_MODE=0`,
   processor exit 0, validator mencetak `Validation passed`, jumlah logical
   record benar, dan hash output kembali sama.

### 3.9 Artefak Bagian 3

```text
3. Artefak Praktikum/submission/
├── evidence/
│   ├── E01-environment.png
│   ├── E02-successful-run.png
│   ├── E03-workflow.png
│   ├── E04-idempotency.png
│   ├── E05-failure.png
│   └── E06-recovery.png
├── diagrams/
│   ├── 01-workflow-architecture.puml
│   ├── 02-cap-analysis.puml
│   ├── 03-lambda-vs-kappa.puml
│   └── 04-idempotency-design.puml
└── experiment-report.md
```

### 3.10 Definition of Done Bagian 3

- [x] Environment berhasil diverifikasi.
- [x] Pipeline berhasil dijalankan.
- [x] Workflow processor → validator dapat dijelaskan.
- [x] CAP dan Lambda vs Kappa dianalisis berdasarkan trade-off.
- [x] Duplicate `event_id` berhasil diuji.
- [x] Idempotency dibuktikan melalui observation dan rerun.
- [x] Failure berhasil di-inject.
- [x] Failure dapat didiagnosis berdasarkan evidence.
- [x] Pipeline berhasil dipulihkan.
- [x] `Validation passed` terbukti setelah recovery.
- [x] Evidence chain lengkap.
- [x] Checkpoint dijawab.

---

## 4. Bagian 4 — Tantangan Mandiri

### 4.1 Problem → Requirement → Technical Problem

**Problem:** file transaksi dapat dikirim ulang, dan satu `event_id` dapat
muncul lebih dari sekali dalam input. Pipeline lokal yang menulis langsung ke
output berisiko menghasilkan duplicate logical record atau output parsial.

**Requirement:**

1. Satu `event_id` hanya menghasilkan satu logical record.
2. Rerun dengan input yang sama tidak menghasilkan duplicate effect.
3. Output harus tetap melalui validation.
4. Failure harus dapat diperbaiki dan dijalankan kembali.
5. Solusi tetap berjalan pada local container-based environment.

**Technical problem:**

- Di mana deduplikasi dilakukan? → di processor, sebelum output ditulis.
- Bagaimana membuat output stabil? → urutkan berdasarkan `event_id`.
- Bagaimana membuat rerun aman? → tulis ke temporary file lalu replace atomik.
- Bagaimana mencegah validasi output stale? → validator bergantung pada
  keberhasilan processor.
- Bagaimana menguji failure/recovery? → `FAIL_MODE` yang dapat di-override.

### 4.2 Architecture Decision

**Architecture Decision:** satu jalur pemrosesan yang dapat dijalankan ulang
(Kappa-style event-log replay), bukan pemisahan batch path dan speed path.
Workflow: `payment-events.csv → processor → processed.csv → validator`, dengan
validator hanya berjalan setelah processor sukses.

**Idempotency Decision:** `event_id` adalah key. Processor mempertahankan baris
pertama per `event_id`, mengurutkan record, menulis ke temporary file, lalu
mengganti `processed.csv` secara atomik.

**Reason & Trade-off:** kasus ini memiliki satu sumber periodik dan hanya
membutuhkan penanganan duplikat serta replay yang aman, sehingga jalur batch
kedua akan menambah biaya operasional tanpa manfaat. Jalur tunggal lebih
sederhana diuji dan dioperasikan; trade-off-nya adalah ketergantungan pada key
yang andal dan output atomik, serta keterbatasan koordinasi concurrent writer
pada penyimpanan file lokal.

> Keputusan lengkap juga ada di
> `4. Artefak Studi Kasus/submission/technical-justification.md`.

### 4.3 Desain Pipeline

Diagram wajib menggunakan PlantUML dan menunjukkan source → processing →
output/storage → validation, dependency, lokasi idempotency, failure point, dan
arah rerun/recovery.

- Source: `4. Artefak Studi Kasus/submission/architecture.puml`
- Render: `4. Artefak Studi Kasus/submission/architecture.png`

Diagram menunjukkan:

- `payment-events.csv` (normal/duplicate) → processor;
- processor menulis `processed.csv` melalui temporary file + atomic replace;
- validator membaca output dan bergantung pada `service_completed_successfully`;
- idempotency key `event_id` dan deduplikasi di processor;
- failure point `FAIL_MODE=1` atau input tidak terbaca;
- panah rerun/recovery kembali ke source dengan `FAIL_MODE=0`.

### 4.4 Implementasi Solusi

Perubahan minimum yang dilakukan:

| File | Perubahan | Alasan |
|---|---|---|
| `processor/process.py` | Validasi kolom wajib dan `event_id` kosong; deduplikasi dengan hitungan physical/duplicate/unique; sort by `event_id`; tulis temporary file lalu `Path.replace()` | Memenuhi AC-02 dan AC-05; mencegah output parsial dan membuat output deterministik |
| `compose.yaml` | `INPUT_PATH`, `OUTPUT_PATH`, `FAIL_MODE` memakai `${VAR:-default}` | Memungkinkan pengujian duplicate dan failure tanpa mengedit workflow definition |
| `diagrams/starter-workflow.puml` | Menyesuaikan diagram dengan keputusan arsitektur | Blueprint harus sesuai implementasi |
| `validator/validate.py` | Tidak diubah | Sudah memenuhi requirement validasi |

**Acceptance criteria:**

| AC | Status | Bukti |
|---|---|---|
| AC-01 Successful processing | Lulus | `E01-success.png`; processor 4 unique, validator `Validation passed: 4 logical records` |
| AC-02 Duplicate handling | Lulus | `E02-rerun.png`; 5 baris → 4 unique record |
| AC-03 Validation | Lulus | Validator berjalan setelah processor dan menolak data invalid (`E04-invalid-validation.log`) |
| AC-04 Failure recovery | Lulus | `E03-recovery.png`; `FAIL_MODE=1` gagal, lalu `FAIL_MODE=0` pulih |
| AC-05 Rerun | Lulus | Hash run 1 dan rerun identik: `cd3447d7…` |

### 4.5 Pembuktian Bagian 4

**E01 — Successful Run**

```text
processor-1  | Processor completed: physical_rows=4 duplicate_rows=0 unique_event_ids=4
processor-1  | Output written atomically: /output/processed.csv
processor-1 exited with code 0
validator-1  | Validation passed: 4 logical records
validator-1 exited with code 0
```

**E02 — Duplicate & Rerun**

- Input duplicate: 5 baris data, 4 `event_id` unik (`P001` dua kali).
- Processor: `physical_rows=5 duplicate_rows=1 unique_event_ids=4`.
- Output run 1 dan run 2 identik (4 record).
- SHA-256 keduanya: `cd3447d7149a5c5b8a7061ee8301903ed6430722a7171ca1698576d17d110c7d`.

**E03 — Failure & Recovery**

- **Failure:** `FAIL_MODE=1` → processor exit 1, validator `Created` (tidak
  berjalan).
- **Diagnosis:** log menyebut intentional failure; dependency mencegah validasi
  output stale.
- **Recovery:** `FAIL_MODE=0` → processor sukses, validator `Validation passed:
  4 logical records`, hash output kembali sama.

### 4.6 Definition of Done Bagian 4

- [x] Requirement kasus dipahami.
- [x] Architecture decision dibuat.
- [x] Idempotency strategy ditentukan.
- [x] Trade-off dijelaskan.
- [x] Architecture diagram dibuat menggunakan PlantUML.
- [x] Pipeline berhasil dijalankan.
- [x] Duplicate `event_id` tidak menghasilkan duplicate logical effect.
- [x] Rerun tidak menghasilkan duplicate effect.
- [x] Failure dapat dibuktikan.
- [x] Diagnosis dapat dijelaskan.
- [x] Recovery berhasil.
- [x] Validation berhasil setelah recovery.
- [x] Submission hanya berisi artefak yang diminta.

---

## 5. Struktur Submission

### Bagian 3

```text
3. Artefak Praktikum/submission/
├── evidence/
│   ├── E01-environment.png
│   ├── E02-successful-run.png
│   ├── E03-workflow.png
│   ├── E04-idempotency.png
│   ├── E05-failure.png
│   └── E06-recovery.png
├── diagrams/
│   ├── 01-workflow-architecture.puml
│   ├── 02-cap-analysis.puml
│   ├── 03-lambda-vs-kappa.puml
│   └── 04-idempotency-design.puml
└── experiment-report.md
```

### Bagian 4

```text
4. Artefak Studi Kasus/submission/
├── architecture.puml
├── architecture.png
├── changed-files/
│   ├── compose.yaml
│   ├── processor/process.py
│   └── diagrams/starter-workflow.puml
├── evidence/
│   ├── E01-success.png
│   ├── E02-rerun.png
│   └── E03-recovery.png
└── technical-justification.md
```

---

## 6. Cara Menjalankan Ulang

### Bagian 3

```powershell
cd "3. Artefak Praktikum"

# Normal
docker compose up --abort-on-container-failure

# Duplicate: ubah INPUT_PATH di compose.yaml menjadi /data/input-duplicate.csv
docker compose up --abort-on-container-failure
(Get-FileHash .\output\processed.csv -Algorithm SHA256).Hash

# Failure: ubah FAIL_MODE menjadi "1"
docker compose up --abort-on-container-failure
docker compose logs

# Recovery: kembalikan FAIL_MODE ke "0"
docker compose up --abort-on-container-failure
```

### Bagian 4

```powershell
cd "4. Artefak Studi Kasus/student-starter"

# Normal
docker compose up --abort-on-container-failure --build

# Duplicate + rerun
$env:INPUT_PATH = '/data/payment-events-duplicate.csv'
docker compose up --abort-on-container-failure
(Get-FileHash .\output\processed.csv -Algorithm SHA256).Hash
docker compose up --abort-on-container-failure
(Get-FileHash .\output\processed.csv -Algorithm SHA256).Hash

# Failure
$env:FAIL_MODE = '1'
docker compose up --abort-on-container-failure
docker compose logs

# Recovery
$env:FAIL_MODE = '0'
docker compose up --abort-on-container-failure
```

### Render diagram

```powershell
java -jar plantuml.jar -charset UTF-8 -tpng "diagrams/*.puml"
java -jar plantuml.jar -charset UTF-8 -tsvg "diagrams/*.puml"
```

---

## 7. Catatan Reproducibility

- Docker harus berjalan sebelum eksperimen. Jika `docker info` gagal, nyalakan
  Docker Desktop dan tunggu sampai engine siap.
- `output/` pada starter adalah hasil runtime; tidak dimasukkan ke submission
  sebagai source artefak.
- Evidence image di `screenshot/` dan `submission/evidence/` dirender dari
  transcript UTF-8 di `screenshot/transcripts/`; transcript berasal dari log
  eksekusi nyata.
- Hash output Bagian 3: `dc0a81b8808723f9d6a673f92f29dd0c6f7f742a7214ff73c29bec79c6f22790`.
- Hash output Bagian 4: `cd3447d7149a5c5b8a7061ee8301903ed6430722a7171ca1698576d17d110c7d`.

---

## 8. Refleksi

Keputusan yang paling menentukan keberhasilan pipeline adalah menjadikan
`event_id` sebagai satu-satunya identitas logis dan menempatkan deduplikasi di
processor sebelum output ditulis. Keputusan ini membuat retry, pengiriman ulang
file, dan rerun konvergen ke output yang sama. Dukungan penulisan atomik dan
validasi yang bergantung pada keberhasilan processor membuat kegagalan tidak
meninggalkan output parsial atau status “lulus” yang palsu. Konsekuensinya,
reliability pipeline bergantung pada kualitas key, konsistensi event log, dan
kedisiplinan operasional saat replay. Pada skala produksi, penyimpanan file
lokal perlu diganti dengan idempotency store atau constraint unik yang mampu
mengoordinasikan concurrent writer.

---

## 9. Ringkasan Status

| Bagian | Status |
|---|---|
| 3.1 Environment verification | Selesai |
| 3.2 Successful pipeline | Selesai |
| 3.3 Workflow exploration | Selesai |
| 3.4 CAP & Lambda vs Kappa | Selesai |
| 3.5 Idempotency experiment | Selesai |
| 3.6 Failure injection & recovery | Selesai |
| 3.7 Evidence chain E01–E06 | Selesai |
| 3.8 Final checkpoint Q1–Q8 | Selesai |
| 3.9 Artefak Bagian 3 | Selesai |
| 4.1 Problem analysis | Selesai |
| 4.2 Architecture decision | Selesai |
| 4.3 PlantUML diagram | Selesai |
| 4.4 Implementation & AC | Selesai |
| 4.5 Evidence E01–E03 | Selesai |
| 5.3 Refleksi | Selesai |

---

## 10. Lampiran Screenshot & Path Evidence

Semua gambar di bawah berada di folder `screenshot/` dan dirender dari transcript
UTF-8 hasil eksekusi nyata. Transcript mentah tersedia di
`screenshot/transcripts/`.

### 10.1 Bagian 3 — Eksperimen & Analisis

| Evidence | Path screenshot | Path transcript |
|---|---|---|
| E01 — Environment | `screenshot/M1-E01-environment.png` | `screenshot/transcripts/P3-E01-environment.txt` |
| E02 — Successful Run | `screenshot/M1-E02-successful-run.png` | `screenshot/transcripts/P3-E02-successful-run.txt` |
| E03 — Workflow | `screenshot/M1-E03-workflow.png` | — (diagram arsitektur) |
| E04 — Idempotency | `screenshot/M1-E04-idempotency.png` | `screenshot/transcripts/P3-E04-idempotency.txt` |
| E05 — Failure | `screenshot/M1-E05-failure.png` | `screenshot/transcripts/P3-E05-failure.txt` |
| E06 — Recovery | `screenshot/M1-E06-recovery.png` | `screenshot/transcripts/P3-E06-recovery.txt` |

![M1 E01 Environment](screenshot/M1-E01-environment.png)

![M1 E02 Successful Run](screenshot/M1-E02-successful-run.png)

![M1 E03 Workflow](screenshot/M1-E03-workflow.png)

![M1 E04 Idempotency](screenshot/M1-E04-idempotency.png)

![M1 E05 Failure](screenshot/M1-E05-failure.png)

![M1 E06 Recovery](screenshot/M1-E06-recovery.png)

### 10.2 Bagian 4 — Tantangan Mandiri

| Evidence | Path screenshot | Path transcript |
|---|---|---|
| E01 — Successful Run | `screenshot/M4-E01-success.png` | `screenshot/transcripts/P4-E01-success.txt` |
| E02 — Rerun / Duplicate | `screenshot/M4-E02-rerun.png` | `screenshot/transcripts/P4-E02-rerun.txt` |
| E03 — Recovery | `screenshot/M4-E03-recovery.png` | `screenshot/transcripts/P4-E03-recovery.txt` |

![M4 E01 Success](screenshot/M4-E01-success.png)

![M4 E02 Rerun](screenshot/M4-E02-rerun.png)

![M4 E03 Recovery](screenshot/M4-E03-recovery.png)

### 10.3 Log mentah pendukung

| Lokasi | Isi |
|---|---|
| `3. Artefak Praktikum/evidence/01-environment.txt` | Verifikasi environment |
| `3. Artefak Praktikum/evidence/02-normal-output.txt` | Output pipeline normal |
| `3. Artefak Praktikum/evidence/04-idempotency-test.txt` | Hash run 1, duplicate, run 2 |
| `3. Artefak Praktikum/evidence/05-container-status.txt` | Status container |
| `3. Artefak Praktikum/evidence/06-failure-evidence.txt` | Bukti failure & recovery |
| `4. Artefak Studi Kasus/student-starter/evidence/E01-success.log` | Run sukses Bagian 4 |
| `4. Artefak Studi Kasus/student-starter/evidence/E02-rerun.log` | Rerun/duplicate Bagian 4 |
| `4. Artefak Studi Kasus/student-starter/evidence/E03-recovery.log` | Recovery Bagian 4 |
