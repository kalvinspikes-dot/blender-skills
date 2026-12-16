"""Blender 5.3.1 headless script: renders 5 distinct 3D camera angles of the video-game
3D head models (3/4 left, 3/4 right, low-angle hero, side-to-front whip, 360 spin).

Run:
  blender -b --factory-startup --python head_3d_angles.py -- ~/Desktop/photo_sort/donavan_santana/models /tmp/head3d_angles 150 25 1280 720
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def import_head(sc, models_dir, sub, name, x_pos, z_pos=1.65, target_h=0.90):
    glb_path = os.path.join(models_dir, f"{name.lower()}_cartoon.glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]

    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    piv.location = (x_pos, 0.0, z_pos)
    sc.collection.objects.link(piv)

    meshes = [o for o in added if o.type == "MESH"]
    for m in meshes:
        for p in m.data.polygons:
            p.use_smooth = True
        sm = m.modifiers.new("Smooth", "SMOOTH")
        sm.factor = 0.5
        sm.iterations = 4

    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    s = target_h / max(1e-4, max(zs) - min(zs))

    wrap = bpy.data.objects.new(f"{name}_Wrap", None)
    wrap.parent = piv
    wrap.scale = (s, s, s)
    wrap.rotation_mode = "QUATERNION"
    wrap.rotation_quaternion = (Matrix.Rotation(math.pi, 3, "Y") @ Euler((math.pi / 2.0, -math.pi / 2.0, 0.0), "YXZ").to_matrix()).to_quaternion()
    sc.collection.objects.link(wrap)
    for o in added:
        if o.parent is None:
            o.parent = wrap
            o.location = (-cx, -cy, -cz)
    return piv


def main():
    models_dir, out_dir, frames, fps, w, h = sys.argv[sys.argv.index("--") + 1:]
    frames, fps, w, h = int(frames), int(fps), int(w), int(h)
    os.makedirs(out_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.05, 1)
    sc.world = world

    for loc, energy, col in (((-3, -4, 4), 550, (1.0, 0.94, 0.88)), ((4, -3, 3), 400, (0.25, 0.8, 1.0)), ((0, 3, 4), 600, (1.0, 0.25, 0.6))):
        lt = bpy.data.lights.new("L", "AREA")
        lt.energy, lt.color, lt.size = energy, col, 3.0
        lo = bpy.data.objects.new("L", lt)
        lo.location = loc
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 40
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    kalvin = import_head(sc, models_dir, "kalvin_cartoon", "Kalvin", -0.52, target_h=0.90)
    donavan = import_head(sc, models_dir, "donavan_cartoon", "Donavan", 0.52, target_h=0.95)

    beat_s = 60.0 / 140.0
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        ph = (t / beat_s) * 2 * math.pi
        seg = (f - 1) // 30
        u = ((f - 1) % 30) / 29.0

        for idx, piv in enumerate((kalvin, donavan)):
            p = ph + idx * 0.4
            spin = (2 * math.pi * u) if seg == 4 else 0.14 * math.cos(p * 0.5)
            piv.rotation_euler = (0.16 * math.sin(p), 0.05 * math.sin(p * 0.5), spin)
            piv.location.z = 1.65 + 0.04 * abs(math.sin(p * 0.5))

        if seg == 0:  # 3/4 Left close-up on Kalvin
            cam.location = (-1.15 + 0.25 * u, -1.55 + 0.2 * u, 1.72)
            target = Vector((-0.32, 0.0, 1.65))
        elif seg == 1:  # 3/4 Right close-up on Donavan
            cam.location = (1.15 - 0.25 * u, -1.55 + 0.2 * u, 1.72)
            target = Vector((0.32, 0.0, 1.65))
        elif seg == 2:  # Low-angle hero tilt-up
            cam.location = (-0.2 + 0.4 * u, -2.1 + 0.35 * u, 1.05 + 0.45 * u)
            target = Vector((0.0, 0.0, 1.68))
        elif seg == 3:  # 90-deg side profile to front whip
            ang = -1.35 + 1.35 * u
            r = 2.3
            cam.location = (r * math.sin(ang), -r * math.cos(ang), 1.68)
            target = Vector((0.0, 0.0, 1.65))
        else:  # Full 360 spin push-in
            cam.location = (0.0, -2.7 + 0.7 * u, 1.70)
            target = Vector((0.0, 0.0, 1.65))

        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out_dir, f"frame_{f:04d}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
