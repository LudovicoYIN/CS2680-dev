"""Summarize final A3/A4 public grading using only the course host's result records."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

from analyze_trace import summarize as summarize_trace


def rows(path):
    with path.open() as source:
        return list(csv.reader(source, delimiter="\t"))


def summarize(root, trace_directory=None):
    verdicts = json.loads((root / "pro_eval/eval_results.json").read_text())
    metadata = json.loads((root / "evaluation_scripts/agent_task_input.json").read_text())
    score = re.search(r"^(\d+)/(\d+) passed$", (root / "run_all_results.md").read_text(), re.MULTILINE)
    if score is None or tuple(map(int, score.groups())) != (sum(verdicts.values()), len(verdicts)):
        raise ValueError("Official Markdown and JSON results disagree")
    cases = {}
    for key, passed in verdicts.items():
        row = metadata[key]
        iid = row["instance_id"]
        if iid in cases:
            raise ValueError(f"Duplicate instance {iid}")
        patch = root / f"model_patch_{key}.diff"
        content = patch.read_bytes() if patch.exists() else None
        cases[iid] = {
            "task": key, "repository": row["repo"], "instance_id": iid, "solved": passed,
            "patch_bytes": len(content) if content is not None else None,
            "patch_sha256": hashlib.sha256(content).hexdigest() if content is not None else None,
            "evaluations": [], "task_seconds": None,
        }
    for slot, iid, attempt, resolved, failed, total, seconds in rows(root / "run_logs/evaluations.tsv"):
        cases[iid]["evaluations"].append({
            "attempt": int(attempt), "solved": bool(int(resolved)), "checks_failed": int(failed),
            "checks_total": int(total), "grading_seconds": int(seconds),
        })
    for case in cases.values():
        trials = case["evaluations"]
        if case["solved"] != bool(trials and trials[-1]["solved"]):
            raise ValueError(f"Final evaluation conflicts with task {case['task']}")
    starts, ends = [], []
    times = root / "run_logs/task_times.tsv"
    for slot, iid, start, end in rows(times) if times.exists() else []:
        start, end = float(start), float(end)
        if end < start or cases[iid]["task_seconds"] is not None:
            raise ValueError(f"Invalid task interval for {iid}")
        if trace_directory is not None:
            trace = summarize_trace(trace_directory / slot / "run.jsonl")
            cases[iid]["agent_trace"] = {field: trace[field] for field in (
                "requests", "input_tokens", "output_tokens", "first_successful_edit_turn", "stop_reason")}
        cases[iid]["task_seconds"] = round(end - start, 3)
        starts.append(start)
        ends.append(end)
    return {
        "solved": sum(verdicts.values()), "total": len(verdicts),
        "tasks_with_closed_intervals": len(starts),
        "seconds_first_open_to_last_close": round(max(ends) - min(starts), 3) if starts else None,
        "cases": list(cases.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    parser.add_argument("--traces", type=Path, help="optional madsOpt_logs or madsServe_logs directory")
    args = parser.parse_args()
    print(json.dumps(summarize(args.run_directory, args.traces), indent=2))
