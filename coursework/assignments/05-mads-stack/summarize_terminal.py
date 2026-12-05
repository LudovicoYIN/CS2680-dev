"""Cross-check a completed A5 dispatcher run in Terminal-Bench or repository mode."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re


def agent_activity(trace):
    if not trace.is_file():
        return None
    requests = inputs = outputs = 0
    tools = Counter()
    end_reason = None
    for line in trace.read_text().splitlines():
        row = json.loads(line)
        if row["event"] == "api_request":
            requests += 1
            inputs += row["prompt_tokens"]
            outputs += row["completion_tokens"]
        elif row["event"] == "tool_result":
            tools[row["tool_name"]] += 1
        elif row["event"] == "run_end":
            end_reason = row.get("reason")
    return {"responses_with_usage": requests, "input_tokens": inputs, "output_tokens": outputs,
            "tool_results": dict(sorted(tools.items())), "end_reason": end_reason}


def ctrf_summary(grade):
    report = grade / "verifier/ctrf.json"
    if not report.is_file():
        return None
    summary = json.loads(report.read_text())["results"]["summary"]
    return {key: summary[key] for key in ("tests", "passed", "failed", "skipped", "pending", "other")
            if key in summary}


def pytest_counts(grade):
    stdout = grade / "verifier/test-stdout.txt"
    if not stdout.is_file():
        return None
    # Preserve pytest's parameterized case count even when CTRF groups them by function.
    for line in reversed(stdout.read_text(errors="replace").splitlines()):
        if not re.search(r"\bin [0-9.]+s(?:\s|$)", line):
            continue
        counts = re.findall(r"\b(\d+) (passed|failed|skipped|xfailed|xpassed|errors?)\b", line)
        if counts:
            return {key: int(value) for value, key in counts}
    return None


def summarize(root):
    verdicts = json.loads((root / "results.json").read_text())
    markdown = (root / "run_all_results.md").read_text()
    score = re.search(r"^(\d+)/(\d+) solved$", markdown, re.MULTILINE)
    if any(type(v) is not bool for v in verdicts.values()) or not score:
        raise ValueError("Expected completed Terminal-Bench results")
    solved = sum(verdicts.values())
    if tuple(map(int, score.groups())) != (solved, len(verdicts)):
        raise ValueError("Markdown score disagrees with JSON verdicts")
    elapsed = re.search(r"^End-to-end time: ([\d.]+) s\b", markdown, re.MULTILINE)
    repo_tasks = None
    if "| k | task key | instance | result |" in markdown:
        repo_tasks = json.loads((root / "evaluation_scripts/agent_task_input.json").read_text())
    details = {}
    slots = set()
    with (root / "run_logs/results.tsv").open() as source:
        for slot, task, reward, ended, seconds, grading in csv.reader(source, delimiter="\t"):
            if task in details or slot in slots or task not in verdicts:
                raise ValueError("Duplicate or unknown graded task")
            slots.add(slot)
            if int(reward) != int(verdicts[task]):
                raise ValueError(f"Grading row and verdict disagree for {task}")
            grade = root / "gradings" / task
            reward_file = grade / "reward.txt"
            if reward_file.exists() and float(reward_file.read_text().strip()) != int(reward):
                raise ValueError(f"Reward file disagrees for {task}")
            details[task] = {"ended_by": ended, "seconds_open": int(seconds), "grading_seconds": int(grading),
                             "pytest_counts": pytest_counts(grade), "ctrf_summary": ctrf_summary(grade),
                             "grading_timeout": (grade / "TIMEOUT").exists(),
                             "agent": agent_activity(root / "madsServe_logs" / slot / "run.jsonl")}
            if repo_tasks is not None:
                details[task]["instance_id"] = repo_tasks[task]["instance_id"]
                patch = root / f"model_patch_{task}.diff"
                content = patch.read_bytes() if patch.is_file() else None
                details[task]["patch_bytes"] = len(content) if content is not None else None
                details[task]["patch_sha256"] = hashlib.sha256(content).hexdigest() if content is not None else None
                verdict_file = grade / "verdict.json"
                host = json.loads(verdict_file.read_text()) if verdict_file.is_file() else None
                if host is not None and int(host["resolved"]) != int(reward):
                    raise ValueError(f"Host test verdict and dispatcher disagree for {task}")
                details[task]["host_checks"] = (
                    {key: host[key] for key in ("required", "passed_required", "note")} if host else None)
    for task, solved_task in verdicts.items():
        if solved_task and task not in details:
            raise ValueError(f"Missing grading row for solved task {task}")
    return {"solved": solved, "total": len(verdicts), "tasks_with_grading_row": len(details),
            "wall_seconds": float(elapsed[1]) if elapsed else None,
            "cases": [{"task": task, "solved": result, "grading": details.get(task)}
                      for task, result in verdicts.items()]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.run_directory), indent=2))
