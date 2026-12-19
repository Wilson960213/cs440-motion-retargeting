"""E5. A paired sole-motion probe with a split by vertex ID, not a new test set."""
import csv
import json
from pathlib import Path
import sys
import numpy as np
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.io.real_asset import clear_scene
from src.retarget.real_pipeline import run_cell

PROPS=json.loads((ROOT/'config/proportions.json').read_text(encoding='utf8'))
PARAMS=json.loads((ROOT/'config/params.json').read_text(encoding='utf8'))
SIDES=['Left','Right']
METHODS={'raw':'L0_naive','travel':'L2_rootmotion','ankle':'L4_full','roll':'L4_full'}
BAND=.012
LIMIT=.050

def get_indices(ch):
    indices={}
    for side in SIDES:
        index=[]
        for j,ob in enumerate(ch.meshes):
            groups={g.index for g in ob.vertex_groups if g.name.split(':')[-1] in {side+'Foot',side+'ToeBase'}}
            ids=[v.index for v in ob.data.vertices if any(g.group in groups and g.weight>.4 for g in v.groups)]
            if ids:
                index.append((j,np.array(ids)))
        assert index,side
        indices[side]=index
    return indices

def vertices(ob,dg):
    obj=ob.evaluated_get(dg)
    mesh=obj.to_mesh()
    try:
        assert len(mesh.vertices)==len(ob.data.vertices)
        arr=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',arr.ravel())
        mw=np.array(obj.matrix_world,dtype=float)
        return arr @ mw[:3,:3].T + mw[:3,3]
    finally:
        obj.to_mesh_clear()

class Capture:
    def __init__(self,record_mesh):
        self.frames=[]
        self.record_mesh=record_mesh
        self.xyz=[]

    def __call__(self,ch,i,trace):
        assert ch.scene.render.fps==24 and ch.scene.render.fps_base==1.
        if not i:
            self.indices=get_indices(ch)
            scales=np.array([tuple(b.scale) for b in ch.arm.pose.bones])
            assert np.all((scales>0.05)&(scales<10)),(ch.tag,scales.min(),scales.max())
            self.ids={s:np.concatenate([ids+1000000*j for j,ids in idx]) for s,idx in self.indices.items()}
        dg=bpy.context.evaluated_depsgraph_get()
        vs=[vertices(ob,dg) for ob in ch.meshes]
        assert all(np.isfinite(v).all() and np.abs(v).max()<10 for v in vs)
        if self.record_mesh:
            self.xyz.append(np.vstack(vs).astype(np.float32))
            if not i:
                faces=[]
                start=0
                for ob in ch.meshes:
                    ob.data.calc_loop_triangles()
                    faces.extend([[k+start for k in t.vertices] for t in ob.data.loop_triangles])
                    start+=len(ob.data.vertices)
                self.faces=np.array(faces,dtype=np.int32)
        self.frames.append({s:dict(mask=bool(trace['stance_'+s[0]]),
                            ankle=np.array(ch.head_world(s+'Foot')),
                            points=np.vstack([vs[j][ids] for j,ids in self.indices[s]]))
                            for s in SIDES})

def pairs(ref, band=BAND):
    """Freeze the support mask and patch selection in the uncorrected clip."""
    for i in range(1,len(ref.frames)):
        for s in SIDES:
            a,b=ref.frames[i-1][s],ref.frames[i][s]
            if a['mask'] and b['mask']:
                # The lower region of this foot, not a claim of physical contact.
                z=a['points'][:,2]
                def patch(parity):
                    pool=ref.ids[s]%2==parity
                    assert pool.any()
                    return pool & (z<=z[pool].min()+band)
                yield i,s,patch(0),patch(1)

def corrections(ref, band=BAND, limit=LIMIT):
    """Integrate change in patch-to-ankle offset, reset at each support onset."""
    out=[{s:np.zeros(2) for s in SIDES} for _ in ref.frames]
    for i,s,fit,_ in pairs(ref, band):
        a,b=ref.frames[i-1][s],ref.frames[i][s]
        drift=np.zeros(2)
        if fit.any():
            da=a['points'][fit,:2]-a['ankle'][:2]
            db=b['points'][fit,:2]-b['ankle'][:2]
            drift=np.median(db-da,axis=0)
        v=out[i-1][s]-drift
        out[i][s]=v*min(1.,limit/max(float(np.linalg.norm(v)),1e-12))
    return out

def measure(ref,cap):
    rows=[]
    for i,s,fit,test in pairs(ref):
        assert np.array_equal(ref.ids[s],cap.ids[s])
        p,q=cap.frames[i-1][s],cap.frames[i][s]
        d=q['points'][test,:2]-p['points'][test,:2]
        rows.append(dict(frame_index=i,foot=s,fit=int(fit.sum()),test=int(test.sum()),
                         drift_mm=float(np.median(np.linalg.norm(d,axis=1))*1000) if test.any() else None,
                         ankle_mm=float(np.linalg.norm(q['ankle'][:2]-p['ankle'][:2])*1000)))
    return rows

def save(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf8',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def run(out,cache=None):
    allrows,per_pair=[],[]
    for rig in ['Xbot','Soldier']:
        for motion in ['walk','run']:
            for prop in ['standard','chibi','longleg']:
                record=cache is not None and rig=='Xbot' and motion=='walk' and prop=='chibi'
                for method,level in METHODS.items():
                    clear_scene()
                    cap=Capture(record)
                    params={'stance':PARAMS['real']['stance'],'foot_lock':{'strength':1.}}
                    m=run_cell(rig+'.glb',motion,prop,PROPS,level,params,observer=cap,
                               anchor_offsets=corrections(ref) if method=='roll' else None)
                    if method=='raw': ref=cap
                    assert len(ref.frames)==len(cap.frames)
                    assert all(a[s]['mask']==b[s]['mask'] for a,b in zip(ref.frames,cap.frames) for s in SIDES)
                    pairs_now=measure(ref,cap)
                    key=dict(rig=rig,motion=motion,proportion=prop,method=method)
                    per_pair.extend([{**key,**p} for p in pairs_now])
                    values=[x['drift_mm'] for x in pairs_now if x['drift_mm'] is not None]
                    row=dict(**key,frames=m['frames'],pairs=len(pairs_now),valid=len(values),
                             sole_mm_per_pair=np.mean(values) if values else None,
                             ankle_m2=m['m2_foot_sliding'] if values else None,
                             ground_mm=m['m3_grounding_m']*1000,
                             rotation_rad=m['m4_rotation_error'],ee_fraction=m['m4_trajectory_error'])
                    allrows.append(row)
                    if record:
                        cache.mkdir(parents=True,exist_ok=True)
                        np.savez(cache/(method+'.npz'),xyz=cap.xyz,faces=cap.faces,
                                 ankles=[[f[s]['ankle'] for s in SIDES] for f in cap.frames],
                                 masks=[[f[s]['mask'] for s in SIDES] for f in cap.frames])
    assert len(allrows)==48
    save(out/'surface.csv',allrows)
    save(out/'pairs.csv',per_pair)
    print('E5 complete',len(allrows),'rows;',len(per_pair),'pair measurements')
    for row in allrows:
        print(*list(row.values())[:4],row['valid'],row['sole_mm_per_pair'])

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path,nargs="?",help="Optional folder for local mesh arrays")
    run(ROOT/'results/defense',parser.parse_args().cache)
