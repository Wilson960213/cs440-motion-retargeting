"""
Visual artifacts promised by the proposal (section 4 Output):
  - side-by-side skeleton comparison (naive vs full pipeline)
  - an animated side-by-side demo (GIF) showing foot sliding / floating
  - a proportion sweep plate (standard / chibi / longleg)

All black-and-white, consistent with the report/slides style. Uses only
numpy + matplotlib + Pillow, no bpy needed.
"""
import json
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.skeleton import Skeleton
from src.io import synthetic
from src.retarget import pipeline

CFG = os.path.join(ROOT, "config")
OUT = os.path.join(ROOT, "results", "figures")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(CFG, "joint_map.json"), encoding="utf8") as f:
    JM = json.load(f)
with open(os.path.join(CFG, "proportions.json"), encoding="utf8") as f:
    PROPS = json.load(f)
with open(os.path.join(CFG, "params.json"), encoding="utf8") as f:
    PARAMS = json.load(f)

EDGES = [
    ("Hips", "Spine"), ("Spine", "Spine1"), ("Spine1", "Spine2"),
    ("Spine2", "Neck"), ("Neck", "Head"),
    ("Spine2", "LeftShoulder"), ("LeftShoulder", "LeftArm"),
    ("LeftArm", "LeftForeArm"), ("LeftForeArm", "LeftHand"),
    ("Spine2", "RightShoulder"), ("RightShoulder", "RightArm"),
    ("RightArm", "RightForeArm"), ("RightForeArm", "RightHand"),
    ("Hips", "LeftUpLeg"), ("LeftUpLeg", "LeftLeg"),
    ("LeftLeg", "LeftFoot"), ("LeftFoot", "LeftToeBase"),
    ("Hips", "RightUpLeg"), ("RightUpLeg", "RightLeg"),
    ("RightLeg", "RightFoot"), ("RightFoot", "RightToeBase"),
]

plt.rcParams.update({
    "font.size": 11, "text.color": "#000000", "axes.labelcolor": "#000000",
    "xtick.color": "#000000", "ytick.color": "#000000",
    "axes.edgecolor": "#000000", "figure.facecolor": "white", "axes.facecolor": "white",
})


def draw_pose(ax, sk, motion, frame, title):
    """Draw one skeleton frame in the sagittal (x-y) plane."""
    fr = motion["angles"][frame]
    sk.set_pose(fr)
    pos = sk.forward_kinematics(np.array([0.0, motion["root_y"][frame], 0.0]))

    for a, b in EDGES:
        if a in pos and b in pos:
            # left limbs solid, right limbs dashed (keeps it black & white)
            style = "-" if "Left" in a or "Left" in b else "--"
            ax.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]],
                    color="#000000", lw=2.0, ls=style, solid_capstyle="round")
    for n in pos:
        ax.plot(pos[n][0], pos[n][1], "o", color="#000000", ms=3.0, zorder=3)
    if "Head" in pos:
        hx, hy = pos["Head"][0], pos["Head"][1]
        ax.add_patch(Circle((hx, hy), 0.13, fill=False, ec="#000000", lw=2.0, zorder=2))

    ax.axhline(0.0, color="#888888", lw=1.0, ls=":")
    ax.set_xlim(-0.55, 0.55)
    ax.set_ylim(-0.15, 1.35)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontweight="bold")


def build_motions():
    motion = synthetic.make_motion("walk", 60, 30)
    src = synthetic.make_standard_rig("standard")
    tgt = synthetic.make_stylized_rig(PROPS["chibi"], "chibi")
    naive = pipeline.retarget(motion, src, tgt, JM, PROPS["chibi"], PARAMS, "L0_naive")
    full = pipeline.retarget(motion, src, tgt, JM, PROPS["chibi"], PARAMS, "L3_full")
    return src, tgt, motion, naive, full


def static_comparison(tgt, naive, full):
    """2 rows (naive/full) x 4 sample frames."""
    frames = [0, 8, 16, 24]
    fig, axes = plt.subplots(2, 4, figsize=(12, 5.6))
    for r, (motion, label) in enumerate([(naive, "Naive retarget"), (full, "Full pipeline")]):
        for c, f in enumerate(frames):
            draw_pose(axes[r][c], tgt.copy(), motion, f, f"{label} - frame {f}")
    fig.suptitle("Same source walk on a chibi rig: naive vs full pipeline", fontweight="bold", y=1.0)
    fig.tight_layout()
    p = os.path.join(OUT, "fig_skeleton_comparison.png")
    fig.savefig(p, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("wrote", p)


def animated_demo(tgt, naive, full, step=2):
    """Side-by-side animated GIF (naive left, full right)."""
    images = []
    for f in range(0, 60, step):
        fig, axes = plt.subplots(1, 2, figsize=(8.2, 4.2))
        draw_pose(axes[0], tgt.copy(), naive, f, "Naive retarget")
        draw_pose(axes[1], tgt.copy(), full, f, "Full pipeline")
        fig.suptitle(f"Walk on chibi rig - frame {f}", fontweight="bold", y=0.98)
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        fig.canvas.draw()
        # matplotlib >=3.10 replaced tostring_rgb with buffer_rgba
        buf = np.asarray(fig.canvas.buffer_rgba())
        img = Image.fromarray(buf[:, :, :3].copy())
        images.append(img)
        plt.close(fig)
    p = os.path.join(OUT, "demo_side_by_side.gif")
    images[0].save(p, save_all=True, append_images=images[1:],
                   duration=120, loop=0, optimize=False)
    print("wrote", p, "frames", len(images))


def proportion_plate():
    """Standard / chibi / longleg rigs side by side in rest pose."""
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 4.2))
    for ax, key in zip(axes, ["standard", "chibi", "longleg"]):
        sk = synthetic.make_stylized_rig(PROPS[key], key)
        motion = {"angles": [{} for _ in range(1)], "root_y": [0.53]}
        draw_pose(ax, sk, motion, 0, f"{key} ({PROPS[key]['head_body_ratio']} heads)")
    fig.suptitle("E1 proportion sweep - rest skeletons", fontweight="bold", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    p = os.path.join(OUT, "fig_proportions.png")
    fig.savefig(p, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("wrote", p)


if __name__ == "__main__":
    src, tgt, motion, naive, full = build_motions()
    static_comparison(tgt, naive, full)
    animated_demo(tgt, naive, full)
    proportion_plate()
    print("ALL VISUALS DONE")
