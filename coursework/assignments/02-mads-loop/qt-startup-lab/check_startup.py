"""Run one existing qutebrowser startup test at the course's frozen revision."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile

TASK_FILE = "assignment2/evaluation_scripts/agent_task_input.json"
REVISION = "6e7bb038fdab304eb3b93dfbb57a49a48ccca287"
TEST = "tests/unit/config/test_configinit.py::TestEarlyInit::test_config_py_path"

# Keep the display alive until the Python process has shut down its Qt objects.
SCRIPT = """
set -eu
cd /app
git config --global --add safe.directory /app
git reset --hard "$1"
if test -f /candidate.diff; then git apply /candidate.diff; fi
Xvfb :88 -screen 0 1024x768x24 -nolisten tcp >/tmp/display.log 2>&1 &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true' EXIT
export DISPLAY=:88
for i in {1..50}; do
    if test -S /tmp/.X11-unix/X88; then break; fi
    sleep 0.1
done
test -S /tmp/.X11-unix/X88 || { cat /tmp/display.log; exit 2; }
timeout 45 python -m pytest --no-xvfb -q "$2"
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="original assignment2.tar.gz")
    parser.add_argument("patch", type=Path, nargs="?", help="candidate diff, omitted for baseline")
    args = parser.parse_args()
    with tarfile.open(args.archive) as archive:
        tasks = json.load(archive.extractfile(TASK_FILE))
    row, = [row for row in tasks.values() if row["base_commit"] == REVISION]
    command = ["docker", "run", "--rm", "--network", "none", "-e", "QT_QPA_PLATFORM=offscreen"]
    if args.patch is not None:
        command.extend(["-v", f"{args.patch.resolve(strict=True)}:/candidate.diff:ro"])
    command.extend(["--entrypoint", "bash", row["docker_image"], "-c", SCRIPT, "smoke", REVISION, TEST])
    return subprocess.run(command).returncode


if __name__ == "__main__":
    raise SystemExit(main())
