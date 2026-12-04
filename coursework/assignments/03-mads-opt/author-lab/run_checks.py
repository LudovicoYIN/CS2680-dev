"""Run the course checkout's existing tests and independent teaching examples in fresh containers."""
import argparse
import json
from pathlib import Path
import subprocess
import tarfile


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("patch", nargs="?", type=Path, help="candidate relative to the original task revision")
    parser.add_argument("--archive", type=Path, default=here.parents[3] / "doc/origin-doc/assignments/assignment3.tar.gz")
    parser.add_argument("--suite", choices=["existing", "lookup", "fields", "trace"], action="append")
    args = parser.parse_args()
    with tarfile.open(args.archive) as archive:
        entry = archive.extractfile("assignment3/starter_code/evaluation_scripts/agent_task_input.json")
        task = json.load(entry)["0"]
    suites = {
        "existing": ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                     "openlibrary/catalog/add_book/tests/test_load_book.py"],
        "lookup": ["python", "/class/check_lookup.py"], "fields": ["python", "/class/check_catalog_fields.py"],
        "trace": ["python", "/class/trace_query.py"],
    }
    mount = ["-v", f"{here}:/class:ro"]
    if args.patch is not None:
        mount.extend(["-v", f"{args.patch.resolve(strict=True)}:/candidate.diff:ro"])
    result = 0
    for suite in args.suite or ["existing", "lookup", "fields"]:
        print(f"Running {suite}", flush=True)
        cmd = ["docker", "run", "--rm", "--network", "none", "-e", "PYTHONPATH=/app", *mount,
               "--entrypoint", "sh", task["docker_image"], "-ec",
               'cd /app; git reset -q --hard "$1"; shift; '
               'if test -f /candidate.diff; then git apply /candidate.diff; fi; exec "$@"',
               "author-lab", task["base_commit"], *suites[suite]]
        if subprocess.run(cmd).returncode:
            result = 1
    return result


if __name__ == "__main__":
    raise SystemExit(main())
