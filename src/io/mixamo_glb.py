"""
Read Mixamo animation-only GLB clips (no mesh / no skin, glTF Y-up) and expose
per-frame world-space rotation deltas that can be applied to any rigged target.

Why a custom reader: Blender's glTF importer only creates an Armature when the
file contains a skin. These Mixamo clip files are skin-less, so the importer
yields ~65 loose Empties with object-level animation. Parsing the glTF animation
channels directly gives us exact per-bone local rotations, and a tiny FK pass
turns them into world-space deltas (pose * rest^-1) that are rig-agnostic:
applying the same delta to another rest pose keeps the pose's world orientation
(Xbot -> VRoid anime rig, which has a different T-pose bone roll).

Coordinates: glTF is Y-up; Blender is Z-up with the same glTF importer rule
(x, y, z) -> (x, -z, y)  == rotation +90 deg about X. Mixamo characters face +Z
in glTF / -Y in Blender; VRoid (VRM 0.x) faces the opposite way, so callers can
conjugate the deltas with a 180 deg yaw.
"""
from __future__ import annotations

import json
import math
import struct

import numpy as np
from mathutils import Quaternion, Vector

GLTF_TO_BLENDER = Quaternion((1.0, 0.0, 0.0), math.pi / 2.0)
YAW_180 = Quaternion((0.0, 0.0, 1.0), math.pi)

# Mixamo short bone name -> VRoid / VRM humanoid bone name
MIXAMO_TO_VRM = {
    "Hips": "J_Bip_C_Hips",
    "Spine": "J_Bip_C_Spine",
    "Spine1": "J_Bip_C_Chest",
    "Spine2": "J_Bip_C_UpperChest",
    "Neck": "J_Bip_C_Neck",
    "Head": "J_Bip_C_Head",
    "LeftShoulder": "J_Bip_L_Shoulder",
    "LeftArm": "J_Bip_L_UpperArm",
    "LeftForeArm": "J_Bip_L_LowerArm",
    "LeftHand": "J_Bip_L_Hand",
    "RightShoulder": "J_Bip_R_Shoulder",
    "RightArm": "J_Bip_R_UpperArm",
    "RightForeArm": "J_Bip_R_LowerArm",
    "RightHand": "J_Bip_R_Hand",
    "LeftUpLeg": "J_Bip_L_UpperLeg",
    "LeftLeg": "J_Bip_L_LowerLeg",
    "LeftFoot": "J_Bip_L_Foot",
    "LeftToeBase": "J_Bip_L_ToeBase",
    "RightUpLeg": "J_Bip_R_UpperLeg",
    "RightLeg": "J_Bip_R_LowerLeg",
    "RightFoot": "J_Bip_R_Foot",
    "RightToeBase": "J_Bip_R_ToeBase",
}


def _load_glb(path):
    b = open(path, "rb").read()
    magic, ver, length = struct.unpack("<4sII", b[:12])
    if magic != b"glTF":
        raise ValueError("not a GLB: " + path)
    o = 12
    j = None
    bins = b""
    while o < len(b):
        clen, ctype = struct.unpack("<I4s", b[o:o + 8])
        data = b[o + 8:o + 8 + clen]
        if ctype == b"JSON":
            j = json.loads(data.decode("utf-8"))
        elif ctype.startswith(b"BIN"):
            bins = data
        o += 8 + clen
    return j, bins


