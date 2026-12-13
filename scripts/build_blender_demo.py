r"""
Build a real Blender 3D character scene from the retargeting pipeline.

Proposal 3.6: "BVH / FBX motions are loaded onto the source rig, retargeted to
the target rig, solved with built-in two-bone IK constraints, and rendered
offscreen for the demo."

This script constructs a stylized (chibi) skeleton with a body mesh, bakes the
retargeted motion (naive vs full pipeline) into Blender keyframes, places both
side by side, saves a .blend (open it in Blender to orbit/drag/play), exports a
.glb, and renders offscreen demo frames.

Run with the framework .venv (has bpy 5.1.2):
    .venv\Scripts\python.exe scripts\build_blender_demo.py
"""
from __future__ import annotations

import json
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.skeleton import Skeleton
from src.io import synthetic
from src.retarget import pipeline

CFG = os.path.join(ROOT, "config")
OUT = os.path.join(ROOT, "results", "blender")
os.makedirs(OUT, exist_ok=True)

with open(os.path.join(CFG, "joint_map.json"), encoding="utf8") as f:
    JM = json.load(f)
with open(os.path.join(CFG, "proportions.json"), encoding="utf8") as f:
    PROPS = json.load(f)
with open(os.path.join(CFG, "params.json"), encoding="utf8") as f:
    PARAMS = json.load(f)

N_FRAMES = 90
FPS = 30


def to_blender(p) -> Vector:
    """Framework frame is X-forward / Y-up / Z-lateral -> Blender Z-up."""
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    return Vector((x, z, y))


def fk_positions(rig: Skeleton, motion: dict, frame: int) -> dict[str, Vector]:
    rig.set_pose(motion["angles"][frame],
                 Vector((0.0, motion["root_y"][frame], 0.0)))
    pos = rig.forward_kinematics()
    return {n: to_blender(v) for n, v in pos.items()}


# --------------------------------------------------------------------------- #
# Scene construction
# --------------------------------------------------------------------------- #
def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for data in (bpy.data.meshes, bpy.data.materials, bpy.data.armatures):
        for block in list(data):
            if block.users == 0:
                data.remove(block)


def mat(name, rgb, roughness=0.8):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1.0)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
    return m


def make_cylinder(name, radius, material):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=2.0)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    return o


def make_sphere(name, radius, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=radius)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(material)
    return o


BONES = [
    ("Hips", "Spine"), ("Spine", "Spine1"), ("Spine1", "Spine2"),
    ("Spine2", "Neck"), ("Neck", "Head"),
    ("Spine2", "LeftShoulder"), ("LeftShoulder", "LeftArm"),
    ("LeftArm", "LeftForeArm"), ("LeftForeArm", "LeftHand"),
    ("Spine2", "RightShoulder"), ("RightShoulder", "RightArm"),
    ("RightArm", "RightForeArm"), ("RightForeArm", "RightHand"),
    ("Hips", "LeftUpLeg"), ("LeftUpLeg", "LeftLeg"),
    ("LeftLeg", "LeftFoot"), ("LeftFoot", "LeftToeBase"),
    ("Hips", "RightUpLeg"), ("RightUpLeg", "RightLeg"),
    ("RightLeg", "RightFoot"), ("RightFoot", "RightToeBase"),
]


def radius_for(parent, child):
    if "Head" in (parent, child) or "Neck" in (parent, child):
        return 0.055
    if "Hand" in child or "Hand" in parent:
        return 0.022
    if "Foot" in child or "Toe" in child or "Leg" in parent:
        return 0.038
    if "Arm" in child or "Arm" in parent or "Shoulder" in child:
        return 0.026
    return 0.055  # torso


