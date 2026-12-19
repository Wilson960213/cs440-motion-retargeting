"""Regression checks with only numpy. No Blender or network needed."""
from pathlib import Path
import sys, csv, math
from statistics import mean
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from src.retarget.flight import envelope,select_path


def table(name):
    with (root/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def check():
    z=[0,.02,.02,0,.03,0]
    np.testing.assert_allclose(envelope(z,[0,0,1,0,0,0]),[0,.02,0,0,0,0])
    assert envelope(z,[1]*6,support_override=[-1,-1,-1,-1,0,1])[4]==.03
    for bad in [[],[1,np.nan],[1,0]]:
        try:envelope(bad,[0])
        except ValueError:pass
        else:raise AssertionError('invalid height sequence')
    base=dict(angles=[0,0],cost=1)
    turn=dict(angles=[8,8],cost=0)
    assert select_path([[base],[base,turn],[base]])==[base]*3
    e1=table('results/csv/real_e1.csv')
    for prop,n in [('standard',5),('chibi',4),('longleg',4)]:
        for level in ['L0_naive','L1_normalized','L4_full']:
            rows=[r for r in e1 if r['proportion']==prop and r['level']==level]
            valid=[float(r['m2_foot_sliding']) for r in rows if math.isfinite(float(r['m2_foot_sliding']))]
            assert len(valid)==n
            if prop=='standard' and level=='L0_naive':
                walk=next(float(r['m2_foot_sliding']) for r in rows if r['motion']=='walk')
                assert round(walk,3)==.786 and round(mean(valid),3)==.210
    e4=table('review/evidence/e4_frozen.csv')
    assert [int(e4[i]['pairs']) for i in [0,-1]]==[1,22] and float(e4[-1]['reach_max'])>1
    directory='results/defense/checks/'
    fixed=table(directory+'e1_fixed.csv')
    assert len(fixed)==60
    for clip in {r['motion'] for r in fixed}:
        for window in ('standard','intersection'):
            rows=[r for r in fixed if r['motion']==clip and r['window']==window]
            assert len(rows)==6 and len({r['evaluated_pairs'] for r in rows})==1
            for r in rows:
                assert int(r['pairs'])==len(r['evaluated_pairs'].split())
                assert bool(r['ankle_mm']) == bool(int(r['pairs']))
    walk=[r for r in fixed if (r['motion'],r['window'],r['level'])==('walk','standard','L4_full')]
    assert [round(float(r['ankle_mm']),2) for r in walk]==[.04,19.35,32.45]
    assert all(r['pairs']=='22' for r in walk)
    flight=table(directory+'flight_transfer.csv')
    frames=table(directory+'flight_frames.csv')
    assert len(flight)==24 and len(frames)==249
    assert [int(r['frame']) for r in frames if r['target']=='standard' and r['high']==r['support']=='1']==[20]
    for r in flight:
        assert float(r['support_max_mm'])<.001
        if r['motion']=='run' and r['method']=='envelope':
            assert round(float(r['retention_pct']),1)=={'Xbot':94.4,'Soldier':94.6}[r['rig']]
            assert int(r['shared'])==0
    sens=table(directory+'sensitivity.csv')
    assert len(sens)==48
    for band,limit,w,v in [(12,25,0,2.20),(12,50,0,1.21),(12,75,0,1.14),(12,50,2,1.08)]:
        rows=[r for r in sens if tuple(float(r[k]) for k in ('fit_band_mm','limit_mm','weight'))==(band,limit,w)]
        assert len(rows)==6 and sum(int(r['pairs']) for r in rows)==80
        assert round(mean(float(r['sole_mm']) for r in rows),2)==v
    arms=table(directory+'arm_path.csv')
    assert len(arms)==84 and max(float(r['peak_hand_mm']) for r in arms)<=40.001
    assert all(int(r['pairs_after'])<=int(r['pairs_before']) for r in arms)
    for clip in ('walk','run'):
        slew=[]
        for w in (0,.12):
            rows=[r for r in arms if r['motion']==clip and float(r['weight'])==w]
            angles=np.array([[float(r['left_deg']),float(r['right_deg'])] for r in rows])
            slew.append(np.mean(np.diff(angles,axis=0)**2)**.5)
            if clip=='walk':
                assert sum(int(r['pairs_after']) for r in rows)==(6674 if w else 6670)
        assert slew[1]<slew[0]
    print('PASS E1 coverage, E4 reach, E9 transfer, 48 sensitivity cases, bounded arm paths')


if __name__=='__main__':check()
