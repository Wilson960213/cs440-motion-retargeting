"""Compose the Nailong "PROPORTION SHOCK" showcase video (1920x1080 @30fps, ~62.5 s).

Structure:
  S0 Hook        0.0- 4.6 s   title + hero still
  S1 Crash       4.6-17.0 s   L0 walk loop + three failure cards
  S2 X-ray      17.0-25.0 s   freeze frame + annotated diagnosis sheet
  S3 Walk L0-L4 25.0-33.5 s   4-up sync loop comparison
  S4 Run L0/L4  33.5-40.0 s   2-up sync loop comparison
  S5 Showreel   40.0-53.0 s   5 high-difficulty clips (qualitative)
  S6 Close      53.0-62.5 s   takeaway + honest boundaries

Usage:
  python compose_nailong_video.py preview 30 300 520 ...   -> preview_*.png
  python compose_nailong_video.py full                     -> mp4 + contact sheet
"""
import math
import os
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageFilter

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ASSETS = os.path.join(os.path.dirname(_HERE), "assets")
if os.path.isdir(os.path.join(_REPO_ASSETS, "frames", "nailong")):
    # repo layout: demo/src/*.py, assets in demo/assets, outputs in demo/out
    WORK = os.path.join(_REPO_ASSETS, "data")
    SHOTS = os.path.join(_REPO_ASSETS, "frames", "nailong")
    _OUT = os.path.join(os.path.dirname(_HERE), "out")
else:
    WORK = r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
    SHOTS = os.path.join(WORK, "shots")
    _OUT = WORK
OUT_MP4 = os.path.join(_OUT, "nailong_proportion_shock.mp4")
OUT_SHEET = os.path.join(_OUT, "nailong_contact_sheet.png")
PREV_DIR = os.path.join(_OUT, "preview_frames")

W, H, FPS = 1920, 1080, 30
WHITE = (255, 255, 255)
INK = (22, 30, 48)
MUTED = (104, 110, 124)
CREAM_T = (253, 250, 244)
CREAM_B = (243, 235, 220)
CARD = (255, 255, 255)
LINE = (232, 224, 208)
YEL = (247, 183, 17)
YEL_SOFT = (255, 240, 196)
ORG = (224, 82, 46)
GRN = (15, 150, 112)
NAVY = (24, 34, 58)


def _font(paths, size):
    for p in paths:
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    return ImageFont.load_default()


FB = ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguisb.ttf"]
FR = ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf"]
FCB = ["C:/Windows/Fonts/seguisb.ttf", "C:/Windows/Fonts/arialbd.ttf"]
FCR = ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]

# fonts
F_HUGE = _font(FB, 152)
F_HUGE2 = _font(FB, 152)
F_CN_SUB = _font(FCB, 44)
F_CN_META = _font(FCR, 26)
F_CHIP = _font(FB, 22)
F_CHIP_CN = _font(FCB, 22)
F_SEC_T = _font(FCB, 52)
F_SEC_T_EN = _font(FB, 24)
F_NOTE = _font(FCR, 24)
F_CARD_L = _font(FCB, 28)
F_CARD_BIG = _font(FB, 64)
F_CARD_SUB = _font(FCR, 22)
F_BANNER = _font(FCB, 22)
F_LEVEL = _font(FB, 26)
F_LEVEL_CN = _font(FCB, 24)
F_M2 = _font(FB, 54)
F_M3 = _font(FCR, 22)
F_REEL_EN = _font(FB, 104)
F_REEL_CN = _font(FCB, 46)
F_REEL_NOTE = _font(FCR, 24)
F_COUNTER = _font(FB, 28)
F_STATE = _font(FCB, 72)
F_TILE_BIG = _font(FB, 62)
F_TILE_L = _font(FCB, 28)
F_TILE_S = _font(FCR, 22)
F_FOOT = _font(FCR, 21)
F_XRAY_T = _font(FCB, 34)
F_XRAY_B = _font(FCR, 25)
F_XRAY_N = _font(FB, 34)


# ------------------------------------------------------------------ helpers
def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def ease(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def lerp(a, b, t):
    return a + (b - a) * t


def tw(dr, s, font, tracking=0.0):
    if not s:
        return 0
    if tracking == 0:
        return dr.textlength(s, font=font)
    return sum(dr.textlength(c, font=font) for c in s) + tracking * (len(s) - 1)


def draw_tr(dr, xy, s, font, fill, tracking=0.0):
    x, y = xy
    if tracking == 0:
        dr.text((x, y), s, font=font, fill=fill)
        return x + dr.textlength(s, font=font)
    for c in s:
        dr.text((x, y), c, font=font, fill=fill)
        x += dr.textlength(c, font=font) + tracking
    return x


_bg_cache = {}


def cream_bg():
    if "bg" in _bg_cache:
        return _bg_cache["bg"]
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        c = tuple(int(CREAM_T[i] * (1 - t) + CREAM_B[i] * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    _bg_cache["bg"] = img
    return img


def alpha_rect(img, box, radius, fill, outline=None, width=2, shadow=False):
    """Rounded rect with optional soft drop shadow, drawn on an RGBA overlay."""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = box
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0 + 4, y0 + 10, x1 + 4, y1 + 12], radius=radius,
                                             fill=(60, 45, 20, 46))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        img.alpha_composite(sh) if img.mode == "RGBA" else img.paste(
            Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB"))
    dr.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=fill,
                         outline=outline, width=width if outline else 0)
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    return base.convert("RGB")


def chip(img, x, y, text, font, fg=INK, bg=YEL, pad=(18, 10), radius=14, tracking=1.4, alpha=1.0):
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    w = tw(dr, text, font, tracking) + pad[0] * 2
    bbox = dr.textbbox((0, 0), text, font=font)
    h = (bbox[3] - bbox[1]) + pad[1] * 2 + 2
    a = int(255 * clamp01(alpha))
    dr.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=bg + (a,))
    draw_tr(dr, (x + pad[0], y + pad[1] - bbox[1] + 1), text, font, fg + (a,), tracking)
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    return base.convert("RGB"), w, h


