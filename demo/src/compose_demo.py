"""CS440 Motion Retargeting demo - "EVERY BODY DANCES".

Timeline: 43 bars x 64 frames (112.5 BPM, beat = 16 f) = 2752 frames = 91.73 s @ 30 fps.
  S0 hook          0- 192   title + 3 polaroids (Nailong / VRoid / Xbot)
  S1 crash       192- 448   Nailong L0 naive retarget + three failure cards
  S2 fix         448- 768   walk L0->L4 4-up, run L0/L4 2-up
  S3 real rigs   768-1088   Xbot / Soldier chibi: NAIVE float vs contact-aware grounding
  S4 E5 dark    1088-1472   teammate deep dive: pinning the ankle is not enough -> rolling anchor
  S5 E5 result  1472-1600   sole drift 7.87 -> 1.21 mm (-85%), arm follow-up, why it works
  S6 anime      1600-1984   10 high-energy VRoid clips (contact-aware grounding ON)
  S7 nailong    1984-2368   5 Mixamo showreel clips on the 2-head dragon (+ arm clearance)
  S8 finale     2368-2752   takeaway + honest boundaries + endcard

Usage:
  python compose_demo.py preview 100 330 560 ...     -> preview/prev_XXXXX.png
  python compose_demo.py full [workers]              -> demo_video_silent.mp4 + contact sheet
"""
import os
import shutil
import subprocess
import sys
import time
from multiprocessing import Pool

from PIL import Image

from demo_common import DEMO, H, TOTAL, W, FADE_COL
import demo_sec_a as A
import demo_sec_b as B

OUT_DIR = os.path.join(DEMO, "out")
PREV_DIR = os.path.join(DEMO, "preview")
OUT_MP4 = os.path.join(OUT_DIR, "demo_video_silent.mp4")
OUT_SHEET = os.path.join(OUT_DIR, "cs440_demo_contact_sheet.png")

SECTIONS = [
    (0, 192, A.sec0),
    (192, 448, A.sec1),
    (448, 768, A.sec2),
    (768, 1088, A.sec3),
    (1088, 1472, A.sec4),
    (1472, 1600, B.sec5),
    (1600, 1984, B.sec6),
    (1984, 2368, B.sec7),
    (2368, 2752, B.sec8),
]
assert SECTIONS[-1][1] == TOTAL, SECTIONS[-1][1]


def render_frame(gf):
    for a, b, fn in SECTIONS:
        if a <= gf < b:
            return fn(gf - a, b - a)
    return Image.new("RGB", (W, H), FADE_COL)


def _render_bytes(gf):
    return render_frame(gf).tobytes()


def make_sheet(picks, path):
    cols = 4
    rows = (len(picks) + cols - 1) // cols
    tw_, th_ = 640, 360
    sheet = Image.new("RGB", (cols * tw_, rows * th_), FADE_COL)
    for i, gf in enumerate(picks):
        im = render_frame(gf).resize((tw_, th_), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw_, (i // cols) * th_))
    sheet.save(path)
    return sheet.size


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "preview"
    if mode == "preview":
        os.makedirs(PREV_DIR, exist_ok=True)
        t0 = time.time()
        for arg in sys.argv[2:]:
            gf = int(arg)
            t1 = time.time()
            img = render_frame(gf)
            p = os.path.join(PREV_DIR, "prev_%05d.png" % gf)
            img.save(p)
            print("wrote %s %s  (%.2fs)" % (p, img.size, time.time() - t1), flush=True)
        print("preview total %.1fs" % (time.time() - t0))
        return
    if mode == "sheet":
        picks = [int(a) for a in sys.argv[2:]]
        print("sheet", make_sheet(picks, OUT_SHEET))
        return

    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        print("ffmpeg not found")
        return
    cmd = [ffmpeg, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "slow",
           "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT_MP4]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    done = 0
    with Pool(workers) as pool:
        for buf in pool.imap(_render_bytes, range(TOTAL), chunksize=6):
            proc.stdin.write(buf)
            done += 1
            if done % 150 == 0 or done == TOTAL:
                print("frame %d/%d  %.1fs" % (done, TOTAL, time.time() - t0), flush=True)
    proc.stdin.close()
    rc = proc.wait()
    print("ffmpeg rc", rc, os.path.getsize(OUT_MP4) if os.path.exists(OUT_MP4) else "-", flush=True)

    picks = [110, 422, 598, 750, 900, 1120, 1300, 1400, 1995, 2150, 2570, 2660]
    print("sheet", make_sheet(picks, OUT_SHEET))
    print("ALL DONE %.1fs" % (time.time() - t0), flush=True)


if __name__ == "__main__":
    main()
