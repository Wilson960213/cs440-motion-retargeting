"""
Generate report/slide figures from the experiment CSVs.

All figures are black-on-white, consistent with the project's formal-document
style. Reads results/csv/results_e{1,2,3,4}.csv.
"""
import csv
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
plt.rcParams.update({"font.size": 11, "axes.edgecolor": "#000000",
                     "axes.labelcolor": "#000000", "text.color": "#000000",
                     "xtick.color": "#000000", "ytick.color": "#000000",
                     "figure.facecolor": "white", "axes.facecolor": "white"})


def read(name):
    with open(os.path.join(CSV, name), encoding="utf8") as f:
        return list(csv.DictReader(f))


def grouped_mean(rows, key_group, key_prop, key_method, metric):
    groups = {}
    for r in rows:
        g = (r[key_group], r[key_method])
        groups.setdefault(g, {})[r[key_prop]] = float(r[metric])
    return groups


def bar_compare(metric, filename, title):
    rows = read("results_e1.csv")
    props = ["standard", "chibi", "longleg"]
    methods = ["L0_naive", "L1_mapping", "L3_full"]
    x = np.arange(len(props)); w = 0.25
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, m in enumerate(methods):
        vals = [np.mean([float(r[metric]) for r in rows
                         if r["proportion"] == p and r["level"] == m]) for p in props]
        bars = ax.bar(x + (i-1)*w, vals, w, label=m, color="white", edgecolor="#000000")
        for b, v in zip(bars, vals):
            ax.text(b.get_x()+b.get_width()/2, b.get_height(), f"{v:.3f}",
                    ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(props)
    ax.set_ylabel(metric); ax.set_title(title); ax.legend(frameon=False)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, filename), dpi=150); plt.close(fig)


def ablation():
    rows = read("results_e2.csv")
    levels = ["L1_mapping", "L2_normalize", "L3_full"]
    vals = [np.mean([float(r["m2_foot_sliding"]) for r in rows if r["level"] == l]) for l in levels]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(levels, vals, color="white", edgecolor="#000000")
    for b, v in zip(bars, vals):
        ax.text(b.get_x()+b.get_width()/2, b.get_height(), f"{v:.3f}", ha="center", va="bottom")
    ax.set_ylabel("m2 foot sliding"); ax.set_title("E2 cumulative ablation")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_e2_ablation.png"), dpi=150); plt.close(fig)


def sensitivity():
    rows = read("results_e4.csv")
    vs = sorted({float(r["velocity_threshold"]) for r in rows})
    vals = [np.mean([float(r["m2_foot_sliding"]) for r in rows
                     if float(r["velocity_threshold"]) == v]) for v in vs]
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vs, vals, marker="o", color="#000000")
    ax.set_xlabel("stance velocity threshold"); ax.set_ylabel("m2 foot sliding")
    ax.set_title("E4 sensitivity")
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig_e4_sensitivity.png"), dpi=150); plt.close(fig)


if __name__ == "__main__":
    bar_compare("m2_foot_sliding", "fig_e1_sliding.png", "E1 foot sliding")
    bar_compare("m3_grounding", "fig_e1_grounding.png", "E1 grounding error")
    bar_compare("m1_penetration", "fig_e1_penetration.png", "E1 penetration")
    bar_compare("m4_fidelity", "fig_e1_fidelity.png", "E1 motion fidelity")
    ablation(); sensitivity()
    print("figures written to", OUT)
