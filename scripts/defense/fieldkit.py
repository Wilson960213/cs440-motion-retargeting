"""Bake anonymous side-view shoe profiles, with no method or contact predictions displayed."""
import argparse
import json
import sys
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.defense.holdout import source
from scripts.defense.release import trial,e5


def outline(p,axis,base):
    # Discard skin, rig and lateral depth. Quantize a projected cross section to 32 bins.
    u=p[:,:2]@axis
    v=p[:,2]-base
    edges=np.linspace(u.min(),u.max()+1e-7,33)
    out=[]
    for a,b in zip(edges,edges[1:]):
        z=v[(u>=a)&(u<b)]
        if len(z):
            out.append([round((a+b)*500),round(z.min()*1000),round(z.max()*1000)])
    return out


def axis_of(diffs):
    d=np.mean(diffs,axis=0)[:2]
    return d/np.linalg.norm(d)


def observe(rig,clip):
    ch,_=source(rig,clip)
    ids=e5.get_indices(ch)
    frames=[]
    diffs=[]
    for f in range(ch.fs,ch.fe+1):
        ch.set_frame(f)
        dg=bpy.context.evaluated_depsgraph_get()
        vs=[e5.vertices(ob,dg) for ob in ch.meshes]
        diffs.extend([np.array(ch.head_world(s+'ToeBase')-ch.head_world(s+'Foot')) for s in e5.SIDES])
        frames.append([np.vstack([vs[j][idx] for j,idx in ids[s]]) for s in e5.SIDES])
    base=min(p[:,2].min() for f in frames for p in f)
    return [[outline(p,axis_of(diffs),base) for p in frame] for frame in frames]


def compare(rig,prop):
    ref,_=trial(rig,prop,'L0_naive')
    fixed,_=trial(rig,prop,'L4_full')
    roll,_=trial(rig,prop,'L4_full',e5.corrections(ref))
    axis=axis_of([f[s]['joints'][3]-f[s]['joints'][2] for f in ref.frames for s in e5.SIDES])
    return [[[outline(f[s]['points'],axis,0.) for s in e5.SIDES] for f in cap.frames] for cap in [fixed,roll]]


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('out',type=Path,nargs='?',default=ROOT/'results/defense/CS440_Field.html')
    opts=parser.parse_args()
    obs={r+' '+c:observe(r,c) for r,c in [('Xbot','walk'),('Xbot','Sprint'),('Soldier','Idle')]}
    comp={r+' '+p:compare(r,p) for r in ('Xbot','Soldier') for p in ('standard','chibi','longleg')}
    assert list(map(len,obs.values()))==[24,13,48] and sum(len(a[0]) for a in comp.values())==147
    print('profiles',list(map(len,obs.values())),list(len(a[0]) for a in comp.values()))
    data=json.dumps(dict(obs=obs,comp=comp),separators=(',',':'))
    src=Path(__file__).with_name('field.html').read_text(encoding='utf8')
    opts.out.write_text(src.replace('__PROFILES__',data),encoding='utf8',newline='\n')
