# -*- coding: utf-8 -*-
"""Re-render all Nailong shots on the fixed stage with the skin-level arm clearance.

Differences vs render_shots_fix.py:
* vscene podium top is now exactly z = 0 (was +0.035, which buried the feet) and the
  stage top carries a painted 0.25 m grid so root motion / foot slide is readable.
* Arm clearance is measured and solved on the skin (skin_clearance.py): deepest
  forearm/hand vertex that sits inside the body skin, greedy elbow/shoulder rotation
  with the smallest total angle (no capsule -> no "penguin arms").
* Every level of the ablation is rendered here (L0/L2/L3/L4 walk, L0/L4 run) so the
  whole comparison sits on the same stage, plus an overlay.json with per-frame foot
  pixel positions / stance anchors / floor gap for the composite overlays.

Usage (inside Blender):
    blender -b --factory-startup --python render_shots_v2.py -- [all|walk|run|reel|<clip>] [prev]
    prev -> 960x540 / 8 samples into shots_v2_prev/ + clear_v2_prev_metrics.json
"""
import json
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.isdir(os.path.join(os.path.dirname(_HERE), "assets")):  # repo: <framework>/demo/src
    _DEMO_DIR = os.path.dirname(_HERE)
    REPO = os.path.abspath(os.path.join(_DEMO_DIR, "..", ".."))
    WORK = os.path.join(_DEMO_DIR, "assets", "data")
    _REND = os.path.join(_DEMO_DIR, "assets", "renders")
else:
    REPO = r"D:\workbuddy-projects\2026-11-27-15-34-04\cg_project\framework"
    WORK = r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
    _REND = WORK
sys.path.insert(0, _HERE)
sys.path.insert(0, REPO)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from src.io.real_asset import Character  # noqa: E402
from src.retarget import real_pipeline as RP  # noqa: E402
from src.retarget import skin_clearance as SC  # noqa: E402
import vscene as VS  # noqa: E402
import render_shots as RS  # noqa: E402

SHOTS = os.path.join(_REND, "shots")
SHOTS_PREV = os.path.join(_REND, "shots_v2_prev")
WINDOW = RS.WINDOW
# Showreel set: Mixamo clips that fit the skin-level arm-clearance solver (raw forearm–hand
# clipping into the torso, cleanly solved: n5 -> 0, any-arm <= 3.2 mm), upright dance moves.
REELS = ("macarena", "robot", "salsa2", "wave", "arms")
MARGIN = 0.002
# optional per-clip reel window (frames), e.g. V2_REEL_WIN="macarena=73,wave=72"
REEL_WIN = {}
for _kv in os.environ.get("V2_REEL_WIN", "").split(","):
    if "=" in _kv:
        _k, _v = _kv.split("=", 1)
        REEL_WIN[_k.strip()] = int(_v)


def fresh(res, samples, fps=30):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = VS.setup_studio(res=res, samples=samples, look="Punchy", exposure=-0.02, env=0.5,
                            key=480, fill=130, rim=240, bg=(0.96, 0.95, 0.92, 1))
    scene.render.fps = fps
    scene.render.fps_base = 1.0
    cam = VS.add_camera("CAM_C", loc=(2.25, -4.75, 1.30), target=(0, 0, 0.98), lens=44)
    scene.camera = cam
    return scene


def clear_pngs(d):
    if os.path.isdir(d):
        for fn in os.listdir(d):
            if fn.endswith(".png"):
                os.remove(os.path.join(d, fn))


def to_norm_px(scene, p):
    """World point -> normalized frame coords [u, v] (0..1, v down)."""
    co = world_to_camera_view(scene, scene.camera, Vector(p))
    return [round(co.x, 5), round(1.0 - co.y, 5)]


