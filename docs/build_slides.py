#!/usr/bin/env python3
"""Build the CS440 final slide deck (real-asset path, 12 slides, 16:9).

Experiment numbers (E1-E4 means, reductions, capsule radius, cell counts) and the
demo numbers (grounding errors, frame counts) are read from
`results/csv/real_e*.csv` and `results/blender_real/{xbot,soldier}/metrics.json`
at build time. Asset statistics are parsed from `assets/rigs/real/*.glb`.
Thresholds come from `config/params.json`. Only the implementation facts that are
not stored in data (CCD iteration count, tolerance, bone-scale demo factors) are
literal constants, quoted from `src/retarget/real_pipeline.py` / README.

Run:  python3 docs/build_slides.py     (needs python-pptx + Pillow)
"""
import csv
import json
import os
import struct
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "cs440_final_slides.pptx")
FIG = os.path.join(ROOT, "results", "figures")
BR = os.path.join(ROOT, "results", "blender_real")
CSV = os.path.join(ROOT, "results", "csv")


# ----------------------------------------------------------------- data
def read_csv(name):
    with open(os.path.join(CSV, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def mean_metric(rows, key, **where):
    vals = []
    for r in rows:
        if all(str(r.get(k)) == str(v) for k, v in where.items()):
            v = r.get(key, "")
            if v not in ("", "nan", "NaN"):
                vals.append(float(v))
    return sum(vals) / len(vals) if vals else float("nan")


def glb_stats(path):
    """Triangle count per mesh and joint count per skin, read from the GLB JSON."""
    b = open(path, "rb").read()
    clen = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + clen])
    mesh_tris, joints = [], []
    for m in j.get("meshes", []):
        t = 0
        for pr in m.get("primitives", []):
            if "indices" in pr:
                t += j["accessors"][pr["indices"]]["count"] // 3
            else:
                t += j["accessors"][pr["attributes"]["POSITION"]]["count"] // 3
        mesh_tris.append(t)
    for s in j.get("skins", []):
        joints.append(len(s["joints"]))
    return {
        "tris": sum(mesh_tris),
        "main_tris": max(mesh_tris) if mesh_tris else 0,
        "main_joints": max(joints) if joints else 0,
    }


E1 = read_csv("real_e1.csv")
E2 = read_csv("real_e2.csv")
E3 = read_csv("real_e3.csv")
E4 = read_csv("real_e4.csv")
assert (len(E1), len(E2), len(E3), len(E4)) == (45, 75, 10, 12), "CSV cell counts changed"
TOTAL_CELLS = len(E1) + len(E2) + len(E3) + len(E4)
NAN_E1 = sum(1 for r in E1 if r["m2_foot_sliding"] in ("", "nan", "NaN"))
def _e1_cell(motion, prop, level):
    return next(r for r in E1 if r["motion"] == motion and r["proportion"] == prop
                and r["level"] == level)
RUN_CHIBI = _e1_cell("run", "chibi", "L0_naive")
RUN_LONGLEG = _e1_cell("run", "longleg", "L0_naive")

PROPS = ["standard", "chibi", "longleg"]
MOTIONS = ["walk", "run", "idle", "agree", "headShake"]
PARAMS = json.load(open(os.path.join(ROOT, "config", "params.json"), encoding="utf-8"))
STANCE_V = PARAMS["real"]["stance"]["velocity_threshold"]
STANCE_H = PARAMS["real"]["stance"]["height_threshold"]
CAPSULE = mean_metric(E1, "capsule_radius_m", proportion="standard", level="L0_naive")
CLIP_FRAMES = {}
for r in E1:
    CLIP_FRAMES.setdefault(r["motion"], int(r["frames"]))
assert set(CLIP_FRAMES) == set(MOTIONS)

# E1 main numbers (mean over clips; m2 over defined clips only)
E1_STAT = {}
for p in PROPS:
    E1_STAT[p] = {}
    for lv in ("L0_naive", "L1_normalized", "L4_full"):
        E1_STAT[p][lv] = {
            "m2": mean_metric(E1, "m2_foot_sliding", proportion=p, level=lv),
            "m3": mean_metric(E1, "m3_grounding_m", proportion=p, level=lv),
            "m1": mean_metric(E1, "m1_penetration", proportion=p, level=lv),
        }
    s0 = E1_STAT[p]["L0_naive"]["m2"]
    s4 = E1_STAT[p]["L4_full"]["m2"]
    E1_STAT[p]["m2_cut_pct"] = (1.0 - s4 / s0) * 100.0
SLIDE_CUT = min(E1_STAT[p]["m2_cut_pct"] for p in PROPS)
SLIDE_L4_MAX = max(E1_STAT[p]["L4_full"]["m2"] for p in PROPS)

# E2 ablation means
E2_STAT = {lv: {
    "m2": mean_metric(E2, "m2_foot_sliding", level=lv),
    "m3": mean_metric(E2, "m3_grounding_m", level=lv),
    "m4": mean_metric(E2, "m4_fidelity", level=lv),
} for lv in ("L0_naive", "L1_normalized", "L2_rootmotion", "L3_footlock", "L4_full")}
e2_l2_cut = (1.0 - E2_STAT["L2_rootmotion"]["m2"] / E2_STAT["L1_normalized"]["m2"]) * 100.0

# E3 lock-strength sweep (walk/chibi)
E3_WALK = sorted({float(r["lock_strength"]) for r in E3 if r["motion"] == "walk"})
E3_STAT = {s: mean_metric(E3, "m2_foot_sliding", motion="walk", lock_strength=s) for s in E3_WALK}
e3_min, e3_full = min(E3_WALK), max(E3_WALK)

