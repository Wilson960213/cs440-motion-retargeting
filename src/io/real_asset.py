"""
Real-asset layer for the retargeting experiments (proposal 3.1-3.6 on rigged GLB).

The synthetic path in ``src/io/synthetic.py`` works on a 2D rotation-vector
Skeleton.  This module gives the same experiments a *real* rig: an imported glTF
character with a skinned mesh, a baked clip, and measurable deformed geometry.

Design notes that matter (all of these cost debugging time):

* glTF bakes a scale channel on almost every bone.  Blender 5.1 no longer exposes
  ``Action.fcurves``, so the channels are muted through the slotted API; otherwise
  every ``frame_set()`` resets ``pose_bone.scale`` and proportion changes vanish.
* The importer writes bogus bone *tails* (LeftFoot tail 13.9 m up while its head
  sits at 0.084 m).  Nothing here reads ``bone.tail``; positions come from
  ``pose_bone.matrix.translation`` and from skinned vertices.
* Bone positions are kept in **armature space**.  The controller empty that
  carries the root-height correction lives on the object level, so armature-space
  bone data is unaffected by grounding - IK targets stay stable across frames.
"""
from __future__ import annotations

import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REAL_DIR = os.path.join(ROOT, "assets", "rigs", "real")

FOOT_BONES = ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")
LIMB_EE = ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase", "LeftHand", "RightHand")
# skull/hair scaling is isotropic, limb/torso scaling is along the bone length axis
ISOTROPIC = ("Head", "HeadTop_End", "Neck")


def short(name: str) -> str:
    return name.split(":")[-1]


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mute_scale_channels(act) -> int:
    """Silence the baked scale curves (Blender 5.1 slotted actions)."""
    n = 0
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if fc.data_path.endswith(".scale"):
                        fc.mute = True
                        n += 1
    return n


def _main_child(bone):
    """The child that continues the bone's chain, when that is unambiguous."""
    if len(bone.children) == 1:
        return bone.children[0]
    return None


def _local_offset(bone, child) -> Vector:
    """Child head offset expressed in the bone's own rest frame."""
    return bone.matrix_local.to_3x3().inverted() @ (child.head_local - bone.head_local)


