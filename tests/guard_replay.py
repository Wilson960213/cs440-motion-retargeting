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


    held=rows('results/defense/checks/holdout.csv')
    assert len(held)==366
    for budget,remaining in ((40,58),(125,3)):
        g=[r for r in held if int(r['budget_mm'])==budget]
        assert len(set(map(key,g)))==len(g)==183
        assert {r['motion'] for r in g}=={'Sprint','Idle'}
        assert sum(int(r['pre50'])>0 for r in g)==66
        assert sum(int(r['post50'])>0 for r in g)==remaining
        assert all(0<=int(r['post50'])<=int(r['pre50']) and
                   max(float(r[s+'_mm']) for s in ('left','right'))<=budget for r in g)
        if budget==125:
            assert all(r['motion']=='Sprint' for r in g if int(r['post50']))
    a=rows('results/defense/checks/avatars.csv')
    assert len({(r['avatar'],r['motion']) for r in a})==len(a)==45
    assert len({r['avatar'] for r in a})==3 and len({r['motion'] for r in a})==15
    assert sum(int(r['frames']) for r in a)==3807 and sum(int(r['selected']) for r in a)==3655
    assert all(int(r['bones'])==22 and 0<=float(r['rotation_max_deg'])<.0001 and
               float(r['fitted_abs_mm'])<.001 and int(r['bounded_below_1mm'])==0 for r in a)
    assert sum(int(r['below_1mm']) for r in a)==12
    print('PASS E11 and E12, 183 held-out poses per budget, 3807 native poses')


if __name__=='__main__':
    check()