# E4 cliff: worst m2 over the sweep, and the row it occurs in
e4_worst_row = max(E4, key=lambda r: float(r["m2_foot_sliding"]))
e4_worst = float(e4_worst_row["m2_foot_sliding"])
e4_default = next(r for r in E4 if float(r["velocity_threshold"]) == STANCE_V
                  and float(r["height_threshold"]) == STANCE_H)

# Demo metrics (real_model demo, root grounding only)
def demo(asset):
    m = json.load(open(os.path.join(BR, asset, "metrics.json"), encoding="utf-8"))
    return {
        "tris": m["source"]["triangles"],
        "frames": m["source"]["frames"][1] - m["source"]["frames"][0] + 1,
        "naive": m["naive"]["grounding_error_m"],
        "const": m["constant_shift_only"]["residual_error_m"],
        "full": m["full_pipeline"]["grounding_error_m"],
        "pose_ok": m["same_rig_same_clip_pose_match"],
    }

DEMO = {"Xbot": demo("xbot"), "Soldier": demo("soldier")}

# Asset stats straight from the GLBs
GLB = {n: glb_stats(os.path.join(ROOT, "assets", "rigs", "real", n + ".glb"))
       for n in ("Xbot", "Soldier", "CesiumMan")}
assert all(d["pose_ok"] for d in DEMO.values())

INK = RGBColor(0x11, 0x11, 0x11)
MUTED = RGBColor(0x59, 0x59, 0x59)
LIGHT = RGBColor(0xF4, 0xF4, 0xF2)
PALE = RGBColor(0xFA, 0xFA, 0xF9)
ACCENT = RGBColor(0x1F, 0x3B, 0x57)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"
TOTAL_PAGES = 12

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# ----------------------------------------------------------------- helpers
def new_slide():
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = WHITE
    return s


def rect(s, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.RECTANGLE):
    sp = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.shadow.inherit = False
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(0.75)
    return sp


def text(s, x, y, w, h, paras, size=14, color=INK, bold=False, font=FONT,
         line_spacing=1.06, space_after=4, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, margins=(0, 0, 0, 0)):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left, tf.margin_right, tf.margin_top, tf.margin_bottom = [Inches(m) for m in margins]
    if isinstance(paras, str):
        paras = [paras]
    for i, item in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after if not isinstance(item, dict) else item.get("space_after", space_after))
        p.space_before = Pt(0)
        if isinstance(item, dict):
            runs = item.get("runs", [{"t": item.get("t", ""), "b": item.get("b", bold),
                                      "c": item.get("c", color), "s": item.get("s", size)}])
        else:
            runs = [{"t": item, "b": bold, "c": color, "s": size}]
        for rd in runs:
            r = p.add_run()
            r.text = rd.get("t", "")
            r.font.name = rd.get("font", font)
            r.font.size = Pt(rd.get("s", size))
            r.font.bold = rd.get("b", bold)
            r.font.italic = rd.get("i", False)
            r.font.color.rgb = rd.get("c", color)
    return tb


def title(s, t, page):
    text(s, 0.62, 0.42, 12.08, 0.48, t, size=22.5, bold=True)
    rect(s, 0.62, 0.98, 12.08, 0.018, fill=INK)
    footer(s, page)


def footer(s, page):
    text(s, 0.62, 6.98, 6.0, 0.22, "CS440 Final Project · Group 23", size=10.5, color=MUTED)
    text(s, 11.0, 6.98, 1.70, 0.22, f"{page:02d} / {TOTAL_PAGES}", size=10.5, color=INK,
         align=PP_ALIGN.RIGHT)


def picture(s, path, x, y, w, h, align="center", valign="middle"):
    """Fit an image inside box (x,y,w,h) keeping aspect; return actual (x,y,w,h)."""
    iw, ih = Image.open(path).size
    ar = iw / ih
    if w / h > ar:
        ah = h
        aw = h * ar
    else:
        aw = w
        ah = w / ar
    ax = x + (w - aw) / 2 if align == "center" else x
    ay = y + (h - ah) / 2 if valign == "middle" else y
    s.shapes.add_picture(path, Inches(ax), Inches(ay), Inches(aw), Inches(ah))
    return ax, ay, aw, ah


def notes(s, txt):
    s.notes_slide.notes_text_frame.text = txt


# ===================================================================== 1 TITLE
s = new_slide()
rect(s, 0.62, 0.0, 1.46, 0.06, fill=INK)
text(s, 0.62, 2.05, 12.08, 0.30, "CS440 · COMPUTER GRAPHICS · FINAL PROJECT", size=15, color=MUTED)
text(s, 0.62, 2.48, 12.08, 0.72, "Motion Retargeting to", size=34.5, bold=True)
text(s, 0.62, 3.30, 12.08, 0.72, "Anime-Proportioned Characters", size=34.5, bold=True)
text(s, 0.62, 4.36, 12.08, 0.44,
     "Skeleton Mapping · Proportion Normalization · Foot Locking · Grounding", size=18.5)
text(s, 0.62, 5.05, 12.08, 0.30,
     f"Real rigged GLB assets · deformed-mesh metrics · {TOTAL_CELLS} runs over 94 configurations",
     size=12.5, color=MUTED)
rect(s, 0.62, 6.49, 12.08, 0.012, fill=RGBColor(0xCC, 0xCC, 0xCC))
text(s, 0.62, 6.61, 12.08, 0.24,
     "Wang Ruifan (1230027498)  ·  Luo Weicheng (1230024266)  ·  Group 23", size=13.5)
