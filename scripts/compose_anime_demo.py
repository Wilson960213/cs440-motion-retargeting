r"""
Compose the anime showcase: title cards + per-clip labels over the clean Blender
frames rendered by build_anime_demo.py -> anime_demo.mp4 (+ contact sheet).

Overlay (PIL, 1280x720 @30 fps):
  top-left   pill "MOTION RETARGETING · MIXAMO → VROID"
  top-right  "03 / 11" clip counter
  bottom-l   EN action title + CN name, accent rule, meta line
  bottom     thin progress bar (whole reel)
  opening / closing cards, 5-frame white fade at every clip start

Run: .venv\Scripts\python.exe scripts\compose_anime_demo.py
"""
import glob
import json
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOW = os.path.join(ROOT, "results", "blender_anime", "showcase")
FINAL = os.path.join(SHOW, "_final_frames")
OUT_MP4 = os.path.join(ROOT, "results", "blender_anime", "anime_demo.mp4")
OUT_SHEET = os.path.join(ROOT, "results", "blender_anime", "anime_contact_sheet.png")
W, H, FPS = 1280, 720, 30

INK = (24, 32, 48)
MUTED = (92, 104, 124)
ACCENT = (44, 102, 196)
WHITE = (255, 255, 255)


def _font(paths, size):
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


F_BOLD = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguisb.ttf"]
F_SEMI = ["C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/arialbd.ttf"]
F_CN = ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/msyh.ttc"]
F_CN_REG = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/msyhbd.ttc"]

F_H1 = _font(F_BOLD, 46)
F_CN1 = _font(F_CN, 30)
F_PILL = _font(F_SEMI, 16)
F_META = _font(F_SEMI, 16)
F_META_CN = _font(F_CN_REG, 15)
F_TITLE = _font(F_BOLD, 80)
F_SUB = _font(F_CN, 34)
F_DETAIL = _font(F_SEMI, 20)
F_DETAIL_CN = _font(F_CN_REG, 19)
F_SHEET_T = _font(F_BOLD, 28)
F_SHEET_L = _font(F_CN_REG, 18)


def tracked_w(dr, text, font, tracking=0.0):
    if not text:
        return 0
    return sum(dr.textlength(c, font=font) for c in text) + tracking * (len(text) - 1)


def draw_tracked(dr, xy, text, font, fill, tracking=0.0):
    x, y = xy
    for ch in text:
        dr.text((x, y), ch, font=font, fill=fill)
        x += dr.textlength(ch, font=font) + tracking
    return x


def pill_layer(size, xy, text, font, fg=INK, bg=(255, 255, 255, 205), pad=(14, 7), radius=17,
               right=None, tracking=1.2, dot=None):
    """Draw one rounded pill on a transparent overlay; returns overlay width used."""
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    tw = tracked_w(dr, text, font, tracking)
    bbox = dr.textbbox((0, 0), text, font=font)
    th = bbox[3] - bbox[1]
    w = tw + pad[0] * 2 + (16 if dot else 0)
    h = th + pad[1] * 2 + 2
    x = xy[0] if right is None else xy[0] - w
    y = xy[1]
    dr.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=bg,
                         outline=(40, 60, 100, 26), width=1)
    tx = x + pad[0]
    if dot:
        cy = y + h / 2
        dr.ellipse([tx, cy - 4, tx + 8, cy + 4], fill=ACCENT + (255,))
        tx += 16
    draw_tracked(dr, (tx, y + pad[1] - bbox[1] + 1), text, font, fg, tracking)
    return layer


def light_bg():
    """Soft vertical gradient used by title cards."""
    g = Image.new("RGB", (W, H))
    px = g.load()
    top = (247, 249, 253)
    bot = (219, 228, 244)
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    # subtle vertical accent band + soft glow circle
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    dr.ellipse([W - 470, -260, W + 260, 470], fill=(255, 255, 255, 60))
    dr.rectangle([0, 0, 14, H], fill=ACCENT + (255,))
    return Image.alpha_composite(g.convert("RGBA"), ov)


