"""Compare two completed A4 cohorts exported with summarize_run.py --traces."""
import argparse
import json
from pathlib import Path
import re
from statistics import median


def read_draft_counts(path):
    pattern = re.compile(r"\btask (\d+) \| draft acceptance = [0-9.]+ "
                         r"\(\s*(\d+) accepted /\s*(\d+) generated\)")
    counts = {}
    with path.open() as source:
        for line in source:
            if "draft acceptance =" not in line:
                continue
            match = pattern.search(line)
            if not match:
                raise ValueError("Unexpected draft acceptance format")
            task, accepted, generated = map(int, match.groups())
            if task in counts or accepted > generated:
                raise ValueError(f"Invalid draft report for server request {task}")
            counts[task] = (accepted, generated)
    if not counts:
        raise ValueError("No per-request draft reports found")
    accepted, generated = map(sum, zip(*counts.values()))
    if not generated:
        raise ValueError("No generated draft tokens")
    return {"requests_reporting": len(counts), "accepted": accepted, "generated": generated,
            "accepted_fraction": round(accepted / generated, 6)}


def compare(baseline, candidate):
    for run in (baseline, candidate):
        if not run["cases"] or len(run["cases"]) != run["total"] or run["tasks_with_closed_intervals"] != run["total"]:
            raise ValueError("Both exports must cover every case and include closed timings")
    old, new = baseline["cases"], candidate["cases"]
    ids = [c["instance_id"] for c in old]
    if ids != [c["instance_id"] for c in new] or len(set(ids)) != len(ids):
        raise ValueError("Expected identical ordered unique instances in both runs")
    cases = []
    for a, b in zip(old, new):
        if a["task"] != b["task"] or a["task_seconds"] <= 0 or b["task_seconds"] <= 0:
            raise ValueError("Inconsistent task key or interval")
        cases.append({"task": a["task"], "instance_id": a["instance_id"],
                      "baseline_solved": a["solved"], "candidate_solved": b["solved"],
                      "baseline_seconds": a["task_seconds"], "candidate_seconds": b["task_seconds"]})

    def totals(run):
        traces = [c["agent_trace"] for c in run["cases"]]
        return {"solved": run["solved"], "wall_seconds": run["seconds_first_open_to_last_close"],
                "first_attempt_solved": sum(bool(c["evaluations"] and c["evaluations"][0]["solved"]) for c in run["cases"]),
                **{key: sum(t[key] for t in traces) for key in ("requests", "input_tokens", "output_tokens")}}

    a, b = totals(baseline), totals(candidate)
    return {"total": len(cases), "baseline": a, "candidate": b,
            "wall_speedup": round(a["wall_seconds"] / b["wall_seconds"], 4),
            "tasks_faster": sum(c["baseline_seconds"] > c["candidate_seconds"] for c in cases),
            "median_paired_seconds_saved": round(median(c["baseline_seconds"] - c["candidate_seconds"] for c in cases), 3),
            "gained": [c["task"] for c in cases if c["candidate_solved"] and not c["baseline_solved"]],
            "lost": [c["task"] for c in cases if c["baseline_solved"] and not c["candidate_solved"]],
            "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--draft-log", type=Path, help="server log dedicated to the speculative cohort")
    args = parser.parse_args()
    result = compare(json.loads(args.baseline.read_text()), json.loads(args.candidate.read_text()))
    if args.draft_log:
        result["draft"] = read_draft_counts(args.draft_log)
    print(json.dumps(result, indent=2))
