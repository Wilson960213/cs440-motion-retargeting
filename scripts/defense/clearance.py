"""E8. Bounded upper-arm adjustments for a torso capsule, separate from the foot study."""
import sys
from pathlib import Path
import numpy as np
import bpy
from mathutils import Quaternion

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.defense.release import RIGS, PROPS, OUT, e5
from src.io.real_asset import Character
from src.retarget.real_pipeline import TORSO_CHAIN, _rotate_bone
from src.metrics.real_evaluate import penetration


def snapshot(ch):
    return {"torso":{n:tuple(ch.head_world(n)) for n in TORSO_CHAIN},
            "limb":{s+k:tuple(ch.head_world(s+k)) for s in e5.SIDES for k in ("Arm","ForeArm","Hand")}}


def depth(pose, side, radius):
    limb = {k:v for k,v in pose["limb"].items() if k.startswith(side)}
    return penetration([dict(torso=pose["torso"],limb=limb)],radius)*1000


def vertices(ch, sides=e5.SIDES):
    ob = max(ch.meshes,key=lambda obj:len(obj.data.vertices))
    groups = {g.index for g in ob.vertex_groups if g.name.split(":")[-1] in
              {side+k for side in sides for k in ("ForeArm","Hand")}}
    ids = [v.index for v in ob.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)]
    assert len(ids)>10
    return ob,np.asarray(ids)


def surface_depth(ch, subset, radius):
    # A separate surface sample against the SAME proxy, not mesh/mesh collision.
    ob,idx=subset
    pts=e5.vertices(ob,bpy.context.evaluated_depsgraph_get())[idx]
    chain=np.array([tuple(ch.head_world(n)) for n in TORSO_CHAIN])
    distance=np.full(len(pts),np.inf)
    for a,b in zip(chain,chain[1:]):
        u=b-a
        w=np.clip((pts-a)@u/max(u@u,1e-12),0,1)
        distance=np.minimum(distance,np.linalg.norm(pts-a-w[:,None]*u,axis=1))
    return 1000*np.maximum(0.,radius-distance).mean()


def adjust(ch, side, radius, protected=False, cap=None, choices=None):
    """Search up to 12 degrees outward. Optional authored contacts bypass all edits."""
    if protected:
        return 0
    base=snapshot(ch)
    start=depth(base,side,radius)
    if start<=.05:
        return 0
    bone=ch.bone(side+"Arm")
    initial=bone.rotation_quaternion.copy()
    arm=ch.head_world(side+"Arm")
    toward=arm-ch.head_world("Spine2")
    axis=(ch.head_world(side+"ForeArm")-arm).cross(toward)
    if axis.length < 1e-7:
        return 0
    axis=(ch.arm.matrix_world.to_3x3().inverted()@axis).normalized()
    best,angle,rotation=start,0,initial
    for deg in (choices if choices is not None else ((3,6,9,12) if cap is None else (1,2,3,5,8,12))):
        bone.rotation_quaternion=initial
        bpy.context.view_layer.update()
        _rotate_bone(bone,Quaternion(axis,np.deg2rad(deg)))
        bpy.context.view_layer.update()
        pose=snapshot(ch)
        if cap is not None and np.linalg.norm(np.subtract(pose["limb"][side+"Hand"],
                                                         base["limb"][side+"Hand"]))*1000 > cap:
            continue
        score=depth(pose,side,radius)+.15*deg
        if score<best:
            best,angle,rotation=score,deg,bone.rotation_quaternion.copy()
    bone.rotation_quaternion=rotation
    bpy.context.view_layer.update()
    return angle


def main(guarded):
    cases,rows,bones=[],[],[]
    for rig in RIGS:
        for clip in ("walk","run"):
            for prop in PROPS:
                e5.clear_scene()
                ch=Character(rig+".glb",clip,e5.PROPS[prop]["bone_scale"])
                ch.set_frame(ch.fs)
                radius=ch.torso_radius()
                subset=vertices(ch)
                parts = [vertices(ch,[s]) for s in e5.SIDES]
                key=dict(rig=rig,motion=clip,proportion=prop)
                batch=[]
                for i in range(ch.fs,ch.fe+1):
                    ch.set_frame(i)
                    before=snapshot(ch)
                    for s in e5.SIDES:
                        assert adjust(ch,s,radius,True)==0
                    assert before==snapshot(ch)
                    pre=surface_depth(ch,subset,radius)
                    if guarded:
                        skip=[surface_depth(ch,part,radius)<.01 for part in parts]
                        turns=[adjust(ch,s,radius,flag,40.) for s,flag in zip(e5.SIDES,skip)]
                    else:
                        turns=[adjust(ch,s,radius) for s in e5.SIDES]
                    after=snapshot(ch)
                    post=surface_depth(ch,subset,radius)
                    delta=[np.linalg.norm(np.subtract(after['limb'][s+'Hand'],before['limb'][s+'Hand']))*1000
                           for s in e5.SIDES]
                    item=dict(**key,frame=i-ch.fs+1, left_deg=turns[0],right_deg=turns[1],
                              before_mm=penetration([before],radius)*1000,after_mm=penetration([after],radius)*1000,
                              hand_shift_mm=np.mean(delta),peak_hand_mm=max(delta),skin_before_mm=pre,skin_after_mm=post)
                    assert item["after_mm"]<=item["before_mm"]+.001
                    if guarded:
                        assert item["peak_hand_mm"]<=40.001
                    if guarded:
                        for phase,pose in [("before", before), ("after",after)]:
                            bones.append(dict(**key,frame=i-ch.fs+1,phase=phase,
                                      **{name+"_"+axis:round(v,6)
                                         for name,p in {**pose["torso"],**pose["limb"]}.items()
                                         for axis,v in zip("xyz",p)}))
                    batch.append(item)
                rows.extend(batch)
                avg={k:np.mean([r[k] for r in batch]) for k in
                     ("before_mm","after_mm","skin_before_mm","skin_after_mm","hand_shift_mm")}
                cases.append(dict(**key,frames=len(batch),radius_mm=radius*1000,
                                  edited=sum(max(r["left_deg"],r["right_deg"])>0 for r in batch),
                                  **avg,max_hand_mm=max(r["peak_hand_mm"] for r in batch)))
                print("E8",rig,clip,prop,avg,flush=True)
    assert len(cases)==12 and len(rows)==249
    if guarded:
        assert all(r["max_hand_mm"]<=40.001 and r["skin_after_mm"]<=r["skin_before_mm"]+.001
                   for r in cases)
    if guarded:
        e5.save(OUT/"arms_pose.csv",bones)
    suffix="" if guarded else "_wide"
    e5.save(OUT/("arms"+suffix+".csv"),cases)
    e5.save(OUT/("arm_frames"+suffix+".csv"),rows)


if __name__=="__main__":
    main(False)
    main(True)
