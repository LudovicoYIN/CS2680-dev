"""Fit height-normalized Lorentzian peaks to the graphene.dat exercise using the standard library."""
import argparse
import json
import math
from pathlib import Path


WINDOWS = {"course": {"G": (1500, 1700), "2D": (2500, 2900)},
           "narrow": {"G": (1530, 1630), "2D": (2595, 2745)}}


def read_spectrum(path):
    points = []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        raw, intensity = (float(s.replace(",", ".")) for s in line.split())
        if raw <= 0 or not all(map(math.isfinite, (raw, intensity))):
            raise ValueError(f"Invalid spectrum value on line {i}")
        points.append((1e7 / raw, intensity))
    return points


def fit_peak(points, bounds):
    lo, hi = bounds
    selected = [(x, y) for x, y in points if lo < x < hi]
    if len(selected) < 8:
        raise ValueError(f"Too few points in {bounds}")
    xs, ys = zip(*selected)
    mean_y = sum(ys) / len(ys)

    def estimate(center, width):
        shape = [1 / (1 + ((x - center) / width) ** 2) for x in xs]
        mean_shape = sum(shape) / len(shape)
        variance = sum((v - mean_shape) ** 2 for v in shape)
        height = sum((v - mean_shape) * (y - mean_y) for v, y in zip(shape, ys)) / variance
        offset = mean_y - height * mean_shape
        residual = sum((y - offset - height * v) ** 2 for v, y in zip(shape, ys))
        return residual, center, width, height, offset

    guess = xs[ys.index(max(ys))]
    if guess in (min(xs), max(xs)):
        raise ValueError(f"Peak maximum is at the edge of {bounds}")
    best = min(estimate(guess, (hi - lo) * fraction) for fraction in (.025, .05, .1, .2))
    center_step = width_step = (hi - lo) / 16
    while max(center_step, width_step) > 0.0001:
        _, center, width, _, _ = best
        trial = min(estimate(center + dx, width + dw)
                    for dx in (-center_step, 0, center_step)
                    for dw in (-width_step, 0, width_step)
                    if lo < center + dx < hi and 0 < width + dw < hi - lo)
        if trial[0] < best[0]:
            best = trial
        else:
            center_step /= 2
            width_step /= 2
    error, center, width, height, offset = best
    if height <= 0:
        raise ValueError("The fitted feature is not a positive peak.")
    return dict(x0=center, gamma=width, amplitude=height, offset=offset), math.sqrt(error / len(xs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--window", choices=WINDOWS, default="course")
    args = parser.parse_args()
    points = read_spectrum(args.input)
    result = {}
    for name, bounds in WINDOWS[args.window].items():
        result[name], rms = fit_peak(points, bounds)
        print(f"{name}: {bounds} cm^-1, residual RMS {rms:.2f}")
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
