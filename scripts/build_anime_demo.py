r"""
Anime avatar motion showcase: VRoid avatars driven by Mixamo clips.

Pipeline per clip (no keyframes, every output frame is posed directly):
  1. import the VRoid .vrm (via a .glb copy) and build an AnimeRig
  2. apply the Mixamo world-delta pose (src/io/mixamo_glb.py)
  3. cancel horizontal root travel so the character stays on its mark
  4. contact-aware grounding: -foot_min_z on contact frames, interpolated
     across airborne gaps so jumps/flips keep their authored height
  5. per-clip framing from the measured mesh bounds, bright studio + blob shadow
  6. render clean 1280x720 frames (all text is composited afterwards)

Run: .venv\Scripts\python.exe scripts\build_anime_demo.py
Env: ONLY=Backflip,Salute  -> only those clips
     PREVIEW=1             -> pose + frame scan + NF stills, no sequence
"""
import json
import math
import os
import shutil
import sys
import time

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.io.anime_rig import AnimeRig, contact_offsets, import_vroid, leg_length  # noqa: E402
from src.io.mixamo_glb import MixamoClip  # noqa: E402

OUT = os.path.join(ROOT, "results", "blender_anime", "showcase")
os.makedirs(OUT, exist_ok=True)
RES = (1280, 720)
FPS = 30.0

# clip, avatar, t0, t1 (seconds), EN title, CN title
SHOW = [
    ("Salute", "AvatarSample_C", 0.00, 2.80, "SALUTE", "敬礼"),
    ("Cartwheel", "AvatarSample_A", 0.00, 2.80, "CARTWHEEL", "侧手翻"),
    ("Combo_Punch", "AvatarSample_C", 0.00, 2.40, "COMBO PUNCH", "连击拳"),
    ("Backflip", "AvatarSample_B", 0.00, 1.80, "BACKFLIP", "后空翻"),
    ("Drop_Kick", "AvatarSample_C", 0.00, 2.30, "DROP KICK", "腾空飞踢"),
    ("Macarena_Dance", "AvatarSample_A", 0.20, 4.60, "MACARENA", "玛卡瑞纳"),
    ("Breakdance_Footwork_3", "AvatarSample_B", 0.00, 1.40, "FOOTWORK", "地板步法"),
    ("Salsa_Dancing", "AvatarSample_B", 1.00, 5.00, "SALSA", "萨尔萨"),
    ("Breakdance_Uprock", "AvatarSample_C", 0.00, 1.80, "BBOY UPROCK", "街舞对决"),
    ("Capoeira", "AvatarSample_B", 4.00, 7.50, "CAPOEIRA", "卡波耶拉"),
    ("Cheering", "AvatarSample_A", 0.00, 1.80, "CHEERING", "应援"),
]


def resolve_clip(name):
    for d in ("mixamo_glb", "_candidates"):
        p = os.path.join(ROOT, "assets", "motions", d, name + ".glb")
        if os.path.exists(p):
            return p
    raise FileNotFoundError(name)


