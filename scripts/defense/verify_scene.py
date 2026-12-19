"""Read the saved scene back, checking every triangle vertex at integer frames."""
import bpy
import numpy as np
from pathlib import Path
import sys

cache = Path(sys.argv[1])
bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[2]).resolve()), load_ui=False, use_scripts=False)
scene = bpy.context.scene
extra = Path(sys.argv[2]).stem=="release"
assert scene.render.fps == 24 and (scene.frame_start, scene.frame_end) == (1,25 if extra else 24)
objects = sorted([o for o in scene.objects if o.type=='MESH' and o.data.shape_keys], key=lambda o:o.name)
names=['release0','releasefit'] if extra else ['raw','ankle','roll']
assert len(objects)==len(names)
for ob,method in zip(objects,names,strict=True):
    xyz=np.load(cache/(method+'.npz'))['xyz']
    buf=np.empty_like(xyz[0])
    errors=[]
    for i,frame in enumerate(xyz):
        scene.frame_set(i+1)
        ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        ev.data.vertices.foreach_get('co',buf.ravel())
        errors.append(np.max(np.abs(buf-frame)))
    print(ob.name,'max local coordinate error (m)',max(errors))
    assert max(errors)<1e-5
