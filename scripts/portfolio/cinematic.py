"""Portfolio-grade cinematic render of the VRoid showcase on the RTX 5070 (Cycles OptiX).

Reuses results/blender_anime/anime_showcase.blend (existing VRoid + Mixamo assets) and
overrides only presentation: lit Principled materials for the character, dark studio
floor/backdrop, warm key + cool fill + cyan/magenta rim lights, shallow DOF, an
animated tracking camera, and joint projections saved for 2D overlays.

Run with Blender 5.1.2:
  blender.exe -b --factory-startup --python scripts/portfolio/cinematic.py -- \
      --clip Cartwheel --out results/portfolio/cartwheel [--still 1] [--samples 24]
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
BLEND = ROOT / 'results/blender_anime/anime_showcase.blend'
META = json.loads((ROOT / 'results/blender_anime/showcase/meta.json').read_text(encoding='utf8'))


def parse():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--clip', default='Salsa_Dancing')
    p.add_argument('--out', required=True)
    p.add_argument('--still', type=int, default=0)
    p.add_argument('--samples', type=int, default=24)
    p.add_argument('--width', type=int, default=1280)
    p.add_argument('--height', type=int, default=720)
    p.add_argument('--frames', type=int, default=0)
    p.add_argument('--dual', action='store_true')
    p.add_argument('--offset', type=float, default=0.62)
    return p.parse_args(argv)


def clip_info(name):
    first = 1
    for entry in META:
        start, end = first, first + entry['frames'] - 1
        if entry['clip'] == name:
            return entry, start, end
        first = end + 1
    raise SystemExit(f'unknown clip {name}')


def principled_materials():
    """Turn the MToon emission copy into a lit Principled material with its base texture."""
    count = 0
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        emission = next((n for n in nodes if n.type == 'EMISSION'), None)
        output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
        if emission is None or output is None:
            continue
        image = None
        if emission.inputs['Color'].is_linked:
            src = emission.inputs['Color'].links[0].from_node
            if src.type == 'TEX_IMAGE':
                image = src
        if image is None:
            image = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
        if image is None:
            continue
        bsdf = nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.location = (output.location.x - 250, output.location.y + 80)
        bsdf.inputs['Roughness'].default_value = 0.55
        links.new(image.outputs['Color'], bsdf.inputs['Base Color'])
        links.new(image.outputs['Alpha'], bsdf.inputs['Alpha'])
        for link in list(output.inputs['Surface'].links):
            links.remove(link)
        links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        count += 1
    print('PRINCIPLED_MATERIALS', count)


def add_light(name, loc, energy, size, color, target):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = energy
    data.shape = 'DISK'
    data.size = size
    data.color = color
    ob = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    direction = Vector(target) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return ob


def add_plane(name, verts, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def action_fcurves(action):
    if hasattr(action, 'fcurves'):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                out.extend(bag.fcurves)
    return out


def studio(target, span):
    s = bpy.context.scene
    world = bpy.data.worlds.new('PORTFOLIO_WORLD')
    world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.006, 0.010, 0.022, 1.0)
    bg.inputs['Strength'].default_value = 0.35
    s.world = world

    def mat(name, rgb, rough=0.35, metal=0.0, emit=None, emit_strength=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Base Color'].default_value = (*rgb, 1.0)
        bs.inputs['Roughness'].default_value = rough
        bs.inputs['Metallic'].default_value = metal
        if emit:
            bs.inputs['Emission Color'].default_value = (*emit, 1.0)
            bs.inputs['Emission Strength'].default_value = emit_strength
        return m

    floor = mat('PF_FLOOR', (0.007, 0.009, 0.016), rough=0.22, metal=0.5)
    add_plane('PF_FLOOR', [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], floor)
    back = mat('PF_BACK', (0.003, 0.005, 0.010), rough=0.7)
    y = 3.0
    add_plane('PF_BACK', [(-9, y, -0.1), (9, y, -0.1), (9, y, 6.5), (-9, y, 6.5)], back)
    # Thin glowing ring on the floor to frame the stage.
    ring = mat('PF_RING', (0.0, 0.0, 0.0), emit=(0.06, 0.55, 0.95), emit_strength=3.0)
    segs, r0, r1 = 96, 1.05 * span, 1.065 * span
    verts, faces = [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        b = 2 * math.pi * (i + 1) / segs
        base = len(verts)
        verts += [(r0 * math.cos(a), r0 * math.sin(a), 0.012),
                  (r1 * math.cos(a), r1 * math.sin(a), 0.012),
                  (r1 * math.cos(b), r1 * math.sin(b), 0.012),
                  (r0 * math.cos(b), r0 * math.sin(b), 0.012)]
        faces.append((base, base + 1, base + 2, base + 3))
    mesh = bpy.data.meshes.new('PF_RING')
    mesh.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new('PF_RING', mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(ring)

    tx, ty, tz = target
    add_light('PORT_KEY', (1.9, -2.8, 3.1), 120, 2.0, (1.0, 0.90, 0.82), target)
    add_light('PORT_FILL', (-2.6, -2.0, 1.7), 22, 2.2, (0.55, 0.72, 1.0), target)
    add_light('PORT_RIM_CYAN', (-1.9, 1.7, 2.5), 320, 0.8, (0.08, 0.72, 1.0),
              (tx, ty, tz + 0.25))
    add_light('PORT_RIM_MAGENTA', (1.9, 1.5, 2.1), 280, 0.7, (1.0, 0.22, 0.48),
              (tx, ty, tz + 0.15))
    add_light('PORT_TOP', (0.0, 0.3, 3.3), 35, 1.4, (0.75, 0.85, 1.0), (tx, ty, tz + 0.35))


def camera(target, span, start, end):
    s = bpy.context.scene
    cam_data = bpy.data.cameras.new('PORTFOLIO_CAM')
    cam_data.lens = 42
    cam_data.sensor_width = 36
    cam = bpy.data.objects.new('PORTFOLIO_CAM', cam_data)
    s.collection.objects.link(cam)
    s.camera = cam
    tx, ty, tz = target
    focus = bpy.data.objects.new('PORT_FOCUS', None)
    s.collection.objects.link(focus)
    focus.location = (tx, ty, tz + 0.22)
    track = cam.constraints.new('TRACK_TO')
    track.target = focus
    track.track_axis = 'TRACK_NEGATIVE_Z'
    track.up_axis = 'UP_Y'
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus
    cam_data.dof.aperture_fstop = 2.2
    cam_data.dof.aperture_blades = 7
    # Three ease-in/out control points around the front arc.
    n = end - start
    keys = [
        (start, Vector((tx - 1.45 * span, ty - 5.2 * span, 1.02))),
        (start + n // 2, Vector((tx + 0.15 * span, ty - 4.6 * span, 1.28))),
        (end, Vector((tx + 1.35 * span, ty - 5.0 * span, 0.98))),
    ]
    for frame, loc in keys:
        cam.location = loc
        cam.keyframe_insert('location', frame=frame)
    for fc in action_fcurves(cam.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'
    return cam, focus


CHIBI_VROID = {
    'J_Bip_C_Hips': 1.0, 'J_Bip_C_Spine': 0.55, 'J_Bip_C_Chest': 0.55, 'J_Bip_C_UpperChest': 0.55,
    'J_Bip_C_Neck': 0.6, 'J_Bip_C_Head': 1.9,
    'J_Bip_L_UpperLeg': 0.5, 'J_Bip_L_LowerLeg': 0.5, 'J_Bip_L_Foot': 0.7,
    'J_Bip_R_UpperLeg': 0.5, 'J_Bip_R_LowerLeg': 0.5, 'J_Bip_R_Foot': 0.7,
    'J_Bip_L_Shoulder': 0.8, 'J_Bip_L_UpperArm': 0.6, 'J_Bip_L_LowerArm': 0.6,
    'J_Bip_R_Shoulder': 0.8, 'J_Bip_R_UpperArm': 0.6, 'J_Bip_R_LowerArm': 0.6,
}


def make_dual(arm_name, offset, frames):
    """Duplicate the active avatar as a chibi-proportioned twin, side by side."""
    from src.io.real_asset import apply_bone_scale
    s = bpy.context.scene
    arm = bpy.data.objects[arm_name]
    new_arm = arm.copy()
    new_arm.data = arm.data.copy()
    s.collection.objects.link(new_arm)
    body = None
    for child in list(arm.children):
        if child.type != 'MESH':
            continue
        dup = child.copy()
        dup.data = child.data.copy()
        s.collection.objects.link(dup)
        dup.parent = new_arm
        dup.matrix_parent_inverse = child.matrix_parent_inverse.copy()
        for mod in dup.modifiers:
            if mod.type == 'ARMATURE':
                mod.object = new_arm
        if child.animation_data and child.animation_data.action:
            dup.animation_data.action = child.animation_data.action
        if child.name.startswith('Body'):
            body = dup
    left = bpy.data.objects.new('DUAL_STD', None)
    right = bpy.data.objects.new('DUAL_CHIBI', None)
    s.collection.objects.link(left)
    s.collection.objects.link(right)
    left.location = (-offset, 0, 0)
    right.location = (offset, 0, 0)
    arm.parent = left
    new_arm.parent = right
    apply_bone_scale(new_arm, CHIBI_VROID)
    # Per-frame grounding from the chibi body skin, so the shortened legs stand on z=0.
    assert body is not None
    for f in frames:
        s.frame_set(f)
        base_z = right.location.z
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        me = ev.to_mesh()
        try:
            zs = [(ev.matrix_world @ v.co).z for v in me.vertices]
            right.location.z = base_z - min(zs)
            right.keyframe_insert('location', index=2, frame=f)
        finally:
            ev.to_mesh_clear()
    if right.animation_data and right.animation_data.action:
        for fc in action_fcurves(right.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'
    return new_arm


def bones(arm_name):
    arm = bpy.data.objects[arm_name]
    want = {'Hips': ('Hips',), 'LFoot': ('L_Foot',), 'RFoot': ('R_Foot',),
            'LHand': ('L_Hand',), 'RHand': ('R_Hand',), 'Head': ('Head',),
            'LToe': ('L_ToeBase',), 'RToe': ('R_ToeBase',)}
    out = {}
    for key, parts in want.items():
        for bone in arm.pose.bones:
            if any(p in bone.name for p in parts):
                out[key] = bone.name
                break
    return arm, out


def track(scene, arm, names, start, end, cam, frames_out):
    rows = []
    for f in range(start, end + 1):
        scene.frame_set(f)
        row = {'frame': f}
        for key, name in names.items():
            if name in arm.pose.bones:
                p = arm.matrix_world @ arm.pose.bones[name].head
                co = world_to_camera_view(scene, cam, p)
                row[key] = [round(co.x, 5), round(1.0 - co.y, 5), round(p.z, 4)]
        rows.append(row)
    (Path(frames_out)).write_text(json.dumps(rows), encoding='utf8')


def setup(args):
    clip, start, end = clip_info(args.clip)
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    s = bpy.context.scene
    s.frame_start, s.frame_end = start, end
    if args.frames:
        end = min(end, start + args.frames - 1)
        s.frame_end = end
    s.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == 'OPTIX'
    assert any(d.use for d in prefs.devices), 'No OptiX device'
    s.cycles.device = 'GPU'
    s.cycles.samples = args.samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 5
    s.cycles.use_adaptive_sampling = True
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = args.width, args.height
    s.render.resolution_percentage = 100
    s.render.fps = 30
    s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.view_settings.exposure = 0.1
    principled_materials()
    if args.dual:
        make_dual(clip['vrm'] + '_arm', args.offset, range(start, end + 1))

    mid = (start + end) // 2
    s.frame_set(mid)
    for ob in bpy.data.objects:
        if ob.name in ('BACKDROP', 'FLOOR', 'BLOB') or ob.name.startswith('Icosphere'):
            if ob.animation_data is None or ob.animation_data.action is None:
                ob.hide_render = True
    lo = Vector((10, 10, 10))
    hi = Vector((-10, -10, -10))
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and not ob.hide_render and ob.name not in ('BACKDROP', 'FLOOR', 'BLOB') and not ob.name.startswith('Icosphere'):
            for c in ob.bound_box:
                p = ob.matrix_world @ Vector(c)
                lo = Vector((min(lo[i], p[i]) for i in range(3)))
                hi = Vector((max(hi[i], p[i]) for i in range(3)))
    cx, cy, cz = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2
    span = max(1.0, (hi.z - lo.z) / 1.5, (hi.x - lo.x) / 1.7)
    print('BOUNDS', [round(v, 3) for v in lo], [round(v, 3) for v in hi], 'span', round(span, 3))
    target = (cx, cy, max(0.90, lo.z + 0.55 * max(1.5, hi.z - lo.z)))
    studio(target, span)
    cam, focus = camera(target, span, start, end)
    arm, names = bones(clip['vrm'] + '_arm')
    print('ARMATURE', arm.name, names)
    return s, clip, start, end, cam, arm, names


def main():
    args = parse()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    s, clip, start, end, cam, arm, names = setup(args)
    if args.still:
        frame = start + args.still - 1
        s.frame_set(frame)
        s.render.filepath = str(out.parent / f'{out.name}_still_{frame:03d}.png')
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('STILL_TIME', round(time.time() - t, 2), 's', s.render.filepath)
        return
    track(s, arm, names, start, end, cam, out.with_suffix('.json'))
    frames = out / 'frames'
    frames.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(frames / 'f_')
    t = time.time()
    bpy.ops.render.render(animation=True)
    print('RENDER_DONE', end - start + 1, 'frames in', round(time.time() - t, 1), 's')


if __name__ == '__main__':
    main()
