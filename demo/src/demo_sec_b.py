"""Demo sections 5-8: E5 result, anime all-stars, Nailong showreel, finale."""
import os
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from demo_common import (ANIME, CNV, FADE_COL, FB, FCB, FCR, FR, GRN, H, INK, LINE, MUTED, NAVY, ORG,
                         REAL, W, WHITE, YEL, _f, _word_wrap, card_shadow, chip_d, clamp01, cream_bg,
                         cream_blob_bg, crop_fill, draw_tr, ease, finish, lerp, load_rgb, tw)

F_CHIP = _f(FB, 22)
F_CHIP_C = _f(FCB, 22)

# S5
F_H2 = _f(FCB, 64)
F_T26 = _f(FCB, 26)
F_BIG96 = _f(FB, 112)
F_SUBT = _f(FCR, 26)
F_CHIP48 = _f(FB, 48)
F_AR96 = _f(FB, 96)
F_ROW = _f(FCR, 27)
F_HON_T = _f(FCB, 28)
F_HON_B = _f(FCR, 25)
F_HON_B2 = _f(FCR, 24)
F_HON_F = _f(FCR, 22)

# S6 / S7
F_GHOST = _f(FB, 118)
F_EN = _f(FB, 74)
F_SUB44 = _f(FCB, 44)
F_DET25 = _f(FCR, 25)
F_CNT = _f(FB, 28)
F_NOTE22 = _f(FCR, 22)
F_NS_T = _f(FCB, 76)
F_NS_SUB = _f(FCR, 30)
F_NS_SM = _f(FCR, 26)

# S8
F_TK_T = _f(FCB, 72)
F_TK_SUB = _f(FR, 26)
F_TILE_L8 = _f(FCB, 28)
F_AR50 = _f(FB, 50)
F_DELTA = _f(FCB, 26)
F_TILE_S = _f(FCR, 22)
F_MINI_T = _f(FCB, 20)
F_TK_F1 = _f(FB, 24)
F_TK_F2 = _f(FCR, 21)
F_EC_PILL = _f(FB, 24)
F_EC_T = _f(FB, 152)
F_EC_SUB = _f(FCB, 44)
F_EC_CR = _f(FCR, 24)
FIT_FONTS = {fs: _f(FB, fs) for fs in (62, 58, 54, 50)}
MINI_FONTS = {fs: _f(FB, fs) for fs in (24, 22, 20, 19)}


# ================================================================ S5 E5 result
S5_N = 128


