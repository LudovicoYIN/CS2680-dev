"""Run the same validated workload against each local 3090 serving configuration in turn."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent


def gpu_state():
    fields = "name,driver_version,memory.used,memory.total,temperature.gpu,power.draw"
    return subprocess.check_output(
        ["nvidia-smi", "--query-gpu=" + fields, "--format=csv"], text=True
    ).strip().splitlines()


def wait_for_server(process, endpoint):
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Server exited during startup with code {process.returncode}.")
        try:
            with urlopen(endpoint + "/health", timeout=2) as response:
                if json.load(response).get("status") == "ok":
                    return
        except (URLError, TimeoutError, ValueError):
            pass
        time.sleep(1)
    raise TimeoutError("The server did not become ready within 180 seconds.")


def measure(profile, out, env, endpoint):
    report = {"profile": profile, "before": gpu_state(), "measurements": []}
    with (out / "server.log").open("x") as log:
        process = subprocess.Popen(["bash", str(HERE / "serve_3090.sh"), profile],
                                   env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            start = time.monotonic()
            wait_for_server(process, endpoint)
            report["startup_s"] = time.monotonic() - start
            report["loaded"] = gpu_state()
            for workers in (1, 2):
                destination = out / f"workers-{workers}.json"
                subprocess.run([sys.executable, str(HERE / "decode_benchmark.py"),
                                "--endpoint", endpoint, "--workers", str(workers),
                                "--out", str(destination)], check=True, timeout=600)
                report["measurements"].append(json.loads(destination.read_text())["summary"])
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as error:
            report["error"] = str(error)
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=25)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for the study")
    parser.add_argument("--port", type=int, default=18314)
    parser.add_argument("--profiles", nargs="+", default=["baseline", "parallel2", "draft", "baseline"],
                        choices=["baseline", "parallel2", "draft"])
    args = parser.parse_args()
    for name in ["MODEL"] + (["DRAFT_MODEL"] if "draft" in args.profiles else []):
        if not Path(os.environ.get(name, "")).is_file():
            parser.error(f"Set {name} to an existing GGUF.")
    # Do not connect the measurement client to an unrelated process already using this port.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", args.port))
    args.output.mkdir()
    endpoint = f"http://127.0.0.1:{args.port}"
    env = {**os.environ, "PORT": str(args.port)}
    study = {"target": Path(env["MODEL"]).name, "conditions": []}
    for index, profile in enumerate(args.profiles):
        out = args.output / f"{index + 1}-{profile}"
        out.mkdir()
        study["conditions"].append(measure(profile, out, env, endpoint))
        (args.output / "study.json").write_text(json.dumps(study, indent=2) + "\n")
    return int(any("error" in condition for condition in study["conditions"]))


if __name__ == "__main__":
    raise SystemExit(main())
