"""Verify the two characters share the exact same pose (only the controller offset differs).

Opens the saved demo scenes and compares pose-bone HEAD world positions (bone tails
from this glTF import are unreliable, heads are exact) after removing the controller
translation.

    blender.exe -b --python scripts/verify_pose_match.py [-- <file.blend> ...]
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = [os.path.join(ROOT, "results", "blender_real", stem, "real_demo.blend")
           for stem in ("xbot", "soldier")]

CHECK = ("Hips", "Spine", "Head", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase",
         "RightUpLeg", "RightLeg", "RightFoot", "LeftHand", "LeftForeArm")


def check_blend(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    arms = {o.name: o for o in bpy.data.objects if o.type == "ARMATURE"}
    print("armatures:", list(arms))

    out = {}
    for f in (0, 9, 20):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        data = {}
        for name, arm in arms.items():
            ctrl = arm.parent
            base = ctrl.matrix_world.translation if ctrl else arm.matrix_world.translation
            d = {}
            for pb in arm.pose.bones:
                n = pb.name.split(":")[-1]
                if n in CHECK:
                    w = (arm.matrix_world @ pb.head) - base
                    d[n] = (round(w.x, 5), round(w.y, 5), round(w.z, 5))
            data[name] = d
        keys = list(data)
        a, b = data[keys[0]], data[keys[1]]
        worst, worst_bone = 0.0, ""
        for n in a:
            e = max(abs(a[n][i] - b[n][i]) for i in range(3))
            if e > worst:
                worst, worst_bone = e, n
            print(f"  f{f:02d} {n:12s} {a[n]}  vs  {b[n]}   dmax={e:.6f}")
        print(f"FRAME {f}: worst deviation {worst:.6f} m on {worst_bone}")
        out[f] = worst
    print("MAX_DEVIATION_M", round(max(out.values()), 6), "|", os.path.basename(os.path.dirname(path)))


if "--" in sys.argv:
    paths = sys.argv[sys.argv.index("--") + 1:]
else:
    paths = DEFAULT
for p in paths:
    check_blend(p)
