"""
Procedurally generated stylized rigs and test motions.

This is the fallback explicitly allowed by the proposal (section 6 week-one
go/no-go): "if not, the scope falls back to procedurally generated stylized
rigs with varied head-body ratios, which still demonstrate the problem and
keep the deliverable complete."  It is used for smoke tests and when real
Mixamo / VRoid assets are unavailable; the bpy loader (bpy_loader.py) is the
primary path for real assets.
"""
from __future__ import annotations

import math
import numpy as np

from ..skeleton import Skeleton

# Standard (Mixamo-like) rest skeleton in the sagittal plane, units = body height.
# Joint hierarchy matches config/joint_map.json.
REST_TREE = [
    # (name, parent, offset[x,y,z])
    ("Hips",          None,               (0.00, 0.53, 0.0)),
    ("Spine",         "Hips",             (0.00, 0.12, 0.0)),
    ("Spine1",        "Spine",            (0.00, 0.12, 0.0)),
    ("Spine2",        "Spine1",           (0.00, 0.12, 0.0)),
    ("Neck",          "Spine2",           (0.00, 0.08, 0.0)),
    ("Head",          "Neck",             (0.00, 0.12, 0.0)),
    ("LeftShoulder",  "Spine2",           (0.05, 0.04, 0.0)),
    ("LeftArm",       "LeftShoulder",     (0.13, 0.00, 0.0)),
    ("LeftForeArm",   "LeftArm",          (0.12, 0.00, 0.0)),
    ("LeftHand",      "LeftForeArm",      (0.08, 0.00, 0.0)),
    ("RightShoulder", "Spine2",           (-0.05, 0.04, 0.0)),
    ("RightArm",      "RightShoulder",    (-0.13, 0.00, 0.0)),
    ("RightForeArm",  "RightArm",         (-0.12, 0.00, 0.0)),
    ("RightHand",     "RightForeArm",     (-0.08, 0.00, 0.0)),
    ("LeftUpLeg",     "Hips",             (0.05, -0.03, 0.0)),
    ("LeftLeg",       "LeftUpLeg",        (0.00, -0.25, 0.0)),
    ("LeftFoot",      "LeftLeg",          (0.00, -0.22, 0.0)),
    ("LeftToeBase",   "LeftFoot",         (0.06, -0.04, 0.0)),
    ("RightUpLeg",    "Hips",             (-0.05, -0.03, 0.0)),
    ("RightLeg",      "RightUpLeg",       (0.00, -0.25, 0.0)),
    ("RightFoot",     "RightLeg",         (0.00, -0.22, 0.0)),
    ("RightToeBase",  "RightFoot",        (-0.06, -0.04, 0.0)),
]

FOOT_NAMES = ["LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"]
ANKLE_NAMES = ["LeftFoot", "RightFoot"]


def make_standard_rig(name: str = "standard") -> Skeleton:
    """Build the realistic (8-head) base skeleton."""
    sk = Skeleton(name=name, root="Hips")
    for n, p, off in REST_TREE:
        sk.add(n, p, off)
    return sk


def make_stylized_rig(proportions: dict, name: str = "stylized") -> Skeleton:
    """Create a stylized rig by scaling bone lengths of the standard rig.

    `proportions` is one entry of config/proportions.json (with a `bone_scale`
    dict).  This mirrors the VRoid head-body-parameter workflow: rotations and
    topology stay fixed while bone lengths change.
    """
    base = make_standard_rig(name)
    scale = proportions.get("bone_scale", {})
    return base.scaled(scale)


# --------------------------------------------------------------------------- #
# Procedural motions (5 classes in proposal E1)
# --------------------------------------------------------------------------- #

MOTION_CLASSES = ["walk", "run", "jump", "turn", "wave"]


