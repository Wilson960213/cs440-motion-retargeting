"""Per-character diagnostic: does chibi pose scale survive on BOTH imports?"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy

REAL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "rigs", "real")
CHIBI = {
    "LeftUpLeg": 0.52, "RightUpLeg": 0.52, "LeftLeg": 0.52, "RightLeg": 0.52,
    "LeftArm": 0.72, "RightArm": 0.72, "LeftForeArm": 0.72, "RightForeArm": 0.72,
    "Head": 1.55, "Neck": 1.30,
}


def short(n):
    return n.split(":")[-1]


def mute(act):
    n = 0
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                for fc in cb.fcurves:
                    if fc.data_path.endswith(".scale"):
                        fc.mute = True
                        n += 1
    return n


bpy.ops.wm.read_factory_settings(use_empty=True)
chars = []
for x in (-0.78, 0.78):
    before_o = set(bpy.data.objects)
    before_a = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, "Xbot.glb"))
    new = [o for o in bpy.data.objects if o not in before_o]
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH"]
    act = [a for a in bpy.data.actions if a not in before_a and "walk" in a.name.lower()][0]
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act
    m = mute(act)
    for pb in arm.pose.bones:
        if short(pb.name) in CHIBI:
            s = CHIBI[short(pb.name)]
            pb.scale = (s, s, s) if short(pb.name) in ("Head", "Neck") else (1.0, s, 1.0)
    arm.location.x += x
    chars.append((arm, act, meshes, m))
    print(f"IMPORT x={x} act={act.name} muted={m} arm={arm.name} meshes={[o.name for o in meshes]}")

scene = bpy.context.scene
scene.frame_set(9)
bpy.context.view_layer.update()

for arm, act, meshes, m in chars:
    pb_leg = [b for b in arm.pose.bones if short(b.name) == "LeftUpLeg"][0]
    pb_head = [b for b in arm.pose.bones if short(b.name) == "Head"][0]
    print(f"CHAR {arm.name} act={act.name} leg_scale={[round(v,3) for v in pb_leg.scale]} "
          f"head_scale={[round(v,3) for v in pb_head.scale]} "
          f"head_wz={(arm.matrix_world @ pb_head.head).z:.3f}")

    # per-character foot min z from its own meshes
    dg = bpy.context.evaluated_depsgraph_get()
    ids = {f"mixamorig:{p}" for p in ("LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase")}
    best = 1e9
    for ob in meshes:
        idx = {g.index for g in ob.vertex_groups if g.name in ids}
        if not idx:
            continue
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        for v in me.vertices:
            if any(ge.group in idx and ge.weight > 0.4 for ge in v.groups):
                z = (mw @ v.co).z
                if z < best:
                    best = z
        ev.to_mesh_clear()
    print(f"   own foot_min_z={best:.4f}")
