"""Summarize a finished A2 course run without exporting prompts, source code or tool arguments."""
import argparse
import ast
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

from audit_log import audit


def read_json(path):
    return json.loads(path.read_text())


def trace_summary(path):
    report = audit(path)
    header = {"model": report["model"], "schema_valid": report["valid"], "schema_errors": report["errors"]}
    if not report["valid"]:
        return header
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    usage = [row for row in rows if row.get("event") == "api_request"]
    start, end = rows[0], rows[-1]
    elapsed = (datetime.fromisoformat(end["timestamp"]) - datetime.fromisoformat(start["timestamp"])).total_seconds()
    return {**header, "stop_reason": end["reason"], "iterations": end["num_iterations"],
            "seconds_between_run_events": round(elapsed, 3),
            "requests_with_usage": len(usage),
            "input_tokens": sum(row["prompt_tokens"] for row in usage),
            "output_tokens": sum(row["completion_tokens"] for row in usage),
            "tool_calls": dict(Counter(row["tool_name"] for row in rows if row.get("event") == "tool_call"))}


def summarize(root):
    scripts = root / "evaluation_scripts"
    tasks = read_json(scripts / "agent_task_input.json")
    tests = read_json(scripts / "task_test.json")
    official = read_json(root / "pro_eval/eval_results.json")
    verdict = re.search(r"^(\d+)/(\d+) passed$", (root / "run_all_results.md").read_text(), re.M)
    score = sum(official.get(iid) is True for iid in tasks)
    if not verdict or tuple(map(int, verdict.groups())) != (score, len(tasks)):
        raise ValueError("Course summary and per-instance verdicts disagree")
    cases = []
    for index, (iid, task) in enumerate(tasks.items()):
        patch = root / f"model_patch_{iid}.diff"
        content = patch.read_bytes() if patch.exists() else None
        logs = sorted((root / "madsLoop_logs" / iid).glob("*.jsonl"))
        if len(logs) > 1:
            raise ValueError(f"Several traces for {iid}: select a fresh batch directory")
        parsed = root / "pro_eval" / iid / "madsLoop_output.json"
        groups = None
        if parsed.is_file():
            rows = read_json(parsed)["tests"]
            passed = {row["name"] for row in rows if row["status"] == "PASSED"}
            groups = {}
            for group in ("fail_to_pass", "pass_to_pass"):
                required = set(ast.literal_eval(tests[iid][group]))
                groups[group] = {"passed": len(required & passed), "total": len(required)}
            groups["parsed_statuses"] = dict(Counter(row["status"] for row in rows))
        cases.append({"index": index, "instance_id": iid, "repository": task["repo"],
                      "official_verdict": official.get(iid), "checks": groups,
                      "patch_bytes": len(content) if content is not None else None,
                      "patch_sha256": hashlib.sha256(content).hexdigest() if content is not None else None,
                      "agent_trace": trace_summary(logs[0]) if logs else None})
    return {"solved": score, "total": len(cases), "cases": cases}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    print(json.dumps(summarize(parser.parse_args().run_directory), indent=2))
