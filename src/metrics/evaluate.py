"""
Four-metric evaluation protocol (proposal section 4, Metrics).

m1 Penetration      - distance between limb segments and torso capsule/mesh.
                      A bounding-box proxy is NOT used (over-reports big heads).
m2 Foot sliding     - sum of per-frame ankle displacement during stance.
m3 Grounding error  - mean |lowest foot point - ground plane|.
m4 Motion fidelity  - mean per-joint rotation error + end-effector trajectory
                      error vs source, so no method wins by freezing motion.

The stance signal is the same one that drives IK locking (proposal 3.5), so
the evaluation measures exactly what the method targets.
"""
from __future__ import annotations

import numpy as np

from ..skeleton import Skeleton
from ..io.synthetic import ANKLE_NAMES

GROUND_Y = 0.0
TORSO_JOINTS = ["Hips", "Spine", "Spine1", "Spine2", "Neck"]
LIMB_ENDPOINTS = ["LeftFoot", "RightFoot", "LeftHand", "RightHand",
                  "LeftToeBase", "RightToeBase"]


def _pose_positions(sk: Skeleton, motion: dict) -> list[dict[str, np.ndarray]]:
    out = []
    for f, fr in enumerate(motion["angles"]):
        sk.set_pose(fr, np.array([0.0, motion["root_y"][f], 0.0]))
        out.append(sk.forward_kinematics())
    return out


def _point_to_segment(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    L2 = float(np.dot(ab, ab))
    if L2 < 1e-12:
        return float(np.linalg.norm(p - a))
    t = float(np.clip(np.dot(p - a, ab) / L2, 0.0, 1.0))
    return float(np.linalg.norm(p - (a + t * ab)))


# --------------------------------------------------------------------------- #
# m1 Penetration (capsule distance, not bounding box)
# --------------------------------------------------------------------------- #
def penetration(poses: list[dict[str, np.ndarray]], capsule_radius: float = 0.09) -> float:
    """Mean overlap depth of limb endpoints into the torso capsule.

    The torso is modelled as a chain of capsule segments between consecutive
    spine joints; limb end-effectors are tested against these segments.  A
    bounding-box proxy would over-report for large-head stylized rigs, so it
    is deliberately avoided (proposal m1).
    """
    vals = []
    for pos in poses:
        segs = [(pos[TORSO_JOINTS[i]], pos[TORSO_JOINTS[i+1]])
                for i in range(len(TORSO_JOINTS) - 1) if TORSO_JOINTS[i] in pos and TORSO_JOINTS[i+1] in pos]
        for end in LIMB_ENDPOINTS:
            if end not in pos:
                continue
            p = pos[end]
            d = min((_point_to_segment(p, a, b) for a, b in segs), default=1e9)
            overlap = max(0.0, capsule_radius - d)
            vals.append(overlap)
    return float(np.mean(vals)) if vals else 0.0


# --------------------------------------------------------------------------- #
# m2 Foot sliding (stance ankle displacement)
# --------------------------------------------------------------------------- #
def foot_sliding(poses: list[dict[str, np.ndarray]], stance_L: list[bool], stance_R: list[bool],
                 rig_height: float = 1.0) -> float:
    """Sum of per-frame horizontal ankle displacement while the foot is in stance.

    ``poses`` are FK joint positions (from ``_pose_positions``): the ankle is the
    Foot joint's *position*, not its rotation.  y is up in this framework, so the
    horizontal drift is the x-z component -- the same definition as
    ``real_evaluate.foot_sliding``.  Normalized by rig height so different
    proportions are comparable.
    """
    total = 0.0
    for side, stance in (("Left", stance_L), ("Right", stance_R)):
        ankle = f"{side}Foot"
        for f in range(1, len(poses)):
            if stance[f] and stance[f-1]:
                a = poses[f-1].get(ankle)
                b = poses[f].get(ankle)
                if a is not None and b is not None:
                    d = np.asarray(b) - np.asarray(a)
                    total += float(np.hypot(d[0], d[2]))
    return float(total / rig_height)


# --------------------------------------------------------------------------- #
# m3 Grounding error
# --------------------------------------------------------------------------- #
def grounding_error(poses: list[dict[str, np.ndarray]], rig_height: float = 1.0) -> float:
    """Mean absolute distance of the lowest foot point to the ground plane."""
    errs = []
    for pos in poses:
        ys = [pos[n][1] for n in ANKLE_NAMES if n in pos]
        if ys:
            errs.append(abs(min(ys) - GROUND_Y))
    return float(np.mean(errs) / rig_height) if errs else 0.0


# --------------------------------------------------------------------------- #
# m4 Motion fidelity (rotation + end-effector trajectory)
# --------------------------------------------------------------------------- #
def motion_fidelity(src_motion: dict, tgt_motion: dict,
                    src_rig: Skeleton, tgt_rig: Skeleton,
                    pairs: list[tuple[str, str]]) -> dict[str, float]:
    """Per-joint rotation error and end-effector trajectory error vs source.

    A method cannot score well by freezing the motion: rotation error would
    not capture that, but the end-effector trajectory term does (proposal m4).
    """
    rot_errs: list[float] = []
    traj_errs: list[float] = []
    n = min(len(src_motion["angles"]), len(tgt_motion["angles"]))
    for f in range(n):
        s_ang = src_motion["angles"][f]
        t_ang = tgt_motion["angles"][f]
        for s_name, t_name in pairs:
            if s_name in s_ang and t_name in t_ang:
                rot_errs.append(float(np.linalg.norm(
                    np.asarray(s_ang[s_name]) - np.asarray(t_ang[t_name]))))
        # end-effector trajectory in world space, normalized by rig height
        src_sk = src_rig.copy(); tgt_sk = tgt_rig.copy()
        src_sk.set_pose(s_ang, np.array([0.0, src_motion["root_y"][f], 0.0]))
        tgt_sk.set_pose(t_ang, np.array([0.0, tgt_motion["root_y"][f], 0.0]))
        sp = src_sk.forward_kinematics(); tp = tgt_sk.forward_kinematics()
        for s_name, t_name in pairs:
            if s_name in sp and t_name in tp and s_name in LIMB_ENDPOINTS:
                traj_errs.append(float(np.linalg.norm(sp[s_name] - tp[t_name])))
    return {
        "rotation_error": float(np.mean(rot_errs)) if rot_errs else 0.0,
        "trajectory_error": float(np.mean(traj_errs)) if traj_errs else 0.0,
        "fidelity": float(np.mean(rot_errs) + np.mean(traj_errs)) if rot_errs else 0.0,
    }


# --------------------------------------------------------------------------- #
# Aggregate
# --------------------------------------------------------------------------- #
def evaluate_motion(src_motion: dict, tgt_motion: dict, src_rig: Skeleton,
                    tgt_rig: Skeleton, pairs: list[tuple[str, str]],
                    stance_L: list[bool], stance_R: list[bool],
                    rig_height: float = 1.0) -> dict[str, float]:
    """Compute all four metrics for one (motion x proportion x method) cell."""
    poses = _pose_positions(tgt_rig, tgt_motion)
    fid = motion_fidelity(src_motion, tgt_motion, src_rig, tgt_rig, pairs)
    return {
        "m1_penetration": penetration(poses),
        "m2_foot_sliding": foot_sliding(poses, stance_L, stance_R, rig_height),
        "m3_grounding": grounding_error(poses, rig_height),
        "m4_rotation_error": fid["rotation_error"],
        "m4_trajectory_error": fid["trajectory_error"],
        "m4_fidelity": fid["fidelity"],
    }
