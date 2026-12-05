"""Prepare the A5 starter and a host-only selection of public, benign course exercises."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

REVISION = "69671fbaac6d67a7ef0dfec016cc38a64ef7a77c"
CASES = ("cancel-async-tasks", "log-summary-date-ranges", "largest-eigenval", "distribution-search",
         "llm-inference-batching-scheduler", "constraints-scheduling", "multi-source-data-merger", "overfull-hbox",
         "prove-plus-comm", "regex-log", "chess-best-move", "raman-fitting", "query-optimize",
         "sparql-university", "adaptive-rejection-sampler", "bn-fit-modify", "financial-document-processor",
         "reshard-c4-data", "pytorch-model-cli", "rstan-to-pystan")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path, help="terminal-bench-2 Git checkout containing the pinned revision")
    parser.add_argument("destination", type=Path, help="new directory for the agent and the separate verifier inputs")
    parser.add_argument("cases", nargs="+", choices=CASES)
    parser.add_argument("--frozen-submission", action="store_true",
                        help="use the archived src/ and engine/ from the four-system-task run")
    args = parser.parse_args()
    catalog = args.catalog.resolve()
    root = args.destination.resolve()
    if root.exists():
        parser.error("Choose a new experiment directory")
    here = Path(__file__).resolve().parent
    package = here.parents[2] / "doc/origin-doc/assignments/assignment5.tar.gz"
    entries = [f"{case}/{part}" for case in dict.fromkeys(args.cases) for part in ("instruction.md", "task.toml", "tests")]
    # git archive reads the fixed revision, even if the user's checkout contains local edits.
    archive = subprocess.check_output(["git", "-C", str(catalog), "archive", REVISION, "--", *entries])
    host_data = root / "tasks"
    host_data.mkdir(parents=True)
    subprocess.run(["tar", "-xf", "-", "-C", str(host_data)], input=archive, check=True)
    starter = root / "starter_code"
    with tarfile.open(package) as tar:
        prefix = "assignment5/starter_code/"
        for member in tar.getmembers():
            if not member.isfile() or not member.name.startswith(prefix):
                continue
            file = (starter / member.name[len(prefix):]).resolve()
            if not file.is_relative_to(starter):
                raise ValueError("Unexpected starter archive path")
            file.parent.mkdir(parents=True, exist_ok=True)
            with tar.extractfile(member) as stream, file.open("xb") as out:
                shutil.copyfileobj(stream, out)
            file.chmod(member.mode & 0o777)
    if args.frozen_submission:
        subprocess.run(["unzip", "-oq", str(here / "results/submission.zip")], cwd=starter, check=True)
    else:
        for source in (here / "agentic_loop.py", here / "check_program.py", here.parent / "03-mads-opt/repository_solver.py"):
            shutil.copy2(source, starter / "src" / source.name)
    (starter / "dispatcher/student_name.json").write_text(json.dumps({"first_name": "Course", "last_name": "Lab"}))
    for case in args.cases:
        if not (host_data / case / "tests/test.sh").is_file():
            raise ValueError(f"Verifier inputs missing for {case}")
    print(starter)


if __name__ == "__main__":
    main()
