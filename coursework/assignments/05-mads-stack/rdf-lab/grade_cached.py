"""Replay the original SPARQL host grader offline with real, predownloaded dependencies."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path, help="prepared A5 lab with tasks/ and starter_code/")
    parser.add_argument("candidate", type=Path)
    parser.add_argument("wheels", type=Path, help="Linux x86-64 wheelhouse, including uv 0.9.5")
    parser.add_argument("python_root", type=Path, help="unpacked Linux x86-64 CPython 3.13.9 prefix")
    parser.add_argument("out", type=Path, help="new output directory")
    args = parser.parse_args()
    task = args.lab.resolve() / "tasks/sparql-university"
    config = tomllib.loads((task / "task.toml").read_text())
    grade = (args.lab / "starter_code/evaluation_scripts/grade_tb.sh").resolve(strict=True)
    python_root = args.python_root.resolve(strict=True)
    interpreter = "bin/python3.13"
    if not (python_root / interpreter).is_file():
        parser.error(f"Missing {interpreter} under the selected prefix.")
    wheels = args.wheels.resolve(strict=True)
    installers = list(wheels.glob("uv-0.9.5-*.whl"))
    if len(installers) != 1:
        parser.error("Expected exactly one uv 0.9.5 Linux wheel in the wheelhouse.")
    source = args.candidate.resolve(strict=True)
    out = args.out.resolve()
    out.mkdir()
    image = config["environment"]["docker_image"]
    with tempfile.TemporaryDirectory() as tmp:
        tools = Path(tmp)
        with zipfile.ZipFile(installers[0]) as wheel:
            for name in ("uv", "uvx"):
                member = next(path for path in wheel.namelist() if path.endswith(".data/scripts/" + name))
                with wheel.open(member) as src, (tools / name).open("wb") as dest:
                    shutil.copyfileobj(src, dest)
                (tools / name).chmod(0o755)
        (tools / "env").write_text('export PATH="/root/.local/bin:/opt/classroom-python/bin:$PATH"\n')
        container = subprocess.check_output([
            "docker", "run", "-d", "--network", "none", "--cpus", "1", "--memory", "2g",
            "-v", f"{tools}:/root/.local/bin:ro", "-v", f"{wheels}:/opt/wheels:ro",
            "-v", f"{python_root}:/opt/classroom-python:ro", "-e", "UV_NO_INDEX=1",
            "-e", "UV_FIND_LINKS=/opt/wheels", "-e", "UV_OFFLINE=1", "-e", "UV_PYTHON_DOWNLOADS=never",
            "--entrypoint", "sh", image, "-c", "exec sleep infinity",
        ], text=True).strip()
        try:
            def version(executable):
                return subprocess.check_output(["docker", "exec", container, executable, "--version"], text=True).strip()

            versions = {"python": version("/opt/classroom-python/" + interpreter), "uv": version("/root/.local/bin/uv")}
            if versions["python"] != "Python 3.13.9" or versions["uv"].split()[:2] != ["uv", "0.9.5"]:
                raise RuntimeError(f"Unexpected verifier dependencies: {versions}")
            subprocess.run(["docker", "cp", str(source), container + ":/app/solution.sparql"], check=True)
            logs = out / "grading"
            subprocess.run(["bash", grade, container, task / "tests", "/app",
                            str(int(config["verifier"]["timeout_sec"])), logs], check=True)
            reward = float((logs / "reward.txt").read_text())
            report = logs / "verifier/ctrf.json"
            if not report.exists():
                raise RuntimeError(f"No pytest result. Read {logs / 'verifier/test-stdout.txt'}")
            summary = json.loads(report.read_text())["results"]["summary"]
            result = {"image": image, "network": "none", "versions": versions,
                      "candidate_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
                      "reward": reward, "tests": {k: summary[k] for k in ("tests", "passed", "failed", "skipped")}}
            (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
            print(json.dumps(result))
            return int(reward <= 0)
        finally:
            subprocess.run(["docker", "rm", "-f", container], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    raise SystemExit(main())
