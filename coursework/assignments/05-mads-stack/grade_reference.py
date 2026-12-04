"""Grade a teaching reference or supplied output files in a fresh original task image."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import tomllib

from prepare_terminal import CASES as PUBLIC_CASES


CASES = {
    "constraints-scheduling": ("calendar-lab/schedule.py", []),
    "multi-source-data-merger": ("data-merge/merge_users.py", []),
    "llm-inference-batching-scheduler": ("numeric-lab/batching.py", ["/app/task_file", "/app/task_file/output_data"]),
    "overfull-hbox": ("typesetting-lab/fit_text.py", []),
    "prove-plus-comm": ("proof-lab/plus_comm.v", []),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=sorted(PUBLIC_CASES))
    parser.add_argument("lab", type=Path, help="prepared lab containing tasks/ and starter_code/")
    parser.add_argument("out", type=Path, help="new directory for reference and verifier logs")
    parser.add_argument("--portable-python", type=Path, help="Linux CPython directory for images without python3")
    parser.add_argument("--artifact", nargs=2, action="append", default=[], metavar=("FILE", "TASK_PATH"),
                        help="grade an existing output file at its absolute task-container path; repeat for multiple files")
    args = parser.parse_args()
    if not args.artifact and args.case not in CASES:
        parser.error("Supply the task output using --artifact FILE TASK_PATH.")
    artifacts = []
    for local, dest in args.artifact:
        target = PurePosixPath(dest)
        if not target.is_absolute() or ".." in target.parts or not target.name:
            parser.error(f"Expected an absolute task file path: {dest}")
        source = Path(local).resolve(strict=True)
        if not source.is_file():
            parser.error(f"Expected a regular file: {source}")
        artifacts.append((source, target))
    task = args.lab.resolve(strict=True) / "tasks" / args.case
    with (task / "task.toml").open("rb") as config:
        metadata = tomllib.load(config)
    env = metadata["environment"]
    grader = args.lab / "starter_code/evaluation_scripts/grade_tb.sh"
    mounts = []
    if not artifacts:
        script, arguments = CASES[args.case]
        reference = Path(__file__).resolve().parent / script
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
        with (args.out / "reference.log").open("x") as log:
            if artifacts:
                for source, target in artifacts:
                    subprocess.run(["docker", "cp", str(source), f"{container}:{target}"], check=True)
                    with source.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    print(f"{target}  {digest}", file=log)
            else:
                if args.case == "prove-plus-comm":
                    command = ["sh", "-c", "cp /classroom/plus_comm.v . && coqc plus_comm.v"]
                else:
                    choose_python = 'py=$(command -v python3) || py=/classroom/python/bin/python3; exec "$py" "$@"'
                    command = ["sh", "-c", choose_python, "reference", f"/classroom/{reference.name}", *arguments]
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
        candidate = "supplied task files" if artifacts else "authored teaching reference"
        result = {"case": args.case, "candidate": candidate, "image": env["docker_image"],
                  "workdir": workdir, "reward": reward, "solved": bool(verdict),
                  "grading_timeout": (output / "TIMEOUT").is_file()}
        (args.out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result))
        return 0 if verdict else 1
    finally:
        subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    raise SystemExit(main())