def wrap(dr, text, font, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if dr.textlength(cur + ch, font=font) > maxw and cur:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


# ------------------------------------------------------------------ shots io
_seq_cache = {}
_img_cache = {}


def seq(name):
    if name not in _seq_cache:
        d = os.path.join(SHOTS, name)
        files = sorted(f for f in os.listdir(d) if f.lower().endswith((".png", ".jpg")) and f[0].isdigit())
        _seq_cache[name] = [os.path.join(d, f) for f in files]
    return _seq_cache[name]


def shot(name, idx):
    files = seq(name)
    p = files[idx % len(files)]
    key = p
    if key not in _img_cache:
        if len(_img_cache) > 14:
            _img_cache.pop(next(iter(_img_cache)))
        _img_cache[key] = Image.open(p).convert("RGB")
    return _img_cache[key]


def crop_fill(img, box, crop, size):
    """crop = (cx, cy, cw, ch) in source pixels; result resized to size (w, h)."""
    cx, cy, cw, ch = crop
    x0 = int(round(cx - cw / 2))
    y0 = int(round(cy - ch / 2))
    x0 = max(0, min(img.width - int(cw), x0))
    y0 = max(0, min(img.height - int(ch), y0))
    piece = img.crop((x0, y0, x0 + int(cw), y0 + int(ch)))
    return piece.resize(size, Image.LANCZOS)


_BBOX = None


def bboxes():
    global _BBOX
    if _BBOX is None:
        import json
        p = os.path.join(WORK, "bboxes.json")
        _BBOX = json.load(open(p, encoding="utf8")) if os.path.exists(p) else {}
    return _BBOX


def tracked_crop(seqname, idx, win_h, aspect, fallback=(965, 640)):
    """Character-centred crop: window of height win_h (source px) following the
    smoothed per-frame bbox centre, clamped to the 1920x1080 frame."""
    bb = bboxes().get(seqname)
    cw, ch = win_h * aspect, win_h
    if not bb:
        return (fallback[0], fallback[1], cw, ch)
    cs = bb["c"]
    cx, cy = cs[idx % len(cs)]
    cx = max(cw / 2, min(1920 - cw / 2, cx))
    cy = max(ch / 2, min(1080 - ch / 2, cy))
    return (cx, cy, cw, ch)


# ------------------------------------------------------------------ timeline
S0_END = 138
S1_END = S0_END + 372
S2_END = S1_END + 240
S3_END = S2_END + 255
S4_END = S3_END + 195
S5_END = S4_END + 390
S6_END = S5_END + 285
TOTAL = S6_END
REEL = [
    ("reel_capoeira", "CAPOEIRA", "Spinning kicks", "raw clip · 146 frames"),
    ("reel_boxing", "BOXING", "Combo punches", "raw clip · 53 frames"),
    ("reel_backflip", "BACKFLIP", "Tucked backflip", "raw clip · 124 frames"),
    ("reel_hiphop", "HIP HOP DANCING", "Hip hop routine", "raw clip · 191 frames"),
    ("reel_breakdance", "BREAKDANCE 1990", "One-hand spin", "raw clip · 76 frames"),
]
REEL_LEN = S5_END - S4_END  # 390
REEL_CLIP = REEL_LEN // 5   # 78

# character crop in the centred studio camera shots (source px)
CHAR_CROP = (965, 640, 620, 780)     # cx, cy, cw, ch  (aspect 0.795)


def chrome(img, gf):
    """Thin progress bar along the bottom for mid sections."""
    dr = ImageDraw.Draw(img, "RGBA")
    prog = gf / (TOTAL - 1)
    dr.rectangle([0, H - 6, W, H], fill=(255, 255, 255, 120))
    dr.rectangle([0, H - 6, int(W * prog), H], fill=(24, 34, 58, 210))
    return img


def fade_cover(img, a, col=(250, 246, 238)):
    if a <= 0:
        return img
    a = clamp01(a)
    return Image.blend(img, Image.new("RGB", (W, H), col), a)


# ------------------------------------------------------------------ S0 hook
def sec0(lf, n):
    img = cream_bg().copy()
    # decorative soft yellow disc
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([1180, -160, 2100, 760], fill=(250, 205, 80, 110))
    ov = ov.filter(ImageFilter.GaussianBlur(60))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    # eyebrow chip
    a0 = ease((lf - 2) / 12)
    img, _, _ = chip(img, 110, 236 - int((1 - a0) * 16), "CS440 · MOTION RETARGETING", F_CHIP, fg=WHITE, bg=NAVY, alpha=a0)
    dr = ImageDraw.Draw(img, "RGBA")

    # PROPORTION
    a1 = ease((lf - 6) / 16)
    dy1 = int((1 - a1) * 40)
    draw_tr(dr, (104, 300 + dy1), "PROPORTION", F_HUGE, INK + (int(255 * a1),), tracking=3)

    # SHOCK with yellow wipe
    a2 = ease((lf - 16) / 14)
    tw2 = tw(dr, "SHOCK", F_HUGE2, 3)
    if a2 > 0:
        dr.rounded_rectangle([112, 486, 112 + int((tw2 + 46) * a2), 668], radius=10, fill=YEL + (255,))
    a2b = ease((lf - 22) / 16)
    dy2 = int((1 - ease((lf - 18) / 16)) * 40)
    draw_tr(dr, (104, 462 + dy2), "SHOCK", F_HUGE2, INK + (int(255 * a2b),), tracking=3)

    # CN sub
    a3 = ease((lf - 34) / 14)
    dy3 = int((1 - a3) * 20)
    if a3 > 0:
        dr.text((110, 730 + dy3), "Proportion shock: 8-head mocap retargeted onto a 2-head Nailong", font=F_CN_SUB, fill=INK + (int(255 * a3),))
        dr.text((112, 806 + dy3), "Sketchfab Nailong → Mixamo auto-rig → 5 experiment clips + 5 showreel clips",
                font=F_CN_META, fill=MUTED + (int(255 * a3),))

    # hero card on the right (backflip curled frame)
    a4 = ease((lf - 40) / 18)
    if a4 > 0:
        sc = 0.86 + 0.14 * ease((lf - 40) / 22)
        card_w, card_h = 520, 520
        cw_, ch_ = int(card_w * sc), int(card_h * sc)
        cx0 = 1310 + (card_w - cw_) // 2
        cy0 = 190 + (card_h - ch_) // 2
        hero = shot("reel_backflip", 36)
        piece = crop_fill(hero, None, (1000, 540, 740, 740), (cw_, ch_))
        # rounded mask
        mask = Image.new("L", (cw_, ch_), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, cw_, ch_], radius=40, fill=255)
        # shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([cx0 + 6, cy0 + 14, cx0 + cw_ + 6, cy0 + ch_ + 16], radius=40,
                                             fill=(70, 50, 15, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(22))
        img = Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB")
        img.paste(piece, (cx0, cy0), mask)
        dr = ImageDraw.Draw(img, "RGBA")
        dr.rounded_rectangle([cx0, cy0, cx0 + cw_, cy0 + ch_], radius=40, outline=(255, 255, 255, 255), width=10)

        a5 = ease((lf - 62) / 14)
        if a5 > 0:
            chip_txt = "NAILONG · 2-HEAD · 1.5 m · 33 BONES"
            img, cw2, _ = chip(img, cx0 + 24, cy0 + ch_ - 70, chip_txt, _font(FCB, 20), fg=INK, bg=(255, 255, 255),
                               alpha=a5 * 0.95)
            dr = ImageDraw.Draw(img, "RGBA")

    # end fade
    if lf > n - 10:
        img = fade_cover(img, (lf - (n - 10)) / 10)
    return img


