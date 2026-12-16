r"""
Export the VRoid + Mixamo retargeting as web-ready animation data.

For every (avatar x clip) combination in the catalog this runs the same pipeline
as build_anime_demo.py (Mixamo world-delta retarget -> horizontal in-place ->
contact-aware grounding) and bakes the result into *glTF-space* bone data that a
browser can apply directly to the raw VRM skeleton:

  per frame, per mapped bone : local rotation quaternion (x,y,z,w)
  per frame, hips            : local translation (x,y,z)

Why compute it in Blender instead of in JS: the retarget uses the VRoid rig's
rest orientations and the exact skinned vertex positions for grounding.  The
export converts Blender armature-space pose deltas into glTF model space
(Rx(-90) conjugation), derives posed global orientations from the raw VRM rest
globals and stores the local rotations the browser writes into
`bone.quaternion` directly.

Outputs (assets/web/data):
  catalog.json                 clip list + avatar list + counts
  anim_<Avatar>.json           {bones, clips:{name:{frames,fps,rot:b64f32,hips:b64f32}}}

Run: .venv\Scripts\python.exe scripts/export_anime_web.py
"""
from __future__ import annotations

import base64
import json
import math
import os
import shutil
import struct
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.io.anime_rig import HIPS, AnimeRig, contact_offsets, import_vroid, leg_length  # noqa: E402
from src.io.mixamo_glb import MIXAMO_TO_VRM, MixamoClip  # noqa: E402

FPS = 30.0
OUT = os.path.join(ROOT, "assets", "web", "data")
WORK = os.path.join(ROOT, "results", "blender_anime", "_work")
AVATARS = [
    ("AvatarSample_A", "Runa", "白衣运动少女", "A"),
    ("AvatarSample_B", "Mio", "紫发少女", "B"),
    ("AvatarSample_C", "Kai", "黑夹克少年", "C"),
]

# clip, EN, CN, t0, t1 (None = whole clip), featured
CLIPS = [
    ("Salute", "SALUTE", "敬礼", 0.00, 2.80, True),
    ("Cartwheel", "CARTWHEEL", "侧手翻", 0.00, 2.80, True),
    ("Combo_Punch", "COMBO PUNCH", "连击拳", 0.00, 2.40, True),
    ("Backflip", "BACKFLIP", "后空翻", 0.00, 1.80, True),
    ("Drop_Kick", "DROP KICK", "腾空飞踢", 0.00, 2.30, True),
    ("Macarena_Dance", "MACARENA", "玛卡瑞纳", 0.20, 4.60, True),
    ("Breakdance_Footwork_3", "FOOTWORK", "地板步法", 0.00, 1.40, True),
    ("Salsa_Dancing", "SALSA", "萨尔萨", 1.00, 5.00, True),
    ("Breakdance_Uprock", "BBOY UPROCK", "街舞对决", 0.00, 1.80, True),
    ("Capoeira", "CAPOEIRA", "卡波耶拉", 4.00, 7.50, True),
    ("Cheering", "CHEERING", "应援", 0.00, 1.80, True),
    ("Boxing", "BOXING", "拳击", 0.00, 2.90, False),
    ("Gangnam_Style", "GANGNAM STYLE", "江南风格", 0.60, 4.60, False),
    ("Guitar_Playing", "GUITAR", "弹吉他", 0.00, 3.20, False),
    ("Chicken_Dance", "CHICKEN DANCE", "小鸡舞", 0.00, 2.70, False),
]

# Blender (Z-up) <- glTF (Y-up):  v_bl = RX90 @ v_gltf
RX90 = Matrix.Rotation(math.pi / 2.0, 3, "X")
RXm90 = RX90.transposed()

BONES = list(MIXAMO_TO_VRM.values())   # VRM bone order used in the payload
BONE_PARENT = {}


def _vrm_json(path):
    b = open(path, "rb").read()
    o = 12
    while o < len(b):
        clen, ctype = struct.unpack("<I4s", b[o:o + 8])
        data = b[o + 8:o + 8 + clen]
        if ctype == b"JSON":
            return json.loads(data.decode("utf-8"))
        o += 8 + clen
    raise ValueError("no JSON chunk")