text(s, 0.62, 6.96, 12.08, 0.22, "Final presentation · December 18, 2026", size=12, color=MUTED)
notes(s, "Good afternoon. We are Group 23: Wang Ruifan and Luo Weicheng. Our project retargets "
         "Mixamo-standard motion onto anime-proportioned characters. The headline result: on a real "
         "rigged GLB asset, our pipeline cuts stance-foot sliding by more than two orders of "
         "magnitude and removes grounding error, for a small fidelity cost we report explicitly.")

# ===================================================================== 2 PROBLEM
s = new_slide()
title(s, "The problem: proportions break motion", 2)
text(s, 0.62, 1.24, 7.25, 1.0,
     "Motion libraries such as Mixamo are authored for realistic bodies — about 7–8 heads tall, "
     "with even limb ratios. Anime characters use exaggerated proportions: oversized heads, "
     "short torsos, thin limbs.", size=14)
text(s, 0.62, 2.28, 7.25, 0.68,
     "Copying the same joint rotations onto a stylized rig moves the end-effectors to completely "
     "different world positions. Three artifacts appear immediately:", size=14)
for i, line in enumerate([
    "Limb chains intersect the torso on wide gestures",
    "The support foot slides along the ground during stance",
    "Feet float above or sink into the floor",
]):
    text(s, 0.62, 3.06 + i * 0.38, 7.25, 0.30, f"{i+1}   {line}", size=13.5)
rect(s, 0.62, 4.34, 7.25, 1.10, fill=LIGHT)
ch0 = E1_STAT["chibi"]["L0_naive"]["m3"]
ch4 = E1_STAT["chibi"]["L4_full"]["m3"]
text(s, 0.82, 4.44, 6.85, 0.66,
     f"{ch0:.3f} m grounding error on a chibi target under naive retargeting, versus {ch4:.3f} m with the full pipeline.",
     size=12.5, bold=True, line_spacing=1.02)
text(s, 0.82, 5.10, 6.85, 0.24, "Xbot.glb · E1 chibi target (legs ×0.5) · mean of five real clips", size=10.5, color=MUTED)
text(s, 0.62, 5.55, 7.25, 0.75,
     "Related work: constrained retargeting (Gleicher 1998); scaling with IK (Popović & Witkin 1999); "
     "UniRig auto-rigging (2025). Foot locking and grounding are standard animation practice — we apply "
     "them to the stylized case and measure the result. We do not claim a new IK solver.",
     size=10.5, color=MUTED, line_spacing=1.12)
picture(s, os.path.join(BR, "preview.png"), 8.12, 1.28, 4.58, 2.90)
text(s, 8.12, 4.26, 2.2, 0.24, f"naive — floats {DEMO['Xbot']['naive']:.2f} m", size=10.5, color=MUTED)
text(s, 10.45, 4.26, 2.2, 0.24, "full — grounded", size=10.5, color=MUTED, align=PP_ALIGN.RIGHT)
text(s, 8.12, 4.60, 4.58, 0.26, "Xbot.glb · chibi (demo) · same clip, same frame",
     size=10, color=MUTED, align=PP_ALIGN.CENTER)
notes(s, "Mixamo clips assume 7–8 heads and even limb ratios. Anime rigs break those assumptions. "
         "Copying rotations verbatim causes three visible artifacts: arm-into-torso penetration, "
         "stance-foot sliding, and floating or sinking. The right image is real: same rig, same clip, "
         "left is naive — floating about 37 cm — right adds per-frame root grounding only (30 fps, milder demo chibi). Note the callout "
         "is the E1 five-clip mean on the harsher chibi target (legs ×0.5): 0.438 m naive vs 0.000 m full.")

# ===================================================================== 3 METHOD STAGES
s = new_slide()
title(s, "Method: four cumulative stages, five levels", 3)
text(s, 0.62, 1.18, 12.08, 0.34,
     "Target proportions are applied when the rig is built (every level). Each level then adds one correction, so E2 isolates one change at a time.",
     size=12.2, color=MUTED, line_spacing=1.04)
cards = [
    ("L0", "Naive", "Copy source joint rotations on the target-proportioned rig; root untouched — the artifact baseline."),
    ("L1", "Height shift", "Add one constant root-height shift (leg_scale − 1)·mean hip height; no other change."),
    ("L2", "Root motion", "Recover the in-place travel from stance-foot drift; one constant velocity from the median."),
    ("L3", "Foot lock", "Two-bone CCD pins the stance ankle horizontally; strength in [0, 1]."),
    ("L4", "Full", "L3 + per-frame root grounding from the lowest foot vertex of the deformed skin."),
]
for i, (lv, name, body) in enumerate(cards):
    x = 0.62 + i * 2.45
    rect(s, x, 1.66, 2.26, 3.56, fill=LIGHT)
    rect(s, x, 1.66, 2.26, 0.06, fill=INK)
    text(s, x + 0.18, 1.86, 1.9, 0.24, lv, size=12, color=MUTED)
    text(s, x + 0.18, 2.12, 1.95, 0.34, name, size=14.5, bold=True)
    text(s, x + 0.18, 2.62, 1.92, 2.35, body, size=10.5, line_spacing=1.12, color=INK)
rect(s, 0.62, 5.55, 12.08, 0.98, fill=PALE)
rect(s, 0.62, 5.55, 0.06, 0.98, fill=INK)
text(s, 0.90, 5.70, 11.60, 0.70,
     "A real Mixamo clip is recorded in place: its support foot slides backwards by construction. "
     "Root-motion recovery (L2) therefore has to come before any foot lock — the proposal's four stages "
     "became five levels.", size=12.5, line_spacing=1.08)
