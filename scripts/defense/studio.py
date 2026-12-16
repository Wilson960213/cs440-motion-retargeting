"""Run with Blender 5.1.2 -b --factory-startup -P ... -- CACHE OUTPUT [preview|full]."""
import sys, time
from pathlib import Path
import bpy
from mathutils import Vector
import numpy as np

args=sys.argv[sys.argv.index('--')+1:]
cache,output,mode=args[:3]
extension=args[3:]==['release']
assert extension or len(args)==3
out=Path(output)
out.mkdir(parents=True,exist_ok=True)
assert mode in ('preview','full')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for device in prefs.devices:
    device.use=device.type=='OPTIX'
    if device.use: print('GPU', device.name,device.type,flush=True)
assert any(d.use for d in prefs.devices),'No OptiX device. Use the pre-rendered clip.'
scene.cycles.device='GPU'
scene.cycles.samples=8 if mode=='preview' else 40
scene.cycles.use_denoising=True
scene.cycles.max_bounces=4
scene.cycles.use_adaptive_sampling=False
scene.render.use_persistent_data=True
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=50 if mode=='preview' else 150
scene.render.image_settings.file_format='PNG'
scene.render.fps=24
scene.frame_start,scene.frame_end=1,25 if extension else 24
if extension and mode=="full":
    scene.cycles.samples=48
    scene.render.resolution_x,scene.render.resolution_y=2560,1440
    scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Midnight')
scene.world.color=(.12,.16,.23)
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
vec=Vector
side=vec((.30,-.953939,0) if extension else (.54,-.841665,0)).normalized()
front=vec((side.y,-side.x,0))
center=vec((0,.335,.715) if extension else (0,-.11,.89))

def material(name,rgb,metal=.15,rough=.31):
    mat=bpy.data.materials.new(name)
    if not mat.use_nodes: mat.use_nodes=True
    mat.diffuse_color=(*rgb,1)
    bs=mat.node_tree.nodes.get('Principled BSDF')
    for key,value in [('Base Color',(*rgb,1)),('Roughness',rough),('Metallic',metal)]:
        bs.inputs[key].default_value=value
    return mat

def attach(name,data,location):
    ob=bpy.data.objects.new(name,data)
    scene.collection.objects.link(ob)
    ob.location=location
    return ob

def panel(name,offset,width,depth,mat,z=0.):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(side*x+front*y) for x,y in [(-width,-depth),(-width,depth),(width,depth),(width,-depth)]],[],[(0,1,2,3)])
    ob=attach(name,mesh,offset+vec((0,0,z)))
    ob.data.materials.append(mat)
    return ob

def aim(ob,point):
    ob.rotation_euler=(point-ob.location).to_track_quat('-Z','Y').to_euler()

cam=attach('Comparison',bpy.data.cameras.new('Ortho'),center+front*8+vec((0,0,2.0)))
cam.data.type='ORTHO'
cam.data.ortho_scale=4.12 if extension else 5.45
aim(cam,center)
scene.camera=cam
for name,x,y,z,power,color,size in [
    ('Key',-3,3,5,470,(1,.94,.88),4),
    ('Edge',1,-3,3.6,610,(.63,.78,1),3.2),
    ('Fill',4,2,2,235,(.83,.92,1),3)]:
    lamp=attach(name,bpy.data.lights.new(name,'AREA'),center+side*x+front*y+vec((0,0,z)))
    lamp.data.energy=power
    lamp.data.color=color
    lamp.data.shape='DISK'
    lamp.data.size=size
    aim(lamp,center)

floor=material('Ink',(.018,.034,.061),.26,.49)
grid=material('Grid',(.047,.075,.12),.1,.56)
panel('Ground',vec(),20,20,floor)
for i in range(-16,17):
    panel('Grid u',side*(i*.25),.0017,8,grid,.0002)
    panel('Grid v',front*(i*.25),5,.0017,grid,.0003)
subjects=[('raw',(.93,.24,.109)),('ankle',(.055,.51,.76)),('roll',(.055,.72,.47))]
if extension:
    subjects=[('release0',(.12,.46,.84)),('releasefit',(.02,.68,.47))]
models=[]
for index,(name,rgb) in enumerate(subjects):
    data=np.load(Path(cache)/(name+'.npz'))
    xyz=data['xyz']
    faces=data['faces']
    assert len(xyz)==scene.frame_end
    x=((index+.5)/len(subjects)-.5)*cam.data.ortho_scale
    shift=side*x
    if index==0 and not extension:
        shift+=side*.19
    mat=material(name.upper(),rgb,.38,.29)
    panel('Lane '+name,side*x+front*.66,.66,.009,mat,.0007)
    for tick in range(-6,7):
        panel('Tick',side*(x+.1*tick)+front*.702,.003,.024 if tick%5==0 else .011,mat,.0008)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(xyz[0].tolist(),[],faces.tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    title=name if extension else ('01 Uncorrected','02 Fixed ankle','03 Rolling contact')[index]
    ob=attach(title,mesh,shift)
    if extension:
        models.append((ob,xyz,data['joints']))
    ob.data.materials.append(mat)
    ob.shape_key_add(name='Basis')
    # Exactly the evaluated meshes, one key per source frame. Integer frames only.
    for i in range(1,len(xyz)):
        key=ob.shape_key_add(name=f'Frame {i+1:02d}',from_mix=False)
        key.data.foreach_set('co',xyz[i].ravel())
        for f,val in [(i,0.),(i+1,1.),(i+2,0.)]:
            key.value=val
            key.keyframe_insert('value',frame=f)
    scene.frame_set(8)
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    buf=np.empty_like(xyz[7])
    ev.data.vertices.foreach_get('co',buf.ravel())
    assert np.max(np.abs(buf-xyz[7]))<1e-5
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.color_type='MATERIAL'
if extension:
    import json
    from bpy_extras.object_utils import world_to_camera_view
    def uv(v):
        p=world_to_camera_view(scene,cam,Vector(v))
        return [round(p.x,7),round(1.-p.y,7)]
    tracks=[]
    for f in range(1,scene.frame_end+1):
        scene.frame_set(f)
        row=[]
        for ob,xyz,joints in models:
            ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
            buf=np.empty_like(xyz[f-1])
            ev.data.vertices.foreach_get('co',buf.ravel())
            assert np.max(np.abs(buf-xyz[f-1]))<1e-5
            row.append([[uv(Vector(point)+ob.location) for point in leg] for leg in joints[f-1]])
        tracks.append(row)
    (out/'tracks.json').write_text(json.dumps(tracks),encoding='utf8')
scene.render.filepath='//frames/'
scene.frame_set(8)
if mode=='full':
    bpy.ops.wm.save_as_mainfile(filepath=str(out/('release.blend' if extension else 'contact.blend')),compress=True)
for frame in (([6,19] if extension else [8]) if mode=='preview' else range(1,scene.frame_end+1)):
    scene.frame_set(frame)
    scene.render.filepath=str(out/f'{mode}_{frame:02d}.png')
    t=time.time()
    bpy.ops.render.render(write_still=True)
    print('Frame timing',frame,round(time.time()-t,3),flush=True)
