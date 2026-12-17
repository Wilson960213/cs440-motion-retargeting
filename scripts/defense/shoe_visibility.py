"""Static views and motion audit for the CS440 defense. Run from the repository root.

Blender -b --factory-startup --python-exit-code 1 -P scripts/defense/shoe_visibility.py -- OUT render
Blender -b --factory-startup --python-exit-code 1 -P scripts/defense/shoe_visibility.py -- OUT B cover
The BVH test counts intersecting left/right triangle pairs on selected surfaces,
not penetration depth, full body collision, or independently annotated contacts.
"""
import sys, tempfile, csv, math
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

ROOT = Path.cwd()
sys.path.insert(0,str(ROOT))
from src.io.anime_rig import import_vroid, AnimeRig, contact_offsets, leg_length
from src.io.mixamo_glb import MixamoClip
from src.io.real_asset import clear_scene
from scripts.defense.study import vertices
from scripts.portfolio.avatar_variants import stage, principled_materials, add_light

args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
out.mkdir(parents=True,exist_ok=True)
who=next((a for a in args if a in ('B','C')),'A')
clear_scene()
with tempfile.TemporaryDirectory() as tmp:
    arm,meshes=import_vroid(str(ROOT/f'assets/rigs/anime/AvatarSample_{who}.vrm'),tmp)
body=next(m for m in meshes if m.name.startswith('Body'))
clip=MixamoClip(str(ROOT/'assets/motions/mixamo_glb/Salsa_Dancing.glb'),30)
rig=AnimeRig(arm,body,clip,leg_length(arm)/clip.leg_len)
mesh=body.data
mesh.calc_loop_triangles()
rest=np.array([v.co[:] for v in mesh.vertices])
# VRoid A and B: partition by strongest L/R bone influence. Exclude the transparent shorts template.
sets={'shoe':[[],[]],'shin':[[],[]]}
for tri in mesh.loop_triangles:
    ids=tuple(tri.vertices)
    mat=mesh.materials[tri.material_index].name
    part='shoe' if 'Shoes' in mat else ('shin' if 'SKIN' in mat and rest[list(ids),2].max()<.46 else None)
    if part:
        names=[body.vertex_groups[max(mesh.vertices[i].groups,key=lambda g:g.weight).group].name for i in ids]
        sides={n.split('_')[2] for n in names}
        assert sides in ({'L'}, {'R'}), names
        sets[part][int('R' in sides)].append(ids)
shoes=[sorted(set(np.ravel(q))) for q in sets['shoe']]
all_shoes=shoes[0]+shoes[1]
assert all(shoes) and all(sets['shin'])
if who!='C':
    assert len(all_shoes)==(542 if who=='A' else 552)
frames=list(range(30,151))
stats=[]
old,actual=[],[]
for i in frames:
    rig.apply(i)
    bpy.context.view_layer.update()
    v=vertices(body,bpy.context.evaluated_depsgraph_get())
    old.append(v[rig.foot_idx,2].min())
    actual.append(v[all_shoes,2].min())
    limbs=[BVHTree.FromPolygons(v,sets['shoe'][k]+sets['shin'][k],all_triangles=True) for k in range(2)]
    hits=limbs[0].overlap(limbs[1])
    a,b=[v[idx] for idx in shoes]
    gap=max(a[:,0].min()-b[:,0].max(),b[:,0].min()-a[:,0].max())
    verts=[v[sorted(set(np.ravel(q)))] for q in sets['shin']]
    a1,b1=verts
    left=max(a1[:,0].min()-b1[:,0].max(),b1[:,0].min()-a1[:,0].max())
    stats.append(dict(frame=i,triangle_pairs=len(hits),
                      shoe_pairs=sum(a<len(sets['shoe'][0]) and b<len(sets['shoe'][1]) for a,b in hits),
                      shin_pairs=sum(a>=len(sets['shoe'][0]) and b>=len(sets['shoe'][1]) for a,b in hits),shoe_x_gap_mm=round(gap*1000,2),
                      shin_x_gap_mm=round(left*1000,2),lift_mm=round(abs(a[:,2].min()-b[:,2].min())*1000,2)))
legacy,_=contact_offsets(old)
fit,mask=contact_offsets(actual)
assert len(mask)==121
for r,b,a in zip(stats, np.array(actual)+legacy, np.array(actual)+fit):
    r.update(before_mm=round(1000*b,4),after_mm=round(1000*a,4))
