r"""
Build an interactive Blender scene for the VRoid anime showcase.

Everything from the rendered film (3 VRoid avatars, 11 Mixamo clips, in-place
root, contact-aware grounding, blob shadow, studio lighting, per-clip camera
framing) is baked to ordinary keyframes so the .blend can be scrubbed and
played in real time inside Blender:

  timeline   11 clips back to back (30 fps)
  actions    one baked Action per avatar armature (22 bone quats + root location)
  visibility hide_viewport / hide_render keyed per clip (constant interpolation)
  camera     per-clip framing keyed at each clip start (constant interpolation)
  blob       location / scale / BLOB_A alpha keyed per frame

Two phases: (1) measure every clip while no armature has an action yet — once an
armature is animated the depsgraph evaluates its action and would corrupt the
measured pose; (2) write all keyframes from the stored values.

Run: .venv\Scripts\python.exe scripts\build_anime_blend.py
Out: results/blender_anime/anime_showcase.blend
"""
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import build_anime_demo as B  # noqa: E402
from src.io.anime_rig import HIPS, AnimeRig, contact_offsets, import_vroid, leg_length  # noqa: E402
from src.io.mixamo_glb import MixamoClip  # noqa: E402

FPS = B.FPS
OUT_BLEND = os.path.join(ROOT, "results", "blender_anime", "anime_showcase.blend")


def action_fcurves(action):
    """Blender 5.x layered actions: gather fcurves from channelbags."""
    if hasattr(action, "fcurves"):
        return list(action.fcurves)
    out = []
    try:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
    except Exception:
        pass
    return out


def set_constant(action, paths=None):
    for fc in action_fcurves(action):
        if paths is None or fc.data_path in paths:
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"