# ------------------------------------------------------------------ S1 crash
def sec1(lf, n):
    img = shot("walk_L0", lf).copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([64, 96, 700, 1010], radius=40, fill=(255, 253, 247, 236), outline=(240, 232, 214, 255), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    # eyebrow + title
    draw_tr(dr, (104, 132), "01 / NAIVE RETARGET", F_CHIP, ORG, tracking=2.0)
    dr.text((104, 172), "L0 · The naive disaster", font=_font(FCB, 44), fill=INK)
    dr.text((104, 240), "Mixamo motion copied verbatim onto a 2-head rig", font=F_CARD_SUB, fill=MUTED)

    cards = [
        ("01 · Foot sinks in", "9.5 mm", "m3 grounding error: foot sinks below floor", 36),
        ("02 · Stance foot slides", "0.692", "m2 sliding ÷ height: every step skates on ice", 100),
        ("03 · Arm clips belly", "11 cm", "m1 capsule penetration 0.110 m (torso r 0.481 m)", 164),
    ]
    y = 300
    for title, big, sub, st in cards:
        a = ease((lf - st) / 16)
        dy = int((1 - a) * 26)
        if a > 0:
            ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d2 = ImageDraw.Draw(ov2)
            d2.rounded_rectangle([96, y + dy, 668, y + dy + 148], radius=24, fill=(255, 255, 255, int(240 * a)),
                                 outline=(236, 226, 208, int(255 * a)), width=2)
            d2.rounded_rectangle([96, y + dy, 108, y + dy + 148], radius=6, fill=ORG + (int(255 * a),))
            d2.text((130, y + 12 + dy), title, font=F_CARD_L, fill=INK + (int(255 * a),))
            d2.text((130, y + 52 + dy), big, font=F_CARD_BIG, fill=ORG + (int(255 * a),))
            bw = d2.textlength(big, font=F_CARD_BIG)
            subx = int(130 + bw + 18)
            for j, ln in enumerate(_word_wrap(d2, sub, F_CARD_SUB, 646 - 22 - subx)[:2]):
                d2.text((subx, y + 66 + dy + j * 32), ln, font=F_CARD_SUB, fill=MUTED + (int(255 * a),))
            img = Image.alpha_composite(img.convert("RGBA"), ov2).convert("RGB")
        y += 166

    # WHY banner
    a = ease((lf - 232) / 16)
    if a > 0:
        ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d3 = ImageDraw.Draw(ov3)
        d3.rounded_rectangle([96, 812, 668, 956], radius=24, fill=NAVY + (int(246 * a),))
        d3.text((124, 828), "Why?", font=_font(FCB, 26), fill=YEL + (int(255 * a),))
        d3.text((124, 870), "Mocap was recorded on 8-head humans;", font=F_BANNER, fill=WHITE + (int(255 * a),))
        d3.text((124, 906), "Nailong is 2-head: round belly, short legs.", font=F_BANNER, fill=WHITE + (int(255 * a),))
        img = Image.alpha_composite(img.convert("RGBA"), ov3).convert("RGB")

    dr = ImageDraw.Draw(img, "RGBA")
    # small label near character feet/floor
    a_f = ease((lf - 46) / 16)
    if a_f > 0:
        txt = "L0 · WALK loop (rendered at 30 fps)"
        dr.text((1310, 1000), txt, font=_font(FCR, 22), fill=MUTED + (int(230 * a_f),))

    img = chrome(img, S0_END + lf)
    if lf > n - 8:
        img = fade_cover(img, (lf - (n - 8)) / 8)
    return img


# ------------------------------------------------------------------ S2 x-ray
def sec2(lf, n):
    img = cream_bg().copy()
    dr = ImageDraw.Draw(img, "RGBA")
    a_in = ease(lf / 14)

    # header
    draw_tr(dr, (96, 60), "02 / DIAGNOSIS", F_CHIP, ORG, tracking=2.0)
    dr.text((96, 96), "X-RAY: where does it break?", font=F_SEC_T, fill=INK)
    dr.text((890, 118), "Same freeze frame · same metric definitions as the main experiment", font=F_NOTE, fill=MUTED)

    # left freeze-frame card
    card = (96, 186, 760, 1020)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle(card, radius=34, fill=(255, 255, 255, 255), outline=LINE + (255,), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    src = shot("walk_L0", 10)
    # crop the body region from source: (660..1280, 240..1010) -> 620x770 -> card image 664x824
    piece = crop_fill(src, None, (968, 610, 620, 729), (664, 780))
    img.paste(piece, (96 + 48, 186 + 36))
    dr = ImageDraw.Draw(img, "RGBA")

    # annotations in card image coords: image origin (144, 222), size 664x824
    ox, oy, iw, ih = 144, 222, 664, 780
    sx = iw / 620.0
    sy = ih / 729.0
    def P(src_x, src_y):
        # source pixel (in 1920x1080 shot) -> canvas pixel
        return (ox + (src_x - (968 - 310)) * sx, oy + (src_y - (610 - 364.5)) * sy)

    # belly ellipse (capsule) — dashed, orange
    a_ann = ease((lf - 20) / 16)
    if a_ann > 0:
        cx, cy = P(958, 748)
        rx, ry = 112 * sx, 162 * sy
        for k in range(0, 360, 14):
            if (k // 14) % 2 == 0:
                dr.arc([cx - rx, cy - ry, cx + rx, cy + ry], k, k + 8, fill=ORG + (int(255 * a_ann),), width=5)
        # leader to label bubble at right top of card
        dr.line([cx + rx * 0.72, cy - ry * 0.72, 690, 292], fill=ORG + (int(230 * a_ann),), width=3)
        dr.rounded_rectangle([366, 252, 692, 332], radius=14, fill=(255, 255, 255, int(240 * a_ann)), outline=ORG + (int(200 * a_ann),), width=2)
        dr.text((382, 260), "torso capsule r = 0.481 m", font=_font(FCB, 20), fill=INK + (int(255 * a_ann),))
        dr.text((382, 290), "arm penetrates 0.110 m", font=_font(FCR, 20), fill=ORG + (int(255 * a_ann),))

    # ground line z=0 + foot sink
    a_g = ease((lf - 56) / 16)
    if a_g > 0:
        gx0, gy = ox + 20, oy + ih - 58
        for x in range(gx0, ox + iw - 20, 26):
            dr.line([x, gy, x + 13, gy], fill=ORG + (int(200 * a_g),), width=3)
        dr.text((ox + 24, gy + 10), "z = 0 ground line · foot −9.5 mm", font=_font(FCB, 20), fill=ORG + (int(240 * a_g),))

    # right diagnosis sheet
    rx0 = 800
    a_r = ease((lf - 30) / 18)
    if a_r > 0:
        rows = [
            ("m1", "Arm → torso capsule penetration", "0.110 m", "not handled by L0–L4", ORG),
            ("m2", "Stance-foot slide ÷ height", "0.692", "fixable · L2 root motion + L3 foot lock", ORG),
            ("m3", "Grounding error (foot above floor)", "9.5 mm", "fixable · L4 per-frame grounding", ORG),
            ("m4", "Motion fidelity (vs L0)", "0.000", "baseline: L0 is the reference", MUTED),
        ]
        y = 196
        ov4 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4)
        for i, (code, name, val, tag, col) in enumerate(rows):
            ar = ease((lf - 34 - i * 14) / 16)
            if ar <= 0:
                y += 156
                continue
            dy = int((1 - ar) * 18)
            d4.rounded_rectangle([rx0, y + dy, 1824, y + dy + 140], radius=22, fill=(255, 255, 255, int(240 * ar)),
                                 outline=LINE + (int(255 * ar),), width=2)
            d4.text((rx0 + 26, y + 14 + dy), code, font=_font(FB, 22), fill=MUTED + (int(255 * ar),))
            d4.text((rx0 + 82, y + 10 + dy), name, font=_font(FCB, 30), fill=INK + (int(255 * ar),))
            d4.text((rx0 + 24, y + 56 + dy), val, font=_font(FB, 56), fill=col + (int(255 * ar),))
            d4.text((rx0 + 330, y + 78 + dy), tag, font=_font(FCR, 24), fill=MUTED + (int(255 * ar),))
            y += 156
        img = Image.alpha_composite(img.convert("RGBA"), ov4).convert("RGB")
        dr = ImageDraw.Draw(img, "RGBA")

    # bottom boundary note
    a_b = ease((lf - 130) / 18)
    if a_b > 0:
        ov5 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d5 = ImageDraw.Draw(ov5)
        d5.rounded_rectangle([800, 852, 1824, 1010], radius=24, fill=NAVY + (int(240 * a_b),))
        d5.text((830, 868), "SCOPE NOTE", font=_font(FCB, 24), fill=YEL + (int(255 * a_b),))
        d5.text((830, 906), "Nailong (2-head) is a qualitative stress test, run through the same", font=_font(FCR, 24), fill=WHITE + (int(255 * a_b),))
        d5.text((830, 940), "real_pipeline with identical parameters; its numbers are not part", font=_font(FCR, 24), fill=WHITE + (int(255 * a_b),))
        d5.text((830, 974), "of the E1–E5 headline results.", font=_font(FCR, 24), fill=WHITE + (int(255 * a_b),))
        img = Image.alpha_composite(img.convert("RGBA"), ov5).convert("RGB")

    img = chrome(img, S1_END + lf)
    if lf > n - 8:
        img = fade_cover(img, (lf - (n - 8)) / 8)
    return img


# ------------------------------------------------------------------ S3 walk 4-up
def sec3(lf, n):
    img = cream_bg().copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 46), "03 / ABLATION · WALK", F_CHIP, ORG, tracking=2.0)
    dr.text((96, 80), "L0 → L4: what each level fixes", font=F_SEC_T, fill=INK)
    dr.text((1060, 102), "real_pipeline output · same code and params as the main experiment", font=F_NOTE, fill=MUTED)

    cards = [
        ("walk_L0", "L0", "direct apply", "0.692", "9.5 mm", ORG, "worst slide"),
        ("walk_L2", "L2", "+ root motion", "0.279", "9.5 mm", INK, "halved"),
        ("walk_L3", "L3", "+ foot-lock IK", "0.001", "16.8 mm", INK, "slide → 0"),
        ("walk_L4", "L4", "+ grounding", "0.001", "0.0 mm", GRN, "all fixed"),
    ]
    x = 96
    y = 196
    cw, gap = 414, 24
    img_h = 478
    aspect = (cw - 20) / img_h
    _walk_keys = [k for k in ("walk_L0", "walk_L2", "walk_L3", "walk_L4") if k in bboxes()]
    win_h = max(bboxes()[k]["h"] for k in _walk_keys) if _walk_keys else 780
    for i, (seqname, lv, label, m2, m3, col, tag) in enumerate(cards):
        a = ease((lf - i * 22) / 18)
        dy = int((1 - a) * 30)
        if a <= 0:
            x += cw + gap
            continue
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle([x, y + dy, x + cw, y + dy + 742], radius=30, fill=(255, 255, 255, int(242 * a)),
                            outline=LINE + (int(255 * a),), width=2)
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        # image
        fr = shot(seqname, lf)
        crop = tracked_crop(seqname, lf, win_h, aspect)
        piece = crop_fill(fr, None, crop, (cw - 20, img_h))
        mask = Image.new("L", piece.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, piece.width, piece.height], radius=22, fill=int(255 * a))
        img.paste(piece, (x + 10, y + 10 + dy), mask)
        dr = ImageDraw.Draw(img, "RGBA")
        # level row
        ty = y + img_h + 26 + dy
        dr.text((x + 22, ty), lv, font=_font(FB, 34), fill=INK + (int(255 * a),))
        dr.text((x + 78, ty + 6), label, font=_font(FCB, 26), fill=MUTED + (int(255 * a),))
        # m2 big
        dr.text((x + 22, ty + 52), "m2 slide", font=F_TILE_S, fill=MUTED + (int(255 * a),))
        dr.text((x + 22, ty + 78), m2, font=_font(FB, 58), fill=col + (int(255 * a),))
        dr.text((x + 180, ty + 112), "m3 " + m3, font=_font(FCR, 24), fill=MUTED + (int(255 * a),))
        if a > 0.85:
            cf = _font(FCB, 20)
            tw_tmp = ImageDraw.Draw(Image.new("L", (8, 8)))
            wch = tw(tw_tmp, tag, cf, 0.5) + 24
            img, _, _ = chip(img, x + cw - wch - 12, y + 26 + dy, tag, cf, fg=WHITE if i in (0, 3) else INK,
                             bg=ORG if i == 0 else (GRN if i == 3 else YEL), pad=(12, 6), radius=10, tracking=0.5,
                             alpha=(a - 0.85) / 0.15 if a < 1 else 1)
            dr = ImageDraw.Draw(img, "RGBA")
        x += cw + gap

    # bottom takeaway band
    a = ease((lf - 118) / 18)
    if a > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle([96, 962, 1824, 1034], radius=20, fill=NAVY + (int(242 * a),))
        txt = ("walk: slide 0.692 → 0.001 (−99.9%) · grounding 9.5 mm → 0.0 mm · "
               "arm penetration 0.110 m unchanged at all 5 levels")
        d.text((128, 982), txt, font=_font(FCB, 25), fill=WHITE + (int(255 * a),))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    img = chrome(img, S2_END + lf)
    if lf > n - 8:
        img = fade_cover(img, (lf - (n - 8)) / 8)
    return img


