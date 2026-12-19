"""Three rest designs of AvatarSample_A. Keep .vrm, .blend and intermediate frames private.
Blender -b --factory-startup -P scripts/portfolio/avatar_variants.py -- OUT --preview
"""
import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.io.anime_rig import import_vroid, AnimeRig, leg_length, contact_offsets
from src.io.mixamo_glb import MixamoClip
from src.io.real_asset import clear_scene
from scripts.portfolio.cinematic import add_light,add_plane,principled_materials

# Leg length, torso length, shoulder reach, head size, body width, glove/shoe scale.
DESIGNS={'Original':(1,1,1,1,1,1),'Mini':(.73,.80,.79,1.20,.96,.94),
         'Chibi':(.46,.62,.58,1.45,.89,.90)}


def tailor(arm,objects,label):
    """Warp bind-space coordinates and joint origins together. Preserve bone roll,
    facial morphs and weights. All animation channels retain unit scale."""
    leg,torso,reach,face,width,shoe=DESIGNS[label]
    if label=='Original':
        return
    bones=arm.data.bones
    def pt(name):
        return np.array(bones['J_Bip_'+name].head_local)
    ankle,hip,shoulder,neck,head=[pt(k)[2] for k in ('L_Foot','L_UpperLeg','L_UpperArm','C_Neck','C_Head')]
    armpit,wrist=[abs(pt(k)[0]) for k in ('L_UpperArm','L_Hand')]
    def height(z):
        return (ankle*shoe+(z-ankle)*leg+np.minimum(z-ankle,0)*(shoe-leg)
                +np.maximum(z-hip,0)*(torso-leg)+np.maximum(z-neck,0)*(1.-torso))
    pivot=pt('C_Head')
    chin=1.316
    anchor=pivot.copy()
    anchor[2]=height(head)+(head-chin)*(face-1)
    def warp(p,kind='body'):
        x,y,z=p.T
        skull=anchor+(p-pivot)*face
        if kind=='head':
            return skull
        u=abs(x)
        # Preserve hand detail and the sleeve profile away from the upper arm.
        ax=width*u+np.maximum(u-armpit,0)*(reach-width)+np.maximum(u-wrist,0)*(shoe-reach)
        blend=np.clip((z-hip)/.16,0,1)
        sleeve=np.clip((u-.11)/.16,0,1)*blend
        zx=height(z)*(1-sleeve)+(height(shoulder)+(z-shoulder)*shoe)*sleeve
        body=np.column_stack((np.sign(x)*(width*u*(1-blend)+ax*blend),y*width,zx))
        # Neck and scalp transition only near the midline, never across the shoulders.
        mix=np.clip((z-neck)/(chin-neck),0,1)*np.clip((.17-u)/.064,0,1)
        return body*(1-mix[:,None])+skull*mix[:,None]

    for ob in objects:
        assert ob.matrix_world==arm.matrix_world
        data=ob.data
        kind='body' if ob.name.startswith('Body') else 'head'
        def remap(seq):
            v=np.empty(3*len(seq),np.float32)
            seq.foreach_get('co',v)
            out=warp(v.reshape((-1,3)),kind)
            assert np.isfinite(out).all()
            seq.foreach_set('co',np.ascontiguousarray(out,dtype=np.float32).ravel())
        if data.shape_keys:
            for k in data.shape_keys.key_blocks:
                remap(k.data)
        remap(data.vertices)
        data.update()
    skull_names={b.name for b in bones['J_Bip_C_Head'].children_recursive}|{'J_Bip_C_Head'}
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    rest={e.name:(e.head.copy(),e.tail-e.head,e.roll) for e in arm.data.edit_bones}
    for e in arm.data.edit_bones:
        e.use_connect=False
    for e in arm.data.edit_bones:
        h,d,r=rest[e.name]
        e.head=Vector(warp(np.array([h]),'head' if e.name in skull_names else 'body')[0])
        e.tail=e.head+d
        e.roll=r
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()


