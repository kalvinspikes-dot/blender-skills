"""Blender 5.3.1 headless script: attaches kalvin_game.glb and donavan_game.glb onto
animated 3D bodies inside the neon Vegas stage with COLDEST 3D text and beat-synced camera.

Run:
  blender -b --factory-startup --python cartoon_game_scene.py -- ~/Desktop/photo_sort/donavan_santana/models /tmp/cartoon_full 150 25 1280 720
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector


def mat_simple(name, col, rough=0.45, metal=0.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emission > 0:
        b.inputs["Emission Color"].default_value = (*col, 1.0)
        b.inputs["Emission Strength"].default_value = emission
    return m


def make_part(sc, name, kind, loc, scale, mat, parent=None, rot=(0, 0, 0)):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(0, 0, 0))
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, location=(0, 0, 0))
    else:
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    obj.location = loc
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def attach_head(sc, glb_path, name, head_piv, target_h=0.46):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]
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

    wrap = bpy.data.objects.new(f"{name}_HeadWrap", None)
    wrap.parent = head_piv
    wrap.scale = (s, s, s)
    wrap.location = (0.0, 0.0, 0.22)
    wrap.rotation_mode = "QUATERNION"
    wrap.rotation_quaternion = (Matrix.Rotation(math.pi, 3, "Y") @ Euler((math.pi / 2.0, -math.pi / 2.0, 0.0), "YXZ").to_matrix()).to_quaternion()
    sc.collection.objects.link(wrap)
    for o in added:
        if o.parent is None:
            o.parent = wrap
            o.location = (-cx, -cy, -cz)


def build_character(sc, models_dir, name, x_pos, jacket_col, sleeve_col, pants_col, skin_col):
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = (x_pos, 0, 0)
    sc.collection.objects.link(root)

    m_jacket = mat_simple(f"{name}_Jacket", jacket_col, rough=0.55)
    m_sleeve = mat_simple(f"{name}_Sleeve", sleeve_col, rough=0.55)
    m_pants = mat_simple(f"{name}_Pants", pants_col, rough=0.65)
    m_skin = mat_simple(f"{name}_Skin", skin_col, rough=0.5)
    m_shoe = mat_simple(f"{name}_Shoe", (0.92, 0.92, 0.94), rough=0.35)

    for side, sx in (("L", -0.15), ("R", 0.15)):
        make_part(sc, f"{name}_Leg_{side}", "cyl", (sx, 0, 0.52), (0.11, 0.11, 0.45), m_pants, root)
        make_part(sc, f"{name}_Shoe_{side}", "cube", (sx, -0.05, 0.08), (0.11, 0.18, 0.08), m_shoe, root)

    torso_piv = bpy.data.objects.new(f"{name}_TorsoPiv", None)
    torso_piv.location = (0, 0, 0.95)
    torso_piv.parent = root
    sc.collection.objects.link(torso_piv)

    make_part(sc, f"{name}_Torso", "cube", (0, 0, 0.34), (0.27, 0.16, 0.35), m_jacket, torso_piv)
    make_part(sc, f"{name}_Shirt", "cube", (0, -0.155, 0.36), (0.08, 0.025, 0.28), m_shoe, torso_piv)

    head_piv = bpy.data.objects.new(f"{name}_HeadPiv", None)
    head_piv.location = (0, 0, 0.72)
    head_piv.parent = torso_piv
    sc.collection.objects.link(head_piv)

    glb_path = os.path.join(models_dir, f"{name.lower()}_game.glb")
    attach_head(sc, glb_path, name, head_piv)

    arms = {}
    for side, sx in (("L", -0.33), ("R", 0.33)):
        arm_piv = bpy.data.objects.new(f"{name}_Arm_{side}", None)
        arm_piv.location = (sx, 0, 0.62)
        arm_piv.parent = torso_piv
        sc.collection.objects.link(arm_piv)
        make_part(sc, f"{name}_Upper_{side}", "cyl", (0, 0, -0.18), (0.085, 0.085, 0.20), m_sleeve, arm_piv)
        fore_piv = bpy.data.objects.new(f"{name}_Fore_{side}", None)
        fore_piv.location = (0, 0, -0.36)
        fore_piv.parent = arm_piv
        sc.collection.objects.link(fore_piv)
        make_part(sc, f"{name}_Lower_{side}", "cyl", (0, 0, -0.16), (0.075, 0.075, 0.18), m_sleeve, fore_piv)
        make_part(sc, f"{name}_Hand_{side}", "sphere", (0, 0, -0.35), (0.075, 0.075, 0.075), m_skin, fore_piv)
        arms[side] = (arm_piv, fore_piv)

    return {"root": root, "torso": torso_piv, "head": head_piv, "arms": arms}


def build_stage(sc):
    m_floor = mat_simple("Floor", (0.02, 0.02, 0.04), rough=0.14, metal=0.65)
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(m_floor)

    m_cyan = mat_simple("NeonCyan", (0.05, 0.85, 1.0), emission=6.0)
    m_pink = mat_simple("NeonPink", (1.0, 0.12, 0.55), emission=6.0)
    m_gold = mat_simple("NeonGold", (1.0, 0.72, 0.12), emission=5.0)
    m_bldg = mat_simple("Bldg", (0.06, 0.07, 0.14), rough=0.4)

    for i, y in enumerate((3.5, 7.0, 10.5, 14.0)):
        col = m_cyan if i % 2 == 0 else m_pink
        bpy.ops.mesh.primitive_torus_add(major_radius=3.6 + i * 0.4, minor_radius=0.07, location=(0, y, 1.5), rotation=(math.pi / 2, 0, 0))
        bpy.context.active_object.data.materials.append(col)

    for x, y, h, w in ((-5.5, 8.0, 6.0, 2.2), (5.5, 8.5, 7.2, 2.4), (-7.5, 13.0, 9.0, 3.0), (7.5, 13.0, 8.5, 3.0)):
        make_part(sc, f"Bldg_{x}", "cube", (x, y, h / 2), (w / 2, w / 2, h / 2), m_bldg)

    bpy.ops.object.text_add(location=(0, 4.5, 3.1), rotation=(math.pi / 2, 0, 0))
    txt = bpy.context.active_object
    txt.data.body = "COLDEST"
    txt.data.align_x = "CENTER"
    txt.data.extrude = 0.18
    txt.data.bevel_depth = 0.03
    txt.scale = (1.15, 1.15, 1.15)
    txt.data.materials.append(m_gold)
    return txt


def animate(chars, txt, cam, frames, fps, bpm=140.0):
    beat_s = 60.0 / bpm
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        ph = (t / beat_s) * 2 * math.pi
        half_ph = ph * 0.5

        for idx, ch in enumerate(chars):
            p = ph + idx * 0.35
            bounce = abs(math.sin(p * 0.5))
            ch["root"].location.z = 0.05 * bounce
            ch["root"].scale = (1.0 + 0.03 * (1 - bounce), 1.0 + 0.03 * (1 - bounce), 1.0 - 0.03 * (1 - bounce))
            ch["root"].keyframe_insert("location", frame=f)
            ch["root"].keyframe_insert("scale", frame=f)

            ch["torso"].rotation_euler = (0.08 * math.sin(p), 0.10 * math.sin(half_ph), 0.08 * math.cos(half_ph))
            ch["torso"].keyframe_insert("rotation_euler", frame=f)

            ch["head"].rotation_euler = (0.20 * math.sin(p), 0.06 * math.sin(half_ph), 0.14 * math.cos(half_ph))
            ch["head"].keyframe_insert("rotation_euler", frame=f)

            l_arm, l_fore = ch["arms"]["L"]
            r_arm, r_fore = ch["arms"]["R"]
            l_arm.rotation_euler = (0.7 + 0.55 * math.sin(p), 0.15, 0.25 + 0.15 * math.sin(half_ph))
            l_fore.rotation_euler = (-1.1 + 0.35 * math.cos(p), 0, 0)
            r_arm.rotation_euler = (0.9 + 0.65 * math.cos(p), -0.15, -0.25 - 0.15 * math.cos(half_ph))
            r_fore.rotation_euler = (-1.2 + 0.4 * math.sin(p), 0, 0)
            for ob in (l_arm, l_fore, r_arm, r_fore):
                ob.keyframe_insert("rotation_euler", frame=f)

        txt.scale = tuple(1.15 + 0.08 * abs(math.sin(ph * 0.5)) for _ in range(3))
        txt.keyframe_insert("scale", frame=f)

        u = (f - 1) / max(1, frames - 1)
        ang = -0.38 + 0.76 * u
        dist = 5.0 - 1.2 * u - 0.10 * abs(math.sin(ph * 0.5))
        cam.location = (dist * math.sin(ang), -dist * math.cos(ang), 1.45 + 0.30 * math.sin(u * math.pi))
        target = Vector((0.0, 0.2, 1.42))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.rotation_euler.rotate_axis("Z", 0.03 * math.sin(half_ph))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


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

    for loc, energy, col in (((-3, -4, 4), 600, (1.0, 0.92, 0.85)), ((4, -3, 3), 420, (0.2, 0.8, 1.0)), ((0, 3, 4), 650, (1.0, 0.2, 0.6))):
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

    txt = build_stage(sc)
    kalvin = build_character(sc, models_dir, "Kalvin", -0.62, (0.62, 0.45, 0.24), (0.62, 0.45, 0.24), (0.48, 0.62, 0.78), (0.76, 0.56, 0.42))
    donavan = build_character(sc, models_dir, "Donavan", 0.62, (0.06, 0.06, 0.08), (0.90, 0.90, 0.92), (0.76, 0.73, 0.68), (0.52, 0.34, 0.22))

    animate([kalvin, donavan], txt, cam, frames, fps, bpm=140.0)

    sc.frame_start, sc.frame_end = 1, frames
    sc.render.filepath = os.path.join(out_dir, "frame_")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