class RestSkeleton:
    """Raw VRM glTF node hierarchy: rest local/global rotations + global positions."""

    def __init__(self, vrm_path):
        j = _vrm_json(vrm_path)
        nodes = j["nodes"]
        self.nodes = nodes
        self.index = {}
        for i, n in enumerate(nodes):
            self.index.setdefault(n.get("name", ""), i)
        self.parent = [-1] * len(nodes)
        for i, n in enumerate(nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.T = [Vector(n.get("translation", (0.0, 0.0, 0.0))) for n in nodes]
        self.R = []
        for n in nodes:
            r = n.get("rotation", (0.0, 0.0, 0.0, 1.0))
            self.R.append(Quaternion((r[3], r[0], r[1], r[2])).normalized())
        # global rest (model space), computed lazily with memo
        self.gR = [None] * len(nodes)
        self.gT = [None] * len(nodes)

        def resolve(i):
            if self.gR[i] is not None:
                return
            p = self.parent[i]
            if p < 0:
                self.gR[i] = self.R[i].copy()
                self.gT[i] = self.T[i].copy()
            else:
                resolve(p)
                self.gR[i] = self.gR[p] @ self.R[i]
                self.gT[i] = self.gT[p] + self.gR[p] @ self.T[i]

        for b in BONES:
            resolve(self.index[b])
        self.bone_parent = {}
        for b in BONES:
            p = self.parent[self.index[b]]
            self.bone_parent[b] = nodes[p].get("name", "") if p >= 0 else ""


def _q_mul_gltf(a, b):
    wa, xa, ya, za = a
    wb, xb, yb, zb = b
    return (wa * wb - xa * xb - ya * yb - za * zb,
            wa * xb + xa * wb + ya * zb - za * yb,
            wa * yb - xa * zb + ya * wb + za * xb,
            wa * zb + xa * yb - ya * xb + za * wb)


def _q_inv_gltf(q):
    w, x, y, z = q
    return (w, -x, -y, -z)


def _mat_to_gltf_q(m):
    q = m.to_quaternion()
    q.normalize()
    return (q.w, q.x, q.y, q.z)


def export_avatar(vrm_name):
    vrm_path = os.path.join(ROOT, "assets", "rigs", "anime", vrm_name + ".vrm")
    rest = RestSkeleton(vrm_path)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm, meshes = import_vroid(vrm_path, WORK)
    body = next(o for o in meshes if o.name.startswith("Body"))
    llen = leg_length(arm)

    out = {"avatar": vrm_name, "bones": BONES, "clips": {}}
    for clip_name, en, cn, t0, t1, featured in CLIPS:
        path = os.path.join(ROOT, "assets", "motions", "mixamo_glb", clip_name + ".glb")
        clip = MixamoClip(path, fps=FPS)
        hips_scale = llen / clip.leg_len if clip.leg_len else 1.0
        rig = AnimeRig(arm, body, clip, hips_scale=hips_scale)

        n = clip.n_frames
        f_a = 0 if t0 is None else max(0, int(round(t0 * FPS)))
        f_b = (n - 1) if t1 is None else min(n - 1, int(round(t1 * FPS)))
        frames = list(range(f_a, f_b + 1))

        # grounding scan (identical to build_anime_demo)
        rig.apply(f_a)
        bpy.context.view_layer.update()
        h0 = arm.pose.bones[HIPS].head.copy()
        e = []
        for f in frames:
            rig.apply(f)
            bpy.context.view_layer.update()
            e.append(rig.foot_min_z())
        offsets, _contact = contact_offsets(e, contact_margin=0.06)
        # In the web data the character stays on its mark: x,y frozen at frame f_a,
        # z = hips pose z + grounding offset.  rig.apply only rotates/translates bones
        # in armature space; we inject the grounding z into the hips displacement below.

        # pose + bake
        rot_list = []
        hips_list = []
        prev_q = {}
        rest_head = arm.data.bones[HIPS].head_local.copy()
        rest_q = {}
        rest_global_named = {}
        for b in BONES:
            q = rest.gR[rest.index[b]].normalized()
            rest_global_named[b] = (q.w, q.x, q.y, q.z)
        mapped_parent = {}
        for b in BONES:
            pn = rest.bone_parent[b]
            mapped_parent[b] = pn if pn in BONES else None
        restA_inv = {b: arm.data.bones[b].matrix_local.to_3x3().inverted() for b in BONES}
        pbones = {b: arm.pose.bones[b] for b in BONES}
        h_idx = rest.index[HIPS]
        h_rest_global_gltf = rest.gT[h_idx]
        h_parent = rest.parent[h_idx]
        h_parent_rot = tuple(rest.gR[h_parent]) if h_parent >= 0 else (1.0, 0.0, 0.0, 0.0)
        h_parent_pos = rest.gT[h_parent] if h_parent >= 0 else Vector((0, 0, 0))
        hq_inv = Quaternion((h_parent_rot[0], h_parent_rot[1], h_parent_rot[2], h_parent_rot[3])).inverted()

        for k, f in enumerate(frames):
            rig.apply(f)
            bpy.context.view_layer.update()
            posed_q = {}
            for b in BONES:
                delta_bl = pbones[b].matrix.to_3x3() @ restA_inv[b]
                delta_gltf = RXm90 @ delta_bl @ RX90
                dq = _mat_to_gltf_q(delta_gltf)
                posed_q[b] = _q_mul_gltf(dq, rest_global_named[b])
            row = np.zeros((len(BONES), 4), dtype=np.float32)
            for bi, b in enumerate(BONES):
                pm = mapped_parent[b]
                if pm is not None:
                    local = _q_mul_gltf(_q_inv_gltf(posed_q[pm]), posed_q[b])
                else:
                    local = _q_mul_gltf(_q_inv_gltf(rest_global_named[b]), posed_q[b])
                w, x, y, z = local
                pq = prev_q.get(b)
                if pq is not None and (pq[0] * w + pq[1] * x + pq[2] * y + pq[3] * z) < 0.0:
                    w, x, y, z = -w, -x, -y, -z
                prev_q[b] = (w, x, y, z)
                row[bi] = (x, y, z, w)
            rot_list.append(row)

            # hips: x/y frozen at frame f_a pose, z = pose z + grounding offset
            hb = pbones[HIPS].head
            target_x = h0.x
            target_y = h0.y
            target_z = hb.z + float(offsets[k])
            # hips armature offset from rest: remove the pose-driven x/y displacement
            # h0 is the hips head at f_a (with pose applied); keep character centered there.
            rest_h = arm.data.bones[HIPS].head_local
            # but h0 already includes f_a pose offset relative to rest; the rest offsets
            # cancel in d_bl, so using target - rest_head is correct and keeps position at h0.
            d_bl = Vector((target_x - rest_head.x, target_y - rest_head.y, target_z - rest_head.z))
            d_gltf = RXm90 @ d_bl
            posed_global = h_rest_global_gltf + d_gltf
            local_t = hq_inv @ (posed_global - h_parent_pos)
            hips_list.append((local_t.x, local_t.y, local_t.z))

        rot = np.array(rot_list, dtype=np.float32)
        hips = np.array(hips_list, dtype=np.float32)
        out["clips"][clip_name] = {
            "en": en,
            "cn": cn,
            "featured": featured,
            "frames": len(frames),
            "fps": FPS,
            "rot": base64.b64encode(rot.tobytes()).decode("ascii"),
            "hips": base64.b64encode(hips.tobytes()).decode("ascii"),
        }
        print("exported %s %s frames=%d" % (vrm_name, clip_name, len(frames)), flush=True)

    dst = os.path.join(OUT, "anim_%s.json" % vrm_name)
    with open(dst, "w", encoding="utf8") as fp:
        json.dump(out, fp, ensure_ascii=False)
    print("wrote", dst, os.path.getsize(dst), flush=True)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    only = [s.strip() for s in os.environ.get("AVATARS", "").split(",") if s.strip()]
    done = []
    for vrm_name, name, cn, letter in AVATARS:
        if only and vrm_name not in only and letter not in only:
            continue
        export_avatar(vrm_name)
        done.append(vrm_name)

    # catalog
    clips_meta = [
        {"clip": c[0], "en": c[1], "cn": c[2], "featured": c[5]} for c in CLIPS
    ]
    avatars_meta = [
        {"id": v, "name": name, "cn": cn, "letter": letter, "vrm": "models/%s.vrm" % v}
        for v, name, cn, letter in AVATARS
    ]
    catalog = {"avatars": avatars_meta, "clips": clips_meta, "fps": FPS}
    with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf8") as fp:
        json.dump(catalog, fp, ensure_ascii=False, indent=2)
    print("catalog written; avatars exported:", done, flush=True)


if __name__ == "__main__":
    main()