# --------------------------------------------------------------------------- scene
def make_mat(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    return m


def make_floor_mat():
    m = bpy.data.materials.new("mat_floor")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.75
    tex = nt.nodes.new("ShaderNodeTexChecker")
    tex.inputs["Scale"].default_value = 40.0
    tex.inputs["Color1"].default_value = (0.80, 0.83, 0.90, 1)
    tex.inputs["Color2"].default_value = (0.73, 0.77, 0.86, 1)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def make_backdrop_mat():
    """Unlit vertical gradient wall: light glow behind the character, deeper at the edges."""
    m = bpy.data.materials.new("mat_backdrop")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    # Generated Y: 0 = bottom of wall, 1 = top (wall spans z = -0.3 .. 6.3)
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.74, 0.80, 0.91, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0.60, 0.68, 0.84, 1)
    e = cr.elements.new(0.24)
    e.color = (0.93, 0.95, 0.99, 1)
    e2 = cr.elements.new(0.55)
    e2.color = (0.80, 0.85, 0.94, 1)
    nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def make_blob_mat():
    """Soft elliptical contact shadow: radial alpha texture * animatable value A."""
    N = 96
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    r = np.sqrt((xx / (N - 1) - 0.5) ** 2 + (yy / (N - 1) - 0.5) ** 2) * 2.0
    alpha = np.clip(1.0 - r, 0.0, 1.0) ** 1.5
    rgba = np.zeros((N, N, 4), dtype=np.float32)
    rgba[..., 0] = 0.05
    rgba[..., 1] = 0.07
    rgba[..., 2] = 0.13
    rgba[..., 3] = alpha
    img = bpy.data.images.new("blob_tex", N, N, alpha=True)
    img.pixels.foreach_set(rgba.ravel())
    img.update()

    m = bpy.data.materials.new("mat_blob")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "CLIP"
    val = nt.nodes.new("ShaderNodeValue")
    val.name = "BLOB_A"
    val.label = "BLOB_A"
    val.outputs[0].default_value = 0.55
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.use_clamp = True
    nt.links.new(tex.outputs["Alpha"], mul.inputs[0])
    nt.links.new(val.outputs[0], mul.inputs[1])
    em = nt.nodes.new("ShaderNodeBsdfDiffuse")
    em.inputs["Color"].default_value = (0.03, 0.04, 0.08, 1)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    elif hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    return m


def area_light(name, loc, target, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.size = size
    ob.data.color = color
    ob.data.use_shadow = True
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_scene():
    sc = bpy.context.scene
    r = sc.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y = RES
    r.resolution_percentage = 100
    r.fps = int(FPS)
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.45
    if hasattr(sc, "eevee"):
        sc.eevee.taa_render_samples = 16
        sc.eevee.use_shadows = True
        sc.eevee.use_raytracing = True

    w = bpy.data.worlds.new("W")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.42, 0.50, 0.68, 1)
    bg.inputs[1].default_value = 0.5

    # floor
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0))
    floor = bpy.context.object
    floor.name = "FLOOR"
    floor.data.materials.append(make_floor_mat())

    # backdrop (vertical gradient wall at y=+3.2, from z=-0.3 to z=6.3)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 3.2, 3.0))
    bk = bpy.context.object
    bk.name = "BACKDROP"
    bk.scale = (18, 6.6, 1)
    bk.rotation_euler = (math.radians(90), 0, 0)
    bk.data.materials.append(make_backdrop_mat())

    # blob shadow
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.004))
    blob = bpy.context.object
    blob.name = "BLOB"
    blob.rotation_euler = (0, 0, 0)
    blob.data.materials.append(make_blob_mat())
    if hasattr(blob, "visible_shadow"):
        blob.visible_shadow = False
    blob_a = blob.data.materials[0].node_tree.nodes["BLOB_A"]

    area_light("KEY", (2.0, -2.8, 3.4), (0, 0, 0.9), 260, 1.4)
    area_light("FILL", (-3.0, -2.2, 1.8), (0, 0, 0.8), 55, 4.0, (0.90, 0.94, 1.0))
    area_light("RIM", (-1.0, 2.6, 2.8), (0, 0, 1.1), 140, 1.6)

    bpy.ops.object.camera_add(location=(0.0, -5.0, 1.0))
    cam = bpy.context.object
    cam.name = "CAM"
    cam.data.lens = 50.0
    cam.data.sensor_width = 36.0
    sc.camera = cam
    return sc, cam, blob, blob_a


