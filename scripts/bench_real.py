"""Benchmark: cost of frame_set + evaluated mesh + numpy vertex scan for the real rig."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np

REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "rigs", "real")

for fn in ("Xbot.glb", "Soldier.glb"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, fn))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]
    arm.animation_data_create()
    arm.animation_data.action = act
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and len(o.data.vertices) > 200]
    scene = bpy.context.scene

    t0 = time.time()
    n = 0
    for f in range(0, 24):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in meshes:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            arr = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", arr)
            arr = arr.reshape(-1, 3)
            mw = np.array(ob.matrix_world, dtype=np.float32)
            world = arr @ mw[:3, :3].T + mw[:3, 3]
            zmin = float(world[:, 2].min())
            ev.to_mesh_clear()
            n += len(me.vertices) if False else 0
        n += 1
    dt = time.time() - t0
    print(f"{fn}: {n} frames in {dt:.2f}s -> {dt / n * 1000:.1f} ms/frame, meshes={len(meshes)}")

    # vertex group mask cost (once)
    t0 = time.time()
    ob = meshes[0]
    idx = {g.index for g in ob.vertex_groups if g.name.endswith(("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase"))}
    mask = np.zeros(len(ob.data.vertices), dtype=bool)
    for i, v in enumerate(ob.data.vertices):
        for ge in v.groups:
            if ge.group in idx and ge.weight > 0.4:
                mask[i] = True
                break
    print(f"  mask build {time.time() - t0:.2f}s, foot verts {int(mask.sum())}")
