"""Compare original code, the upstream fix, and a fresh agent run on four isolated cases."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent


def verify(name, patch=None):
    command = ["bash", str(ROOT / "verify.sh"), name]
    if patch is not None:
        command.append(str(patch))
    result = subprocess.run(command, capture_output=True, text=True)
    # The verifier's exit code is nonzero for legitimate baseline failures.
    try:
        return json.loads(result.stdout)
    except ValueError as error:
        raise RuntimeError(f"{name}: verifier did not produce results: {result.stderr[-800:]}") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory for patches, private traces and results")
    parser.add_argument("--agent", type=Path, default=ROOT.parent / "madsLoop.py")
    parser.add_argument("--model-url", required=True, help="OpenAI-compatible base URL accessible from Docker bridge")
    parser.add_argument("--model", default="course-local")
    parser.add_argument("--case", action="append", help="Run only this instance ID. Repeat to select several.")
    parser.add_argument("--regression-first", action="store_true")
    parser.add_argument("--review-from", type=Path, help="Run an independent review of each saved model candidate in this trial directory")
    parser.add_argument("--cases-file", type=Path, default=ROOT / "cases.json")
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir()
    summary = {}
    cases = json.loads(args.cases_file.read_text()).values()
    if args.case and set(args.case) - {row["instance_id"] for row in cases}:
        parser.error("Unknown case")
    for case in cases:
        name = case["instance_id"]
        if args.case and name not in args.case:
            continue
        trial = out / name
        trial.mkdir()
        baseline = verify(name)
        gold = verify(name, ROOT / "tasks" / name / "gold.diff")
        if not all(gold.values()) or all(baseline.values()):
            raise RuntimeError(f"Invalid reference verdict for {name}")
        command = ["docker", "run", "--rm", "-v", f"{args.agent.resolve()}:/lab/madsLoop.py:ro",
                   "-v", f"{trial}:/out", "-w", "/out", "-e", f"COURSE_BASE_URL={args.model_url}",
                   "-e", f"COURSE_MODEL={args.model}", "--entrypoint", "sh", case["docker_image"],
                   "-ec", 'prompt=$1; shift; python /lab/madsLoop.py --log -p "$prompt" /app "$@" && git -C /app diff > /out/agent.diff',
                   "runner", case["problem_statement"]]
        if args.review_from:
            previous = (args.review_from / name / "agent.diff").resolve(strict=True)
            command[3:3] = ["-v", f"{previous}:/lab/previous.diff:ro"]
            command.extend(["--review-patch", "/lab/previous.diff"])
        if args.regression_first:
            command.append("--regression-first")
        subprocess.run(command, check=True)
        patch = trial / "agent.diff"
        summary[name] = {"baseline": baseline, "gold": gold, "agent": verify(name, patch), "patch_bytes": patch.stat().st_size}
        (out / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(name, summary[name]["agent"], flush=True)


if __name__ == "__main__":
    main()
