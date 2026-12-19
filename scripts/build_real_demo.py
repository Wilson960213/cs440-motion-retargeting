r"""
Real-model retarget demo (clean render pass).

SOURCE : Xbot.glb - 49k-triangle Beta base mesh on a Mixamo-standard skeleton
         (mixamorig:*, 67 bones) with a baked 30-frame walk clip.
TARGET : the same rig restyled to chibi proportions through pose-bone scale
         (legs x0.55, arms x0.74, head x1.38, neck x1.12; factors are world
         lengths, solved per rig by src/io/real_asset.py::apply_bone_scale).
         The clip's root height was authored for standard proportions and no
         longer matches the shorter body.

LEFT  = NAIVE : rotations only, root untouched  -> the mesh floats ~0.37 m.
RIGHT = FULL  : + per-frame root grounding (proposal 3.4) -> lowest foot vertex on z=0.

Do NOT call export_scene.gltf here: with export_bake_animation=True it resets
every pose-bone scale to (1,1,1) in memory (and does not carry pose scale into
the GLB anyway), so the exported file and anything rendered after it lose the
chibi proportions while the grounded ctrl offset stays -> right character sinks.

Renders stay clean (no 3D text); labels are composited afterwards by
compose_real_demo.py so they are crisp and never clipped.

Run: .venv\Scripts\python.exe scripts\build_real_demo.py
Env: PREVIEW=1 renders a single still for framing iteration.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.io.real_asset import apply_bone_scale  # noqa: E402

REAL = os.path.join(ROOT, "assets", "rigs", "real")
CHAR = os.environ.get("CHAR", "Xbot.glb")
STEM = os.path.splitext(CHAR)[0].lower()
OUT = os.path.join(ROOT, "results", "blender_real", STEM)
SEQ = os.path.join(OUT, "seq")
os.makedirs(SEQ, exist_ok=True)

CLIP = os.environ.get("CLIP", "walk")
SRC_X, DST_X = -0.80, 0.80
CHIBI_LEG, CHIBI_ARM, CHIBI_HEAD = 0.55, 0.74, 1.38
CHIBI_NECK = 1.12

# World length multipliers relative to the standard rig.  apply_bone_scale reads
# each bone's length axis from the skeleton (Xbot arms run along local X, legs
# along -Y; Soldier runs along +Y) and compensates parent scale inheritance, so
# these numbers are what the mesh measures rather than raw pose-bone scales.
CHIBI = {
    "LeftUpLeg": CHIBI_LEG, "RightUpLeg": CHIBI_LEG,
    "LeftLeg": CHIBI_LEG, "RightLeg": CHIBI_LEG,
    "LeftArm": CHIBI_ARM, "RightArm": CHIBI_ARM,
    "LeftForeArm": CHIBI_ARM, "RightForeArm": CHIBI_ARM,
    "Head": CHIBI_HEAD, "Neck": CHIBI_NECK,
}
FOOT_BONES = ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")


def short(n):
    return n.split(":")[-1]


# --------------------------------------------------------------------------- scene
def make_mat(name, rgb, rough=0.55, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def ground_mat():
    """Grey checker floor: makes z=0 unambiguous in every frame."""
    m = bpy.data.materials.new("mat_ground")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.85
    tex = nt.nodes.new("ShaderNodeTexChecker")
    tex.inputs["Scale"].default_value = 55.0
    tex.inputs["Color1"].default_value = (0.40, 0.43, 0.48, 1)
    tex.inputs["Color2"].default_value = (0.35, 0.38, 0.43, 1)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def area_light(name, loc, target, energy, size):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.size = size
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_scene():
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y = 1280, 720
    r.fps = 30
    r.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = -0.3
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = 24

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.30, 0.35, 0.44, 1)
    bg.inputs[1].default_value = 0.75

    bpy.ops.mesh.primitive_plane_add(size=11, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "GROUND"
    ground.data.materials.append(ground_mat())

    # studio backdrop so the floor reads as a floor, not a wall
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.1, 2.6))
    back = bpy.context.object
    back.name = "BACKDROP"
    back.scale = (14, 5.2, 1)
    back.rotation_euler = (math.radians(90), 0, 0)
    back.data.materials.append(make_mat("mat_back", (0.46, 0.50, 0.57), 1.0))

    # floor tape at y=0: a physical z=0 reference right under the characters' feet
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.003))
    tape = bpy.context.object
    tape.name = "TAPE"
    tape.scale = (4.6, 0.055, 0.0035)
    tape.data.materials.append(make_mat("mat_tape", (0.05, 0.06, 0.09), 0.8))

    area_light("KEY", (2.4, -3.0, 3.4), (0, 0, 0.8), 480, 2.2)
    area_light("FILL", (-3.0, -1.8, 1.6), (0, 0, 0.7), 130, 4.0)
    area_light("RIM", (-1.2, 2.6, 2.4), (0, 0, 1.0), 260, 2.0)

    bpy.ops.object.camera_add(location=(0.0, -7.6, 3.05))
    cam = bpy.context.object
    cam.name = "CAM_MAIN"
    cam.rotation_euler = (Vector((0, 0, 0.965)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 3.86
    scene.camera = cam

    bpy.ops.object.camera_add(location=(0.0, -2.4, 0.52))
    zc = bpy.context.object
    zc.name = "CAM_FOOT"
    zc.rotation_euler = (Vector((0, 0, 0.32)) - zc.location).to_track_quat("-Z", "Y").to_euler()
    zc.data.type = "ORTHO"
    zc.data.ortho_scale = 1.12
    return scene, cam, zc


# ----------------------------------------------------------------------- character
def mute_scale_channels(act):
    n = 0
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if fc.data_path.endswith(".scale"):
                        fc.mute = True
                        n += 1
    return n


def import_character(x_offset, tag):
    before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, CHAR))
    new = [o for o in bpy.data.objects if o not in before_o]
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH" and len(o.data.vertices) > 200]

    act = [a for a in bpy.data.actions if a not in before_a and CLIP in a.name.lower()][0]
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    muted = mute_scale_channels(act)

    apply_bone_scale(arm, CHIBI)

    ctrl = bpy.data.objects.new(f"CTRL_{tag}", None)
    bpy.context.collection.objects.link(ctrl)
    ctrl.location = (x_offset, 0.0, 0.0)
    mw = arm.matrix_world.copy()
    arm.parent = ctrl
    arm.matrix_parent_inverse.identity()
    arm.matrix_world = mw

    def textured(ob):
        for m in ob.data.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image:
                        return True
        return False

    keep = any(textured(o) for o in meshes)
    skin = make_mat(f"skin_{tag}", (0.74, 0.55, 0.47), 0.42)
    if not keep:
        for ob in meshes:
            ob.data.materials.clear()
            ob.data.materials.append(skin)

    print(f"[{tag}] act={act.name} muted_scale_ch={muted} meshes={len(meshes)} textures_kept={keep}")
    return {"arm": arm, "act": act, "meshes": meshes, "ctrl": ctrl, "tag": tag}


def foot_min_z(ch, frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ids = {f"mixamorig:{p}" for p in FOOT_BONES}
    best = 1e9
    for ob in ch["meshes"]:
        idx = {g.index for g in ob.vertex_groups if g.name in ids}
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


def mesh_z_range(ch, frame):
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = 1e9, -1e9
    for ob in ch["meshes"]:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        for v in me.vertices:
            z = (mw @ v.co).z
            lo = min(lo, z)
            hi = max(hi, z)
        ev.to_mesh_clear()
    return lo, hi


TILT = (3.05 - 0.965) / 7.6  # keep the same floor perspective for every character


def frame_cameras(scene, cam, cam_foot, height, float_max):
    """Fit framing to the measured body, so any asset composes the same way.
    The foot close-up is keyed to the float height instead of body height, so both
    the airborne foot and the planted boot stay inside the frame."""
    top = height * 1.05
    bottom = -0.12 * (height / 1.91)
    extent = top - bottom
    tz = (top + bottom) / 2
    cam.location = (0.0, -7.6, tz + 7.6 * TILT)
    cam.rotation_euler = (Vector((0, 0, tz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = extent * scene.render.resolution_x / scene.render.resolution_y

    fz = float_max * 0.45
    f_extent = float_max * 1.9
    cam_foot["tz"] = fz
    cam_foot.data.ortho_scale = f_extent * 940 / 640
    cam_foot.location = (0.0, -2.4, fz + 0.2)
    cam_foot.rotation_euler = (Vector((0, 0, fz)) - cam_foot.location).to_track_quat("-Z", "Y").to_euler()
    return tz, extent


# ---------------------------------------------------------------------------- main
def main():
    preview = os.environ.get("PREVIEW") == "1"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene, cam, cam_foot = setup_scene()

    naive = import_character(SRC_X, "naive")
    full = import_character(DST_X, "full")
    fs, fe = int(naive["act"].frame_range[0]), int(naive["act"].frame_range[1])
    scene.frame_start, scene.frame_end = fs, fe
    print("clip frames", fs, fe)

    lows = [foot_min_z(naive, f) for f in range(fs, fe + 1)]
    naive_err = sum(abs(z) for z in lows) / len(lows)
    const_shift = sum(lows) / len(lows)
    const_err = sum(abs(z - const_shift) for z in lows) / len(lows)

    ctrl = full["ctrl"]
    ctrl.animation_data_create()
    for i, f in enumerate(range(fs, fe + 1)):
        ctrl.location.z = -lows[i]
        ctrl.keyframe_insert("location", index=2, frame=f)
    for fc in ctrl.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"

    fix_lows = [foot_min_z(full, f) for f in range(fs, fe + 1)]
    fix_err = sum(abs(z) for z in fix_lows) / len(fix_lows)

    lo_n, hi_n = mesh_z_range(naive, fs)
    lo_f, hi_f = mesh_z_range(full, fs)
    frame_cameras(scene, cam, cam_foot, hi_n, max(lows))

    # honesty check: both characters must be the same rig playing the same clip
    hips = {}
    for ch in (naive, full):
        bpy.context.scene.frame_set(fs + 9)
        bpy.context.view_layer.update()
        pb = next(b for b in ch["arm"].pose.bones if short(b.name) == "Hips")
        w = ch["arm"].matrix_world @ pb.head
        # remove the controller offset so only the underlying pose is compared
        hips[ch["tag"]] = (w.x - ch["ctrl"].location.x,
                           w.y - ch["ctrl"].location.y,
                           w.z - ch["ctrl"].location.z)
    pose_same = (abs(hips["naive"][1] - hips["full"][1]) < 1e-3
                 and abs(hips["naive"][2] - hips["full"][2]) < 1e-3)

    metrics = {
        "source": {"asset": CHAR, "clip": naive["act"].name, "frames": [fs, fe],
                   "skeleton": "Mixamo standard (mixamorig:*)",
                   "triangles": sum(len(o.data.polygons) for o in naive["meshes"])},
        "target": {"proportions": f"chibi: legs x{CHIBI_LEG}, arms x{CHIBI_ARM}, head x{CHIBI_HEAD}",
                   "height_m": round(hi_n, 3),  # legacy upper Z, retained for readers
                   "vertical_extent_m": round(hi_n - lo_n, 3)},
        "naive": {"grounding_error_m": round(naive_err, 4),
                  "float_min_m": round(min(lows), 4), "float_max_m": round(max(lows), 4),
                  "body_z_range_m": [round(lo_n, 3), round(hi_n, 3)]},
        "constant_shift_only": {"residual_error_m": round(const_err, 4)},
        "full_pipeline": {"grounding_error_m": round(fix_err, 5),
                          "max_error_m": round(max(abs(z) for z in fix_lows), 5),
                          "body_z_range_m": [round(lo_f, 3), round(hi_f, 3)]},
        "error_reduction_pct": round((1 - fix_err / naive_err) * 100, 1),
        "same_rig_same_clip_pose_match": bool(pose_same),
        "per_frame_float_m": [round(z, 4) for z in lows],
        "per_frame_contact_m": [round(z, 4) for z in fix_lows],
    }

    # exact pixel geometry for the 2D annotations composited afterwards
    from bpy_extras.object_utils import world_to_camera_view
    scene.frame_set(fs + 9)
    W, H = scene.render.resolution_x, scene.render.resolution_y

    def px(p):
        co = world_to_camera_view(scene, cam, Vector(p))
        return round(co.x * W, 1), round((1 - co.y) * H, 1)

    x0_px, y0_px = px((0, 0, 0))
    _, y1_px = px((0, 0, 1))
    metrics["annot"] = {
        "width": W, "height": H,
        "ground_py": y0_px,                      # pixel row of z=0 at the feet
        "z_to_py": [round((y1_px - y0_px), 3), round(y0_px, 3)],  # py = a*z + b
        "x_px": {"naive": px((SRC_X, 0, 0))[0], "full": px((DST_X, 0, 0))[0]},
        "head_top_py": round(y0_px + (y1_px - y0_px) * hi_n, 1),
    }
    print("METRICS", json.dumps(metrics))
    print("BODY naive z", round(lo_n, 3), round(hi_n, 3), "| full z", round(lo_f, 3), round(hi_f, 3))

    scene.camera = cam
    if preview:
        scene.frame_set(fs + 9)
        scene.render.filepath = os.path.join(OUT, "preview.png")
        bpy.ops.render.render(write_still=True)
        print("PREVIEW DONE")
        return

    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "real_demo.blend"))
    print("saved blend")

    # stills
    for f in (fs, fs + (fe - fs) // 3, fs + 2 * (fe - fs) // 3, fe - 1):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(OUT, f"frame_{f:03d}.png")
        bpy.ops.render.render(write_still=True)

    # foot close-ups
    scene.render.resolution_x, scene.render.resolution_y = 940, 640
    scene.camera = cam_foot
    for tag, x in (("naive", SRC_X), ("full", DST_X)):
        cam_foot.location.x = x
        cam_foot.rotation_euler = (Vector((x, 0, cam_foot["tz"])) - cam_foot.location).to_track_quat("-Z", "Y").to_euler()
        scene.frame_set(fs + 9)
        scene.render.filepath = os.path.join(OUT, f"foot_{tag}.png")
        bpy.ops.render.render(write_still=True)

    # full sequence
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    for f in range(fs, fe + 1):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(SEQ, f"{f - fs:04d}.png")
        bpy.ops.render.render(write_still=True)
    print("sequence rendered", len(os.listdir(SEQ)))

    with open(os.path.join(OUT, "metrics.json"), "w", encoding="utf8") as fp:
        json.dump(metrics, fp, indent=2)

    print("REAL DEMO DONE")


if __name__ == "__main__":
    main()