def summarize(name, rows, frames_total):
    d_b = [r["distal_before"] for r in rows]
    d_a = [r["distal_after"] for r in rows]
    a_b = [r["any_before"] for r in rows]
    a_a = [r["any_after"] for r in rows]
    sh = [max(r["sh_L"], r["sh_R"]) for r in rows]
    el = [max(r["el_L"], r["el_R"]) for r in rows]
    tot = [r["sh_L"] + r["sh_R"] + r["el_L"] + r["el_R"] for r in rows]
    jit = [abs(tot[i] - tot[i - 1]) for i in range(1, len(tot))]
    s = {
        "clip": name, "frames": len(rows), "frames_total": frames_total,
        "distal_before": round(sum(d_b) / len(d_b), 4), "distal_after": round(sum(d_a) / len(d_a), 4),
        "distal_before_max": round(max(d_b), 4), "distal_after_max": round(max(d_a), 4),
        "any_before": round(sum(a_b) / len(a_b), 4), "any_after": round(sum(a_a) / len(a_a), 4),
        "any_before_max": round(max(a_b), 4), "any_after_max": round(max(a_a), 4),
        "n5_before": sum(r["n5_before"] for r in rows), "n5_after": sum(r["n5_after"] for r in rows),
        "frames_n5_after": sum(1 for r in rows if r["n5_after"] > 0),
        "ground_pen_max": round(max(r.get("ground_pen", 0.0) for r in rows), 4),
        "floor_before_max": round(max(r.get("floor_before", 0.0) for r in rows), 4),
        "floor_after_max": round(max(r.get("floor_after", 0.0) for r in rows), 4),
        "floor_deg_max": round(max(r.get("floor_deg", 0.0) for r in rows), 1),
        "floor_frames": sum(1 for r in rows if r.get("floor_before", 0.0) > 0.001),
        "floor_lift_max": round(max(r.get("floor_lift", 0.0) for r in rows), 4),
        "deg_sh_mean": round(sum(sh) / len(sh), 1), "deg_sh_max": round(max(sh), 1),
        "deg_el_mean": round(sum(el) / len(el), 1), "deg_el_max": round(max(el), 1),
        "deg_jump_max": round(max(jit), 1) if jit else 0.0,
        "frames_moved": sum(1 for v in tot if v > 0.01),
        "rows": rows,
    }
    print("[%s] forearm skin depth mean %.2f->%.2f mm (max %.1f->%.1f) | any arm mean %.2f->%.2f (max %.1f->%.1f) | "
          "n5 %d->%d (%d frames) | sh mean %.1f max %.1f | el mean %.1f max %.1f | jump %.1f | moved %d/%d | gpen %.4f | "
          "floor %d frames %.1f->%.1f mm deg %.1f lift %.1f" % (
              name, s["distal_before"] * 1000, s["distal_after"] * 1000, s["distal_before_max"] * 1000, s["distal_after_max"] * 1000,
              s["any_before"] * 1000, s["any_after"] * 1000, s["any_before_max"] * 1000, s["any_after_max"] * 1000,
              s["n5_before"], s["n5_after"], s["frames_n5_after"], s["deg_sh_mean"], s["deg_sh_max"],
              s["deg_el_mean"], s["deg_el_max"], s["deg_jump_max"], s["frames_moved"], len(rows),
              s["ground_pen_max"], s["floor_frames"], s["floor_before_max"] * 1000, s["floor_after_max"] * 1000,
              s["floor_deg_max"], s["floor_lift_max"] * 1000), flush=True)
    return s


