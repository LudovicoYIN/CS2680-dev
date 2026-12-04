"""Stage a clean, shallow copy of each historical repository and optionally build its Docker image."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="new or previously staged build directory")
    parser.add_argument("--source", default="https://github.com/more-itertools/more-itertools.git")
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--cases-file", type=Path, default=ROOT / "cases.json")
    args = parser.parse_args()
    for case in json.loads(args.cases_file.read_text()).values():
        name = case["instance_id"]
        folder = args.destination.resolve() / name
        folder.mkdir(parents=True, exist_ok=True)
        for file in ("Dockerfile", ".dockerignore"):
            shutil.copy2(ROOT / "tasks" / name / file, folder / file)
        checkout = folder / "checkout"
        if not checkout.exists():
            subprocess.run(["git", "init", "-q", str(checkout)], check=True)
            subprocess.run(["git", "fetch", "-q", "--depth", "1", args.source, case["base_commit"]], cwd=checkout, check=True)
            subprocess.run(["git", "checkout", "-q", "--detach", "FETCH_HEAD"], cwd=checkout, check=True)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=checkout, text=True).strip()
        dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=checkout, text=True)
        if head != case["base_commit"] or dirty:
            raise RuntimeError(f"Expected clean checkout at {case['base_commit']} in {checkout}")
        if args.build:
            subprocess.run(["docker", "build", "-t", case["docker_image"], str(folder)], check=True)


if __name__ == "__main__":
    main()