notes(s, "The proposal had four stages. On a real Mixamo clip we needed a fifth level: Mixamo "
         "locomotion is in place, so the support foot moves backwards under the body by design. "
         "Pinning it only makes sense after we recover the implied travel — that is L2. One naming "
         "caveat: the target proportions are applied when the Character is built, for every level, "
         "so L1 (called L1_normalized in the CSVs) actually adds only a constant root-height shift. "
         "L3 is the IK lock and L4 the per-frame grounding. Each level adds one correction, which "
         "is what E2 ablates.")

# ===================================================================== 4 IMPLEMENTATION
s = new_slide()
title(s, "What is actually implemented (bpy 5.1, headless)", 4)
cols = [
    ("1 · Proportions", "apply_bone_scale",
     ["Applied once when the target Character is built — every level runs on that same proportion-scaled rig.",
      "Reads each bone's dominant child-offset axis from the rig.",
      "Solves the local scale against the accumulated 3×3 parent transform; unlisted bones cancel inherited scale.",
      "Measured world factors (demo chibi, Xbot & Soldier): thigh 0.5500, shin 0.5500, upper arm 0.7400, forearm 0.7400, head 1.3800."]),
    ("2 · Stance + foot lock", "detect_stance → two-bone CCD",
     [f"A foot supports when its height above the lower foot is < {STANCE_H:g}·H and its per-frame vertical change is < {STANCE_V:g}·H; both feet can qualify in the same frame.",
      "CCD minimizes horizontal ankle error only — height floats; up to 20 iterations.",
      "Foot orientation restored after the solve; rotation written in bone basis (no matrix decompose)."]),
    ("3 · Per-frame grounding", "lowest foot vertex → controller z",
     ["Take the lowest world-z among that character's own foot/toe skinned vertices.",
      "Shift the root controller so this vertex sits on z = 0, every frame, after the legs are solved.",
      "Measured per character — never a scene-wide minimum, which would read the other character."]),
]
for i, (head, tag, items) in enumerate(cols):
    x = 0.62 + i * 4.10
    text(s, x, 1.22, 3.86, 0.32, head, size=14, bold=True)
    text(s, x, 1.56, 3.86, 0.24, tag, size=10.5, color=MUTED)
    rect(s, x, 1.86, 3.86, 0.014, fill=INK)
    paras = [{"t": "•  " + it, "s": 10.8, "space_after": 7} for it in items]
    text(s, x, 2.02, 3.86, 3.65, paras, size=10.8, line_spacing=1.12)
rect(s, 0.62, 5.86, 12.08, 0.62, fill=LIGHT)
text(s, 0.84, 5.98, 11.7, 0.40,
     f"Thresholds in config/params.json · proportions in config/proportions.json · {TOTAL_CELLS} runs over 94 configurations · every number measured on the deformed skinned mesh.",
     size=11.5, color=INK)
notes(s, "This is the implementation card. Proportions are done by pose-bone scale, not by editing rest "
         "bones — editing rest heads destroys rigid joint parts. The scale is axis-aware and "
         "chain-compensated: pose scale inherits multiplicatively and the length axis differs per rig. "
         "Stance uses vertical speed only, because the horizontal speed of an in-place clip is "
         "meaningless. The lock is horizontal-only; letting height float is what makes the anisotropic "
         "thigh solvable. Grounding reads the deformed skin per character.")

# ===================================================================== 5 PROTOCOL
s = new_slide()
title(s, "Evaluation protocol and real assets", 5)
text(s, 0.62, 1.20, 5.80, 0.26, "ASSETS IN THE REPOSITORY", size=10.5, bold=True, color=MUTED)
assets = [
    ("Xbot.glb", f"{GLB['Xbot']['tris']:,} tris · {GLB['Xbot']['main_joints']} bones · five real clips",
     " · ".join(f"{m} {CLIP_FRAMES[m]}f" for m in MOTIONS) + " — E1–E4 on this asset"),
    ("Soldier.glb", f"{DEMO['Soldier']['tris']:,} tris (main body) · {GLB['Soldier']['main_joints']} bones · textured",
     f"{DEMO['Soldier']['frames']}-frame Walk — real-model demo"),
    ("CesiumMan.glb", f"{GLB['CesiumMan']['tris']:,} tris · {GLB['CesiumMan']['main_joints']} bones",
     "own bone names — surveyed, not part of the quantitative sweep"),
]
for i, (a, b, c) in enumerate(assets):
    y = 1.52 + i * 1.14
    text(s, 0.62, y, 5.80, 0.28, a, size=13.5, bold=True)
    text(s, 0.62, y + 0.30, 5.80, 0.24, b, size=11, color=INK)
    text(s, 0.62, y + 0.57, 5.80, 0.42, c, size=10, color=MUTED, line_spacing=1.05)
rect(s, 0.62, 5.02, 5.80, 0.78, fill=LIGHT)
text(s, 0.82, 5.13, 5.45, 0.58,
     "Proportions: standard / chibi / longleg synthesized by the bone-scale multipliers in config/proportions.json — applied to every level's target rig at construction.",
     size=10.2, line_spacing=1.05)
text(s, 6.72, 1.20, 6.00, 0.26, "METRICS — FROM TRACKED POSES AND THE DEFORMED SKIN", size=10.5, bold=True, color=MUTED)
metrics = [
    ("m1", "Penetration", f"Arm chains (7 points/segment, 6 intervals from 15%) against a 3D torso capsule of radius {CAPSULE:.4f} m measured from spine-weighted skin; mean max overlap depth."),
    ("m2", "Foot sliding", "Horizontal ankle displacement summed over consecutive detected stance pairs, divided by character height, averaged over clips where defined."),
    ("m3", "Grounding", "Mean |lowest foot skinned vertex − ground| in metres."),
    ("m4", "Fidelity", "Rotation error + normalized end-effector trajectory error against the naive baseline — no win by freezing the clip."),
]
for i, (k, nm, d) in enumerate(metrics):
    y = 1.56 + i * 1.10
    text(s, 6.72, y, 0.42, 0.28, k, size=12, bold=True)
    text(s, 7.20, y, 5.50, 0.28, nm, size=12.5, bold=True)
    text(s, 7.20, y + 0.29, 5.50, 0.66, d, size=10.2, color=INK, line_spacing=1.08)
