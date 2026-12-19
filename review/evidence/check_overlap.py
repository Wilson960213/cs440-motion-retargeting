"""Run against PR #9 from repo root. Write no changes to repo."""
from pathlib import Path
import sys, csv, math, itertools, statistics
from copy import copy
root=Path.cwd()
sys.path.insert(0,str(root))
from scripts.defense.release import RIGS, PROPS, trial, e5
folder=root/'results/defense'
def read(p):
    with (folder/p).open(encoding='utf8') as f:
        return list(csv.DictReader(f))
src=read('extension/phases.csv')
base=read('pairs.csv')
scores=read('extension/rescore.csv')
data=[]
for rig,prop in itertools.product(RIGS,PROPS):
    def group(r):
        return r['rig']==rig and r['proportion']==prop and r['motion']=='walk'
    cap,_=trial(rig,prop,'L0_naive')
    both=copy(cap)
    both.frames=[{s:dict(f[s],mask=True) for s in e5.SIDES} for f in cap.frames]
    vals={}
    for m,off in [('ankle',None),('roll',e5.corrections(cap))]:
        run,_=trial(rig,prop,'L4_full',off)
        vals[m]={(r['frame_index'],r['foot']):r['drift_mm'] for r in e5.measure(both,run)}
        for r in base:
            if group(r) and r['method']==m:
                assert abs(vals[m][int(r['frame_index']),r['foot']]-float(r['drift_mm']))<0.001
    for band in (10,20,30):
        flags={(int(r['frame']),r['foot']):r for r in src if group(r) and int(r['band_mm'])==band}
        rows=[]
        for i,s in vals['ankle']:
            a=all(cap.frames[j][s]['mask'] for j in (i-1,i))
            assert a==all(flags[j,s]['ankle']=='1' for j in (i,i+1))
            b=all(flags[j,s]['source_phase']!='free' for j in (i,i+1))
            if not (a or b):continue
            rows.append(dict(band=band,rig=rig,prop=prop,frame=i,foot=s,window='both' if a and b else ('ankle_only' if a else 'source_only'),ankle=vals['ankle'][i,s],roll=vals['roll'][i,s]))
        for m in ('ankle','roll'):
            ref,=[r for r in scores if group(r) and r['method']==m and int(r['band_mm'])==band]
            part=[r[m] for r in rows if r['window']!='ankle_only']
            assert len(part)==int(ref['pairs'])
            assert abs(statistics.mean(part)-float(ref['sole_mm']))<0.001
        data.extend(rows)
with (Path(__file__).parent/'overlap.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,fieldnames=data[0].keys())
    w.writeheader()
    w.writerows(data)
for b,w in itertools.product((10,20,30),('both','source_only','ankle_only')):
    group=[r for r in data if r['band']==b and r['window']==w]
    print('GROUP',b,w,len(group),'frame pairs. Use summary.py for equal-case means.')
print('PASS direct mesh replay')
