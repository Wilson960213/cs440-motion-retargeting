"""Render all Nailong video shots (1920x1080 PNG sequences) into _nailong_work/shots/.

Experiment group (centred studio camera, real pipeline levels):
  walk_L0 / walk_L2 / walk_L3 / walk_L4   (26 frames each)
  run_L0  / run_L4                         (19 frames each)
Showreel group (raw Mixamo clip on Nailong, best 2.6s window by bone motion):
  reel_capoeira / reel_boxing / reel_backflip / reel_hiphop / reel_breakdance
"""
import json
import os
import sys
import time

REPO = r"D:\workbuddy-projects\2026-11-27-15-34-04\cg_project\framework"
WORK = r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.isdir(os.path.join(os.path.dirname(_HERE), "assets")):  # repo: <framework>/demo/src
    _DEMO_DIR = os.path.dirname(_HERE)
    REPO = os.path.abspath(os.path.join(_DEMO_DIR, "..", ".."))
    WORK = os.path.join(_DEMO_DIR, "assets", "renders")
    _HERE = _DEMO_DIR
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from src.io.real_asset import Character  # noqa: E402
from src.retarget import real_pipeline as RP  # noqa: E402
import vscene as VS  # noqa: E402  (same folder)

SHOTS = os.path.join(WORK, "shots")
S = 20
WINDOW = 78  # 2.6 s @ 30 fps
with open(os.path.join(REPO, "config", "params.json"), encoding="utf8") as f:
    REAL = json.load(f)["real"]


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = VS.setup_studio(res=(1920, 1080), samples=S, look="Punchy", exposure=-0.02, env=0.5,
                            key=480, fill=130, rim=240, bg=(0.96, 0.95, 0.92, 1))
    cam = VS.add_camera("CAM_C", loc=(2.25, -4.75, 1.30), target=(0, 0, 0.98), lens=44)
    scene.camera = cam
    return scene


def paint_yellow(ch):
    mat = VS._mat("mat_nailong", (1.0, 0.62, 0.02), 0.42, 0.0, 0.25)
    for ob in ch.meshes:
        ob.data.materials.clear()
        ob.data.materials.append(mat)


def snap(scene, outdir, idx):
    scene.render.filepath = os.path.join(outdir, "%05d.png" % idx)
    bpy.ops.render.render(write_still=True)


def tracks(ch, frames):
    base = []
    for f in frames:
        ch.set_frame(f)
        st = ch.stats()
        base.append({"min_z": st["min_z"], "foot_min_z": st["foot_min_z"], "max_z": st["max_z"],
                     "L": tuple(ch.head_world("LeftFoot")), "R": tuple(ch.head_world("RightFoot"))})
    height = max(b["max_z"] for b in base) - min(b["min_z"] for b in base)
    src, src_height = ch.source_tracks(frames)
    sc = REAL["stance"]
    stance_L, stance_R = RP.detect_stance(src["Left"], src["Right"], src_height,
                                          sc["velocity_threshold"], sc["height_threshold"])
    travel = RP.derive_root_motion([b["L"] for b in base], [b["R"] for b in base], stance_L, stance_R)
    return base, stance_L, stance_R, travel


