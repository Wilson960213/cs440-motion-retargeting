"""Test chibi proportions via pose-bone scale, with the glTF-baked scale fcurves muted
so frame_set() cannot reset them. Measures foot contact from skinned vertices.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "blender_real")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath="assets/rigs/real/Xbot.glb")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
act = [a for a in bpy.data.actions if "walk" in a.name.lower()][0]
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act


def short(n):
    return n.split(":")[-1]


# --- mute every baked scale fcurve ---
muted = 0
for layer in act.layers:
    for strip in layer.strips:
        for cb in strip.channelbags:
            for fc in cb.fcurves:
                if fc.data_path.endswith(".scale"):
                    fc.mute = True
                    muted += 1
print("MUTED scale fcurves:", muted)

CHIBI = {
    "LeftUpLeg": 0.52, "RightUpLeg": 0.52,
    "LeftLeg": 0.52, "RightLeg": 0.52,
    "LeftArm": 0.72, "RightArm": 0.72,
    "LeftForeArm": 0.72, "RightForeArm": 0.72,
    "Head": 1.55, "Neck": 1.3,
}
for pb in arm.pose.bones:
    n = short(pb.name)
    if n in CHIBI:
        s = CHIBI[n]
        pb.scale = (s, s, s) if n in ("Head", "Neck") else (1.0, s, 1.0)

FOOT_GROUPS = {f"mixamorig:{p}" for p in
               ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")}


def foot_min_z(frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    best = 1e9
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        idx = {g.index for g in ob.vertex_groups if g.name in FOOT_GROUPS}
        if not idx:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        for v in me.vertices:
            if any(ge.group in idx and ge.weight > 0.4 for ge in v.groups):
                z = (mw @ v.co).z
                if z < best:
                    best = z
        ev.to_mesh_clear()
    return best


fs, fe = int(act.frame_range[0]), int(act.frame_range[1])
zs = [foot_min_z(f) for f in range(fs, fe + 1)]
print("CLIP", fs, fe)
print("FOOT_MIN_Z", [round(z, 3) for z in zs])
print("MEAN_ABS", round(sum(abs(z) for z in zs) / len(zs), 4))
print("MIN", round(min(zs), 4), "MAX", round(max(zs), 4))

# verify scale survived
b = [pb for pb in arm.pose.bones if short(pb.name) == "LeftUpLeg"][0]
bpy.context.scene.frame_set(12)
print("SCALE_AFTER_FRAME_SET", [round(v, 3) for v in b.scale])

# ---- render ----
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 900, 900
scene.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("W")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.95, 0.96, 1)

bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
gm = bpy.data.materials.new("g")
gm.use_nodes = True
gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.87, 0.9, 1)
bpy.context.object.data.materials.append(gm)

bpy.ops.object.camera_add(location=(0.0, -3.0, 0.85))
cam = bpy.context.object
d = Vector((0, 0, 0.62)) - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.0
scene.camera = cam
bpy.ops.object.light_add(type="AREA", location=(2, -3, 3))
bpy.context.object.data.energy = 900
bpy.context.object.data.size = 6

scene.frame_set(12)
scene.render.filepath = os.path.join(OUT, "test_chibi_scale_ok.png")
bpy.ops.render.render(write_still=True)
print("rendered")
