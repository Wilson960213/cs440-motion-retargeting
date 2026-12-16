"""Drive a VRoid (VRM 0.x) armature with the animation-only Mixamo GLB clips.

Pose transfer
-------------
`src/io/mixamo_glb.py` turns each clip into per-frame *world-space rotation
deltas* D_i = W_pose,i @ W_rest,i^-1, expressed in VRM space (Y-up glTF after
the Y-up->Z-up import plus the 180 deg yaw between Mixamo's +Z facing and
VRM 0.x's -Z facing).

For a VRoid bone with armature-space rest orientation A_i, the posed world
orientation is P_i = D_i @ A_i.  Blender evaluates a pose bone as

    M_pose_i = M_pose_parent @ (B_parent^-1 @ B_i) @ M_basis_i

so the local rotation basis is

    L_i = A_i^-1 @ A_p @ P_p^-1 @ P_i   (parent mapped)
    L_i = A_i^-1 @ P_i                  (root of the mapped chain: Hips)

and the hips translation is A_hips^-1 @ (d_hips * hips_scale).  This is
rig-agnostic: it only needs matching rest limb directions (both rigs rest in
a T-pose), not matching bone roll or bone lengths.
"""
from __future__ import annotations

import os

import bpy
from mathutils import Vector

from src.io.mixamo_glb import MIXAMO_TO_VRM, MixamoClip

VRM_TO_MIXAMO = {v: k for k, v in MIXAMO_TO_VRM.items()}
HIPS = "J_Bip_C_Hips"
FOOT_BONES = ("J_Bip_L_Foot", "J_Bip_L_ToeBase", "J_Bip_R_Foot", "J_Bip_R_ToeBase")


def import_vroid(vrm_path, workdir):
    """Import a .vrm (VRM 0.x, glTF container) through a .glb copy."""
    os.makedirs(workdir, exist_ok=True)
    tmp = os.path.join(workdir, "_" + os.path.splitext(os.path.basename(vrm_path))[0] + ".glb")
    import shutil
    shutil.copyfile(vrm_path, tmp)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=tmp)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    return arm, meshes


def leg_length(arm):
    """Rest hip->knee->ankle chain length (armature space, metres)."""
    def head(n):
        return arm.data.bones[n].head_local.copy()
    return ((head("J_Bip_L_LowerLeg") - head("J_Bip_L_UpperLeg")).length
            + (head("J_Bip_L_Foot") - head("J_Bip_L_LowerLeg")).length)


def contact_offsets(e, contact_margin=0.06):
    """Contact-aware root grounding offsets from per-frame raw foot heights.

    e[f] is the lowest foot-vertex z of the pose with the character's z offset
    at 0.  A frame counts as *contact* when e[f] sits within `contact_margin`
    of the clip's low percentile; there the rig is shifted by exactly -e[f] so
    the sole touches z=0.  Across airborne gaps (jumps, flips) the offset is
    linearly interpolated between the bordering contact offsets, so the
    authored vertical root trajectory is preserved instead of being glued to
    the floor.
    """
    import numpy as np
    e = np.asarray(e, dtype=float)
    base = float(np.percentile(e, 15))
    contact = e <= base + contact_margin
    if not contact.any():
        contact[int(np.argmin(e))] = True
    idx = np.where(contact)[0]
    off = np.empty_like(e)
    off[contact] = -e[contact]
    off[:idx[0]] = off[idx[0]]
    off[idx[-1]:] = off[idx[-1]]
    for a, b in zip(idx[:-1], idx[1:]):
        if b > a + 1:
            off[a + 1:b] = np.linspace(off[a], off[b], b - a + 1)[1:-1]
    return off, contact


class AnimeRig:
    """Pose applier + foot grounding for one imported VRoid character."""

    def __init__(self, arm, body_mesh, clip: MixamoClip, hips_scale=1.0):
        self.arm = arm
        self.body = body_mesh
        self.clip = clip
        self.hips_scale = float(hips_scale)
        self.pb = {}
        self.restA = {}
        for short, vrm in MIXAMO_TO_VRM.items():
            b = arm.data.bones.get(vrm)
            if b is None or short not in clip.bones:
                continue
            pb = arm.pose.bones[vrm]
            pb.rotation_mode = "QUATERNION"
            self.pb[vrm] = pb
            self.restA[vrm] = b.matrix_local.to_3x3()

        def depth(b):
            d = 0
            while b.parent is not None:
                d += 1
                b = b.parent
            return d

        self.order = sorted(self.restA.keys(), key=lambda n: depth(arm.data.bones[n]))
        self._prev_q = {}
        self._hips_loc = Vector((0.0, 0.0, 0.0))

        # foot vertex set: skin weights on the foot/toe bones plus anything
        # resting below the ankle (shoe soles are weighted mostly to Foot/ToeBase)
        gidx = {g.index for g in body_mesh.vertex_groups if g.name in FOOT_BONES}
        idx = set()
        for v in body_mesh.data.vertices:
            if v.co.z < 0.20 or any(ge.group in gidx and ge.weight > 0.4 for ge in v.groups):
                idx.add(v.index)
        self.foot_idx = sorted(idx)
        self.n_foot_idx = len(self.foot_idx)
        self._idx_arr = self.foot_idx

    # ------------------------------------------------------------------ pose
    def apply(self, frame_idx):
        """Set the whole-body pose for one clip frame (no keyframes)."""
        deltas, hips_disp = self.clip.frames[frame_idx]
        P = {}
        for vrm, A in self.restA.items():
            D = deltas[VRM_TO_MIXAMO[vrm]].to_matrix()
            P[vrm] = D @ A

        for vrm in self.order:
            b = self.arm.data.bones[vrm]
            p = b.parent
            A_i = self.restA[vrm]
            P_i = P[vrm]
            if p is not None and p.name in P:
                L = A_i.inverted() @ self.restA[p.name] @ P[p.name].inverted() @ P_i
            else:
                L = A_i.inverted() @ P_i
            q = L.to_quaternion()
            q.normalize()
            prev = self._prev_q.get(vrm)
            if prev is not None and prev.dot(q) < 0.0:
                q.negate()
            self._prev_q[vrm] = q.copy()
            self.pb[vrm].rotation_quaternion = q

        pb_h = self.pb[HIPS]
        pb_h.location = self.restA[HIPS].inverted() @ (hips_disp * self.hips_scale)
        self._hips_loc = pb_h.location.copy()

    # ------------------------------------------------------------ grounding
    def foot_min_z(self):
        """World-space min z of the foot vertices in the current pose."""
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        mw = self.body.matrix_world
        vs = me.vertices
        zmin = 1e9
        for i in self._idx_arr:
            z = (mw @ vs[i].co).z
            if z < zmin:
                zmin = z
        ev.to_mesh_clear()
        return zmin

    def body_z_range(self):
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.body.evaluated_get(dg)
        me = ev.to_mesh()
        mw = self.body.matrix_world
        lo, hi = 1e9, -1e9
        for v in me.vertices:
            z = (mw @ v.co).z
            lo = min(lo, z)
            hi = max(hi, z)
        ev.to_mesh_clear()
        return lo, hi
