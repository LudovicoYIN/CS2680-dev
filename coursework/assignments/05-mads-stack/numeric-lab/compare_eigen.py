"""Pair timings on identical matrices and check both eigen-residual and spectral radius."""
import json
from statistics import median
from time import perf_counter_ns

import numpy as np

from eigen import find_dominant_eigenvalue_and_eigenvector


def reference(matrix):
    values, vectors = np.linalg.eig(matrix)
    index = np.argmax(np.abs(values))
    return values[index], vectors[:, index]


def compare():
    rng = np.random.default_rng(2680)
    rows = []
    for size in range(2, 11):
        timings = {"reference": [], "candidate": []}
        worst_residual = 0.0
        solvers = [("candidate", find_dominant_eigenvalue_and_eigenvector), ("reference", reference)]
        for iteration in range(102):
            matrix = rng.standard_normal((size, size))
            answers = {}
            for name, solve in solvers[::1 if iteration % 2 == 0 else -1]:
                start = perf_counter_ns()
                answers[name] = solve(matrix)
                elapsed = perf_counter_ns() - start
                if iteration >= 2:
                    timings[name].append(elapsed)
            value, vector = answers["candidate"]
            assert not np.allclose(vector, 0)
            assert np.allclose(matrix @ vector, value * vector)
            assert np.isclose(abs(value), abs(answers["reference"][0]))
            worst_residual = max(worst_residual, float(np.linalg.norm(matrix @ vector - value * vector)))
        rows.append({"size": size, "pairs": len(timings["candidate"]),
                     "candidate_median_us": median(timings["candidate"]) / 1000,
                     "reference_median_us": median(timings["reference"]) / 1000,
                     "max_residual": worst_residual})
    return {"numpy": np.__version__, "seed": 2680, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2))
