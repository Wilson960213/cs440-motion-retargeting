"""Dump the saved viewport state and camera settings of a real_demo.blend.

Run: blender.exe -b file.blend --python scripts/diag_viewport.py
"""

import bpy


def main():
    sc = bpy.context.scene
    print("SCENE engine=%s res=%dx%d cam=%s" % (
        sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
        sc.camera.name if sc.camera else None))

    for ob in bpy.data.objects:
        if ob.type == "CAMERA":
            c = ob.data
            print("CAM %-10s type=%-6s ortho_scale=%.4f lens=%.1f loc=%s rot_euler=%s"
                  % (ob.name, c.type, c.ortho_scale, c.lens,
                     tuple(round(v, 3) for v in ob.location),
                     tuple(round(v, 3) for v in ob.rotation_euler)))

    print("WINDOW screens=%d" % len(bpy.data.screens))
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for sp in area.spaces:
                if sp.type != "VIEW_3D":
                    continue
                r = sp.region_3d
                print("VIEW screen=%-14s area=%dx%d persp=%-8s dist=%.4f loc=%s"
                      % (screen.name, area.width, area.height,
                         r.view_perspective, r.view_distance,
                         tuple(round(v, 3) for v in r.view_location)))
                print("     cam_zoom=%.4f cam_offset=%s lens=%.1f clip=%.3f..%.1f "
                      "shading=%s local_cam=%s"
                      % (r.view_camera_zoom, tuple(round(v, 3) for v in r.view_camera_offset),
                         sp.lens, sp.clip_start, sp.clip_end, sp.shading.type,
                         sp.use_local_camera))
                # per-area override of camera
                print("     space.camera=%s  scene.camera=%s"
                      % (sp.camera.name if sp.camera else None,
                         sc.camera.name if sc.camera else None))


main()
