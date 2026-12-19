"""Motion holdouts registered at 1b8a693. Never write source poses into the repository."""
from pathlib import Path
import sys, hashlib
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from scripts.defense.mesh_guard import replay, e5, PROPS
from src.io.real_asset import Character,short
from src.io.mixamo_glb import MixamoClip,YAW_180
from src.retarget.real_pipeline import detect_stance

SPRINT=ROOT/'assets/motions/mixamo_glb/Sprint.glb'


class HeldOut(Character):
    """In memory world rotation transfer, Xbot only. Soldier Idle plays natively."""
    def __init__(self,glb,clip,scales):
        self.external=clip=='Sprint'
        super().__init__(glb,'walk' if self.external else clip,scales)
        if not self.external:
            return
        assert glb=='Xbot.glb'
        assert hashlib.sha256(SPRINT.read_bytes()).hexdigest()=='b137982f4f3b08dc3158afde8f8e0955da84f997fd35eb93361e251f93299dfc'
        self.arm.animation_data_clear()
        self.source=MixamoClip(str(SPRINT),24)
        self.fs,self.fe=0,self.source.n_frames-1
        self.pose=[]
        rest={k:self.bone(k).bone.matrix_local.to_quaternion() for k in self.source.bones}
        assert len(rest)==22 and self.fe==12
        for k in self._pb:
            b=self.bone(k)
            b.rotation_mode='QUATERNION'
            b.rotation_quaternion.identity()
            b.location=(0.,0.,0.)
        for deltas,hip in self.source.frames:
            # The reader faces its deltas toward VRoid. Restore the original Mixamo yaw.
            world={k:YAW_180.inverted()@d@YAW_180@rest[k] for k,d in deltas.items()}
            local={}
            for k,r in rest.items():
                parent=self.bone(k).parent
                if parent is None:
                    local[k]=r.inverted()@world[k]
                else:
                    p=short(parent.name)
                    local[k]=r.inverted()@rest[p]@world[p].inverted()@world[k]
            self.pose.append((local,rest['Hips'].inverted()@(YAW_180.inverted()@hip)/self.world_scale))

    def set_frame(self,f):
        if not self.external:
            return super().set_frame(f)
        rotations,loc=self.pose[f]
        for k,r in rotations.items():
            self.bone(k).rotation_quaternion=r
        self.bone('Hips').location=loc
        bpy.context.view_layer.update()


def source(rig,clip):
    e5.clear_scene()
    ch=HeldOut(rig+'.glb',clip,e5.PROPS['standard']['bone_scale'])
    poses=[]
    for f in range(ch.fs,ch.fe+1):
        ch.set_frame(f)
        poses.append((ch.head_world('LeftFoot'),ch.head_world('RightFoot'),ch.stats()))
    left,right,stats=zip(*poses)
    height=max(r['max_z'] for r in stats)-min(r['min_z'] for r in stats)
    masks=detect_stance(left,right,height,**e5.PARAMS['real']['stance'])
    return ch,masks


if __name__=='__main__':
    data=[]
    for rig,clip in [('Xbot','Sprint'),('Soldier','Idle')]:
        for prop in PROPS:
            batch=replay(rig,clip,prop,factory=HeldOut)
            for cap in (40,125):
                group=[r for r in batch if r['budget_mm']==cap]
                print('CHECK',rig,clip,prop,cap,len(group),
                      [sum(r[k]>0 for r in group) for k in ('pre50','post50','pre70','post70','fingers_included')],
                      max(max(r['left_mm'],r['right_mm']) for r in group),flush=True)
            data.extend(batch)
    assert len(data)==366
    e5.save(ROOT/'results/defense/checks/holdout.csv',data)