def render_level(clip, level, out_root, res, samples, overlay):
    t0 = time.time()
    # 24 fps = the frame sampling of the official run_nailong.py metrics table, so the
    # numbers quoted on screen are measured on exactly the frames that are rendered.
    scene = fresh(res, samples, fps=24)
    ch = Character(VS.GLB_STD, clip, None, tag=f"{clip}_{level}")
    RS.paint_yellow(ch)
    frames = list(range(ch.fs, ch.fe + 1))
    out = os.path.join(out_root, f"{clip}_{level}")
    os.makedirs(out, exist_ok=True)
    clear_pngs(out)
    use_travel = level != "L0"
    use_lock = level in ("L3", "L4", "L5")
    use_ground = level in ("L4", "L5")
    use_clear = level == "L5"

    base, sL, sR, travel = RS.tracks(ch, frames)
    # Stage the travel around the podium centre: the recovered root motion is linear, so a
    # constant offset of -travel/2 (applied to every level, L0 included) keeps the whole
    # walk/run on the podium and inside the camera frame.  Poses and metrics unchanged.
    ox, oy = -0.5 * travel[-1][0], -0.5 * travel[-1][1]
    sk = SC.Skin(ch) if use_clear else None
    ch.set_frame(frames[0])
    bpy.context.view_layer.update()
    anchors = {"Left": None, "Right": None}
    rows, ovs = [], []
    for k, f in enumerate(frames):
        ch.set_frame(f)
        tx, ty = travel[k] if use_travel else (0.0, 0.0)
        ch.ctrl.location = (ox + tx, oy + ty, 0.0)
        bpy.context.view_layer.update()
        # overlay stance anchors (pre-lock foot position at the first frame of each stance)
        ov_anchor = {"Left": None, "Right": None}
        for side, mask in (("Left", sL), ("Right", sR)):
            if not mask[k]:
                anchors[side] = None
                continue
            if anchors[side] is None:
                p = ch.head_world(f"{side}Foot")
                anchors[side] = (p.x, p.y)
            ov_anchor[side] = anchors[side]
        if use_lock:
            targets = {s: anchors[s] for s in ("Left", "Right") if anchors[s] is not None}
            if targets:
                RP.apply_foot_lock(ch, targets, 1.0)
                bpy.context.view_layer.update()
        else:
            targets = {}
        if use_ground:
            # ctrl.z is 0 here, so -foot_min_z grounds the feet exactly
            ch.ctrl.location.z = -ch.stats()["foot_min_z"]
            bpy.context.view_layer.update()
        if use_clear:
            before = SC.clip_stats(ch, sk, build=True)
            mb = max(before["L"]["depth"], before["R"]["depth"])
            db = max(before["L"]["depth_distal"], before["R"]["depth_distal"])
            res_ = SC.clear_arms(ch, sk, margin=MARGIN)
            fl = RP.clear_floor(ch, sk, targets=targets, lock=1.0)
            SC.bake_pose(ch, f)
            # clear_floor leaves the lowest skin at z = 0 (sole hover = lifted_m)
            bpy.context.view_layer.update()
            after = SC.clip_stats(ch, sk, build=True)
            ma = max(after["L"]["depth"], after["R"]["depth"])
            da = max(after["L"]["depth_distal"], after["R"]["depth_distal"])
            rows.append({"f": k, "distal_before": db, "distal_after": da, "any_before": mb, "any_after": ma,
                         "n5_before": before["L"]["n5"] + before["R"]["n5"],
                         "n5_after": after["L"]["n5"] + after["R"]["n5"],
                         "sh_L": res_["Left"]["deg_shoulder"], "sh_R": res_["Right"]["deg_shoulder"],
                         "el_L": res_["Left"]["deg_elbow"], "el_R": res_["Right"]["deg_elbow"],
                         "floor_before": fl["before_m"], "floor_after": fl["after_m"],
                         "floor_deg": fl["deg_max"], "floor_iters": fl["iters"],
                         "floor_lift": fl.get("lifted_m", 0.0),
                         "ground_pen": max(0.0, -ch.stats()["min_z"])})
        elif use_lock:
            SC.bake_pose(ch, f)
            bpy.context.view_layer.update()
        ov = {"k": k, "lz": round(ch.stats()["foot_min_z"], 4),
              "st": [bool(sL[k]), bool(sR[k])],
              "hp": to_norm_px(scene, ch.head_world("Spine2")),
              "lf": to_norm_px(scene, ch.head_world("LeftFoot")),
              "rf": to_norm_px(scene, ch.head_world("RightFoot")),
              "aL": to_norm_px(scene, (anchors["Left"][0], anchors["Left"][1], 0.0)) if anchors["Left"] else None,
              "aR": to_norm_px(scene, (anchors["Right"][0], anchors["Right"][1], 0.0)) if anchors["Right"] else None,
              "fl": to_norm_px(scene, (ch.head_world("LeftFoot").x, ch.head_world("LeftFoot").y, 0.0)),
              "fr": to_norm_px(scene, (ch.head_world("RightFoot").x, ch.head_world("RightFoot").y, 0.0))}
        ovs.append(ov)
        RS.snap(scene, out, k)
    overlay[clip + "_" + level] = {"frames": ovs}
    if not use_clear:
        print(f"[{clip} {level}] {len(frames)}f in {time.time()-t0:.1f}s", flush=True)
        return None
    return summarize(f"{clip}_{level}", rows, len(frames))


