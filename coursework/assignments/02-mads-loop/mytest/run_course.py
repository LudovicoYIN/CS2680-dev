"""Run the original A2 run_task.sh with a local model in an isolated experiment directory."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("case", help="instance_id from the cases file")
    parser.add_argument("out", type=Path, help="new directory for the original runner and its output")
    parser.add_argument("--model-url", required=True, help="OpenAI-compatible /v1 URL reachable from the task container")
    parser.add_argument("--model", default="course-local")
    parser.add_argument("--regression-first", action="store_true")
    parser.add_argument("--review-patch", type=Path, help="Independently check this earlier model patch in a fresh task container")
    parser.add_argument("--wheels", type=Path, help="offline Linux wheelhouse for the runner's OpenAI SDK dependency")
    args = parser.parse_args()
    rows = json.loads(args.cases.read_text()).values()
    matches = [row for row in rows if row["instance_id"] == args.case]
    if len(matches) != 1:
        parser.error("Expected exactly one matching instance_id")
    case = matches[0]
    here = Path(__file__).resolve().parent
    package = here.parents[3] / "doc/origin-doc/assignments/assignment2.tar.gz"
    with tarfile.open(package) as archive:
        runner = archive.extractfile("assignment2/evaluation_scripts/run_task.sh").read()
    out = args.out.resolve()
    out.mkdir()
    # Keep the verifier and upstream patches outside the directory mounted into the task.
    work = out / "workspace"
    work.mkdir()
    shutil.copy2(here.parent / "madsLoop.py", work / "course_loop.py")
    shutil.copy2(here.parent / "docker_env.sh", work / "docker_env.sh")
    extra_args = []
    if args.regression_first:
        extra_args.append("--regression-first")
    if args.review_patch:
        shutil.copyfile(args.review_patch, work / "previous.diff")
        extra_args.extend(["--review-patch", "/madsLoop/previous.diff"])
    (work / "madsLoop.py").write_text(
        "import os, runpy, sys\n"
        f"os.environ['COURSE_BASE_URL'] = {args.model_url!r}\n"
        f"os.environ['COURSE_MODEL'] = {args.model!r}\n"
        f"sys.argv.extend({extra_args!r})\n"
        "runpy.run_path('/madsLoop/course_loop.py', run_name='__main__')\n")
    script = out / "run_task.sh"
    script.write_bytes(runner)
    derived = None
    try:
        if args.wheels:
            # Build an SDK-equipped copy; the original task image remains available to its grader.
            tag = "cs2680-a2-sdk:" + uuid.uuid4().hex
            build = ("ARG BASE_IMAGE=python:3.11-slim\nFROM ${BASE_IMAGE}\n"
                     "RUN --mount=type=bind,source=.,target=/wheels "
                     "python -m pip install --no-index --find-links=/wheels openai\n")
            subprocess.run(["docker", "build", "-t", tag, "--build-arg", "BASE_IMAGE=" + case["docker_image"],
                            "-f", "-", str(args.wheels.resolve(strict=True))], input=build, text=True, check=True)
            derived = tag
            case["docker_image"] = tag
        selected = out / "task.json"
        selected.write_text(json.dumps({"0": case}, indent=2) + "\n")
        env = dict(os.environ, CS2680_API_KEY="local-only", MADSLOOP_REPO=str(work), TASKS_JSON=str(selected))
        with (out / "runner.log").open("x") as log:
            subprocess.run(["bash", str(script), "0"], cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
    finally:
        if derived is not None:
            subprocess.run(["docker", "image", "rm", derived], check=False, stdout=subprocess.DEVNULL)
    patch = work / f"model_patch_{args.case}.diff"
    print(f"{patch} ({patch.stat().st_size} bytes)")
    print(f"run_task.sh SHA-256 {hashlib.sha256(runner).hexdigest()}")


if __name__ == "__main__":
    main()
