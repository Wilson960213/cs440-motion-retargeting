"""Verify: editing rest-pose bone lengths survives animation playback.

Prints rest-pose leg chain + foot-tip heights, shortens legs, prints again,
then samples min-foot-z over the walk clip.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/rigs/real/Xbot.glb")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act


def nm(b):
    return b.name.split(":")[-1]


def dump(tag):
    for b in arm.data.bones:
        if nm(b) in ("Hips", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"):
            print(f"{tag} {nm(b):12s} head_z={b.head_local.z:.4f} tail_z={b.tail_local.z:.4f} len={b.length:.4f}")


dump("REST_BEFORE")

# --- shorten leg bones in edit mode ---
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
conn = {}
targets = ["LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg"]
for t in targets:
    bone = eb.get(t) or eb.get("mixamorig:" + t)
    if bone is None:
        continue
    for c in bone.children:
        conn[c.name] = c.use_connect
        c.use_connect = False
    L = bone.length
    d = (bone.tail - bone.head)
    d.normalize()
    delta = d * (L * 0.55 - L)
    bone.tail = bone.head + d * (L * 0.55)
    stack = list(bone.children)
    while stack:
        b = stack.pop()
        b.head = b.head + delta
        b.tail = b.tail + delta
        stack.extend(list(b.children))
for k, v in conn.items():
    eb[k].use_connect = v
bpy.ops.object.mode_set(mode="OBJECT")

dump("REST_AFTER")


def min_foot_z(frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    zs = []
    for b in arm.pose.bones:
        if nm(b) in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"):
            zs.append((arm.matrix_world @ b.tail).z)
    return min(zs)


fs, fe = int(act.frame_range[0]), int(act.frame_range[1])
lows = [min_foot_z(f) for f in range(fs, fe + 1)]
print("CLIP", fs, fe)
print("MIN_FOOT_Z", [round(z, 4) for z in lows])
print("MEAN_ABS", round(sum(abs(z) for z in lows) / len(lows), 4))
print("MIN", round(min(lows), 4), "MAX", round(max(lows), 4))
