"""Re-render only the two foot close-ups from a saved .blend (avoids a full rebuild).

Usage: CHAR=Soldier.glb .venv\\Scripts\\python.exe scripts\\render_feet.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHAR = os.environ.get("CHAR", "Xbot.glb")
STEM = os.path.splitext(CHAR)[0].lower()
OUT = os.path.join(ROOT, "results", "blender_real", STEM)

with open(os.path.join(OUT, "metrics.json"), encoding="utf8") as fp:
    m = json.load(fp)
float_max = m["naive"]["float_max_m"]
fz = float_max * 0.45
f_extent = float_max * 1.9

bpy.ops.wm.open_mainfile(filepath=os.path.join(OUT, "real_demo.blend"))
scene = bpy.context.scene
cam = bpy.data.objects["CAM_FOOT"]
scene.render.resolution_x, scene.render.resolution_y = 940, 640
scene.camera = cam
fs = scene.frame_start

for tag, x in (("naive", -0.80), ("full", 0.80)):
    cam.data.ortho_scale = f_extent * 940 / 640
    cam.location = (x, -2.4, fz + 0.2)
    cam.rotation_euler = (Vector((x, 0, fz)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.frame_set(fs + 9)
    scene.render.filepath = os.path.join(OUT, f"foot_{tag}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", tag, "fz", round(fz, 3), "ortho", round(f_extent * 940 / 640, 3))
