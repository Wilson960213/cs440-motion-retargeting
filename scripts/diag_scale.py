"""Diagnose whether the imported action's scale fcurves override manual pose-bone scale."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=r"assets/rigs/real/Xbot.glb")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act

print("action:", act.name, "frame_range:", tuple(act.frame_range))
sc = [fc.data_path for fc in act.fcurves if fc.data_path.endswith(".scale")]
print("SCALE_FCURVES:", len(sc), "of", len(act.fcurves))
print("SAMPLE:", sc[:4])

b = [pb for pb in arm.pose.bones if pb.name.split(":")[-1] == "LeftUpLeg"][0]
b.scale = (1, 1, 0.62)
print("BEFORE_FRAME_SET:", tuple(round(x, 3) for x in b.scale))
bpy.context.scene.frame_set(15)
b2 = [pb for pb in arm.pose.bones if pb.name.split(":")[-1] == "LeftUpLeg"][0]
print("AFTER_FRAME_SET:", tuple(round(x, 3) for x in b2.scale))

# check bone lengths (data-level)
for n in ["LeftUpLeg", "LeftLeg", "LeftFoot"]:
    bone = arm.data.bones.get(n) or arm.data.bones.get("mixamorig:" + n)
    if bone:
        print("BONELEN", n, round(bone.length, 4))
