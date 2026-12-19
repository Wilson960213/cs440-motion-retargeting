"""Run the native VRoid retarget without editing target proportions. Summary data only."""
import sys, tempfile, argparse, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
import numpy as np
from scripts.export_anime_web import CLIPS, AVATARS, FPS
from scripts.defense.study import save,vertices
from src.io.anime_rig import import_vroid, leg_length, AnimeRig, contact_offsets
from src.io.mixamo_glb import MixamoClip,MIXAMO_TO_VRM
from src.io.real_asset import clear_scene


def measure(avatar,work,small,updates):
    clear_scene()
    arm,meshes=import_vroid(str(ROOT/'assets/rigs/anime'/f'{avatar}.vrm'),work)
    body=next(ob for ob in meshes if ob.name.startswith('Body'))
    length=leg_length(arm)
    shoes=sorted({i for f in body.data.polygons if 'Shoes' in body.data.materials[f.material_index].name for i in f.vertices})
    # A's skirt template extends below the shoes. Below 0.60 m the UVs
    # lie entirely outside the nontransparent rows of the cropped shorts.
    visible=sorted({i for f in body.data.polygons for i in f.vertices
                    if not ('F00_008_01_Bottoms' in body.data.materials[f.material_index].name
                            and body.data.vertices[i].co.z<.60)})
    assert shoes and set(shoes).issubset(visible)
    rows=[]
    original={p.name:tuple(p.scale) for p in arm.pose.bones}
    for name,_,_,t0,t1,_ in CLIPS:
        if small and name!='Salute':
            continue
        clip=MixamoClip(str(ROOT/'assets/motions/mixamo_glb'/f'{name}.glb'),FPS)
        rig=AnimeRig(arm,body,clip,hips_scale=length/clip.leg_len)
        assert len(rig.pb)==22
        first=max(0,round(t0*FPS))
        stop=min(clip.n_frames,round(t1*FPS)+1)
        heights=[]
        legacy=[]
        lower=[]
        err=[]
        for i in range(first,stop):
            rig.apply(i)
            bpy.context.view_layer.update()
            v=vertices(body,bpy.context.evaluated_depsgraph_get())
            legacy.append(v[rig.foot_idx,2].min())
            heights.append(v[shoes,2].min())
            lower.append(v[visible,2].min())
            for k,q in clip.frames[i][0].items():
                n=MIXAMO_TO_VRM[k]
                desired=(q.to_matrix() @ rig.restA[n]).to_quaternion().normalized()
                real=rig.pb[n].matrix.to_quaternion().normalized()
                # Double precision angular comparison, invariant to quaternion sign.
                a,b=np.array(desired,dtype=float),np.array(real,dtype=float)
                cos=abs(a@b)/(np.linalg.norm(a)*np.linalg.norm(b))
                err.append(np.degrees(2*np.arccos(min(cos,1.))))
        assert all(tuple(p.scale)==original[p.name] for p in arm.pose.bones)
        offset,mask=contact_offsets(heights)
        old,_=contact_offsets(legacy)
        updates.setdefault(avatar,{})[name]=np.round(offset-old,6).tolist()
        raw=np.array(heights)
        result=raw+offset
        low=np.array(lower)+offset
        assert abs(result[mask]).max()<1e-6 and np.isfinite(err).all()
        # Native browser guard: retain positive clearance and forbid a negative minimum.
        bounded=low+np.maximum(-low,0)
        rows.append(dict(avatar=avatar,motion=name,frames=len(mask),bones=len(rig.pb),fps=FPS,
            rest_leg_m=round(length,5),rotation_max_deg=round(max(err),6),
            legacy_shoe_abs_mm=round(1000*abs((raw+old)[mask]).mean(),4),selected=int(mask.sum()),raw_abs_mm=round(1000*abs(raw[mask]).mean(),4),
            fitted_abs_mm=round(1000*abs(result[mask]).mean(),4),
            max_root_shift_mm=round(1000*abs(offset).max(),4),
            below_1mm=int(sum(low<-.001)),bounded_below_1mm=int(sum(bounded<-.001)),lowest_body_mm=round(1000*low.min(),4)))
        print('CHECK',rows[-1],flush=True)
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--sample',type=Path)
    opts=p.parse_args()
    with tempfile.TemporaryDirectory() as work:
        updates={}
        rows=[]
        for avatar,*_ in AVATARS[:1] if opts.sample else AVATARS:
            rows.extend(measure(avatar,work,bool(opts.sample),updates))
        save(opts.sample or ROOT/'results/defense/checks/avatars.csv',rows)

        if not opts.sample:
            payload={a:{k:v for k,v in clips.items() if any(v)} for a,clips in updates.items()}
            (ROOT/'assets/web/shoe_fit.mjs').write_text(
                '// Vertical residuals in metres against the original export, per clip. Regenerate with avatar_check.py.\n'
                'export const shoeFit='+json.dumps(payload,separators=(',',':'))+';\n',encoding='utf8',newline='\n')
