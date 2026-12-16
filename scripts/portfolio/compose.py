"""Compose the portfolio short: title cards, animated joint trails and contact cues.

Reads rendered PNG frames + per-frame projected joint tracks produced by
scripts/portfolio/cinematic.py (stored outside the repo in a temp root) and writes
results/portfolio/portfolio_demo.mp4 (1920x1080, 30 fps, H.264) plus two posters.
Overlays are derived from rig bone projections in the same Blender scene.
"""
import argparse
import json
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
W, H, FPS = 1920, 1080, 30
CYAN = (60, 205, 255)
MAGENTA = (255, 95, 160)
AMBER = (255, 200, 90)
ORANGE = (255, 95, 45)
WHITE = (242, 246, 252)
MUTED = (150, 168, 190)
CLIPS = [
    dict(key='cartwheel', clip='Cartwheel', who='AvatarSample_A',
         title='CARTWHEEL', sub='MTOON avatar · 22 mapped bones · rigid bone-name transfer'),
    dict(key='salsa', clip='Salsa_Dancing', who='AvatarSample_B',
         title='SALSA DANCING', sub='MTOON avatar · 22 mapped bones · rigid bone-name transfer'),
    dict(key='dual', clip='Cartwheel', who='AvatarSample_A',
         title='STANDARD vs CHIBI',
         sub='same clip, synchronized · chibi applied through pose-bone scale (legs ×0.5, head ×1.9) · per-frame grounding'),
]


def font(size, bold=False):
    for name in (('bahnschrift.ttf',) if not bold else ('segoeuib.ttf', 'segoeuib.ttf')):
        path = Path('C:/Windows/Fonts') / name
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size)
            except OSError:
                pass
    path = Path('C:/Windows/Fonts') / ('segoeuib.ttf' if bold else 'segoeui.ttf')
    return ImageFont.truetype(str(path), size)


def spaced(draw, xy, text, fnt, fill, gap=2):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += draw.textlength(ch, font=fnt) + gap


def vignette():
    y, x = np.ogrid[0:H, 0:W]
    dx = (x - W / 2) / (W / 2)
    dy = (y - H / 2) / (H / 2)
    r = np.clip(np.sqrt(dx * dx + dy * dy) - 0.35, 0, 1) / 0.65
    alpha = (r ** 1.8 * 165).astype(np.uint8)
    img = np.zeros((H, W, 4), np.uint8)
    img[..., 3] = alpha
    return Image.fromarray(img, 'RGBA')


VIG = None


def title_card(index, total, title, sub, caption):
    global VIG
    base = Image.new('RGB', (W, H), (3, 6, 13))
    d = ImageDraw.Draw(base)
    glow = Image.open(Path(__file__).parent / 'glow.png') if (Path(__file__).parent / 'glow.png').exists() else None
    # Soft radial gradient backdrop.
    yy, xx = np.ogrid[0:H, 0:W]
    g = np.clip(1 - np.sqrt((xx - W * 0.5) ** 2 + (yy - H * 0.55) ** 2) / (W * 0.7), 0, 1)[..., None]
    arr = (np.array(base, np.float32) + g * np.array([10, 24, 42], np.float32)).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(arr).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(ov)
    spaced(dd, (150, 150), 'CS440 · GROUP 23', font(26, True), (*CYAN, 220), 4)
    dd.line((150, 205, W - 150, 205), fill=(255, 255, 255, 35), width=2)
    lines = title.split('\n')
    size = 92 if max(len(x) for x in lines) <= 26 else 78
    y = 430 if len(lines) > 1 else 470
    for line in lines:
        dd.text((146, y), line, font=font(size, True), fill=(*WHITE, 245))
        y += int(size * 1.16)
    dd.text((150, y + 26), sub, font=font(34), fill=(*MUTED, 230))
    dd.text((150, H - 130), caption, font=font(24), fill=(*MUTED, 190))
    # Redraw over base as opaque (title card is opaque, fade later).
    img.alpha_composite(ov)
    out = img.convert('RGB')
    fade = min(1.0, (index + 1) / 10, (total - index) / 12)
    if fade < 1:
        out = Image.eval(out, lambda v: int(v * fade))
    return out


