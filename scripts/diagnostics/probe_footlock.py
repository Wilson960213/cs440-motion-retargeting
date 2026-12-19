"""Per-frame diagnosis of the foot-lock stage (L3) against root motion only (L2).

Prints, frame by frame, the stance mask, the anchor each side is pinned to, the
resulting ankle drift contribution to m2, and the leg reach ratio.  Used to find
out *where* m2 grows when the IK is switched on instead of assuming a cause.

    .venv\\Scripts\\python.exe scripts\\diagnostics\\probe_footlock.py [clip] [proportion]
"""
from __future__ import annotations

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from src.io.real_asset import clear_scene          # noqa: E402
from src.retarget import real_pipeline as rp      # noqa: E402


def load(name):
    with open(os.path.join(ROOT, "config", name), encoding="utf8") as f:
        return json.load(f)


PROPS = load("proportions.json")
PARAMS = load("params.json")
REAL = PARAMS["real"]
CELL = {"stance": REAL["stance"],
        "foot_lock": {"strength": 1.0},
        "grounding": {"enabled": True}}


def drift(track, stance, side):
    out = []
    for i in range(len(track)):
        if i == 0 or not (stance[i] and stance[i - 1]):
            out.append(0.0)
            continue
        a = track[i - 1]["ank"][side]
        b = track[i]["ank"][side]
        out.append(math.hypot(b[0] - a[0], b[1] - a[1]))
    return out


def main(clip="walk", prop="chibi"):
    rows = {}
    for level in ("L2_rootmotion", "L3_footlock", "L4_full"):
        clear_scene()
        tr = []
        row = rp.run_cell("Xbot.glb", clip, prop, PROPS, level, CELL,
                          tag="probe", verbose=True, trace=tr)
        rows[level] = (row, tr)
        sL = [r["stance_L"] for r in tr]
        sR = [r["stance_R"] for r in tr]
        dL, dR = drift(tr, sL, "Left"), drift(tr, sR, "Right")
        print(f"\n=== {level}  m2={row['m2_foot_sliding']:.4f} "
              f"m3={row['m3_grounding_m']:.4f} m1={row['m1_penetration']:.4f} "
              f"reach={row['ik_reach_max']:.3f} h={row['height_m']:.3f}")
        print(f"{'f':>3} {'sL':>3}{'sR':>3} {'ankL_x':>8}{'ankL_y':>8} "
              f"{'dL':>7}{'dR':>7} {'reach':>6} {'footz':>7}")
        for i, r in enumerate(tr):
            p = r["ank"]["Left"]
            print(f"{r['frame']:>3} {int(r['stance_L']):>3}{int(r['stance_R']):>3} "
                  f"{p[0]:>8.4f}{p[1]:>8.4f} {dL[i]:>7.4f}{dR[i]:>7.4f} "
                  f"{r.get('reach_max', 0.0):>6.3f} {r['foot_min_z']:>7.4f}")
        totL, totR = sum(dL), sum(dR)
        print(f"drift total L={totL:.4f} R={totR:.4f} "
              f"/h={(totL + totR) / row['height_m']:.4f}")


if __name__ == "__main__":
    main(*(sys.argv[1:3] or ["walk", "chibi"]))
