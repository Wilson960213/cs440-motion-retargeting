"""Make a real_demo.blend open cleanly in the Blender GUI viewport.

Two glTF-importer artefacts have to be removed, both of which are invisible to
the renderer but drawn by the viewport:

1. `custom_shape` spheres. The importer parks a 2 m icosphere in a hidden
   `glTF_not_exported` collection and points every pose bone's `custom_shape` at
   it. The viewport draws them at each bone position and ignores the collection's
   visibility, so the file opens as a heap of overlapping balls.

2. Octahedral bones with garbage tails. The importer gives bones meaningless
   tails: `mixamorig:LeftLeg` measures 4452.8 in bone space, i.e. 44.5 m in world
   space at the armature's 0.01 scale. With `show_in_front=True` and
   `display_type='OCTAHEDRAL'` every bone draws as a 44 m grey wedge in front of
   the character; 67 bones of that cover the whole viewport with slabs. Bone
   tails cannot be edited (they define the bone rest axes and the pose animation
   is relative to them), so the armatures are hidden in the viewport instead.
   Skinning is unaffected: an armature hidden with hide_set() still deforms its
   mesh (verified: Beta_Surface keeps its evaluated z range 0.50-1.88 m).

Renderer output never contained either artefact, which is why offscreen renders
and `_blend_check.png` looked right while the GUI did not.

Finally the script stores the same clean framing on every 3D viewport that
scripts/view_camera.py applies at launch, so a plain double-click on the
.blend is already correct and no workspace keeps a stale camera zoom (the
Animation screen was saved at view_camera_zoom 22.2).

    blender.exe --background --python scripts\\prepare_real_scene.py -- <file.blend>
    blender.exe -b <file.blend> --python scripts\\prepare_real_scene.py
"""
import math
import os
import sys

import bpy
from mathutils import Vector


def main():
    argv = sys.argv
    path = argv[argv.index("--") + 1] if "--" in argv else bpy.data.filepath
    if not path or path.endswith(".py"):
        path = bpy.data.filepath
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    print("FILE:", bpy.data.filepath)

    cleared = 0
    for arm in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        for pb in arm.pose.bones:
            if pb.custom_shape is not None:
                pb.custom_shape = None
                cleared += 1

        longest = max(((b.tail_local - b.head_local).length for b in arm.data.bones),
                      default=0.0)
        world_span = longest * max(abs(v) for v in arm.scale)

        arm.show_in_front = False
        arm.data.display_type = "STICK"
        arm.hide_set(True)
        arm.select_set(False)

        print("ARMATURE %-16s bones=%d longest_bone=%.1f world=%.1f m hidden=%s"
              % (arm.name, len(arm.data.bones), longest, world_span, arm.hide_get()))
    print("CLEARED_CUSTOM_SHAPES", cleared)

    col = bpy.data.collections.get("glTF_not_exported")
    if col is not None:
        for ob in list(col.objects):
            print("REMOVING", ob.name, ob.type)
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)

    for ob in bpy.data.objects:
        ob.select_set(False)

    # Store the same framing that scripts/view_camera.py applies at launch, so
    # a plain double-click on the .blend (Explorer, recent files) is already
    # correct, and no workspace keeps a stale camera zoom (the Animation screen
    # was saved at view_camera_zoom 22.2, which draws the camera view at a few
    # millimetres of geometry).
    target = Vector((0.0, 0.10, 0.95))
    pitch = math.radians(8.0)
    direction = Vector((0.0, math.cos(pitch), -math.sin(pitch)))
    rot = direction.to_track_quat("-Z", "Y")
    framed = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for sp in area.spaces:
                if sp.type != "VIEW_3D" or sp.region_3d is None:
                    continue
                r = sp.region_3d
                r.view_perspective = "PERSP"
                r.view_location = target
                r.view_distance = 4.6
                r.view_rotation = rot
                r.view_camera_zoom = 0.0
                r.view_camera_offset = (0.0, 0.0)
                sp.lens = 50.0
                sp.shading.type = "SOLID"
                sp.shading.color_type = "TEXTURE"
                sp.overlay.show_overlays = False
                framed += 1
    print("VIEWPORTS_FRAMED", framed)

    bpy.ops.wm.save_mainfile()
    print("SAVED", bpy.data.filepath)


main()
