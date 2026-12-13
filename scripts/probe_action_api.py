"""Probe Blender 5.1 slotted Action API so we can mute the glTF-baked scale fcurves."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/rigs/real/Xbot.glb")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]

print("ACTION", act.name)
print("has fcurves attr:", hasattr(act, "fcurves"))
print("slots:", [(s.identifier, s.target_id_type) for s in act.slots])
print("layers:", len(act.layers))
for li, layer in enumerate(act.layers):
    print(" layer", li, layer.name, "strips", len(layer.strips))
    for strip in layer.strips:
        print("   strip", strip.type, "channelbags:", len(strip.channelbags))
        for cb in strip.channelbags:
            fcs = cb.fcurves
            print("     cb slot", cb.slot.identifier, "fcurves", len(fcs))
            scalepaths = [f.data_path for f in fcs if f.data_path.endswith(".scale")]
            print("     scale fcurves:", len(scalepaths), scalepaths[:3])
            print("     mute sample possible:", hasattr(fcs[0], "mute"))

# which axis shortens the thigh? print bone axes
arm.animation_data_create()
arm.animation_data.action = act
pb = [b for b in arm.pose.bones if b.name.split(":")[-1] == "LeftUpLeg"][0]
print("LeftUpLeg x_axis", [round(v, 3) for v in pb.x_axis])
print("LeftUpLeg y_axis", [round(v, 3) for v in pb.y_axis])
print("LeftUpLeg z_axis", [round(v, 3) for v in pb.z_axis])
print("rest matrix rot:")
for row in pb.bone.matrix_local.to_3x3():
    print("   ", [round(v, 3) for v in row])
