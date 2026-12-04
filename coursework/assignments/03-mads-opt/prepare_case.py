"""Create a fresh single-task copy of the bundled A3 or A4 starter for a local lab."""
import argparse
import json
from pathlib import Path
import shutil
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment", choices=["3", "4"])
    parser.add_argument("key", help="key in the original agent_task_input.json")
    parser.add_argument("destination", type=Path, help="new lab directory")
    args = parser.parse_args()
    package = "assignment" + args.assignment
    here = Path(__file__).resolve().parent
    archive = here.parents[2] / "doc" / "origin-doc" / "assignments" / (package + ".tar.gz")
    prefix = package + "/starter_code/"
    with tarfile.open(archive) as tar:
        data_path = "evaluation_scripts/agent_task_input.json"
        data = json.load(tar.extractfile(prefix + data_path))
        if args.key not in data:
            parser.error(f"Unknown task {args.key}. Choose one of {', '.join(data)}.")
        root = args.destination.resolve()
        root.mkdir()
        for item in tar.getmembers():
            if not item.isfile() or not item.name.startswith(prefix):
                continue
            dest = (root / item.name[len(prefix):]).resolve()
            if not dest.is_relative_to(root):
                raise ValueError("Invalid starter archive path")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(item) as source, dest.open("xb") as output:
                shutil.copyfileobj(source, output)
            dest.chmod(item.mode & 0o777)
    (root / data_path).write_text(json.dumps({args.key: data[args.key]}, indent=2))
    # The local proxy needs a session name; no course submission is created.
    (root / "dispatcher/student_name.json").write_text(json.dumps({"first_name": "Course", "last_name": "Lab"}))
    for name in ("agentic_loop.py", "repository_solver.py"):
        shutil.copy2(here / name, root / "src" / name)
    print(f"{data[args.key]['repo']} @ {data[args.key]['base_commit']}\n{root}")


if __name__ == "__main__":
    main()
