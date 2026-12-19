"""
Blender (bpy) asset loader - primary path for real Mixamo / VRoid assets.

Proposal section 3.6: "BVH / FBX motions are loaded onto the source rig,
retargeted to the target rig, solved with built-in two-bone IK constraints,
and rendered offscreen for the demo."

This module imports bpy lazily so the rest of the framework (skeleton math,
metrics, experiments) runs without Blender.  It converts Blender armatures
into the framework's Skeleton representation and writes retargeted poses back
onto a Blender rig for rendering.
"""
from __future__ import annotations

import numpy as np

from ..skeleton import Skeleton, rotvec_to_matrix

_PREFIX = "mixamorig:"


def _bpy():
    try:
        import bpy
        return bpy
    except ImportError as e:
        raise RuntimeError("bpy not available - run with the framework .venv (see README)") from e


def _rest_basis(arm, bone):
    """Bone local coordinates to the synthetic rig's Y-up rest axes."""
    from mathutils import Quaternion
    return (Quaternion((1, 0, 0), -np.pi / 2) @ arm.matrix_world.to_quaternion()
            @ bone.matrix_local.to_quaternion())


def load_bvh(path: str, root_name: str = "Hips") -> dict:
    """Load a Mixamo BVH motion into a per-frame pose sequence.

    Returns a motion dict: {name, angles[{joint:rotvec}], root_y, stance_L/R,
    fps}.  Stance masks are derived from foot velocity/height (proposal 3.5)
    because BVH carries no authored support flags.
    """
    bpy = _bpy()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_anim.bvh(filepath=path, update_scene_fps=True)
    obj = bpy.context.selected_objects[0]

    fps = bpy.context.scene.render.fps / bpy.context.scene.render.fps_base
    action = obj.animation_data.action
    frame_start, frame_end = int(action.frame_range[0]), int(action.frame_range[1])

    # Collect bone names (strip Mixamo prefix) and sample rotations per frame
    bone_names = [b.name for b in obj.pose.bones]
    angles: list[dict[str, np.ndarray]] = []
    root_y: list[float] = []
    for f in range(frame_start, frame_end + 1):
        bpy.context.scene.frame_set(f)
        frame_pose: dict[str, np.ndarray] = {}
        for pb in obj.pose.bones:
            name = pb.name.split(":")[-1]
            # The math pipeline consumes rotation vectors, independent of BVH Euler order.
            basis = _rest_basis(obj, pb.bone)
            q = basis @ pb.matrix_basis.to_quaternion() @ basis.inverted()
            if q.w < 0:
                q.negate()
            frame_pose[name] = np.asarray(q.axis[:], dtype=float) * q.angle
        angles.append(frame_pose)
        root_bone = next((pb for pb in obj.pose.bones if root_name in pb.name), None)
        root_y.append(float((obj.matrix_world @ root_bone.head).z) if root_bone else 0.0)

    motion = {"name": path.split("/")[-1], "angles": angles, "root_y": root_y,
              "fps": fps, "bone_names": bone_names}
    # stance from foot velocity + height
    from .synthetic import detect_stance_from_motion
    motion["stance_L"], motion["stance_R"] = detect_stance_from_motion(
        motion, vel_thresh=0.02, height_thresh=0.04)
    return motion


def load_fbx_rig(path: str) -> Skeleton:
    """Load a target rig (e.g. VRoid-exported FBX) into a Skeleton."""
    bpy = _bpy()
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.fbx(filepath=path)
    arm = next(o for o in bpy.context.selected_objects if o.type == 'ARMATURE')
    sk = Skeleton(name=arm.name, root="Hips")
    if not any(b.name.split(":")[-1] == "Hips" and b.parent is None for b in arm.data.bones):
        raise ValueError("The FBX fallback requires a Mixamo rig with Hips as its root.")
    for b in arm.data.bones:
        name = b.name.split(":")[-1]
        parent = b.parent.name.split(":")[-1] if b.parent else None
        v = arm.matrix_world @ b.head_local
        if b.parent:
            v -= arm.matrix_world @ b.parent.head_local
        sk.add(name, parent, np.array([v.x, v.z, -v.y]))
    return sk


def apply_pose_to_armature(arm, motion: dict, frame: int) -> None:
    """Write one retargeted frame onto a Blender armature (for rendering)."""
    fr = motion["angles"][frame]
    for pb in arm.pose.bones:
        name = pb.name.split(":")[-1]
        if name in fr:
            from mathutils import Matrix
            pb.rotation_mode = 'QUATERNION'
            q = Matrix(rotvec_to_matrix(fr[name]).tolist()).to_quaternion()
            basis = _rest_basis(arm, pb.bone)
            pb.rotation_quaternion = basis.inverted() @ q @ basis
    root_bone = next((pb for pb in arm.pose.bones if 'Hips' in pb.name), None)
    if root_bone is not None:
        # Replace world height, preserving the rest horizontal position.
        rest = root_bone.bone.matrix_local
        point = arm.matrix_world @ rest.translation
        point.z = float(motion["root_y"][frame])
        root_bone.location = (arm.matrix_world @ rest).inverted() @ point


def _ensure_camera(scene) -> None:
    """Create and aim a camera at the origin if the scene has none (3.6)."""
    bpy = _bpy()
    cam = scene.camera
    if cam is None:
        cam_data = bpy.data.cameras.new("RetargetCamera")
        cam = bpy.data.objects.new("RetargetCamera", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.location = (0.0, -4.0, 1.2)
    # aim at origin
    direction = -cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.6


def render_offscreen(arm, motion: dict, out_dir: str, params: dict) -> list[str]:
    """Render the retargeted motion offscreen to PNG frames (proposal 3.6)."""
    bpy = _bpy()
    import os
    os.makedirs(out_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    _ensure_camera(scene)
    out: list[str] = []
    step = max(1, int(params.get("render_step", 6)))
    for f in range(0, len(motion["angles"]), step):
        scene.frame_set(f)
        apply_pose_to_armature(arm, motion, f)
        bpy.context.view_layer.update()
        path = f"{out_dir}/frame_{f:04d}.png"
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        out.append(path)
    return out