# ------------------------------------------------------------------ S4 run 2-up
def sec4(lf, n):
    img = cream_bg().copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 36), "04 / ABLATION · RUN", F_CHIP, ORG, tracking=2.0)
    dr.text((96, 68), "RUN: the same fix, the same result", font=F_SEC_T, fill=INK)
    dr.text((1080, 92), "run has sparser stance frames (6 + 4) · conclusion matches walk", font=F_NOTE, fill=MUTED)

    cards = [
        ("run_L0", "L0", "direct apply", "0.372", "10.8 mm", ORG),
        ("run_L4", "L4", "full fix", "0.0005", "0.0 mm", GRN),
    ]
    x = 110
    y = 150
    cw = 826
    img_h = 640
    aspect = (cw - 20) / img_h
    _run_keys = [k for k in ("run_L0", "run_L4") if k in bboxes()]
    win_h_r = max(bboxes()[k]["h"] for k in _run_keys) if _run_keys else 700
    for i, (seqname, lv, label, m2, m3, col) in enumerate(cards):
        a = ease((lf - i * 26) / 18)
        dy = int((1 - a) * 26)
        if a > 0:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            d.rounded_rectangle([x, y + dy, x + cw, y + dy + 838], radius=32, fill=(255, 255, 255, int(242 * a)),
                                outline=LINE + (int(255 * a),), width=2)
            img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
            crop = tracked_crop(seqname, lf, win_h_r, aspect)
            piece = crop_fill(shot(seqname, lf), None, crop, (cw - 20, img_h))
            mask = Image.new("L", piece.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, piece.width, piece.height], radius=22, fill=int(255 * a))
            img.paste(piece, (x + 10, y + 10 + dy), mask)
            dr = ImageDraw.Draw(img, "RGBA")
            ty = y + img_h + 24 + dy
            dr.text((x + 28, ty), lv, font=_font(FB, 36), fill=INK + (int(255 * a),))
            dr.text((x + 86, ty + 6), label, font=_font(FCB, 27), fill=MUTED + (int(255 * a),))
            dr.text((x + 28, ty + 58), "m2 slide", font=F_TILE_S, fill=MUTED + (int(255 * a),))
            dr.text((x + 130, ty + 48), m2, font=_font(FB, 64), fill=col + (int(255 * a),))
            dr.text((x + 430, ty + 80), "m3 grounding " + m3, font=_font(FCR, 26), fill=MUTED + (int(255 * a),))
            if i == 1 and a > 0.6:
                img, _, _ = chip(img, x + cw - 240, y + 26 + dy, "slide −99.9%", _font(FCB, 24), fg=WHITE, bg=GRN,
                                 pad=(14, 8), radius=12, alpha=(a - 0.6) / 0.4)
                dr = ImageDraw.Draw(img, "RGBA")
        x += cw + 48

    a = ease((lf - 110) / 18)
    if a > 0:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle([110, 1006, 1810, 1062], radius=18, fill=NAVY + (int(240 * a),))
        d.text((140, 1020), "run: slide 0.372 → 0.0005 · grounding 10.8 mm → 0.0 mm · arm penetration 0.100 m also unchanged",
               font=_font(FCB, 24), fill=WHITE + (int(255 * a),))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    img = chrome(img, S3_END + lf)
    if lf > n - 8:
        img = fade_cover(img, (lf - (n - 8)) / 8)
    return img


