"""Test: rebuild rest pose proportions by shifting bone HEADS only (tails are garbage
from the glTF importer), then measure real foot contact via skinned vertices.

Renders one frame at the middle of the walk clip so we can see the chibi shape.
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
acts = [a for a in bpy.data.actions if "walk" in a.name.lower()]
act = acts[0]
if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = act


def short(b):
    return b.name.split(":")[-1]


# ---- shift bone heads: shorten legs to 55%, arms to 70%, stretch spine 12% ----
FS = 1.0  # armature space is already vertical-Z (matrix_world is a pure 0.01 uniform scale)

bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
by_short = {short(b): b for b in eb}
conn_backup = {b.name: b.use_connect for b in eb}
for b in eb:
    b.use_connect = False


def subtree(b):
    out, stack = [], [b]
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(list(n.children))
    return out


def shift_chain(names, factor):
    """Shorten each bone in names by moving its children's heads up by (1-factor)*seg."""
    for name in names:
        b = by_short[name]
        seg = b.length
        # real anatomical length = distance to first child head
        if b.children:
            seg = (b.children[0].head - b.head).length
        delta = seg * (1.0 - factor)
        for c in b.children:
            for d in subtree(c):
                d.head = d.head + Vector((0, 0, delta * FS))
                d.tail = d.tail + Vector((0, 0, delta * FS))


shift_chain(["LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg"], 0.55)
shift_chain(["LeftArm", "LeftForeArm", "RightArm", "RightForeArm"], 0.72)

for b in eb:
    b.use_connect = conn_backup.get(b.name, False)
bpy.ops.object.mode_set(mode="OBJECT")

print("--- after proportion edit (world z of heads) ---")
for n in ("Hips", "LeftUpLeg", "LeftLeg", "LeftFoot", "LeftToeBase"):
    b = arm.data.bones["mixamorig:" + n] if arm.data.bones.get("mixamorig:" + n) else arm.data.bones.get(n)
    hw = arm.matrix_world @ b.head_local
    print(f"  {n:12s} head_z={hw.z:.4f}")


# ---- foot contact from skinned vertices ----
FOOT_GROUPS = ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase",
               "mixamorig:LeftFoot", "mixamorig:LeftToeBase",
               "mixamorig:RightFoot", "mixamorig:RightToeBase")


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
        me = ob.evaluated_get(dg).to_mesh()
        mw = ob.matrix_world
        for v in me.vertices:
            if any(ge.group in idx and ge.weight > 0.5 for ge in v.groups):
                z = (mw @ v.co).z
                if z < best:
                    best = z
        ob.evaluated_get(dg).to_mesh_clear()
    return best


print("scan clip...")
fs, fe = int(act.frame_range[0]), int(act.frame_range[1])
zs = [foot_min_z(f) for f in range(fs, fe + 1)]
print("CLIP", fs, fe)
print("FOOT_MIN_Z", [round(z, 4) for z in zs])
print("MEAN_ABS", round(sum(abs(z) for z in zs) / len(zs), 4))

# ---- quick render to eyeball the proportions ----
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 900, 900
scene.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("W")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.95, 0.95, 0.95, 1)

bpy.ops.object.camera_add(location=(2.2, -2.4, 1.0))
cam = bpy.context.object
d = Vector((0, 0, 0.75)) - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.2
scene.camera = cam
bpy.ops.object.light_add(type="AREA", location=(2, -3, 3))
bpy.context.object.data.energy = 900
bpy.context.object.data.size = 6

scene.frame_set(12)
scene.render.filepath = os.path.join(OUT, "test_chibi_rest.png")
bpy.ops.render.render(write_still=True)
print("rendered")
