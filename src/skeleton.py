"""
Unified skeleton representation and math shared by both backends.

Design
------
The framework separates *motion semantics* (joint rotations) from *character
proportion* (bone lengths), as required by proposal section 3.2.  A skeleton
is a tree of joints; each joint stores the rest offset from its parent (the
bone vector) and a local rotation.  Forward kinematics (FK) turns rotations
into world-space joint positions; analytic two-bone IK solves limb end
effectors back into rotations (proposal 3.3).

This module is pure numpy so it runs with or without Blender.  The bpy backend
(src/io/bpy_loader.py) converts Blender armatures into this representation and
writes retargeted poses back for offscreen rendering.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# --------------------------------------------------------------------------- #
# Rotation helpers (rotation vector / axis-angle <-> matrix)
# --------------------------------------------------------------------------- #

def rotvec_to_matrix(r: np.ndarray) -> np.ndarray:
    """Convert a rotation vector (axis * angle) to a 3x3 rotation matrix."""
    r = np.asarray(r, dtype=float)
    theta = float(np.linalg.norm(r))
    if theta < 1e-12:
        return np.eye(3)
    axis = r / theta
    x, y, z = axis
    c, s = math.cos(theta), math.sin(theta)
    C = 1.0 - c
    return np.array([
        [c + x*x*C,     x*y*C - z*s, x*z*C + y*s],
        [y*x*C + z*s,   c + y*y*C,   y*z*C - x*s],
        [z*x*C - y*s,   z*y*C + x*s, c + z*z*C],
    ])


def matrix_to_rotvec(R: np.ndarray) -> np.ndarray:
    """Convert a rotation matrix to a rotation vector (numerically stable)."""
    tr = float(np.trace(R))
    c = max(-1.0, min(1.0, (tr - 1.0) / 2.0))
    theta = math.acos(c)
    if theta < 1e-8:
        return 0.5 * np.array([R[2,1] - R[1,2], R[0,2] - R[2,0], R[1,0] - R[0,1]])
    s = math.sin(theta)
    if abs(s) < 1e-8:
        # near pi: use diagonal to recover axis
        axis = np.sqrt(np.maximum(0.0, (np.diag(R) + 1.0) / 2.0))
        return axis * theta
    axis = np.array([R[2,1] - R[1,2], R[0,2] - R[2,0], R[1,0] - R[0,1]]) / (2.0 * s)
    return axis * theta


# --------------------------------------------------------------------------- #
# Joint / skeleton
# --------------------------------------------------------------------------- #

@dataclass
class Joint:
    name: str
    parent: Optional[str]
    offset: np.ndarray          # rest bone vector from parent to this joint, in parent-local rest frame
    rotation: np.ndarray = field(default_factory=lambda: np.zeros(3))  # rotation vector (animated)

    def copy(self) -> "Joint":
        return Joint(self.name, self.parent, self.offset.copy(), self.rotation.copy())


@dataclass
class Skeleton:
    """A joint tree with a name-indexed joint table."""
    name: str
    joints: Dict[str, Joint] = field(default_factory=dict)
    root: str = "Hips"

    def add(self, name: str, parent: Optional[str], offset: Sequence[float]) -> None:
        self.joints[name] = Joint(name, parent, np.asarray(offset, dtype=float))

    def order(self) -> List[str]:
        """Parent-before-child ordering for FK."""
        out: List[str] = []
        def visit(n: str) -> None:
            if n in out:
                return
            j = self.joints.get(n)
            if j is None:
                return
            if j.parent is not None:
                visit(j.parent)
            out.append(n)
        for n in self.joints:
            visit(n)
        return out

    def children_of(self, name: str) -> List[str]:
        return [n for n, j in self.joints.items() if j.parent == name]

    def descendants_of(self, name: str) -> List[str]:
        out: List[str] = []
        def walk(n: str) -> None:
            for c in self.children_of(n):
                out.append(c)
                walk(c)
        walk(name)
        return out

    def chain(self, joint: str, up: int = 1) -> List[str]:
        """Return the joint and its first `up` ancestors."""
        out = [joint]
        cur = joint
        for _ in range(up):
            j = self.joints.get(cur)
            if j is None or j.parent is None:
                break
            out.append(j.parent)
            cur = j.parent
        return out

    def copy(self) -> "Skeleton":
        return Skeleton(self.name, {n: j.copy() for n, j in self.joints.items()}, self.root)

    def set_pose(self, rot: Dict[str, np.ndarray], root_pos: Optional[np.ndarray] = None) -> None:
        """Assign joint rotations; optionally move root by absolute position."""
        for n, r in rot.items():
            if n in self.joints:
                self.joints[n].rotation = np.asarray(r, dtype=float)
        if root_pos is not None and self.root in self.joints:
            self.joints[self.root].offset = np.asarray(root_pos, dtype=float)

    def get_pose(self) -> Tuple[Dict[str, np.ndarray], np.ndarray]:
        rot = {n: j.rotation.copy() for n, j in self.joints.items()}
        root_off = self.joints[self.root].offset.copy()
        return rot, root_off

    # ----------------------------------------------------------------------- #
    # Forward kinematics
    # ----------------------------------------------------------------------- #
    def forward_kinematics(self, root_pos: Optional[np.ndarray] = None) -> Dict[str, np.ndarray]:
        """Compute world-space position of every joint.

        The root joint's offset is treated as an absolute world position; all
        other offsets are bone vectors expressed in the parent's local frame.
        """
        pos: Dict[str, np.ndarray] = {}
        ori: Dict[str, np.ndarray] = {}
        rp = self.joints[self.root].offset.copy() if root_pos is None else np.asarray(root_pos, dtype=float)
        pos[self.root] = rp
        ori[self.root] = rotvec_to_matrix(self.joints[self.root].rotation)
        for n in self.order():
            if n == self.root:
                continue
            j = self.joints[n]
            if j.parent is None or j.parent not in pos:
                pos[n] = rp + j.offset
                ori[n] = rotvec_to_matrix(j.rotation)
                continue
            # bone vector rotated by parent orientation, then by this joint's local rotation
            world_off = ori[j.parent] @ j.offset
            pos[n] = pos[j.parent] + world_off
            ori[n] = ori[j.parent] @ rotvec_to_matrix(j.rotation)
        return pos

    # ----------------------------------------------------------------------- #
    # Proportion scaling (proposal 3.2)
    # ----------------------------------------------------------------------- #
    def scaled(self, bone_scale: Dict[str, float]) -> "Skeleton":
        """Return a copy whose bone lengths are scaled per joint.

        Only the *rest lengths* change; rotations are untouched.  This is the
        essence of bone-length normalization: motion semantics are preserved
        while the skeleton takes on the target character's proportions.  The
        root offset is left alone (grounding is a later, separate stage).
        """
        out = self.copy()
        for n, j in out.joints.items():
            s = float(bone_scale.get(n, 1.0))
            if n != self.root:
                j.offset = j.offset * s
        return out

    def end_effector_positions(self, pos: Dict[str, np.ndarray], names: Sequence[str]) -> Dict[str, np.ndarray]:
        return {n: pos[n].copy() for n in names if n in pos}


# --------------------------------------------------------------------------- #
# Analytic two-bone IK (proposal 3.3)
# --------------------------------------------------------------------------- #

def two_bone_ik(origin: np.ndarray, target: np.ndarray, l1: float, l2: float,
                bend_hint: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Solve a 2-bone chain so the end effector reaches `target`.

    Returns (upper_rotation_vector, lower_rotation_vector) that rotate the
    rest bone vectors onto the solved configuration.  This is a standard
    analytic solver; the proposal explicitly does not claim a new IK solver.

    Parameters
    ----------
    origin : joint position of the upper bone's start (hip / shoulder)
    target : desired end-effector position (ankle / wrist)
    l1, l2 : lengths of the two bones
    bend_hint : vector indicating the preferred bend direction (e.g. knee
                forward).  If None, bends toward -Y (down).
    """
    origin = np.asarray(origin, dtype=float)
    target = np.asarray(target, dtype=float)
    D = target - origin
    d = float(np.linalg.norm(D))
    dmin = abs(l1 - l2) + 1e-6
    dmax = l1 + l2 - 1e-6
    d = min(max(d, dmin), dmax)  # clamp to reachable range
    direction = D / (np.linalg.norm(D) + 1e-12)
    reach = origin + direction * d      # the point the clamped chain can actually reach

    # law of cosines for the interior knee angle
    cos_knee = (d*d - l1*l1 - l2*l2) / (2.0*l1*l2)
    cos_knee = min(max(cos_knee, -1.0), 1.0)
    knee_angle = math.pi - math.acos(cos_knee)  # bend amount at the joint

    # angle of the upper bone relative to the target direction
    cos_upper = (l1*l1 + d*d - l2*l2) / (2.0*l1*d)
    cos_upper = min(max(cos_upper, -1.0), 1.0)
    upper_off = math.acos(cos_upper)

    # choose a bend plane: use bend_hint projected perpendicular to direction
    if bend_hint is None:
        bend_hint = np.array([0.0, -1.0, 0.0])
    bend = np.asarray(bend_hint, dtype=float)
    bend = bend - np.dot(bend, direction) * direction
    if np.linalg.norm(bend) < 1e-8:
        bend = np.cross(direction, np.array([1.0, 0.0, 0.0]))
    bend = bend / (np.linalg.norm(bend) + 1e-12)

    upper_dir = direction * math.cos(upper_off) + bend * math.sin(upper_off)
    # The lower bone runs from the knee to the (clamped) target, so its direction is
    # (reach - knee).  The earlier expression (the component of `direction`
    # perpendicular to upper_dir) does not close the triangle: the chain then missed
    # its target by up to ~0.5 * l2.
    knee = origin + l1 * upper_dir
    lower_dir = reach - knee
    lower_dir = lower_dir / (np.linalg.norm(lower_dir) + 1e-12)

    # rest bone directions are assumed +Y-ish downward for legs; build rotation
    # vectors that map the canonical down axis onto the solved directions.
    rest = np.array([0.0, -1.0, 0.0])
    upper_rot = _rotation_between(rest, upper_dir)
    lower_rot = _rotation_between(rest, lower_dir)
    return upper_rot, lower_rot


def _rotation_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Rotation vector that rotates unit vector a onto unit vector b."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    a = a / (np.linalg.norm(a) + 1e-12)
    b = b / (np.linalg.norm(b) + 1e-12)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if c > 0.999999:
        return np.zeros(3)
    if c < -0.999999:
        axis = np.cross(a, np.array([1.0, 0.0, 0.0]))
        if np.linalg.norm(axis) < 1e-8:
            axis = np.cross(a, np.array([0.0, 0.0, 1.0]))
        axis = axis / np.linalg.norm(axis)
        return axis * math.pi
    s = np.linalg.norm(v)
    theta = math.atan2(s, c)
    return (v / s) * theta
