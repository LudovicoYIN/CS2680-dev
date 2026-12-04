"""Reproduce the context fallback from an A5 chess run's observations against a local chat endpoint."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

from openai import OpenAI


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("starter", type=Path, help="freshly prepared starter_code with the updated src/")
    p.add_argument("trace", type=Path, help="the chess task's original run.jsonl")
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", default="course-local")
    args = p.parse_args()
    sys.path.insert(0, str(args.starter.resolve(strict=True)))
    from src.repository_solver import complete_with_context_retry

    rows = [json.loads(s) for s in args.trace.read_text().splitlines()]
    tools = [r for r in rows if r["event"] == "tool_result"]
    output = [r["result"] for r in tools if r["tool_name"] == "run_python" and r.get("result")]
    filename = next(line.removeprefix("./") for r in tools if r["tool_name"] == "files"
                    for line in r["result"].splitlines() if line.endswith(".png"))
    dimensions = next(r["result"] for r in tools if r["tool_name"] == "run_python" and "RGB" in r["result"])
    width, height, mode = re.search(r"\((\d+), (\d+)\) (RGBA?)", dimensions).groups()
    question = "Name the PNG file that was inspected. Return just its filename."
    messages = [{"role": "system", "content": "Use the supplied workspace evidence to answer precisely."},
                {"role": "user", "content": question}]
    messages.extend({"role": "user", "content": s} for s in output)
    before = len(messages)
    client = OpenAI(base_url=args.base_url, api_key=os.getenv("CS2680_API_KEY", "local-course"), max_retries=0)
    reply = complete_with_context_retry(client, messages, question,
        [f"The inspected path was {filename}.", f"Dimensions read by the tool: {width} by {height}, {mode}."], 480,
        model=args.model, temperature=0, max_tokens=18,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}})
    print(json.dumps({"messages_before": before, "messages_after": len(messages),
                      "reply": reply.choices[0].message.content, "usage": reply.usage.model_dump()}, indent=2))


if __name__ == "__main__":
    main()
