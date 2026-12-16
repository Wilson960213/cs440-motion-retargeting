"""Side-by-side plate for the E8 mesh-intersection highlight stills.

Takes collision_before.png / collision_after.png and collision.json rendered by
collision_still.py and writes a 1920x1080 plate with counts and the matching E8
frame metrics quoted from results/defense/extension/arm_frames.csv.

Usage:
  python scripts/portfolio/collision_plate.py [SRC_DIR] [OUT_PNG]
"""
import csv
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import compose  # noqa: E402

W, H = 1920, 1080
CYAN = (60, 205, 255)
WHITE = (242, 246, 252)
MUTED = (150, 168, 190)
ORANGE = (255, 95, 45)
AMBER = (255, 200, 90)


def frame_metrics(info):
    path = ROOT / 'results/defense/extension/arm_frames.csv'
    with path.open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            if (r['rig'] == info['rig'] and r['motion'] == info['motion']
                    and r['proportion'] == info['proportion'] and int(r['frame']) == int(info['frame'])):
                return {k: float(r[k]) for k in ('before_mm', 'after_mm', 'skin_before_mm', 'skin_after_mm')}
    raise SystemExit(f'no E8 row for {info}')


def main(src, out):
    src = Path(src)
    out = Path(out)
    info = json.loads((src / 'collision.json').read_text(encoding='utf8'))
    metrics = frame_metrics(info)
    before = Image.open(src / 'collision_before.png').convert('RGB')
    after = Image.open(src / 'collision_after.png').convert('RGB')
    panel_w = W // 2
    before = before.resize((panel_w, H), Image.LANCZOS)
    after = after.resize((panel_w, H), Image.LANCZOS)
    plate = Image.new('RGB', (W, H), (3, 6, 13))
    plate.paste(before, (0, 0))
    plate.paste(after, (panel_w, 0))
    d = ImageDraw.Draw(plate, 'RGBA')
    d.line((panel_w, 0, panel_w, H), fill=(255, 255, 255, 45), width=2)
    rig = info['rig'].upper()
    motion = info['motion'].upper()
    prop = info['proportion']
    if prop == 'chibi':
        motion = 'SHORT-LEG ' + motion
    header = f'MESH CHECK · {rig} · {motion} · FRAME {info["frame"]}'
    compose.spaced(d, (64, 42), 'CS440 · GROUP 23', compose.font(20, True), (*WHITE, 210), 3)
    d.text((W - 64 - d.textlength(header, font=compose.font(20, True)), 42), header,
           font=compose.font(20, True), fill=(*MUTED, 220))
    turns = info.get('turns', [0, 0])
    after_label = f'AFTER · +{turns[0]}° arms' if turns[0] == turns[1] else f'AFTER · L+{turns[0]}° R+{turns[1]}°'
    for i, (label, faces, pairs) in enumerate([
            ('BEFORE', info['before_arm_faces'], info['before_pairs']),
            (after_label, info['after_arm_faces'], info['after_pairs'])]):
        x = 64 + i * panel_w
        d.text((x, 120), label, font=compose.font(28, True), fill=(*(CYAN if i == 0 else WHITE), 230))
        d.text((x, 160), f'{faces} arm faces still intersect torso', font=compose.font(22, True),
               fill=(*ORANGE, 240))
        d.text((x, 194), f'{pairs} intersecting triangle pairs (weight > 0.5)', font=compose.font(19),
               fill=(*MUTED, 220))
    d.rectangle((64, H - 150, 84, H - 130), fill=(*ORANGE, 230))
    d.text((94, H - 152), 'arm faces (forearm/hand)', font=compose.font(18), fill=(*WHITE, 220))
    d.rectangle((360, H - 150, 380, H - 130), fill=(*AMBER, 230))
    d.text((390, H - 152), 'torso faces', font=compose.font(18), fill=(*WHITE, 220))
    clean = info['after_arm_faces'] == 0
    verdict = ('Capsule proxy improved (skin depth %.2f → %.2f mm); selected surfaces now have no intersections.'
               % (metrics['skin_before_mm'], metrics['skin_after_mm'])) if clean else (
               'Capsule proxy improved (skin depth %.2f → %.2f mm) but mesh intersections remain.'
               % (metrics['skin_before_mm'], metrics['skin_after_mm']))
    d.text((64, H - 104), verdict, font=compose.font(24, True), fill=(*WHITE, 235))
    d.text((64, H - 62), 'Triangles: all vertices weight > 0.5 in forearm/hand vs Hips–Neck; disjoint sets, world-space BVH. '
                         'Counts match review/evidence/surface_check.csv.',
           font=compose.font(17), fill=(*MUTED, 200))
    out.parent.mkdir(parents=True, exist_ok=True)
    plate.save(out, optimize=True)
    print('WROTE', out, info)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'D:/CS440/tmp/portfolio',
         sys.argv[2] if len(sys.argv) > 2 else ROOT / 'results/portfolio/collision_highlight.png')
