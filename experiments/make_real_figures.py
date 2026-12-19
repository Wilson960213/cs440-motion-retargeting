"""
Report/slide figures from the *real-asset* experiment CSVs.

Same black-on-white house style as `experiments/make_figures.py`, but reads
`results/csv/real_e{1,2,3,4}.csv` (rigged GLB + deformed-mesh metrics) and also
writes a markdown summary used by the README and the slides.

    .venv\\Scripts\\python.exe experiments\\make_real_figures.py
"""
from __future__ import annotations

import csv
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = os.path.join(ROOT, "results", "csv")
OUT = os.path.join(ROOT, "results", "figures")
os.makedirs(OUT, exist_ok=True)

plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#000000",
                     "axes.labelcolor": "#000000", "text.color": "#000000",
                     "xtick.color": "#000000", "ytick.color": "#000000",
                     "figure.facecolor": "white", "axes.facecolor": "white"})

PROPS = ["standard", "chibi", "longleg"]
CLIPS = ["walk", "run", "idle", "agree", "headShake"]
LEVELS = ["L0_naive", "L1_normalized", "L2_rootmotion", "L3_footlock", "L4_full"]
SRC = "Xbot.glb - 49k tri, Mixamo rig, 5 real clips"


def read(name):
    path = os.path.join(CSV, name)
    if not os.path.exists(path):
        raise SystemExit(f"missing {path} - run run_real_experiments.py all first")
    with open(path, encoding="utf8") as f:
        return list(csv.DictReader(f))


def f(row, key):
    return float(row[key])


def style(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color="#d8dde5", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, name), dpi=160)
    plt.close(fig)
    print("  ->", name)


def mean_metric(rows, metric, **where):
    """Mean over the *defined* cells (NaN = undefined, e.g. no stance pair)."""
    vals = [f(r, metric) for r in rows
            if all(str(r[k]) == str(v) for k, v in where.items())]
    vals = [v for v in vals if not math.isnan(v)]
    return float(np.mean(vals)) if vals else float("nan")


# ---------------------------------------------------------------- E1
def e1_bars():
    rows = read("real_e1.csv")
    methods = ["L0_naive", "L1_normalized", "L4_full"]
    for metric, fname, title, ylabel in (
        ("m2_foot_sliding", "real_e1_sliding.png", "E1 foot sliding (real GLB)", "m2 stance-foot drift / height"),
        ("m3_grounding_m", "real_e1_grounding.png", "E1 grounding error (real GLB)", "m3 |lowest foot vertex| (m)"),
        ("m1_penetration", "real_e1_penetration.png", "E1 arm-into-torso penetration (real GLB)", "m1 overlap depth (m)"),
    ):
        x = np.arange(len(PROPS))
        w = 0.26
        fig, ax = plt.subplots(figsize=(7.2, 4.2))
        for i, m in enumerate(methods):
            vals = [mean_metric(rows, metric, proportion=p, level=m) for p in PROPS]
            bars = ax.bar(x + (i - 1) * w, vals, w, label=m,
                          color="white", edgecolor="#000000", hatch=["", "///", "..."][i])
            for b, v in zip(bars, vals):
                if math.isnan(v):
                    continue
                ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                        f"{v:.4f}" if metric == "m2_foot_sliding" else f"{v:.3f}",
                        ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(x)
        counts = []
        for prop in PROPS:
            ns = {sum(np.isfinite(f(r, metric)) for r in rows
                      if r["proportion"] == prop and r["level"] == m) for m in methods}
            if len(ns) != 1:
                raise ValueError("Coverage differs by method. Label bars individually.")
            counts.append(ns.pop())
        ax.set_xticklabels([f"{p}\n({n} valid clips)" for p, n in zip(PROPS, counts)])
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=11)
        ax.legend(frameon=False, fontsize=9)
        style(ax)
        save(fig, fname)


