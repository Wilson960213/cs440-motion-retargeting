"""Recorded E10 results against the original E8 reference, without bpy."""
import csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def check():
    def rows(path):
        with (ROOT/path).open(encoding='utf8') as f:
            return list(csv.DictReader(f))

    def key(r):
        return r['rig'], r['motion'], r['proportion'], r['frame']

    data = rows('results/defense/checks/mesh_guard.csv')
    old = rows('review/evidence/surface_check.csv')
    for cap, hits, peak in [(40,74,39.9846),(125,0,107.0419)]:
        sample = [r for r in data if int(r['budget_mm'])==cap]
        assert len(data)==498 and len(set(map(key,sample)))==len(sample)==249
        for w,code in [('0.5','50'), ('0.7','70')]:
            ref = {key(r):int(r['pairs_before']) for r in old if r['weight_gt']==w}
            for r in sample:
                assert ref[key(r)]==int(r['pre'+code])>=int(r['post'+code])>=0
                for s in ('left','right'):
                    assert 0<=float(r[s+'_mm'])<=cap and int(r[s+'_deg']) in range(0,41,2)
                    assert 0<=int(r[s+'_axis'])<=3
        assert max(float(r[s+'_mm']) for r in sample for s in ('left','right'))==peak
        assert sum(int(r['post50'])>0 for r in sample)==hits
        if cap==125:
            assert all(int(r['fingers_included'])==int(r['post70'])==0 for r in sample)
        walk = [r for r in sample if key(r)[:3]==('Soldier','walk','chibi')]
        assert len(walk)==25 and sum(int(r['post50'])>0 for r in walk)==(25 if cap==40 else 0)
        print('PASS',cap,'mm',hits,'frames with intersections. Max wrist shift',peak)


if __name__=='__main__':
    check()