# ------------------------------------------------------------------ S5 showreel
def _word_wrap(dr, text, font, maxw):
    out, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if not cur or dr.textlength(t, font=font) <= maxw:
            cur = t
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return out


def sec5(lf, n):
    ci = min(4, lf // REEL_CLIP)
    lf_c = lf - ci * REEL_CLIP
    seqname, en, cn, desc = REEL[ci]
    img = cream_bg().copy()

    # soft yellow accent blob bottom-right
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([1480, 820, 2180, 1460], fill=(250, 205, 80, 70))
    ov = ov.filter(ImageFilter.GaussianBlur(70))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    # header
    draw_tr(dr, (96, 58), "05 / SHOWREEL · HIGH-DIFFICULTY CLIPS (QUALITATIVE)", F_CHIP_CN, ORG, tracking=1.2)
    cnt = "%02d / 05" % (ci + 1)
    wtxt = tw(dr, cnt, F_COUNTER, 1.5)
    dr.rounded_rectangle([W - 96 - wtxt - 44, 50, W - 96, 98], radius=14, fill=NAVY + (235,))
    draw_tr(dr, (W - 96 - wtxt - 22, 60), cnt, F_COUNTER, WHITE + (255,), 1.5)

    # left column: index, EN title, CN title/desc
    dr.text((94, 128), "%02d" % (ci + 1), font=_font(FB, 118), fill=(242, 214, 150))
    f_en = _font(FB, 74)
    en_lines = _word_wrap(dr, en, f_en, 530)
    y = 292
    for ln in en_lines:
        draw_tr(dr, (96, y), ln, f_en, INK + (255,), tracking=1)
        y += 88
    dr.rounded_rectangle([98, y + 14, 98 + 150, y + 24], radius=5, fill=YEL + (255,))
    y += 46
    dr.text((96, y), cn, font=_font(FCB, 44), fill=INK)
    dr.text((98, y + 62), desc, font=_font(FCR, 25), fill=MUTED)

    # boundary note bottom-left
    note = ["Raw Mixamo clips applied directly", "grounding + centring only — no foot lock,",
            "no collision fix · qualitative showcase", "no E1–E5 metrics"]
    for i, ln in enumerate(note):
        dr.text((98, 928 + i * 32), ln, font=_font(FCR, 22), fill=(84, 90, 104) if i == 0 else MUTED)

    # right card: rounded video window, gentle pop-in per clip
    cx0, cy0, cw, ch = 680, 150, 1146, 720
    sc = 1.0 - 0.045 * (1 - ease(lf_c / 8))
    pw, ph = int(cw * sc), int(ch * sc)
    px0 = cx0 + (cw - pw) // 2
    py0 = cy0 + (ch - ph) // 2
    ch_src = 911.0
    cw_src = ch_src * (cw / ch)
    piece = crop_fill(shot(seqname, lf_c), None, (960, 560, cw_src, ch_src), (pw, ph))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], radius=34, fill=255)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([px0 + 4, py0 + 12, px0 + pw + 4, py0 + ph + 14], radius=34, fill=(70, 50, 15, 60))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    img = Image.alpha_composite(img.convert("RGBA"), sh).convert("RGB")
    img.paste(piece, (px0, py0), mask)
    dr = ImageDraw.Draw(img, "RGBA")
    dr.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=34, outline=(255, 255, 255, 255), width=10)

    # 5-segment progress ticks under card
    gapx = 10
    bw = (cw - 4 * gapx) / 5.0
    for k in range(5):
        bx = cx0 + k * (bw + gapx)
        dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=(226, 216, 198, 255))
        if k < ci:
            dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=(24, 34, 58, 255))
        elif k == ci:
            lw_k = bw * clamp01(lf_c / (REEL_CLIP - 1))
            if lw_k > 2:
                dr.rounded_rectangle([bx, 900, bx + lw_k, 908], radius=4, fill=(247, 183, 17, 255))

    # quick flash between clips
    if ci > 0 and lf_c < 4:
        img = Image.blend(img, Image.new("RGB", (W, H), (252, 248, 240)), 0.5 * (1 - lf_c / 4))
    if lf > n - 10:
        img = fade_cover(img, (lf - (n - 10)) / 10)
    return img


