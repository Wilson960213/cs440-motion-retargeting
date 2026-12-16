"""
Four-stage retargeting pipeline (proposal section 3.1-3.5).

Levels mirror the proposal's experiments:
  L0 naive        - copy source rotations and root height verbatim
  L1 mapping      - explicit name-based joint correspondence (3.1)
  L2 normalize    - L1 + bone-length normalization (3.2)
  L3 full         - L2 + two-bone IK foot locking (3.3) + grounding (3.4)

Every threshold is a parameter (3.6) so the ablation (E2) is reproducible.
"""
from __future__ import annotations

import numpy as np

from ..skeleton import Skeleton, two_bone_ik, rotvec_to_matrix, matrix_to_rotvec
from ..io.synthetic import ANKLE_NAMES

LEVELS = ["L0_naive", "L1_mapping", "L2_normalize", "L3_full"]


# --------------------------------------------------------------------------- #
# 3.1 Skeleton mapping
# --------------------------------------------------------------------------- #
def load_joint_map(joint_map: dict) -> list[tuple[str, str]]:
    """Return [(source_name, target_name)] pairs that exist on both rigs.

    Missing target bones (null) are skipped, tolerating topology differences
    such as absent finger bones (proposal 3.1).
    """
    pairs = []
    for row in joint_map.get("correspondence", []):
        tgt = row.get("target")
        if tgt:
            pairs.append((row["source"], tgt))
    return pairs


def apply_mapping(source_pose: dict[str, np.ndarray], pairs: list[tuple[str, str]]) -> dict[str, np.ndarray]:
    """Copy rotations using the explicit correspondence table."""
    return {tgt: np.asarray(source_pose[src], dtype=float).copy()
            for src, tgt in pairs if src in source_pose}


# --------------------------------------------------------------------------- #
# 3.2 Bone-length normalization (preserve rotation, adapt length)
# --------------------------------------------------------------------------- #
def normalize_bones(target: Skeleton, bone_scale: dict[str, float]) -> Skeleton:
    """Rescale each bone chain to the target character's proportions.

    Rotations are untouched; this keeps motion semantics while making
    end-effectors land at plausible positions on the stylized rig (3.2).

    ``target`` must be the *unscaled* rig: the rigs handed to ``retarget()``
    are already stylised (``make_stylized_rig`` / the real ``Character``
    constructor apply ``bone_scale``), and scaling them a second time would
    square the proportions (chibi legs x0.5 -> x0.25).
    """
    return target.scaled(bone_scale)


# --------------------------------------------------------------------------- #
# 3.3 Foot locking with two-bone IK
# --------------------------------------------------------------------------- #
def lock_feet_in_stance(sk: Skeleton, angle_seq: list[dict[str, np.ndarray]],
                        root_ys: list[float], stance_L: list[bool], stance_R: list[bool],
                        lock_strength: float = 1.0) -> list[dict[str, np.ndarray]]:
    """Pin the stance foot end-effector in world space using analytic 2-bone IK.

    For each support frame the ankle is held at the position it had at the
    start of the stance window; the hip->knee->ankle chain is re-solved so the
    ankle stays put, removing sliding (proposal 3.3).  The same stance signal
    is used by the sliding metric (3.5).
    """
    out = [dict(fr) for fr in angle_seq]
    anchor: dict[str, np.ndarray | None] = {"Left": None, "Right": None}

    for f, fr in enumerate(out):
        sk.set_pose(fr, np.array([0.0, root_ys[f], 0.0]))
        pos = sk.forward_kinematics()
        # World orientation of every joint.  two_bone_ik returns rotations that map
        # the rest bone direction onto the solved *world* directions, but the pose
        # stores *local* rotations (FK: ori[j] = ori[parent] @ rot(j)).
        ori: dict[str, np.ndarray] = {}
        for n in sk.order():
            j = sk.joints[n]
            R = rotvec_to_matrix(np.asarray(fr.get(n, np.zeros(3)), dtype=float))
            ori[n] = R if j.parent is None else ori[j.parent] @ R
        for side in ("Left", "Right"):
            stance = stance_L[f] if side == "Left" else stance_R[f]
            ankle_name = f"{side}Foot"
            hip_name = f"{side}UpLeg"
            knee_name = f"{side}Leg"
            if not stance:
                anchor[side] = None
                continue
            if anchor[side] is None:
                anchor[side] = pos[ankle_name].copy()
                continue
            hip = pos[hip_name]
            l1 = float(np.linalg.norm(sk.joints[knee_name].offset))
            l2 = float(np.linalg.norm(sk.joints[ankle_name].offset))
            upper, lower = two_bone_ik(hip, anchor[side], l1, l2, bend_hint=np.array([0.0, 0.0, 1.0]))
            # Convert the solver's world-space rotations to local joint rotations.
            R_upper = rotvec_to_matrix(upper)
            R_lower = rotvec_to_matrix(lower)
            parent = sk.joints[hip_name].parent
            R_parent = ori[parent] if parent else np.eye(3)
            upper = matrix_to_rotvec(R_parent.T @ R_upper)   # local at the hip
            lower = matrix_to_rotvec(R_upper.T @ R_lower)    # local at the knee
            # blend by strength (E3 phase-adaptive probe can vary this per frame)
            s = float(np.clip(lock_strength, 0.0, 1.0))
            fr[hip_name] = (1 - s) * fr.get(hip_name, np.zeros(3)) + s * upper
            fr[knee_name] = (1 - s) * fr.get(knee_name, np.zeros(3)) + s * lower
    return out


