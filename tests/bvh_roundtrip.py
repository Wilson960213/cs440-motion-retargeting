"""Run in a fresh bpy process. Tests transforms against Blender, not the CSVs."""
import sys
from pathlib import Path
import bpy
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.io.bpy_loader import load_bvh,apply_pose_to_armature

m=load_bvh(str(ROOT/'assets/motions/mixamo/walk_test.bvh'))
arm=bpy.context.selected_objects[0]
assert abs(m['fps']-30)<.001
assert len(m['angles'])==30
assert np.allclose(m['root_y'],.9,atol=1e-5)
start=int(arm.animation_data.action.frame_range[0])
matrices=[]
for i in range(30):
    bpy.context.scene.frame_set(start+i)
    matrices.append(np.array([b.matrix.copy() for b in arm.pose.bones]))
arm.animation_data_clear()
for i in range(30):
    apply_pose_to_armature(arm,m,i)
    bpy.context.view_layer.update()
    np.testing.assert_allclose(np.array([b.matrix.copy() for b in arm.pose.bones]),
                               matrices[i],atol=2e-5)
print('PASS BVH 30 frames: fps, hip height, local basis, rotation and pose write-back')
