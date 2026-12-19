"""Independent surface diagnostic for E8. No mesh exports or rendering."""
import argparse,csv,sys
from pathlib import Path
from collections import Counter
import numpy as np
import bpy
from mathutils.bvhtree import BVHTree
root = Path.cwd()
sys.path.insert(0,str(root))
from scripts.defense import clearance as c
from scripts.defense.release import e5

def mark(ob):
    """Disjoint face sets. All vertices must have sufficient total skin weight."""
    arm={s+n for s in e5.SIDES for n in ('ForeArm','Hand')}
    torso=set(c.TORSO_CHAIN)
    names={g.index:g.name.split(':')[-1] for g in ob.vertex_groups}
    w=np.array([[sum(g.weight for g in v.groups if names[g.group] in zone) for zone in (arm,torso)]
                for v in ob.data.vertices])
    ob.data.calc_loop_triangles()
    tri=np.array([tuple(t.vertices) for t in ob.data.loop_triangles])
    assert w.max()<1.001
    masks=[]
    for cutoff in (.5,.7):
        parts=[]
        for j in (0,1):
            good=(w[tri,j]>cutoff).all(axis=1)
            ids,ind=np.unique(tri[good].ravel(),return_inverse=True)
            assert len(ids)>5
            parts.append((ids,ind.reshape(-1,3).tolist()))
        assert not np.intersect1d(parts[0][0],parts[1][0]).size
        masks.append((cutoff,parts))
    return masks

def overlaps(ob,masks):
    xyz=e5.vertices(ob,bpy.context.evaluated_depsgraph_get())
    result={}
    for cut,parts in masks:
        a,b=(BVHTree.FromPolygons(xyz[idx].tolist(),tri,all_triangles=True,epsilon=0.0) for idx,tri in parts)
        hits=a.overlap(b)
        result[cut]=(len(hits),len(set(i for i,j in hits)))
    return result

def check(out,small=False):
    # Validate the intersection test on one crossing and one separated triangle.
    def tri(pts):
        return BVHTree.FromPolygons(pts,[(0,1,2)],all_triangles=True,epsilon=0.0)
    a=tri([(-1,-1,0),(1,-1,0),(0,1,0)])
    b=tri([(-.1,0,-1),(.1,0,-1),(0,0,1)])
    d=tri([(-1,-1,1),(1,-1,1),(0,1,1)])
    assert len(a.overlap(b))==1 and not a.overlap(d)
    with (c.OUT/'arm_frames.csv').open(encoding='utf8') as f:
        expected={(r['rig'],r['motion'],r['proportion'],int(r['frame'])):r for r in csv.DictReader(f)}
    rows=[]
    for rig in c.RIGS:
        for clip in ('walk','run'):
            for prop in c.PROPS:
                if small and (clip!='walk' or prop!='chibi'):continue
                e5.clear_scene()
                ch=c.Character(rig+'.glb',clip,e5.PROPS[prop]['bone_scale'])
                ch.set_frame(ch.fs)
                ob=max(ch.meshes,key=lambda o:len(o.data.vertices))
                masks=mark(ob)
                rad=ch.torso_radius()
                sides=[c.vertices(ch,[s]) for s in e5.SIDES]
                batch=[]
                for frame in range(ch.fs,ch.fe+1):
                    ch.set_frame(frame)
                    n=frame-ch.fs+1
                    ref=expected[rig,clip,prop,n]
                    before=overlaps(ob,masks)
                    protect=[c.surface_depth(ch,part,rad)<.01 for part in sides]
                    turns=[c.adjust(ch,s,rad,flag,40.) for s,flag in zip(e5.SIDES,protect)]
                    assert turns==[int(ref[k]) for k in ('left_deg','right_deg')],(rig,clip,prop,n,turns)
                    after=overlaps(ob,masks)
                    for cut,parts in masks:
                        batch.append(dict(rig=rig,motion=clip,proportion=prop,frame=n,weight_gt=cut,
                            arm_faces=len(parts[0][1]),torso_faces=len(parts[1][1]),
                            pairs_before=before[cut][0],pairs_after=after[cut][0],
                            arm_faces_hit_before=before[cut][1],arm_faces_hit_after=after[cut][1]))
                rows+=batch
                print('MESH',rig,clip,prop,'frames with overlap before/after',*[sum(x[k]>0 for x in batch if x['weight_gt']==.5) for k in ('pairs_before','pairs_after')],flush=True)
    assert len(rows)==(98 if small else 498)
    for cut in (.5,.7):
        parts=[r for r in rows if r['weight_gt']==cut]
        print('TOTAL',cut,'binary before/after counts',Counter((int(r['pairs_before']>0),int(r['pairs_after']>0)) for r in parts))
        print('COUNTS',cut,'arm faces hit change',Counter(np.sign(r['arm_faces_hit_after']-r['arm_faces_hit_before']) for r in parts))
    out.mkdir(exist_ok=True,parents=True)
    with (out/('surface_sample.csv' if small else 'surface_check.csv')).open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print('PASS selected surface replay')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path(__file__).parent)
    p.add_argument('--sample',action='store_true')
    args=p.parse_args()
    check(args.out,args.sample)
