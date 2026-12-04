"""Create a fresh single-task copy of the bundled A3 or A4 starter for a local lab."""
import argparse
import json
from pathlib import Path
import shutil
import tarfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment", choices=["3", "4"])
    parser.add_argument("key", help="one key or comma-separated keys from agent_task_input.json")
    parser.add_argument("destination", type=Path, help="new lab directory")
    parser.add_argument("--review-call-paths", action="store_true", help="include Python call sites in the second grading attempt")
    parser.add_argument("--run-python-checks", action="store_true",
                        help="let the A3 agent execute its own local regression checks in the task sandbox")
    parser.add_argument("--review-native-tests", action="store_true",
                        help="run matching pre-existing Python tests before the A3 retry")
    args = parser.parse_args()
    if args.review_call_paths and args.assignment != "3":
        parser.error("--review-call-paths applies to the A3 harness")
    if (args.run_python_checks or args.review_native_tests) and args.assignment != "3":
        parser.error("Python behavior checks apply to the A3 harness")
    package = "assignment" + args.assignment
    here = Path(__file__).resolve().parent
    archive = here.parents[2] / "doc" / "origin-doc" / "assignments" / (package + ".tar.gz")
    prefix = package + "/starter_code/"
    with tarfile.open(archive) as tar:
        data_path = "evaluation_scripts/agent_task_input.json"
        data = json.load(tar.extractfile(prefix + data_path))
        keys = args.key.split(",")
        if any(k not in data for k in keys) or len(keys) != len(set(keys)):
            parser.error(f"Choose distinct task keys from {', '.join(data)}.")
        selected = {key: data[key] for key in keys}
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
    (root / data_path).write_text(json.dumps(selected, indent=2))
    # The local proxy needs a session name; no course submission is created.
    (root / "dispatcher/student_name.json").write_text(json.dumps({"first_name": "Course", "last_name": "Lab"}))
    for name in ("agentic_loop.py", "repository_solver.py"):
        shutil.copy2(here / name, root / "src" / name)
    if args.review_call_paths:
        shutil.copy2(here / "python_call_paths.py", root / "src/python_call_paths.py")
    if args.review_native_tests:
        shutil.copy2(here / "native_test_probe.py", root / "src/native_test_probe.py")
    if args.run_python_checks or args.review_native_tests:
        shutil.copy2(here.parent / "05-mads-stack/check_program.py", root / "src/check_program.py")
    for task in selected.values():
        print(f"{task['repo']} @ {task['base_commit']}")
    print(root)


if __name__ == "__main__":
    main()
