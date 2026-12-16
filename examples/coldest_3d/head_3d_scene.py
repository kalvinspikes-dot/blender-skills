"""Blender 5.3.1 headless script: imports textured 3D head meshes (.obj + texture.png or .glb),
normalizes scale/pivot, places them in a 3D scene, and renders beat-synced 3D camera angles.

Run:
  blender -b --factory-startup --python head_3d_scene.py -- ~/Desktop/photo_sort/donavan_santana/models /tmp/head3d_hq 1 25 1280 720
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def import_head(sc, models_dir, sub, name, x_pos, z_pos=1.65, target_h=0.55):
    obj_path = os.path.join(models_dir, sub, "0", "mesh.obj")
    tex_path = os.path.join(models_dir, sub, "0", "texture.png")
    glb_path = os.path.join(models_dir, f"{name.lower()}_head.glb")

    before = set(bpy.data.objects)
    if os.path.exists(obj_path):
        bpy.ops.wm.obj_import(filepath=obj_path)
    else:
        bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]

    piv = bpy.data.objects.new(f"{name}_Pivot", None)
    piv.location = (x_pos, 0.0, z_pos)
    sc.collection.objects.link(piv)

    meshes = [o for o in added if o.type == "MESH"]
    if not meshes:
        return piv

    if os.path.exists(tex_path):
        mat = bpy.data.materials.new(f"{name}_Mat")
        mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = 0.55
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(tex_path)
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        for m in meshes:
            m.data.materials.clear()
            m.data.materials.append(mat)
            for p in m.data.polygons:
                p.use_smooth = True
            sm = m.modifiers.new("Smooth", "SMOOTH")
            sm.factor = 0.35
            sm.iterations = 2

    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    cx, cy, cz = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
    h = max(1e-4, max(zs) - min(zs))
    s = target_h / h

    wrap = bpy.data.objects.new(f"{name}_Wrap", None)
    wrap.parent = piv
    wrap.scale = (s, s, s)
    wrap.rotation_mode = "QUATERNION"
    if os.path.exists(obj_path):
        wrap.rotation_quaternion = (Matrix.Rotation(math.pi / 2.0, 3, "Y") @ Euler((0.0, 0.0, -math.pi / 2.0), "XYZ").to_matrix()).to_quaternion()
    else:
        wrap.rotation_quaternion = (Matrix.Rotation(math.pi, 3, "Y") @ Euler((math.pi / 2.0, -math.pi / 2.0, 0.0), "YXZ").to_matrix()).to_quaternion()
    wrap.location = (0.0, 0.0, 0.0)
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
    cam_d.lens = 35
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    kalvin = import_head(sc, models_dir, "kalvin_game", "Kalvin", -0.48)
    donavan = import_head(sc, models_dir, "donavan_game", "Donavan", 0.48)

    beat_s = 60.0 / 140.0
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        ph = (t / beat_s) * 2 * math.pi
        for idx, piv in enumerate((kalvin, donavan)):
            p = ph + idx * 0.4
            piv.rotation_euler = (0.18 * math.sin(p), 0.06 * math.sin(p * 0.5), 0.14 * math.cos(p * 0.5))
            piv.location.z = 1.65 + 0.05 * abs(math.sin(p * 0.5))
            piv.keyframe_insert("rotation_euler", frame=f)
            piv.keyframe_insert("location", frame=f)

        u = (f - 1) / max(1, frames - 1)
        ang = -0.45 + 0.90 * u
        dist = 2.8 - 0.5 * u
        cam.location = (dist * math.sin(ang), -dist * math.cos(ang), 1.65 + 0.20 * math.sin(u * math.pi))
        cam.rotation_euler = (Vector((0, 0, 1.65)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)

    sc.frame_start, sc.frame_end = 1, frames
    sc.render.filepath = os.path.join(out_dir, "frame_")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
