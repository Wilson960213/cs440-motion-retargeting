"""Render selected measured poses in Cycles. Invoke with Blender -b -P ... -- OUTPUT [preview]."""
from pathlib import Path
import sys
from mathutils import Vector
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.defense.release import e5,trial
from scripts.defense.flight_probe import Capture
args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
out.mkdir(exist_ok=True,parents=True)
preview='preview' in args
orange=(.99,.17,.035)
blue=(.035,.44,.92)
mint=(.025,.78,.49)
ice=(.43,.60,.81)


def study():
    store={}
    def extract(key,cap,i):
        xyz=cap.xyz[i].copy()
        center=xyz.mean(axis=0)
        xyz[:,:2]-=center[:2]
        store[key]=(xyz,cap.faces)
    for prop in ('standard','chibi','longleg'):
        raw,_=trial('Xbot',prop,'L0_naive',record=True)
        locked,_=trial('Xbot',prop,'L4_full',record=True)
        extract(prop,locked,7)
        if prop=='chibi':
            extract('floating',raw,7)
            roll,_=trial('Xbot',prop,'L4_full',e5.corrections(raw),record=True)
            extract('rolling',roll,7)
    e5.clear_scene()
    ref=Capture()
    cfg=dict(stance=e5.PARAMS['real']['stance'])
    e5.run_cell('Xbot.glb','run','standard',e5.PROPS,'L0_naive',cfg,observer=ref)
    for method,key in [('L0_naive','raw_run'),('L4_full','fit_run')]:
        e5.clear_scene()
        cap=e5.Capture(True)
        e5.run_cell('Xbot.glb','run','chibi',e5.PROPS,method,dict(stance=e5.PARAMS['real']['stance']),observer=cap)
        extract(key,cap,15)  # Frame 16 is a support frame of the reference run.
    for key in ('floor','lift'):
        e5.clear_scene()
        cap=e5.Capture(True)
        if key=='lift':
            cfg['source_clearance']=dict(source_z=[r['foot_min_z'] for r in ref.frames],
                                         stance=[r['stance'] for r in ref.frames])
        e5.run_cell('Xbot.glb','run','chibi',e5.PROPS,'L4_full',cfg,observer=cap)
        extract(key,cap,4)
        e5.clear_scene()
        cap=e5.Capture(True)
        e5.run_cell('Xbot.glb','run','standard',e5.PROPS,'L4_full',cfg,observer=cap)
        extract('normal_'+key,cap,4)
    assert abs(store['normal_lift'][0][:,2].min()-store['normal_floor'][0][:,2].min()-.094354)<.001
    assert abs(store['lift'][0][:,2].min()-store['floor'][0][:,2].min()-.094354)<.001
    return store


def material(name,rgb,metal=.32,rough=.33):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    return m


def pose(name,data,loc,mat):
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(data[0].tolist(),[],data[1].tolist())
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location=loc
    mesh.materials.append(mat)
    mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))


def shot(name,models,width,height,span,alt,theta=.5,tilt=.15):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=='OPTIX'
        if dev.use:print('OptiX',dev.name,flush=True)
    assert any(d.use for d in prefs.devices)
    scene.cycles.device='GPU'
    scene.cycles.samples=5 if preview else (14 if 'motion' in args else 48)
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=width,height
    scene.render.resolution_percentage=32 if preview else 100
    scene.world=bpy.data.worlds.new('Ink')
    scene.world.color=(.034,.054,.09)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    center=Vector((0,0,alt))
    side=Vector((theta,-(1-theta**2)**.5,0))
    front=Vector((side.y,-side.x,0))
    def setup(ob,point):
        ob.location=point
        scene.collection.objects.link(ob)
        ob.rotation_euler=(center-point).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.objects.new('Camera',bpy.data.cameras.new('Study'))
    setup(cam,center+front*7+Vector((0,0,7*tilt)))
    cam.data.type='ORTHO'
    cam.data.ortho_scale=span
    scene.camera=cam
    for i,(x,y,z,power,col) in enumerate([(-3,3,4,580,(1,.94,.9)),(2,-3,3.5,940,(.38,.75,1)),(4,2,1.3,210,(.86,.96,1))]):
        lamp=bpy.data.lights.new('Area','AREA')
        lamp.energy=power
        lamp.color=col
        lamp.size=3.5
        setup(bpy.data.objects.new('Area',lamp),center+side*x+front*y+Vector((0,0,z)))
    floor=material('stage',(.009,.019,.036),.28,.38)
    grid=material('grid',(.06,.12,.17),.1,.44)
    def quad(x,y,w,d,z,mat):
        pts=np.array([side*(x+a)+front*(y+b)+Vector((0,0,z)) for a,b in ((-w,-d),(-w,d),(w,d),(w,-d))])
        pose('Floor',(pts,np.array([[0,1,2,3]])),Vector(),mat)
    quad(0,0,100,100,-.0002,floor)
    for i in range(-20,21):
        quad(.25*i,0,.0009,5,.00001,grid)
        quad(0,.25*i,5,.0009,.00002,grid)
    for key,rgb,x,y in models:
        pose(key,poses[key],side*x+front*y,material(key,rgb))
    scene.render.filepath=str(out/(name+'.jpg'))
    scene.render.image_settings.file_format='JPEG'
    scene.render.image_settings.quality=97
    bpy.ops.render.render(write_still=True)


if 'motion' in args:
    from scripts.defense.motion_plates import render
    poses={}
    render(poses,shot,out,preview,orange,blue,mint)
else:
    poses=study()
    shot('cover',[('standard',ice,-.54,-.35),('chibi',mint,.44,.25)],1600,1600,2.42,.90,.68,.17)
    shot('height',[('floating',orange,-.68,0),('chibi',blue,.68,0)],1920,1260,3.22,.89)
# These two plates share the same camera and floor. Keep the full vertical offset.
    shot('short_before',[('raw_run',orange,0,0)],1200,1500,2.04,.864,.38,.11)
    shot('short_after',[('fit_run',blue,0,0)],1200,1500,2.04,.864,.38,.11)
    shot('ratios',[('standard',ice,-1.12,0),('chibi',blue,0,0),('longleg',mint,1.12,0)],2080,1410,3.88,1.06,.62)
    shot('flight',[('floor',blue,-.7,0),('lift',mint,.7,0)],1920,1250,2.94,.79,.20,.072)
    shot('shoe',[('chibi',blue,0,0)],1500,1120,.98,.177,.27,.17)
    shot('roll',[('rolling',mint,0,0)],1500,1120,.98,.177,.27,.17)
    shot('std_floor',[('normal_floor',blue,0,0)],1250,1450,2.12,.86,.71,.088)
    shot('std_lift',[('normal_lift',mint,0,0)],1250,1450,2.12,.86,.71,.088)