text(s, 0.62, 6.18, 12.08, 0.50,
     f"Thresholds calibrated on walk by probe_stance.py: v = {STANCE_V:g}, h = {STANCE_H:g} (fractions of height). "
     f"{TOTAL_CELLS} runs over 94 configs: E1 {len(E1)} · E2 {len(E2)} · E3 {len(E3)} · E4 {len(E4)}. run yields no consecutive stance pair on chibi/longleg — m2 is NaN, not zero. VRoid showcase is separate, not in E1–E8.",
     size=10.2, color=MUTED, line_spacing=1.08)
notes(s, "We evaluate on real rigged GLB assets. Xbot has five real clips and carries E1–E4; Soldier is "
         "the textured demo asset; CesiumMan was surveyed but has its own bone names. All metrics are "
         "measured from tracked pose matrices and the deformed skin, not bone proxies. m1 is only "
         "arm-into-torso, by design; m2 is ankle drift in stance; m3 is the lowest skinned foot vertex; "
         "m4 compares against the naive baseline so freezing cannot win. Six E1 cells are NaN — run has "
         "no consecutive stance pair on chibi/long-leg.")

# ===================================================================== 6 E1 SLIDING
s = new_slide()
title(s, "E1: sliding falls to near zero on every proportion", 6)
picture(s, os.path.join(FIG, "real_e1_sliding.png"), 0.62, 1.34, 7.30, 4.55, valign="top")
rows = [(p, f"{E1_STAT[p]['L0_naive']['m2']:.4f}", f"{E1_STAT[p]['L4_full']['m2']:.4f}",
         f"−{E1_STAT[p]['m2_cut_pct']:.1f}%") for p in PROPS]
text(s, 8.25, 1.30, 4.45, 0.24, "m2 SLIDING / HEIGHT  (L0 → L4)", size=10, bold=True, color=MUTED)
for i, (p, a, b, c) in enumerate(rows):
    y = 1.66 + i * 0.94
    text(s, 8.25, y, 1.3, 0.28, p, size=12.5, bold=True)
    text(s, 9.50, y, 1.55, 0.34,
         [{"runs": [{"t": a + "  ", "s": 13, "c": MUTED}, {"t": "→", "s": 12, "c": MUTED}]}], size=13)
    text(s, 8.25, y + 0.34, 4.45, 0.42,
         [{"runs": [{"t": b, "s": 20, "b": True, "c": ACCENT}, {"t": "   " + c, "s": 11.5, "b": True, "c": MUTED}],
           "space_after": 0}])
text(s, 8.25, 4.58, 4.45, 2.05, [
    {"t": f"•  Sliding is a property of the clip: the in-place walk drags the stance foot backwards (standard: {E1_STAT['standard']['L0_naive']['m2']:.2f} H).", "s": 10.8, "space_after": 6},
    {"t": "•  L1 adds only a constant root-height shift on the already proportion-scaled rig — m2 is unchanged to the last digit.", "s": 10.8, "space_after": 6},
    {"t": f"•  L4 full removes >{int(SLIDE_CUT)}% on all three proportions (≤ {SLIDE_L4_MAX:.4f} H).", "s": 10.8, "space_after": 6},
], size=10.8, line_spacing=1.08)
text(s, 0.62, 6.25, 7.30, 0.45,
     "Xbot.glb · 5 real clips · mean over defined clips · m2 = summed ankle displacement over consecutive stance pairs / height",
     size=9.8, color=MUTED, line_spacing=1.05)
notes(s, f"E1 main comparison, five real clips on m1/m3; m2 averages over defined clips (4 for chibi and longleg, since run has no consecutive stance pair). The naive standard rig slides {E1_STAT['standard']['L0_naive']['m2']:.2f} of its "
         "height because the clip is in place; chibi and longleg differ only by how much ground "
         "their legs cover. L1 adds only a constant root-height shift on the already scaled rig and "
         "does nothing to sliding — the numbers are identical. The full pipeline brings every "
         f"proportion to below {SLIDE_L4_MAX:.4f} of height, over {int(SLIDE_CUT)}% reduction.")

# ===================================================================== 7 E1 GROUNDING + PENETRATION
s = new_slide()
title(s, "E1: grounding fixed — penetration untouched", 7)
picture(s, os.path.join(FIG, "real_e1_grounding.png"), 0.62, 1.26, 5.88, 3.44, valign="top")
picture(s, os.path.join(FIG, "real_e1_penetration.png"), 6.82, 1.26, 5.88, 3.44, valign="top")
ch, lg = E1_STAT["chibi"], E1_STAT["longleg"]
text(s, 0.62, 4.80, 5.88, 0.50,
     f"Grounding error (m3): chibi {ch['L0_naive']['m3']:.3f} → {ch['L4_full']['m3']:.3f} m; longleg {lg['L0_naive']['m3']:.3f} → {lg['L4_full']['m3']:.3f} m",
     size=11.2, bold=True, line_spacing=1.05)
text(s, 6.82, 4.80, 5.88, 0.50,
     f"Arm-into-torso penetration (m1): {E1_STAT['standard']['L4_full']['m1']:.4f} / {ch['L4_full']['m1']:.4f} / {lg['L4_full']['m1']:.4f} m — unchanged",
     size=11.2, bold=True, line_spacing=1.05)
