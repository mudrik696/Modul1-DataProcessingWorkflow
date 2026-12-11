import csv
import os
import sys
from pathlib import Path

output_path = Path(os.environ["OUTPUT_PATH"])

if not output_path.exists():
    print(f"VALIDATOR FAILURE: output not found: {output_path}", flush=True)
    sys.exit(1)

with output_path.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

event_ids = [row["event_id"] for row in rows]
if len(event_ids) != len(set(event_ids)):
    print("VALIDATOR FAILURE: duplicate event_id detected", flush=True)
    sys.exit(2)

for row in rows:
    if not row["event_id"] or not row["customer_id"] or not row["event_type"]:
        print("VALIDATOR FAILURE: required field is empty", flush=True)
        sys.exit(3)
    try:
        amount = float(row["amount"])
    except ValueError:
        print("VALIDATOR FAILURE: amount is not numeric", flush=True)
        sys.exit(4)
    if amount < 0:
        print("VALIDATOR FAILURE: amount must be non-negative", flush=True)
        sys.exit(5)

print(f"Validation passed: {len(rows)} logical records", flush=True)
