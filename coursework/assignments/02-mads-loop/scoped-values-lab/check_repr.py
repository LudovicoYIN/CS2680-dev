"""Run the pre-existing repr test at the original Qutebrowser revision."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", nargs="?", type=Path)
    parser.add_argument("--archive", type=Path, default=here.parents[3] / "doc/origin-doc/assignments/assignment2.tar.gz")
    args = parser.parse_args()
    with tarfile.open(args.archive) as archive:
        entry = archive.extractfile("assignment2/evaluation_scripts/agent_task_input.json")
        task = next(row for row in json.load(entry).values()
                    if row["base_commit"] == "1d9d945349cdffd3094ebe7159894f1128bf4e1c")
    docker = ["docker", "run", "--rm", "--network", "none", "-e", "QT_QPA_PLATFORM=offscreen"]
    commands = ["cd /app", "git config --global --add safe.directory /app", 'git reset -q --hard "$1"']
    if args.patch:
        docker.extend(["-v", f"{args.patch.resolve(strict=True)}:/candidate.diff:ro"])
        commands.append("git apply /candidate.diff")
    commands.extend(["Xvfb :88 -screen 0 1024x768x24 -nolisten tcp >/tmp/display.log 2>&1 &",
                     "display_pid=$!", """trap 'kill "$display_pid" 2>/dev/null || true' EXIT""",
                     "export DISPLAY=:88",
                     "for i in {1..50}; do test -S /tmp/.X11-unix/X88 && break; sleep .1; done",
                     "timeout 45 python -m pytest -o addopts= --no-xvfb -q tests/unit/config/test_configutils.py::test_repr"])
    return subprocess.run([*docker, "--entrypoint", "bash", task["docker_image"], "-ec",
                           "\n".join(commands), "scoped-values", task["base_commit"]]).returncode


if __name__ == "__main__":
    raise SystemExit(main())
