r"""
Compose the annotation layer for the real-model retarget demo.

Blender renders stay clean (no 3D text, no bind-pose hacks); everything the viewer
needs to read is drawn here with exact pixel geometry taken from
results/blender_real/<rig>/metrics.json -> "annot" (computed by world_to_camera_view, so the
z=0 tape row and the float arrow are physically accurate, not eyeballed).

Outputs:
  results/blender_real/<rig>/seq_annot/*.png        annotated sequence
  results/blender_real/<rig>/real_demo.mp4          30 fps H.264
  results/blender_real/<rig>/compare_sheet.png      2x2 key frames
  results/blender_real/<rig>/foot_contact.png       foot close-up: naive vs planted

Run: .venv\Scripts\python.exe scripts\compose_real_demo.py
"""
import json
import os
import re
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR = os.environ.get("CHAR", "Xbot.glb")
STEM = os.path.splitext(CHAR)[0].lower()
OUT = os.path.join(ROOT, "results", "blender_real", STEM)
SEQ = os.path.join(OUT, "seq")
ANN = os.path.join(OUT, "seq_annot")
os.makedirs(ANN, exist_ok=True)

FONT_CANDIDATES = [
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/seguisb.ttf",
]
FONT_CANDIDATES_REG = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
]

INK = (24, 30, 42)
MUTED = (92, 102, 120)
RED = (196, 42, 44)
GREEN = (16, 122, 78)
ACCENT = (36, 92, 168)


def load_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


F_TITLE = load_font(FONT_CANDIDATES, 30)
F_LABEL = load_font(FONT_CANDIDATES, 24)
F_SMALL = load_font(FONT_CANDIDATES_REG, 19)
F_TINY = load_font(FONT_CANDIDATES_REG, 16)
F_NUM = load_font(["C:/Windows/Fonts/arialbd.ttf"], 22)


def tw(dr, txt, font):
    box = dr.textbbox((0, 0), txt, font=font)
    return box[2] - box[0], box[3] - box[1]


def chip(dr, x, y, txt, font, fg, bg, pad=(10, 5), radius=6):
    w, h = tw(dr, txt, font)
    w += pad[0] * 2
    h += pad[1] * 2
    dr.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=bg)
    dr.text((x + pad[0], y + pad[1] - 2), txt, font=font, fill=fg)
    return w, h


def dashed_v(dr, x, y0, y1, color, width=3, dash=9, gap=7):
    y = y0
    while y < y1:
        dr.line([x, y, x, min(y + dash, y1)], fill=color, width=width)
        y += dash + gap


def arrow_v(dr, x, y_foot, y_ground, color):
    """Double-headed vertical arrow between foot and ground rows."""
    dashed_v(dr, x, y_foot + 8, y_ground - 8, color)
    # caps
    dr.polygon([(x, y_ground), (x - 8, y_ground - 12), (x + 8, y_ground - 12)], fill=color)
    dr.polygon([(x, y_foot), (x - 8, y_foot + 12), (x + 8, y_foot + 12)], fill=color)
    dr.line([x - 14, y_foot, x + 14, y_foot], fill=color, width=3)
    dr.line([x - 14, y_ground, x + 14, y_ground], fill=color, width=3)