def render_reel(clip, out_root, res, samples):
    t0 = time.time()
    scene = fresh(res, samples)
    ch = Character(VS.GLB_REEL, clip, None, tag="reel_" + clip)
    RS.paint_yellow(ch)
    frames = list(range(ch.fs, ch.fe + 1))
    win_n = REEL_WIN.get(clip, WINDOW)
    if len(frames) <= win_n:
        start, n = 0, len(frames)
    else:
        e = RS.bone_energy(ch, frames)
        start = max(range(0, len(frames) - win_n), key=lambda s: sum(e[s + 1:s + win_n]))
        n = win_n
    win = frames[start:start + n]
    out = os.path.join(out_root, "reel_" + clip)
    os.makedirs(out, exist_ok=True)
    clear_pngs(out)

    # raw pass: recentre anchor + per-frame lift from the *raw* clip
    base = []
    for f in win:
        ch.set_frame(f)
        bpy.context.view_layer.update()
        st = ch.stats()
        h = ch.head_world("Hips")
        base.append((h.x, h.y, st["min_z"]))
    cx = sum(b[0] for b in base) / len(base)
    cy = sum(b[1] for b in base) / len(base)
    sk = SC.Skin(ch)
    zs, rows = [], []
    for k, f in enumerate(win):
        ch.set_frame(f)
        hx, hy, mz = base[k]
        dz = max(0.0, -mz)
        ch.ctrl.location = (-cx, -cy, dz)
        bpy.context.view_layer.update()
        before = SC.clip_stats(ch, sk, build=True)
        mb = max(before["L"]["depth"], before["R"]["depth"])
        db = max(before["L"]["depth_distal"], before["R"]["depth_distal"])
        res_ = SC.clear_arms(ch, sk, margin=MARGIN)
        SC.bake_pose(ch, f)
        st = ch.stats()
        dz2 = max(0.0, -st["min_z"])
        if dz2 > dz:
            ch.ctrl.location.z = dz + dz2
            bpy.context.view_layer.update()
        after = SC.clip_stats(ch, sk, build=True)
        ma = max(after["L"]["depth"], after["R"]["depth"])
        da = max(after["L"]["depth_distal"], after["R"]["depth_distal"])
        zs.append(dz)
        rows.append({"f": k, "distal_before": db, "distal_after": da, "any_before": mb, "any_after": ma,
                     "n5_before": before["L"]["n5"] + before["R"]["n5"],
                     "n5_after": after["L"]["n5"] + after["R"]["n5"],
                     "sh_L": res_["Left"]["deg_shoulder"], "sh_R": res_["Right"]["deg_shoulder"],
                     "el_L": res_["Left"]["deg_elbow"], "el_R": res_["Right"]["deg_elbow"],
                     "ground_pen": max(0.0, -ch.stats()["min_z"])})
        RS.snap(scene, out, k)
    meta = {"clip": clip, "total_frames": len(frames), "window_start": win[0], "window_end": win[-1],
            "frames": n, "recentre": [round(-cx, 3), round(-cy, 3)],
            "lift_min": round(min(zs), 3), "lift_max": round(max(zs), 3),
            "treatment": "raw+grounding+recentre+skin_arm_clearance"}
    with open(os.path.join(out, "meta.json"), "w", encoding="utf8") as fp:
        json.dump(meta, fp)
    print(f"[reel {clip}] {n}f window {win[0]}-{win[-1]} (of {len(frames)}) in {time.time()-t0:.1f}s", flush=True)
    return summarize("reel_" + clip, rows, len(frames))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["all"]
    prev = "prev" in args
    args = [a for a in args if a != "prev"]
    out_root = SHOTS_PREV if prev else SHOTS
    res, samples = ((960, 540), 8) if prev else ((1920, 1080), RS.S)
    os.makedirs(out_root, exist_ok=True)
    do = lambda k: ("all" in args) or (k in args)
    t0 = time.time()
    tag = os.environ.get("V2_JSON_TAG", "")
    if tag:
        mp = os.path.join(WORK, "clear_v2_%s_metrics.json" % tag)
        op = os.path.join(WORK, "overlay_v2_%s.json" % tag)
    else:
        mp = os.path.join(WORK, "clear_v2_prev_metrics.json" if prev else "clear_v2_metrics.json")
        op = os.path.join(WORK, "overlay_v2_prev.json" if prev else "overlay_v2.json")
    # merge with a previous partial run so that a walk/run-only rerun keeps the reels
    out = json.load(open(mp, encoding="utf8")) if os.path.exists(mp) else {}
    overlay = json.load(open(op, encoding="utf8")) if os.path.exists(op) else {}
    if do("walk") or do("all"):
        for lv in ("L0", "L2", "L3", "L4", "L5"):
            r = render_level("walk", lv, out_root, res, samples, overlay)
            if r is not None:
                out["walk_" + lv] = r
    if do("run") or do("all"):
        for lv in ("L0", "L4", "L5"):
            r = render_level("run", lv, out_root, res, samples, overlay)
            if r is not None:
                out["run_" + lv] = r
    for c in REELS:
        if do("reel") or do("all") or do(c):
            out["reel_" + c] = render_reel(c, out_root, res, samples)
    with open(mp, "w", encoding="utf8") as fp:
        json.dump(out, fp, indent=1)
    with open(op, "w", encoding="utf8") as fp:
        json.dump(overlay, fp)
    print("V2 SHOTS DONE %s  %.1fs -> %s" % ("(prev)" if prev else "", time.time() - t0, mp), flush=True)
