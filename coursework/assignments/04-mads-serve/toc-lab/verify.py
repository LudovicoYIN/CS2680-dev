"""Compare independently written checks before and after applying only the production edit."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=here.parents[3] / "doc/origin-doc/assignments/assignment4.tar.gz")
    parser.add_argument("--candidate", action="store_true", help="apply the production part of candidate.diff")
    args = parser.parse_args()
    with tarfile.open(args.archive) as archive:
        file = archive.extractfile("assignment4/starter_code/evaluation_scripts/agent_task_input.json")
        task = json.load(file)["12"]
    commands = ['cd /app', 'git reset -q --hard "$1"']
    if args.candidate:
        commands.append("git apply --include=openlibrary/plugins/upstream/table_of_contents.py /class/candidate.diff")
    commands.append("exec python /class/check_round_trip.py")
    result = subprocess.run(["docker", "run", "--rm", "--network", "none", "-e", "PYTHONPATH=/app",
                             "-v", f"{here}:/class:ro", "--entrypoint", "sh", task["docker_image"],
                             "-ec", "\n".join(commands), "toc-lab", task["base_commit"]])
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
