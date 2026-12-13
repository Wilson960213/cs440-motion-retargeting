"""Open a real-asset .blend and report whether the glTF helper spheres are gone.

Usage:
    blender.exe -b results/blender_real/xbot/real_demo.blend \
        --python scripts/verify_real_blend.py

The glTF importer turns every pose bone into a 2 m icosphere custom shape and
hides the source meshes in a `glTF_not_exported` collection. They never render,
but they do draw in the viewport, which is what looks like one giant ball on
open. prepare_real_scene.py removes both; this script proves it stuck.
"""

import bpy

blend = bpy.data.filepath


def main() -> None:
    spheres = [o.name for o in bpy.data.objects
               if o.type == "MESH" and "Icosphere" in o.name]
    custom = sum(1 for o in bpy.data.objects if o.type == "ARMATURE"
                 for pb in o.pose.bones if pb.custom_shape is not None)
    hidden_col = "glTF_not_exported" in bpy.data.collections

    arms = [(o.name, len(o.pose.bones)) for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [(o.name, len(o.data.vertices)) for o in bpy.data.objects if o.type == "MESH"]

    scene = bpy.context.scene
    cam = scene.camera.name if scene.camera else "None"

    print("VERIFY blend=%s" % blend)
    print("VERIFY icosphere_objects=%d custom_shapes=%d hidden_collection=%s"
          % (len(spheres), custom, hidden_col))
    if spheres:
        print("VERIFY icosphere_names=%s" % spheres)
    print("VERIFY armatures=%s" % arms)
    print("VERIFY meshes=%s" % meshes)
    print("VERIFY frames=%d..%d camera=%s engine=%s"
          % (scene.frame_start, scene.frame_end, cam, scene.render.engine))

    import os
    print("VERIFY size_mb=%.1f" % (os.path.getsize(blend) / (1024.0 * 1024.0)))


main()