def render_level(clip, level):
    t0 = time.time()
    scene = fresh()
    ch = Character(VS.GLB_STD, clip, None, tag=f"{clip}_{level}")
    paint_yellow(ch)
    frames = list(range(ch.fs, ch.fe + 1))
    out = os.path.join(SHOTS, f"{clip}_{level}")
    if level == "L0":
        for k, f in enumerate(frames):
            ch.set_frame(f)
            snap(scene, out, k)
        print(f"[{clip} {level}] {len(frames)}f in {time.time()-t0:.1f}s", flush=True)
        return
    base, sL, sR, travel = tracks(ch, frames)
    anchors = {"Left": None, "Right": None}
    for k, f in enumerate(frames):
        ch.set_frame(f)
        tx, ty = travel[k]
        ch.ctrl.location = (tx, ty, 0.0)
        bpy.context.view_layer.update()
        if level in ("L3", "L4"):
            targets = {}
            for side, mask in (("Left", sL), ("Right", sR)):
                if not mask[k]:
                    anchors[side] = None
                    continue
                if anchors[side] is None:
                    p = ch.head_world(f"{side}Foot")
                    anchors[side] = (p.x, p.y)
                targets[side] = anchors[side]
            if targets:
                RP.apply_foot_lock(ch, targets, 1.0)
        elif level == "L2":
            anchors = {"Left": None, "Right": None}
        if level == "L4":
            ch.ctrl.location.z = -ch.stats()["foot_min_z"]
            bpy.context.view_layer.update()
        snap(scene, out, k)
    print(f"[{clip} {level}] {len(frames)}f in {time.time()-t0:.1f}s", flush=True)


def bone_energy(ch, frames):
    names = ("Hips", "Head", "LeftFoot", "RightFoot", "LeftHand", "RightHand")
    pts = []
    for f in frames:
        ch.set_frame(f)
        bpy.context.view_layer.update()
        pts.append([ch.head_world(n) for n in names])
    e = [0.0]
    for i in range(1, len(pts)):
        e.append(sum((pts[i][j] - pts[i - 1][j]).length for j in range(len(names))))
    return e


def render_reel(clip):
    t0 = time.time()
    scene = fresh()
    ch = Character(VS.GLB_REEL, clip, None, tag="reel_" + clip)
    paint_yellow(ch)
    frames = list(range(ch.fs, ch.fe + 1))
    if len(frames) <= WINDOW:
        start = 0
        n = len(frames)
    else:
        e = bone_energy(ch, frames)
        best = max(range(0, len(frames) - WINDOW), key=lambda s: sum(e[s + 1:s + WINDOW]))
        start = best
        n = WINDOW
    win = frames[start:start + n]
    out = os.path.join(SHOTS, "reel_" + clip)

    # Showreel treatment: raw action clip, plus per-frame grounding (lift only when the
    # mesh sinks below z=0, so airborne frames stay airborne) and one static recentre
    # offset so the action stays inside the studio camera frame.
    base = []
    for f in win:
        ch.set_frame(f)
        bpy.context.view_layer.update()
        st = ch.stats()
        h = ch.head_world("Hips")
        base.append((h.x, h.y, st["min_z"]))
    cx = sum(b[0] for b in base) / len(base)
    cy = sum(b[1] for b in base) / len(base)
    zs = []
    for k, f in enumerate(win):
        ch.set_frame(f)
        hx, hy, mz = base[k]
        dz = max(0.0, -mz)
        zs.append(dz)
        ch.ctrl.location = (-cx, -cy, dz)
        bpy.context.view_layer.update()
        snap(scene, out, k)
    meta = {"clip": clip, "total_frames": len(frames), "window_start": win[0], "window_end": win[-1],
            "frames": n, "recentre": [round(-cx, 3), round(-cy, 3)],
            "lift_min": round(min(zs), 3), "lift_max": round(max(zs), 3), "treatment": "raw+grounding+recentre"}
    with open(os.path.join(out, "meta.json"), "w", encoding="utf8") as fp:
        json.dump(meta, fp)
    print(f"[reel {clip}] {n}f window {win[0]}-{win[-1]} (of {len(frames)}) in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    os.makedirs(SHOTS, exist_ok=True)
    t0 = time.time()
    which = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    do = lambda k: ("all" in which) or (k in which)
    if do("walk"):
        for lv in ("L0", "L2", "L3", "L4"):
            render_level("walk", lv)
    if do("run"):
        for lv in ("L0", "L4"):
            render_level("run", lv)
    if do("reel"):
        for c in ("capoeira", "boxing", "backflip", "hiphop", "breakdance"):
            render_reel(c)
    print("ALL SHOTS DONE %.1fs" % (time.time() - t0), flush=True)