def build_character(label, x_offset, material, joint_material, rig, motion):
    """Create one character's body + joints, bake animation keyframes."""
    root = bpy.data.objects.new(f"{label}_root", None)
    bpy.context.collection.objects.link(root)
    root.location = (x_offset, 0, 0)

    seg_objs = {}
    joint_objs = {}
    for parent, child in BONES:
        o = make_cylinder(f"{label}_bone_{parent}_{child}", radius_for(parent, child), material)
        seg_objs[(parent, child)] = o
    for n in rig.joints:
        r = 0.14 if n == "Head" else 0.022
        o = make_sphere(f"{label}_joint_{n}", r, joint_material)
        joint_objs[n] = o

    for f in range(N_FRAMES):
        pos = fk_positions(rig, motion, f)
        for parent, child in BONES:
            if parent not in pos or child not in pos:
                continue
            a, b = pos[parent], pos[child]
            delta = b - a
            o = seg_objs[(parent, child)]
            o.location = (a + b) / 2.0 + Vector((x_offset, 0, 0))
            if delta.length > 1e-6:
                o.rotation_euler = delta.to_track_quat("Z", "Y").to_euler()
            o.scale = (1.0, 1.0, max(delta.length / 2.0, 0.005))
            o.keyframe_insert("location", frame=f + 1)
            o.keyframe_insert("rotation_euler", frame=f + 1)
            o.keyframe_insert("scale", frame=f + 1)
        for n, o in joint_objs.items():
            if n in pos:
                p = pos[n]
                o.location = p + Vector((x_offset, 0, 0))
                o.keyframe_insert("location", frame=f + 1)
    return root


def build_scene():
    clear_scene()
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = N_FRAMES
    scene.render.fps = FPS

    src = synthetic.make_standard_rig("standard")
    tgt = synthetic.make_stylized_rig(PROPS["chibi"], "chibi")
    motion = synthetic.make_motion("walk", N_FRAMES, FPS)
    naive = pipeline.retarget(motion, src, tgt, JM, PROPS["chibi"], PARAMS, "L0_naive")
    full = pipeline.retarget(motion, src, tgt, JM, PROPS["chibi"], PARAMS, "L3_full")

    # distinct greys so naive / full are easy to tell apart
    dark = mat("body_naive", (0.15, 0.15, 0.15))
    mid = mat("body_full", (0.45, 0.45, 0.45))
    light = mat("joint_light", (0.85, 0.85, 0.85))
    build_character("naive", -0.72, dark, light, tgt, naive)
    build_character("full", 0.72, mid, light, tgt, full)

    # ground plane
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "ground"
    ground.data.materials.append(mat("ground_mat", (0.92, 0.92, 0.92)))

    # camera: look along -Y so X (horizontal split) and Z (up) are both visible.
    # Straight-on view keeps the two characters the same apparent size.
    bpy.ops.object.camera_add(location=(0.0, -4.0, 0.75))
    cam = bpy.context.object
    cam.name = "demo_camera"
    direction = Vector((0.0, 0.0, 0.62)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.9  # horizontal width; aspect 2:1 -> ~1.45 vertical
    scene.camera = cam

    # lighting
    bpy.ops.object.light_add(type="AREA", location=(0.0, -2.5, 3.5))
    lamp = bpy.context.object
    lamp.data.energy = 600
    lamp.data.size = 5

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world.color = (1.0, 1.0, 1.0)
    return scene


def save_and_export(scene):
    blend = os.path.join(OUT, "retarget_demo.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print("saved", blend)

    glb = os.path.join(OUT, "retarget_demo.glb")
    try:
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB",
                                  export_animations=True, export_frame_range=True)
        print("exported", glb, os.path.getsize(glb))
    except Exception as e:
        print("glb export skipped:", e)

    # offscreen frames (sample every 9 frames)
    render_dir = os.path.join(OUT, "frames")
    os.makedirs(render_dir, exist_ok=True)
    for f in (1, 10, 19, 28, 37, 46):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(render_dir, f"frame_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
    print("rendered frames ->", render_dir)


if __name__ == "__main__":
    s = build_scene()
    save_and_export(s)
    print("BLENDER DEMO DONE")
