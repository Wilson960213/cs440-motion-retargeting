"""Demo sections 0-4: hook, crash test, L0-L4 ablation, real-rig comparison, E5 deep dive."""
import math
import os
import json
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from demo_common import *  # noqa: F401,F403
from demo_common import (ASSETS, CNV, DARK, FADE_COL, FB, FCB, FCR, GRN, H, INK, LINE, MUTED, NAVY,
                         ORG, REAL, TEAL, W, WHITE, WORK, YEL, _f, _word_wrap, card_shadow, chip_d, clamp01,
                         cream_bg, cream_blob_bg, crop_fill, draw_tr, ease, finish, lerp, load_rgb,
                         plate_bottom, tw)

F_HUGE = _f(FB, 144)
F_CHIP = _f(FB, 22)
F_CN_SUB = _f(FCB, 44)
F_META1 = _f(FCR, 26)

# S1
F_S1_T = _f(FCB, 44)
F_CARD_L = _f(FCB, 28)
F_CARD_BIG = _f(FB, 64)
F_CARD_SUB = _f(FCR, 22)
F_WHY = _f(FCB, 26)
F_BANNER = _f(FCB, 22)
F_DETAIL = _f(FCR, 22)

# S2
F_SEC_T = _f(FCB, 52)
F_NOTE = _f(FCR, 24)
F_LV = _f(FB, 34)
F_LABEL = _f(FCB, 26)
F_TILE_S = _f(FCR, 22)
F_M2 = _f(FB, 56)
F_M3 = _f(FCR, 24)
F_TAG = _f(FCB, 20)
F_BAND = _f(FCB, 25)
F_LV2 = _f(FB, 36)
F_LABEL2 = _f(FCB, 27)
F_M2R = _f(FB, 64)
F_M3R = _f(FCR, 26)
F_TAG2 = _f(FCB, 24)
F_BAND2 = _f(FCB, 24)
F_ROW_L = _f(FCB, 19)
F_ROW_V = _f(FB, 26)
F_STRIP = _f(FCB, 19)
F_LOUCAP = _f(FCR, 18)
F_ROW_V2 = _f(FB, 34)
F_STRIP2 = _f(FCB, 24)

# S3
F_TINY = _f(FCB, 20)
F_TOPP = _f(FB, 22)
F_TTL = _f(FB, 23)
F_DYN = _f(FB, 24)
F_ARROW = _f(FB, 32)
F_BIGT = _f(FB, 54)
F_SM1 = _f(FCB, 25)
F_SM2 = _f(FCR, 24)

# S4
SKY = (109, 204, 242)
SAND = (249, 160, 123)
F_D1 = _f(FB, 24)
F_DT = _f(FCB, 76)
F_DSUB = _f(FCR, 32)
F_DSM = _f(FCR, 26)
F_DROW = _f(FB, 20)
F_DVAL = _f(FB, 44)


# ====================================================================== S0 hook
S0_N = 192


def _hero_src(kind):
    if kind == 0:  # Nailong: Macarena reel frame
        return CNV.shot("reel_macarena", 28), (908, 584, 640, 768)
    if kind == 1:  # VRoid avatar: Gangnam Style
        p = os.path.join(ANIME, "seq", "12_Gangnam_Style", "0060.png")
        return load_rgb(p, 1280, 720), (648, 340, 470, 564)
    p = os.path.join(REAL, "xbot", "showcase", "clips", "walk", "seq", "0008.png")  # Xbot chibi
    return load_rgb(p, 1280, 720), (935, 430, 417, 500)


@lru_cache(maxsize=8)
def _polaroid(kind, label):
    src, crop = _hero_src(kind)
    pw, ph = 250, 300
    piece = crop_fill(src, None, crop, (pw, ph))
    cw_, ch_ = pw + 18, ph + 78
    card = Image.new("RGBA", (cw_, ch_), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, cw_ - 1, ch_ - 1], radius=26, fill=(255, 255, 255, 255))
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], radius=18, fill=255)
    card.paste(piece, (9, 9), mask)
    f = _f(FCB, 20)
    bb = d.textbbox((0, 0), label, font=f)
    tx = (cw_ - tw(d, label, f, 1.0)) / 2.0
    ty = ph + 9 + (60 - (bb[3] - bb[1])) / 2.0 - bb[1] - 2
    draw_tr(d, (tx, ty), label, f, INK, 1.0)
    pad_s = 44
    out = Image.new("RGBA", (cw_ + pad_s * 2, ch_ + pad_s * 2 + 14), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad_s, pad_s + 12, pad_s + cw_, pad_s + ch_ + 12], radius=26,
                                         fill=(70, 50, 15, 85))
    sh = sh.filter(ImageFilter.GaussianBlur(15))
    out.alpha_composite(sh)
    out.alpha_composite(card, (pad_s, pad_s))
    return out


