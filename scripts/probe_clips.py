"""Probe: clip names, frame ranges, bone inventory of the downloaded GLBs."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "rigs", "real")

for fn in ("Xbot.glb", "Soldier.glb", "CesiumMan.glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, fn))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    print("=" * 70)
    print(fn, "bones", len(arm.data.bones), "scale", tuple(round(v, 3) for v in arm.scale))
    names = sorted(b.name.split(":")[-1] for b in arm.data.bones)
    print("bones:", ", ".join(names[:40]), "..." if len(names) > 40 else "")
    for a in sorted(bpy.data.actions, key=lambda a: a.name):
        print(f"  clip {a.name:24s} frames {a.frame_range[0]:.0f}-{a.frame_range[1]:.0f}")
    zs = []
    for o in bpy.data.objects:
        if o.type == "MESH" and len(o.data.vertices) > 200:
            zs += [(o.matrix_world @ v.co).z for v in o.data.vertices[:400]]
    print("mesh z range (approx)", round(min(zs), 3), round(max(zs), 3))