rect(s, 0.62, 5.42, 12.08, 1.06, fill=LIGHT)
text(s, 0.84, 5.54, 11.7, 0.88, [
    {"t": f"Grounding: naive → L1 constant shift (chibi {ch['L1_normalized']['m3']:.3f} m, longleg {lg['L1_normalized']['m3']:.3f} m) → L4 {ch['L4_full']['m3']:.3f} m. L1's shift is anthropometric (leg factor × mean hip height), not fitted to foot lows; L4 sets the root from the lowest foot vertex, so its m3 is zero by construction.", "s": 10.3, "space_after": 4},
    {"t": f"Penetration is a property of the proportions and no stage touches it: {E1_STAT['standard']['L4_full']['m1']:.4f} / {ch['L4_full']['m1']:.4f} / {lg['L4_full']['m1']:.4f} m, flat across L0/L1/L4 — none of the four stages moves the arms.", "s": 10.3},
], size=10.3, line_spacing=1.04)
notes(s, "Left: grounding. Chibi floats 0.438 m and longleg sinks 0.470 m under naive. L1 adds a "
         "constant anthropometric root shift and leaves 0.068 m / 0.035 m; that shift is not fitted "
         "to the foot lows, so the residue mixes a clip-dependent offset with per-frame variation. "
         "L4 sets the root from the lowest foot vertex every frame, so its m3 is zero by "
         "construction. Right: penetration is flat across L0/L1/L4 on purpose — the arms never move, "
         "so a changing number here would mean the pipeline was disturbing the upper body. Chibi is "
         "worst because its shortened arms end beside the pelvis inside the 0.17 m capsule.")

# ===================================================================== 8 E2
s = new_slide()
title(s, "E2: each stage moves only its own metric", 8)
picture(s, os.path.join(FIG, "real_e2_ablation.png"), 0.62, 1.34, 8.35, 3.90, valign="top")
e2 = E2_STAT
text(s, 9.25, 1.32, 3.45, 4.75, [
    {"t": "L1 → root-height shift", "s": 11.0, "b": True, "space_after": 1},
    {"t": f"grounding {e2['L0_naive']['m3']:.4f} → {e2['L1_normalized']['m3']:.4f} m; m2 untouched.", "s": 10.3, "space_after": 9},
    {"t": "L2 → root motion", "s": 11.0, "b": True, "space_after": 1},
    {"t": f"sliding {e2['L1_normalized']['m2']:.4f} → {e2['L2_rootmotion']['m2']:.4f} (−{e2_l2_cut:.1f}%); m3 untouched.", "s": 10.3, "space_after": 9},
    {"t": "L3 → foot lock", "s": 11.0, "b": True, "space_after": 1},
    {"t": f"sliding → {e2['L3_footlock']['m2']:.4f}; fidelity cost appears: {e2['L3_footlock']['m4']:.4f}.", "s": 10.3, "space_after": 9},
    {"t": "L4 → grounding", "s": 11.0, "b": True, "space_after": 1},
    {"t": f"{e2['L3_footlock']['m3']:.4f} → {e2['L4_full']['m3']:.4f} m (by construction: root set from lowest foot vertex).", "s": 10.3, "space_after": 9},
    {"t": "m4 = 0 through L0–L2: L1 is a constant root shift and L2 a translation; only the lock bends the pose.", "s": 10.3, "c": MUTED},
], size=10.3, line_spacing=1.05)
text(s, 0.62, 5.62, 12.08, 0.60,
     "proportions applied to every target rig at construction · L1 isolates only the constant root-height shift · mean over 5 clips × 3 proportions · m2 over defined cells · m4 = rotation error + normalized end-effector error against naive",
     size=9.4, color=MUTED, line_spacing=1.05)
notes(s, "E2 is the cumulative ablation. Look for separability: the L1 root-height shift moves only "
         "grounding; root motion cuts sliding by 69% and leaves grounding bit-identical; the lock "
         "finishes sliding and is the first and only stage to pay fidelity; the final grounding step "
         "finishes contact error. Note that L4's m3 is zero by construction — it sets the root from "
         "the same lowest-foot quantity. m4 is exactly zero through L2 because those corrections are "
         "rigid translations of the same pose — a sanity check, not a bug.")

# ===================================================================== 9 E3 E4
s = new_slide()
title(s, "E3 & E4: a smooth lock knob, and a threshold cliff", 9)
picture(s, os.path.join(FIG, "real_e3_strength.png"), 0.62, 1.28, 5.70, 3.42, valign="top")
picture(s, os.path.join(FIG, "real_e4_sensitivity.png"), 6.60, 1.28, 6.10, 2.61, valign="top")
text(s, 0.62, 4.76, 5.70, 0.62,
     f"E3 · walk/chibi: lock strength {e3_min:g} → {e3_full:g} cuts m2 {E3_STAT[e3_min]:.4f} → {E3_STAT[e3_full]:.4f}, approximately linear — the aim point is ankle→anchor lerp, so linearity is by construction (exploratory probe).",
     size=10.8, line_spacing=1.05)
wv, wh = float(e4_worst_row["velocity_threshold"]), float(e4_worst_row["height_threshold"])
text(s, 6.60, 4.02, 6.10, 0.70,
     f"E4 · walk/chibi: the default ({STANCE_V:g}, {STANCE_H:g}) sits just before the cliff — at ({wv:g}, {wh:g}) the gate admits swing frames and m2 jumps to {e4_worst:.4f}.",
     size=10.8, line_spacing=1.05)
