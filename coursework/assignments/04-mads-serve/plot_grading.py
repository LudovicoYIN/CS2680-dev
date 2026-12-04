"""Plot the first and final check pass rates from summarize_run.py's evidence JSON."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--font", type=Path, help="path to a font with Simplified Chinese glyphs")
    args = parser.parse_args()
    if args.font:
        font_manager.fontManager.addfont(args.font)
        plt.rcParams["font.family"] = font_manager.FontProperties(fname=args.font).get_name()
    else:
        plt.rcParams["font.family"] = ["Noto Sans CJK SC", "Microsoft YaHei", "Heiti SC", "sans-serif"]
    report = json.loads(args.summary.read_text())
    cases = sorted(report["cases"], key=lambda case: int(case["task"]))
    fig, ax = plt.subplots(figsize=(8.5, 1.8 + .32 * len(cases)))
    fig.subplots_adjust(left=.28, right=.90, bottom=.09, top=.88)
    first_color, final_color = "#687888", "#007466"
    for y, case in enumerate(cases):
        trials = case["evaluations"]
        if not trials or not trials[0]["checks_total"] or not trials[-1]["checks_total"]:
            ax.text(1.08, y, "无评分", ha="left", va="center", fontsize=9, color=first_color)
            continue
        first, last = trials[0], trials[-1]
        passed = last["checks_total"] - last["checks_failed"]
        initial = 1 - first["checks_failed"] / first["checks_total"]
        final = passed / last["checks_total"]
        ax.plot([initial, final], [y, y], color=first_color, linewidth=1.3)
        ax.scatter(initial, y, s=90, facecolor="white", edgecolor=first_color, zorder=3)
        ax.scatter(final, y, s=27, facecolor=final_color, edgecolor=final_color, zorder=4)
        ax.text(1.08, y, f"{passed}/{last['checks_total']}", va="center", fontsize=9)
    ax.set_yticks(range(len(cases)), [f"{c['task']}   {c['repository'].split('/')[-1]}" for c in cases])
    ax.set_ylim(len(cases) - .3, -.7)
    ax.set_xlim(-.05, 1.25)
    ax.set_xticks([0, .25, .5, .75, 1])
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=1))
    ax.set_xlabel("本题检查通过率")
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dce2e6", linewidth=.8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0, pad=8)
    fig.suptitle("从首次评分到最终提交", x=.06, y=.98, ha="left", fontsize=19, fontweight="bold")
    handles = [Line2D([], [], marker="o", linestyle="", markerfacecolor="white",
                      markeredgecolor=first_color, label="首次评分", markersize=8),
               Line2D([], [], marker="o", linestyle="", color=final_color, label="最终评分", markersize=5)]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(.05,.946), ncol=2, frameon=False)
    ax.text(1.08, -.95, "最终通过项", fontsize=9, color=first_color)
    fig.savefig(args.out, dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
