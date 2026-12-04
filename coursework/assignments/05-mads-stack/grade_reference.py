"""Run one authored teaching reference in its task image, then call the original host verifier."""
import argparse
import json
from pathlib import Path
import subprocess
import tomllib


CASES = {
    "constraints-scheduling": ("calendar-lab/schedule.py", []),
    "multi-source-data-merger": ("data-merge/merge_users.py", []),
    "llm-inference-batching-scheduler": ("numeric-lab/batching.py", ["/app/task_file", "/app/task_file/output_data"]),
    "overfull-hbox": ("typesetting-lab/fit_text.py", []),
    "prove-plus-comm": ("proof-lab/plus_comm.v", []),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(CASES))
    parser.add_argument("lab", type=Path, help="prepared lab containing tasks/ and starter_code/")
    parser.add_argument("out", type=Path, help="new directory for reference and verifier logs")
    parser.add_argument("--portable-python", type=Path, help="Linux CPython directory for images without python3")
    args = parser.parse_args()
    task = args.lab.resolve(strict=True) / "tasks" / args.case
    with (task / "task.toml").open("rb") as config:
        metadata = tomllib.load(config)
    env = metadata["environment"]
    script, arguments = CASES[args.case]
    reference = Path(__file__).resolve().parent / script
    grader = args.lab / "starter_code/evaluation_scripts/grade_tb.sh"
    mounts = ["-v", f"{reference.resolve(strict=True)}:/classroom/{reference.name}:ro"]
    if args.portable_python:
        mounts.extend(["-v", f"{args.portable_python.resolve(strict=True)}:/classroom/python:ro"])
    args.out.mkdir()
    container = subprocess.check_output(["docker", "run", "-d", "--cpus", str(env["cpus"]),
        "--memory", env["memory"], *mounts, "--entrypoint", "sh", env["docker_image"],
        "-c", "exec sleep infinity"], text=True).strip()
    try:
        workdir = subprocess.check_output(
            ["docker", "inspect", "-f", "{{.Config.WorkingDir}}", container], text=True
        ).strip() or "/"
        if args.case == "prove-plus-comm":
            command = ["sh", "-c", "cp /classroom/plus_comm.v . && coqc plus_comm.v"]
        else:
            choose_python = 'py=$(command -v python3) || py=/classroom/python/bin/python3; exec "$py" "$@"'
            command = ["sh", "-c", choose_python, "reference", f"/classroom/{reference.name}", *arguments]
        with (args.out / "reference.log").open("x") as log:
            subprocess.run(["docker", "exec", "-w", workdir, container, *command], stdout=log, stderr=subprocess.STDOUT,
                           timeout=metadata["agent"]["timeout_sec"], check=True)
        output = args.out.resolve() / "grading"
        verifier = subprocess.run(["bash", grader.resolve(strict=True), container, task / "tests", workdir,
                                  str(int(metadata["verifier"]["timeout_sec"])), output], check=True,
                                  capture_output=True, text=True)
        reward = float((output / "reward.txt").read_text().strip())
        verdict = int(verifier.stdout.strip().splitlines()[-1])
        if verdict != int(reward > 0):
            raise ValueError("Reward and host verifier verdict disagree")
        result = {"case": args.case, "candidate": "authored teaching reference", "image": env["docker_image"],
                  "workdir": workdir, "reward": reward, "solved": bool(verdict),
                  "grading_timeout": (output / "TIMEOUT").is_file()}
        (args.out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
        return 0 if verdict else 1
    finally:
        subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    raise SystemExit(main())