def _place(img, spr, cx, cy, angle, scale, alpha):
    if alpha <= 0.01:
        return img
    w, h = spr.size
    if abs(scale - 1.0) > 0.004:
        spr = spr.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    if angle:
        spr = spr.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        r, g, b, a = spr.split()
        a = a.point(lambda v: int(v * alpha))
        spr = Image.merge("RGBA", (r, g, b, a))
    base = img.convert("RGBA")
    base.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))
    return base.convert("RGB")


# (kind, label, cx, cy, angle, start frame) — centre card is drawn last (on top)
_CARDS = [
    (1, "VROID · ANIME", 1298, 308, -8, 56),
    (2, "XBOT · CHIBI", 1724, 466, 8, 72),
    (0, "NAILONG · 2-HEAD", 1514, 394, 0, 40),
]


def sec0(lf, n):
    img = cream_blob_bg("tr").copy()
    for kind, label, cx, cy, ang, st in _CARDS:
        t = clamp01((lf - st) / 20.0)
        if t <= 0:
            continue
        sc = 0.78 + 0.22 * ease(t) + 0.05 * math.sin(math.pi * t)
        img = _place(img, _polaroid(kind, label), cx, cy, ang, sc, clamp01(t * 1.8))
    dr = ImageDraw.Draw(img, "RGBA")

    a0 = ease((lf - 2) / 12.0)
    if a0 > 0:
        chip_d(dr, 110, 232 - int((1 - a0) * 16), "CS440 · MOTION RETARGETING", F_CHIP, fg=WHITE, bg=NAVY, alpha=a0)

    a1 = ease((lf - 6) / 16.0)
    if a1 > 0:
        draw_tr(dr, (104, 296 + int((1 - a1) * 40)), "EVERY BODY", F_HUGE, INK + (int(255 * a1),), tracking=2)

    a2 = ease((lf - 16) / 14.0)
    tw2 = tw(dr, "DANCES", F_HUGE, 2)
    if a2 > 0:
        dr.rounded_rectangle([112, 480, 112 + int((tw2 + 46) * a2), 656], radius=10, fill=YEL + (255,))
    a2b = ease((lf - 22) / 16.0)
    if a2b > 0:
        dy2 = int((1 - ease((lf - 18) / 16.0)) * 40)
        draw_tr(dr, (104, 456 + dy2), "DANCES", F_HUGE, INK + (int(255 * a2b),), tracking=2)

    a3 = ease((lf - 34) / 14.0)
    if a3 > 0:
        dy3 = int((1 - a3) * 20)
        dr.text((110, 712 + dy3), "One Mixamo clip. Any body. Any proportion.", font=F_CN_SUB, fill=INK + (int(255 * a3),))

    a4 = ease((lf - 46) / 14.0)
    if a4 > 0:
        dy4 = int((1 - a4) * 16)
        dr.text((112, 790 + dy4), "Proportion normalization → root motion → foot-lock IK → contact-aware grounding → rolling ankle → skin & floor clearance",
                font=F_META1, fill=MUTED + (int(255 * a4),))
        dr.text((112, 832 + dy4), "Nailong (2-head) · Xbot / Soldier · VRoid anime avatars — Blender EEVEE renders, every number measured",
                font=F_META1, fill=MUTED + (int(255 * a4),))
    return finish(img, lf, n, lf, fade_out=10)


# ====================================================================== S1 crash
S1_N = 256
S1_CARDS = [
    ("01 · Foot sinks in", "9.8 mm", "m3 grounding error: foot sinks below floor", 30),
    ("02 · Stance foot slides", "0.692", "m2 sliding ÷ height: every step skates on ice", 84),
    ("03 · Arm clips belly", "5.7 cm", "arm sinks into belly skin: mean depth (max 7.3 cm)", 138),
]


def sec1(lf, n):
    img = CNV.shot("walk_L0", lf).copy()
    dr = ImageDraw.Draw(img, "RGBA")
    dr.rounded_rectangle([64, 96, 700, 1010], radius=40, fill=(255, 253, 247, 236),
                         outline=(240, 232, 214, 255), width=2)
    draw_tr(dr, (104, 132), "01 / THE PROBLEM", F_CHIP, ORG + (255,), tracking=2.0)
    dr.text((104, 172), "The crash test", font=F_S1_T, fill=INK + (255,))
    dr.text((104, 240), "Mixamo walk copied verbatim onto a 2-head dragon", font=F_CARD_SUB, fill=MUTED + (255,))

    y = 300
    for title, big, sub, st in S1_CARDS:
        a = ease((lf - st) / 16.0)
        dy = int((1 - a) * 26)
        if a > 0:
            aa = int(255 * a)
            dr.rounded_rectangle([96, y + dy, 668, y + dy + 148], radius=24, fill=(255, 255, 255, int(240 * a)),
                                 outline=(236, 226, 208, aa), width=2)
            dr.rounded_rectangle([96, y + dy, 108, y + dy + 148], radius=6, fill=ORG + (aa,))
            dr.text((130, y + 12 + dy), title, font=F_CARD_L, fill=INK + (aa,))
            dr.text((130, y + 52 + dy), big, font=F_CARD_BIG, fill=ORG + (aa,))
            bw = dr.textlength(big, font=F_CARD_BIG)
            subx = int(130 + bw + 18)
            for j, ln in enumerate(_word_wrap(dr, sub, F_CARD_SUB, 646 - 22 - subx)[:2]):
                dr.text((subx, y + 66 + dy + j * 32), ln, font=F_CARD_SUB, fill=MUTED + (aa,))
        y += 166

    a = ease((lf - 200) / 16.0)
    if a > 0:
        aa = int(255 * a)
        dr.rounded_rectangle([96, 812, 668, 956], radius=24, fill=NAVY + (int(246 * a),))
        dr.text((124, 828), "Why?", font=F_WHY, fill=YEL + (aa,))
        dr.text((124, 870), "Mocap was recorded on 8-head humans;", font=F_BANNER, fill=WHITE + (aa,))
        dr.text((124, 906), "Nailong is 2-head: round belly, short legs.", font=F_BANNER, fill=WHITE + (aa,))

    a_f = ease((lf - 30) / 16.0)
    if a_f > 0:
        dr.text((1310, 1000), "L0 · naive retarget · WALK loop (24 fps)", font=F_DETAIL, fill=MUTED + (int(230 * a_f),))
    return finish(img, lf, n, 192 + lf, fade_out=8)


