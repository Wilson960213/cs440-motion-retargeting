"""Shared constants, loaders and drawing helpers for the CS440 demo compositor.

Output: 1920x1080 @ 30 fps, 43 bars of 64 frames at 112.5 BPM = 2752 frames = 91.73 s.
Style: WorkBuddy cream look (re-uses compose_nailong_video helpers) plus a dark
deep-dive chapter taken from the teammate showreel.
"""
import json
import math
import os
import re
import sys
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

# Works from two layouts:
#   repo    <framework>/demo/src/*.py + <framework>/demo/assets/{data,frames/*}
#   local   the original work folders (_nailong_work + _demo_v2 beside the repo)
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO_ASSETS = os.path.join(os.path.dirname(_HERE), "assets")
if os.path.isdir(os.path.join(_REPO_ASSETS, "frames", "e5")):
    DEMO = os.path.dirname(_HERE)
    ASSETS = os.path.join(_REPO_ASSETS, "frames", "e5")
    WORK = os.path.join(_REPO_ASSETS, "data")
    REAL = os.path.join(_REPO_ASSETS, "frames", "real")
    ANIME = os.path.join(_REPO_ASSETS, "frames", "anime")
    sys.path.insert(0, _HERE)
else:
    ROOT = r"D:\workbuddy-projects\2026-11-27-15-34-04"
    WORK = os.path.join(ROOT, "_nailong_work")
    DEMO = os.path.join(ROOT, "_demo_v2")
    ASSETS = os.path.join(DEMO, "_assets")
    REAL = os.path.join(ROOT, "cg_project", "framework", "results", "blender_real")
    ANIME = os.path.join(ROOT, "cg_project", "framework", "results", "blender_anime", "showcase")
    sys.path.insert(0, WORK)
import compose_nailong_video as CNV  # noqa: E402

W, H, FPS = 1920, 1080, 30
BEAT_F = 16
BAR_F = 64
BARS = 43
TOTAL = BARS * BAR_F  # 2752 frames = 91.73 s

WHITE = CNV.WHITE
INK = CNV.INK
MUTED = CNV.MUTED
CREAM_T = CNV.CREAM_T
CREAM_B = CNV.CREAM_B
CARD = CNV.CARD
LINE = CNV.LINE
YEL = CNV.YEL
ORG = CNV.ORG
GRN = CNV.GRN
NAVY = CNV.NAVY
DARK = (8, 17, 30)
TEAL = (105, 237, 198)
FADE_COL = (250, 246, 238)

FB, FR, FCB, FCR = CNV.FB, CNV.FR, CNV.FCB, CNV.FCR
_f = CNV._font
ease = CNV.ease
clamp01 = CNV.clamp01
lerp = CNV.lerp
tw = CNV.tw
draw_tr = CNV.draw_tr
crop_fill = CNV.crop_fill
_word_wrap = CNV._word_wrap
cream_bg = CNV.cream_bg


def chip_d(dr, x, y, text, font, fg=INK, bg=YEL, pad=(18, 10), radius=14, tracking=1.2, alpha=1.0, anchor="l"):
    """Rounded pill of tracked text drawn directly on an RGBA-mode ImageDraw (RGB canvas).

    anchor: "l" left edge at x, "r" right edge at x, "c" centred on x.
    Returns (x_left, width, height).
    """
    w = tw(dr, text, font, tracking) + pad[0] * 2
    bb = dr.textbbox((0, 0), text, font=font)
    h = (bb[3] - bb[1]) + pad[1] * 2 + 2
    if anchor == "r":
        x -= w
    elif anchor == "c":
        x -= w / 2.0
    a = int(255 * clamp01(alpha))
    bcol = tuple(bg)
    if len(bcol) == 3:
        bcol = bcol + (a,)
    fcol = tuple(fg)
    if len(fcol) == 3:
        fcol = fcol + (a,)
    dr.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=bcol)
    draw_tr(dr, (x + pad[0], y + pad[1] - bb[1] + 1), text, font, fcol, tracking)
    return x, w, h


@lru_cache(maxsize=32)
def load_rgb(path, w, h):
    if not os.path.exists(path):
        alt = os.path.splitext(path)[0] + ".jpg"  # the repo ships frame sequences as JPEG
        if os.path.exists(alt):
            path = alt
    im = Image.open(path).convert("RGB")
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    return im


@lru_cache(maxsize=1)
def plate_bottom():
    """Soft cream gradient plate so bottom captions stay readable over footage."""
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pl)
    for i in range(250):
        al = int(165 * (i / 249.0) ** 1.5)
        pd.line([0, H - 250 + i, W, H - 250 + i], fill=FADE_COL + (al,))
    return pl


def _blob(img, box, fill, blur):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse(box, fill=fill)
    ov = ov.filter(ImageFilter.GaussianBlur(blur))
    base = img.convert("RGBA")
    base.alpha_composite(ov)
    return base.convert("RGB")


@lru_cache(maxsize=8)
def cream_blob_bg(kind):
    """Cached cream gradient background with the soft yellow accent blob baked in."""
    img = cream_bg().copy()
    if kind == "tr":      # top-right disc (hook)
        img = _blob(img, [1180, -160, 2100, 760], (250, 205, 80, 110), 60)
    elif kind == "br":    # bottom-right blob (showreel, anime)
        img = _blob(img, [1480, 820, 2180, 1460], (250, 205, 80, 70), 70)
    elif kind == "big":   # bigger bottom-right blob (takeaway)
        img = _blob(img, [1500, 760, 2300, 1560], (250, 205, 80, 90), 70)
    else:                 # endcard: glow behind the title + corner disc
        img = _blob(img, [420, 430, 1500, 760], (250, 205, 80, 110), 90)
        img = _blob(img, [1560, -200, 2260, 500], (250, 205, 80, 80), 70)
    return img


def finish(img, lf, n, gf, fade_out=8, fade_in=0, col=FADE_COL, dark=False):
    """Bottom progress bar + optional fades in/out."""
    dr = ImageDraw.Draw(img, "RGBA")
    prog = gf / float(TOTAL - 1)
    dr.rectangle([0, H - 6, W, H], fill=(255, 255, 255, 70) if dark else (255, 255, 255, 120))
    dr.rectangle([0, H - 6, int(W * prog), H], fill=(YEL if dark else NAVY) + (225,))
    if fade_in and lf < fade_in:
        img = Image.blend(Image.new("RGB", (W, H), col), img, ease(lf / float(fade_in)))
    if fade_out and lf > n - fade_out:
        img = Image.blend(img, Image.new("RGB", (W, H), col), ease((lf - (n - fade_out)) / float(fade_out)))
    return img


@lru_cache(maxsize=24)
def _shadow_sprite(pw, ph, radius, alpha=60, blur=18, dy=12):
    """Blurred rounded-rect drop shadow sprite; returns (sprite, pad)."""
    pad = blur * 3
    sh = Image.new("RGBA", (pw + pad * 2, ph + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad + 4, pad + dy, pad + pw + 4, pad + ph + dy],
                                         radius=radius, fill=(70, 50, 15, alpha))
    return sh.filter(ImageFilter.GaussianBlur(blur)), pad


def card_shadow(img, px0, py0, pw, ph, radius=34, alpha=60, blur=18, dy=12):
    spr, pad = _shadow_sprite(pw, ph, radius, alpha, blur, dy)
    base = img.convert("RGBA")
    base.alpha_composite(spr, (px0 - pad, py0 - pad))
    return base.convert("RGB")
