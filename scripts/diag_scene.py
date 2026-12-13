"""Dump per-object geometry, visibility and collection membership for a .blend.

Written to find out why the saved scene opens on an oversized sphere instead of the
two characters: names alone were not enough.

    blender.exe --background --python scripts\\diag_scene.py -- <file.blend>
"""
import os
import sys

import bpy


def main():
    path = sys.argv[-1]
    if os.path.isfile(path):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))
    print("FILE:", bpy.data.filepath)

    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != "MESH":
            continue
        d = o.dimensions
        print("%-18s dims=(%7.3f,%7.3f,%7.3f) loc=(%7.3f,%7.3f,%7.3f) "
              "scale=(%6.3f,%6.3f,%6.3f) verts=%6d hide_vp=%s hide_render=%s "
              "mats=%s colls=%s"
              % (o.name, d.x, d.y, d.z, o.location.x, o.location.y, o.location.z,
                 o.scale.x, o.scale.y, o.scale.z, len(o.data.vertices),
                 o.hide_viewport, o.hide_render,
                 [m.name for m in o.data.materials],
                 [c.name for c in o.users_collection]))

    print("COLLECTIONS")
    for c in bpy.data.collections:
        print("  %-20s hide_vp=%s hide_render=%s objs=%s"
              % (c.name, c.hide_viewport, c.hide_render,
                 [o.name for o in c.objects]))

    print("SCENE ROOT COLLECTIONS:",
          [c.name for c in bpy.context.scene.collection.children])
    print("VIEW LAYER active collection:",
          bpy.context.view_layer.active_layer_collection.name)

    sc = bpy.context.scene
    print("FRAME %d-%d (current %d)" % (sc.frame_start, sc.frame_end, sc.frame_current))
    for cam in [o for o in bpy.data.objects if o.type == "CAMERA"]:
        print("CAM %-12s loc=(%6.3f,%6.3f,%6.3f) ortho=%s scale=%.3f lens=%.1f"
              % (cam.name, cam.location.x, cam.location.y, cam.location.z,
                 cam.data.type, cam.data.ortho_scale, cam.data.lens))


main()