def make_motion(name: str, n_frames: int = 180, fps: int = 30) -> dict:
    """Generate a synthetic motion as per-frame joint rotation vectors and root height.

    Returns a dict:
      {
        "angles": [ {joint_name: rotvec}, ... ] per frame,
        "root_y": [float, ...] per frame,
        "stance_L": [bool, ...], "stance_R": [bool, ...],
        "fps": fps, "name": name
      }
    The stance masks mark support phases; the SAME signal is used by foot
    locking and by the sliding metric (proposal 3.5).
    """
    if name not in MOTION_CLASSES:
        raise ValueError(f"unknown motion class: {name}")
    t = np.linspace(0, 2 * math.pi, n_frames, endpoint=False)
    angles: list[dict[str, np.ndarray]] = []
    stance_L: list[bool] = []
    stance_R: list[bool] = []
    root_y: list[float] = []

    for i, phase in enumerate(t):
        r: dict[str, np.ndarray] = {}
        # Rotation convention: bone rest directions point down (legs) or sideways
        # (arms). Forward (+X) swing in the sagittal plane is a rotation about Z,
        # so leg/arm swings use the Z component (index 2), NOT X.
        if name == "walk":
            swing = 0.55 * math.sin(phase)
            r["LeftUpLeg"] = np.array([0.0, 0.0, swing])
            r["RightUpLeg"] = np.array([0.0, 0.0, -swing])
            r["LeftLeg"] = np.array([0.0, 0.0, max(0.0, -swing) * 0.9])
            r["RightLeg"] = np.array([0.0, 0.0, max(0.0, swing) * 0.9])
            r["LeftArm"] = np.array([0.0, 0.0, -0.5 * swing])
            r["RightArm"] = np.array([0.0, 0.0, 0.5 * swing])
            base_h = 0.55
            root_y.append(base_h + 0.01 * math.sin(2 * phase))
            stance_L.append(swing < 0)
            stance_R.append(swing >= 0)
        elif name == "run":
            swing = 0.8 * math.sin(phase)
            r["LeftUpLeg"] = np.array([0.0, 0.0, swing])
            r["RightUpLeg"] = np.array([0.0, 0.0, -swing])
            r["LeftLeg"] = np.array([0.0, 0.0, max(0.0, -swing) * 1.1])
            r["RightLeg"] = np.array([0.0, 0.0, max(0.0, swing) * 1.1])
            r["Spine"] = np.array([0.0, 0.0, 0.12])
            root_y.append(0.57 + 0.03 * math.sin(2 * phase))
            stance_L.append(swing < -0.25)
            stance_R.append(swing > 0.25)
        elif name == "jump":
            hop = abs(math.sin(phase))
            r["LeftUpLeg"] = np.array([0.0, 0.0, 0.35 * hop])
            r["RightUpLeg"] = np.array([0.0, 0.0, 0.35 * hop])
            r["LeftLeg"] = np.array([0.0, 0.0, -0.6 * hop])
            r["RightLeg"] = np.array([0.0, 0.0, -0.6 * hop])
            root_y.append(0.53 + 0.18 * hop)
            stance_L.append(hop < 0.15)
            stance_R.append(hop < 0.15)
        elif name == "turn":
            yaw = 0.5 * math.sin(phase)
            r["Spine2"] = np.array([0.0, yaw, 0.0])
            r["Hips"] = np.array([0.0, yaw, 0.0])
            root_y.append(0.53)
            stance_L.append(True)
            stance_R.append(True)
        else:  # wave
            w = 0.9 * math.sin(phase)
            r["RightShoulder"] = np.array([0.0, 0.0, 0.2])
            r["RightArm"] = np.array([-0.4, 0.0, 0.0])
            r["RightForeArm"] = np.array([-0.8 + 0.4 * w, 0.0, 0.0])
            root_y.append(0.53)
            stance_L.append(True)
            stance_R.append(True)

        angles.append(r)

    return {
        "name": name,
        "angles": angles,
        "root_y": root_y,
        "stance_L": stance_L,
        "stance_R": stance_R,
        "fps": fps,
    }


def detect_stance_from_motion(motion: dict, vel_thresh: float, height_thresh: float) -> tuple[list[bool], list[bool]]:
    """Recompute stance masks from foot velocity + height (proposal 3.5).

    When using real Mixamo BVH there is no authored stance mask, so support
    phases must be detected from the signal itself.  The same detection feeds
    both IK locking and the sliding metric.
    """
    sk = make_standard_rig()
    fps = motion.get("fps", 30)
    n = len(motion["angles"])
    foot_pos: dict[str, np.ndarray] = {}
    for f, r in enumerate(motion["angles"]):
        sk.set_pose(r, np.array([0.0, motion["root_y"][f], 0.0]))
        pos = sk.forward_kinematics()
        for side in ("Left", "Right"):
            foot_pos.setdefault(side, []).append(pos[f"{side}Foot"].copy())

    def mask_for(side: str) -> list[bool]:
        ps = foot_pos[side]
        out: list[bool] = []
        for f in range(n):
            if f == 0:
                speed = 0.0
            else:
                speed = float(np.linalg.norm(ps[f] - ps[f-1]) * fps)
            height = float(ps[f][1])
            out.append(speed < vel_thresh and height < height_thresh)
        return out

    return mask_for("Left"), mask_for("Right")
