"""Supplementary checks, isolated from the original E1-E8 runs. Run at repository root."""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.defense.release import e5, trial, angles, rms, RIGS, PROPS, Motion
from scripts.defense.flight_probe import Capture
OUT=ROOT/'results/defense/checks'


def run_height():
    rows,frames=[],[]
    for rig in RIGS:
        for clip in ['walk','run']:
            cfg=dict(stance=e5.PARAMS['real']['stance'])
            def run(prop, level, params):
                e5.clear_scene()
                cap=Capture()
                metrics=e5.run_cell(rig+'.glb', clip, prop, e5.PROPS, level, params, observer=cap)
                return cap,metrics
            ref,_=run('standard','L0_naive',cfg)
            z=np.array([r['foot_min_z'] for r in ref.frames])
            support=np.array([r['stance'] for r in ref.frames],bool)
            high=z>.005
            for prop in PROPS:
                methods={}
                for method in ['floor','envelope']:
                    params=cfg.copy()
                    if method=='envelope':
                        params['source_clearance']=dict(source_z=z,stance=support)
                    cap,m=run(prop,'L4_full',params)
                    zz=np.array([r['foot_min_z'] for r in cap.frames])
                    assert len(z)==len(zz) and zz.min()>-1e-5
                    methods[method]=zz
                    rows.append(dict(rig=rig,motion=clip,target=prop,method=method,
                        frames=len(z),high=int(high.sum()),support=int(support.sum()),
                        shared=int((support&high).sum()),
                        raw_high_mm=round(z[high].mean()*1000,4) if high.any() else None,
                        retained_mm=round(zz[high].mean()*1000,4) if high.any() else None,
                        retention_pct=round(100*zz[high].sum()/z[high].sum(),3) if high.any() else None,
                        support_max_mm=round(np.max(abs(zz[support]))*1000,6),
                        foot_second_diff_mm=round(rms(np.diff(zz,n=2))*1000,5),
                        m2=m['m2_foot_sliding']))
                for i in range(len(z)):
                    frames.append(dict(rig=rig,motion=clip,target=prop,frame=i+1,
                        support=int(support[i]),high=int(high[i]),raw_mm=z[i]*1000,
                        floor_mm=methods['floor'][i]*1000,envelope_mm=methods['envelope'][i]*1000))
    assert len(rows)==24 and len(frames)==249
    e5.save(OUT/'flight_transfer.csv',rows)
    e5.save(OUT/'flight_frames.csv',frames)


def sweep():
    rows=[]
    for rig in RIGS:
        for prop in PROPS:
            ref,_=trial(rig,prop,'L0_naive')
            # Change one factor at a time. Evaluation always uses the original 12 mm test subset.
            settings=[(band,50,0) for band in (6,12,24)]+[(12,limit,0) for limit in (25,75)]+[(12,50,w) for w in (.5,2,8)]
            for band,limit,weight in settings:
                offsets=e5.corrections(ref,band*.001,limit*.001)
                e5.clear_scene()
                cap=Motion(False)
                cfg=dict(stance=e5.PARAMS['real']['stance'])
                if weight:cfg['stance_fit']=dict(weight=weight,radius=2)
                m=e5.run_cell(rig+'.glb','walk',prop,e5.PROPS,'L4_full',cfg,observer=cap,anchor_offsets=offsets)
                v=e5.measure(ref,cap)
                rows.append(dict(rig=rig,target=prop,fit_band_mm=band,limit_mm=limit,weight=weight,
                    pairs=len(v),sole_mm=np.mean([r['drift_mm'] for r in v]),
                    knee_rms=rms(np.diff(angles(cap),n=2,axis=0)),ee_fraction=m['m4_trajectory_error']))
    assert len(rows)==48
    e5.save(OUT/'sensitivity.csv',rows)


def arms(protected=None):
    from scripts.defense import clearance as c
    from review.evidence.audit_surface import mark,overlaps
    from src.retarget.flight import select_path
    from itertools import product
    import bpy
    protected=protected or {}
    records=[]
    for clip in ['walk','run']:
        e5.clear_scene()
        ch=c.Character('Soldier.glb',clip,e5.PROPS['chibi']['bone_scale'])
        ch.set_frame(ch.fs)
        rad=ch.torso_radius()
        ob,ids=c.vertices(ch)
        masks=mark(ob)[:1]
        sequence=[]
        for i in range(ch.fs,ch.fe+1):
            ch.set_frame(i)
            n=i-ch.fs+1
            base=c.snapshot(ch)
            originals=[ch.bone(s+'Arm').rotation_quaternion.copy() for s in e5.SIDES]
            pre=overlaps(ob,masks)[.5][0]
            options=[]
            for j,side in enumerate(e5.SIDES):
                choices=[]
                locked=side in protected.get(clip,{}).get(str(n),[])
                for d in [0,3,6,8,10,12]:
                    bone=ch.bone(side+'Arm')
                    bone.rotation_quaternion=originals[j]
                    bpy.context.view_layer.update()
                    if d and (locked or c.adjust(ch,side,rad,False,40.,[d])!=d):continue
                    choices.append((d,bone.rotation_quaternion.copy()))
                bone.rotation_quaternion=originals[j]
                bpy.context.view_layer.update()
                options.append(choices)
            row=[]
            for l,r in product(*options):
                for side,(_,rot) in zip(e5.SIDES,(l,r)):
                    ch.bone(side+'Arm').rotation_quaternion=rot
                bpy.context.view_layer.update()
                hits=overlaps(ob,masks)[.5][0]
                if hits>pre:continue
                pose=c.snapshot(ch)
                shift=max(np.linalg.norm(np.subtract(pose['limb'][s+'Hand'],base['limb'][s+'Hand']))*1000 for s in e5.SIDES)
                if shift>40.001:continue
                skin=c.surface_depth(ch,(ob,ids),rad)
                row.append(dict(angles=[l[0],r[0]],hits=hits,pre=pre,shift=shift,skin=skin,
                    cost=80*bool(hits)+.2*hits+skin+.003*shift*shift))
            sequence.append(row)
        for weight in (0.,.12):
            selected=select_path(sequence,weight)
            for i,v in enumerate(selected):
                records.append(dict(motion=clip,weight=weight,frame=i+1,left_deg=v['angles'][0],
                    right_deg=v['angles'][1],pairs_before=v['pre'],pairs_after=v['hits'],
                    peak_hand_mm=v['shift'],skin_mm=v['skin']))
    assert len(records)==84
    return records


if __name__=='__main__':
    import argparse,json
    p=argparse.ArgumentParser()
    p.add_argument('--protected',type=Path,help='JSON keyed by motion and one-based frame, then a list of Left/Right')
    p.add_argument('--output',type=Path,default=OUT)
    opts=p.parse_args()
    OUT=opts.output
    if opts.protected:
        if OUT.resolve()==(ROOT/'results/defense/checks').resolve():
            p.error('Supply a separate --output for annotated runs.')
        labels=json.loads(opts.protected.read_text(encoding='utf8'))
        for clip,frames in labels.items():
            if clip not in ('walk','run') or any(str(int(i))!=i or not 1<=int(i)<=(25 if clip=='walk' else 17) or
                     not isinstance(v,list) or not set(v)<=set(e5.SIDES) for i,v in frames.items()):
                p.error('Invalid contact labels')
        e5.save(OUT/'arm_path.csv',arms(labels))
    else:
        run_height()
        sweep()
        e5.save(OUT/'arm_path.csv',arms())
        print('PASS E9 and sensitivity, selected arm path')
