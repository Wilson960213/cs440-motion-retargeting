"""Launch helper: put every 3D viewport into the scene camera and solid shading.

Run by open_real_demo.bat as `blender.exe <file.blend> --python this.py`, so it
executes after the file is loaded and a screen exists.  Without it the file opens
in user perspective framing the whole 11 m ground plane, and the two characters
(1.4 m tall, 1.6 m apart) are hard to find.
"""
import bpy


def main():
    done = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D":
                    continue
                space.region_3d.view_perspective = "CAMERA"
                space.shading.type = "SOLID"
                space.overlay.show_floor = False
                space.overlay.show_axis_x = False
                space.overlay.show_axis_y = False
                done += 1
    print("VIEWPORTS_SET", done)


main()