def sec5(lf, n):
    img = cream_blob_bg("br").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 62), "05 / RESULT · SOLE DRIFT", F_CHIP, ORG + (255,), tracking=2.0)
    dr.text((96, 100), "Pin the sole, not just the ankle.", font=F_H2, fill=INK + (255,))

    aA = ease((lf - 4) / 16.0)
    if aA > 0:
        dy = int((1 - aA) * 24)
        aa = int(255 * aA)
        numA = 7.87 * ease((lf - 4) / 24.0)
        dr.rounded_rectangle([96, 252 + dy, 800, 572 + dy], radius=30, fill=(255, 255, 255, aa),
                             outline=LINE + (aa,), width=2)
        dr.text((132, 282 + dy), "FIXED ANKLE · BEFORE", font=F_T26, fill=ORG + (aa,))
        dr.text((128, 336 + dy), "%.2f mm" % numA, font=F_BIG96, fill=ORG + (aa,))
        dr.text((132, 486 + dy), "mean sole drift per support pair", font=F_SUBT, fill=MUTED + (aa,))

    aArr = ease((lf - 12) / 14.0)
    if aArr > 0:
        dr.text((960, 412), "→", font=F_AR96, fill=MUTED + (int(255 * aArr),), anchor="mm")

    aB = ease((lf - 12) / 16.0)
    if aB > 0:
        dy = int((1 - aB) * 24)
        aa = int(255 * aB)
        rB = ease((lf - 24) / 34.0)
        numB = lerp(7.87, 1.21, rB)
        dr.rounded_rectangle([1120, 252 + dy, 1824, 572 + dy], radius=30, fill=(255, 255, 255, aa),
                             outline=LINE + (aa,), width=2)
        dr.text((1156, 282 + dy), "ROLLING ANCHOR · AFTER", font=F_T26, fill=GRN + (aa,))
        dr.text((1152, 336 + dy), "%.2f mm" % numB, font=F_BIG96, fill=GRN + (aa,))
        dr.text((1156, 486 + dy), "mean sole drift per support pair", font=F_SUBT, fill=MUTED + (aa,))

    aC = ease((lf - 60) / 12.0)
    if aC > 0:
        chip_d(dr, 1824 - 26, 252 + 22 + int((1 - aC) * 10), "−85%", F_CHIP48, fg=WHITE, bg=GRN,
               pad=(22, 6), radius=18, tracking=0.5, alpha=aC, anchor="r")

    aRow = ease((lf - 20) / 16.0)
    if aRow > 0:
        dr.text((96, 608), "6 walking cases · 2 rigs (Xbot, Soldier) × 3 proportions (standard, chibi, long-leg) · 80 support pairs · same source frames",
                font=F_ROW, fill=INK + (int(255 * aRow),))

    a1 = ease((lf - 32) / 16.0)
    if a1 > 0:
        dy = int((1 - a1) * 20)
        aa = int(255 * a1)
        dr.rounded_rectangle([96, 676 + dy, 940, 912 + dy], radius=28, fill=(255, 255, 255, aa),
                             outline=LINE + (aa,), width=2)
        dr.text((128, 698 + dy), "UPPER BODY · ARM CLEARANCE (E6, L5)", font=F_HON_T, fill=ORG + (aa,))
        lines = _word_wrap(dr, "18 cells (Xbot 5 clips + Soldier Walk × 3 proportions): frames deeper than 5 mm drop 623 → 0; skin depth 43.5 → 0.18 mm.",
                           F_HON_B, 774)
        for j, ln in enumerate(lines[:3]):
            dr.text((128, 746 + dy + j * 38), ln, font=F_HON_B, fill=INK + (aa,))
        dr.text((128, 866 + dy), "worst frame 123.7 → 2.16 mm · shoulder ≤ 40° · elbow ≤ 20° · hand ≤ 255 mm", font=F_HON_F, fill=MUTED + (aa,))

    a2 = ease((lf - 44) / 16.0)
    if a2 > 0:
        dy = int((1 - a2) * 20)
        aa = int(255 * a2)
        dr.rounded_rectangle([976, 676 + dy, 1824, 912 + dy], radius=28, fill=(255, 255, 255, aa),
                             outline=LINE + (aa,), width=2)
        dr.text((1008, 698 + dy), "WHY IT WORKS", font=F_HON_T, fill=NAVY + (aa,))
        lines = _word_wrap(dr, "A foot rotates about the ankle — so pinning the ankle still lets the sole slide. A small ankle adjustment (rolling anchor) keeps the sole planted.",
                           F_HON_B, 780)
        for j, ln in enumerate(lines[:3]):
            dr.text((1008, 746 + dy + j * 38), ln, font=F_HON_B, fill=INK + (aa,))
        dr.text((1008, 866 + dy), "E5 · rolling anchor · −85% mean sole drift over 80 support pairs", font=F_HON_F, fill=MUTED + (aa,))
    return finish(img, lf, n, 1472 + lf, fade_in=6, fade_out=8)


