"""Check A2 JSONL event fields and tool-call pairing without printing trace contents."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path

FIELDS = {
    "run_start": {"model_id", "workdir"},
    "api_request": {"iteration", "prompt_tokens", "completion_tokens", "total_tokens"},
    "api_retry": {"iteration", "error", "backoff_s"},
    "tool_call": {"iteration", "tool_name", "arguments"},
    "tool_result": {"iteration", "tool_name", "result", "is_error"},
    "run_end": {"reason", "num_iterations"},
}


def audit(path):
    counts = Counter()
    pending = Counter()
    errors = []
    model = None
    last_iteration = 0
    with path.open() as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    raise ValueError
                event = row["event"]
                timestamp = row["timestamp"]
                datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
            except (KeyError, TypeError, ValueError, AttributeError):
                errors.append(f"line {number}: expected an event object with an ISO timestamp")
                continue
            if not isinstance(event, str) or event not in FIELDS:
                errors.append(f"line {number}: unsupported event")
                continue
            if counts["run_end"] or (number == 1 and event != "run_start"):
                errors.append(f"line {number}: event outside the start/end sequence")
            counts[event] += 1
            if set(row) != FIELDS[event] | {"timestamp", "event"}:
                errors.append(f"line {number}: unexpected or missing fields for {event}")
                continue
            if event == "run_start":
                model = row["model_id"]
            if "iteration" in row:
                iteration = row["iteration"]
                if type(iteration) is not int or iteration < 1 or iteration < last_iteration:
                    errors.append(f"line {number}: invalid iteration")
                    continue
                last_iteration = iteration
            if event in ("tool_call", "tool_result"):
                if not isinstance(row["tool_name"], str):
                    errors.append(f"line {number}: invalid tool name")
                    continue
                key = (row["iteration"], row["tool_name"])
                if event == "tool_call":
                    pending[key] += 1
                elif pending[key]:
                    pending[key] -= 1
                else:
                    errors.append(f"line {number}: tool result has no matching call")
                if event == "tool_result" and (type(row["is_error"]) is not bool or not isinstance(row["result"], str)):
                    errors.append(f"line {number}: invalid tool result")
            if event == "api_request" and any(type(row[k]) is not int or row[k] < 0 for k in ("prompt_tokens", "completion_tokens", "total_tokens")):
                errors.append(f"line {number}: invalid token count")
            if event == "run_end" and (type(row["num_iterations"]) is not int or row["num_iterations"] < last_iteration):
                errors.append(f"line {number}: inconsistent final iteration count")
    if counts["run_start"] != 1 or counts["run_end"] != 1:
        errors.append("expected exactly one start and one end")
    if any(pending.values()):
        errors.append("at least one tool call has no result")
    return {"file": path.name, "model": model, "events": dict(counts), "valid": not errors, "errors": errors}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="JSONL file or directory containing A2 run logs")
    target = parser.parse_args().path
    files = sorted(target.rglob("*.jsonl")) if target.is_dir() else [target]
    if not files:
        parser.error("No JSONL logs found")
    results = [audit(f) for f in files]
    print(json.dumps(results, indent=2))
    raise SystemExit(not all(item["valid"] for item in results))
