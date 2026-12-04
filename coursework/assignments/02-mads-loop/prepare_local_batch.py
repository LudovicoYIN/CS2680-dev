"""Prepare the original A2 runner for a local endpoint or the course's own endpoint."""
import argparse
import json
import os
from pathlib import Path
import shutil
import tarfile
from urllib.parse import urlsplit


def copy_course_exercises(source, dest):
    exercises = source / "mytest"
    target = dest / "mytest"
    (target / "results").mkdir(parents=True)
    (target / "tasks").mkdir()
    for name in ("verify.sh", "checks.py", "grade_mytest.py", "UPSTREAM-LICENSE"):
        shutil.copy2(exercises / name, target / name)
    metadata = json.loads((exercises / "task_test.json").read_text())
    selected = {}
    for name in ("solved_after_change.json", "unsolved.json"):
        shutil.copy2(exercises / name, target / name)
        tasks = json.loads((exercises / name).read_text())
        for task in tasks.values():
            instance = task["instance_id"]
            selected[instance] = metadata[instance]
            shutil.copytree(exercises / "tasks" / instance, target / "tasks" / instance)
            for phase in ("before", "after"):
                filename = f"{instance}.{phase}.log"
                shutil.copy2(exercises / "results" / filename, target / "results" / filename)
    (target / "task_test.json").write_text(json.dumps(selected, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="a new directory")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--base-url", help="local model API URL as seen inside a task container")
    mode.add_argument("--course-defaults", action="store_true",
                      help="stage the course endpoint entry point and four coursework exercises")
    parser.add_argument("--model", help="model identifier returned by the local API")
    args = parser.parse_args()
    if bool(args.base_url) != bool(args.model):
        parser.error("--base-url and --model must be supplied together for a local run.")
    if args.base_url is not None:
        url = urlsplit(args.base_url)
        if url.scheme not in {"http", "https"} or not url.hostname or url.username or url.password or url.query or url.fragment:
            parser.error("Provide an HTTP(S) API base URL without credentials, a query or a fragment.")
    source = Path(__file__).resolve().parent
    archive = source.parents[2] / "doc/origin-doc/assignments/assignment2.tar.gz"
    dest = args.destination
    dest.mkdir()
    scripts = dest / "evaluation_scripts"
    scripts.mkdir()
    filenames = ("run_all.sh", "run_task.sh", "evaluate.sh", "make_patches.py",
                 "agent_task_input.json", "task_test.json")
    with tarfile.open(archive) as bundle:
        for name in filenames:
            member = bundle.getmember("assignment2/evaluation_scripts/" + name)
            with bundle.extractfile(member) as content, (scripts / name).open("xb") as writer:
                shutil.copyfileobj(content, writer)
            os.chmod(scripts / name, member.mode & 0o777)
    shutil.copy2(source / "docker_env.sh", dest)
    if args.course_defaults:
        shutil.copy2(source / "madsLoop.py", dest)
        copy_course_exercises(source, dest)
        print(dest.resolve())
        return
    shutil.copy2(source / "madsLoop.py", dest / "course_agent.py")
    # The original run_task.sh forwards CS2680_API_KEY but not the custom endpoint or model.
    # The entry point is written only inside the requested local experiment.
    (dest / "madsLoop.py").write_text(
        "import os\nfrom pathlib import Path\nimport runpy\n\n"
        f"os.environ['COURSE_BASE_URL'] = {args.base_url!r}\n"
        f"os.environ['COURSE_MODEL'] = {args.model!r}\n"
        "runpy.run_path(str(Path(__file__).with_name('course_agent.py')), run_name='__main__')\n"
    )
    print(dest.resolve())


if __name__ == "__main__":
    main()