# ========================================================= S6 anime all-stars
S6_N = 384
ANIME_PLAN = [
    ("01_Cartwheel", "CARTWHEEL", 18, 48),
    ("03_Backflip", "BACKFLIP", 4, 42),
    ("04_Drop_Kick", "DROP KICK", 18, 44),
    ("12_Gangnam_Style", "GANGNAM STYLE", 52, 36),
    ("09_Capoeira", "CAPOEIRA", 8, 40),
    ("05_Macarena_Dance", "MACARENA", 36, 36),
    ("14_Chicken_Dance", "CHICKEN DANCE", 24, 34),
    ("07_Salsa_Dancing", "SALSA", 34, 36),
    ("11_Boxing", "BOXING", 22, 38),
    ("08_Breakdance_Uprock", "BBOY UPROCK", 12, 30),
]
ANIME_ST = []
_acc = 0
for _p in ANIME_PLAN:
    ANIME_ST.append(_acc)
    _acc += _p[3]
assert _acc == S6_N, _acc


@lru_cache(maxsize=1)
def _anime_meta():
    import json
    with open(os.path.join(ANIME, "meta.json"), encoding="utf8") as f:
        return {os.path.basename(it["dir"]): it for it in json.load(f)}


def _pop_card(img, piece, px0, py0, pw, ph, radius=34, outline_w=10, shadow=True):
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, pw, ph], radius=radius, fill=255)
    if shadow:
        img = card_shadow(img, px0, py0, pw, ph, radius=radius, alpha=60, blur=18, dy=12)
    img.paste(piece, (px0, py0), mask)
    dr = ImageDraw.Draw(img, "RGBA")
    dr.rounded_rectangle([px0, py0, px0 + pw, py0 + ph], radius=radius, outline=(255, 255, 255, 255), width=outline_w)
    return img, dr


def sec6(lf, n):
    ci = len(ANIME_PLAN) - 1
    for j in range(len(ANIME_PLAN)):
        if lf < ANIME_ST[j] + ANIME_PLAN[j][3]:
            ci = j
            break
    dirname, en, start, length = ANIME_PLAN[ci]
    lf_c = lf - ANIME_ST[ci]
    it = _anime_meta()[dirname]
    vrm = it["vrm"][-1]
    frames, cf = it["frames"], it["contact_frames"]

    img = cream_blob_bg("br").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 58), "06 / ANIME ALL-STARS · 15 CLIPS × 3 VROID AVATARS", F_CHIP_C, ORG + (255,), tracking=1.2)
    chip_d(dr, W - 96, 50, "%02d / 10" % (ci + 1), F_CNT, fg=WHITE, bg=NAVY, pad=(22, 10), radius=14,
           tracking=1.5, alpha=0.92, anchor="r")

    dr.text((94, 128), "%02d" % (ci + 1), font=F_GHOST, fill=(242, 214, 150, 255))
    y = 292
    for ln in _word_wrap(dr, en, F_EN, 530):
        draw_tr(dr, (96, y), ln, F_EN, INK + (255,), tracking=1)
        y += 88
    dr.rounded_rectangle([98, y + 14, 98 + 150, y + 24], radius=5, fill=YEL + (255,))
    y += 46
    dr.text((96, y), "Avatar %s · %d frames" % (vrm, frames), font=F_SUB44, fill=INK + (255,))
    dr.text((98, y + 62), "contact %d · air %d · hips ×%.2f" % (cf, frames - cf, it["hips_scale"]),
            font=F_DET25, fill=MUTED + (255,))

    note = ["VRoid AvatarSample A / B / C", "contact-aware grounding ON · 1,217 contact frames",
            "52 air frames kept · 1,269 clip frames", "E7: m3 63.0 → 0.0 mm · m2 0.320 → 0.0003 · 1,960/1,968 locks"]
    for i2, ln in enumerate(note):
        dr.text((98, 928 + i2 * 32), ln, font=F_NOTE22,
                fill=(84, 90, 104, 255) if i2 == 0 else MUTED + (255,))

    cx0, cy0, cw, ch = 680, 150, 1146, 720
    sc = 1.0 - 0.045 * (1 - ease(lf_c / 8.0))
    pw, ph = int(cw * sc), int(ch * sc)
    px0 = cx0 + (cw - pw) // 2
    py0 = cy0 + (ch - ph) // 2
    p = os.path.join(ANIME, "seq", dirname, "%04d.png" % (start + lf_c))
    piece = crop_fill(load_rgb(p, 1280, 720), None, (640, 360, 1146, 720), (pw, ph))
    img, dr = _pop_card(img, piece, px0, py0, pw, ph)

    gapx = 8
    avail = cw - gapx * (len(ANIME_PLAN) - 1)
    bx = float(cx0)
    for k in range(len(ANIME_PLAN)):
        bw = avail * ANIME_PLAN[k][3] / float(S6_N)
        dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=(226, 216, 198, 255))
        if k < ci:
            dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=NAVY + (255,))
        elif k == ci:
            lw_k = bw * clamp01(lf_c / float(ANIME_PLAN[k][3] - 1))
            if lw_k > 2:
                dr.rounded_rectangle([bx, 900, bx + lw_k, 908], radius=4, fill=YEL + (255,))
        bx += bw + gapx

    if ci > 0 and lf_c < 4:
        img = Image.blend(img, Image.new("RGB", (W, H), (252, 248, 240)), 0.5 * (1 - lf_c / 4.0))
    return finish(img, lf, n, 1600 + lf, fade_out=10)


