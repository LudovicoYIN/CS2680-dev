"""Plan inference batches using the public cost model supplied in the Terminal-Bench exercise."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

# Limits for cost, padding ratio, p95 latency and sequential time in the public instructions.
BUDGETS = ((3.0e11, 0.055, 2.1e6, 2.7e8), (4.8e10, 0.15, 2.1e5, 3.2e7))
METRICS = ("cost", "pad_ratio", "p95_latency_ms", "sequential_timecost")


def aligned(length):
    return (length + 63) // 64 * 64


def shape_limits(buckets):
    counts = Counter(aligned(r["prompt_len"]) for bucket in buckets for r in bucket)
    sizes = sorted(counts)
    while len(sizes) > 8:
        # Merging into the next bigger shape spends this many extra prefill positions.
        index = min(range(len(sizes) - 1), key=lambda i: counts[sizes[i]] * (sizes[i + 1] - sizes[i]))
        counts[sizes[index + 1]] += counts[sizes[index]]
        sizes.pop(index)
    return sizes


def pack(records, limits, model, budget):
    grouped = defaultdict(list)
    for record in records:
        grouped[aligned(record["prompt_len"])].append(record)
    tokens = sum(r["prompt_len"] + r["gen_len"] for r in records)
    plan = []
    for length, group in sorted(grouped.items()):
        group.sort(key=lambda r: (r["gen_len"], r["request_id"]))
        shape = {"seq_align": next(s for s in limits if s >= length), "heads_align": 32, "hidden_align": 4096}
        best, predecessor = [0.0], []
        for end in range(1, len(group) + 1):
            choices = []
            for start in range(max(0, end - 32), end):
                stats = model.batch_metrics(group[start:end])
                cost = stats["cost"] + model.c.Kbatch_overhead_cost
                elapsed = max(stats["latencies"]) + model.c.Tbatch_overhead_ms
                score = cost / budget[0] + stats["pad_tokens"] / (tokens * budget[1]) + 0.25 * elapsed / budget[3]
                choices.append((best[start] + score, start))
            score, start = min(choices)
            best.append(score)
            predecessor.append(start)
        end = len(group)
        while end:
            start = predecessor[end - 1]
            for record in group[start:end]:
                plan.append({"request_id": record["request_id"], "batch_id": f"b-{length}-{start}", "shape": shape})
            end = start
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task_file", type=Path, help="directory containing input_data/ and scripts/cost_model.py")
    parser.add_argument("output", type=Path, help="new directory for both plan files")
    args = parser.parse_args()
    sys.path.insert(0, str(args.task_file.resolve() / "scripts"))
    from cost_model import CostModel

    buckets = []
    for i in (1, 2):
        source = args.task_file / "input_data" / f"requests_bucket_{i}.jsonl"
        buckets.append([json.loads(line) for line in source.read_text().splitlines()])
    model = CostModel(64)
    limits = shape_limits(buckets)
    report = {"shared_shapes": limits, "buckets": []}
    args.output.mkdir()
    for index, (records, budget) in enumerate(zip(buckets, BUDGETS), 1):
        plan = pack(records, limits, model, budget)
        stats = model.plan_metrics({r["request_id"]: r for r in records}, plan)
        with (args.output / f"plan_b{index}.jsonl").open("x") as out:
            for item in plan:
                out.write(json.dumps(item) + "\n")
        report["buckets"].append({"requests": len(records), "batches": len({r["batch_id"] for r in plan}),
                                  "measured": {key: stats[key] for key in METRICS},
                                  "limits": dict(zip(METRICS, budget))})
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
