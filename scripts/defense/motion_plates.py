"""Render measured frames in lockstep. Cameras remain fixed across treatments."""
import csv
from pathlib import Path
import numpy as np
import bpy
from scripts.defense.release import e5,trial
from scripts.defense.flight_probe import Capture
from scripts.defense.mesh_guard import guard, c, xyz, mark, overlaps

def render(poses,shot,out,preview,orange,blue,mint):
    def frame(key,i,pts,faces,color,cam,origin):
        name=f'{key}_{i:03}'
        if (out/(name+'.jpg')).exists():
            return
        pts=pts.copy()
        pts[:,:2]-=origin
        poses[key]=pts,faces
        shot(name,[(key,color,0,0)],*cam)
    run_cam=(800,960,2.22,.884,.56,.092)
    e5.clear_scene()
    ref=Capture()
    base=dict(stance=e5.PARAMS['real']['stance'])
    e5.run_cell('Xbot.glb','run','standard',e5.PROPS,'L0_naive',base,observer=ref)
    for key,prop,color in [('raw','chibi',orange),('down','chibi',blue),('plant','standard',blue),('lift','standard',mint)]:
        e5.clear_scene()
        cap=e5.Capture(True)
        cfg=base.copy()
        if key=='lift':
            cfg['source_clearance']=dict(source_z=[r['foot_min_z'] for r in ref.frames],stance=[r['stance'] for r in ref.frames])
        e5.run_cell('Xbot.glb','run',prop,e5.PROPS,'L0_naive' if key=='raw' else 'L4_full',cfg,observer=cap)
        for n in ([5,16] if preview else range(1,18)):
            v=cap.xyz[n-1]
            # Follow the runner horizontally for a vertical-height comparison.
            frame(key,n,v,cap.faces,color,run_cam,v.mean(axis=0)[:2])
    raw,_=trial('Xbot','chibi','L0_naive',record=True)
    fixed,_=trial('Xbot','chibi','L4_full',record=True)
    roll,_=trial('Xbot','chibi','L4_full',e5.corrections(raw),record=True)
    origin=fixed.xyz[7].mean(axis=0)[:2]
    for key,cap,color in [('fixed',fixed,blue),('rolling',roll,mint)]:
        for n in ([5,8,10] if preview else range(4,12)):
            frame(key,n,cap.xyz[n-1],cap.faces,color,(1000,690,1.27,.176,.27,.14),origin)
    # Reapply the frozen E10 rotations, preserving wrist limits and verifying triangle counts.
    e5.clear_scene()
    ch=c.Character('Soldier.glb','walk',e5.PROPS['standard']['bone_scale'])
    ob=max(ch.meshes,key=lambda o:len(o.data.vertices))
    ob.data.calc_loop_triangles()
    faces=np.asarray([tuple(t.vertices) for t in ob.data.loop_triangles])
    masks=mark(ob)
    with Path('results/defense/checks/mesh_guard.csv').open(encoding='utf8') as stream:
        rows={(int(r['budget_mm']),int(r['frame'])):r for r in csv.DictReader(stream)
              if r['rig']=='Soldier' and r['motion']=='walk' and r['proportion']=='standard'}
    samples=[]
    for n in ([2,6,15] if preview else range(1,26)):
        for key,budget,color in [('input',0,orange),('budget',40,blue),('free',125,mint)]:
            ch.set_frame(ch.fs+n-1)
            r=rows[budget or 40,n]
            if budget:
                guard.apply(ch,[(float(r[s+'_deg']),int(r[s+'_axis'])) for s in ('left','right')])
            assert overlaps(ob,masks)[.5][0]==int(r['post50' if budget else 'pre50'])
            v=xyz(ob)
            v[:,2]-=v[:,2].min()
            if not budget:
                origin=v.mean(axis=0)[:2]
            samples.append((key,n,v,color,origin))
    for key,n,v,color,origin in samples:
        frame(key,n,v,faces,color,(800,960,2.24,.913,-.85,.11),origin)
