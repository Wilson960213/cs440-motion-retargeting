"""
Retargeting pipeline on a real rigged mesh (proposal 3.1-3.5 + m1-m4).

Levels - the proposal's four stages expanded into five, because a real Mixamo clip
is recorded *in place*: its support foot slides backwards under the body, so pinning
it is only meaningful after the travel that the clip implies has been recovered.

  L0_naive        rotations copied through, root untouched            (proposal L0)
  L1_normalized   target proportions + root height scaled by the leg  (proposal 3.2)
                  factor (pure anthropometry, no peeking at the clip)
  L2_rootmotion   L1 + travel recovered from the stance-foot drift
                  (precondition for a meaningful foot lock)
  L3_footlock     L2 + iterative two-bone IK pinning the stance foot   (proposal 3.3)
  L4_full         L3 + per-frame root grounding from the skin         (proposal 3.4)

Two passes per cell: pass 1 records the naive baseline in world space, derives the
stance mask (3.5) and the recovered travel; pass 2 applies the correction and
measures the result against pass 1.

Units: bone data is read in **world metres** (``Character.head_world``) because the
imported armature carries a 0.01 scale.  IK targets are also world; only the
rotations are written back, and rotation is scale-invariant.
"""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from ..io.real_asset import Character, LIMB_EE, short
from ..metrics import real_evaluate

LEVELS = ["L0_naive", "L1_normalized", "L2_rootmotion", "L3_footlock", "L4_full"]
TORSO_CHAIN = ("Hips", "Spine", "Spine1", "Spine2", "Neck")
LIMB_CHAIN = ("LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand",
              "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot")


# --------------------------------------------------------------------------- #
# 3.5 Stance detection
# --------------------------------------------------------------------------- #
def detect_stance(track_L: list[tuple], track_R: list[tuple], height: float,
                  velocity_threshold: float = 0.004,
                  height_threshold: float = 0.035) -> tuple[list[bool], list[bool]]:
    """A foot supports when it is the lower one and barely moves vertically.

    Horizontal speed is deliberately *not* used: Mixamo locomotion is in place, so
    the support foot slides backwards by construction even in a perfect clip.  The
    height test is taken relative to the lower foot instead of the ground plane, so
    the mask means the same thing for a floating character.
    """
    h_lim = height_threshold * height
    v_lim = velocity_threshold * height
    out = []
    for i in range(len(track_L)):
        low = min(track_L[i][2], track_R[i][2])
        flags = []
        for track in (track_L, track_R):
            p = track[i]
            v = 0.0 if i == 0 else abs(p[2] - track[i - 1][2])
            flags.append(bool((p[2] - low) < h_lim and v < v_lim))
        out.append(flags)
    return [f[0] for f in out], [f[1] for f in out]


def derive_root_motion(track_L, track_R, stance_L, stance_R) -> list[tuple[float, float]]:
    """Recover travel from the support-foot drift.

    A single constant velocity (median over all stance frames) is used on purpose.
    Feeding the per-frame drift back in would make the foot lock trivially exact
    and the sliding metric self-fulfilling; a constant speed leaves the real
    residual - the variation of the belt speed through the stance phase - for the
    IK stage to remove, which is what the ablation is supposed to show.
    """
    n = len(track_L)
    vel = []
    for i in range(1, n):
        for track, stance in ((track_L, stance_L), (track_R, stance_R)):
            if stance[i] and stance[i - 1]:
                vel.append((track[i][0] - track[i - 1][0], track[i][1] - track[i - 1][1]))
    if not vel:
        return [(0.0, 0.0)] * n
    vx = -float(np.median([v[0] for v in vel]))
    vy = -float(np.median([v[1] for v in vel]))
    return [(vx * i, vy * i) for i in range(n)]


# --------------------------------------------------------------------------- #
# 3.3 Foot locking - two-bone CCD on the pose, verified against the build
# --------------------------------------------------------------------------- #
def _blend(q: Quaternion, s: float) -> Quaternion:
    if s >= 0.999:
        return q
    if s <= 0.001:
        return Quaternion((1, 0, 0, 0))
    return Quaternion((1, 0, 0, 0)).slerp(q, s)


