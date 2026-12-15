"""Open a real-asset .blend and report whether the viewport artefacts are gone.

Usage:
    blender.exe -b --python scripts/verify_real_blend.py -- results/blender_real/xbot/real_demo.blend

The glTF importer leaves two things that never render but do draw in the GUI:

1. every pose bone points its `custom_shape` at a 2 m icosphere the importer
   parks in a hidden `glTF_not_exported` collection - a heap of overlapping
   balls on open;
2. bones get garbage tails (mixamorig:LeftLeg measures 4452.8 in bone space,
   44.5 m in world at the armature's 0.01 scale). With octahedral display and
   `show_in_front` those draw as 44 m grey wedges covering the viewport.

prepare_real_scene.py clears the custom shapes, deletes the icospheres and
hides the armature objects in the viewport (hide_set; skinning still applies).
This script proves those settings stuck.
"""

import os

import bpy

blend = bpy.data.filepath


def main() -> None:
    spheres = [o.name for o in bpy.data.objects
               if o.type == "MESH" and "Icosphere" in o.name]
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    custom = sum(1 for o in arms for pb in o.pose.bones if pb.custom_shape is not None)
    hidden_col = "glTF_not_exported" in bpy.data.collections

    arm_info = []
    for o in arms:
        longest = max(((b.tail_local - b.head_local).length for b in o.data.bones),
                      default=0.0)
        arm_info.append((o.name, len(o.pose.bones), o.hide_get(), o.show_in_front,
                         round(longest * max(abs(v) for v in o.scale), 1)))
    hidden_arms = sum(1 for o in arms if o.hide_get())

    meshes = [(o.name, len(o.data.vertices)) for o in bpy.data.objects if o.type == "MESH"]

    scene = bpy.context.scene
    cam = scene.camera.name if scene.camera else "None"

    vp = []
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for sp in area.spaces:
                if sp.type == "VIEW_3D" and sp.region_3d is not None:
                    r = sp.region_3d
                    vp.append("%s:%s:zoom%.1f:dist%.1f"
                              % (screen.name, r.view_perspective,
                                 r.view_camera_zoom, r.view_distance))

    print("VERIFY blend=%s" % blend)
    print("VERIFY icosphere_objects=%d custom_shapes=%d hidden_collection=%s"
          % (len(spheres), custom, hidden_col))
    if spheres:
        print("VERIFY icosphere_names=%s" % spheres)
    print("VERIFY armatures(name,bones,hidden,show_in_front,longest_bone_world_m)=%s"
          % arm_info)
    print("VERIFY armatures_all_hidden=%s (%d/%d)"
          % (hidden_arms == len(arms) and len(arms) > 0, hidden_arms, len(arms)))
    print("VERIFY meshes=%s" % meshes)
    print("VERIFY frames=%d..%d camera=%s engine=%s"
          % (scene.frame_start, scene.frame_end, cam, scene.render.engine))
    print("VERIFY viewports=%s" % vp)
    print("VERIFY size_mb=%.1f" % (os.path.getsize(blend) / (1024.0 * 1024.0)))


main()
