"""Isolate the foot-lock solver: one frame, one leg, measured error.

Asks the solver to move the left ankle to a target 5 cm away, then reports
|ankle - target| right after the solve and again after a depsgraph update, so a
reverting animation channel is distinguishable from a wrong solve.

    .venv\\Scripts\\python.exe scripts\\diagnostics\\probe_ik.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

import bpy                                                    # noqa: E402
from mathutils import Vector                                   # noqa: E402

from src.io.real_asset import clear_scene, Character           # noqa: E402
from src.retarget import real_pipeline as rp                   # noqa: E402

with open(os.path.join(ROOT, "config", "proportions.json"), encoding="utf8") as f:
    PROPS = json.load(f)


def dist(a, b):
    return (Vector(a) - Vector(b)).length


def main():
    for prop in ("standard", "chibi", "longleg"):
        clear_scene()
        ch = Character("Xbot.glb", "walk", PROPS[prop]["bone_scale"], tag=f"ik_{prop}")
        ch.set_frame(ch.fs + 8)
        bpy.context.view_layer.update()
        print(f"\n########## {prop} ###########################")
        print("armature matrix_world:")
        for row in ch.arm.matrix_world:
            print("   ", [round(v, 4) for v in row])
        print("world_scale", round(ch.world_scale, 4))

        for side in ("Left",):
            print(f"{side}: head_local={[round(v,4) for v in ch.head(f'{side}Foot')]} "
                  f"head_world={[round(v,4) for v in ch.head_world(f'{side}Foot')]}")

        for side in ("Left",):
            up = ch.bone(f"{side}UpLeg")
            lo = ch.bone(f"{side}Leg")
            ft = ch.bone(f"{side}Foot")
            l1 = dist(ch.head(f"{side}UpLeg"), ch.head(f"{side}Leg"))
            l2 = dist(ch.head(f"{side}Leg"), ch.head(f"{side}Foot"))
            print(f"{side} l1={l1:.4f} l2={l2:.4f} lo.parent={lo.parent.name if lo.parent else None} "
                  f"ft.parent={ft.parent.name if ft.parent else None}")

        for step in (0.02, 0.05, 0.10):
            ch.set_frame(ch.fs + 8)
            bpy.context.view_layer.update()
            ankle0 = ch.head_world("LeftFoot")
            target = (ankle0.x + step, ankle0.y, ankle0.z)
            res = rp.apply_foot_lock(ch, {"Left": (target[0], target[1])}, 1.0)
            a1 = ch.head_world("LeftFoot")
            hd = ((a1.x - target[0]) ** 2 + (a1.y - target[1]) ** 2) ** 0.5
            print(f"  step={step:.2f}  horiz_err={hd*1000:6.2f} mm  "
                  f"3d={dist(a1, target)*1000:6.2f} mm  dz={(a1.z-ankle0.z)*1000:6.1f}  "
                  f"reach={res['reach_max']:.3f} solved={res['solved']}  "
                  f"scales L/R="
                  f"{[round(v,3) for v in ch.bone('LeftLeg').scale]}/"
                  f"{[round(v,3) for v in ch.bone('LeftFoot').scale]}")


if __name__ == "__main__":
    main()
