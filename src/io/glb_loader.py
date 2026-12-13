"""
Load real Mixamo-style GLB characters (Xbot / Soldier) into the framework.

These GLB files carry a full mesh and a standard Mixamo skeleton
(`mixamorig:*` bones) with baked animations, so they plug straight into the
four-metric protocol and can be rendered as the polished demo character.

Because the mesh is skinned to the original skeleton, bone lengths cannot be
freely rescaled without breaking skinning.  We therefore evaluate two things
on the real character:
  * naive playback of the source walk (proposal "naive retarget" baseline)
  * root-grounding correction (proposal 3.4) applied on top, which removes
    foot floating / sinking visible in the raw clip.
The proportion (chibi) sweep uses the procedural rigs (synthetic.py), which is
exactly the proposal's documented fallback.
"""
from __future__ import annotations

import numpy as np


def _bpy():
    import bpy
    return bpy


# Mixamo bone suffixes that matter for feet / grounding
FOOT_BONES = ["LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"]
ANKLE_BONES = ["LeftFoot", "RightFoot"]


def load_glb_character(path: str, action_name: str | None = None):
    """Import a GLB and return (armature, action) with the requested action set.

    Note: does NOT reset the scene, so callers can import multiple characters
    into one scene. Reset once yourself before the first import.
    """
    bpy = _bpy()
    before = set(o.name for o in bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new_objs = [o for o in bpy.data.objects if o.name not in before]
    arm = next((o for o in new_objs if o.type == "ARMATURE"), None)
    if arm is None:
        raise RuntimeError(f"no armature in {path}")
    action = None
    if action_name:
        cand = [a for a in bpy.data.actions if action_name.lower() in a.name.lower()]
        if cand:
            action = cand[0]
            if not arm.animation_data:
                arm.animation_data_create()
            arm.animation_data.action = action
    return arm, action


def sample_foot_positions(arm, frame: int) -> dict[str, np.ndarray]:
    """World-space positions of the foot/toe bones at a given frame."""
    bpy = _bpy()
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    out = {}
    for b in arm.pose.bones:
        name = b.name.split(":")[-1]
        if name in FOOT_BONES:
            out[name] = np.array((arm.matrix_world @ b.matrix).translation)
    return out


def lowest_foot_y(arm, frame: int) -> float:
    pos = sample_foot_positions(arm, frame)
    if not pos:
        return 0.0
    return float(min(p[2] for p in pos.values()))  # glTF import: Z is up


def measure_clip(arm, frame_start: int, frame_end: int) -> dict:
    """Measure grounding + foot travel of a real clip over its frame range."""
    lows = []
    left_x, right_x = [], []
    for f in range(frame_start, frame_end + 1):
        pos = sample_foot_positions(arm, f)
        if not pos:
            continue
        lows.append(min(p[2] for p in pos.values()))
        if "LeftFoot" in pos:
            left_x.append(pos["LeftFoot"])
        if "RightFoot" in pos:
            right_x.append(pos["RightFoot"])

    def travel(track):
        if len(track) < 2:
            return 0.0
        return float(sum(np.linalg.norm(track[i] - track[i - 1]) for i in range(1, len(track))))

    return {
        "grounding_error": float(np.mean([abs(y) for y in lows])) if lows else 0.0,
        "min_foot_y": min(lows) if lows else 0.0,
        "max_foot_y": max(lows) if lows else 0.0,
        "left_foot_travel": travel(left_x),
        "right_foot_travel": travel(right_x),
    }


def ground_correct_armature(arm, frame_start: int, frame_end: int) -> float:
    """Shift the armature root so the lowest foot rests on Z=0 across the clip.

    Applies a constant root offset equal to minus the most-negative foot height
    (so the deepest foot frame touches the ground).  This is the real-character
    analogue of proposal 3.4 grounding correction.
    """
    bpy = _bpy()
    lows = []
    for f in range(frame_start, frame_end + 1):
        lows.append(lowest_foot_y(arm, f))
    if not lows:
        return 0.0
    offset = -min(lows)  # lift so the lowest point sits on ground
    # shift the root bone (in armature local space, Z up after glTF import)
    bpy.context.scene.frame_set(frame_start)
    root = next((b for b in arm.pose.bones if "Hips" in b.name), None)
    if root is not None:
        root.location.z += offset
        root.keyframe_insert("location", frame=frame_start)
    return offset