def e1_per_clip():
    rows = read("real_e1.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.2))
    x = np.arange(len(CLIPS))
    w = 0.2
    for i, m in enumerate(PROPS):
        vals = [f(r, "m2_foot_sliding") if r else 0.0 for r in
                [next((r for r in rows if r["motion"] == c and r["proportion"] == m
                       and r["level"] == "L0_naive"), None) for c in CLIPS]]
        bars = ax.bar(x + (i - 1) * w, vals, w, label=m, color="white",
                      edgecolor="#000000", hatch=["", "///", "..."][i])
        for b, v in zip(bars, vals):
            if v > 0.002:
                ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{v:.2f}",
                        ha="center", va="bottom", fontsize=7)
    ax.set_xticks(x)
    ax.set_xticklabels(CLIPS)
    ax.set_ylabel("m2 stance-foot drift / height")
    ax.set_title("E1 naive retarget, per clip and proportion\n(bar missing = no consecutive "
                 "stance pair, metric undefined)", fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    style(ax)
    save(fig, "real_e1_per_clip.png")


# ---------------------------------------------------------------- E2
def e2_ablation():
    rows = read("real_e2.csv")
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.0))
    for ax, metric, ylabel, title in (
        (axes[0], "m2_foot_sliding", "m2 foot sliding / height", "(a) foot sliding"),
        (axes[1], "m3_grounding_m", "m3 grounding error (m)", "(b) ground contact"),
    ):
        short = [l.split("_")[0] for l in LEVELS]
        vals = [mean_metric(rows, metric, level=l) for l in LEVELS]
        bars = ax.bar(short, vals, color="white", edgecolor="#000000")
        for b, v in zip(bars, vals):
            if math.isnan(v):
                continue
            ax.text(b.get_x() + b.get_width() / 2, b.get_height(),
                    f"{v:.4f}" if v < 0.1 else f"{v:.3f}",
                    ha="center", va="bottom", fontsize=8)
        ax.set_title(title, fontsize=10)
        ax.set_ylabel(ylabel)
        ax.set_xlabel("cumulative stage")
        style(ax)
    fig.suptitle("E2 cumulative ablation (13 valid ankle scores per stage, 15 for other metrics)",
                 fontsize=11)
    save(fig, "real_e2_ablation.png")


