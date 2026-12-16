r"""
Quick visual test: VRoid anime avatar driven by a Mixamo clip via AnimeRig.

Env: VRM=AvatarSample_A  CLIP=Jumping_Jacks  FRACS=0.1,0.35,0.6,0.85  SIZE=800

Run: .venv\Scripts\python.exe scripts\test_anime_pose.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.io.anime_rig import AnimeRig, import_vroid  # noqa: E402
from src.io.mixamo_glb import MixamoClip  # noqa: E402

VRM = os.environ.get("VRM", "AvatarSample_A")
CLIP = os.environ.get("CLIP", "Jumping_Jacks")
FRACS = [float(s) for s in os.environ.get("FRACS", "0.05,0.35,0.6,0.85").split(",")]
SIZE = int(os.environ.get("SIZE", "800"))

OUT = os.path.join(ROOT, "results", "blender_anime", "test")
os.makedirs(OUT, exist_ok=True)


def make_mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def make_floor_mat():
    m = bpy.data.materials.new("mat_floor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.7
    tex = nt.nodes.new("ShaderNodeTexChecker")
    tex.inputs["Scale"].default_value = 42.0
    tex.inputs["Color1"].default_value = (0.86, 0.88, 0.93, 1)
    tex.inputs["Color2"].default_value = (0.79, 0.82, 0.89, 1)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.size = size
    ob.data.color = color
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_scene():
    sc = bpy.context.scene
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x = r.resolution_y = SIZE
    r.fps = 30
    r.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.55
    if hasattr(sc, "eevee"):
        sc.eevee.taa_render_samples = 24
        sc.eevee.use_shadows = True
        sc.eevee.use_raytracing = True

    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.42, 0.52, 0.72, 1)
    bg.inputs[1].default_value = 0.55

    bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0))
    g = bpy.context.object
    g.name = "FLOOR"
    g.data.materials.append(make_floor_mat())

    # soft curved backdrop suggestion: big vertical plane behind
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.4, 2.6))
    bk = bpy.context.object
    bk.name = "BACKDROP"
    bk.scale = (16, 6, 1)
    bk.rotation_euler = (math.radians(90), 0, 0)
    bk.data.materials.append(make_mat("mat_back", (0.56, 0.64, 0.80), 1.0))

    area_light("KEY", (2.2, -3.0, 3.4), (0, 0, 0.9), 300, 2.4)
    area_light("FILL", (-3.0, -2.0, 1.8), (0, 0, 0.8), 90, 4.0, (0.92, 0.95, 1.0))
    area_light("RIM", (-1.0, 2.6, 2.6), (0, 0, 1.1), 180, 2.0)

    # visible height ~2.15 m for a square frame; d = h / (2*tan(hfov/2))
    lens = 40.0
    d = 2.15 / (2.0 * (18.0 / lens)) * (SIZE / SIZE)
    bpy.ops.object.camera_add(location=(0.0, -d, 1.02))
    cam = bpy.context.object
    cam.name = "CAM"
    cam.rotation_euler = (Vector((0, 0, 0.84)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    sc.camera = cam
    return sc, cam


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam = setup_scene()

    vrm_path = os.path.join(ROOT, "assets", "rigs", "anime", VRM + ".vrm")
    clip_path = os.path.join(ROOT, "assets", "motions", "mixamo_glb", CLIP + ".glb")
    if not os.path.exists(clip_path):
        clip_path = os.path.join(ROOT, "assets", "motions", "_candidates", CLIP + ".glb")
    work = os.path.join(ROOT, "results", "blender_anime", "_work")
    arm, meshes = import_vroid(vrm_path, work)
    body = next(o for o in meshes if o.name.startswith("Body"))
    print("== imported", VRM, "arm bones", len(arm.data.bones), "meshes", [(o.name, len(o.data.vertices)) for o in meshes],
          "body", body.name)

    clip = MixamoClip(clip_path, fps=30.0)
    print("== clip", clip.name, "dur", round(clip.duration, 2), "frames", clip.n_frames)

    # face the camera: VRM 0.x faces +Y in Blender after glTF import; camera is at -Y
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (0.0, 0.0, math.pi)

    rig = AnimeRig(arm, body, clip, hips_scale=1.0)
    print("== mapped bones", len(rig.restA), "foot verts", rig.n_foot_idx, "order0", rig.order[:4])

    # diagnostics for first frame
    n = clip.n_frames
    picks = sorted({min(n - 1, max(0, int(round(f * (n - 1))))) for f in FRACS})
    inplace = os.environ.get("INPLACE", "1") == "1"

    def hips_arm():
        return arm.pose.bones["J_Bip_C_Hips"].head.copy()

    rig.apply(0)
    bpy.context.view_layer.update()
    h0 = hips_arm()
    for k, fi in enumerate(picks):
        rig.apply(fi)
        bpy.context.view_layer.update()
        if inplace:
            h = hips_arm()
            # armature is yawed 180 deg for camera: world x = -hx + loc.x
            arm.location.x = h.x - h0.x
            arm.location.y = h.y - h0.y
            bpy.context.view_layer.update()
        zmin = rig.foot_min_z()
        lo, hi = rig.body_z_range()
        arm.location.z = -zmin  # ground for the test still
        bpy.context.view_layer.update()
        head = arm.matrix_world @ arm.pose.bones["J_Bip_C_Head"].head
        lh = arm.matrix_world @ arm.pose.bones["J_Bip_L_Hand"].head
        rh = arm.matrix_world @ arm.pose.bones["J_Bip_R_Hand"].head
        lf = arm.matrix_world @ arm.pose.bones["J_Bip_L_Foot"].head
        rf = arm.matrix_world @ arm.pose.bones["J_Bip_R_Foot"].head
        print("  f=%3d zmin=%+.3f body_z=[%.3f,%.3f] head=(%.2f,%.2f,%.2f) Lhand=(%.2f,%.2f,%.2f) Rhand=(%.2f,%.2f,%.2f) Lfoot=(%.2f,%.2f,%.2f) Rfoot=(%.2f,%.2f,%.2f)" % (
            fi, zmin, lo, hi, head.x, head.y, head.z, lh.x, lh.y, lh.z, rh.x, rh.y, rh.z, lf.x, lf.y, lf.z, rf.x, rf.y, rf.z))
        sc.render.filepath = os.path.join(OUT, "%s_%s_%d.png" % (CLIP, VRM, k))
        bpy.ops.render.render(write_still=True)
    print("TEST DONE")


if __name__ == "__main__":
    main()
