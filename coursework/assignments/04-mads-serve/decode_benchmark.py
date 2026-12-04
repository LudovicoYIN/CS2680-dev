"""Measure JSON-generation throughput while checking every generated record."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from statistics import median
import time
import urllib.request


def measure(endpoint, offset):
    numbers = list(range(offset, offset + 16))
    expected = [{"id": n, "next": n + 1} for n in numbers]
    prompt = ("Return only a JSON array. For each integer in this list, in order, output "
              'an object with two integer fields: "id" is the integer and "next" is the integer plus one. '
              + json.dumps(numbers))
    body = {"model": "course-local", "messages": [{"role": "user", "content": prompt}],
            "temperature": 0, "seed": 13, "stream": True,
            "stream_options": {"include_usage": True}, "max_tokens": 680, "cache_prompt": True,
            "chat_template_kwargs": {"enable_thinking": False}}
    request = urllib.request.Request(endpoint.rstrip("/") + "/v1/chat/completions",
                                    json.dumps(body).encode(), {"Content-Type": "application/json"})
    start = time.perf_counter()
    first = None
    pieces = []
    usage = {}
    timings = {}
    with urllib.request.urlopen(request, timeout=180) as response:
        for line in response:
            if not line.startswith(b"data:"):
                continue
            chunk = line[5:].strip()
            if chunk == b"[DONE]":
                break
            event = json.loads(chunk)
            if event.get("usage"):
                usage = event["usage"]
            if event.get("timings"):
                timings = event["timings"]
            for choice in event.get("choices", []):
                content = choice.get("delta", {}).get("content")
                if content:
                    if first is None:
                        first = time.perf_counter() - start
                    pieces.append(content)
    answer = "".join(pieces).strip()
    try:
        correct = json.loads(answer) == expected
    except ValueError:
        correct = False
    return {"offset": offset, "correct": correct, "first_visible_s": first,
            "wall_s": time.perf_counter() - start, "usage": usage, "timings": timings, "answer": answer}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18309")
    parser.add_argument("--workers", type=int, choices=(1, 2), default=1)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output file")
    measure(args.endpoint, 3)
    start = time.perf_counter()
    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda i: measure(args.endpoint, i), (21, 43, 65, 87)))
    total_s = time.perf_counter() - start
    tokens = sum(r["usage"]["completion_tokens"] for r in rows)
    first = [r["first_visible_s"] for r in rows if r["first_visible_s"] is not None]
    summary = {"workers": args.workers, "correct": sum(r["correct"] for r in rows), "n": len(rows),
               "wall_s": total_s, "completion_tokens": tokens, "aggregate_output_tokens_s": tokens / total_s,
               "median_first_visible_s": median(first) if first else None}
    with args.out.open("x") as out:
        json.dump({"summary": summary, "requests": rows}, out, indent=2)
        out.write("\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
