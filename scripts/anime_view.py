"""Launch helper for the baked anime showcase .blend.

Run by open_anime_demo.bat as `blender.exe anime_showcase.blend --python this.py`.
It (1) puts every 3D viewport into camera view with material shading and
overlays off, (2) starts timeline playback automatically and loops it.
"""
import os
import traceback

import bpy

LOG = os.environ.get("SETUP_LOG", "")


def _log(msg):
    if not LOG:
        return
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except OSError:
        pass


def _setup_views():
    done = 0
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type != "VIEW_3D" or space.region_3d is None:
                    continue
                space.shading.type = "MATERIAL"
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 6.0
                done += 1
    return done


def _play():
    try:
        win = bpy.context.window
        screen = win.screen if win else None
        area = next((a for a in screen.areas if a.type == "VIEW_3D"), None) if screen else None
        if area is None:
            # fallback: any window's 3d area
            for w in bpy.context.window_manager.windows:
                area = next((a for a in w.screen.areas if a.type == "VIEW_3D"), None)
                if area:
                    win = w
                    break
        if area is None:
            _log("autoplay: no 3D viewport found")
            return
        region = next(r for r in area.regions if r.type == "WINDOW")
        bpy.context.scene.frame_set(1)
        with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
            bpy.ops.screen.animation_play()
        _log("autoplay started")
    except Exception:
        _log("autoplay failed:\n" + traceback.format_exc())


def _loop():
    """Keep the 881-frame reel cycling once it reaches the end."""
    try:
        sc = bpy.context.scene
        win = bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None
        screen = win.screen if win else None
        if sc.frame_current >= sc.frame_end - 1:
            sc.frame_set(1)
            if screen is not None and not screen.is_animation_playing:
                area = next((a for a in screen.areas if a.type == "VIEW_3D"), None)
                if area is not None:
                    region = next(r for r in area.regions if r.type == "WINDOW")
                    with bpy.context.temp_override(window=win, screen=screen, area=area, region=region):
                        bpy.ops.screen.animation_play()
    except Exception:
        _log("loop tick failed:\n" + traceback.format_exc())
    return 0.4


try:
    _log("anime_view: views framed=%d" % _setup_views())
    bpy.app.timers.register(_play, first_interval=1.4)
    bpy.app.timers.register(_loop, first_interval=2.0, persistent=True)
except Exception:
    _log(traceback.format_exc())