def overlay_frame(base_img, track, idx, meta, progress):
    global VIG
    if VIG is None:
        VIG = vignette()
    img = base_img.convert('RGBA')
    img.alpha_composite(VIG)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # Motion trails for feet and hands (short history).
    if meta['key'] != 'dual':
      for key, color in (('LFoot', CYAN), ('RFoot', MAGENTA), ('LHand', CYAN), ('RHand', MAGENTA)):
        pts = []
        for j in range(max(0, idx - 26), idx + 1):
            if key in track[j]:
                x, y, _ = track[j][key]
                pts.append((x * W, y * H))
        if len(pts) > 1:
            glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            for j in range(1, len(pts)):
                a = int(30 + 150 * j / len(pts)) if key.endswith('Foot') else int(20 + 65 * j / len(pts))
                w = 4 if key.endswith('Foot') else 2
                gd.line((pts[j - 1], pts[j]), fill=(*color, a), width=w)
            blurred = glow.filter(ImageFilter.GaussianBlur(7))
            ov.alpha_composite(blurred)
            ov.alpha_composite(glow)
            d = ImageDraw.Draw(ov)
    # Contact cue rings on feet, brightness from foot height above its own minimum.
    if meta['key'] != 'dual':
      for key, color in (('LFoot', AMBER), ('RFoot', AMBER)):
        if key not in track[idx]:
            continue
        zs = [row[key][2] for row in track if key in row]
        zmin = min(zs)
        z = track[idx][key][2]
        contact = max(0.0, 1.0 - (z - zmin) / 0.16)
        if contact > 0.05:
            x, y, _ = track[idx][key]
            px, py = x * W, y * H
            r = 10 + 26 * contact
            d.ellipse((px - r, py - r, px + r, py + r), outline=(*color, int(210 * contact)), width=3)
            d.ellipse((px - 4, py - 4, px + 4, py + 4), fill=(*color, int(230 * contact)))
    # Minimal HUD.
    spaced(d, (64, 42), 'CS440 · GROUP 23', font(20, True), (*WHITE, 200), 3)
    t = f'{meta["clip"].replace("_", " ").upper()}  ·  {meta["who"]}'
    d.text((W - 64 - d.textlength(t, font=font(20, True)), 42), t, font=font(20, True), fill=(*MUTED, 220))
    # Lower-third label.
    y0 = H - 150
    d.rectangle((64, y0 - 14, 68, y0 + 88), fill=(*CYAN, 230))
    d.text((88, y0 - 12), meta['title'], font=font(42, True), fill=(*WHITE, 235))
    d.text((88, y0 + 44), meta['sub'], font=font(22), fill=(*MUTED, 220))
    # Progress bar and technical footer.
    d.text((64, H - 46), 'CYCLES · OPTIX · RTX 5070 · 32 SPP', font=font(17), fill=(*MUTED, 170))
    d.line((64, H - 62, W - 64, H - 62), fill=(255, 255, 255, 35), width=2)
    d.line((64, H - 62, 64 + (W - 128) * progress, H - 62), fill=(*CYAN, 200), width=2)
    img.alpha_composite(ov)
    # 6-frame fade in/out to dark.
    n = len(track) - 1
    fade = min(1.0, (idx + 1) / 7, (n - idx + 1) / 7)
    if fade < 1:
        img = Image.eval(img.convert('RGB'), lambda v: int(v * fade)).convert('RGBA')
    return img.convert('RGB')


