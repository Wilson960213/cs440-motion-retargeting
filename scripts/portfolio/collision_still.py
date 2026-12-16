"""Portfolio still: highlight residual arm/torso mesh intersections after E8.

Replays the guarded E8 arm adjustment for short-leg Soldier walk and renders walk
frame 6 before and after with intersecting arm triangles (weight > 0.5) highlighted.
Uses the same disjoint triangle-set/BVH check as review/evidence/audit_surface.py;
the hit counts are asserted against review/evidence/surface_check.csv (199 -> 95).

Run with the full Blender binary for Cycles OptiX:
  blender.exe -b --factory-startup --python scripts/portfolio/collision_still.py -- \
      --out D:\\CS440\\tmp\\portfolio --samples 32
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.defense import clearance as c
from scripts.defense.release import e5


def parse():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--rig', default='Soldier')
    p.add_argument('--motion', default='walk')
    p.add_argument('--prop', default='chibi')
    p.add_argument('--frame', type=int, default=6)
    p.add_argument('--start', type=int, default=0)
    p.add_argument('--end', type=int, default=0)
    p.add_argument('--samples', type=int, default=32)
    p.add_argument('--width', type=int, default=960)
    p.add_argument('--height', type=int, default=1080)
    p.add_argument('--detail', action='store_true', help='Show the arm and torso contact at close range')
    p.add_argument('--cam', default='0.85,-2.6,0.28')
    args = p.parse_args(argv)
    if not args.start and not args.end:
        args.start = args.end = args.frame
    else:
        args.start = args.start or args.frame
        args.end = args.end or args.start
    return args


def masks_for(ob, cutoff=0.5):
    arm = {s + n for s in e5.SIDES for n in ('ForeArm', 'Hand')}
    torso = set(c.TORSO_CHAIN)
    names = {g.index: g.name.split(':')[-1] for g in ob.vertex_groups}
    w = np.array([[sum(g.weight for g in v.groups if names[g.group] in zone) for zone in (arm, torso)]
                  for v in ob.data.vertices])
    ob.data.calc_loop_triangles()
    tris = np.array([tuple(t.vertices) for t in ob.data.loop_triangles])
    poly = np.array([t.polygon_index for t in ob.data.loop_triangles])
    parts = []
    for j in (0, 1):
        good = (w[tris, j] > cutoff).all(axis=1)
        tri_idx = np.where(good)[0]
        ids, inv = np.unique(tris[good].ravel(), return_inverse=True)
        parts.append(dict(ids=ids, tri=inv.reshape(-1, 3).tolist(), tri_idx=tri_idx))
    return parts, poly


def hits_at(ob, parts, poly):
    xyz = e5.vertices(ob, bpy.context.evaluated_depsgraph_get())
    trees = [BVHTree.FromPolygons(xyz[p['ids']].tolist(), p['tri'], all_triangles=True, epsilon=0.0)
             for p in parts]
    pairs = trees[0].overlap(trees[1])
    arm_hit = {int(i) for i, _ in pairs}
    return dict(
        pairs=len(pairs),
        arm_faces=len(arm_hit),
        arm_polys={int(poly[parts[0]['tri_idx'][i]]) for i in arm_hit},
        torso_polys={int(poly[parts[1]['tri_idx'][j]]) for _, j in pairs},
    )


def highlight_material(name, rgb, emit, strength):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1.0)
    bs.inputs['Roughness'].default_value = 0.35
    bs.inputs['Emission Color'].default_value = (*emit, 1.0)
    bs.inputs['Emission Strength'].default_value = strength
    return mat


def apply_highlight(ob, hit, arm_slot, torso_slot, base_index):
    polys = ob.data.polygons
    # Restore original material indices first (stored by caller in a dict? simpler: track old).
    for idx in range(len(polys)):
        polys[idx].material_index = base_index[idx]
    for idx in hit['arm_polys']:
        polys[idx].material_index = arm_slot
    for idx in hit['torso_polys']:
        polys[idx].material_index = torso_slot


def studio(target, span):
    s = bpy.context.scene
    world = bpy.data.worlds.new('COLLISION_WORLD')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.006, 0.010, 0.022, 1.0)
    bg.inputs['Strength'].default_value = 0.35
    s.world = world

    def mat(name, rgb, rough=0.3, metal=0.0, emit=None, strength=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*rgb, 1.0)
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        if emit:
            bs.inputs['Emission Color'].default_value = (*emit, 1.0)
            bs.inputs['Emission Strength'].default_value = strength
        return m

    floor = mat('CF_FLOOR', (0.007, 0.009, 0.016), rough=0.24, metal=0.5)
    mesh = bpy.data.meshes.new('CF_FLOOR')
    mesh.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
    fo = bpy.data.objects.new('CF_FLOOR', mesh)
    s.collection.objects.link(fo)
    fo.data.materials.append(floor)
    back = mat('CF_BACK', (0.003, 0.005, 0.010), rough=0.7)
    mesh = bpy.data.meshes.new('CF_BACK')
    mesh.from_pydata([(-9, 3, -0.1), (9, 3, -0.1), (9, 3, 6.5), (-9, 3, 6.5)], [], [(0, 1, 2, 3)])
    bo = bpy.data.objects.new('CF_BACK', mesh)
    s.collection.objects.link(bo)
    bo.data.materials.append(back)

    def light(name, loc, energy, size, color, aim):
        data = bpy.data.lights.new(name, 'AREA')
        data.energy = energy
        data.shape = 'DISK'
        data.size = size
        data.color = color
        ob = bpy.data.objects.new(name, data)
        s.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    tx, ty, tz = target
    light('CKEY', (1.6, -2.4, 2.8), 110, 1.8, (1.0, 0.90, 0.82), target)
    light('CFILL', (-2.2, -1.6, 1.5), 24, 2.0, (0.55, 0.72, 1.0), target)
    light('CRIM_C', (-1.6, 1.5, 2.2), 260, 0.7, (0.08, 0.72, 1.0), (tx, ty, tz + 0.2))
    light('CRIM_M', (1.7, 1.3, 1.9), 230, 0.65, (1.0, 0.22, 0.48), (tx, ty, tz + 0.1))


def camera(target, direction, distance, lens=58):
    s = bpy.context.scene
    data = bpy.data.cameras.new('COLL_CAM')
    data.lens = lens
    cam = bpy.data.objects.new('COLL_CAM', data)
    s.collection.objects.link(cam)
    s.camera = cam
    tx, ty, tz = target
    pos = Vector(target) + Vector(direction).normalized() * distance
    cam.location = pos
    cam.rotation_euler = (Vector(target) - pos).to_track_quat('-Z', 'Y').to_euler()
    data.dof.use_dof = True
    data.dof.focus_distance = distance
    data.dof.aperture_fstop = 2.8
    return cam


def main():
    args = parse()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    expected = {}
    with (ROOT / 'review/evidence/surface_check.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            if r['weight_gt'] == '0.5':
                expected[(r['rig'], r['motion'], r['proportion'], int(r['frame']))] = (
                    int(r['arm_faces_hit_before']), int(r['arm_faces_hit_after']))
    c.e5.clear_scene()
    ch = c.Character(args.rig + '.glb', args.motion, e5.PROPS[args.prop]['bone_scale'])
    ch.set_frame(ch.fs)
    ob = max(ch.meshes, key=lambda o: len(o.data.vertices))
    parts, poly = masks_for(ob, 0.5)
    rad = ch.torso_radius()
    sides = [c.vertices(ch, [s]) for s in e5.SIDES]
    base_mat = highlight_material('BODY_BASE', (0.035, 0.042, 0.060), (0.0, 0.0, 0.0), 0.0)
    arm_mat = highlight_material('HIT_ARM', (1.0, 0.06, 0.04), (1.0, 0.10, 0.04), 8.0)
    torso_mat = highlight_material('HIT_TORSO', (1.0, 0.72, 0.10), (1.0, 0.55, 0.08), 3.0)
    ob.data.materials.clear()
    ob.data.materials.append(base_mat)
    ob.data.materials.append(arm_mat)
    ob.data.materials.append(torso_mat)
    arm_slot, torso_slot = 1, 2
    base_index = [0] * len(ob.data.polygons)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    assert any(d.use for d in prefs.devices)
    scene.cycles.device = 'GPU'
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = 0.1

    mid = (args.start + args.end) // 2
    ch.set_frame(ch.fs + mid - 1)
    target_bone = ch.head_world('Spine2')
    target = (target_bone.x, target_bone.y, target_bone.z - 0.02)
    studio(target, 1.0)
    direction = tuple(float(v) for v in args.cam.split(','))
    if args.detail:
        focus = Vector(target) + Vector((-0.145, -0.05, -0.107))
        close = camera(focus, direction, 1.25, 88)
        close.data.dof.use_dof = False
    else:
        camera(target, direction, 2.0)

    sequence = args.start != args.end
    rows = []
    for n in range(1, args.end + 1):
        ch.set_frame(ch.fs + n - 1)
        render_this = args.start <= n <= args.end
        info = dict(rig=args.rig, motion=args.motion, proportion=args.prop, frame=n)
        if render_this:
            before = hits_at(ob, parts, poly)
            apply_highlight(ob, before, arm_slot, torso_slot, base_index)
            name = f'before_{n:02d}.png' if sequence else 'collision_before.png'
            scene.render.filepath = str(out / name)
            bpy.ops.render.render(write_still=True)
            info.update(before_pairs=before['pairs'], before_arm_faces=before['arm_faces'])
        protect = [c.surface_depth(ch, part, rad) < 0.01 for part in sides]
        turns = [c.adjust(ch, s, rad, flag, 40.0) for s, flag in zip(e5.SIDES, protect)]
        if render_this:
            after = hits_at(ob, parts, poly)
            apply_highlight(ob, after, arm_slot, torso_slot, base_index)
            name = f'after_{n:02d}.png' if sequence else 'collision_after.png'
            scene.render.filepath = str(out / name)
            bpy.ops.render.render(write_still=True)
            info.update(turns=turns, after_pairs=after['pairs'], after_arm_faces=after['arm_faces'])
            assert (before['arm_faces'], after['arm_faces']) == expected[(args.rig, args.motion, args.prop, n)], info
            rows.append(info)
            print('COLLISION', info)
    if sequence:
        (out / 'collision_sequence.json').write_text(json.dumps(rows, indent=1), encoding='utf8')
    else:
        (out / 'collision.json').write_text(json.dumps(rows[0], indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