_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _accessor(j, bins, idx):
    acc = j["accessors"][idx]
    bv = j["bufferViews"][acc["bufferView"]]
    ncomp = _NCOMP[acc["type"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    n = acc["count"]
    stride = bv.get("byteStride") or 4 * ncomp
    if stride == 4 * ncomp:
        arr = np.frombuffer(bins, dtype="<f4", count=n * ncomp, offset=off)
        arr = arr.reshape(n, ncomp) if ncomp > 1 else arr
    else:
        out = np.empty((n, ncomp), dtype=np.float32)
        for i in range(n):
            out[i] = np.frombuffer(bins, dtype="<f4", count=ncomp, offset=off + i * stride)
        arr = out
    return arr.astype(np.float64)


class MixamoClip:
    """Animation-only Mixamo GLB -> per-frame world deltas in VRM (Blender) space."""

    def __init__(self, path, fps=24.0, *, project_source=False):
        j, bins = _load_glb(path)
        self.path = path
        self.name = path.replace("\\", "/").split("/")[-1].rsplit(".", 1)[0]
        nodes = j["nodes"]
        self.nodes = nodes
        self.names = [n.get("name", "") for n in nodes]
        idx_of = {n: i for i, n in enumerate(self.names)}

        # rest local TRS
        restT = [Vector(n.get("translation", (0.0, 0.0, 0.0))) for n in nodes]
        restR = []
        for n in nodes:
            r = n.get("rotation", (0.0, 0.0, 0.0, 1.0))
            restR.append(Quaternion((r[3], r[0], r[1], r[2])))
        parent = [-1] * len(nodes)
        for i, n in enumerate(nodes):
            for c in n.get("children", []):
                parent[c] = i
        self.parent = parent
        self.order = self._topo(parent)

        anim = j["animations"][0]
        ch_rot = {}
        ch_trans = {}
        for ch in anim["channels"]:
            tgt = ch["target"]
            ni = tgt["node"]
            s = anim["samplers"][ch["sampler"]]
            times = _accessor(j, bins, s["input"])
            vals = _accessor(j, bins, s["output"])
            if tgt["path"] == "rotation":
                ch_rot[ni] = (times, vals)
            elif tgt["path"] == "translation":
                ch_trans[ni] = (times, vals)

        # duration & frame grid
        tmax = 0.0
        for d in (ch_rot, ch_trans):
            for times, _ in d.values():
                tmax = max(tmax, float(times[-1]))
        self.duration = tmax
        self.fps = float(fps)
        self.n_frames = int(round(tmax * self.fps)) + 1

        # rest FK (world)
        Wr = [None] * len(nodes)
        Pr = [None] * len(nodes)
        for i in self.order:
            p = parent[i]
            if p < 0:
                Wr[i] = restR[i].copy()
                Pr[i] = restT[i].copy()
            else:
                Wr[i] = Wr[p] @ restR[i]
                Pr[i] = Pr[p] + Wr[p] @ restT[i]

        # mapped bones (short name)
        self.bones = {}
        for short, vrm in MIXAMO_TO_VRM.items():
            full = "mixamorig:" + short
            if full in idx_of:
                self.bones[short] = idx_of[full]
        hips_i = idx_of.get("mixamorig:Hips")
        self.hips_rest = Pr[hips_i] if hips_i is not None else Vector((0, 0, 0))
        # rest-pose leg chain length (gltf metres); used to scale hips travel
        # onto a target rig with a different leg length
        lu = idx_of.get("mixamorig:LeftUpLeg")
        ll = idx_of.get("mixamorig:LeftLeg")
        lf = idx_of.get("mixamorig:LeftFoot")
        if lu is not None and ll is not None and lf is not None and Pr[lu] is not None and Pr[ll] is not None and Pr[lf] is not None:
            self.leg_len = float((Pr[ll] - Pr[lu]).length + (Pr[lf] - Pr[ll]).length)
        else:
            self.leg_len = None

        # conjugation C = YAW_180 * GLTF_TO_BLENDER (VRM faces +Y in Blender, Mixamo -Y)
        C = YAW_180 @ GLTF_TO_BLENDER
        Ci = C.inverted()

        # sample frames
        self.frames = []
        self.source_joints = []
        frames = self.n_frames
        for f in range(frames):
            t = f / self.fps
            W = [None] * len(nodes)
            P = [None] * len(nodes)
            for i in self.order:
                p = parent[i]
                r = restR[i]
                if i in ch_rot:
                    r = self._sample_rot(ch_rot[i], t)
                T = restT[i]
                if i in ch_trans:
                    T = self._sample_vec(ch_trans[i], t)
                if p < 0:
                    W[i] = r.copy()
                    P[i] = T.copy()
                else:
                    W[i] = W[p] @ r
                    P[i] = P[p] + W[p] @ T
            deltas = {}
            for short, ni in self.bones.items():
                D = W[ni] @ Wr[ni].inverted()
                deltas[short] = (C @ D @ Ci).normalized()
            hips_disp = C @ (P[hips_i] - Pr[hips_i]) if hips_i is not None else Vector((0, 0, 0))
            self.frames.append((deltas, hips_disp))
            if project_source:
                # The demonstration compares the original FK, not the solved target.
                self.source_joints.append({name: C @ P[i] for name, i in self.bones.items()})

    @staticmethod
    def _topo(parent):
        n = len(parent)
        order = []
        seen = [False] * n
        for r in range(n):
            if parent[r] >= 0:
                continue
            stack = [r]
            while stack:
                i = stack.pop()
                if seen[i]:
                    continue
                seen[i] = True
                order.append(i)
                for c in range(n - 1, -1, -1):
                    if parent[c] == i and not seen[c]:
                        stack.append(c)
        return order

    @staticmethod
    def _sample_rot(ch, t):
        times, vals = ch
        if t <= times[0]:
            q = vals[0]
            return Quaternion((q[3], q[0], q[1], q[2]))
        if t >= times[-1]:
            q = vals[-1]
            return Quaternion((q[3], q[0], q[1], q[2]))
        k = int(np.searchsorted(times, t, side="right")) - 1
        k = max(0, min(k, len(times) - 2))
        u = (t - times[k]) / max(times[k + 1] - times[k], 1e-12)
        qa = Quaternion((vals[k][3], vals[k][0], vals[k][1], vals[k][2]))
        qb = Quaternion((vals[k + 1][3], vals[k + 1][0], vals[k + 1][1], vals[k + 1][2]))
        return qa.slerp(qb, u)

    @staticmethod
    def _sample_vec(ch, t):
        times, vals = ch
        if t <= times[0]:
            return Vector(vals[0])
        if t >= times[-1]:
            return Vector(vals[-1])
        k = int(np.searchsorted(times, t, side="right")) - 1
        k = max(0, min(k, len(times) - 2))
        u = (t - times[k]) / max(times[k + 1] - times[k], 1e-12)
        a = vals[k]
        b = vals[k + 1]
        return Vector((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u))