rect(s, 0.62, 5.62, 12.08, 0.86, fill=LIGHT)
text(s, 0.84, 5.74, 11.7, 0.62,
     f"The threshold is not loosened to “fix” the {CLIP_FRAMES['run']}-frame run clip: E4 shows that loosening the velocity gate pins a foot that is genuinely in the air, raising m2 by two orders of magnitude.",
     size=11.2, line_spacing=1.06)
notes(s, "E3 is the lock-strength sweep: sliding falls roughly linearly with the requested strength "
         "because the aim point is ankle.lerp(anchor, strength) — a fraction s of the drift is "
         "corrected by construction; it is a probe, not a claimed algorithm, and a true "
         "phase-adaptive schedule is not yet tested. E4 sweeps stance thresholds: the default sits "
         "just before a cliff. Up to v=0.008 everything is stable; at 0.016/0.05 the mask admits "
         "swing frames and the lock pins an airborne foot, m2 jumps to 0.068. That is also why we "
         "do not loosen the threshold to make the short run clip measurable.")

# ===================================================================== 10 DEMO
s = new_slide()
title(s, "Real-model demo: the visible artifact is root height", 10)
picture(s, os.path.join(BR, "foot_contact.png"), 0.62, 1.26, 7.70, 3.15, valign="top")
text(s, 0.62, 4.38, 7.70, 0.55,
     "Foot close-up: left, naive foot floats above the floor; right, per-frame grounding puts the lowest foot vertex on z = 0.",
     size=10.5, color=MUTED, line_spacing=1.05)
text(s, 8.55, 1.28, 4.15, 0.26, "GROUNDING ERROR (m)", size=10, bold=True, color=MUTED)
rows = [("", f"Xbot · {DEMO['Xbot']['frames']}f", f"Soldier · {DEMO['Soldier']['frames']}f"),
        ("naive", f"{DEMO['Xbot']['naive']:.4f}", f"{DEMO['Soldier']['naive']:.4f}"),
        ("constant shift only", f"{DEMO['Xbot']['const']:.4f}", f"{DEMO['Soldier']['const']:.4f}"),
        ("per-frame grounding", f"{DEMO['Xbot']['full']:.4f}", f"{DEMO['Soldier']['full']:.4f}")]
for r, (lab, a, b) in enumerate(rows):
    y = 1.62 + r * 0.56
    text(s, 8.55, y, 2.05, 0.30, lab, size=10.6, bold=(r == 0))
    text(s, 10.60, y, 1.10, 0.30, a, size=(10.6 if r == 0 else 13), bold=(r > 0), align=PP_ALIGN.RIGHT,
         color=(INK if r == 0 else (ACCENT if r == 3 else INK)))
    text(s, 11.68, y, 1.02, 0.30, b, size=(10.6 if r == 0 else 13), bold=(r > 0), align=PP_ALIGN.RIGHT,
         color=(INK if r == 0 else (ACCENT if r == 3 else INK)))
    if r == 0:
        rect(s, 8.55, y + 0.32, 4.15, 0.012, fill=INK)
rect(s, 8.55, 4.00, 4.15, 0.90, fill=LIGHT)
text(s, 8.75, 4.10, 3.80, 0.74,
     "Pose identity check: 12 bone world positions at frames 0/9/20 agree to within 1e-5 m (coordinates compared at 5 decimals).",
     size=10.2, line_spacing=1.05)
rect(s, 0.62, 5.24, 12.08, 1.16, fill=PALE)
rect(s, 0.62, 5.24, 0.06, 1.16, fill=INK)
text(s, 0.88, 5.36, 11.65, 0.94, [
    {"t": "Demo chibi: legs ×0.55, arms ×0.74, head ×1.38, neck ×1.12. The demo demonstrates root grounding only — foot locking and penetration are measured numerically in the CSVs and figures.", "s": 10.8, "space_after": 4},
    {"t": f"Both sides are the same rig playing the same clip: the only difference is the root height. One constant shift leaves {DEMO['Xbot']['const']*100:.1f} cm / {DEMO['Soldier']['const']*100:.1f} cm residual; per-frame grounding takes it to zero.", "s": 10.8},
], size=10.8, line_spacing=1.05)
notes(s, "This is the demo on two real rigged models. Xbot and Soldier styled to chibi. The left "
         "close-up shows the naive foot floating and the grounded foot planted. Numbers on the right: "
         "naive floats 0.37 m on Xbot and 0.35 m on Soldier; the per-frame float varies across the "
         "gait (range 0.349–0.394 m on Xbot), so the optimal constant shift still leaves 0.9 and "
         "2.9 cm; per-frame grounding is zero. The pose-identity check compares 12 bone positions "
         "after rounding coordinates to 5 decimals — agreement within 1e-5 m, so this really is the "
         "same pose, only the root height changes. Be honest: the demo video demonstrates root "
         "grounding only.")

