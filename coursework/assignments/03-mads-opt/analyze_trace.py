"""Summarize an A3 agent trace without printing prompts, code, or tool arguments."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path


def summarize(path, after_turn=None):
    requests = []
    tools = Counter()
    first_edit = None
    started = ended = None
    with path.open() as stream:
        for line in stream:
            event = json.loads(line)
            kind = event["event"]
            if kind == "api_request":
                requests.append((event["iteration"], event["prompt_tokens"], event["completion_tokens"]))
            elif kind == "run_start":
                started = datetime.fromisoformat(event["timestamp"])
            elif kind == "run_end":
                ended = datetime.fromisoformat(event["timestamp"])
                stop_reason = event["reason"]
            elif kind == "tool_result":
                tool = event["tool_name"]
                tools[tool] += 1
                if first_edit is None and tool in {"replace", "create"} and not event["is_error"]:
                    first_edit = event["iteration"]
    if started is None or ended is None:
        raise ValueError(f"{path} needs a complete run_start and run_end pair")
    summary = {
        "requests": len(requests),
        "input_tokens": sum(row[1] for row in requests),
        "output_tokens": sum(row[2] for row in requests),
        "seconds_between_run_events": (ended - started).total_seconds(),
        "first_successful_edit_turn": first_edit,
        "input_tokens_through_first_edit": (
            sum(count for turn, count, _ in requests if turn <= first_edit) if first_edit is not None else None),
        "tool_results": dict(sorted(tools.items())),
        "stop_reason": stop_reason,
    }

    if after_turn is not None:
        if after_turn < 0:
            raise ValueError("after_turn must be nonnegative")
        tail = [row for row in requests if row[0] > after_turn]
        summary["after_turn"] = {
            "cutoff": after_turn, "requests": len(tail),
            "input_tokens": sum(row[1] for row in tail), "output_tokens": sum(row[2] for row in tail),
        }
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="completed madsOpt_logs/<task>/run.jsonl")
    parser.add_argument("--after-turn", type=int, help="also total model usage after this iteration")
    args = parser.parse_args()
    print(json.dumps(summarize(args.trace, args.after_turn), indent=2))