# ================================================================ S2 L0-L4 fix
S2_N = 320
S2A_N = 192

# Fixed crop windows on the 1920x1080 stage frames (cx, cy, cw, ch).  Chosen so the
# whole walk / run stays inside the same window on every level: L0 never leaves its
# spot while L2-L4 travel across the frame -> root motion reads as travel.
_WALK_CROP = (925, 660, 840, 840)    # x 505..1345, y 240..1080
_RUN_CROP = (908, 710, 946, 740)     # x 435..1381, y 340..1080
_LOUPE_SRC = 190.0                   # HD px shown inside the circular arm-vs-belly zoom
_LOUPE_DX, _LOUPE_DY = 82.0, 22.0    # zoom centre relative to the Spine2 projection (HD px)
_LOUPE_D = 150


@lru_cache(maxsize=1)
def _ov2():
    with open(os.path.join(WORK, "overlay_v2.json"), encoding="utf8") as f:
        return json.load(f)


def _crop_map(crop, size, ox, oy):
    """Normalised frame coords (u, v) -> absolute pixel inside a fixed card crop."""
    cx, cy, cw, ch = crop
    x0, y0 = cx - cw / 2.0, cy - ch / 2.0
    sx, sy = size[0] / float(cw), size[1] / float(ch)
    return lambda uv: (ox + (uv[0] * 1920.0 - x0) * sx, oy + (uv[1] * 1080.0 - y0) * sy)


def _ring(dr, x, y, r, col, a=1.0):
    """Landing-anchor ring: white halo, colour ring, white eye."""
    al = int(255 * a)
    dr.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, al))
    r2 = r - 3.0
    dr.ellipse([x - r2, y - r2, x + r2, y + r2], fill=col + (al,))
    r3 = r - 6.3
    dr.ellipse([x - r3, y - r3, x + r3, y + r3], fill=(255, 255, 255, al))


def _dotp(dr, x, y, r, col, a=1.0):
    al = int(255 * a)
    dr.ellipse([x - r - 1.8, y - r - 1.8, x + r + 1.8, y + r + 1.8], fill=(255, 255, 255, al))
    dr.ellipse([x - r, y - r, x + r, y + r], fill=col + (al,))


def _feet_overlay(dr, mp, fr, ring_r=12.0, dot_r=4.2, a=1.0):
    """Ring = where the stance foot landed; dot = where it is now; line = how far it slid."""
    for si, ak, gk in ((0, "aL", "fl"), (1, "aR", "fr")):
        g = fr[gk]
        if not g:
            continue
        gx, gy = mp(g)
        anc = fr[ak]
        if fr["st"][si] and anc:
            ax, ay = mp(anc)
            drift = math.hypot(gx - ax, gy - ay)
            col = ORG if drift > ring_r * 0.32 else GRN
            if drift > 1.4:
                dr.line([ax, ay, gx, gy], fill=(255, 255, 255, int(235 * a)), width=7)
                dr.line([ax, ay, gx, gy], fill=col + (int(255 * a),), width=3)
            _ring(dr, ax, ay, ring_r, col, a)
            _dotp(dr, gx, gy, dot_r, col, a)
        else:  # swing foot: quiet grey dot
            dr.ellipse([gx - dot_r, gy - dot_r, gx + dot_r, gy + dot_r], fill=(255, 255, 255, int(170 * a)))
            dr.ellipse([gx - dot_r + 1.7, gy - dot_r + 1.7, gx + dot_r - 1.7, gy + dot_r - 1.7],
                       fill=NAVY + (int(150 * a),))