def _rotate_bone(pb, q: Quaternion) -> None:
    """Apply an armature-space rotation ``q`` about the bone's head.

    Only the rotation channel is written, and that is deliberate.  Two approaches
    were measured and rejected on this rig:

    * ``loc, rot, sca = pb.matrix.decompose()`` then ``pb.matrix = LocRotScale(...)``
      looks lossless but is not.  A limb bone here carries non-uniform scale (0.5
      along its own Y for the chibi legs); after one rotation the matrix is sheared,
      ``decompose`` returns a scale that does not reproduce it, and writing that back
      silently re-scaled the shin (measured 1.09 / 1.44 instead of 0.5 / 0.7) so the
      leg changed length in the middle of the solve.
    * Pre-multiplying by a pure rotation matrix is honest about position but still
      goes through the ``pb.matrix`` setter, which has to express the result as
      loc/rot/scale again and absorbs the same shear: the ankle stopped 42 mm short
      of a target that was only 50 mm away.

    Converting the rotation into the bone's own basis keeps scale and length exact.
    Any residual model error is then removed by the CCD iterations, which measure
    the ankle after every step instead of trusting the algebra.
    """
    if pb.rotation_mode != "QUATERNION":
        pb.rotation_mode = "QUATERNION"
    cur = pb.rotation_quaternion.copy()
    frame = pb.matrix.to_quaternion() @ cur.inverted()   # parent pose x rest orientation
    pb.rotation_quaternion = (frame.inverted() @ q @ frame @ cur).normalized()


def _ccd(ch: Character, side: str, target_xy: Vector, iters: int = 20,
         tol: float = 0.0004, max_step: float = 0.45) -> tuple[bool, float]:
    """Cyclic coordinate descent on the ankle's *horizontal* position.

    The objective is horizontal distance only, and the aim point is rebuilt with the
    ankle's current height on every step.  That is not a shortcut, it is the correct
    objective: a foot lock exists to stop the support foot from skating, not to keep
    the ankle at a fixed altitude.  Holding the height as well turns two rotational
    degrees of freedom into two-plus-one constraints, and on the chibi rig - whose
    anisotropically scaled thigh makes the ankle sweep an ellipsoid - the pose then
    has no solution at all and the solver stalls 19 % short of every target.  Letting
    the height float turns it into a planar (sagittal) two-link problem, which is
    exactly solvable by flexing the knee, and that is also the natural correction.

    Starting from the animated pose keeps the knee on the side the clip put it on.
    Each step is capped at ``max_step`` radians to keep the walk monotone.
    """
    # Soldier is rotated relative to world up. Project onto the floor
    # in armature coordinates (both evaluated rigs have uniform scale).
    up = (ch.arm.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1))).normalized()
    aligned = abs(up.z) > 1.0 - 1e-7 and abs(up.x) + abs(up.y) < 1e-7

    def hdist(a):
        if aligned:
            return math.hypot(a.x - target_xy.x, a.y - target_xy.y)
        delta = a - target_xy
        return (delta - up * delta.dot(up)).length

    err = hdist(ch.head(f"{side}Foot"))
    for _ in range(iters):
        if err < tol:
            break
        for seg in ("Leg", "UpLeg"):
            head = ch.head(f"{side}{seg}")
            ankle = ch.head(f"{side}Foot")
            aim = (Vector((target_xy.x, target_xy.y, ankle.z)) if aligned else
                   target_xy + up * (ankle - target_xy).dot(up))
            v1 = ankle - head
            v2 = aim - head
            if v1.length < 1e-6 or v2.length < 1e-6:
                continue
            ang = v1.angle(v2, 0.0)
            if ang < 1e-6:
                continue
            q = v1.rotation_difference(v2)
            if ang > max_step:
                q = Quaternion((1, 0, 0, 0)).slerp(q, max_step / ang)
            _rotate_bone(ch.bone(f"{side}{seg}"), q)
            bpy.context.view_layer.update()
        err = hdist(ch.head(f"{side}Foot"))
    return err < 0.002, err


