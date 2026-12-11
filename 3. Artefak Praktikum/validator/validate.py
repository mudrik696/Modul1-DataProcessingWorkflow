import csv
from pathlib import Path

OUTPUT = Path("/output/processed.csv")
EXPECTED_EVENT_IDS = {"1001", "1002", "1003"}

if not OUTPUT.exists():
    raise FileNotFoundError(f"Output tidak ditemukan: {OUTPUT}")

with OUTPUT.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

actual_event_ids = {row["event_id"] for row in rows}

if len(rows) != len(actual_event_ids):
    raise ValueError("Validation failed: duplicate event_id ditemukan")

if actual_event_ids != EXPECTED_EVENT_IDS:
    raise ValueError(
        f"Validation failed: expected {EXPECTED_EVENT_IDS}, "
        f"got {actual_event_ids}"
    )

if not all(row["status"] == "processed" for row in rows):
    raise ValueError("Validation failed: invalid status")

print("Validation passed")
print(f"Validated logical records: {len(rows)}")
