"""Inspect a saved .blend with the bundled Blender and render one frame.

Answers three questions before telling anyone to double-click a file: what objects
exist, whether the armatures carry an action, and whether the camera actually sees
them.  Run through Blender itself (not bpy) so it exercises the same path the GUI
will take:

    blender.exe --background --python scripts\\probe_blend.py -- <file.blend>
"""
import os
import sys

import bpy


def main():
    argv = sys.argv
    path = argv[-1]
    if os.path.isfile(path):
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(path))

    print("FILE:", bpy.data.filepath)
    sc = bpy.context.scene
    print("SCENE frames %d-%d fps %d" % (sc.frame_start, sc.frame_end, sc.render.fps))
    print("CAMERA:", sc.camera.name if sc.camera else "NONE")
    print("ENGINE:", sc.render.engine, "res %dx%d" % (sc.render.resolution_x,
                                                     sc.render.resolution_y))
    print("OBJECTS", len(bpy.data.objects))
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        extra = ""
        if o.type == "MESH":
            extra = "verts=%d" % len(o.data.vertices)
            if o.modifiers:
                extra += " mods=" + ",".join(m.type for m in o.modifiers)
        elif o.type == "ARMATURE":
            extra = "bones=%d" % len(o.data.bones)
            ad = o.animation_data
            extra += " action=" + (ad.action.name if ad and ad.action else "NONE")
        elif o.type == "EMPTY":
            extra = "loc=(%.3f,%.3f,%.3f)" % tuple(o.location)
        if o.parent:
            extra += " parent=" + o.parent.name
        print("  %-30s %-9s %s" % (o.name, o.type, extra))

    print("ACTIONS", len(bpy.data.actions))
    for a in bpy.data.actions:
        fr = a.frame_range
        print("  %-24s %.0f-%.0f" % (a.name, fr[0], fr[1]))

    if os.environ.get("RENDER_CHECK", "1") == "1":
        sc.frame_set(int((sc.frame_start + sc.frame_end) // 2))
        sc.render.filepath = os.path.join(
            os.path.dirname(bpy.data.filepath), "_blend_check.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED:", sc.render.filepath)


main()
