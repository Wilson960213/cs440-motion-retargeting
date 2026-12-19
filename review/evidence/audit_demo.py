"""Compare the historic 30 fps studio demo at its actual proportions. No rendering."""
import argparse, csv, importlib.util, json, shutil, sys, tempfile
from pathlib import Path
import numpy as np
import bpy
ROOT=Path.cwd()
sys.path.insert(0,str(ROOT))
from src.io.real_asset import apply_bone_scale

def probe(demo,rig,legacy):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    demo.REAL=str(ROOT/'assets/rigs/real')
    demo.CHAR=rig+'.glb'
    demo.CLIP='walk'
    demo.apply_bone_scale=lambda arm,factors: apply_bone_scale(arm,factors,legacy_scale=legacy)
    scene,_,_=demo.setup_scene()
    assert scene.render.fps==30
    a=demo.import_character(demo.SRC_X,'naive')
    b=demo.import_character(demo.DST_X,'full')
    start,end=map(int,a['act'].frame_range)
    scene.frame_start,scene.frame_end=start,end
    frames=range(start,end+1)
    lows=np.array([demo.foot_min_z(a,i) for i in frames])
    ctrl=b['ctrl']
    ctrl.animation_data_create()
    for i,z in zip(frames,lows):
        ctrl.location.z=-float(z)
        ctrl.keyframe_insert('location',index=2,frame=i)
    for fc in ctrl.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    after=np.array([demo.foot_min_z(b,i) for i in frames])
    scales={pb.name:tuple(pb.scale) for pb in a['arm'].pose.bones}
    ref=json.loads((ROOT/'results/blender_real'/rig.lower()/'metrics.json').read_text(encoding='utf8'))
    assert ref['source']['frames']==[start,end]
    nums=[np.mean(abs(lows)),min(lows),max(lows),np.mean(abs(lows-lows.mean())),np.mean(abs(after)),max(abs(after))]
    expected=[ref['naive'][k] for k in ['grounding_error_m','float_min_m','float_max_m']]+[ref['constant_shift_only']['residual_error_m']]+[ref['full_pipeline'][k] for k in ('grounding_error_m','max_error_m')]
    same=all(round(float(x),4)==y for x,y in zip(nums,expected))
    data=dict(rig=rig,legacy=legacy,frames=len(lows),bones=len(scales),matches_six_metrics_at_4dp=same,
              naive_m=nums[0],min_m=nums[1],max_m=nums[2],constant_m=nums[3],grounded_m=nums[4],max_grounded_m=nums[5])
    print('CHECK',data)
    return data,scales,np.stack([lows,after])

def main(out):
    out.mkdir(exist_ok=True,parents=True)
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'scripts/build_real_demo.py'
        path.parent.mkdir()
        shutil.copyfile(ROOT/'scripts/build_real_demo.py',path)
        spec=importlib.util.spec_from_file_location('studio_demo',path)
        demo=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        for rig in ['Xbot','Soldier']:
            old,sa,ta=probe(demo,rig,True)
            new,sb,tb=probe(demo,rig,False)
            assert set(sa)==set(sb)
            ds=max(abs(x-y) for n in sa for x,y in zip(sa[n],sb[n]))
            dt=float(abs(ta-tb).max())
            print('CASE',rig,'max scale delta',ds,'max low delta (m)',dt)
            for r in [old,new]:
                rows.append(dict(**r,max_scale_change=ds,max_foot_z_change_m=dt))
    with (out/'demo_check.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    assert all(r['matches_six_metrics_at_4dp'] and r['max_scale_change']<1e-6 and r['max_foot_z_change_m']<1e-6 for r in rows)
    print('PASS demo comparison')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--out',type=Path,default=Path(__file__).parent)
    main(p.parse_args().out)
