"""Run a SELECT on a read-only SQLite file and fingerprint ordered columns and rows."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
import time


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("database", type=Path)
    p.add_argument("query", type=Path)
    p.add_argument("--max-seconds", type=float, default=600)
    args = p.parse_args()
    query = args.query.read_text()
    database = sqlite3.connect(args.database.resolve(strict=True).as_uri() + "?mode=ro", uri=True)
    with database:
        plan = [row[-1] for row in database.execute("EXPLAIN QUERY PLAN " + query)]
        start = time.monotonic()
        database.set_progress_handler(lambda: time.monotonic() - start >= args.max_seconds, 50000)
        result = {"query": args.query.name, "sqlite": sqlite3.sqlite_version, "plan": plan,
                  "sql_sha256": hashlib.sha256(query.encode()).hexdigest()}
        try:
            cursor = database.execute(query)
            columns = [col[0] for col in cursor.description]
            rows = cursor.fetchall()
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_INTERRUPT:
                raise
            result.update(elapsed_s=time.monotonic() - start, timed_out=True)
        else:
            elapsed = time.monotonic() - start
            ordered = json.dumps([columns, rows], ensure_ascii=False, separators=(",", ":"))
            result.update(elapsed_s=elapsed, timed_out=False, rows=len(rows), columns=columns,
                          ordered_result_sha256=hashlib.sha256(ordered.encode()).hexdigest())
    database.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
