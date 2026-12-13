"""Inspect a GLB in bpy: meshes, armatures, bones, animations, vertex count."""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    tris = 0
    for m in meshes:
        tris += sum(len(p.vertices) - 2 for p in m.data.polygons)
    bones = sum(len(a.data.bones) for a in arms)
    actions = [a.name for a in bpy.data.actions]
    print(f"=== {os.path.basename(path)} ===")
    print("  meshes:", len(meshes), "verts:", sum(len(m.data.vertices) for m in meshes), "tris:", tris)
    print("  armatures:", len(arms), "bones:", bones)
    print("  actions:", len(actions), actions[:8])
    if arms:
        print("  bone names:", [b.name for b in arms[0].data.bones][:15])
    return {"meshes": len(meshes), "tris": tris, "bones": bones, "actions": actions}


if __name__ == "__main__":
    base = os.path.join(ROOT, "assets", "rigs", "real")
    targets = sys.argv[1:] or ["Xbot.glb", "Soldier.glb", "CesiumMan.glb"]
    for t in targets:
        p = os.path.join(base, t)
        try:
            inspect(p)
        except Exception as e:
            print(f"=== {t} FAILED: {type(e).__name__}: {str(e)[:100]}")
    print("INSPECT DONE")