# ---------------------------------------------------------------- E3
def e3_strength():
    rows = read("real_e3.csv")
    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    pts = sorted({f(r, "lock_strength") for r in rows if r["motion"] == "walk"})
    vals = [mean_metric(rows, "m2_foot_sliding", motion="walk", lock_strength=s)
            for s in pts]
    ax.plot(pts, vals, marker="o", color="#000000", label="walk")
    for p, v in zip(pts, vals):
        if math.isnan(v):
            continue
        ax.annotate(f"{v:.4f}", (p, v), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=8)
    ax.set_ylim(-0.002, max(v for v in vals if not math.isnan(v)) * 1.18)
    ax.set_xlabel("foot-lock strength (fraction of stance drift corrected)")
    ax.set_ylabel("m2 foot sliding / height")
    ax.set_title("E3 lock-strength sweep, walk on the chibi target\n"
                 "Run has no consecutive support pair on this rig",
                 fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    style(ax)
    save(fig, "real_e3_strength.png")


# ---------------------------------------------------------------- E4
def e4_sensitivity():
    rows = read("real_e4.csv")
    hs = sorted({f(r, "height_threshold") for r in rows})
    vs = sorted({f(r, "velocity_threshold") for r in rows})
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.1))

    ax = axes[0]
    for h, marker in zip(hs, ("o", "s", "^")):
        counts = [sum(int(r["stance_frames_L"]) + int(r["stance_frames_R"])
                      for r in rows
                      if f(r, "velocity_threshold") == v and f(r, "height_threshold") == h)
                  for v in vs]
        ax.plot(vs, counts, marker=marker, color="#000000",
                linestyle={hs[0]: "-", hs[1]: "--", hs[2]: ":"}[h],
                label=f"height {h:g}")
    ax.set_xscale("log")
    ax.set_xlabel("stance velocity threshold (fraction of height / frame)")
    ax.set_ylabel("stance frames, both feet (of 48)")
    ax.set_title("(a) mask size", fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    style(ax)

    ax = axes[1]
    for h, marker in zip(hs, ("o", "s", "^")):
        vals = [mean_metric(rows, "m2_foot_sliding",
                            velocity_threshold=v, height_threshold=h) for v in vs]
        ax.plot(vs, [max(v, 1e-5) for v in vals], marker=marker, color="#000000",
                linestyle={hs[0]: "-", hs[1]: "--", hs[2]: ":"}[h],
                label=f"height {h:g}")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("stance velocity threshold (fraction of height / frame)")
    ax.set_ylabel("m2 foot sliding / height (log)")
    ax.set_title("(b) sliding, and where the lock breaks", fontsize=10)
    ax.legend(frameon=False, fontsize=9)
    style(ax)

    fig.suptitle("E4 stance-threshold sensitivity, walk / chibi, full pipeline", fontsize=11)
    save(fig, "real_e4_sensitivity.png")


# ---------------------------------------------------------------- summary
def summary_md():
    e1, e2, e3, e4 = (read("real_e1.csv"), read("real_e2.csv"),
                      read("real_e3.csv"), read("real_e4.csv"))
    lines = ["# Real-asset experiment summary (generated)", "",
             f"Source: {SRC}. Joint tracks, an arm capsule test and deformed foot vertices.", "",
             "## E1 main comparison (17-62 frames per clip, m2 uses 5/4/4 valid clips)", "",
             "| proportion | method | m2 sliding | m3 grounding (m) | m1 penetration (m) |",
             "|---|---|---|---|---|"]
    for p in PROPS:
        for m in ["L0_naive", "L1_normalized", "L4_full"]:
            lines.append(f"| {p} | {m} | {mean_metric(e1, 'm2_foot_sliding', proportion=p, level=m):.4f} "
                         f"| {mean_metric(e1, 'm3_grounding_m', proportion=p, level=m):.4f} "
                         f"| {mean_metric(e1, 'm1_penetration', proportion=p, level=m):.4f} |")
    lines += ["", "## E2 cumulative ablation (mean over 5 clips x 3 proportions; m2 over 13 defined cells per stage)", "",
              "| stage | m2 sliding | m3 grounding (m) | m4 fidelity |", "|---|---|---|---|"]
    for l in LEVELS:
        lines.append(f"| {l} | {mean_metric(e2, 'm2_foot_sliding', level=l):.4f} "
                     f"| {mean_metric(e2, 'm3_grounding_m', level=l):.4f} "
                     f"| {mean_metric(e2, 'm4_fidelity', level=l):.4f} |")
    lines += ["", "## E3 lock strength (chibi, walk)", "",
              "| strength | m2 sliding |", "|---|---|"]
    for s in sorted({f(r, 'lock_strength') for r in e3 if r["motion"] == "walk"}):
        lines.append(f"| {s:g} | {mean_metric(e3, 'm2_foot_sliding', motion='walk', lock_strength=s):.4f} |")
    lines += ["", "## E4 stance thresholds (walk / chibi)", "",
              "| velocity | height | stance L/R | m2 sliding |", "|---|---|---|---|"]
    for r in sorted(e4, key=lambda r: (f(r, 'velocity_threshold'), f(r, 'height_threshold'))):
        lines.append(f"| {f(r, 'velocity_threshold'):g} | {f(r, 'height_threshold'):g} "
                     f"| {r['stance_frames_L']}/{r['stance_frames_R']} "
                     f"| {f(r, 'm2_foot_sliding'):.4f} |")
    path = os.path.join(CSV, "real_summary.md")
    with open(path, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("  ->", path)


if __name__ == "__main__":
    print("figures:")
    e1_bars()
    e1_per_clip()
    e2_ablation()
    e3_strength()
    e4_sensitivity()
    print("summary:")
    summary_md()
    print("done ->", OUT)