# --------------------------------------------------------------------------- #
# 3.4 Grounding correction
# --------------------------------------------------------------------------- #
def grounding_correction(root_ys: list[float], lowest_foot_y: list[float],
                         enabled: bool = True) -> list[float]:
    """Adjust root height so the support foot contacts the ground plane.

    Returns corrected root-Y per frame.  `lowest_foot_y` is the lowest foot
    point in the current pose; subtracting it (when the foot is above ground)
    lifts/drops the root to remove floating and penetration (proposal 3.4).
    """
    if not enabled:
        return list(root_ys)
    out = []
    for ry, fy in zip(root_ys, lowest_foot_y):
        out.append(float(ry - fy))
    return out


# --------------------------------------------------------------------------- #
# Pipeline orchestration
# --------------------------------------------------------------------------- #
def retarget(source_motion: dict, source_rig: Skeleton, target_rig: Skeleton,
             joint_map: dict, proportions: dict, params: dict,
             level: str = "L3_full") -> dict:
    """Run the retargeting pipeline at a given level.

    Returns a motion dict with the same schema as the source motion, but on
    the target rig.  The bpy backend can consume this to animate a Blender rig
    for offscreen rendering (3.6).
    """
    if level not in LEVELS:
        raise ValueError(f"unknown level: {level}")

    pairs = load_joint_map(joint_map)
    src_angles = source_motion["angles"]
    root_ys = list(source_motion["root_y"])
    stance_L = list(source_motion["stance_L"])
    stance_R = list(source_motion["stance_R"])

    # L0: naive - copy rotations onto target directly, keep root height
    pose: list[dict[str, np.ndarray]] = []
    for fr in src_angles:
        pose.append({name: np.asarray(r, float).copy() for name, r in fr.items()
                     if name in target_rig.joints})

    if level == "L0_naive":
        return {**source_motion, "angles": pose, "root_y": root_ys, "rig": target_rig.name}

    # L1: explicit mapping
    pose = [apply_mapping(fr, pairs) for fr in src_angles]

    if level == "L1_mapping":
        return {**source_motion, "angles": pose, "root_y": root_ys, "rig": target_rig.name}

    # L2: bone-length normalization.  ``target_rig`` is already the proportioned
    # target -- make_stylized_rig() and the real Character(...) constructor both
    # apply bone_scale when the rig is built -- so the working rig is the target
    # itself.  Calling normalize_bones() here again would square the proportions
    # (chibi legs x0.5 -> x0.25) and would solve the IK on a different skeleton
    # from the one the metrics are evaluated on.
    work = target_rig

    if level == "L2_normalize":
        return {**source_motion, "angles": pose, "root_y": root_ys, "rig": work.name}

    # L3: foot lock + grounding
    lock_strength = params.get("foot_lock", {}).get("strength", 1.0)
    pose = lock_feet_in_stance(work, pose, root_ys, stance_L, stance_R, lock_strength)

    # ground: compute lowest foot point per frame from the solved pose
    lowest: list[float] = []
    for f, fr in enumerate(pose):
        work.set_pose(fr, np.array([0.0, root_ys[f], 0.0]))
        p = work.forward_kinematics()
        fy = min(p[n][1] for n in ANKLE_NAMES if n in p)
        lowest.append(float(fy))
    new_root = grounding_correction(root_ys, lowest,
                                    params.get("grounding", {}).get("enabled", True))
    return {**source_motion, "angles": pose, "root_y": new_root, "rig": work.name}
