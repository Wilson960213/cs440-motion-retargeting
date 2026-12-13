"""Remove the glTF custom bone-shape spheres so the viewport shows the character.

The glTF importer parks a 2 m icosphere in a hidden `glTF_not_exported` collection
and points every pose bone's `custom_shape` at it.  Those spheres do not render
(`hide_render=True`), but the viewport draws them *at each bone position*, ignoring
the collection's visibility, so opening the file shows a heap of overlapping balls
instead of the rigged character.

Also makes the armatures draw in front, so the skeleton is readable when the user
does open the viewport on them.

    blender.exe --background --python scripts\\prepare_real_scene.py -- <file.blend>
"""
import os
import sys

import bpy


def main():
    path = sys.argv[-1]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    print("FILE:", bpy.data.filepath)

    cleared = 0
    for arm in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        for pb in arm.pose.bones:
            if pb.custom_shape is not None:
                pb.custom_shape = None
                cleared += 1
        arm.show_in_front = True
        arm.data.display_type = "OCTAHEDRAL"
        print("ARMATURE %-16s bones=%d action=%s"
              % (arm.name, len(arm.data.bones),
                 arm.animation_data.action.name if arm.animation_data
                 and arm.animation_data.action else "NONE"))
    print("CLEARED_CUSTOM_SHAPES", cleared)

    col = bpy.data.collections.get("glTF_not_exported")
    if col is not None:
        for ob in list(col.objects):
            print("REMOVING", ob.name, ob.type)
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(col)
    print("HELPER_OBJECTS_LEFT",
          len([o for o in bpy.data.objects if o.type == "MESH" and not o.data.materials]))

    bpy.ops.wm.save_mainfile()
    print("SAVED", bpy.data.filepath)


main()
