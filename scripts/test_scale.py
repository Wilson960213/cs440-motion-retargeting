"""Test: apply chibi proportions to Xbot via pose-bone scale (mesh should follow)."""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REAL = os.path.join(ROOT, "assets", "rigs", "real")
OUT = os.path.join(ROOT, "results", "blender_real")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, "Xbot.glb"))

arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act

# chibi proportions: shorten legs, enlarge head, shorter torso
scale_map = {
    "LeftUpLeg": (1, 1, 0.62), "RightUpLeg": (1, 1, 0.62),
    "LeftLeg": (1, 1, 0.62), "RightLeg": (1, 1, 0.62),
    "Head": (1.7, 1.7, 1.7),
    "Spine": (0.8, 1, 0.8), "Spine1": (0.8, 1, 0.8), "Spine2": (0.8, 1, 0.8),
}
for b in arm.pose.bones:
    name = b.name.split(":")[-1]
    if name in scale_map:
        b.scale = scale_map[name]

# camera + light + render
bpy.ops.object.camera_add(location=(0.0, -3.2, 1.1))
cam = bpy.context.object
direction = Vector((0, 0, 0.95)) - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.4
bpy.context.scene.camera = cam

bpy.ops.object.light_add(type="AREA", location=(1.5, -2.0, 3.0))
bpy.context.object.data.energy = 800
bpy.context.object.data.size = 5

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 700
sc.render.resolution_y = 800
sc.frame_set(15)
sc.render.filepath = os.path.join(OUT, "test_chibi_scale.png")
bpy.ops.render.render(write_still=True)
print("done", sc.render.filepath)