# ========================================================= S7 Nailong showreel
S7_N = 384
NAILONG_PRE = 21
REELS = [
    # detail = two lines: (clip / frames / metric, then mean -> mean · max -> max), forearm–hand skin depth
    # upright Mixamo dance clips that sit inside the skin-level arm-clearance solver's range:
    # raw forearm–hand clipping into the torso, solved clean (n5 -> 0, any-arm <= 3.2 mm)
    ("reel_macarena", "MACARENA DANCE", "Clap & hip sway",
     ("raw clip · 78 frames · forearm–hand skin depth", "28.4 → 0.0 mm mean · max 203 → 1.4 mm"), 73),
    ("reel_robot", "ROBOT HIP HOP DANCE", "Popping robot moves",
     ("raw clip · 78 frames · forearm–hand skin depth", "46.8 → 0.3 mm mean · max 186 → 3.1 mm"), 73),
    ("reel_salsa2", "SALSA DANCING", "Latin salsa steps",
     ("raw clip · 78 frames · forearm–hand skin depth", "24.6 → 0.1 mm mean · max 128 → 3.2 mm"), 73),
    ("reel_wave", "WAVE HIP HOP DANCE", "Arm-wave groove",
     ("raw clip · 78 frames · forearm–hand skin depth", "77.7 → 0.2 mm mean · max 181 → 1.8 mm"), 72),
    ("reel_arms", "ARMS HIP HOP DANCE", "Cross-arm groove",
     ("raw clip · 78 frames · forearm–hand skin depth", "68.4 → 0.1 mm mean · max 185 → 1.7 mm"), 72),
]
REEL_ST = []
_acc = 0
for _r in REELS:
    REEL_ST.append(_acc)
    _acc += _r[4]
assert _acc == S7_N - NAILONG_PRE, _acc


_REEL_IDX = [
    ("MACARENA DANCE", "Clap & hip sway", 73, ORG),
    ("ROBOT HIP HOP DANCE", "Popping robot moves", 73, NAVY),
    ("SALSA DANCING", "Latin salsa steps", 73, GRN),
    ("WAVE HIP HOP DANCE", "Arm-wave groove", 72, YEL),
    ("ARMS HIP HOP DANCE", "Cross-arm groove", 72, ORG),
]


