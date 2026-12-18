"""Rebuild nailong.glb / nailong_showreel.glb so the re-imported armature has an
identity rotation (like Xbot.glb / Soldier.glb).  The earlier export left a -90 deg X
rotation on the armature object, which broke the pipeline's armature-space foot-lock
assumption ("armature space and world space share orientation")."""
import bpy, os, sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODELS = os.path.join(os.path.dirname(_HERE), "assets", "models", "nailong")
WORK = _MODELS if os.path.isdir(_MODELS) else r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = argv[0]
DST = argv[1]
CLIPS = argv[2:]  # actions to keep

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.selected_objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
print("BEFORE arm loc/rot/scale", tuple(round(v, 3) for v in arm.location),
      tuple(round(v, 3) for v in arm.rotation_euler), tuple(round(v, 3) for v in arm.scale))
print("BEFORE arm parent", arm.parent)
for m in meshes:
    print("  mesh", m.name, "parent", m.parent.name if m.parent else None,
          "rot", tuple(round(v, 3) for v in m.rotation_euler),
          "loc", tuple(round(v, 3) for v in m.location),
          "scale", tuple(round(v, 3) for v in m.scale))

# keep only the requested actions
for a in list(bpy.data.actions):
    if a.name not in CLIPS:
        bpy.data.actions.remove(a)
print("actions kept", [a.name for a in bpy.data.actions])

# clear parents while keeping world transforms, then bake rotation/scale into the data
for o in [arm] + meshes:
    if o.parent:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw

bpy.ops.object.select_all(action="DESELECT")
for o in [arm] + meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.context.view_layer.update()
print("AFTER arm rot", tuple(round(v, 3) for v in arm.rotation_euler), "scale", tuple(round(v, 3) for v in arm.scale))
print("AFTER arm matrix_world", [round(v, 3) for row in arm.matrix_world for v in row])

# check that the walk pose still sits on the floor (frame 8 foot height)
scene = bpy.context.scene
for a in bpy.data.actions:
    arm.animation_data.action = a
    scene.frame_set(int(a.frame_range[0]) + 5)
    bpy.context.view_layer.update()
    zs = [min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in meshes]
    print("  action", a.name, "frames", tuple(a.frame_range), "min world z at +5f: %.3f" % min(zs))

if not arm.animation_data:
    arm.animation_data_create()
arm.animation_data.action = bpy.data.actions[CLIPS[0]]

bpy.ops.export_scene.gltf(
    filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
    export_skins=True, export_apply=False, export_yup=True, export_def_bones=False,
    export_optimize_animation_size=False, export_bake_animation=False,
)
print("WROTE", DST, os.path.getsize(DST))