def annotate(img, m, frame_idx):
    """Draw the annotation layer onto one rendered frame."""
    dr = ImageDraw.Draw(img, "RGBA")
    W, H = img.size
    A = m["annot"]
    a, b = A["z_to_py"]
    ground_py = b
    x_naive = A["x_px"]["naive"]
    x_full = A["x_px"]["full"]
    lows = m["per_frame_float_m"]
    z = lows[frame_idx]
    foot_py = a * z + b

    # --- z = 0 reference row ---------------------------------------------
    dr.line([0, ground_py, W, ground_py], fill=(*ACCENT, 90), width=2)
    lbl = "z = 0  ·  地面"
    w, h = tw(dr, lbl, F_TINY)
    dr.rounded_rectangle([W - w - 34, ground_py - h - 14, W - 14, ground_py - 4],
                         radius=5, fill=(255, 255, 255, 205))
    dr.text((W - w - 24, ground_py - h - 12), lbl, font=F_TINY, fill=ACCENT)

    # --- left: NAIVE -------------------------------------------------------
    ttl = "NAIVE  仅复制关节旋转"
    w, h = tw(dr, ttl, F_LABEL)
    chip(dr, 18, 26, ttl, F_LABEL, (255, 255, 255), (*RED, 235))
    sub = f"脚底悬空 {z * 100:.1f} cm"
    chip(dr, 18, 26 + h + 14, sub, F_SMALL, RED, (255, 255, 255, 235))

    ax = x_naive - 118
    arrow_v(dr, ax, foot_py, ground_py, (*RED, 235))
    gap_txt = f"{z * 100:.0f}"
    dr.text((ax - 26 - tw(dr, gap_txt, F_NUM)[0] // 2, (foot_py + ground_py) // 2 - 12),
            gap_txt, font=F_NUM, fill=RED)

    # --- right: FULL -------------------------------------------------------
    ttl = "FULL  含逐帧根节点接地"
    w, h = tw(dr, ttl, F_LABEL)
    chip(dr, W - w - 38, 26, ttl, F_LABEL, (255, 255, 255), (*GREEN, 235))
    sub = f"接触误差 {m['full_pipeline']['grounding_error_m'] * 1000:.1f} mm"
    w2, _ = tw(dr, sub, F_SMALL)
    chip(dr, W - w2 - 28, 26 + h + 14, sub, F_SMALL, GREEN, (255, 255, 255, 235))

    dr.ellipse([x_full - 6, ground_py - 26, x_full + 6, ground_py - 14], fill=GREEN)
    dr.line([x_full - 6, ground_py - 20, x_full, ground_py - 13], fill=GREEN, width=3)
    dr.line([x_full - 6, ground_py - 20, x_full + 9, ground_py - 26], fill=GREEN, width=3)

    # --- footer ------------------------------------------------------------
    prop = m["target"]["proportions"]
    mm = re.match(r"chibi: legs x([\d.]+), arms x([\d.]+), head x([\d.]+)", prop)
    if mm:
        prop = f"chibi 比例（腿 ×{mm.group(1)}，臂 ×{mm.group(2)}，头 ×{mm.group(3)}）"
    foot = (f"源：{m['source']['asset']} · Mixamo 标准骨架 · {m['source']['triangles']} 面 · "
            f"{m['source']['frames'][1] - m['source']['frames'][0] + 1} 帧行走动画"
            f"      目标：{prop}")
    w, h = tw(dr, foot, F_TINY)
    dr.rounded_rectangle([14, H - h - 20, 14 + w + 22, H - 8], radius=6, fill=(255, 255, 255, 200))
    dr.text((24, H - h - 17), foot, font=F_TINY, fill=MUTED)
    return img


def main():
    with open(os.path.join(OUT, "metrics.json"), encoding="utf8") as fp:
        m = json.load(fp)

    names = sorted(os.listdir(SEQ))
    print("frames:", len(names), "| font ok:", os.path.exists(FONT_CANDIDATES[0]))

    first = None
    for i, n in enumerate(names):
        img = Image.open(os.path.join(SEQ, n)).convert("RGB")
        if first is None:
            first = (img.width, img.height)
        annotate(img, m, i)
        img.save(os.path.join(ANN, n), optimize=False)

    # ---- contact sheet: 4 key frames ----
    picks = [0, len(names) // 3, 2 * len(names) // 3, len(names) - 2]
    cw, ch = first[0] // 2, first[1] // 2
    pad, band = 10, 54
    sheet = Image.new("RGB", (cw * 2 + pad * 3, ch * 2 + pad * 3 + band), (250, 251, 253))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad + 4, 14), "真实模型上的重定向对比 — 每格为同一 Walk 动作的不同相位", font=F_TITLE, fill=INK)
    for k, idx in enumerate(picks):
        im = Image.open(os.path.join(ANN, names[idx])).convert("RGB").resize((cw, ch), Image.LANCZOS)
        x = pad + (k % 2) * (cw + pad)
        y = band + pad + (k // 2) * (ch + pad)
        sheet.paste(im, (x, y))
        dr.rectangle([x, y, x + cw, y + ch], outline=(226, 231, 238), width=1)
    sheet_path = os.path.join(OUT, "compare_sheet.png")
    sheet.save(sheet_path)
    print("sheet", sheet.size)

    # ---- foot close-up pair ----
    fn = os.path.join(OUT, "foot_naive.png")
    ff = os.path.join(OUT, "foot_full.png")
    if os.path.exists(fn) and os.path.exists(ff):
        a = Image.open(fn).convert("RGB")
        b = Image.open(ff).convert("RGB")
        band = 92
        pair = Image.new("RGB", (a.width + b.width + 24, a.height + band), (250, 251, 253))
        pair.paste(a, (0, band))
        pair.paste(b, (a.width + 24, band))
        d2 = ImageDraw.Draw(pair)
        lo = m["naive"]["float_min_m"]
        d2.text((16, 16), "脚部特写", font=F_TITLE, fill=INK)
        d2.text((16, 56), f"左：脚底离地 {lo * 100:.0f} cm，无接触", font=F_SMALL, fill=RED)
        x2 = a.width + 40
        d2.text((x2, 56), f"右：最低脚部顶点贴 z=0，误差 {m['full_pipeline']['grounding_error_m'] * 1000:.1f} mm",
                font=F_SMALL, fill=GREEN)
        d2.line([a.width + 12, 0, a.width + 12, pair.height], fill=(226, 231, 238), width=2)
        pair.save(os.path.join(OUT, "foot_contact.png"))
        print("foot pair", pair.size)

    # ---- mp4 ----
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        mp4 = os.path.join(OUT, "real_demo.mp4")
        cmd = [ffmpeg, "-y", "-framerate", "30", "-i", os.path.join(ANN, "%04d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
               "-movflags", "+faststart", mp4]
        r = subprocess.run(cmd, capture_output=True, text=True)
        print("ffmpeg rc", r.returncode, os.path.getsize(mp4) if os.path.exists(mp4) else "-")
        if r.returncode:
            print(r.stderr[-500:])
    print("COMPOSE DONE")


if __name__ == "__main__":
    main()
