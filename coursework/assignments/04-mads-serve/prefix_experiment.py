"""Counterbalanced, single-slot prefix reuse experiment using identical prompts."""
import json
from statistics import median
from probe import CASES, measure

endpoint = "http://127.0.0.1:18309"
prefix = "".join(f"Archive line {i}: reference label AMBER.\n" for i in range(220))
prefix += "\nIgnore the archive above. Complete the following task.\n"
rows = []
for reuse in (False, True, True, False):
    measure(endpoint, CASES[-1], cache=reuse, prefix=prefix)
    for case in CASES:
        rows.append({"reuse": reuse, **measure(endpoint, case, cache=reuse, prefix=prefix)})
summary = {}
for reuse in (False, True):
    group = [r for r in rows if r["reuse"] == reuse]
    summary[str(reuse)] = {"passed": sum(r["correct"] for r in group), "n": len(group),
                           "median_first_visible_s": median(r["first_visible_s"] for r in group)}
print(json.dumps({"summary": summary, "requests": rows}, indent=2))
