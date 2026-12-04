"""Write a deterministic set of synthetic repository-maintenance messages for the serving client."""
import argparse
import json
from pathlib import Path
import random


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rng = random.Random(2680)
    rows = []
    modules = ("playlist", "library", "catalog", "album", "importer", "exporter", "stream", "artist")
    for trial in range(12):
        lines = [f"Review the following local unit test records for data set {trial}. Summarize the failing test names."]
        for i in range(430):
            module = rng.choice(modules)
            status = rng.choice(("passed", "passed", "failed"))
            lines.append(f"case {trial}-{i}: tests/test_{module}.py, expected record {rng.randrange(1000)}, status={status}.")
        rows.append({"conversations": [{"from": "human", "value": "\n".join(lines)},
                                       {"from": "gpt", "value": "I will summarize the supplied test records."}]})
    with args.output.open("x") as out:
        json.dump(rows, out)
        out.write("\n")


if __name__ == "__main__":
    main()
