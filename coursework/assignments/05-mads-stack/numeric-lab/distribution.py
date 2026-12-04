"""Construct a discrete distribution with both KL divergences close to ten nats."""
import argparse
import math
from pathlib import Path

import numpy as np


def divergence(group_size, vocabulary):
    return (group_size - 1) * math.log(group_size) / vocabulary


def construct(vocabulary=150_000, target=10.0):
    if vocabulary < 2 or not 0 <= target <= divergence(vocabulary - 1, vocabulary):
        raise ValueError("Target is outside this construction's range")
    low, high = 1, vocabulary - 1
    while low < high:
        middle = (low + high) // 2
        if divergence(middle, vocabulary) < target:
            low = middle + 1
        else:
            high = middle
    size = min({max(1, low - 1), low}, key=lambda m: abs(divergence(m, vocabulary) - target))
    # Swap the uniform masses of a singleton and a group of size m.
    probabilities = np.full(vocabulary, 1 / vocabulary)
    probabilities[0] = size / vocabulary
    probabilities[1:size + 1] = 1 / (vocabulary * size)
    return probabilities, size


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    distribution, size = construct()
    with args.output.open("xb") as out:
        np.save(out, distribution)
    print(f"m={size}, KL={divergence(size, len(distribution)):.9f}")
