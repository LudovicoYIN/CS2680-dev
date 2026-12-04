"""Measure completed model HTTP requests and the end-to-end window of a finished course run."""
import argparse
from collections import Counter
import csv
import json
from math import ceil
from pathlib import Path
import re
from statistics import median


CHAT = re.compile(r"\bPOST /v1/chat/completions(?:\?[^ ]*)? ")
RESPONSE = re.compile(r"-> (\d{3}) (\d+) B (\d+(?:\.\d+)?) s$")


def measure(root):
    if not (root / "run_all_results.md").is_file():
        raise ValueError("The dispatcher has not written its final report.")
    logs = root / "run_logs"
    with (logs / "task_times.tsv").open() as source:
        intervals = sorted((float(row[2]), float(row[3])) for row in csv.reader(source, delimiter="\t"))
    if not intervals or any(end <= start for start, end in intervals):
        raise ValueError("Expected closed, positive task intervals.")
    completed, status = [], Counter()
    other = 0
    with (logs / "proxy.log").open() as source:
        for line in source:
            if not CHAT.search(line):
                continue
            match = RESPONSE.search(line.rstrip())
            if match:
                status[match[1]] += 1
                completed.append(float(match[3]))
            else:
                other += 1
    if not completed:
        raise ValueError("No completed chat HTTP request was found in the proxy log.")
    completed.sort()
    return {
        "closed_tasks": len(intervals),
        "overlapping_task_intervals": any(end > start for (_, end), (start, _) in zip(intervals, intervals[1:])),
        "first_open_to_last_close_seconds": round(max(end for _, end in intervals) - intervals[0][0], 3),
        "completed_chat_responses": len(completed),
        "http_status_counts": dict(sorted(status.items())),
        "other_chat_log_lines": other,
        "sum_completed_request_seconds": round(sum(completed), 1),
        "median_completed_request_seconds": round(median(completed), 2),
        "p95_nearest_rank_seconds": completed[ceil(.95 * len(completed)) - 1],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="finished run containing run_logs/ and run_all_results.md")
    args = parser.parse_args()
    print(json.dumps(measure(args.run), indent=2))