_AXES = (Vector((1.0, 0.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((0.0, 0.0, 1.0)))


def _is_identity(m: Matrix) -> bool:
    return all(abs(m[i][j] - (1.0 if i == j else 0.0)) < 1e-9
               for i in range(3) for j in range(3))


def apply_bone_scale(arm, bone_scale: dict, *, legacy_scale: bool = False) -> None:
    """Proportions through pose-bone scale (the only route that keeps skinning intact).

    ``bone_scale`` maps a bone short name to its **world** length multiplier
    relative to the standard rig (same schema as ``config/proportions.json``).

    Three measured facts about these glTF rigs drive the implementation:

    * **The length axis is not always local Y.**  Xbot's arms extend along local
      +-X and its legs along -Y; Soldier's arms and legs both extend along +Y.
      The axis is therefore read from the rig (dominant component of the
      bone -> main-child offset in bone-local space).  Writing a Y scale on
      Xbot's arm only flattened it - measured length stayed x1.00.
    * **Pose scale inherits multiplicatively down the chain.**  Each local
      scale is solved against the accumulated ancestor transform (a full 3x3,
      not a per-index quotient, because parent and child local frames differ),
      so the deformed world factor equals the configured one: 0.55 on UpLeg and
      Leg gives 0.55 on both, not 0.55 and 0.55^2, and a 1.38 head under a 1.12
      neck stays 1.38.
    * **Unlisted bones keep their standard size.**  A bone absent from the dict
      has target 1.0 and cancels its parents' scale (hands, feet, toes).  Head,
      Neck and bones without a single continuation child scale isotropically.

    Editing rest-pose bone heads instead would tear the rigid joint parts apart
    (fingers explode) while the weights stay untouched here.
    """
    entries = {short(k): float(v) for k, v in (bone_scale or {}).items()}

    def walk(bone, parent_xform: Matrix) -> None:
        rot = bone.matrix_local.to_3x3()
        acc = parent_xform @ rot                      # local rest vector -> armature
        want = entries.get(short(bone.name), 1.0)
        child = _main_child(bone)
        isotropic = short(bone.name) in ISOTROPIC or child is None
        scale = [1.0, 1.0, 1.0]

        if abs(want - 1.0) > 1e-9 or not _is_identity(parent_xform):
            if isotropic:
                scale = [want / max((acc @ _AXES[i]).length, 1e-12) for i in range(3)]
            else:
                # Only the axis along the limb is scaled; solve the scalar so the
                # posed segment vector lands on the requested world length.
                u = _local_offset(bone, child).normalized()
                ax = max(range(3), key=lambda i: abs(u[i]))
                v = acc @ u
                c = u[ax] * (acc @ _AXES[ax])
                qa, qb = c.dot(c), 2.0 * v.dot(c)
                qc = v.dot(v) - want * want
                disc = qb * qb - 4.0 * qa * qc
                if qa < 1e-12:
                    t = 0.0
                elif disc < 0.0:
                    t = -qb / (2.0 * qa)              # closest reachable length
                else:
                    t = (-qb + math.sqrt(disc)) / (2.0 * qa)
                scale[ax] = 1.0 + t
                if not legacy_scale and (disc < 0 or scale[ax] < 0.1):
                    # A diagonal toe offset can make the one-axis quadratic
                    # infeasible. A zero axis would explode the inherited
                    # inverse scale at ToeBase. Uniform local scaling instead
                    # satisfies |acc @ (s*u)| = want with no singularity.
                    factor = want / max(v.length, 1e-12)
                    scale = [factor] * 3

        pb = arm.pose.bones.get(bone.name)
        if pb is not None:
            pb.scale = (scale[0], scale[1], scale[2])

        child_xform = acc @ Matrix.Diagonal(scale) @ rot.inverted()
        for c in bone.children:
            walk(c, child_xform)

    for bone in arm.data.bones:
        if bone.parent is None:
            walk(bone, Matrix.Identity(3))


def _foot_index(ob) -> np.ndarray:
    groups = {g.index for g in ob.vertex_groups if g.name.split(":")[-1] in FOOT_BONES}
    if not groups:
        return np.zeros(0, dtype=np.int64)
    out = []
    for v in ob.data.vertices:
        for ge in v.groups:
            if ge.group in groups and ge.weight > 0.4:
                out.append(v.index)
                break
    return np.array(out, dtype=np.int64)


class Character:
    """One imported GLB playing one clip, optionally rescaled to target proportions."""

    def __init__(self, glb: str, clip_substr: str, bone_scale: dict | None = None,
                 tag: str = "char", *, legacy_scale: bool = False):
        self.tag = tag
        path = glb if os.path.isabs(glb) else os.path.join(REAL_DIR, glb)
        before_o, before_a = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before_o]

        self.arm = next(o for o in new if o.type == "ARMATURE")
        self.meshes = [o for o in new if o.type == "MESH" and len(o.data.vertices) > 64]

        acts = [a for a in bpy.data.actions
                if a not in before_a and clip_substr.lower() in a.name.lower()]
        if not acts:
            raise RuntimeError(f"no clip matching {clip_substr!r} in {glb}")
        self.act = acts[0]
        if not self.arm.animation_data:
            self.arm.animation_data_create()
        self.arm.animation_data.action = self.act

        self.muted = mute_scale_channels(self.act)
        if bone_scale:
            apply_bone_scale(self.arm, bone_scale, legacy_scale=legacy_scale)

        # controller empty carries the root-height correction
        self.ctrl = bpy.data.objects.new(f"CTRL_{tag}", None)
        bpy.context.collection.objects.link(self.ctrl)
        mw = self.arm.matrix_world.copy()
        self.arm.parent = self.ctrl
        self.arm.matrix_parent_inverse.identity()
        self.arm.matrix_world = mw

        self.fs, self.fe = int(self.act.frame_range[0]), int(self.act.frame_range[1])
        self._pb = {short(pb.name): pb for pb in self.arm.pose.bones}
        self._foot_idx = {ob.name: _foot_index(ob) for ob in self.meshes}
        self.world_scale = float(self.arm.matrix_world.to_scale().z)
        self._torso_radius: float | None = None

        self.scene = bpy.context.scene
        self.scene.frame_start, self.scene.frame_end = self.fs, self.fe

    # ------------------------------------------------------------------ frames
    def set_frame(self, f: int) -> None:
        self.scene.frame_set(f)

    def set_root_z(self, dz: float) -> None:
        self.ctrl.location.z = dz

    def bone(self, name: str):
        return self._pb[short(name)]

    def head(self, name: str) -> Vector:
        """Bone head in armature space (unaffected by the controller offset).

        Soldier has a rotated armature, so anything compared against
        the ground or across characters must use :meth:`head_world` instead.
        """
        return self.bone(name).matrix.translation.copy()

    def head_world(self, name: str) -> Vector:
        """Bone head in world metres (includes the controller offset)."""
        return self.arm.matrix_world @ self.bone(name).matrix.translation

    def torso_radius(self) -> float:
        """Data-driven torso capsule radius: 90th percentile distance of the skin
        weighted to the spine chain from that chain, in world metres.

        A fixed constant would either miss real interpenetration or flag every
        arm swing on a bulky character, so the radius is measured per character.
        """
        if self._torso_radius is not None:
            return self._torso_radius
        chain_names = ("Hips", "Spine", "Spine1", "Spine2", "Neck")
        pts = [self.head_world(n) for n in chain_names if n in self._pb]
        groups = {g.index for g in self.meshes[0].vertex_groups
                  if g.name.split(":")[-1] in chain_names}
        ob = max(self.meshes, key=lambda o: len(o.data.vertices))
        groups = {g.index for g in ob.vertex_groups if g.name.split(":")[-1] in chain_names}
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        arr = np.empty(len(me.vertices) * 3, dtype=np.float32)
        me.vertices.foreach_get("co", arr)
        arr = arr.reshape(-1, 3).astype(np.float64)
        mw = np.array(ob.matrix_world, dtype=np.float64)
        w = arr @ mw[:3, :3].T + mw[:3, 3]
        keep = []
        for v in ob.data.vertices:
            if any(ge.group in groups and ge.weight > 0.5 for ge in v.groups):
                keep.append(v.index)
        ev.to_mesh_clear()
        if not keep or len(pts) < 2:
            self._torso_radius = 0.12
            return self._torso_radius
        sub = w[keep]
        best = np.full(len(sub), 1e9)
        for i in range(len(pts) - 1):
            a = np.array(pts[i], dtype=np.float64)
            b = np.array(pts[i + 1], dtype=np.float64)
            ab = b - a
            denom = float(ab @ ab)
            if denom < 1e-12:
                d = np.linalg.norm(sub - a, axis=1)
            else:
                t = np.clip((sub - a) @ ab / denom, 0.0, 1.0)
                proj = a + t[:, None] * ab
                d = np.linalg.norm(sub - proj, axis=1)
            best = np.minimum(best, d)
        self._torso_radius = float(np.percentile(best, 90))
        return self._torso_radius

    def rotations(self) -> dict[str, tuple]:
        return {n: tuple(pb.rotation_quaternion) for n, pb in self._pb.items()}

    # ------------------------------------------------------------- geometry
    def stats(self) -> dict[str, float]:
        """World-space z extremes of the deformed mesh, plus the foot-region minimum."""
        dg = bpy.context.evaluated_depsgraph_get()
        zmins, zmaxs, foots = [], [], []
        for ob in self.meshes:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            n = len(me.vertices)
            arr = np.empty(n * 3, dtype=np.float32)
            me.vertices.foreach_get("co", arr)
            arr = arr.reshape(-1, 3).astype(np.float64)
            mw = np.array(ob.matrix_world, dtype=np.float64)
            w = arr @ mw[:3, :3].T + mw[:3, 3]
            zmins.append(float(w[:, 2].min()))
            zmaxs.append(float(w[:, 2].max()))
            fi = self._foot_idx[ob.name]
            if fi.size:
                foots.append(float(w[fi, 2].min()))
            ev.to_mesh_clear()
        return {"min_z": min(zmins), "max_z": max(zmaxs),
                "foot_min_z": min(foots) if foots else min(zmins)}

    def foot_z(self, side: str) -> float:
        """Lowest foot vertex of one side, world space."""
        bones = {f"mixamorig:{side}Foot", f"mixamorig:{side}ToeBase"}
        dg = bpy.context.evaluated_depsgraph_get()
        best = 1e9
        for ob in self.meshes:
            groups = {g.index for g in ob.vertex_groups if g.name in bones}
            if not groups:
                continue
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            arr = np.empty(len(me.vertices) * 3, dtype=np.float32)
            me.vertices.foreach_get("co", arr)
            arr = arr.reshape(-1, 3).astype(np.float64)
            mw = np.array(ob.matrix_world, dtype=np.float64)
            w = arr @ mw[:3, :3].T + mw[:3, 3]
            for v in ob.data.vertices:
                if any(ge.group in groups and ge.weight > 0.4 for ge in v.groups):
                    best = min(best, float(w[v.index, 2]))
            ev.to_mesh_clear()
        return best
