"""Launch helper: frame the two comparison characters in the viewport, clean.

Run by open_real_demo.bat as `blender.exe <file.blend> --python this.py`, so it
executes after the file is loaded and the window/screens exist.

Without it the file opens in the saved user perspective: an 18 m orbit aimed at
the origin, where two 1.4 m characters are tiny specks on an 11 m floor.

Why not just `view_perspective = "CAMERA"` + `view_center_camera()`:
Blender's fit result on this machine leaves the camera frame larger than the
viewport (right character cut off at the edge; measured zoom 29.19 on a
2098x1314 area at 150% display scaling). The view is therefore set as an
ordinary user-perspective view with explicit numbers, which does not depend on
the operator, the DPI or the window aspect:

  target   (0, 0.10, 0.95)  - between the two characters, mid body height
  distance 4.6 m            - 50 mm lens covers ~4.2 m horizontally: the pair
                              spans x = -1.07 .. +1.07, so there is ~1 m margin
  pitch    8 deg down       - ground line visible, faces still readable

Also switches shading to solid (texture colour) and turns viewport overlays
off: the floor grid, 3D cursor, selection outlines and the relationship lines
from the hidden armatures otherwise draw on top of the comparison.

`SETUP_LOG` env var, when set, makes this script write a small diagnostic
report; it is unset for normal double-click launches.
"""

import math
import os
import traceback

import bpy
from mathutils import Vector

LOG = os.environ.get("SETUP_LOG", "")

TARGET = Vector((0.0, 0.10, 0.95))
DISTANCE = 4.6
PITCH = math.radians(8.0)
LENS = 50.0


def _log(lines):
    if not LOG:
        return
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _frame(space):
    r = space.region_3d
    direction = Vector((0.0, math.cos(PITCH), -math.sin(PITCH)))
    r.view_perspective = "PERSP"
    r.view_location = TARGET
    r.view_distance = DISTANCE
    r.view_rotation = direction.to_track_quat("-Z", "Y")
    r.view_camera_zoom = 0.0
    r.view_camera_offset = (0.0, 0.0)
    space.lens = LENS
    space.shading.type = "SOLID"
    space.shading.color_type = "TEXTURE"
    space.overlay.show_overlays = False


def main():
    lines = []
    try:
        win = bpy.context.window
        lines.append("window=%s screen=%s"
                     % (win is not None, win.screen.name if win else None))
        done = 0
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type != "VIEW_3D":
                    continue
                for space in area.spaces:
                    if space.type != "VIEW_3D" or space.region_3d is None:
                        continue
                    _frame(space)
                    done += 1
        lines.append("VIEWPORTS_FRAMED %d" % done)
        print("VIEWPORTS_FRAMED", done)
    except Exception:
        lines.append("EXCEPTION\n" + traceback.format_exc())
        raise
    finally:
        _log(lines)


main()