# ------------------------------------------------------------------ S6 close
def sec6(lf, n):
    img = cream_bg().copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([1500, 760, 2300, 1560], fill=(250, 205, 80, 90))
    ov = ov.filter(ImageFilter.GaussianBlur(70))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    a0 = ease(lf / 14)
    draw_tr(dr, (96, 84), "06 / TAKEAWAY", F_CHIP, ORG, tracking=2.0)
    a1 = ease((lf - 8) / 16)
    dr.text((98, 126 + int((1 - a1) * 20)), "Extreme proportions need correction.", font=F_STATE, fill=INK + (int(255 * a1),))
    dr.text((102, 232), "Nailong (2-head) stress test — a qualitative companion to the E1–E5 results.", font=_font(FR, 26),
            fill=MUTED + (int(255 * a1),))

    tiles = [
        ("WALK slide m2", "0.692", "0.001", "−99.9%", 24),
        ("RUN slide m2", "0.372", "0.0005", "−99.9%", 40),
        ("Grounding m3", "9.5 mm", "0.0 mm", "ZERO", 56),
    ]
    x = 96
    y = 282
    for title, before, after, delta, st in tiles:
        a = ease((lf - st) / 16)
        dy = int((1 - a) * 22)
        if a > 0:
            ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d2 = ImageDraw.Draw(ov2)
            d2.rounded_rectangle([x, y + dy, x + 552, y + dy + 252], radius=28, fill=(255, 255, 255, int(242 * a)),
                                 outline=LINE + (int(255 * a),), width=2)
            fbig = F_TILE_BIG
            for fs in (62, 58, 54, 50):
                fbig = _font(FB, fs)
                if 28 + tw(d2, before, fbig) + 18 + 72 + tw(d2, after, fbig) <= 500:
                    break
            d2.text((x + 30, y + 22 + dy), title, font=F_TILE_L, fill=INK + (int(255 * a),))
            d2.text((x + 28, y + 80 + dy), before, font=fbig, fill=ORG + (int(255 * a),))
            arx = x + 28 + int(tw(d2, before, fbig)) + 18
            d2.text((arx, y + 84 + dy), "→", font=_font(FB, 50), fill=MUTED + (int(255 * a),))
            d2.text((arx + 72, y + 80 + dy), after, font=fbig, fill=GRN + (int(255 * a),))
            d2.rounded_rectangle([x + 30, y + 180 + dy, x + 30 + 148, y + 222 + dy], radius=12, fill=GRN + (int(240 * a),))
            d2.text((x + 48, y + 184 + dy), delta, font=_font(FCB, 26), fill=WHITE + (int(255 * a),))
            d2.text((x + 196, y + 186 + dy), "L0 → L4", font=F_TILE_S, fill=MUTED + (int(255 * a),))
            img = Image.alpha_composite(img.convert("RGBA"), ov2).convert("RGB")
        x += 576

    # honesty boxes
    aL = ease((lf - 84) / 18)
    if aL > 0:
        ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d3 = ImageDraw.Draw(ov3)
        d3.rounded_rectangle([96, 570, 940, 844], radius=28, fill=(255, 255, 255, int(242 * aL)),
                             outline=(240, 210, 190, int(255 * aL)), width=2)
        d3.text((128, 592), "STILL UNRESOLVED", font=_font(FCB, 30), fill=ORG + (int(255 * aL),))
        lines = _word_wrap(d3, "Arm → torso capsule penetration 0.110 m: identical at L0 and L4. This pipeline only fixes grounding and sliding — it does no arm collision avoidance.",
                          _font(FCR, 26), 770)
        for i, ln in enumerate(lines):
            d3.text((128, 644 + i * 42), ln, font=_font(FCR, 26), fill=INK + (int(255 * aL),))
        d3.text((128, 786), "Not a miss: m1 measures it honestly and leaves it to future work.", font=_font(FCR, 23), fill=MUTED + (int(255 * aL),))
        img = Image.alpha_composite(img.convert("RGBA"), ov3).convert("RGB")

    aR = ease((lf - 100) / 18)
    if aR > 0:
        ov4 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d4 = ImageDraw.Draw(ov4)
        d4.rounded_rectangle([976, 570, 1824, 844], radius=28, fill=(255, 243, 205, int(248 * aR)),
                             outline=(247, 200, 90, int(255 * aR)), width=2)
        d4.text((1008, 592), "SCOPE", font=_font(FCB, 30), fill=INK + (int(255 * aR),))
        lines = _word_wrap(d4, "Nailong (2-head) is a qualitative stress test on the same real_pipeline and parameters. Its numbers are not part of the E1–E5 headline results (Xbot / Soldier).",
                          _font(FCR, 26), 770)
        for i, ln in enumerate(lines):
            d4.text((1008, 644 + i * 42), ln, font=_font(FCR, 26), fill=INK + (int(255 * aR),))
        d4.text((1008, 786), "All values: run_nailong.py (25 cells, same pipeline)", font=_font(FCR, 23), fill=(120, 96, 40, int(255 * aR)))
        img = Image.alpha_composite(img.convert("RGBA"), ov4).convert("RGB")

    dr = ImageDraw.Draw(img, "RGBA")
    aF = ease((lf - 120) / 18)
    if aF > 0:
        dr.text((96, 964), "CS440 · Motion Retargeting — Mixamo → Stylized Proportions · 2026", font=_font(FB, 24),
                fill=INK + (int(230 * aF),))
        dr.text((96, 1000), "Model: Nailong @ Sketchfab (78HongMi) · Mixamo auto-rig + 10 clips · Blender EEVEE · metrics: real_pipeline.py",
                font=F_FOOT, fill=MUTED + (int(230 * aF),))

    if lf > n - 14:
        img = fade_cover(img, (lf - (n - 14)) / 14)
    return img


