"""
m1-m4 on the real rig (proposal section 4).

Same four metrics as `src/metrics/evaluate.py`, but the inputs are sampled from
actual pose matrices and the deformed skin instead of a synthetic skeleton:

m1 penetration      limb chains vs the torso capsule (chain of spine segments),
                    plus a real-mesh ground penetration term (mesh below z=0)
m2 foot sliding     summed horizontal ankle displacement over consecutive stance pairs,
                    divided by character height, from the pose tracks
m3 grounding        |lowest foot vertex - ground|, from the deformed mesh
m4 motion fidelity  deviation from the naive retarget (rotation angle + end-effector
                    displacement), so a method cannot win by discarding the clip

The naive baseline of a cell is its own reference, which is the only fair
definition when source and target share a skeleton: the question is what the
correction cost, not whether the clip is recognisable in the abstract.
"""
from __future__ import annotations

import math

import numpy as np
from mathutils import Quaternion

TORSO_CHAIN = ("Hips", "Spine", "Spine1", "Spine2", "Neck")
LIMB = ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "LeftHand", "RightHand")
# Arms only, sampled along their length instead of just at the end effector.  On
# these assets the hands never reach the capsule, but a forearm swung across the
# chest does, and an endpoint-only test reports a flat zero for every method.
# Legs are excluded on purpose: the thigh head *is* the hip socket, which sits
# inside the pelvis by construction, so including it measures anatomy rather than
# a retargeting error (it pinned m1 at a constant 0.063 on every rig).
LIMB_CHAINS = (
    ("LeftArm", "LeftForeArm", "LeftHand"),
    ("RightArm", "RightForeArm", "RightHand"),
)
SAMPLES_PER_SEGMENT = 6
SAMPLE_T0 = 0.15          # skip the shoulder socket, which is inside the torso


def _point_segment(p, a, b) -> float:
    ab = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    ap = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
    denom = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2
    if denom < 1e-12:
        return math.dist(p, a)
    t = max(0.0, min(1.0, (ap[0] * ab[0] + ap[1] * ab[1] + ap[2] * ab[2]) / denom))
    q = (a[0] + t * ab[0], a[1] + t * ab[1], a[2] + t * ab[2])
    return math.dist(p, q)


def penetration(tracked: list[dict], radius: float) -> float:
    """Mean overlap depth of the limb chains into the torso capsule (3D, not bbox)."""
    vals = []
    for fr in tracked:
        torso = fr.get("torso", {})
        limb = fr.get("limb", {})
        segs = [(torso[TORSO_CHAIN[i]], torso[TORSO_CHAIN[i + 1]])
                for i in range(len(TORSO_CHAIN) - 1)
                if TORSO_CHAIN[i] in torso and TORSO_CHAIN[i + 1] in torso]
        if not segs:
            continue
        worst = 0.0
        for chain in LIMB_CHAINS:
            for j in range(len(chain) - 1):
                a, b = limb.get(chain[j]), limb.get(chain[j + 1])
                if a is None or b is None:
                    continue
                for k in range(SAMPLES_PER_SEGMENT + 1):
                    t = SAMPLE_T0 + (1.0 - SAMPLE_T0) * k / SAMPLES_PER_SEGMENT
                    p = (a[0] + t * (b[0] - a[0]),
                         a[1] + t * (b[1] - a[1]),
                         a[2] + t * (b[2] - a[2]))
                    d = min((_point_segment(p, s0, s1) for s0, s1 in segs), default=1e9)
                    worst = max(worst, radius - d)
        vals.append(max(0.0, worst))
    return float(np.mean(vals)) if vals else 0.0


def ground_penetration(tracked: list[dict]) -> float:
    """Mean depth of the deformed mesh below the floor plane, in metres."""
    vals = [max(0.0, -fr["min_z"]) for fr in tracked]
    return float(np.mean(vals)) if vals else 0.0


def foot_sliding(tracked: list[dict], stance_L: list[bool], stance_R: list[bool],
                 height: float) -> float:
    """Summed horizontal ankle drift while in stance, normalised by character height.

    Drift is only counted across *consecutive* stance frames of the same foot.  If
    the mask never yields such a pair (the 17-frame ``run`` crop on the chibi
    target: 0 left / 4 right stance frames, no consecutive pair) the sum is over
    an empty set, so the metric is undefined and NaN is returned rather than a
    fake 0.
    """
    total = 0.0
    pairs = 0
    for side, stance in (("Left", stance_L), ("Right", stance_R)):
        for i in range(1, len(tracked)):
            if not (stance[i] and stance[i - 1]):
                continue
            pairs += 1
            a = tracked[i - 1]["ank"][side]
            b = tracked[i]["ank"][side]
            total += math.hypot(b[0] - a[0], b[1] - a[1])
    if pairs == 0 or not height:
        return float("nan")
    return float(total / height)


def grounding_error(tracked: list[dict], height: float) -> float:
    errs = [abs(fr["foot_min_z"]) for fr in tracked]
    return float(np.mean(errs) / height) if errs and height else 0.0


def fidelity(base: list[dict], tracked: list[dict], height: float) -> dict[str, float]:
    """Pose distortion, measured relative to the root.

    End-effector positions are taken **relative to the hips of the same frame**.  The
    absolute version is useless here: a chibi target has to drop its root by 0.5 m to
    reach the floor, and that one legitimate translation swamped every genuine limb
    correction (m4 trajectory reported 0.42-0.67 on cells whose poses differ by
    millimetres).  What matters is whether the clip's shape survived, not where the
    character stands.
    """
    rot, traj = [], []
    n = min(len(base), len(tracked))
    for i in range(n):
        a, b = base[i]["rots"], tracked[i]["rots"]
        for name in a:
            if name in b:
                rot.append(a[name].rotation_difference(b[name]).angle)
        ra = base[i].get("torso", {}).get("Hips")
        rb = tracked[i].get("torso", {}).get("Hips")
        for name in base[i]["ee"]:
            pa, pb = base[i]["ee"][name], tracked[i]["ee"].get(name)
            if pb is None:
                continue
            if ra is not None and rb is not None:
                pa = (pa[0] - ra[0], pa[1] - ra[1], pa[2] - ra[2])
                pb = (pb[0] - rb[0], pb[1] - rb[1], pb[2] - rb[2])
            traj.append(math.dist(pa, pb))
    r = float(np.mean(rot)) if rot else 0.0
    t = float(np.mean(traj) / height) if traj and height else 0.0
    return {"m4_rotation_error": r, "m4_trajectory_error": t, "m4_fidelity": r + t}


def evaluate(base: list[dict], tracked: list[dict], stance_L: list[bool],
             stance_R: list[bool], height: float, capsule_radius: float = 0.12) -> dict:
    f = fidelity(base, tracked, height)
    return {
        "m1_penetration": penetration(tracked, capsule_radius),
        "m1_ground_penetration_m": ground_penetration(tracked),
        "m2_foot_sliding": foot_sliding(tracked, stance_L, stance_R, height),
        "m3_grounding": grounding_error(tracked, height),
        "m3_grounding_m": float(np.mean([abs(fr["foot_min_z"]) for fr in tracked])),
        **f,
    }
