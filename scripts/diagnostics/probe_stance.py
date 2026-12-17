"""Stance-threshold calibration probe on the real clips.

Counts how many frames (and how many consecutive pairs) the stance detector
returns for each clip across the E4 grid.  Consecutive pairs are what m2 can
actually measure, so a clip with three isolated stance frames has undefined sliding.
Report the number of valid pairs alongside the measured value.

    .venv\\Scripts\\python.exe scripts\\diagnostics\\probe_stance.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import bpy                                                       # noqa: E402
from src.io.real_asset import clear_scene, Character             # noqa: E402
from src.retarget import real_pipeline as rp                     # noqa: E402

with open(os.path.join(ROOT, "config", "proportions.json"), encoding="utf8") as f:
    PROPS = json.load(f)
with open(os.path.join(ROOT, "config", "params.json"), encoding="utf8") as f:
    SWEEP = json.load(f)["real"]["e4_sweep"]

CLIPS = ["walk", "run", "idle", "agree", "headShake"]


def pairs(mask):
    return sum(1 for i in range(1, len(mask)) if mask[i] and mask[i - 1])


def main():
    for prop in ("standard", "chibi"):
        for clip in CLIPS:
            clear_scene()
            ch = Character("Xbot.glb", clip, PROPS[prop]["bone_scale"], tag="st")
            frames = list(range(ch.fs, ch.fe + 1))
            tl, tr, zmin, zmax = [], [], [], []
            for f in frames:
                ch.set_frame(f)
                bpy.context.view_layer.update()
                tl.append(tuple(ch.head_world("LeftFoot")))
                tr.append(tuple(ch.head_world("RightFoot")))
                st = ch.stats()
                zmin.append(st["min_z"])
                zmax.append(st["max_z"])
            height = max(zmax) - min(zmin)
            print(f"\n=== {prop} / {clip}  frames={len(frames)} h={height:.3f} ===")
            print(f"{'v':>7} {'h':>7} {'nL':>4} {'nR':>4} {'pairsL':>7} {'pairsR':>7}")
            for v in SWEEP["velocity_threshold"]:
                for hh in SWEEP["height_threshold"]:
                    mL, mR = rp.detect_stance(tl, tr, height, v, hh)
                    print(f"{v:>7.3f} {hh:>7.3f} {sum(mL):>4} {sum(mR):>4} "
                          f"{pairs(mL):>7} {pairs(mR):>7}")


if __name__ == "__main__":
    main()
