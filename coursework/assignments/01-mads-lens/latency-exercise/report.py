"""Summarize the first visible token latency recorded by the serving experiment."""
import json
from pathlib import Path


def median_seconds(samples):
    values = sorted(samples)
    if not values:
        raise ValueError("no observations")
    return values[len(values) // 2]


if __name__ == "__main__":
    groups = json.loads(Path(__file__).with_name("timings.json").read_text())
    for name, values in groups.items():
        print(f"{name}: {median_seconds(values):.3f} s")