def title_card(kind, total_clips):
    base = light_bg()
    if kind == "open":
        l1 = "ANIME MOTION"
        l2 = "RETARGETING"
        sub = "Mixamo 动作  →  VRoid 动漫角色"
        detail = "11 clips  ·  3 avatars  ·  0 hand-keyed frames"
        cn_note = "世界空间旋转增量重定向  ·  腿长比例缩放  ·  接触感知逐帧接地"
    else:
        l1 = "11 CLIPS · 3 AVATARS"
        l2 = "0 HAND-KEYED FRAMES"
        sub = "全部动作由 Mixamo 片段直接驱动"
        detail = "CS440  ·  Group 23  ·  Motion Retargeting to Anime-Proportioned Characters"
        cn_note = "重定向：旋转增量 + 腿长缩放  ·  接地：接触帧贴地 / 腾空帧保留弹跳"
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    # top-left tag
    tag = "CS440 · MOTION RETARGETING  ·  MIXAMO → VROID"
    dr.rounded_rectangle([58, 40, 58 + tracked_w(dr, tag, F_PILL, 1.2) + 28, 74], radius=17,
                         fill=(255, 255, 255, 190), outline=(40, 60, 100, 26))
    draw_tracked(dr, (72, 49), tag, F_PILL, INK, 1.2)

    y = 196 if kind == "open" else 188
    dr.text((64, y), l1, font=F_TITLE, fill=INK)
    dr.text((64, y + 94), l2, font=F_TITLE, fill=ACCENT)
    dr.rectangle([66, y + 206, 66 + 86, y + 213], fill=INK)
    dr.text((64, y + 236), sub, font=F_SUB, fill=INK)
    dr.text((66, y + 308), detail, font=F_DETAIL, fill=MUTED)
    dr.text((66, y + 342), cn_note, font=F_DETAIL_CN, fill=MUTED)
    if kind == "close":
        dr.text((66, H - 64), "retarget  src/io/mixamo_glb.py · anime_rig.py  →  render  scripts/build_anime_demo.py",
                font=F_META, fill=(120, 132, 152))
    base = Image.alpha_composite(base, ov)
    return base.convert("RGB")


def frame_overlay(clip_no, total, meta):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    # top-left tag
    tag = "MOTION RETARGETING  ·  MIXAMO → VROID"
    tw = tracked_w(dr, tag, F_PILL, 1.2)
    dr.rounded_rectangle([26, 22, 26 + tw + 44, 56], radius=17, fill=(255, 255, 255, 200),
                         outline=(40, 60, 100, 24), width=1)
    dr.ellipse([40, 35, 48, 43], fill=ACCENT + (255,))
    draw_tracked(dr, (56, 31), tag, F_PILL, INK, 1.2)

    # top-right counter
    cnt = "%02d / %02d" % (clip_no, total)
    cw = tracked_w(dr, cnt, F_PILL, 1.0)
    dr.rounded_rectangle([W - 26 - cw - 30, 22, W - 26, 56], radius=17, fill=(255, 255, 255, 200),
                         outline=(40, 60, 100, 24), width=1)
    draw_tracked(dr, (W - 26 - cw - 15, 31), cnt, F_PILL, INK, 1.0)

    # bottom-left block
    y0 = H - 150
    # soft white gradient plate behind text for readability over light floor
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    for i in range(170):
        a = int(150 * (i / 169.0) ** 1.5)
        pd.line([0, H - 170 + i, W, H - 170 + i], fill=(248, 250, 253, a))
    ov = Image.alpha_composite(ov, plate)
    dr = ImageDraw.Draw(ov)

    en = meta["en"]
    cn = meta["cn"]
    dr.text((32, y0), en, font=F_H1, fill=INK)
    ew = dr.textlength(en, font=F_H1)
    dr.text((32 + ew + 20, y0 + 13), cn, font=F_CN1, fill=ACCENT)
    dr.rectangle([34, y0 + 64, 34 + 46, y0 + 69], fill=ACCENT + (255,))

    avatar = meta["vrm"].replace("AvatarSample_", "Avatar ")
    line = "clip %s  ·  %s  ·  %d frames  ·  contact-aware grounding ON" % (
        meta["clip"], avatar, meta["frames"])
    dr.text((34, y0 + 80), line, font=F_META, fill=MUTED)
    return ov


