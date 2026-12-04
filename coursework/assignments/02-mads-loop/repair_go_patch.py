"""Review an existing Go candidate in its disposable task image, then ask the agent to repair it."""
import argparse
from pathlib import Path
import subprocess

from madsLoop import execute, run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("instruction", type=Path)
    parser.add_argument("out", type=Path, help="new directory for the diagnostic, trace and final diff")
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    args.out.mkdir()
    names = subprocess.check_output(["git", "diff", "--name-only", "-z", "HEAD"], cwd=root)
    packages = sorted({str(Path(name.decode()).parent) for name in names.split(b"\x00") if name.endswith(b".go")})
    if not packages:
        parser.error("Apply the candidate patch inside a fresh Go checkout first.")
    reports = []
    for package in packages:
        try:
            result = execute(root, "go_check", {"directory": package})
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result = str(error)
        reports.append(f"Package {package}\n{result}")
    diagnostic = "\n\n".join(reports)
    (args.out / "compiler.txt").write_text(diagnostic)
    prompt = (args.instruction.read_text() + "\nThe workspace contains an earlier candidate. Review its diff, "
              "repair any compiler errors and check the remaining requirements.\n" + diagnostic)
    with (args.out / "trace.jsonl").open("x") as trace:
        run(root, prompt, trace, limit=32)
    with (args.out / "agent.diff").open("xb") as output:
        subprocess.run(["git", "diff", "HEAD"], cwd=root, stdout=output, check=True)


if __name__ == "__main__":
    main()
