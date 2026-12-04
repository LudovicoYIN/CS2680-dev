"""Plot both fit windows and the signed residuals on the recorded spectrum."""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

from fit_peaks import WINDOWS, fit_peak, read_spectrum


def curve(x, fit):
    return fit["offset"] + fit["amplitude"] / (1 + ((x - fit["x0"]) / fit["gamma"]) ** 2)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--font", type=Path, help="optional Chinese font file")
    args = p.parse_args()
    if args.font:
        font_manager.fontManager.addfont(args.font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=args.font).get_name()
    plt.rcParams["axes.unicode_minus"] = False
    points = read_spectrum(args.data)
    fig, axs = plt.subplots(2, 2, figsize=(10, 5.4), sharex="col",
                            gridspec_kw={"height_ratios": [3, 1]}, layout="constrained")
    for col, name in enumerate(("G", "2D")):
        ax, residual = axs[:, col]
        lo, hi = WINDOWS["course"][name]
        data = sorted((x, y) for x, y in points if lo < x < hi)
        xs, ys = zip(*data)
        ax.scatter(xs, ys, s=9, color="#394a58", label="仪器读数")
        for mode, label, color in (("course", "课程窗口", "#007f75"), ("narrow", "窄窗口", "#c65326")):
            bounds = WINDOWS[mode][name]
            fit, _ = fit_peak(points, bounds)
            region = [x for x in xs if bounds[0] < x < bounds[1]]
            line = "-" if mode == "course" else "--"
            ax.plot(region, [curve(x, fit) for x in region], line, lw=2, color=color, label=label)
            residual.plot(region, [y - curve(x, fit) for x, y in data if bounds[0] < x < bounds[1]],
                          line, lw=1.2, color=color)
        ax.set_title(f"{name} 峰", loc="left", fontweight="bold")
        residual.axhline(0, color="#76818a", lw=.6)
        residual.set_xlabel(r"波数（$\mathrm{cm}^{-1}$）")
        for panel in (ax, residual):
            panel.spines[["top", "right"]].set_visible(False)
            panel.grid(axis="y", lw=.5, alpha=.3)
    axs[0, 0].set_ylabel("强度（任意单位）")
    axs[1, 0].set_ylabel("实测减拟合")
    axs[0, 1].legend(frameon=False)
    fig.savefig(args.out, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
