import csv
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

INPUT = Path(os.getenv("INPUT_PATH", "/data/input.csv"))
OUTPUT = Path("/output/processed.csv")
FAIL_MODE = os.getenv("FAIL_MODE", "0")

REQUIRED_COLUMNS = {"event_id", "customer", "amount"}

if FAIL_MODE == "1":
    raise RuntimeError("Intentional failure injection: FAIL_MODE=1")

if not INPUT.exists():
    raise FileNotFoundError(f"Input tidak ditemukan: {INPUT}")

with INPUT.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    if reader.fieldnames is None:
        raise ValueError("Input tidak memiliki header")

    missing = REQUIRED_COLUMNS - set(reader.fieldnames)
    if missing:
        raise ValueError(f"Kolom wajib tidak tersedia: {sorted(missing)}")

    unique = {}

    for row in reader:
        event_id = row["event_id"].strip()

        if not event_id:
            raise ValueError("event_id tidak boleh kosong")

        if event_id not in unique:
            unique[event_id] = {
                "event_id": event_id,
                "customer": row["customer"],
                "amount": row["amount"],
                "status": "processed",
            }

rows = sorted(unique.values(), key=lambda row: row["event_id"])

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with NamedTemporaryFile(
    mode="w",
    newline="",
    encoding="utf-8",
    dir=OUTPUT.parent,
    delete=False,
) as tmp:
    temp_path = Path(tmp.name)

    writer = csv.DictWriter(
        tmp,
        fieldnames=["event_id", "customer", "amount", "status"],
    )
    writer.writeheader()
    writer.writerows(rows)

temp_path.replace(OUTPUT)

print(f"Input: {INPUT}")
print(f"Unique records: {len(rows)}")
print(f"Output: {OUTPUT}")