def collision_frame_plate(seq_dir, row, idx, total):
    before = Image.open(seq_dir / f'before_{row["frame"]:02d}.png').convert('RGB')
    after = Image.open(seq_dir / f'after_{row["frame"]:02d}.png').convert('RGB')
    panel_w = W // 2
    before = before.resize((panel_w, H), Image.LANCZOS)
    after = after.resize((panel_w, H), Image.LANCZOS)
    plate = Image.new('RGB', (W, H), (3, 6, 13))
    plate.paste(before, (0, 0))
    plate.paste(after, (panel_w, 0))
    d = ImageDraw.Draw(plate, 'RGBA')
    d.line((panel_w, 0, panel_w, H), fill=(255, 255, 255, 45), width=2)
    spaced(d, (64, 42), 'CS440 · GROUP 23', font(20, True), (*WHITE, 210), 3)
    header = 'MESH CHECK · SHORT-LEG SOLDIER · WALK FRAMES 1–8'
    d.text((W - 64 - d.textlength(header, font=font(20, True)), 42), header, font=font(20, True), fill=(*MUTED, 220))
    turns = row.get('turns', [0, 0])
    after_label = f'AFTER · +{turns[0]}° arms' if turns[0] == turns[1] else f'AFTER · L+{turns[0]}° R+{turns[1]}°'
    for i, (label, faces, pairs) in enumerate([
            ('BEFORE', row['before_arm_faces'], row['before_pairs']),
            (after_label, row['after_arm_faces'], row['after_pairs'])]):
        x = 64 + i * panel_w
        d.text((x, 120), label, font=font(28, True), fill=(*(CYAN if i == 0 else WHITE), 230))
        d.text((x, 160), f'{faces} arm faces intersect torso', font=font(22, True), fill=(*(ORANGE if i == 0 else AMBER), 240))
        d.text((x, 194), f'{pairs} intersecting triangle pairs', font=font(19), fill=(*MUTED, 220))
    d.text((64, 260), f'FRAME {row["frame"]:02d} / 25', font=font(22, True), fill=(*CYAN, 220))
    d.rectangle((64, H - 140, 84, H - 120), fill=(*ORANGE, 230))
    d.text((94, H - 142), 'arm faces (forearm/hand)', font=font(18), fill=(*WHITE, 220))
    d.rectangle((360, H - 140, 380, H - 120), fill=(*AMBER, 230))
    d.text((390, H - 142), 'torso faces', font=font(18), fill=(*WHITE, 220))
    d.text((64, H - 96), 'Each frame reduces some hits, but short-leg Soldier walking still intersects in all 25 frames.',
           font=font(24, True), fill=(*WHITE, 235))
    d.text((64, H - 54), 'Triangles: vertices weight > 0.5 in forearm/hand vs Hips–Neck; disjoint sets, world-space BVH; counts match review/evidence/surface_check.csv.',
           font=font(17), fill=(*MUTED, 200))
    return plate


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--source', required=True)
    p.add_argument('--out', default=str(ROOT / 'results/portfolio/portfolio_demo.mp4'))
    p.add_argument('--poster-dir', default=str(ROOT / 'results/portfolio'))
    p.add_argument('--clean-plate', default=str(ROOT / 'results/portfolio/collision_clean_case.png'))
    args = p.parse_args()
    source = Path(args.source)
    # Reject stale single-frame builds before starting FFmpeg.
    seq_dir = source / 'collision_seq'
    seq_json = seq_dir / 'collision_sequence.json'
    clean = Path(args.clean_plate)
    if not seq_json.is_file() or not clean.is_file():
        raise FileNotFoundError('Need walk sequence and clean plate. Run scripts/portfolio/rebuild.ps1')
    rows = json.loads(seq_json.read_text(encoding='utf8'))
    if [(r['rig'],r['motion'],r['proportion'],r['frame']) for r in rows] != [
        ('Soldier','walk','chibi',i) for i in range(1,9)]:
        raise ValueError('Expected short-leg Soldier walk frames 1 through 8')
    for idx in range(1,9):
        for label in ('before','after'):
            with Image.open(seq_dir/f'{label}_{idx:02d}.png') as still:
                still.verify()
    for meta,expected in zip(CLIPS,(85,121,85),strict=True):
        poses=json.loads((source/(meta['key']+'.json')).read_text(encoding='utf8'))
        if len(poses)!=expected or len(list((source/meta['key']/'frames').glob('f_*.png')))!=expected:
            raise ValueError('Unexpected chapter length for '+meta['key'])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    poster_dir = Path(args.poster_dir)
    poster_dir.mkdir(parents=True, exist_ok=True)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-threads', '6', '-preset', 'medium',
           '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frames_written = 0

    def emit(img):
        nonlocal frames_written
        proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())
        frames_written += 1

    # Opening title card (1.6 s).
    total = 48
    for i in range(total):
        emit(title_card(i, total, 'Motion Retargeting to\nAnime-Proportioned Characters',
                        'VRoid sample avatars driven by Mixamo motion · Group 23', ''))
    for ci, meta in enumerate(CLIPS):
        track = json.loads((source / (meta['key'] + '.json')).read_text(encoding='utf8'))
        meta = {**meta, 'clip': meta['clip']}
        frames_dir = source / meta['key'] / 'frames'
        files = sorted(frames_dir.glob('f_*.png'))
        assert len(files) == len(track), (len(files), len(track))
        poster_at = 20 if meta['key'] == 'cartwheel' else 30
        for idx, path in enumerate(files):
            img = Image.open(path).convert('RGB')
            comp = overlay_frame(img, track, idx, meta, (idx + 1) / len(files))
            if idx == poster_at:
                comp.save(poster_dir / f'poster_{meta["key"]}.png', optimize=True)
            emit(comp)
        print('clip', meta['key'], len(files), 'frames')
    # Short mesh-check chapters: 8-frame sequence, then the clean-frame example.
    hold = 16
    for idx, row in enumerate(rows):
        plate = collision_frame_plate(seq_dir, row, idx, len(rows))
        for j in range(hold):
            k = hold*idx + j
            fade = min(1.0, (k + 1) / 4, (len(rows)*hold - k) / 4)
            emit(Image.eval(plate, lambda v: int(v*fade)) if fade < 1 else plate)
    print('clip collision_seq', len(rows) * hold, 'frames')
    if clean.exists():
        plate = Image.open(clean).convert('RGB')
        total = 90
        for i in range(total):
            t = i / (total - 1)
            zoom = 1.0 + 0.035 * t
            w, h = int(W / zoom), int(H / zoom)
            x0, y0 = (W - w) // 2, (H - h) // 2
            frame = plate.crop((x0, y0, x0 + w, y0 + h)).resize((W, H), Image.LANCZOS)
            fade = min(1.0, (i + 1) / 8, (total - i) / 8)
            if fade < 1:
                frame = Image.eval(frame, lambda v: int(v * fade))
            emit(frame)
        print('clip collision_clean', total, 'frames')
    # Closing card (1.2 s).
    total = 36
    for i in range(total):
        emit(title_card(i, total, 'Measured. Reproducible. Offline.',
                        '8-page report · 12-slide defense · 60 s research reel · interactive lab',
                        'CS440 · Group 23 · Wang Ruifan 1230027498 · Luo Weicheng 1230024266'))
    proc.stdin.close()
    assert proc.wait() == 0
    assert frames_written == 593
    print('WROTE', out, frames_written, 'frames', out.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