with (out/f'shoe_{who}.csv').open('w',newline='',encoding='utf8') as f:
    w=csv.DictWriter(f,list(stats[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(stats)
print('Lower-leg intersections',who,sum(row['triangle_pairs']>0 for row in stats), 'of',len(stats))
if who=='A':
    assert abs(np.mean(np.abs(np.array(actual)+legacy))*1000-51.4267)<.0001
    assert stats[40]['shin_pairs']>0
if 'render' in args:
    assert who=='A'
    principled_materials()
    sc=stage(False,False)
    sc.render.resolution_x=1240
    sc.render.resolution_y=1100
    sc.render.resolution_percentage=40 if 'draft' in args else 100
    sc.cycles.samples=6 if 'draft' in args else 64
    sc.camera.data.ortho_scale=.745
    add_light('Foot softbox',(-.55,1.,.62),13,.84,(.88,.95,1.),(0,0,.13))
    add_light('Ground reflection',(-.28,-1.15,.85),10,.8,(.6,.86,1.),(0,0,0))
    for i in [92]:
        j=i-frames[0]
        assert stats[j]['triangle_pairs']==0 and stats[j]['shoe_x_gap_mm']>140
        arm.location.z=0
        rig.apply(i)
        bpy.context.view_layer.update()
        v=vertices(body,bpy.context.evaluated_depsgraph_get())[all_shoes,:]
        center=(v.max(0)+v.min(0))/2.
        x,y=center[:2]
        target=Vector((x,y,.201))
        sc.camera.location=target+Vector((0,7,.24))
        sc.camera.rotation_euler=(target-sc.camera.location).to_track_quat('-Z','Y').to_euler()
        print('Framing',i,center,v.max(0)-v.min(0))
        for key,offset in [('before',legacy),('after',fit)]:
            arm.location.z=offset[j]
            bpy.context.view_layer.update()
            sc.render.filepath=str(out/f'{key}_{i}.png')
            bpy.ops.render.render(write_still=True)
if 'cover' in args:
    assert who=='B'
    principled_materials()
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked:
                    m.node_tree.links.new(n.inputs['Base Color'].links[0].from_socket,n.inputs['Emission Color'])
                    n.inputs['Emission Strength'].default_value=.38 if 'FACE' in m.name else .075
    sc=stage(False,False)
    sc.render.resolution_x=1408
    sc.render.resolution_y=1440
    sc.render.resolution_percentage=25 if 'draft' in args else 100
    sc.cycles.samples=6 if 'draft' in args else 56
    add_light('Portrait softbox',(1.8,1.2,2.1),32,1.5,(1.,.94,.92),(0,0,1.24))
    for i,angle in [(50,-42)]:
        j=frames.index(i)
        assert stats[j]['triangle_pairs']==0
        rig.apply(i)
        arm.location.z=fit[j]
        bpy.context.view_layer.update()
        deps=bpy.context.evaluated_depsgraph_get()
        pts=np.concatenate([vertices(ob,deps) for ob in meshes])
        h=pts[:,2].max()
        t=math.radians(angle)
        dx,dy=math.sin(t),math.cos(t)
        screen=pts[:,0]*dy-pts[:,1]*dx
        center=(screen.min()+screen.max())/2
        target=Vector((center*dy,-center*dx,h*.505))
        cam=sc.camera
        cam.data.ortho_scale=h*1.17
        cam.location=target+Vector((dx*6,dy*6,.36))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=str(out/f'B_{i}_{angle}.png')
        bpy.ops.render.render(write_still=True)
if 'motion' in args:
    # Keep native proportions. Screen each full sample first. Reuse one locked
    # camera throughout each cut, including the whole before/after comparison.
    principled_materials()
    for m in bpy.data.materials:
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].is_linked:
                    m.node_tree.links.new(n.inputs['Base Color'].links[0].from_socket,n.inputs['Emission Color'])
                    n.inputs['Emission Strength'].default_value=.38 if 'FACE' in m.name else .075
    sc=stage(False,False)
    sc.render.use_persistent_data=True
    draft='draft' in args
    sc.render.resolution_percentage=40 if draft else 100
    sc.cycles.samples=5 if draft else 20
    sc.cycles.max_bounces=3
    sc.cycles.use_denoising=True
    add_light('Portrait softbox',(1.8,1.2,2.1),32,1.5,(1.,.94,.92),(0,0,1.24))
    cam=sc.camera
    def take(key,start,end,angle,aim,span,size,offset):
        sc.render.resolution_x,sc.render.resolution_y=size
        cam.data.ortho_scale=span
        a=math.radians(angle)
        target=Vector(aim)
        cam.location=target+Vector((6*math.sin(a),6*math.cos(a),.30))
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        for i in (sorted({start,(start+end)//2,end}) if draft else range(start,end+1)):
            j=frames.index(i)
            if stats[j]['triangle_pairs']:
                print('Omit intersection',who,i)
                continue
            path=out/f'{key}_{i:03}.png'
            if path.exists():
                continue
            rig.apply(i)
            arm.location.z=offset[j]
            bpy.context.view_layer.update()
            sc.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
    if who=='B':
        take('cover',37,55,-42,(0,0,.835),1.97,(960,980),fit)
    take(who,37,53,0,(0,0,.871),2.07,(720,980),fit)
    take(who,74,103,0,(0,0,.871),2.07,(720,980),fit)
    if who=='A':
        add_light('Sole',(-.55,1.,.62),13,.84,(.88,.95,1.),(0,0,.13))
        for key,offset in [('gap',legacy),('floor',fit)]:
            take(key,88,101,0,(-.184,0,.2),1.06,(960,730),offset)
