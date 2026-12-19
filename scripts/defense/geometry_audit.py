"""Read a checkout of b52db5a, measure actual segments, frozen contact pairs and BVH translation.
Run in a fresh Python process with bpy 5.1.2 and NumPy, not an open Blender session.
Usage: python geometry_audit.py path/to/checkout path/to/new_folder
"""
from pathlib import Path
import sys, tempfile, csv, json
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Quaternion

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
out = Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=False, parents=True)
from scripts.defense import study as e
from src.io import bpy_loader
from src.metrics import real_evaluate
from src.metrics.evaluate import foot_sliding

def save(name, rows):
    with (out/name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def check_bvh():
    src = root/'assets/motions/mixamo/walk_test.bvh'
    lines = src.read_text().splitlines()
    start = next(i for i,l in enumerate(lines) if l.startswith('Frame Time')) + 1
    assert "Xposition" in next(l for l in lines if 'CHANNELS' in l).split()[2]
    for k in range(30):
        fields = lines[k+start].split()
        fields[0] = str(.01*k)
        lines[k+start] = ' '.join(fields)
    ret = {}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/'travel.bvh'
        path.write_text('\n'.join(lines)+'\n')
        for p in [src, path]:
            e.clear_scene()
            m = bpy_loader.load_bvh(str(p))
            arm = bpy.context.selected_objects[0]
            start = int(arm.animation_data.action.frame_range[0])
            hips = next(b for b in arm.pose.bones if 'Hips' in b.name)
            def x():
                return float((arm.matrix_world @ hips.head).x)
            before, after = [], []
            for i in range(30):
                bpy.context.scene.frame_set(start+i)
                before.append(x())
            arm.animation_data_clear()
            for i in range(30):
                bpy_loader.apply_pose_to_armature(arm,m,i)
                bpy.context.view_layer.update()
                after.append(x())
            ret[p.name] = dict(input_x_m=before[-1]-before[0], output_x_m=after[-1]-after[0],
                               pairs=sum(sum(a and b for a,b in zip(mask,mask[1:])) for mask in (m['stance_L'],m['stance_R'])))
    return ret

def check_edge_cases():
    def frame(q):
        return dict(rots={'joint':Quaternion(q)},ee={})
    q = (1,0,0,0)
    return dict(bvh=check_bvh(),
        opposite_sign_rad=real_evaluate.fidelity([frame(q)],[frame((-1,0,0,0))],1)['m4_rotation_error'],
        synthetic_empty_m2=foot_sliding([{},{}],[True,False],[False,True]),
        glb_empty_m2=str(real_evaluate.foot_sliding([{},{}],[True,False],[False,True],1)))

segments = [('UpLeg','Leg'), ('Leg','Foot'), ('Foot','ToeBase'), ('Arm','ForeArm'), ('ForeArm','Hand')]
class Capture(e.Capture):
    def __call__(self,ch,i,trace):
        super().__call__(ch,i,trace)
        for side in e.SIDES:
            self.frames[-1][side]['lens'] = [(ch.head_world(side+a)-ch.head_world(side+b)).length for a,b in segments]

def run():
    summary = check_edge_cases()
    lengths, points = [], []
    for rig in ['Xbot','Soldier']:
        for motion in ['walk','run']:
            for prop in ['standard','chibi','longleg']:
                for method in (['raw','ankle','roll'] if motion=='walk' else ['raw']):
                    e.clear_scene()
                    cap = Capture(False)
                    e.run_cell(rig+'.glb',motion,prop,e.PROPS,e.METHODS[method],
                               {'stance':e.PARAMS['real']['stance']},observer=cap,
                               anchor_offsets=e.corrections(raw) if method=='roll' else None)
                    if method == 'raw':
                        raw = cap
                        if prop == 'standard':
                            base = cap
                    key = dict(rig=rig,motion=motion,prop=prop,method=method)
                    for side in e.SIDES:
                        def seq(c):
                            return np.array([f[side]['lens'] for f in c.frames])
                        actual = seq(cap)
                        ratios = actual/seq(base)
                        delta = 1000*(actual-seq(raw))
                        for j,(a,b) in enumerate(segments):
                            r = ratios[:,j]
                            lengths.append(dict(**key,side=side,segment=a+'-'+b,
                                nominal=e.PROPS[prop]['bone_scale'][side+a], min_ratio=r.min(),
                                max_ratio=r.max(),min_mm=actual[:,j].min()*1000,max_mm=actual[:,j].max()*1000,
                                max_abs_change_from_raw_mm=abs(delta[:,j]).max()))
                    if motion!='walk' or method=='raw':
                        continue
                    for i,s,fit,test in e.pairs(raw):
                        ref=raw.frames[i-1][s]['points']
                        a,b=[cap.frames[k][s]['points'] for k in (i-1,i)]
                        d=1000*np.linalg.norm((b-a)[:,:2],axis=1)
                        near=1000*np.linalg.norm(ref[test,None]-ref[None,fit],axis=2).min(axis=1)
                        def minz(k,side):
                            return cap.frames[k][side]['points'][:,2].min()*1000
                        z0,z1=minz(i-1,s),minz(i,s)
                        points.append(dict(**key,foot=s,frame_index=i,test_n=int(test.sum()),
                            coincident_n=int((near<.001).sum()), min_distance_mm=near.min(),
                            start_mm=z0,end_mm=z1,drift_mm=np.median(d[test]),
                            ankle_mm=1000*np.linalg.norm(cap.frames[i][s]['ankle'][:2]-cap.frames[i-1][s]['ankle'][:2])))
    save('segments.csv',lengths)
    save('pairs.csv',points)
    for method in ('ankle','roll'):
        rows = [p for p in points if p['method']==method]
        cases = {(p['rig'],p['prop']) for p in rows}
        assert len(rows)==80 and len(cases)==6
        summary[method] = dict(pairs=len(rows),test_vertices=sum(p['test_n'] for p in rows),
            coincident=sum(p['coincident_n'] for p in rows),pairs_with_duplicate=sum(int(p['coincident_n']>0) for p in rows),
            both_within_10_mm=sum(int(max(p['start_mm'],p['end_mm'])<=10) for p in rows),
            both_above_10_mm=sum(int(min(p['start_mm'],p['end_mm'])>10) for p in rows),
            mean_of_cases_mm=np.mean([np.mean([p['drift_mm'] for p in rows if (p['rig'],p['prop'])==k]) for k in cases]),
            mean_of_pairs_mm=np.mean([p['drift_mm'] for p in rows]))
    (out/'checks.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    print(json.dumps(summary,indent=2))

if __name__=='__main__':
    run()
