"""Exploratory real-style check: grounding residuals and retained flight height.

Runs the recorded pipeline on the two rigged characters already in the repository
(Xbot.glb and Soldier.glb, standard proportions, walk and run) and compares
L0_naive (raw), L2_rootmotion (root travel) and L4_full (contact/ground lock).
Walk has support frames; the 17-frame run clips contain candidate high frames where the
lowest foot vertex is above the ground in the uncorrected clip.

Records per cell: grounding residual on detected stance frames, retained lowest-foot
height on candidate high frames of the raw clip, and wrist position relative to the hips
against the raw pose (the leg pipeline should not move the arms).

Limitations: no independent contact labels; run candidate high frames are defined only as
raw lowest foot vertex > 5 mm; Soldier/Xbot licence metadata is not stated in the
files (see docs/asset_provenance.md). Output is an exploratory probe, not part of
E1-E8 or the formal report.
"""
import csv
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.io.real_asset import clear_scene
from src.retarget.real_pipeline import run_cell

PROPS = json.loads((ROOT / 'config/proportions.json').read_text(encoding='utf8'))
PARAMS = json.loads((ROOT / 'config/params.json').read_text(encoding='utf8'))
RIGS = ['Xbot', 'Soldier']
MOTIONS = ['walk', 'run']
METHODS = {'raw': 'L0_naive', 'travel': 'L2_rootmotion', 'ankle': 'L4_full'}
FLIGHT_MM = 5.0


class Capture:
    def __init__(self):
        self.frames = []

    def __call__(self, ch, i, trace):
        self.frames.append(dict(
            foot_min_z=float(ch.stats()['foot_min_z']),
            stance=bool(trace['stance_L'] or trace['stance_R']),
            wrists=[np.array(ch.head_world(s + 'Hand')) for s in ('Left', 'Right')],
            hip=np.array(ch.head_world('Hips')),
        ))


def summarize(rig, motion, method, ref, cap, height):
    raw_z = np.array([f['foot_min_z'] for f in ref.frames])
    z = np.array([f['foot_min_z'] for f in cap.frames])
    flight = raw_z * 1000 > FLIGHT_MM
    stance = np.array([f['stance'] for f in ref.frames])
    shift = []
    for a, b in zip(ref.frames, cap.frames):
        for wa, wb in zip(a['wrists'], b['wrists']):
            shift.append(np.linalg.norm((wb - b['hip']) - (wa - a['hip'])))
    raw_mean = float(raw_z[flight].mean() * 1000) if flight.any() else None
    keep_mean = float(z[flight].mean() * 1000) if flight.any() else None
    return dict(
        rig=rig, motion=motion, proportion='standard', method=method,
        frames=len(z), flight_frames=int(flight.sum()),
        raw_flight_max_mm=round(float(raw_z.max() * 1000), 3),
        raw_flight_mean_mm=None if raw_mean is None else round(raw_mean, 3),
        retained_mean_mm=None if keep_mean is None else round(keep_mean, 3),
        retention_pct=(None if raw_mean in (None, 0.0)
                       else round(keep_mean / raw_mean * 100, 1)),
        stance_frames=int(stance.sum()),
        stance_abs_mean_mm=(round(float(np.abs(z[stance]).mean() * 1000), 3)
                            if stance.any() else None),
        stance_abs_max_mm=(round(float(np.abs(z[stance]).max() * 1000), 3)
                           if stance.any() else None),
        wrist_rel_max_mm=round(float(max(shift)) * 1000, 4),
        wrist_rel_max_H=round(float(max(shift)) / height, 6),
    )


def main(out):
    rows = []
    for rig in RIGS:
        for motion in MOTIONS:
            caps, ref = {}, None
            height = None
            for method, level in METHODS.items():
                clear_scene()
                cap = Capture()
                params = {'stance': PARAMS['real']['stance'], 'foot_lock': {'strength': 1.}}
                m = run_cell(rig + '.glb', motion, 'standard', PROPS, level, params,
                             observer=cap)
                caps[method] = cap
                if method == 'raw':
                    ref = cap
                    height = m['height_m']
                assert len(cap.frames) == len(ref.frames)
            for method in METHODS:
                rows.append(summarize(rig, motion, method, ref, caps[method], height))
            for row in rows[-len(METHODS):]:
                print(row)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', encoding='utf8', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('Flight probe complete', len(rows), 'rows ->', out)


if __name__ == '__main__':
    main(Path(sys.argv[1]) if len(sys.argv) > 1
         else ROOT / 'results/defense/extension/flight.csv')
