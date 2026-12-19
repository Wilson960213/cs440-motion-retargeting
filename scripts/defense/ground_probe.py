"""Read-only diagnostic for cs440-motion-retargeting, commit 7aaed94.
Run with the defense Python environment. Args are the repo root and output folder.
Keeps E5's solver and masks unchanged, probes scoring and both knee angles.
"""
from pathlib import Path
import sys
import csv
import numpy as np

repo, out = map(lambda s: Path(s).resolve(), sys.argv[1:3])
sys.path.insert(0,str(repo))
from scripts.defense import study as e5

out.mkdir(exist_ok=True,parents=True)
assert e5.BAND==.012 and e5.LIMIT==.050
with (repo/'results/defense/pairs.csv').open(encoding='utf8') as f:
    original={(r['rig'],r['proportion'],r['method'],int(r['frame_index']),r['foot']):float(r['drift_mm'])
              for r in csv.DictReader(f) if r['motion']=='walk'}

class Capture(e5.Capture):
    def __call__(self, ch, i, trace):
        super().__call__(ch,i,trace)
        for side in e5.SIDES:
            hip,knee,ankle = [np.array(ch.head_world(side+s),dtype=float) for s in ('UpLeg','Leg','Foot')]
            u,v = knee-hip, ankle-knee
            assert min(np.linalg.norm(u),np.linalg.norm(v))>1e-5
            self.frames[-1][side]['flex'] = np.degrees(np.arctan2(np.linalg.norm(np.cross(u,v)),u@v))
            self.frames[-1][side]['leg'] = np.vstack([hip,knee,ankle,np.array(ch.head_world(side+'ToeBase'))])

def run(rig,prop,level,offsets=None):
    e5.clear_scene()
    c=Capture(False)
    e5.run_cell(rig+'.glb','walk',prop,e5.PROPS,level,
                {'stance':e5.PARAMS['real']['stance'],'foot_lock':{'strength':1.0}},
                observer=c,anchor_offsets=offsets)
    return c

def knee(c):
    return np.array([[a[s]['flex'] for s in e5.SIDES] for a in c.frames])

def gap(f,s):
    heights={t: f[t]['points'][:,2].min() for t in e5.SIDES}
    return (heights[s]-min(heights.values()))*1000

detail,summary,curves,leg=[],[],[],[]
err=0.
for rig in ['Xbot','Soldier']:
    for prop in ['standard','chibi','longleg']:
        ref=run(rig,prop,'L0_naive')
        delta=e5.corrections(ref)
        for scale,method in enumerate(('ankle','r25','r50','r75','roll')):
            alpha=scale/4
            scaled=[{k:alpha*v for k,v in f.items()} for f in delta]
            cap=run(rig,prop,'L4_full',None if method=='ankle' else scaled)
            assert all(np.array_equal(ref.ids[s],cap.ids[s]) for s in e5.SIDES)
            assert all(a[s]['mask']==b[s]['mask'] for a,b in zip(ref.frames,cap.frames,strict=True) for s in e5.SIDES)
            q=knee(cap)
            # Central second difference of the correction, with no wrap across the clip seam.
            curvature=np.diff(q-knee(ref),n=2,axis=0)
            key=dict(rig=rig,proportion=prop,method=method,alpha=alpha)
            if rig=='Soldier' and prop=='chibi':
                for idx,frame in enumerate(cap.frames):
                    pts=frame['Left']['leg']
                    leg.append(dict(**key,frame=idx+1,
                          **{j+'_'+s:float(v) for j,point in zip(('hip','knee','ankle','toe'),pts)
                             for s,v in zip('xyz',point)}))
            for j,s in enumerate(e5.SIDES):
                for t in range(len(q)):
                    curves.append(dict(**key,frame=t+1,foot=s,support=int(ref.frames[t][s]['mask']),
                                       flex_deg=float(q[t,j]),raw_deg=float(knee(ref)[t,j]),
                                       flex_delta2=float(np.diff(q,n=2,axis=0)[t-1,j]) if 0<t<len(q)-1 else None))
            rows=[]
            for i,s,_,test in e5.pairs(ref):
                f,g=ref.frames[i-1],ref.frames[i]
                h=max(gap(f,s),gap(g,s))
                actual=cap.frames[i][s]['points']-cap.frames[i-1][s]['points']
                drift=np.linalg.norm(actual[:,:2],axis=1)*1000
                z=f[s]['points'][:,2]*1000
                odd=ref.ids[s]%2==1
                r=dict(**key,frame_from=i,frame_to=i+1,foot=s,max_raw_gap_mm=h,near10=int(h<=10))
                for b in [6,12,24]:
                    mask=odd & (z<=z[odd].min()+b)
                    if b==12:
                        assert np.array_equal(mask,test)
                    r['drift_'+str(b)+'mm']=float(np.median(drift[mask]))
                if method in ('ankle','roll'):
                    err=max(err,abs(original[rig,prop,method,i,s]-r['drift_12mm']))
                rows.append(r)
            detail.extend(rows)
            close=[r['drift_12mm'] for r in rows if r['near10']]
            result=dict(**key,pairs=len(rows),near10=len(close),
                **{'drift_'+str(b)+'mm': float(np.mean([r['drift_'+str(b)+'mm'] for r in rows])) for b in (6,12,24)},
                near10_drift_mm=float(np.mean(close)) if close else None,
                knee_delta2_rms_deg_per_frame2=float(np.sqrt(np.mean(curvature**2))),
                knee_delta2_peak_deg_per_frame2=float(np.max(abs(curvature))),
                knee_total_rms_deg_per_frame2=float(np.sqrt(np.mean(np.diff(q,n=2,axis=0)**2))))
            summary.append(result)
            print('RESULT',result,flush=True)
assert len(detail)==400 and len(summary)==30 and len(curves)==1470 and err<1e-3,err
e5.save(out/'probe_pairs.csv',detail)
e5.save(out/'probe_cases.csv',summary)
e5.save(out/'probe_knees.csv',curves)
e5.save(out/'probe_leg.csv',leg)
print('E5 max diff mm',err)
