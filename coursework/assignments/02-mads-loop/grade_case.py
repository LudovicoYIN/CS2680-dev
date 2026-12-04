"""Evaluate a public A2 patch and its clean baseline using the supplied SWE-bench Pro scripts."""
import argparse
import ast
import json
from pathlib import Path
import shlex
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_dir", type=Path, help="directory containing agent_task_input.json and task_test.json")
    parser.add_argument("verifier", type=Path, help="SWE-bench_Pro-os checkout containing run_scripts/")
    parser.add_argument("index", type=int, help="zero-based public task index")
    parser.add_argument("patch", type=Path)
    parser.add_argument("out", type=Path, help="new directory for detailed verification results")
    args = parser.parse_args()
    agent = list(json.loads((args.task_dir / "agent_task_input.json").read_text()).values())
    if args.index < 0 or args.index >= len(agent):
        parser.error("Task index outside the provided dataset")
    row = agent[args.index]
    iid = row["instance_id"]
    test = json.loads((args.task_dir / "task_test.json").read_text())[iid]
    selected = ast.literal_eval(test["selected_test_files_to_run"])
    scripts = args.verifier.resolve() / "run_scripts" / iid
    for name in ("parser.py", "run_script.sh"):
        if not (scripts / name).is_file():
            parser.error(f"Missing verifier file: {scripts / name}")
    patch = args.patch.resolve(strict=True)
    root = args.out.resolve()
    root.mkdir()
    summary = {}
    for label in ("baseline", "agent"):
        out = root / label
        out.mkdir()
        # Some published images have build-time changes to tracked files. Reset only this fresh disposable container.
        command = ["set -e", "cd /app", 'git reset --hard "$1" >/dev/null', 'test "$(git rev-parse HEAD)" = "$1"']
        if label == "agent" and patch.stat().st_size:
            command.append("git apply /candidate.diff")
        # The official evaluator checks out the held-out test files after applying the candidate.
        setup = shlex.split(test["before_repo_set_cmd"].strip().splitlines()[-1])
        if setup[:2] != ["git", "checkout"] or "--" not in setup:
            raise ValueError("Unsupported test-restoration command")
        command.extend([shlex.join(setup),
            'rc=0; bash /metadata/run_script.sh "$2" > /out/stdout.log 2> /out/stderr.log || rc=$?',
            'echo "$rc" > /out/runner-exit-code',
            'python /metadata/parser.py /out/stdout.log /out/stderr.log /out/output.json'])
        subprocess.run(["docker", "run", "--rm", "--network", "none",
            "-v", f"{scripts}:/metadata:ro", "-v", f"{out}:/out", "-v", f"{patch}:/candidate.diff:ro",
            "--entrypoint", "bash", row["docker_image"], "-c", "\n".join(command),
            "grader", row["base_commit"], ",".join(selected)], check=True)
        output = json.loads((out / "output.json").read_text())
        passed = {t["name"] for t in output["tests"] if t["status"] == "PASSED"}
        summary[label] = {}
        for group in ("fail_to_pass", "pass_to_pass"):
            required = set(ast.literal_eval(test[group]))
            summary[label][group] = {"passed": len(required & passed), "total": len(required)}
    result = {"instance_id": iid, "base_commit": row["base_commit"], "conditions": summary}
    (root / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