def _nailong_slate(lf):
    img = cream_blob_bg("br").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    a = ease(lf / 8.0)
    dy = int((1 - a) * 24)
    dr.rectangle([104, 250, 104 + 96, 257], fill=YEL + (255,))
    draw_tr(dr, (104, 272 + dy), "07 / NAILONG SHOWREEL", F_CHIP_C, ORG + (255,), tracking=2.0)
    dr.text((100, 314 + dy), "Raw mocap.", font=F_NS_T, fill=INK + (255,))
    dr.text((100, 400 + dy), "Arm-cleared.", font=F_NS_T, fill=INK + (255,))
    dr.text((106, 540 + dy), "5 Mixamo clips on the 2-head dragon —",
            font=F_NS_SUB, fill=MUTED + (255,))
    dr.text((106, 584 + dy), "grounding + centring + arm clearance, no foot-lock.", font=F_NS_SUB, fill=MUTED + (255,))
    dr.text((106, 648 + dy), "forearm–hand skin depth 49.2 → 0.1 mm mean (max 203 → 3.2 mm) · 5 clips",
            font=F_NS_SM, fill=MUTED + (255,))
    dr.text((106, 688 + dy), "stress-test showreel · skin-level arm clearance on rendered frames", font=F_NS_SM, fill=MUTED + (255,))

    x0, x1, y0, rh, step = 1140, 1824, 254, 108, 122
    for i, (en, desc, frames, acc) in enumerate(_REEL_IDX):
        ar = ease((lf - 3 - i * 1.4) / 7.0)
        if ar <= 0:
            continue
        y = y0 + i * step + int((1 - ar) * 18)
        aa = int(255 * ar)
        dr.rounded_rectangle([x0, y, x1, y + rh], radius=22, fill=(255, 255, 255, int(238 * ar)),
                             outline=LINE + (aa,), width=2)
        dr.rounded_rectangle([x0, y + 18, x0 + 9, y + rh - 18], radius=4, fill=acc + (aa,))
        dr.text((x0 + 34, y + 16), "%02d · %s" % (i + 1, en), font=F_TILE_L8, fill=INK + (aa,))
        dr.text((x0 + 34, y + 60), desc, font=F_NOTE22, fill=MUTED + (aa,))
        dr.text((x1 - 26, y + rh // 2 - 2), "%d frames" % frames, font=F_CHIP, fill=MUTED + (aa,), anchor="rm")
    return img


def _reel_frame(ci, lf_c):
    seqname, en, desc, detail, ln = REELS[ci]
    img = cream_blob_bg("br").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    draw_tr(dr, (96, 58), "07 / NAILONG SHOWREEL · MIXAMO CLIPS + SKIN-LEVEL ARM CLEARANCE", F_CHIP_C, ORG + (255,), tracking=1.2)
    chip_d(dr, W - 96, 50, "%02d / 05" % (ci + 1), F_CNT, fg=WHITE, bg=NAVY, pad=(22, 10), radius=14,
           tracking=1.5, alpha=0.92, anchor="r")

    dr.text((94, 128), "%02d" % (ci + 1), font=F_GHOST, fill=(242, 214, 150, 255))
    y = 292
    for lnn in _word_wrap(dr, en, F_EN, 530):
        draw_tr(dr, (96, y), lnn, F_EN, INK + (255,), tracking=1)
        y += 88
    dr.rounded_rectangle([98, y + 14, 98 + 150, y + 24], radius=5, fill=YEL + (255,))
    y += 46
    dr.text((96, y), desc, font=F_SUB44, fill=INK + (255,))
    for i2, lnn in enumerate(detail):
        dr.text((98, y + 62 + i2 * 34), lnn, font=F_DET25, fill=MUTED + (255,))

    note = ["Mixamo clips on the 2-head dragon", "grounding + centring + arm clearance,",
            "no foot-lock · stress-test showreel", "skin-level arm clearance ON"]
    for i2, ln2 in enumerate(note):
        dr.text((98, 928 + i2 * 32), ln2, font=F_NOTE22,
                fill=(84, 90, 104, 255) if i2 == 0 else MUTED + (255,))

    cx0, cy0, cw, ch = 680, 150, 1146, 720
    sc = 1.0 - 0.045 * (1 - ease(lf_c / 8.0))
    pw, ph = int(cw * sc), int(ch * sc)
    px0 = cx0 + (cw - pw) // 2
    py0 = cy0 + (ch - ph) // 2
    ch_src = 911.0
    cw_src = ch_src * (cw / ch)
    piece = crop_fill(CNV.shot(seqname, lf_c), None, (960, 560, cw_src, ch_src), (pw, ph))
    img, dr = _pop_card(img, piece, px0, py0, pw, ph)

    gapx = 10
    avail = cw - gapx * (len(REELS) - 1)
    bx = float(cx0)
    for k in range(len(REELS)):
        bw = avail * REELS[k][4] / float(S7_N - NAILONG_PRE)
        dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=(226, 216, 198, 255))
        if k < ci:
            dr.rounded_rectangle([bx, 900, bx + bw, 908], radius=4, fill=NAVY + (255,))
        elif k == ci:
            lw_k = bw * clamp01(lf_c / float(REELS[k][4] - 1))
            if lw_k > 2:
                dr.rounded_rectangle([bx, 900, bx + lw_k, 908], radius=4, fill=YEL + (255,))
        bx += bw + gapx
    return img


def sec7(lf, n):
    if lf < NAILONG_PRE:
        img = _nailong_slate(lf)
        if lf >= NAILONG_PRE - 3:
            img = Image.blend(img, _reel_frame(0, 0), (lf - (NAILONG_PRE - 4)) / 4.0)
        return finish(img, lf, n, 1984 + lf, fade_out=10)
    rl = lf - NAILONG_PRE
    ci = len(REELS) - 1
    for j in range(len(REELS)):
        if rl < REEL_ST[j] + REELS[j][4]:
            ci = j
            break
    lf_c = rl - REEL_ST[ci]
    img = _reel_frame(ci, lf_c)
    if ci > 0 and lf_c < 4:
        img = Image.blend(img, Image.new("RGB", (W, H), (252, 248, 240)), 0.5 * (1 - lf_c / 4.0))
    return finish(img, lf, n, 1984 + lf, fade_out=10)


# ================================================================ S8 finale
S8_N = 384
S8_TAKE_N = 240
EC_N = 144
_S8_TILES = [
    ("WALK slide m2", "0.692", "0.000", "−100%", 18),
    ("RUN slide m2", "0.385", "0.000", "−100%", 32),
    ("Grounding m3", "9.8 mm", "0.2 mm", "−98%", 46),
]
_S8_MINI = [
    ("REAL RIGS", "float 30.8–43.0 cm → 0.0 mm", NAVY),
    ("E5 · ROLLING ANCHOR", "sole drift 7.87 → 1.21 mm", GRN),
    ("E7 · VROID", "15 clips · m3 63.0 → 0.0 mm", YEL),
    ("NAILONG · L5 CLEARANCE", "arm 49.2→0.1 · leg 63.0→0.1 mm", ORG),
]


def _takeaway(lf):
    img = cream_blob_bg("big").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    a0 = ease(lf / 14.0)
    draw_tr(dr, (96, 80), "08 / TAKEAWAY", F_CHIP, ORG + (int(255 * a0),), tracking=2.0)
    a1 = ease((lf - 8) / 16.0)
    if a1 > 0:
        aa = int(255 * a1)
        dr.text((98, 112 + int((1 - a1) * 20)), "One pipeline. Any body.", font=F_TK_T, fill=INK + (aa,))
        dr.text((102, 214), "Nailong (2-head) stress test — L0 → L5 on the same real_pipeline, measured beside E1–E7.",
                font=F_TK_SUB, fill=MUTED + (aa,))

    x, y = 96, 252
    for title, before, after, delta, st in _S8_TILES:
        a = ease((lf - st) / 16.0)
        dy = int((1 - a) * 22)
        if a > 0:
            aa = int(255 * a)
            dr.rounded_rectangle([x, y + dy, x + 552, y + dy + 236], radius=28, fill=(255, 255, 255, int(242 * a)),
                                 outline=LINE + (aa,), width=2)
            fbig = FIT_FONTS[50]
            for fs in (62, 58, 54, 50):
                fbig = FIT_FONTS[fs]
                if 28 + tw(dr, before, fbig) + 18 + 72 + tw(dr, after, fbig) <= 500:
                    break
            dr.text((x + 30, y + 20 + dy), title, font=F_TILE_L8, fill=INK + (aa,))
            dr.text((x + 28, y + 74 + dy), before, font=fbig, fill=ORG + (aa,))
            arx = x + 28 + int(tw(dr, before, fbig)) + 18
            dr.text((arx, y + 78 + dy), "→", font=F_AR50, fill=MUTED + (aa,))
            dr.text((arx + 72, y + 74 + dy), after, font=fbig, fill=GRN + (aa,))
            dr.rounded_rectangle([x + 30, y + 160 + dy, x + 30 + 148, y + 202 + dy], radius=12, fill=GRN + (int(240 * a),))
            dr.text((x + 48, y + 164 + dy), delta, font=F_DELTA, fill=WHITE + (aa,))
            dr.text((x + 196, y + 166 + dy), "L0 → L5", font=F_TILE_S, fill=MUTED + (aa,))
        x += 576

    y = 510
    for i, (t, val, acc) in enumerate(_S8_MINI):
        a = ease((lf - (62 + i * 8)) / 14.0)
        if a <= 0:
            continue
        dy = int((1 - a) * 18)
        aa = int(255 * a)
        x = 96 + i * 438
        dr.rounded_rectangle([x, y + dy, x + 414, y + dy + 104], radius=22, fill=(255, 255, 255, int(242 * a)),
                             outline=LINE + (aa,), width=2)
        dr.rounded_rectangle([x, y + 18 + dy, x + 9, y + 86 + dy], radius=4, fill=acc + (aa,))
        dr.text((x + 30, y + 14 + dy), t, font=F_MINI_T, fill=MUTED + (aa,))
        fv = MINI_FONTS[19]
        for fs in (24, 22, 20, 19):
            fv = MINI_FONTS[fs]
            if tw(dr, val, fv) <= 414 - 44:
                break
        dr.text((x + 30, y + 50 + dy), val, font=fv, fill=INK + (aa,))

    aL = ease((lf - 96) / 16.0)
    if aL > 0:
        aa = int(255 * aL)
        dr.rounded_rectangle([96, 640, 940, 906], radius=28, fill=(255, 255, 255, int(242 * aL)),
                             outline=(240, 210, 190, aa), width=2)
        dr.text((128, 658), "CLOSED — ARM AND FLOOR CLEARANCE (L5)", font=F_HON_T, fill=ORG + (aa,))
        y0 = 694
        for seg in ("ARMS: skin depth 56.7 → 0.05 mm walk · 37.4 → 0.15 mm run · 49.2 → 0.1 mm mean on 5 reels (any-arm ≤ 3.2 mm, 0 frames > 5 mm)",
                    "FLOOR: leg below floor 63.0 → 0.1 mm walk (9 frames, ≤ 54°) · 64.3 → 0.0 mm run (8 frames, ≤ 60°), foot lift ≤ 22.3 mm"):
            for ln in _word_wrap(dr, seg, F_HON_B2, 776):
                dr.text((128, y0), ln, font=F_HON_B2, fill=INK + (aa,))
                y0 += 32
            y0 += 6
        dr.text((128, 874), "Skin depth = deepest forearm–hand vertex inside torso skin (render scene).",
                font=F_HON_F, fill=MUTED + (aa,))

    aR = ease((lf - 108) / 16.0)
    if aR > 0:
        aa = int(255 * aR)
        dr.rounded_rectangle([976, 640, 1824, 888], radius=28, fill=(255, 243, 205, int(248 * aR)),
                             outline=(247, 200, 90, aa), width=2)
        dr.text((1008, 660), "SCOPE", font=F_HON_T, fill=INK + (aa,))
        lines = _word_wrap(dr, "Nailong (2-head) is a stress test on the same real_pipeline and parameters (grounding + centring + skin & floor clearance, no foot-lock). Its numbers sit beside E1–E7 (Xbot / Soldier / VRoid) as the extreme-proportion check.",
                           F_HON_B, 776)
        for j, ln in enumerate(lines[:4]):
            dr.text((1008, 700 + j * 34), ln, font=F_HON_B, fill=INK + (aa,))
        dr.text((1008, 852), "Walk / run: run_nailong.py · reels: render_shots_v2.py L5 skin scan", font=F_HON_F, fill=(120, 96, 40, aa))

    aF = ease((lf - 122) / 16.0)
    if aF > 0:
        aa = int(235 * aF)
        dr.text((96, 934), "CS440 · Motion Retargeting — Mixamo → Stylized Proportions · 2026", font=F_TK_F1, fill=INK + (aa,))
        dr.text((96, 972), "All numbers measured: real_pipeline.py (Nailong, Xbot, Soldier, VRoid) + E5 rolling-anchor study + E6 arm clearance + E7 VRoid metrics · contact-aware grounding ON",
                font=F_TK_F2, fill=MUTED + (aa,))
    return img


def _endcard(ec):
    img = cream_blob_bg("big").copy()
    dr = ImageDraw.Draw(img, "RGBA")
    a0 = ease(ec / 8.0)
    chip_d(dr, W / 2, 186, "CS440 · MOTION RETARGETING · 2026", F_EC_PILL, fg=WHITE, bg=NAVY, pad=(28, 12),
           radius=20, tracking=2.2, alpha=a0, anchor="c")
    w1 = tw(dr, "EVERY BODY", F_EC_T, 3)
    a1 = ease((ec - 4) / 14.0)
    if a1 > 0:
        draw_tr(dr, ((W - w1) / 2.0, 290 + int((1 - a1) * 30)), "EVERY BODY", F_EC_T, INK + (int(255 * a1),), tracking=3)
    w2 = tw(dr, "DANCES", F_EC_T, 3)
    x2 = (W - w2) / 2.0
    a2 = ease((ec - 12) / 14.0)
    if a2 > 0:
        dr.rounded_rectangle([x2 + 10, 470, x2 + 10 + int((w2 + 40) * a2), 646], radius=12, fill=YEL + (255,))
    a2b = ease((ec - 14) / 14.0)
    if a2b > 0:
        dy2 = int((1 - ease((ec - 10) / 14.0)) * 30)
        draw_tr(dr, (x2, 446 + dy2), "DANCES", F_EC_T, INK + (int(255 * a2b),), tracking=3)
    a3 = ease((ec - 24) / 14.0)
    if a3 > 0:
        dr.text((W / 2, 676), "One Mixamo clip → any body. Measure the feet.", font=F_EC_SUB,
                fill=INK + (int(255 * a3),), anchor="ma")
    a4 = ease((ec - 34) / 16.0)
    if a4 > 0:
        aa = int(230 * a4)
        credits = [
            "CS440 · Motion Retargeting — Mixamo → Stylized Proportions · 2026",
            "Models: Nailong @ Sketchfab (78HongMi) · VRoid AvatarSample A/B/C · Xbot / Soldier (Mixamo)",
            "Motion: Mixamo clips · Renders: Blender EEVEE · Metrics: real_pipeline.py · E5: rolling-anchor study · arm follow-up",
        ]
        for i, ln in enumerate(credits):
            dr.text((W / 2, 800 + i * 42), ln, font=F_EC_CR, fill=MUTED + (aa,), anchor="ma")
    return img


def sec8(lf, n):
    if lf < S8_TAKE_N:
        img = _takeaway(lf)
    elif lf < S8_TAKE_N + 10:
        img = Image.blend(_takeaway(239), _endcard(lf - S8_TAKE_N), ease((lf - S8_TAKE_N) / 10.0))
    else:
        img = _endcard(lf - S8_TAKE_N)
    img = finish(img, lf, n, 2368 + lf, fade_out=0)
    if lf > n - 14:
        img = Image.blend(img, Image.new("RGB", (W, H), FADE_COL), ease((lf - (n - 14)) / 14.0))
    return img
