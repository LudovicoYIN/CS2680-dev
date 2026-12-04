"""Replay the keyword-validation case in a new directory using the course task metadata."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def decode_field(text):
    # Some entries encode the entire string as a second JSON document.
    try:
        decoded = json.loads(text)
    except ValueError:
        return text
    return decoded if isinstance(decoded, str) else text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", type=Path, help="course evaluation_scripts/agent_task_input.json")
    parser.add_argument("directory", type=Path, help="new, empty experiment directory")
    args = parser.parse_args()
    row = next(iter(json.loads(args.tasks.read_text()).values()))
    if row["repo"] != "ansible/ansible" or row["base_commit"] != "f533d46572113655a0a698beab4b38671744a458":
        parser.error("Choose the Assignment 2 public task file.")
    run_dir = args.directory.resolve()
    run_dir.mkdir()
    checkout = run_dir / "checkout"
    subprocess.run(["git", "init", "-q", str(checkout)], check=True)
    subprocess.run(["git", "fetch", "--depth=1", "https://github.com/ansible/ansible.git", row["base_commit"]], cwd=checkout, check=True)
    subprocess.run(["git", "checkout", "--detach", "FETCH_HEAD"], cwd=checkout, check=True)
    prompt = "\n\n".join(decode_field(row[k]) for k in ("problem_statement", "requirements", "interface"))
    agent = Path(__file__).with_name("madsLoop.py").resolve()
    result = subprocess.run([sys.executable, str(agent), "--log", "--max-iterations", "32", "-p", prompt, str(checkout)], cwd=run_dir)
    with (run_dir / "agent.patch").open("wb") as diff:
        subprocess.run(["git", "diff"], cwd=checkout, stdout=diff, check=True)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