def apply_foot_lock(ch: Character, targets: dict[str, tuple], strength: float = 1.0,
                    keep_foot_rotation: bool = True) -> dict:
    """Pin each targeted ankle toward its world anchor.

    ``strength`` is the fraction of the drift that is corrected: the aim point is
    the linear interpolation between the ankle where the clip put it and the anchor,
    so 0 leaves the pose untouched, 0.5 halves the drift and 1 pins it.  Expressing
    the constant strength for each E3 run this way keeps the response monotone, which a
    rotation blend inside the solver does not.

    Rotating the shin also drags the foot with it, so the sole would tilt by exactly
    the amount the shin turned and the character would stand on an edge; the foot's
    own orientation is restored afterwards, which is also what stops m3 from
    regressing when the lock is switched on.

    ``targets`` are world-space x/y, so the anchor stays put while the root travels.
    ``reach_max`` reports how far the aim point sat relative to the leg length at the
    most stretched frame: above 1.0 no two-bone solution exists and what is left over
    shows up as sliding instead of disappearing.
    """
    if not targets:
        return {"solved": 0, "reach_max": 0.0, "err_max": 0.0}
    inv = ch.arm.matrix_world.inverted()
    plan, pre_foot, reach_max = [], {}, 0.0
    for side, xy_world in targets.items():
        ankle_w = ch.head_world(f"{side}Foot")
        anchor_w = Vector((xy_world[0], xy_world[1], ankle_w.z))
        aim_w = ankle_w.lerp(anchor_w, max(0.0, min(1.0, strength)))
        hip = ch.head_world(f"{side}UpLeg")
        knee = ch.head_world(f"{side}Leg")
        reach = (knee - hip).length + (ankle_w - knee).length
        h = math.hypot(aim_w.x - hip.x, aim_w.y - hip.y)
        reach_max = max(reach_max, h / reach if reach > 1e-9 else 0.0)
        plan.append((side, inv @ aim_w))
        pre_foot[side] = ch.bone(f"{side}Foot").matrix.to_3x3().to_quaternion()

    solved, err_max = 0, 0.0
    for side, tgt in plan:
        ok, err = _ccd(ch, side, tgt)
        solved += int(ok)
        err_max = max(err_max, err)

    if keep_foot_rotation:
        for side, _ in plan:
            pb = ch.bone(f"{side}Foot")
            cur = pb.matrix.to_3x3().to_quaternion()
            _rotate_bone(pb, _blend(pre_foot[side] @ cur.inverted(), strength))
        bpy.context.view_layer.update()

    return {"solved": solved, "reach_max": reach_max, "err_max": err_max}


