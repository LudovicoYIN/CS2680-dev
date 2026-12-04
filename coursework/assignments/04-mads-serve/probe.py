"""Measure a local llama.cpp chat server with three deterministic correctness probes."""
import argparse
import concurrent.futures
import json
import statistics
import time
import urllib.request

CASES = [
    ("Return only the integer result of 17 * 23.", "391"),
    ("Reverse the ASCII string 'stressed'. Return just the result.", "desserts"),
    ("Output only the JSON array [2,3,5] without whitespace.", "[2,3,5]"),
]


def measure(endpoint, case, cache=True, prefix=""):
    prompt, expected = case
    payload = {"model": "course-local", "messages": [{"role": "user", "content": prefix + prompt}],
               "cache_prompt": cache, "temperature": 0, "seed": 23, "max_tokens": 128, "stream": True,
               "stream_options": {"include_usage": True},
               "chat_template_kwargs": {"enable_thinking": False}}
    request = urllib.request.Request(endpoint + "/v1/chat/completions", json.dumps(payload).encode(),
                                     {"Content-Type": "application/json"})
    start = time.monotonic()
    first = None
    chunks = []
    usage = {}
    with urllib.request.urlopen(request, timeout=180) as response:
        for raw in response:
            if not raw.startswith(b"data: ") or raw.strip() == b"data: [DONE]":
                continue
            event = json.loads(raw[6:])
            if event.get("usage"):
                usage = event["usage"]
            for choice in event.get("choices", []):
                content = choice.get("delta", {}).get("content") or ""
                if content:
                    if first is None:
                        first = time.monotonic() - start
                    chunks.append(content)
    answer = "".join(chunks).strip()
    return {"prompt": prompt, "answer": answer, "expected": expected, "correct": answer == expected,
            "first_visible_s": first, "elapsed_s": time.monotonic() - start, "usage": usage}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--endpoint", default="http://127.0.0.1:18309")
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(lambda case: measure(args.endpoint, case), CASES * args.repeats))
    print(json.dumps({"workers": args.workers, "wall_s": time.monotonic() - start,
                      "passed": sum(r["correct"] for r in rows), "requests": rows,
                      "median_latency_s": statistics.median(r["elapsed_s"] for r in rows)}, indent=2))