def main():
    t_all = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam, blob, blob_a = B.setup_scene()
    sc.frame_start = 1

    # persist the procedural blob texture: GENERATED images lose their pixels on reload
    tex_img = bpy.data.images.get("blob_tex")
    if tex_img is not None:
        n = tex_img.size[0]
        buf = np.empty(n * n * 4, dtype=np.float32)
        tex_img.pixels.foreach_get(buf)
        rgba = (np.clip(buf.reshape(n, n, 4), 0.0, 1.0) * 255.0 + 0.5).astype(np.float32) / 255.0
        tex_path = os.path.join(ROOT, "results", "blender_anime", "_blob_tex.png")
        bpy_img = bpy.data.images.new("blob_tex_tmp", n, n, alpha=True)
        bpy_img.pixels.foreach_set(rgba.ravel())
        bpy_img.filepath_raw = tex_path
        bpy_img.file_format = "PNG"
        bpy_img.save()
        bpy.data.images.remove(bpy_img)
        packed = bpy.data.images.load(tex_path)
        packed.colorspace_settings.name = "sRGB"
        packed.pack()
        mat_blob = bpy.data.materials.get("mat_blob")
        if mat_blob is not None:
            for nd in mat_blob.node_tree.nodes:
                if nd.type == "TEX_IMAGE":
                    nd.image = packed
        bpy.data.images.remove(tex_img)
        print("blob texture persisted:", tex_path, os.path.getsize(tex_path))

    # ---------------- import each unique avatar once
    avatars = {}
    for clip_name, vrm, t0, t1, en, cn in B.SHOW:
        if vrm in avatars:
            continue
        arm, meshes = import_vroid(os.path.join(ROOT, "assets", "rigs", "anime", vrm + ".vrm"),
                                   os.path.join(B.OUT, "_work_blend"))
        arm.rotation_mode = "XYZ"
        arm.rotation_euler = (0.0, 0.0, math.pi)
        arm.name = vrm + "_arm"
        body = next(o for o in meshes if o.name.startswith("Body"))
        avatars[vrm] = dict(arm=arm, meshes=meshes, body=body, llen=leg_length(arm))
        print("imported", vrm, "meshes", len(meshes), flush=True)
    groups = {v: [r["arm"]] + list(r["meshes"]) for v, r in avatars.items()}

    # ---------------- phase 1: measure every clip (no actions exist yet)
    clips = []
    cursor = 1
    for idx, (clip_name, vrm, t0, t1, en, cn) in enumerate(B.SHOW):
        rec = avatars[vrm]
        arm, meshes, body = rec["arm"], rec["meshes"], rec["body"]
        clip = MixamoClip(B.resolve_clip(clip_name), fps=FPS)
        hips_scale = rec["llen"] / clip.leg_len if clip.leg_len else 1.0
        rig = AnimeRig(arm, body, clip, hips_scale=hips_scale)

        n = clip.n_frames
        f_a = max(0, int(round(t0 * FPS)))
        f_b = min(n - 1, int(round(t1 * FPS)))
        frames = list(range(f_a, f_b + 1))

        arm.location = (0.0, 0.0, 0.0)
        rig.apply(f_a)
        bpy.context.view_layer.update()
        h0 = arm.pose.bones[HIPS].head.copy()

        e = []
        loc_xy = []
        zmin_f, zmax_f, xmin_f, xmax_f = [], [], [], []
        feet = []
        for f in frames:
            rig.apply(f)
            bpy.context.view_layer.update()
            h = arm.pose.bones[HIPS].head
            arm.location = (h.x - h0.x, h.y - h0.y, 0.0)
            bpy.context.view_layer.update()
            e.append(rig.foot_min_z())
            xmin, xmax, zmin, zmax = B.mesh_bounds(meshes)
            xmin_f.append(xmin); xmax_f.append(xmax); zmin_f.append(zmin); zmax_f.append(zmax)
            lf = arm.matrix_world @ arm.pose.bones["J_Bip_L_Foot"].head
            rf = arm.matrix_world @ arm.pose.bones["J_Bip_R_Foot"].head
            feet.append((lf.copy(), rf.copy()))
            loc_xy.append((h.x - h0.x, h.y - h0.y))

        offsets, contact = contact_offsets(e, contact_margin=0.06)
        z_lo = float((np.array(zmin_f) + offsets).min())
        z_hi = float((np.array(zmax_f) + offsets).max())
        bx = (min(xmin_f), max(xmax_f))
        d, need_h = B.place_camera(cam, z_lo, z_hi, bx[0], bx[1])
        cam_loc = cam.location.copy()
        cam_rot = cam.rotation_euler.copy()
        e_base = float(np.percentile(e, 15))

        blobs = []
        for k in range(len(frames)):
            (lf, rf) = feet[k]
            mx, my = 0.5 * (lf.x + rf.x), 0.5 * (lf.y + rf.y)
            spread = math.hypot(lf.x - rf.x, lf.y - rf.y)
            air = max(0.0, e[k] - e_base)
            blobs.append((
                (mx, my, 0.004),
                (0.46 + 0.62 * spread, 0.36 + 0.34 * spread, 1.0),
                0.62 * max(0.22, 1.0 - air / 0.9),
            ))

        print("[%02d %-22s] %-14s frames=%d range=%d-%d cam_d=%.2f legs=%.3f contact=%d/%d" % (
            idx, clip_name, vrm, len(frames), cursor, cursor + len(frames) - 1, d, hips_scale,
            int(contact.sum()), len(contact)), flush=True)

        clips.append(dict(idx=idx, clip_name=clip_name, vrm=vrm, en=en, cn=cn, frames=frames,
                          rig=rig, arm=arm, offsets=offsets, loc_xy=loc_xy, blobs=blobs,
                          cam_loc=cam_loc, cam_rot=cam_rot, start=cursor))
        cursor += len(frames)

    scene_end = cursor - 1
    sc.frame_end = scene_end

    # ---------------- phase 2: write keyframes from stored values
    def key_visible(vrm, frame, vis):
        for ob in groups[vrm]:
            ob.hide_viewport = not vis
            ob.hide_render = not vis
            ob.keyframe_insert("hide_viewport", frame=frame)
            ob.keyframe_insert("hide_render", frame=frame)

    for vrm in groups:
        key_visible(vrm, 0, False)

    for cd in clips:
        s = cd["start"]
        frames = cd["frames"]
        arm = cd["arm"]
        rig = cd["rig"]

        # camera cut
        cam.location = cd["cam_loc"]
        cam.rotation_euler = cd["cam_rot"]
        cam.keyframe_insert("location", frame=s)
        cam.keyframe_insert("rotation_euler", frame=s)

        # visibility
        for v in groups:
            key_visible(v, s, v == cd["vrm"])

        rig._prev_q = {}
        offsets = cd["offsets"]
        for k, f in enumerate(frames):
            gf = s + k
            rig.apply(f)
            for pb in rig.pb.values():
                pb.keyframe_insert("rotation_quaternion", frame=gf)
            # hips pose-bone location (root bob / jump displacement) is part of the pose too
            rig.pb[HIPS].keyframe_insert("location", frame=gf)
            x, y = cd["loc_xy"][k]
            arm.location = (x, y, float(offsets[k]))
            arm.keyframe_insert("location", frame=gf)

            bloc, bscale, balpha = cd["blobs"][k]
            blob.location = bloc
            blob.scale = bscale
            blob_a.outputs[0].default_value = balpha
            blob.keyframe_insert("location", frame=gf)
            blob.keyframe_insert("scale", frame=gf)
            blob_a.outputs[0].keyframe_insert("default_value", frame=gf)
        print("keyed %s %d-%d" % (cd["clip_name"], s, s + len(frames) - 1), flush=True)

    # hard cuts for visibility and camera
    for vrm, obs in groups.items():
        for ob in obs:
            ad = ob.animation_data
            if ad and ad.action:
                set_constant(ad.action, ("hide_viewport", "hide_render"))
    if cam.animation_data and cam.animation_data.action:
        set_constant(cam.animation_data.action)

    sc["anime_clips"] = [dict(clip=c["clip_name"], en=c["en"], cn=c["cn"], vrm=c["vrm"],
                              start=c["start"], end=c["start"] + len(c["frames"]) - 1) for c in clips]

    # nice viewport state when the file is opened directly (the launcher re-applies it too)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D" and space.region_3d is not None:
                        space.shading.type = "MATERIAL"
                        space.overlay.show_overlays = False
                        space.region_3d.view_perspective = "CAMERA"

    # park at a representative pose: mid Cartwheel
    for cd in clips:
        if cd["clip_name"] == "Cartwheel":
            sc.frame_set(cd["start"] + len(cd["frames"]) // 2)
            break

    try:
        bpy.ops.file.pack_all()
    except Exception as ex:
        print("pack_all:", ex)
    os.makedirs(os.path.dirname(OUT_BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND, compress=True)
    print("saved", OUT_BLEND, os.path.getsize(OUT_BLEND), "bytes in %.1fs" % (time.time() - t_all))
    for cd in clips:
        print("  %-24s %-14s %4d-%4d" % (cd["clip_name"], cd["vrm"], cd["start"],
                                          cd["start"] + len(cd["frames"]) - 1))


if __name__ == "__main__":
    main()