def place_camera(cam, z_lo, z_hi, w_lo, w_hi, elev_deg=5.0):
    """Frame the vertical span [z_lo, z_hi] (and stay wide enough for [w_lo, w_hi])."""
    zc = 0.5 * (z_lo + z_hi)
    xc = 0.5 * (w_lo + w_hi)
    need_h = max((z_hi - z_lo) * 1.10, (w_hi - w_lo) * 1.12 * RES[1] / RES[0])
    lens = cam.data.lens
    tan_h = (cam.data.sensor_width / 2.0) / lens
    half_v = tan_h * RES[1] / RES[0]          # tan(vfov/2)
    d = (need_h / 2.0) / half_v
    el = math.radians(elev_deg)
    cam.location = (xc, -d * math.cos(el), zc + d * math.sin(el))
    cam.rotation_euler = (Vector((xc, 0, zc)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    return d, need_h


# --------------------------------------------------------------------- measuring
def mesh_bounds(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    xmin = zmin = 1e9
    xmax = zmax = -1e9
    for ob in meshes:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        n = len(me.vertices)
        if n == 0:
            ev.to_mesh_clear()
            continue
        arr = np.empty(n * 3, dtype=np.float32)
        me.vertices.foreach_get("co", arr)
        pts = arr.reshape(n, 3)
        mw = np.array(ob.matrix_world, dtype=np.float32)
        wx = pts @ mw[:3, 0] + mw[0, 3]
        wz = pts @ mw[:3, 2] + mw[2, 3]
        xmin = min(xmin, float(wx.min()))
        xmax = max(xmax, float(wx.max()))
        zmin = min(zmin, float(wz.min()))
        zmax = max(zmax, float(wz.max()))
        ev.to_mesh_clear()
    return xmin, xmax, zmin, zmax


def render_clip(idx, entry, preview=False):
    clip_name, vrm, t0, t1, en, cn = entry
    tag = "%02d_%s" % (idx, clip_name)
    seq = os.path.join(OUT, "seq", tag)
    os.makedirs(seq, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc, cam, blob, blob_a = setup_scene()

    arm, meshes = import_vroid(os.path.join(ROOT, "assets", "rigs", "anime", vrm + ".vrm"),
                               os.path.join(OUT, "_work"))
    body = next(o for o in meshes if o.name.startswith("Body"))
    clip = MixamoClip(resolve_clip(clip_name), fps=FPS)
    hips_scale = leg_length(arm) / clip.leg_len if clip.leg_len else 1.0
    rig = AnimeRig(arm, body, clip, hips_scale=hips_scale)
    arm.rotation_mode = "XYZ"
    arm.rotation_euler = (0.0, 0.0, math.pi)

    n = clip.n_frames
    f_a = max(0, int(round(t0 * FPS)))
    f_b = min(n - 1, int(round(t1 * FPS)))
    frames = list(range(f_a, f_b + 1))

    def set_frame(f, z=0.0):
        rig.apply(f)
        bpy.context.view_layer.update()
        h = arm.pose.bones["J_Bip_C_Hips"].head
        arm.location = (h.x - h0.x, h.y - h0.y, z)
        bpy.context.view_layer.update()

    rig.apply(f_a)
    bpy.context.view_layer.update()
    h0 = arm.pose.bones["J_Bip_C_Hips"].head.copy()

    t_scan = time.time()
    e = []
    zmin_f, zmax_f, xmin_f, xmax_f = [], [], [], []
    foot_L = []
    for k, f in enumerate(frames):
        set_frame(f, 0.0)
        e.append(rig.foot_min_z())
        xmin, xmax, zmin, zmax = mesh_bounds(meshes)
        xmin_f.append(xmin); xmax_f.append(xmax); zmin_f.append(zmin); zmax_f.append(zmax)
        lf = arm.matrix_world @ arm.pose.bones["J_Bip_L_Foot"].head
        rf = arm.matrix_world @ arm.pose.bones["J_Bip_R_Foot"].head
        foot_L.append((lf, rf))

    offsets, contact = contact_offsets(e, contact_margin=0.06)
    # bounds with grounding offsets applied
    z_lo = float((np.array(zmin_f) + offsets).min())
    z_hi = float((np.array(zmax_f) + offsets).max())
    bx = [min(xmin_f), max(xmax_f)]
    d, need_h = place_camera(cam, z_lo, z_hi, bx[0], bx[1])
    e_base = float(np.percentile(e, 15))

    print("[%s] %s %s frames=%d (%.2f-%.2fs) hips_scale=%.3f leg=%.3f contact=%d/%d air_max=%.2f "
          "z=[%.2f,%.2f] x=[%.2f,%.2f] cam_d=%.2f vis_h=%.2f scan=%.1fs" % (
              tag, clip_name, vrm, len(frames), frames[0] / FPS, frames[-1] / FPS, hips_scale,
              clip.leg_len or 0, int(contact.sum()), len(contact), max(0.0, max(e) - e_base),
              z_lo, z_hi, bx[0], bx[1], d, need_h, time.time() - t_scan), flush=True)

    pick = [0, len(frames) // 2, len(frames) - 1] if preview else list(range(len(frames)))
    t_ren = time.time()
    for j, k in enumerate(pick):
        f = frames[k]
        set_frame(f, float(offsets[k]))
        # blob shadow: follow feet midpoint, widen with stance, fade with air height
        (lf, rf) = foot_L[k]
        mx, my = 0.5 * (lf.x + rf.x), 0.5 * (lf.y + rf.y)
        spread = math.hypot(lf.x - rf.x, lf.y - rf.y)
        air = max(0.0, e[k] - e_base)
        blob.location = (mx, my, 0.004)
        blob.scale = (0.46 + 0.62 * spread, 0.36 + 0.34 * spread, 1.0)
        blob_a.outputs[0].default_value = 0.62 * max(0.22, 1.0 - air / 0.9)

        if preview:
            sc.render.filepath = os.path.join(OUT, "preview_%s_%d.png" % (tag, j))
        else:
            sc.render.filepath = os.path.join(seq, "%04d.png" % k)
        bpy.ops.render.render(write_still=True)
    dt = time.time() - t_ren
    print("[%s] rendered %d frames in %.1fs (%.2fs/frame)" % (tag, len(pick), dt, dt / max(1, len(pick))), flush=True)

    return dict(idx=idx, clip=clip_name, vrm=vrm, en=en, cn=cn, dir=os.path.relpath(seq, OUT).replace(os.sep, "/"), frames=len(pick),
                hips_scale=round(hips_scale, 3), contact_frames=int(contact.sum()),
                t0=frames[0] / FPS, t1=frames[-1] / FPS)


def main():
    only = [s.strip() for s in os.environ.get("ONLY", "").split(",") if s.strip()]
    idx_env = os.environ.get("IDX", "").strip()      # parallel worker: render one clip only
    preview = os.environ.get("PREVIEW") == "1"
    if idx_env != "":
        idx = int(idx_env)
        info = render_clip(idx, SHOW[idx], preview=False)
        mdir = os.path.join(OUT, "meta")
        os.makedirs(mdir, exist_ok=True)
        with open(os.path.join(mdir, "meta_%02d.json" % idx), "w", encoding="utf8") as fp:
            json.dump(info, fp, ensure_ascii=False, indent=2)
        print("CLIP DONE", idx, SHOW[idx][0])
        return
    meta = []
    if preview:
        for idx, entry in enumerate(SHOW):
            if only and entry[0] not in only:
                continue
            render_clip(idx, entry, preview=True)
        print("PREVIEW DONE")
        return
    for idx, entry in enumerate(SHOW):
        if only and entry[0] not in only:
            continue
        meta.append(render_clip(idx, entry, preview=False))
        with open(os.path.join(OUT, "meta.json"), "w", encoding="utf8") as fp:
            json.dump(meta, fp, ensure_ascii=False, indent=2)
    print("ANIME DEMO DONE", len(meta), "clips")


if __name__ == "__main__":
    main()
