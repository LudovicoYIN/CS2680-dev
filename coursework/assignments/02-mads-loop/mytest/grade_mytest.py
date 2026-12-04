"""Host-provided grading entry point mounted only in a fresh offline scoring container."""
import json
from pathlib import Path
import shlex
import subprocess
import sys


def main():
    name = sys.argv[1]
    grader = Path(__file__).resolve().parent
    task = json.loads((grader / "task_test.json").read_text())[name]
    subprocess.run(shlex.split(task["before_repo_set_cmd"]), stdout=sys.stderr, check=True)
    patch = grader / "candidate.diff"
    if patch.is_file() and patch.stat().st_size:
        subprocess.run(["git", "apply", str(patch)], check=True)
    outcomes = {}
    for filename in json.loads(task["selected_test_files_to_run"]):
        process = subprocess.run([sys.executable, str(grader / filename), name], stdout=subprocess.PIPE, text=True)
        if process.returncode not in (0, 1):
            raise RuntimeError(f"{filename} exited {process.returncode}")
        results = json.loads(process.stdout)
        if outcomes.keys() & results.keys():
            raise ValueError("Duplicate test names across selected files")
        outcomes.update(results)
    target = json.loads(task["fail_to_pass"])
    retained = json.loads(task["pass_to_pass"])
    if not target or set(target) & set(retained) or outcomes.keys() != set(target + retained):
        raise ValueError("Executed checks do not match the declared target and regression tests")
    if any(type(value) is not bool for value in outcomes.values()):
        raise ValueError("Expected a boolean outcome for each check")
    solved = all(outcomes.values())
    print(json.dumps(outcomes))
    print(f"fail_to_pass {sum(outcomes[k] for k in target)}/{len(target)}, "
          f"pass_to_pass {sum(outcomes[k] for k in retained)}/{len(retained)}", file=sys.stderr)
    print("RESOLVED" if solved else "UNRESOLVED", file=sys.stderr)
    return 0 if solved else 1


if __name__ == "__main__":
    raise SystemExit(main())