def stage(preview,cover):
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use=d.type=='OPTIX'
        if d.use: print('Render device',d.name)
    assert any(d.use for d in prefs.devices)
    sc.cycles.device='GPU'
    sc.cycles.samples=4 if preview else (48 if cover else 12)
    sc.cycles.use_denoising=True
    sc.cycles.max_bounces=3
    sc.cycles.transparent_max_bounces=18
    sc.render.use_persistent_data=True
    sc.render.resolution_x=1920
    sc.render.resolution_y=1080
    sc.render.resolution_percentage=45 if preview else 100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.world=bpy.data.worlds.new('Room')
    sc.world.color=(.085,.125,.19)
    def surface(name,color,rough=.42):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value=(*color,1.)
        bs.inputs['Roughness'].default_value=rough
        return m
    add_plane('Stage',[(-12,-15,0),(12,-15,0),(12,12,0),(-12,12,0)],surface('Slate',(.017,.034,.065),.32))
    add_plane('Backdrop',[(-12,-4,-1),(12,-4,-1),(12,-4,9),(-12,-4,9)],surface('Backdrop',(.008,.016,.046)))
    target=(0,0,.90)
    add_light('Key',(-1.5,3,3.5),225,3,(1,.91,.84),target)
    add_light('Fill',(2.6,2,1.7),85,3,(.8,.9,1),target)
    add_light('Edge',(2,-1.65,2.5),210,1.5,(.08,.65,1),target)
    add_light('Edge B',(-2,-1.7,2.45),195,1.3,(1,.32,.55),target)
    add_light('Backdrop wash',(.2,-2.75,1.6),65,2,(.11,.44,1),(0,-4,1.1))
    cam=bpy.data.cameras.new('Portrait')
    cam.type='ORTHO'
    cam.ortho_scale=3.67
    sc.camera=bpy.data.objects.new('Portrait',cam)
    sc.collection.objects.link(sc.camera)
    sc.camera.location=(0,7.,1.49)
    sc.camera.rotation_euler=(Vector((0.,0.,.845))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    return sc


def run(opt):
    opt.out.mkdir(exist_ok=True,parents=True)
    clear_scene()
    clip=MixamoClip(str(ROOT/'assets/motions/mixamo_glb'/(opt.clip+'.glb')),30)
    frames=range(opt.first,min(opt.last+1,clip.n_frames))
    actors=[]
    meta=[]
    with tempfile.TemporaryDirectory() as td:
        group=[('Original',.285),('Original',-.285)] if opt.shoes else zip(DESIGNS,[0.] if opt.solo else [1.06,0.,-1.06])
        for design,x in group:
            arm,meshes=import_vroid(str(ROOT/'assets/rigs/anime/AvatarSample_A.vrm'),td)
            tailor(arm,meshes,design)
            body=next(ob for ob in meshes if ob.name.startswith('Body'))
            span=[v.co.z for ob in meshes for v in ob.data.vertices]
            arm.name=design
            arm.location.x=x
            rig=AnimeRig(arm,body,clip,leg_length(arm)/clip.leg_len)
            assert len(rig.pb)==22
            shoe_indices=sorted({v for f in body.data.polygons
                                 if 'Shoes' in body.data.materials[f.material_index].name
                                 for v in f.vertices})
            assert len(shoe_indices)==542
            if not opt.shoes or x<0:
                rig.foot_idx=rig._idx_arr=shoe_indices
            z=[]
            for i in frames:
                rig.apply(i)
                bpy.context.view_layer.update()
                z.append(rig.foot_min_z())
            offset,mask=contact_offsets(z)
            actors.append((rig,offset))
            meta.append(dict(design=design,rest_height_m=max(span)-min(body.data.vertices[v].co.z for v in shoe_indices),leg_m=leg_length(arm),
                             motion=opt.clip,first=frames.start,last=frames.stop-1,contact=int(mask.sum())))
            print('VARIANT',meta[-1],flush=True)
    principled_materials()
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        for n in mat.node_tree.nodes:
            if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked:
                mat.node_tree.links.new(n.inputs['Base Color'].links[0].from_socket,n.inputs['Emission Color'])
                n.inputs['Emission Strength'].default_value=.46 if 'FACE' in mat.name else .085
    sc=stage(opt.preview,opt.cover)
    if opt.shoes:
        sc.camera.data.ortho_scale=1.12
        sc.camera.location=(0,7.,.55)
        sc.camera.rotation_euler=(Vector((0.,0.,.202))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
        sc.cycles.samples=40
    if opt.cover:
        sc.render.resolution_x=1728
        sc.render.resolution_y=1440
        sc.camera.data.ortho_scale=2.36
        for (rig,_),x in zip(actors,[.745,.0,-.745]):
            rig.arm.location.x=x
    if opt.solo:
        sc.render.resolution_x=960
        sc.camera.data.ortho_scale=1.835
    for j,i in enumerate(frames):
        if opt.pick and i not in opt.pick:
            continue
        for rig,offset in actors:
            rig.apply(i)
            rig.arm.location.z=offset[j]
            assert all(tuple(p.scale)==(1.,1.,1.) for p in rig.arm.pose.bones)
        bpy.context.view_layer.update()
        assert all(abs(rig.foot_min_z())<1.e-4 or rig.foot_min_z()>0 for rig,_ in actors)
        sc.render.filepath=str(opt.out/f'{i:04d}.png')
        bpy.ops.render.render(write_still=True)
    (opt.out/'variants.json').write_text(json.dumps(meta,indent=2),encoding='utf8')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--clip',default='Salsa_Dancing')
    p.add_argument('--first',default=30,type=int)
    p.add_argument('--last',default=149,type=int)
    p.add_argument('--pick',nargs='+',type=int)
    p.add_argument('--shoes',action='store_true')
    p.add_argument('--solo',action='store_true')
    p.add_argument('--preview',action='store_true')
    p.add_argument('--cover',action='store_true')
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
