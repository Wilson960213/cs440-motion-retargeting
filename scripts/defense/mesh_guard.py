"""E10. Replay both budgets, then verify the combined pose with independent E8 masks."""
import sys, argparse, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from src.retarget import mesh_guard as guard
from review.evidence.audit_surface import mark, overlaps
from scripts.defense import clearance as c
from scripts.defense.release import e5, RIGS, PROPS


def xyz(mesh):
    return e5.vertices(mesh,bpy.context.evaluated_depsgraph_get())


def replay(rig,clip,prop,budgets=(40.,125.),protect=None,factory=c.Character):
    e5.clear_scene()
    ch=factory(rig+'.glb',clip,e5.PROPS[prop]['bone_scale'])
    ob=max(ch.meshes,key=lambda o:len(o.data.vertices))
    masks=mark(ob)
    parts=guard.regions(ob)
    row=[]
    paths=guard.plan(ch,ob,xyz,budgets,protect)
    for budget,angles in paths.items():
        for i,turns in enumerate(angles):
            ch.set_frame(ch.fs+i)
            wrist=[ch.head_world(s+'Hand') for s in guard.SIDES]
            original=overlaps(ob,masks)
            guard.apply(ch,turns)
            post=overlaps(ob,masks)
            assert all(post[k][0]<=original[k][0] for k in (.5,.7))
            mm=[(ch.head_world(s+'Hand')-w).length*1000 for s,w in zip(guard.SIDES,wrist)]
            assert max(mm)<=budget+.001
            verts=xyz(ob)
            wider=sum(guard.count(verts,parts,s) for s in guard.SIDES)
            row.append(dict(rig=rig,motion=clip,proportion=prop,frame=i+1,budget_mm=int(budget),
                            left_deg=turns[0][0],right_deg=turns[1][0],left_axis=turns[0][1],right_axis=turns[1][1],left_mm=round(mm[0],4),right_mm=round(mm[1],4),
                            pre50=original[.5][0],post50=post[.5][0],pre70=original[.7][0],post70=post[.7][0],
                            fingers_included=wider))
    return row


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sample', action='store_true')
    p.add_argument('--out', type=Path)
    args=p.parse_args()
    if args.sample and not args.out:
        p.error('Supply a separate --out for a sample')
    rows=[]
    with (ROOT/'review/evidence/surface_check.csv').open(encoding='utf8') as f:
        ref={(r['rig'],r['motion'],r['proportion'],int(r['frame']),r['weight_gt']):r for r in csv.DictReader(f)}
    for rig in RIGS:
        for clip in ('walk','run'):
            for prop in PROPS:
                if args.sample and (rig!='Soldier' or prop!='chibi'):
                    continue
                batch=replay(rig,clip,prop)
                for r in batch:
                    for cut in ('0.5','0.7'):
                        old=ref[rig,clip,prop,r['frame'],cut]
                        assert int(old['pairs_before'])==r['pre'+str(int(100*float(cut)))]
                for cap in (40,125):
                    part=[r for r in batch if r['budget_mm']==cap]
                    print(rig,clip,prop,cap,len(part),sum(bool(r['post50']) for r in part),
                          sum(bool(r['fingers_included']) for r in part),
                          max(max(r['left_mm'],r['right_mm']) for r in part),flush=True)
                rows.extend(batch)
    assert len(rows)==(84 if args.sample else 498)
    e5.save(args.out or ROOT/'results/defense/checks/mesh_guard.csv',rows)
