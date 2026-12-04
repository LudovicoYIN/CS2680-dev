"""Merge the three course datasets by field and report disagreements after normalization."""
import argparse
import csv
from datetime import date, datetime
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


SCHEMAS = {
    "source_a": {"user_id": "id", "name": "full_name", "email": "email",
                 "created_date": "registration_date", "status": "status"},
    "source_b": {"user_id": "user_id", "name": "name", "email": "email_address",
                 "created_date": "created_at", "status": "is_active"},
    "source_c": {"user_id": "userId", "name": "userName", "email": "email",
                 "created_date": "joined", "status": "active"},
}
OUTPUT = pa.schema([("user_id", pa.int64()), ("name", pa.string()), ("email", pa.string()),
                    ("created_date", pa.string()), ("status", pa.string())])


def normalize(field, value):
    if value is None or value == "":
        return None
    if field == "user_id":
        return int(value)
    if field == "created_date":
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).date().isoformat()
    if field == "status":
        states = {"true": "active", "1": "active", "active": "active",
                  "false": "inactive", "0": "inactive", "inactive": "inactive"}
        return states[str(value).strip().casefold()]
    return str(value)


def merge(sources):
    users = {}
    for source, mapping in SCHEMAS.items():
        for incoming in sources[source]:
            row = {field: normalize(field, incoming.get(key)) for field, key in mapping.items()}
            user_id = row.pop("user_id")
            if user_id is None:
                raise ValueError(f"Missing user ID in {source}")
            records = users.setdefault(user_id, {})
            if source in records:
                raise ValueError(f"Repeated user ID {user_id} within {source}")
            records[source] = row
    rows, conflicts = [], []
    for user_id, records in sorted(users.items()):
        merged = {"user_id": user_id}
        for field in OUTPUT.names[1:]:
            available = {source: row[field] for source, row in records.items() if row[field] is not None}
            selected = next(iter(available.values()), None)
            merged[field] = selected
            if len(set(available.values())) > 1:
                conflicts.append({"user_id": user_id, "field": field, "values": available, "selected": selected})
        rows.append(merged)
    return rows, conflicts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("/data"))
    parser.add_argument("--output", type=Path, default=Path("/app"))
    args = parser.parse_args()
    with (args.input / "source_b/users.csv").open(newline="", encoding="utf-8") as csv_file:
        sources = {"source_a": json.loads((args.input / "source_a/users.json").read_text()),
                   "source_b": csv.DictReader(csv_file),
                   "source_c": pq.read_table(args.input / "source_c/users.parquet").to_pylist()}
        rows, conflicts = merge(sources)
    args.output.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=OUTPUT), args.output / "merged_users.parquet")
    report = {"total_conflicts": len(conflicts), "conflicts": conflicts}
    (args.output / "conflicts.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(rows)} distinct users, {len(conflicts)} conflicting fields")


if __name__ == "__main__":
    main()
