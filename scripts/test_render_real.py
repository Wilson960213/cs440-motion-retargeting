"""Quick render test: import a real GLB, play its walk animation, render a frame."""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REAL = os.path.join(ROOT, "assets", "rigs", "real")
OUT = os.path.join(ROOT, "results", "blender_real")
os.makedirs(OUT, exist_ok=True)


def setup_world_and_camera():
    bpy.ops.object.camera_add(location=(0.0, -3.2, 1.3))
    cam = bpy.context.object
    direction = Vector((0.0, 0.0, 1.0)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.4
    bpy.context.scene.camera = cam

    bpy.ops.object.light_add(type="AREA", location=(1.5, -2.0, 3.0))
    lamp = bpy.context.object
    lamp.data.energy = 800
    lamp.data.size = 5

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 800
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("W") if not bpy.data.worlds else bpy.data.worlds[0]
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (1, 1, 1, 1)
        bg.inputs[1].default_value = 1.0


def render_model(name, action_name=None, frame=15):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(REAL, name))

    arm = next((o for o in bpy.data.objects if o.type == "ARMATURE"), None)
    if arm and action_name:
        acts = [a for a in bpy.data.actions if action_name.lower() in a.name.lower()]
        if acts:
            if not arm.animation_data:
                arm.animation_data_create()
            arm.animation_data.action = acts[0]
            print(f"  applied action {acts[0].name}")

    setup_world_and_camera()
    bpy.context.scene.frame_set(frame)
    path = os.path.join(OUT, f"test_{name.replace('.glb','')}.png")
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("rendered", path)


if __name__ == "__main__":
    render_model("Xbot.glb", "walk", 15)
    render_model("Soldier.glb", "Walk", 15)
    print("TEST RENDER DONE")
