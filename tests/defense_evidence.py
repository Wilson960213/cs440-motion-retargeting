"""Validate the checked-in study tables without Blender. Suitable for Linux CI."""
import csv
from pathlib import Path
import math
import statistics

ROOT = Path(__file__).resolve().parents[1] / 'results/defense'


def load(name):
    with (ROOT/name).open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def check():
    cells, pairs = load('surface.csv'), load('pairs.csv')
    cols = ('rig', 'motion', 'proportion', 'method')

    def key(row):
        return tuple(row[c] for c in cols)

    data = {key(r): r for r in cells}
    assert len(data) == len(cells) == 48
    assert all(key(p) in data for p in pairs)
    for rig in ['Xbot', 'Soldier']:
        for motion in ['walk', 'run']:
            for prop in ['standard', 'chibi', 'longleg']:
                ref = None
                for method in ['raw', 'travel', 'ankle', 'roll']:
                    k = rig, motion, prop, method
                    row = data[k]
                    pp = [p for p in pairs if key(p) == k]
                    ids = [(p['frame_index'], p['foot'], p['fit'], p['test']) for p in pp]
                    if ref is None:
                        ref = ids
                    assert ids == ref and len(ids) == len(set(ids)), k
                    assert int(row['valid']) == int(row['pairs']) == len(pp)
                    for p in pp:
                        assert 0 < int(p['frame_index']) < int(row['frames'])
                        assert min(int(p['fit']),int(p['test'])) > 0
                        assert 0 <= float(p['drift_mm']) < 1000
                    if not pp:
                        assert motion == 'run' and prop != 'standard'
                        assert not row['sole_mm_per_pair'] and not row['ankle_m2']
                        continue
                    assert math.isclose(float(row['sole_mm_per_pair']),
                                        statistics.mean(float(p['drift_mm']) for p in pp), abs_tol=1e-6)
                    if method in ('ankle', 'roll'):
                        assert float(row['ground_mm']) < .01, k
    for method in ['ankle','roll']:
        walks = [r for r in cells if r['motion']=='walk' and r['method']==method]
        assert len(walks)==6 and sum(int(r['valid']) for r in walks)==80
        print(method,'mean of 6 walk means (mm)',statistics.mean(float(r['sole_mm_per_pair']) for r in walks))
    print('PASS E5 tables, 48 rows, identical support windows and patch counts across methods')


if __name__ == '__main__':
    check()
