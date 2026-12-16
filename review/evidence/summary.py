"""Summarize exported evidence. No numpy, bpy or GPU required. Run from repository root."""
from pathlib import Path
import argparse,csv,math
from statistics import mean
from collections import defaultdict
p=argparse.ArgumentParser()
p.add_argument('--out',type=Path,default=Path(__file__).parent)
out=p.parse_args().out
def table(src,**match):
    with src.open(encoding='utf8') as f:
        return [r for r in csv.DictReader(f) if all(r[k]==str(v) for k,v in match.items())]
def avg(group,k):
    return mean(float(r[k]) for r in group)
def cases(rows,before,after,groupkeys):
    groups=defaultdict(list)
    for r in rows:groups[tuple(r[k] for k in groupkeys)].append(r)
    a,b=([avg(s,k) for s in groups.values()] for k in (before,after))
    return [len(rows),len(groups),mean(a),mean(b),100*(mean(b)/mean(a)-1),sum(y<x for x,y in zip(a,b))]
root=Path('results/defense')
ext=root/'extension'
results=[]
baseline=table(root/'surface.csv')
pairs=table(root/'pairs.csv')
assert len(pairs)==340 and len(baseline)==48
for row in baseline:
    part=[r for r in pairs if all(r[k]==row[k] for k in ('motion','proportion','rig','method'))]
    assert len(part)==int(row['valid'])==int(row['pairs'])
    if part:
        assert abs(avg(part,'drift_mm')-float(row['sole_mm_per_pair']))<1e-6
for m in ('raw','travel','ankle','roll'):
    rows=table(root/'surface.csv',method=m,motion='walk')
    assert len(rows)==6
    print('CHECK','E5',m,avg(rows,'sole_mm_per_pair'),avg(rows,'ankle_m2'))
release=table(ext/'release.csv')
for kind in ('all','without_short_Soldier'):
    for metric in ('knee_rms','ee_fraction'):
        def keyed(method):
            return {(r['rig'],r['proportion']):float(r[metric]) for r in release if r['release']==method
                    and (kind=='all' or (r['rig'],r['proportion'])!=('Soldier','chibi'))}
        a,b=keyed('0'),keyed('fit')
        assert a.keys()==b.keys()
        x,y=mean(a.values()),mean(b.values())
        results.append(['E6_'+metric,kind,len(a),len(a),x,y,100*(y/x-1),sum(b[k]<v for k,v in a.items())])
for band in (10,20,30):
    block=table(out/'overlap.csv',band=band)
    for label in ('target','source','both','source_only'):
        rows=[r for r in block if r['window']==label or (label=='target' and r['window']!='source_only')
              or (label=='source' and r['window']!='ankle_only')]
        result=cases(rows,'ankle','roll',('rig','prop'))
        assert result[1]==6
        if label=='source':
            for i,m in enumerate(('ankle','roll')):
                check=table(ext/'rescore.csv',band_mm=band,method=m)
                assert sum(int(x['pairs']) for x in check)==result[0]
                assert abs(avg(check,'sole_mm')-result[2+i])<.001
        results.append([f'E7_{band}mm',label,*result])
for measure in ('','skin_'):
    results.append(['E8_mm',measure+'depth',*cases(table(ext/'arms.csv'),measure+'before_mm',measure+'after_mm',('rig','motion','proportion'))])
for weight in (.5,.7):
    hits=table(out/'surface_check.csv',weight_gt=weight)
    assert len(hits)==249
    old,new=({(r['rig'],r['proportion'],r['motion'],r['frame']) for r in hits if int(r[key])>0} for key in ('pairs_before','pairs_after'))
    print('CHECK E8',weight,len(old),len(new),'introduced',len(new-old),'removed',len(old-new))
with (out/'comparison.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['metric','subset','rows','cases','before','after','change_pct','lower_cases'])
    w.writerows(results)
print('PASS all summaries')