def _lz_text(fr, compact=False):
    mm = fr["lz"] * 1000.0
    if compact:
        if mm <= -1.5:
            return "f%02d · %d mm below floor" % (fr["k"], int(round(-mm))), ORG, WHITE
        if mm >= 1.5:
            return "f%02d · %d mm above floor" % (fr["k"], int(round(mm))), YEL, INK
        return "f%02d · grounded · 0.0 mm" % fr["k"], GRN, WHITE
    if mm <= -1.5:
        return "f%02d · foot %d mm below floor" % (fr["k"], int(round(-mm))), ORG, WHITE
    if mm >= 1.5:
        return "f%02d · foot %d mm above floor" % (fr["k"], int(round(mm))), YEL, INK
    return "f%02d · feet grounded · 0.0 mm" % fr["k"], GRN, WHITE


@lru_cache(maxsize=120)
def _loupe_sprite(seqname, idx):
    hp = _ov2()[seqname]["frames"][idx]["hp"]
    hx, hy = hp[0] * 1920.0 + _LOUPE_DX, hp[1] * 1080.0 + _LOUPE_DY
    src = int(_LOUPE_SRC)
    x0 = max(0, min(1920 - src, int(round(hx - src / 2.0))))
    y0 = max(0, min(1080 - src, int(round(hy - src / 2.0))))
    piece = CNV.shot(seqname, idx).crop((x0, y0, x0 + src, y0 + src)).resize((_LOUPE_D, _LOUPE_D), Image.LANCZOS)
    pad = 5
    spr = Image.new("RGBA", (_LOUPE_D + 2 * pad, _LOUPE_D + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(spr)
    d.ellipse([0, 0, spr.width - 1, spr.height - 1], fill=(255, 255, 255, 255))
    m = Image.new("L", (_LOUPE_D, _LOUPE_D), 0)
    ImageDraw.Draw(m).ellipse([0, 0, _LOUPE_D - 1, _LOUPE_D - 1], fill=255)
    spr.paste(piece, (pad, pad), m)
    d.ellipse([1, 1, spr.width - 2, spr.height - 2], outline=NAVY + (215,), width=2)
    return spr


def _legend(dr, x_right, y, a=1.0):
    """Right-aligned legend for the stage overlay: ring / dot / drift line."""
    f = F_NOTE
    segs = (("where the stance foot landed", "ring"), ("foot now", "dot"), ("gap = slide", "line"))
    iw = {"ring": 30, "dot": 32, "line": 46}
    gap = 26
    total = sum(iw[k] + 8 + tw(dr, s, f, 0.2) for s, k in segs) + gap * (len(segs) - 1)
    x = x_right - total
    al = int(255 * a)
    cy = y + 16
    for s, k in segs:
        if k == "ring":
            _ring(dr, x + 15, cy, 12.0, GRN, a)
        elif k == "dot":
            _dotp(dr, x + 15, cy, 6.0, GRN, a)
        else:
            dr.line([x + 2, cy, x + 42, cy], fill=(255, 255, 255, int(235 * a)), width=7)
            dr.line([x + 2, cy, x + 42, cy], fill=ORG + (al,), width=3)
        draw_tr(dr, (x + iw[k] + 8, y), s, f, MUTED + (al,), 0.2)
        x += iw[k] + 8 + tw(dr, s, f, 0.2) + gap


_WALK_CARDS = [
    # seq, level, label, m2 prev -> now, m3 prev -> now, m2 col, m3 col, arm col, chip, chip fg, chip bg
    ("walk_L0", "L0", "direct apply", 0.692, 0.692, 9.8, 9.8, ORG, INK, ORG, "worst slide", WHITE, ORG),
    ("walk_L2", "L2", "+ root motion", 0.692, 0.279, 9.8, 9.8, INK, INK, ORG, "slide −60%", INK, YEL),
    ("walk_L3", "L3", "+ foot-lock IK", 0.279, 0.000, 9.8, 17.1, INK, INK, ORG, "slide → 0", INK, YEL),
    ("walk_L4", "L4", "+ grounding", 0.000, 0.000, 17.1, 0.0, GRN, GRN, ORG, "grounded", INK, YEL),
    ("walk_L5", "L5", "+ skin clearance", 0.000, 0.000, 0.0, 0.2, GRN, GRN, GRN, "cleared", WHITE, GRN),
]


def _sec2_walk(lf):
    img = cream_bg().copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 40), "02 / ABLATION · WALK", F_CHIP, ORG + (255,), tracking=2.0)
    dr.text((96, 72), "L0 → L5: five steps, one fixed stage", font=F_SEC_T, fill=INK + (255,))
    dr.text((1824, 70), "real_pipeline output · fixed camera · one crop for all five cards",
            font=F_NOTE, fill=MUTED + (255,), anchor="rt")
    _legend(dr, 1824, 104, 1.0)

    ov = _ov2()
    y, cw, gap, ch = 190, 328, 22, 740
    img_s = cw - 20
    for i, (seqname, lv, label, m2p, m2c, m3p, m3c, m2col, m3col, armcol, tag, tagfg, tagbg) in enumerate(_WALK_CARDS):
        x = 96 + i * (cw + gap)
        a = ease((lf - i * 22) / 18.0)
        dy = int((1 - a) * 30)
        if a <= 0:
            continue
        yy = y + dy
        aa = int(255 * a)
        dr.rounded_rectangle([x, yy, x + cw, yy + ch], radius=28, fill=(255, 255, 255, int(242 * a)),
                             outline=LINE + (aa,), width=2)
        frames = ov[seqname]["frames"]
        idx = lf % len(frames)
        fr = frames[idx]
        piece = crop_fill(CNV.shot(seqname, idx), None, _WALK_CROP, (img_s, img_s))
        mask = Image.new("L", piece.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, piece.width, piece.height], radius=20, fill=aa)
        img.paste(piece, (x + 10, yy + 10), mask)
        dr = ImageDraw.Draw(img, "RGBA")
        mp = _crop_map(_WALK_CROP, (img_s, img_s), x + 10, yy + 10)
        # marker for the zoomed region on the stage image
        hx, hy = mp((fr["hp"][0] + _LOUPE_DX / 1920.0, fr["hp"][1] + _LOUPE_DY / 1080.0))
        rad = _LOUPE_SRC * 0.5 * img_s / float(_WALK_CROP[2])
        dr.ellipse([hx - rad, hy - rad, hx + rad, hy + rad], outline=(255, 255, 255, int(215 * a)), width=3)
        dr.ellipse([hx - rad - 2, hy - rad - 2, hx + rad + 2, hy + rad + 2], outline=NAVY + (int(150 * a),), width=2)
        _feet_overlay(dr, mp, fr, a=a)
        if a > 0.85:
            ca = (a - 0.85) / 0.15 if a < 1 else 1.0
            chip_d(dr, x + cw - 16, yy + 18, tag, F_TAG, fg=tagfg, bg=tagbg, pad=(11, 6), radius=10,
                   tracking=0.4, alpha=ca, anchor="r")
        # header
        dr.text((x + 20, yy + 326), lv, font=F_LV, fill=INK + (aa,))
        dr.text((x + 74, yy + 334), label, font=F_LABEL, fill=MUTED + (aa,))
        # circular arm-vs-belly zoom
        spr = _loupe_sprite(seqname, idx)
        msk = spr.split()[3]
        if a < 1.0:
            msk = msk.point(lambda v: int(v * a))
        img.paste(spr, (x + 8, yy + 380), msk)
        dr = ImageDraw.Draw(img, "RGBA")
        roll = 1.0 if i == 0 else ease((lf - i * 22) / 22.0)
        if i == 4 and roll >= 0.5:
            cap, capcol = "arm × belly zoom · outside (0.05 mm)", GRN
        else:
            cap, capcol = "arm × belly zoom · 5.7 cm inside", ORG
        dr.text((x + 14, yy + 548), cap, font=F_LOUCAP, fill=capcol + (aa,))
        # metrics
        m2s = "%.3f" % lerp(m2p, m2c, roll)
        m3s = "%.1f mm" % lerp(m3p, m3c, roll)
        if i == 4:
            av = lerp(56.7, 0.05, roll)
            arms = ("%.1f mm" % av) if av >= 10 else ("%.2f mm" % av)
        else:
            arms = "56.7 mm"
        mx = x + 178
        dr.text((mx, yy + 392), "m2 slide", font=F_TILE_S, fill=MUTED + (aa,))
        dr.text((mx - 2, yy + 414), m2s, font=F_M2, fill=m2col + (aa,))
        dr.text((x + 22, yy + 604), "m3 ground", font=F_ROW_L, fill=MUTED + (aa,), anchor="ls")
        dr.text((x + cw - 18, yy + 604), m3s, font=F_ROW_V, fill=m3col + (aa,), anchor="rs")
        dr.text((x + 22, yy + 646), "arm depth", font=F_ROW_L, fill=MUTED + (aa,), anchor="ls")
        dr.text((x + cw - 18, yy + 646), arms, font=F_ROW_V, fill=armcol + (aa,), anchor="rs")
        # live foot-height strip
        txt, bg, fg = _lz_text(fr, compact=True)
        chip_d(dr, x + 14, yy + 672, txt, F_STRIP, fg=fg, bg=bg, pad=(14, 8), radius=13, tracking=0.2, alpha=a)

    a = ease((lf - 118) / 18.0)
    if a > 0:
        dr.rounded_rectangle([96, 962, 1824, 1034], radius=20, fill=NAVY + (int(242 * a),))
        dr.text((128, 980), "walk: slide 0.692 → 0.000 (−100%) · grounding 9.8 → 0.2 mm · arm depth 56.7 → 0.05 mm (max 73.1 → 1.4 mm) · leg below floor 63.0 → 0.1 mm",
                font=F_BAND, fill=WHITE + (int(255 * a),))
    return img


