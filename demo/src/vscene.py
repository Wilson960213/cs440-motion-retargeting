"""Shared bright-studio scene helpers for the Nailong showcase video (Blender 5.1 / EEVEE)."""
import math
import os
import bpy
from mathutils import Vector

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODELS = os.path.join(os.path.dirname(_HERE), "assets", "models", "nailong")
if os.path.isdir(_MODELS):                              # repo layout: demo/src + demo/assets
    WORK = _MODELS
else:
    WORK = r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
GLB_STD = os.path.join(WORK, "nailong.glb")            # walk run idle agree headShake
GLB_REEL = os.path.join(WORK, "nailong_showreel.glb")  # macarena robot salsa2 wave arms

FPS = 30


def _mat(name, rgb, rough=0.6, metal=0.0, coat=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if emit and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*rgb, 1)
        b.inputs["Emission Strength"].default_value = emit
    return m


def _area(name, loc, target, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.data.energy = energy
    ob.data.size = size
    ob.data.color = color
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


def _add_grid(z=0.0010, radius=1.50, spacing=0.25, w_minor=0.007, w_axis=0.015):
    """Painted measuring grid (thin quads just above the stage top) for visible motion."""
    verts, faces, fmat = [], [], []
    kmax = int(radius / spacing)
    for axis in (0, 1):
        for k in range(-kmax, kmax + 1):
            c = k * spacing
            if abs(c) >= radius - 0.02:
                continue
            half = math.sqrt(radius * radius - c * c)
            w = w_axis if k == 0 else w_minor
            b = len(verts)
            if axis == 0:   # line along y at x = c
                pts = [(c - w / 2, -half), (c + w / 2, -half), (c + w / 2, half), (c - w / 2, half)]
            else:           # line along x at y = c
                pts = [(-half, c - w / 2), (half, c - w / 2), (half, c + w / 2), (-half, c + w / 2)]
            verts.extend([(px, py, z) for px, py in pts])
            faces.append((b, b + 1, b + 2, b + 3))
            fmat.append(1 if k == 0 else 0)
    me = bpy.data.meshes.new("GRID")
    me.from_pydata(verts, [], faces)
    me.materials.append(_mat("mat_grid", (0.56, 0.51, 0.45), 0.9, 0.0, 0.0, 0.10))
    me.materials.append(_mat("mat_grid_axis", (0.34, 0.30, 0.26), 0.9, 0.0, 0.0, 0.05))
    for p, mi in zip(me.polygons, fmat):
        p.material_index = mi
    ob = bpy.data.objects.new("GRID", me)
    bpy.context.collection.objects.link(ob)
    return ob


def setup_studio(res=(1920, 1080), samples=24, look="Punchy", exposure=0.35, env=1.35,
                 key=520, fill=170, rim=260, bg=(0.97, 0.96, 0.935, 1)):
    """Bright cream studio: white floor, pale stage disc, soft daylight, warm key."""
    scene = bpy.context.scene
    r = scene.render
    r.engine = "BLENDER_EEVEE"
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.fps = FPS
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - " + look
    except Exception:
        scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = exposure
    if hasattr(scene, "eevee"):
        scene.eevee.taa_render_samples = samples
        for attr, val in (("use_shadows", True), ("use_raytracing", True)):
            if hasattr(scene.eevee, attr):
                try:
                    setattr(scene.eevee, attr, val)
                except Exception:
                    pass

    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    node = world.node_tree.nodes["Background"]
    node.inputs[0].default_value = bg   # warm white cyc
    node.inputs[1].default_value = env

    # floor (35 mm below the stage top, so the podium sits on it)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -0.035))
    floor = bpy.context.object
    floor.name = "FLOOR"
    floor.data.materials.append(_mat("mat_floor", (0.965, 0.95, 0.925), 0.9, 0.0, 0.0, 0.5))

    # stage disc: 35 mm thick podium whose TOP surface is exactly z = 0
    # (characters are grounded to z = 0; with the old top at +0.035 the feet were
    #  buried / clipped by the podium and foot contact was invisible)
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=1.55, depth=0.035, location=(0, 0, -0.0175))
    disc = bpy.context.object
    disc.name = "STAGE"
    disc.data.materials.append(_mat("mat_stage", (1.0, 0.995, 0.98), 0.55, 0.0, 0.0, 0.42))

    # painted 0.25 m measurement grid on the stage top (motion / slide reference)
    _add_grid(z=0.0010, radius=1.50, spacing=0.25)

    # thin warm-yellow accent ring around the disc
    bpy.ops.mesh.primitive_torus_add(major_radius=1.75, minor_radius=0.018, major_segments=128,
                                     minor_segments=12, location=(0, 0, -0.031))
    ring = bpy.context.object
    ring.name = "RING"
    ring.data.materials.append(_mat("mat_ring", (1.0, 0.70, 0.10), 0.35))

    # lights: soft big key from front-right (camera side), cool fill, warm rim
    _area("KEY", (2.4, -3.4, 3.6), (0, 0, 0.85), key, 4.5, (1.0, 0.965, 0.90))
    _area("FILL", (-3.2, -2.6, 2.0), (0, 0, 0.8), fill, 5.0, (0.92, 0.95, 1.0))
    _area("RIM", (-1.4, 3.0, 2.8), (0, 0, 1.0), rim, 3.0, (1.0, 0.86, 0.62))

    # bright paper backdrop behind the stage (self-lit so it stays clean warm white)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 9.0, 4.2))
    back = bpy.context.object
    back.name = "BACKDROP"
    back.scale = (36, 12, 1)
    back.rotation_euler = (math.radians(90), 0, 0)
    bm = bpy.data.materials.new("mat_backdrop")
    bm.use_nodes = True
    nt = bm.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_PRINCIPLED":
            nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.985, 0.972, 0.945, 1)
    em.inputs["Strength"].default_value = 2.9
    nt.links.new(em.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
    back.data.materials.append(bm)

    return scene


def add_camera(name="CAM", loc=(2.25, -4.55, 1.42), target=(0, 0, 0.78), lens=52, ortho=None):
    bpy.ops.object.camera_add(location=loc)
    cam = bpy.context.object
    cam.name = name
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
    return cam


def load_nailong(glb, clip, track=True, color=(1.0, 0.71, 0.10)):
    """Import Nailong, select the action containing `clip`, paint it Nailong yellow."""
    bpy.ops.import_scene.gltf(filepath=glb)
    new = list(bpy.context.selected_objects)
    arm = next(o for o in new if o.type == "ARMATURE")
    meshes = [o for o in new if o.type == "MESH"]
    acts = [a for a in bpy.data.actions if clip.lower() in a.name.lower()]
    if not acts:
        raise RuntimeError("no action %r in %s" % (clip, sorted(a.name for a in bpy.data.actions)))
    act = acts[0]
    if not arm.animation_data:
        arm.animation_data_create()
    arm.animation_data.action = act

    mat = _mat("mat_nailong_" + clip, color, 0.42, 0.0, 0.25)
    for ob in meshes:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for poly in ob.data.polygons:
            poly.use_smooth = True

    fs, fe = int(act.frame_range[0]), int(act.frame_range[1])
    return {"arm": arm, "meshes": meshes, "act": act, "fs": fs, "fe": fe, "mat": mat}


def render_still(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_seq(scene, outdir, frames_iter, prefix="%05d"):
    """Render the given frame numbers (already-posed state) as PNGs into outdir."""
    os.makedirs(outdir, exist_ok=True)
    n = 0
    for f in frames_iter:
        scene.frame_set(f) if isinstance(f, int) else f()
        scene.render.filepath = os.path.join(outdir, (prefix % n) + ".png")
        bpy.ops.render.render(write_still=True)
        n += 1
    return n