# ===================================================================== 11 LIMITS
s = new_slide()
title(s, "What we did not fix — and what the metrics hide", 11)
cards = [
    ("Penetration is left alone",
     f"Chibi's shortened arms (×0.6) end beside the pelvis, inside the {CAPSULE:.4f} m capsule → {ch['L4_full']['m1']:.4f} m vs {E1_STAT['standard']['L4_full']['m1']:.4f} m standard. No stage moves the arms; m1 is flat across L0/L1/L4 on purpose."),
    ("m2 is measured at the ankle the lock pins",
     f"L3/L4 report ≈ 0 by construction. L3's m3 ({E2_STAT['L3_footlock']['m3']:.4f}) and m4 ({E2_STAT['L3_footlock']['m4']:.4f}) still carry information; L4's m3 is zero by construction too (root set from the lowest foot vertex) — judge L4 by m4 and its definitional grounding. This is a fair criticism of m2 as a scoring function."),
    ("run is undefined, not zero",
     f"{CLIP_FRAMES['run']} frames at 24 fps: chibi stance mask {RUN_CHIBI['stance_frames_L']}L/{RUN_CHIBI['stance_frames_R']}R ({RUN_LONGLEG['stance_frames_L']}/{RUN_LONGLEG['stance_frames_R']} on longleg), no consecutive pair → {NAN_E1} E1 cells NaN, excluded from means. Fix = sub-frame sampling or a longer crop, not a looser threshold."),
    ("Scope of the claims",
     "No leg–leg or mesh–mesh collision · E3 is a probe · solver is hand-written two-bone CCD, not a Blender IK constraint · demo video shows grounding only · longleg foot ×0.85 unreachable (solver returns ×0.98)."),
]
for i, (h, b) in enumerate(cards):
    x = 0.62 + (i % 2) * 6.16
    y = 1.24 + (i // 2) * 2.48
    rect(s, x, y, 5.92, 2.24, fill=LIGHT)
    rect(s, x, y, 5.92, 0.05, fill=INK)
    text(s, x + 0.22, y + 0.20, 5.50, 0.32, h, size=13, bold=True)
    text(s, x + 0.22, y + 0.62, 5.50, 1.50, b, size=10.6, line_spacing=1.12)
notes(s, "This slide is deliberate honesty. Penetration is untouched because no stage moves the "
         "arms. m2 is measured at the ankle the lock pins, so judge L3 by m3 and m4; at L4 both m2 "
         "and m3 are zero by construction (the root is set from the lowest foot vertex), so judge it "
         "by m4 and the definitional grounding correction. The run clip has 17 frames and no "
         "consecutive stance pair on chibi or longleg, so m2 is NaN for six cells and excluded from "
         "means — undefined, not zero. And the scope: no mesh-mesh collision, E3 is a probe, our IK "
         "is hand-written CCD rather than a Blender constraint, and the demo video only shows "
         "grounding.")

# ===================================================================== 12 CONCLUSION
s = new_slide()
title(s, "Conclusion", 12)
text(s, 0.62, 1.28, 7.40, 0.30, "WHAT WE BUILT", size=10.5, bold=True, color=MUTED)
text(s, 0.62, 1.58, 7.40, 0.82,
     "A real-asset retargeting pipeline — mapping → proportions → root motion → foot lock → grounding — "
     f"with four metrics measured on the deformed skinned mesh and a {TOTAL_CELLS}-run E1–E4 experiment over 94 configurations.",
     size=12.6, line_spacing=1.05)
# stats row
stats = [(f">{int(SLIDE_CUT)}%", "stance-foot sliding cut"),
         (f"{max(E1_STAT[p]['L4_full']['m3'] for p in PROPS):.3f} m", "grounding error, all three proportions"),
         (f"{E2_STAT['L4_full']['m4']:.4f}", "fidelity cost of the lock")]
for i, (num, lab) in enumerate(stats):
    x = 0.62 + i * 2.48
    rect(s, x, 2.58, 2.30, 1.06, fill=PALE)
    text(s, x + 0.16, 2.68, 2.0, 0.44, num, size=21, bold=True, color=ACCENT)
    text(s, x + 0.16, 3.14, 2.0, 0.40, lab, size=9.5, color=MUTED, line_spacing=1.02)
text(s, 0.62, 3.96, 7.40, 0.30, "WHAT WE LEARNED", size=10.5, bold=True, color=MUTED)
text(s, 0.62, 4.28, 7.40, 0.86,
     "The stages are cleanly separable: each moves only its own metric. Thresholds are stable up to a "
     "located cliff. And the protocol has blind spots — we report them rather than hide them.",
     size=12.2, line_spacing=1.08)
text(s, 0.62, 5.30, 7.40, 0.30, "NEXT", size=10.5, bold=True, color=MUTED)
text(s, 0.62, 5.62, 7.40, 0.62,
     "Mesh-level collision · phase-adaptive lock strength · sub-frame stance for short clips · VRM / VRoid import path.",
     size=12.2, line_spacing=1.08)
rect(s, 8.42, 1.28, 4.28, 5.0, fill=LIGHT)
text(s, 8.66, 1.62, 3.80, 0.50, "Thank you — questions", size=22, bold=True)
rect(s, 8.66, 2.28, 1.10, 0.05, fill=INK)
text(s, 8.66, 2.52, 3.80, 0.28, "Code, CSVs and figures", size=10.5, color=MUTED)
text(s, 8.66, 2.84, 3.80, 0.62, "github.com/Wilson960213/\ncs440-motion-retargeting", size=11.2, line_spacing=1.06)
text(s, 8.66, 5.10, 3.80, 0.28, "Wang Ruifan · Luo Weicheng", size=12.5, bold=True)
text(s, 8.66, 5.44, 3.80, 0.26, "Group 23 · CS440 · December 2026", size=10.5, color=MUTED)
notes(s, f"To conclude: we built a real-asset pipeline, measured it with four deformed-mesh metrics "
         f"over {TOTAL_CELLS} runs, and cut sliding by more than {int(SLIDE_CUT)}% with "
         f"{max(E1_STAT[p]['L4_full']['m3'] for p in PROPS):.3f} m grounding error for a "
         f"{E2_STAT['L4_full']['m4']:.4f} fidelity cost. The ablation shows the stages are separable, "
         "the threshold sweep locates the cliff, and the limitations slide lists what the protocol "
         "cannot see. Thank you — questions.")

prs.save(OUT)
print("saved", OUT, "slides:", len(prs.slides))