# --------------------------------------------------------------------------- #
# One experiment cell
# --------------------------------------------------------------------------- #
def run_cell(glb: str, clip: str, prop_key: str, props: dict, level: str,
             params: dict, tag: str = "", verbose: bool = False,
             trace: list | None = None, observer=None, anchor_offsets=None) -> dict:
    if level not in LEVELS:
        raise ValueError(level)

    ch = Character(glb, clip, props[prop_key].get("bone_scale"), tag=tag or prop_key,
                   legacy_scale=params.get("legacy_scale", False))
    frames = list(range(ch.fs, ch.fe + 1))

    # ---------------- pass 1: naive baseline ----------------
    base = []
    for f in frames:
        ch.set_frame(f)
        st = ch.stats()
        base.append({
            "min_z": st["min_z"], "foot_min_z": st["foot_min_z"], "max_z": st["max_z"],
            "L": tuple(ch.head_world("LeftFoot")), "R": tuple(ch.head_world("RightFoot")),
            "hip_z": float(ch.head_world("Hips").z),
            "rots": {n: Quaternion(q) for n, q in ch.rotations().items()},
            "ee": {n: tuple(ch.head_world(n)) for n in LIMB_EE if short(n) in ch._pb},
            "torso": {n: tuple(ch.head_world(n)) for n in TORSO_CHAIN if short(n) in ch._pb},
        })

    height = max(b["max_z"] for b in base) - min(b["min_z"] for b in base)
    track_L = [b["L"] for b in base]
    track_R = [b["R"] for b in base]
    sc = params.get("stance", {})
    stance_L, stance_R = detect_stance(track_L, track_R, height,
                                       sc.get("velocity_threshold", 0.004),
                                       sc.get("height_threshold", 0.035))
    travel = derive_root_motion(track_L, track_R, stance_L, stance_R)

    # NOTE: Character(...) above has already applied props[prop_key]["bone_scale"]
    # for EVERY level, so the target proportions are not an L0->L1 delta.  L1
    # ("L1_normalized" in the CSVs, historical name) adds only this constant
    # anthropometric root-height shift on top of the already scaled rig; the
    # proportion effect is read across the proportion columns.
    leg_scale = props[prop_key].get("bone_scale", {}).get("LeftUpLeg", 1.0)
    static_dz = (leg_scale - 1.0) * float(np.mean([b["hip_z"] for b in base]))

    if level == "L0_naive":
        deltas, use_travel = [0.0] * len(frames), False
    elif level == "L1_normalized":
        deltas, use_travel = [static_dz] * len(frames), False
    elif level == "L2_rootmotion":
        deltas, use_travel = [static_dz] * len(frames), True
    elif level == "L3_footlock":
        deltas, use_travel = [static_dz] * len(frames), True
    else:
        deltas, use_travel = [-b["foot_min_z"] for b in base], True

    lock = params.get("foot_lock", {}).get("strength", 1.0)
    anchors: dict[str, tuple | None] = {"Left": None, "Right": None}
    reach_max = 0.0
    release = params.get("release_frames", 0)
    if type(release) is not int or release < 0:
        raise ValueError("release_frames must be a nonnegative integer")
    fit = params.get("stance_fit")
    if fit is not None:
        from .stance_fit import fit_offsets
        if release or level not in ("L3_footlock", "L4_full"):
            raise ValueError("Use stance_fit with a hard L3/L4 lock only")
        offsets = anchor_offsets
        anchor_offsets = [{} for _ in frames]
        for side, track, mask in (("Left",track_L,stance_L),("Right",track_R,stance_R)):
            roll = (np.asarray([f[side] for f in offsets]) if offsets is not None
                    else np.zeros((len(frames),2)))
            xy = np.asarray(track)[:, :2] + np.asarray(travel)
            for row, v in zip(anchor_offsets, fit_offsets(xy, mask, roll, **fit), strict=True):
                row[side] = v
    last_lock = {}
    lift = None
    if "source_clearance" in params:
        if level != "L4_full":
            raise ValueError("Source clearance requires L4")
        from .flight import envelope
        lift = envelope(**params["source_clearance"])
        if len(lift) != len(frames):
            raise ValueError("Source and target must share a frame timeline")

    # ---------------- pass 2: corrected ----------------
    tracked = []
    for i, f in enumerate(frames):
        ch.set_frame(f)
        if level != "L0_naive":
            tx, ty = travel[i] if use_travel else (0.0, 0.0)
            # L4 grounds *after* the legs are solved, so the two corrections cannot fight
            dz = 0.0 if level == "L4_full" else deltas[i]
            ch.ctrl.location = (tx, ty, dz)
        # the controller offset lives on the object level: without this the armature
        # matrix_world is still the previous frame's, and every IK target below is
        # computed in a stale world frame (one frame of travel behind).
        bpy.context.view_layer.update()

        trace_row = {"frame": f, "stance_L": stance_L[i], "stance_R": stance_R[i],
                     "anchor": dict(anchors), "reach_max": 0.0}

        if level in ("L3_footlock", "L4_full"):
            targets = {}
            for side, mask in (("Left", stance_L), ("Right", stance_R)):
                if not mask[i]:
                    anchors[side] = None
                    if fit is not None:
                        dx, dy = anchor_offsets[i][side]
                        if dx or dy:
                            p = ch.head_world(f"{side}Foot")
                            targets[side] = (p.x + dx, p.y + dy)
                    if release and side in last_lock:
                        # Carry only the residual, so the foot follows the swing.
                        # Stop at the next onset, including a one-frame gap.
                        end, residual = last_lock[side]
                        age = i - end
                        if age <= release:
                            span = min(release + 1, next(
                                (j - end for j in range(i+1, min(len(mask), end+release+1))
                                 if mask[j]), release + 1))
                            gain = 0.5 + 0.5 * math.cos(math.pi * age / span)
                            p = ch.head_world(f"{side}Foot")
                            targets[side] = (p.x + gain * residual[0], p.y + gain * residual[1])
                    continue
                if anchors[side] is None:
                    p = ch.head_world(f"{side}Foot")
                    anchors[side] = (p.x, p.y)
                # Optional rolling-contact correction in world metres. The default
                # path stays byte-for-byte comparable to the original experiment.
                x, y = anchors[side]
                dx, dy = (0., 0.) if anchor_offsets is None else anchor_offsets[i][side]
                targets[side] = (x + dx, y + dy)
                if release:
                    p = ch.head_world(f"{side}Foot")
                    last_lock[side] = (i, (x + dx - p.x, y + dy - p.y))
            if targets:
                res = apply_foot_lock(ch, targets, lock)
                reach_max = max(reach_max, res["reach_max"])
                trace_row["reach_max"] = res["reach_max"]
            trace_row["anchor"] = dict(anchors)
        else:
            anchors = {"Left": None, "Right": None}

        if level == "L4_full":
            target_z = 0.0 if lift is None else float(lift[i])
            trace_row["clearance_m"] = target_z
            ch.ctrl.location.z = target_z - ch.stats()["foot_min_z"]
            bpy.context.view_layer.update()

        st = ch.stats()
        tracked.append({
            "min_z": st["min_z"], "foot_min_z": st["foot_min_z"],
            "ank": {"Left": tuple(ch.head_world("LeftFoot")),
                    "Right": tuple(ch.head_world("RightFoot"))},
            "rots": {n: Quaternion(q) for n, q in ch.rotations().items()},
            "ee": {n: tuple(ch.head_world(n)) for n in LIMB_EE if short(n) in ch._pb},
            "torso": {n: tuple(ch.head_world(n)) for n in TORSO_CHAIN if short(n) in ch._pb},
            "limb": {n: tuple(ch.head_world(n)) for n in LIMB_CHAIN if short(n) in ch._pb},
        })
        if observer is not None:
            observer(ch, i, trace_row)
        if trace is not None:
            trace_row["ank"] = dict(tracked[-1]["ank"])
            trace_row["foot_min_z"] = st["foot_min_z"]
            trace.append(trace_row)

    # m1 capsule radius is measured from the spine-weighted skin (Character.torso_radius,
    # 0.1705 m on Xbot); it is not a tunable config value.
    radius = ch.torso_radius()
    m = real_evaluate.evaluate(base, tracked, stance_L, stance_R, height, radius)
    if verbose:
        print(f"    height={height:.3f} capsule={radius:.3f} "
              f"stance L/R={sum(stance_L)}/{sum(stance_R)} of {len(frames)} "
              f"travel={travel[-1][0]:.2f},{travel[-1][1]:.2f} static_dz={static_dz:.3f} "
              f"naive_foot_z mean={np.mean([b['foot_min_z'] for b in base]):.3f}")
    return {
        "motion": clip, "proportion": prop_key, "level": level,
        "frames": len(frames), "height_m": round(height, 4),
        "stance_frames_L": int(sum(stance_L)), "stance_frames_R": int(sum(stance_R)),
        "capsule_radius_m": round(radius, 4),
        "travel_m": round(math.hypot(travel[-1][0], travel[-1][1]), 4),
        "ik_reach_max": round(reach_max, 4),
        **m,
    }
