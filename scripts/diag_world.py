"""Ground truth: world-space bone positions + armature transform."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/rigs/real/Xbot.glb")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("ARM matrix_world:")
for row in arm.matrix_world:
    print("   ", [round(v, 4) for v in row])
print("loc", [round(v, 3) for v in arm.location], "rot_euler_deg",
      [round(v * 57.2958, 2) for v in arm.rotation_euler], "scale", [round(v, 4) for v in arm.scale])

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for m in meshes:
    print("MESH", m.name, "verts", len(m.data.vertices), "scale", [round(v, 4) for v in m.scale])
    ws = [(m.matrix_world @ v.co).z for v in m.data.vertices]
    print("   world z range", round(min(ws), 4), round(max(ws), 4))

for b in arm.data.bones:
    n = b.name.split(":")[-1]
    if n in ("Hips", "Spine", "Head", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"):
        hw = arm.matrix_world @ b.head_local
        tw = arm.matrix_world @ b.tail_local
        print(f"BONE {n:12s} head_w=({hw.x:.3f},{hw.y:.3f},{hw.z:.3f}) tail_w=({tw.x:.3f},{tw.y:.3f},{tw.z:.3f}) len={b.length:.3f}")
