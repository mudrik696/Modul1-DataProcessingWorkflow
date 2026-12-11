import csv
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

input_path = Path(os.environ["INPUT_PATH"])
output_path = Path(os.environ["OUTPUT_PATH"])
fail_mode = os.environ.get("FAIL_MODE", "0")

REQUIRED_COLUMNS = ["event_id", "customer_id", "amount", "event_type"]

if fail_mode == "1":
    print("PROCESSOR FAILURE: intentional failure requested by FAIL_MODE=1", flush=True)
    sys.exit(1)

if not input_path.is_file():
    print(f"PROCESSOR ERROR: input not found: {input_path}", flush=True)
    sys.exit(2)

seen = {}
physical_rows = 0
duplicate_rows = 0

with input_path.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    missing = [column for column in REQUIRED_COLUMNS if column not in (reader.fieldnames or [])]
    if missing:
        print(f"PROCESSOR ERROR: required columns are missing: {missing}", flush=True)
        sys.exit(3)

    for row in reader:
        physical_rows += 1
        event_id = (row.get("event_id") or "").strip()

        if not event_id:
            print("PROCESSOR ERROR: event_id must not be empty", flush=True)
            sys.exit(4)

        # event_id is the idempotency key: keep only the first logical record.
        if event_id in seen:
            duplicate_rows += 1
            continue

        seen[event_id] = {
            "event_id": event_id,
            "customer_id": row["customer_id"],
            "amount": row["amount"],
            "event_type": row["event_type"],
        }

# Deterministic ordering makes the output bit-for-bit stable across reruns.
rows = sorted(seen.values(), key=lambda record: record["event_id"])

output_path.parent.mkdir(parents=True, exist_ok=True)

# Write to a temporary file in the same directory, then replace the final file
# atomically so a failed run can never leave a half-written output behind.
with NamedTemporaryFile(
    mode="w",
    newline="",
    encoding="utf-8",
    dir=output_path.parent,
    delete=False,
) as tmp:
    temp_path = Path(tmp.name)
    writer = csv.DictWriter(tmp, fieldnames=REQUIRED_COLUMNS)
    writer.writeheader()
    writer.writerows(rows)

temp_path.replace(output_path)

print(
    "Processor completed: "
    f"physical_rows={physical_rows} "
    f"duplicate_rows={duplicate_rows} "
    f"unique_event_ids={len(rows)}",
    flush=True,
)
print(f"Output written atomically: {output_path}", flush=True)