SECTIONS = [
    (0, S0_END, sec0),
    (S0_END, S1_END, sec1),
    (S1_END, S2_END, sec2),
    (S2_END, S3_END, sec3),
    (S3_END, S4_END, sec4),
    (S4_END, S5_END, sec5),
    (S5_END, S6_END, sec6),
]


def render_frame(gf):
    for a, b, fn in SECTIONS:
        if a <= gf < b:
            return fn(gf - a, b - a)
    return cream_bg().copy()


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if mode == "preview":
        os.makedirs(PREV_DIR, exist_ok=True)
        for arg in sys.argv[2:]:
            gf = int(arg)
            img = render_frame(gf)
            p = os.path.join(PREV_DIR, "prev_%05d.png" % gf)
            img.save(p)
            print("wrote", p, img.size)
        return

    os.makedirs(_OUT, exist_ok=True)
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found")
        return
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT_MP4]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for gf in range(TOTAL):
        img = render_frame(gf)
        proc.stdin.write(img.tobytes())
        if gf % 150 == 0:
            print("frame %d/%d" % (gf, TOTAL), flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print("ffmpeg rc", rc, os.path.getsize(OUT_MP4) if os.path.exists(OUT_MP4) else "-", flush=True)

    # contact sheet 4x2
    picks = [80, 380, 680, 900, 1150, 1240, 1392, 1800]
    tile_w, tile_h = 720, 405
    sheet = Image.new("RGB", (4 * tile_w, 2 * tile_h), (250, 246, 238))
    for i, gf in enumerate(picks):
        im = render_frame(gf).resize((tile_w, tile_h), Image.LANCZOS)
        sheet.paste(im, ((i % 4) * tile_w, (i // 4) * tile_h))
    sheet.save(OUT_SHEET)
    print("sheet", OUT_SHEET, sheet.size)


if __name__ == "__main__":
    main()
