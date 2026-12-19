"""Offline upper-arm search on actual skinned triangles. One path per arm.

The original E8 capsule guard is untouched. Call plan() before baking, then apply()
once on each fresh source pose. The cap is measured at the wrist in world mm.
"""
import math
import bpy
import numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from src.retarget.real_pipeline import _rotate_bone, TORSO_CHAIN
from src.retarget.flight import select_path

SIDES = ('Left','Right')


def regions(ob, fingers=True, threshold=.5):
    """Same torso as the independent test, plus a separate arm set including fingers."""
    names = {g.index:g.name.split(':')[-1] for g in ob.vertex_groups}
    def member(s, n):
        return n == s+'ForeArm' or (n.startswith(s+'Hand') if fingers else n==s+'Hand')
    w = np.array([[sum(g.weight for g in v.groups if member(s, names[g.group])) for s in SIDES] +
                  [sum(g.weight for g in v.groups if names[g.group] in TORSO_CHAIN)] for v in ob.data.vertices])
    ob.data.calc_loop_triangles()
    tris = np.array([tuple(t.vertices) for t in ob.data.loop_triangles])
    parts = {}
    for j,key in enumerate((*SIDES, 'Torso')):
        mask = (w[tris,j]>threshold).all(axis=1)
        idx, faces = np.unique(tris[mask].ravel(), return_inverse=True)
        if len(idx)<3:
            raise ValueError('Empty skin region '+key)
        parts[key] = idx,faces.reshape(-1,3).tolist()
    return parts


def count(xyz, regions, side):
    def tree(name):
        ids, tri = regions[name]
        return BVHTree.FromPolygons(xyz[ids].tolist(),tri,all_triangles=True,epsilon=0.)
    return len(tree(side).overlap(tree('Torso')))


def rotate(ch, side, deg, variant=0):
    if not deg:
        return
    pivot = ch.head_world(side+'Arm')
    elbow = ch.head_world(side+'ForeArm')-pivot
    wrist = ch.head_world(side+'Hand')-pivot
    toward = pivot-ch.head_world('Spine2')
    line = (elbow,wrist,(wrist-elbow),2*elbow-wrist)[variant]
    axis = line.cross(toward)
    if axis.length < 1e-7:
        raise ValueError('Degenerate upper-arm axis')
    axis = (ch.arm.matrix_world.to_3x3().inverted()@axis).normalized()
    _rotate_bone(ch.bone(side+'Arm'),Quaternion(axis,math.radians(deg)))


def apply(ch, degrees):
    for s,d in zip(SIDES, degrees, strict=True):
        rotate(ch,s,*d)
    bpy.context.view_layer.update()


def plan(ch, mesh, read_xyz, caps=(40.,125.), protected=None, smoothing=.18):
    """Search the union once. Dynamic programming selects smooth feasible paths.

    protected maps one-based frame ids to sides. A protected arm cannot be edited.
    If a clear pose is infeasible, prefer fewer hits and keep the residual visible.
    """
    protected = protected or {}
    if not caps or any(not math.isfinite(x) or x<0 for x in caps):
        raise ValueError('invalid wrist budget')
    if any(not isinstance(i,int) or not 1<=i<=ch.fe-ch.fs+1 or not set(s)<=set(SIDES)
           for i,s in protected.items()):
        raise ValueError('invalid protection map')
    parts = regions(mesh)
    checks = [regions(mesh,False,cut) for cut in (.5,.7)]
    paths = {cap:[] for cap in caps}
    for side in SIDES:
        candidates = []
        for f in range(ch.fs,ch.fe+1):
            ch.set_frame(f)
            wrist = ch.head_world(side+'Hand')
            joint = ch.bone(side+'Arm')
            raw = joint.rotation_quaternion.copy()
            entries = []
            locked = side in protected.get(f-ch.fs+1,())
            for variant in range(4):
                for angle in range(0 if not variant else 2,41,2):
                    if angle:
                        joint.rotation_quaternion = raw
                        bpy.context.view_layer.update()
                        rotate(ch,side,angle,variant)
                        bpy.context.view_layer.update()
                    mm = (ch.head_world(side+'Hand')-wrist).length*1000
                    if mm>max(caps):
                        continue
                    co = read_xyz(mesh)
                    hits = count(co,parts,side)
                    if not angle:
                        original = hits
                        ref = [count(co,m,side) for m in checks]
                    if hits<=original and (not hits or all(count(co,m,side)<=n for m,n in zip(checks,ref))):
                        delta = (raw.inverted() @ joint.rotation_quaternion).normalized()
                        if delta.w < 0:
                            delta.negate()
                        vec = [math.degrees(v) for v in delta.to_exponential_map()]
                        entries.append(dict(angles=vec,edit=(angle,variant),hits=hits, mm=mm,
                                            cost=.001*mm**2+.01*angle**2+.2*hits))
                    if locked or (not original and angle>=6):
                        break
                if locked or not original:
                    break
            candidates.append(entries)
        for cap in caps:
            admissible = []
            for row in candidates:
                legal = [p for p in row if p['mm']<=cap]
                clean = [p for p in legal if not p['hits']]
                admissible.append(clean or legal)
            best = select_path(admissible,smoothing)
            paths[cap].append([x['edit'] for x in best])
    return {cap:list(zip(*v,strict=True)) for cap,v in paths.items()}