_RUN_CARDS = [
    # seq, level, label, m2 col, chip, chip fg, chip bg
    ("run_L0", "L0", "direct apply", ORG, "worst slide", WHITE, ORG),
    ("run_L5", "L5", "root motion + grounding + clearance", GRN, "slide −100% · cleared", WHITE, GRN),
]


def _sec2_run(lb):
    img = cream_bg().copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 36), "02 / ABLATION · RUN", F_CHIP, ORG + (255,), tracking=2.0)
    dr.text((96, 68), "RUN: the same fix, the same stage", font=F_SEC_T, fill=INK + (255,))
    dr.text((1824, 92), "run has sparser stance frames (5 + 7) · same fixed crop on both cards",
            font=F_NOTE, fill=MUTED + (255,), anchor="rt")

    ov = _ov2()
    x, y, cw, img_w, img_h, ch = 110, 146, 826, 806, 630, 860
    roll = ease((lb - 28) / 30.0)
    for i, (seqname, lv, label, m2col, tag, tagfg, tagbg) in enumerate(_RUN_CARDS):
        a = ease((lb - i * 24) / 18.0)
        dy = int((1 - a) * 26)
        if a > 0:
            aa = int(255 * a)
            dr.rounded_rectangle([x, y + dy, x + cw, y + dy + ch], radius=32, fill=(255, 255, 255, int(242 * a)),
                                 outline=LINE + (aa,), width=2)
            frames = ov[seqname]["frames"]
            idx = lb % len(frames)
            fr = frames[idx]
            piece = crop_fill(CNV.shot(seqname, idx), None, _RUN_CROP, (img_w, img_h))
            mask = Image.new("L", piece.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle([0, 0, piece.width, piece.height], radius=22, fill=aa)
            img.paste(piece, (x + 10, y + 10 + dy), mask)
            dr = ImageDraw.Draw(img, "RGBA")
            mp = _crop_map(_RUN_CROP, (img_w, img_h), x + 10, y + 10 + dy)
            _feet_overlay(dr, mp, fr, ring_r=15.0, dot_r=5.6, a=a)
            if a > 0.6:
                chip_d(dr, x + cw - 26, y + 26 + dy, tag, F_TAG2, fg=tagfg, bg=tagbg, pad=(14, 8),
                       radius=12, alpha=(a - 0.6) / 0.4, anchor="r")
            ty = y + 640 + dy
            dr.text((x + 28, ty + 8), lv, font=F_LV2, fill=INK + (aa,))
            dr.text((x + 92, ty + 16), label, font=F_LABEL2, fill=MUTED + (aa,))
            if i == 0:
                m2s, m3s, arms = "0.385", "7.3 mm", "37.4 mm"
            else:
                m2s = "%.4f" % lerp(0.385, 0.000, roll)
                m3s = "%.1f mm" % lerp(7.3, 1.9, roll)
                av = lerp(37.4, 0.15, roll)
                arms = ("%.1f mm" % av) if av >= 10 else ("%.2f mm" % av)
            dr.text((x + 30, ty + 72), "m2 slide", font=F_M3R, fill=MUTED + (aa,), anchor="ls")
            dr.text((x + 28, ty + 138), m2s, font=F_M2R, fill=m2col + (aa,), anchor="ls")
            dr.text((x + 400, ty + 90), "m3 grounding" if i == 0 else "m3 foot hover", font=F_M3R, fill=MUTED + (aa,), anchor="ls")
            dr.text((x + 798, ty + 90), m3s, font=F_ROW_V2, fill=INK + (aa,), anchor="rs")
            dr.text((x + 400, ty + 136), "arm depth", font=F_M3R, fill=MUTED + (aa,), anchor="ls")
            dr.text((x + 798, ty + 136), arms, font=F_ROW_V2, fill=(GRN if i == 1 else ORG) + (aa,), anchor="rs")
            txt, bg, fg = _lz_text(fr)
            chip_d(dr, x + 28, ty + 152, txt, F_STRIP2, fg=fg, bg=bg, pad=(16, 8), radius=14, tracking=0.4, alpha=a)
        x += cw + 48

    a = ease((lb - 78) / 18.0)
    if a > 0:
        aa = int(255 * a)
        dr.rounded_rectangle([110, 1008, 1810, 1074], radius=18, fill=NAVY + (int(240 * a),))
        dr.text((140, 1012), "run: slide 0.385 → 0.000 (−100%) · arm depth 37.4 → 0.15 mm (max 49.5 → 1.7 mm) · leg below floor 64.3 → 0.0 mm",
                font=F_BAND2, fill=WHITE + (aa,))
        dr.text((140, 1044), "floor solve holds the soles ≤ 22.3 mm above the floor at the worst frame (mean 1.9 mm) so no skin dips below z = 0",
                font=_f(FCB, 18), fill=(198, 208, 224, aa))
    return img


def sec2(lf, n):
    img = _sec2_walk(lf) if lf < S2A_N else _sec2_run(lf - S2A_N)
    return finish(img, lf, n, 448 + lf, fade_out=8)


# ============================================================ S3 real rigs 2-up
S3_N = 320
REAL_PLAY = [("xbot", "walk", 60), ("xbot", "run", 44), ("xbot", "idle", 26), ("xbot", "agree", 26),
             ("xbot", "headShake", 26), ("soldier", "Walk", 48), ("soldier", "Run", 44), ("soldier", "Idle", 46)]
REAL_ST = []
_acc = 0
for _p in REAL_PLAY:
    REAL_ST.append(_acc)
    _acc += _p[2]
assert _acc == S3_N, _acc


@lru_cache(maxsize=4)
def _clips_doc(stem):
    with open(os.path.join(REAL, stem, "showcase", "clips.json"), encoding="utf8") as f:
        return json.load(f)


def _clip_meta(stem, key):
    for c in _clips_doc(stem)["clips"]:
        if c["key"] == key:
            return c
    raise KeyError(key)


def _pretty_prop(p):
    head, _, body = p.partition(":")
    parts = [t.strip().replace(" x", " ×") for t in body.split(",")]
    return "%s (%s)" % (head.strip(), " · ".join(parts))


def _arrow_v(dr, x, y_foot, y_ground, color):
    dr.line([x, y_foot + 10, x, y_ground - 10], fill=color, width=4)
    dr.polygon([(x, y_ground), (x - 10, y_ground - 15), (x + 10, y_ground - 15)], fill=color)
    dr.polygon([(x, y_foot), (x - 10, y_foot + 15), (x + 10, y_foot + 15)], fill=color)


def sec3(lf, n):
    i = len(REAL_PLAY) - 1
    for j in range(len(REAL_PLAY)):
        if lf < REAL_ST[j] + REAL_PLAY[j][2]:
            i = j
            break
    stem, key, dur = REAL_PLAY[i]
    k = lf - REAL_ST[i]
    doc = _clips_doc(stem)
    meta = _clip_meta(stem, key)
    fr = meta["frames"]
    ks = k % fr
    pseq = os.path.join(REAL, stem, "showcase", "clips", key, "seq")
    img = load_rgb(os.path.join(pseq, "%04d.png" % ks), W, H)
    img = Image.alpha_composite(img.convert("RGBA"), plate_bottom()).convert("RGB")
    dr = ImageDraw.Draw(img, "RGBA")

    A = doc["annot"]
    a2, b2 = A["z_to_py"][0] * 1.5, A["z_to_py"][1] * 1.5
    ground_py = A["ground_py"] * 1.5
    x_naive, x_full = A["x_px"]["naive"] * 1.5, A["x_px"]["full"] * 1.5
    z = meta["per_frame_float_m"][ks]
    kept = meta["per_frame_contact_m"][ks]
    on = meta["contact"][ks]
    foot_py = a2 * z + b2

    dr.line([0, ground_py, W, ground_py], fill=NAVY + (85,), width=2)
    chip_d(dr, W - 24, ground_py - 44, "z = 0 · floor", F_TINY, fg=NAVY, bg=(255, 255, 255, 228),
           pad=(12, 5), radius=8, tracking=0.6, anchor="r")

    chip_d(dr, W / 2, 20, "REAL RIGS · NAIVE vs CONTACT-AWARE", F_TOPP, fg=WHITE, bg=NAVY,
           pad=(26, 11), radius=20, tracking=1.8, alpha=0.95, anchor="c")
    chip_d(dr, W - 24, 22, "%s · %02d / %02d" % (stem.upper(), i + 1, len(REAL_PLAY)), F_TOPP, fg=INK,
           bg=(255, 255, 255, 235), pad=(18, 9), radius=16, tracking=1.2, anchor="r")

    _, w1, h1 = chip_d(dr, 24, 24, "NAIVE · rotations copied verbatim", F_TTL, fg=WHITE, bg=ORG,
                       pad=(20, 11), radius=14, tracking=0.8, alpha=0.96)
    chip_d(dr, 24, 24 + h1 + 10, "floats %.1f cm" % (z * 100.0), F_DYN, fg=ORG, bg=(255, 255, 255, 242),
           pad=(18, 9), radius=14, tracking=0.6)

    _, w2, h2 = chip_d(dr, W - 24, 24, "FULL · contact-aware grounding", F_TTL, fg=WHITE, bg=GRN,
                       pad=(20, 11), radius=14, tracking=0.8, alpha=0.96, anchor="r")
    dyn = ("contact error %.1f mm" % max(0.0, kept * 1000.0)) if on else ("air kept %.1f cm" % (kept * 100.0))
    chip_d(dr, W - 24, 24 + h2 + 10, dyn, F_DYN, fg=GRN, bg=(255, 255, 255, 242),
           pad=(18, 9), radius=14, tracking=0.6, anchor="r")

    gap = ground_py - foot_py
    if gap > 10:
        ax_ = 990
        _arrow_v(dr, ax_, foot_py, ground_py, ORG + (240,))
        dr.text((ax_ + 22, (foot_py + ground_py) / 2.0 - 20), "%.0f cm" % (z * 100.0), font=F_ARROW,
                fill=ORG + (255,))
    if on:
        tx, ty = x_full + 2, ground_py - 34
        dr.ellipse([tx - 24, ty - 24, tx + 24, ty + 24], fill=(255, 255, 255, 228))
        dr.line([tx - 11, ty + 1, tx - 3, ty + 10], fill=GRN + (255,), width=6)
        dr.line([tx - 3, ty + 10, tx + 13, ty - 10], fill=GRN + (255,), width=6)

    y0 = 884
    dr.text((44, y0), meta["en"], font=F_BIGT, fill=INK + (255,))
    twt = tw(dr, meta["en"], F_BIGT, 1.0)
    dr.rectangle([46, y0 + 66, 46 + 66, y0 + 72], fill=ORG + (255,))
    xm = int(44 + twt + 38)
    dr.text((xm, y0 + 2), "%s · %s" % (stem.capitalize(), _pretty_prop(doc["target"]["proportions"])),
            font=F_SM1, fill=INK + (255,))
    dr.text((xm, y0 + 40), "naive %.1f cm float · contact error %.1f mm · contact frames %d/%d" % (
        meta["naive_err_m"] * 100.0, max(0.0, meta["contact_err_m"] * 1000.0), meta["contact_frames"], meta["frames"]),
        font=F_SM2, fill=MUTED + (255,))

    if k < 4:
        img = Image.blend(Image.new("RGB", (W, H), FADE_COL), img, 0.78 + 0.22 * (k / 4.0))
    return finish(img, lf, n, 768 + lf, fade_out=8)


# ============================================================= S4 E5 deep dive
S4_N = 384


def _e5_frame(name, idx, cnt):
    p = os.path.join(ASSETS, name, "%05d.png" % min(idx, cnt - 1))
    return load_rgb(p, W, H).copy()


def _e5_slate(lf):
    img = Image.new("RGB", (W, H), DARK)
    dr = ImageDraw.Draw(img, "RGBA")
    a = ease(lf / 10.0)
    a2 = ease((lf - 5) / 10.0)
    a3 = ease((lf - 10) / 10.0)
    if a > 0:
        chip_d(dr, 110, 228 + int((1 - a) * 14), "04 / DEEP DIVE · E5", F_D1, fg=DARK, bg=TEAL,
               pad=(24, 11), radius=12, tracking=2.2, alpha=a)
    if a > 0:
        dr.text((100, 296 + int((1 - a) * 26)), "Pinning the ankle", font=F_DT, fill=WHITE + (int(255 * a),))
    if a2 > 0:
        dr.text((100, 392 + int((1 - a2) * 26)), "is not enough.", font=F_DT, fill=TEAL + (int(255 * a2),))
    if a3 > 0:
        aa = int(255 * a3)
        dr.rectangle([106, 528, 106 + int(130 * a3), 534], fill=TEAL + (255,))
        dr.text((106, 556), "E5 · why the sole still slides — and how a rolling anchor fixes it.",
                font=F_DSUB, fill=(198, 208, 224, aa))
        dr.text((106, 614), "3 treatments · same walk clip · Xbot chibi at 0.25×", font=F_DSM,
                fill=(128, 146, 170, aa))
    rows = [("1 · UNCORRECTED", "40.24 mm", SAND), ("2 · FIXED ANKLE", "7.65 mm", SKY),
            ("3 · ROLLING ANCHOR", "1.10 mm", TEAL)]
    for i, (lab, val, col) in enumerate(rows):
        ar = ease((lf - 8 - i * 3) / 8.0)
        if ar <= 0:
            continue
        x0, y0 = 1180, 262 + i * 120
        aa = int(255 * ar)
        dy = int((1 - ar) * 18)
        dr.rounded_rectangle([x0, y0 + dy, 1824, y0 + dy + 100], radius=18, fill=(17, 30, 50, int(235 * ar)),
                             outline=(44, 66, 92, aa), width=2)
        dr.rounded_rectangle([x0, y0 + 18 + dy, x0 + 8, y0 + 82 + dy], radius=4, fill=col + (aa,))
        dr.text((x0 + 30, y0 + 13 + dy), lab, font=F_DROW, fill=(160, 176, 196, aa))
        dr.text((1824 - 28, y0 + 54 + dy), val, font=F_DVAL, fill=col + (aa,), anchor="rm")
    return img


def sec4(lf, n):
    if lf < 28:
        img = _e5_slate(lf)
    elif lf < 178:
        img = _e5_frame("e5_a", lf - 28, 150)
        if lf < 34:
            img = Image.blend(Image.new("RGB", (W, H), DARK), img, ease((lf - 28) / 6.0))
    elif lf < 181:
        u = ease((lf - 177) / 4.0)
        img = Image.blend(_e5_frame("e5_a", 149, 150), _e5_frame("e5_b", lf - 178, 128), u)
    elif lf < 298:
        img = _e5_frame("e5_b", lf - 178, 128)
    elif lf < 301:
        u = ease((lf - 297) / 4.0)
        img = Image.blend(_e5_frame("e5_b", 127, 128), _e5_frame("e5_c", lf - 298, 85), u)
    else:
        img = _e5_frame("e5_c", lf - 298, 85)
    return finish(img, lf, n, 1088 + lf, fade_out=6, fade_in=6, col=FADE_COL, dark=True)