def main():
    shards = sorted(glob.glob(os.path.join(SHOW, "meta", "meta_*.json")))
    if shards:
        meta = []
        for sp in shards:
            with open(sp, encoding="utf8") as fp:
                meta.append(json.load(fp))
        meta.sort(key=lambda m: m["idx"])
    else:
        with open(os.path.join(SHOW, "meta.json"), encoding="utf8") as fp:
            meta = json.load(fp)
    total = len(meta)
    if os.path.isdir(FINAL):
        shutil.rmtree(FINAL)
    os.makedirs(FINAL)

    # collect frame plan first (needed for global progress bar)
    clips = []
    for m in meta:
        clip_dir = os.path.join(SHOW, m["dir"])
        names = sorted(glob.glob(os.path.join(clip_dir, "*.png")))
        if len(names) != m["frames"]:
            raise RuntimeError(f"Expected {m['frames']} frames in {clip_dir}, found {len(names)}. Rebuild the sequence.")
        clips.append(names)
    n_open, n_close = 48, 48
    total_frames = n_open + sum(len(c) for c in clips) + n_close
    print("clips", total, "clip frames", sum(len(c) for c in clips), "total video frames", total_frames)

    global out_idx
    out_idx = 0

    def save(img, fade_in=0, target=255):
        global out_idx
        if fade_in:
            wval = Image.new("RGB", (W, H), (252, 253, 255))
            img = Image.blend(wval, img, fade_in)
        img.save(os.path.join(FINAL, "%05d.png" % out_idx))
        out_idx += 1

    # opening card
    op = title_card("open", total)
    for i in range(n_open):
        a = min(1.0, (i + 1) / 8.0)
        save(Image.blend(Image.new("RGB", (W, H), (252, 253, 255)), op, a))

    # clips
    for ci, (m, names) in enumerate(zip(meta, clips)):
        n = len(names)
        for k, p in enumerate(names):
            img = Image.open(p).convert("RGB")
            if img.size != (W, H):
                img = img.resize((W, H), Image.LANCZOS)
            ov = frame_overlay(ci + 1, total, m)
            img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
            # progress bar
            dr = ImageDraw.Draw(img, "RGBA")
            prog = (out_idx + 1) / total_frames
            dr.rectangle([0, H - 5, W, H], fill=(255, 255, 255, 96))
            dr.rectangle([0, H - 5, int(W * prog), H], fill=ACCENT + (235,))
            fade = min(1.0, (k + 1) / 5.0) if k < 5 else 0.0
            save(img, fade_in=fade)
        print("composited %d/%d %s (%d frames)" % (ci + 1, total, m["clip"], n), flush=True)

    # closing card
    cl = title_card("close", total)
    for i in range(n_close):
        save(cl)

    print("frames written", out_idx, "expected", total_frames)

    # contact sheet: 6 representative frames (mid frame of chosen clips)
    picks = ["Cartwheel", "Backflip", "Drop_Kick", "Capoeira", "Macarena_Dance", "Combo_Punch"]
    tiles = []
    for name in picks:
        for m, names in zip(meta, clips):
            if m["clip"] == name:
                mid = names[len(names) // 2]
                tiles.append((m, mid))
                break
    tw_, th_ = 600, 338
    pad, band = 14, 76
    cols, rows = 3, 2
    sheet = Image.new("RGB", (cols * tw_ + (cols + 1) * pad, rows * th_ + (rows + 1) * pad + band), (248, 250, 253))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad + 6, 18), "ANIME MOTION RETARGETING — Mixamo clips driven on VRoid avatars", font=F_SHEET_T, fill=INK)
    for i, (m, p) in enumerate(tiles):
        im = Image.open(p).convert("RGB").resize((tw_, th_), Image.LANCZOS)
        x = pad + (i % cols) * (tw_ + pad)
        y = band + pad + (i // cols) * (th_ + pad)
        sheet.paste(im, (x, y))
        dr.rectangle([x, y, x + tw_, y + th_], outline=(214, 222, 236), width=1)
        label = "%s  %s" % (m["en"], m["cn"])
        lw = dr.textlength(label, font=F_SHEET_L)
        dr.rounded_rectangle([x + 12, y + th_ - 52, x + 12 + lw + 26, y + th_ - 12], radius=12,
                             fill=(255, 255, 255), outline=(214, 222, 236))
        dr.text((x + 25, y + th_ - 43), label, font=F_SHEET_L, fill=INK)
    sheet.save(OUT_SHEET)
    print("contact sheet", sheet.size, OUT_SHEET)

    # encode
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found: frames are in", FINAL)
        return
    cmd = [ffmpeg, "-y", "-framerate", str(FPS), "-i", os.path.join(FINAL, "%05d.png"),
           "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", OUT_MP4]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    print("ffmpeg rc", r.returncode, os.path.getsize(OUT_MP4) if os.path.exists(OUT_MP4) else "-")
    if r.returncode:
        print(r.stderr[-800:])
    print("COMPOSE DONE")


if __name__ == "__main__":
    main()
