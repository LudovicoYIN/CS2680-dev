"""Start a loopback SGLang server, check its advertised model, and measure streamed replies and request concurrency."""
import argparse
import json
import os
from pathlib import Path
import signal
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request


def get_json(url):
    with urllib.request.urlopen(url, timeout=3) as response:
        return json.load(response)


def ask(endpoint, model, prompt, expected):
    payload = {
        "model": model, "messages": [{"role": "user", "content": prompt}],
        "temperature": 0, "max_tokens": 96, "stream": True,
        "stream_options": {"include_usage": True}, "chat_template_kwargs": {"enable_thinking": False},
    }
    request = urllib.request.Request(endpoint + "/v1/chat/completions", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
    start = time.monotonic()
    first = None
    answer = []
    usage = {}
    with urllib.request.urlopen(request, timeout=90) as response:
        for line in response:
            if not line.startswith(b"data:") or line[5:].strip() == b"[DONE]":
                continue
            event = json.loads(line[5:])
            if event.get("usage"):
                usage = event["usage"]
            for choice in event.get("choices", []):
                token = choice["delta"].get("content")
                if token:
                    if first is None:
                        first = time.monotonic() - start
                    answer.append(token)
    content = "".join(answer).strip()
    return dict(prompt=prompt, expected=expected, answer=content, correct=content == expected,
                first_visible_seconds=first, elapsed_seconds=time.monotonic()-start, usage=usage)


def build_environment(python):
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
           "TOKENIZERS_PARALLELISM": "false"}
    path = [str(python.parent)]
    nvcc = shutil.which("nvcc", path=env.get("PATH"))
    cuda = Path(env.get("CUDA_HOME") or (Path(nvcc).resolve().parents[1] if nvcc else "/usr/local/cuda"))
    if (cuda / "bin/nvcc").is_file():
        env["CUDA_HOME"] = str(cuda)
        path.append(str(cuda / "bin"))
    env["PATH"] = os.pathsep.join([*path, env.get("PATH", "")])
    return env


def gpu_snapshot():
    return subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader"],
        text=True, timeout=10).strip().splitlines()


def benchmark(python, model, model_id, endpoint, env, directory):
    runs = []
    for label, concurrency in [("serial", 1), ("parallel", 2), ("serial-repeat", 1)]:
        output = directory / f"bench-{label}.jsonl"
        options = ["--backend", "sglang", "--base-url", endpoint, "--model", model_id,
                   "--tokenizer", str(model), "--dataset-name", "random-ids",
                   "--random-input-len", "128", "--random-output-len", "16",
                   "--random-range-ratio", "1", "--num-prompts", "8",
                   "--warmup-requests", "1", "--max-concurrency", str(concurrency),
                   "--seed", "2680", "--disable-tqdm", "--flush-cache", "--output-file", str(output.resolve())]
        with (directory / f"bench-{label}.log").open("x") as log:
            run = subprocess.run([python, "-m", "sglang.benchmark.serving", *options], env=env,
                                 stdout=log, stderr=subprocess.STDOUT, timeout=120)
        runs.append({"label": label, "max_concurrency": concurrency, "exit_code": run.returncode,
                     "metrics_file": output.name if output.is_file() else None})
        if run.returncode or not output.is_file():
            break
    return runs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("output", type=Path, help="new output directory")
    parser.add_argument("--python", required=True, type=Path, help="Python inside the SGLang environment")
    parser.add_argument("--port", type=int, default=0, help="loopback port (0 selects a free port)")
    args = parser.parse_args()
    python = args.python.absolute()
    model = args.model.resolve(strict=True)
    with socket.socket() as port_check:
        port_check.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        port_check.bind(("127.0.0.1", args.port))
        port = port_check.getsockname()[1]
    args.output.mkdir()
    endpoint = f"http://127.0.0.1:{port}"
    flags = ["--host", "127.0.0.1", "--port", str(port), "--dtype", "bfloat16",
             "--context-length", "4096", "--mem-fraction-static", "0.70",
             "--language-only", "--cuda-graph-backend-decode", "disabled",
             "--cuda-graph-backend-prefill", "disabled", "--attention-backend", "triton", "--sampling-backend", "pytorch"]
    env = build_environment(python)
    version = subprocess.check_output([python, "-c",
        "from importlib.metadata import version; print(version('sglang'))"], text=True).strip()
    record = {"sglang_version": version, "model_directory": model.name, "flags": flags, "requests": [],
              "gpu_before": gpu_snapshot()}
    with (args.output / "server.log").open("xb") as log:
        proc = subprocess.Popen([python, "-m", "sglang.launch_server", "--model-path", model, *flags],
                                env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            start = time.monotonic()
            while time.monotonic() - start < 480:
                if proc.poll() is not None:
                    raise RuntimeError(f"Server exited with code {proc.returncode}. See server.log.")
                try:
                    with urllib.request.urlopen(endpoint + "/health", timeout=5) as health:
                        if health.status != 200:
                            raise OSError("The server is still warming up.")
                    model_id = get_json(endpoint + "/v1/models")["data"][0]["id"]
                    break
                except (OSError, KeyError, IndexError):
                    time.sleep(2)
            else:
                raise RuntimeError("Model endpoint did not become ready within 480 seconds.")
            record["startup_seconds"] = time.monotonic() - start
            record["advertised_model"] = Path(model_id).name
            record["gpu_loaded"] = gpu_snapshot()
            for prompt, expected in [
                ("What is 17 times 23? Return only the integer.", "391"),
                ("Reverse the ASCII string 'stressed'. Return just the result.", "desserts"),
                ("Output only the JSON array [2,3,5] without whitespace.", "[2,3,5]"),
            ]:
                record["requests"].append(ask(endpoint, model_id, prompt, expected))
            record["benchmarks"] = benchmark(python, model, model_id, endpoint, env, args.output)
        except Exception as error:
            record["error"] = str(error)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                proc.wait(timeout=25)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
            record["gpu_after"] = gpu_snapshot()
            record["correct"] = sum(r["correct"] for r in record["requests"])
            (args.output / "results.json").write_text(json.dumps(record, indent=2)+"\n")
    runs = record.get("benchmarks", [])
    return int("error" in record or record["correct"] != 3 or len(runs) != 3
               or any(run["exit_code"] or not run["metrics_file"] for run in runs))


if __name__ == "__main__":
    raise SystemExit(main())
