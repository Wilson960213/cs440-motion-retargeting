"""Run in the repository root. Output goes beside this script unless --out is set."""
from pathlib import Path
import sys, math, csv, json, argparse
from statistics import mean
from collections import defaultdict
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from experiments.run_real_experiments import cell_params, PROPS, REAL, GLB
from src.io.real_asset import clear_scene
from src.retarget.real_pipeline import run_cell
from src.metrics.real_evaluate import foot_sliding


def load(file):
    with Path(file).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (out/name).open('w', encoding='utf8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def pairs(trace):
    return [(i,s) for i in range(1,len(trace)) for s in ('Left','Right')
            if all(trace[j]['stance_'+s[0]] for j in (i-1,i))]


def lengths(trace, mask):
    return [math.dist(trace[i-1]['ank'][s][:2],trace[i]['ank'][s][:2]) for i,s in mask]


def rerun(r):
    clip,prop,level = [r[k] for k in ('motion','proportion','level')]
    clear_scene()
    trace=[]
    params=cell_params(stance={k:float(r[k]) for k in REAL['stance']} if 'velocity_threshold' in r else None)
    result=run_cell(GLB,clip,prop,PROPS,level,params,trace=trace)
    for k in ('m2_foot_sliding','m4_fidelity','m3_grounding_m','m1_penetration'):
        assert np.isclose(result[k],float(r[k]),atol=1e-6,rtol=1e-6,equal_nan=True), (clip,prop,level,k,result[k],r[k])
    mask=pairs(trace)
    dist=lengths(trace,mask)
    h=result['height_m']  # stored to four decimals
    if dist:
        assert math.isclose(sum(dist)/h,result['m2_foot_sliding'],rel_tol=1e-4,abs_tol=1e-8)
    else:
        assert math.isnan(result['m2_foot_sliding'])
    item=dict(motion=clip,proportion=prop,level=level,frames=len(trace),pairs=len(mask),
              height_m=h,m2_H=result['m2_foot_sliding'],
              ankle_mm_sum=sum(dist)*1000 if dist else None,
              ankle_mm_per_pair=mean(dist)*1000 if dist else None,
              m3_m=result['m3_grounding_m'],m4=result['m4_fidelity'],
              reach_max=result['ik_reach_max'])
    return item,trace


def run():
    e1,e2,e3,e4=[load(f'results/csv/real_e{i}.csv') for i in (1,2,3,4)]
    configs=defaultdict(list)
    for i,table in enumerate((e1,e2,e3,e4),1):
        for r in table:
            key=tuple(r[k] for k in ('motion','proportion','level'))+(
                float(r.get('lock_strength',1)),*(float(r.get(k,v)) for k,v in REAL['stance'].items()))
            configs[key].append(i)
    print('CONFIG',len(configs),'unique settings in',sum(map(len,configs.values())),'rows')
    assert [len(t) for t in (e1,e2,e3,e4)]==[45,75,10,12]
    print('DEFINED',*[sum(math.isfinite(float(r['m2_foot_sliding'])) for r in t) for t in (e1,e2,e3,e4)])
    # Two consecutive 10 mm steps on level ground for one foot at H=2 m.
    example=[{'ank':{'Left':(x,0,0)}} for x in (0,.01,.02)]
    value=foot_sliding(example,[True]*3,[False]*3,2.)
    assert math.isclose(value,.01)
    print('ACCUMULATION TEST',value)
    ref=None
    e1out=[]
    for r in e1:
        if r['level']=='L1_normalized':continue
        item,t=rerun(r)
        if (item['motion'],item['proportion'],item['level'])==('walk','chibi','L4_full'):
            ref=pairs(t)
        e1out.append(item)
    assert len(ref)==8
    save('e1_coverage.csv',e1out)
    for prop in ('standard','chibi','longleg'):
        for level in ('L0_naive','L4_full'):
            subset=[r for r in e1out if (r['proportion'],r['level'])==(prop,level) and r['pairs']]
            print('MEANS',prop,level,len(subset),mean(r['m2_H'] for r in subset),
                  mean(r['ankle_mm_per_pair'] for r in subset),
                  {r['motion']:r['pairs'] for r in subset})
    sweep=[]
    for row in e4:
        r,t=rerun(row)
        v,h=[float(row[k]) for k in ('velocity_threshold','height_threshold')]
        r.update(v=v,h=h,default_pairs=len(ref),shared_pairs=len(set(pairs(t)).intersection(ref)),
                 default_ankle_mm_per_pair=mean(lengths(t,ref))*1000)
        sweep.append(r)
        print('SWEEP',v,h,r['pairs'],r['m2_H'],r['default_ankle_mm_per_pair'],r['reach_max'],r['m4'])
    save('e4_frozen.csv',sweep)
    print('PASS contact audit')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path(__file__).parent)
    out=p.parse_args().out
    out.mkdir(exist_ok=True,parents=True)
    run()
