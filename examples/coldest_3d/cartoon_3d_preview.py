"""Blender 5.3.1 headless script: stylized cel-shaded 3D cartoon characters (Kalvin & Donavan)
performing in a neon Vegas 3D environment with beat-synced camera movement.

Run:
  blender -b --factory-startup --python cartoon_3d_preview.py -- /tmp/cartoon_frames 150 25 1280 720
"""
import math
import os
import sys

import bpy
from mathutils import Euler, Vector


def toon_mat(name, base_col, shadow_col=None, rim_col=None, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if emission > 0:
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = (*base_col, 1.0)
        em.inputs["Strength"].default_value = emission
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        return m

    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    elems = ramp.color_ramp.elements
    sh = shadow_col or tuple(c * 0.42 for c in base_col)
    hi = tuple(min(1.0, c * 1.18) for c in base_col)
    elems[0].position = 0.0
    elems[0].color = (*sh, 1.0)
    elems[1].position = 0.35
    elems[1].color = (*base_col, 1.0)
    e2 = ramp.color_ramp.elements.new(0.78)
    e2.color = (*hi, 1.0)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def outline_mat():
    m = bpy.data.materials.new("InkOutline")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.02, 0.02, 0.03, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def add_outline(obj, ink_mat, thickness=0.018):
    if len(obj.data.materials) == 0:
        return
    obj.data.materials.append(ink_mat)
    mod = obj.modifiers.new("Outline", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = 1


def make_part(sc, name, kind, loc, scale, mat, ink, parent=None, rot=(0, 0, 0), outline_t=0.016):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=(0, 0, 0))
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, location=(0, 0, 0))
    elif kind == "cube":
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, 0))
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=16, location=(0, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    obj.location = loc
    bpy.ops.object.shade_smooth()
    obj.data.materials.append(mat)
    if ink:
        add_outline(obj, ink, outline_t)
    if parent:
        obj.parent = parent
    return obj


def build_character(sc, name, x_pos, jacket_col, sleeve_col, pants_col, skin_col, has_cap, ink):
    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = (x_pos, 0, 0)
    sc.collection.objects.link(root)

    m_jacket = toon_mat(f"{name}_Jacket", jacket_col)
    m_sleeve = toon_mat(f"{name}_Sleeve", sleeve_col)
    m_pants = toon_mat(f"{name}_Pants", pants_col)
    m_skin = toon_mat(f"{name}_Skin", skin_col)
    m_shades = toon_mat(f"{name}_Shades", (0.04, 0.04, 0.06))
    m_shoe = toon_mat(f"{name}_Shoe", (0.92, 0.92, 0.94))
    m_hair = toon_mat(f"{name}_Hair", (0.06, 0.05, 0.04))

    # Legs (static-ish base with knee bend bounce)
    for side, sx in (("L", -0.15), ("R", 0.15)):
        make_part(sc, f"{name}_Leg_{side}", "cyl", (sx, 0, 0.52), (0.11, 0.11, 0.45), m_pants, ink, root)
        make_part(sc, f"{name}_Shoe_{side}", "cube", (sx, -0.05, 0.08), (0.11, 0.18, 0.08), m_shoe, ink, root)

    # Upper body pivot
    torso_piv = bpy.data.objects.new(f"{name}_TorsoPiv", None)
    torso_piv.location = (0, 0, 0.95)
    torso_piv.parent = root
    sc.collection.objects.link(torso_piv)

    make_part(sc, f"{name}_Torso", "cube", (0, 0, 0.34), (0.28, 0.17, 0.36), m_jacket, ink, torso_piv, outline_t=0.02)
    # Shirt / chest stripe
    make_part(sc, f"{name}_Shirt", "cube", (0, -0.16, 0.36), (0.09, 0.03, 0.30), m_shoe, None, torso_piv)

    # Head pivot
    head_piv = bpy.data.objects.new(f"{name}_HeadPiv", None)
    head_piv.location = (0, 0, 0.78)
    head_piv.parent = torso_piv
    sc.collection.objects.link(head_piv)

    make_part(sc, f"{name}_Head", "sphere", (0, 0, 0.20), (0.21, 0.21, 0.24), m_skin, ink, head_piv, outline_t=0.018)
    # Sunglasses
    make_part(sc, f"{name}_Shades", "cube", (0, -0.19, 0.22), (0.18, 0.05, 0.055), m_shades, ink, head_piv, outline_t=0.01)
    if has_cap:
        m_cap = toon_mat(f"{name}_Cap", (0.90, 0.86, 0.76))
        make_part(sc, f"{name}_CapDome", "sphere", (0, 0.02, 0.34), (0.22, 0.23, 0.14), m_cap, ink, head_piv)
        make_part(sc, f"{name}_CapBrim", "cube", (0, -0.22, 0.31), (0.18, 0.14, 0.02), m_cap, ink, head_piv, rot=(0.15, 0, 0))
    else:
        # Curly hair puffs
        for dx, dy, dz, r in ((0, 0.02, 0.39, 0.19), (-0.12, 0.04, 0.35, 0.13), (0.12, 0.04, 0.35, 0.13), (0, 0.14, 0.30, 0.15)):
            make_part(sc, f"{name}_Hair_{dx}", "sphere", (dx, dy, dz), (r, r, r), m_hair, ink, head_piv)

    # Arms
    arms = {}
    for side, sx in (("L", -0.34), ("R", 0.34)):
        arm_piv = bpy.data.objects.new(f"{name}_Arm_{side}", None)
        arm_piv.location = (sx, 0, 0.62)
        arm_piv.parent = torso_piv
        sc.collection.objects.link(arm_piv)
        make_part(sc, f"{name}_Upper_{side}", "cyl", (0, 0, -0.18), (0.09, 0.09, 0.20), m_sleeve, ink, arm_piv)
        fore_piv = bpy.data.objects.new(f"{name}_Fore_{side}", None)
        fore_piv.location = (0, 0, -0.36)
        fore_piv.parent = arm_piv
        sc.collection.objects.link(fore_piv)
        make_part(sc, f"{name}_Lower_{side}", "cyl", (0, 0, -0.16), (0.08, 0.08, 0.18), m_sleeve, ink, fore_piv)
        make_part(sc, f"{name}_Hand_{side}", "sphere", (0, 0, -0.35), (0.08, 0.08, 0.08), m_skin, ink, fore_piv)
        arms[side] = (arm_piv, fore_piv)

    return {"root": root, "torso": torso_piv, "head": head_piv, "arms": arms}


def build_stage(sc, ink):
    # Dark glossy Vegas floor
    m_floor = bpy.data.materials.new("Floor")
    m_floor.use_nodes = True
    b = m_floor.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.02, 0.04, 1)
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.15
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    bpy.context.active_object.data.materials.append(m_floor)

    # Neon Vegas arches & blocks
    m_cyan = toon_mat("NeonCyan", (0.05, 0.85, 1.0), emission=6.0)
    m_pink = toon_mat("NeonPink", (1.0, 0.12, 0.55), emission=6.0)
    m_gold = toon_mat("NeonGold", (1.0, 0.72, 0.12), emission=5.0)
    m_bldg = toon_mat("Bldg", (0.08, 0.09, 0.16))

    for i, y in enumerate((3.5, 7.0, 10.5, 14.0)):
        col = m_cyan if i % 2 == 0 else m_pink
        bpy.ops.mesh.primitive_torus_add(major_radius=3.6 + i * 0.4, minor_radius=0.07, location=(0, y, 1.5), rotation=(math.pi / 2, 0, 0))
        bpy.context.active_object.data.materials.append(col)

    # Stylized buildings + 3D "COLDEST" marquee sign behind
    for x, y, h, w in ((-5.5, 8.0, 6.0, 2.2), (5.5, 8.5, 7.2, 2.4), (-7.5, 13.0, 9.0, 3.0), (7.5, 13.0, 8.5, 3.0)):
        make_part(sc, f"Bldg_{x}", "cube", (x, y, h / 2), (w / 2, w / 2, h / 2), m_bldg, ink, outline_t=0.03)

    # 3D Text "COLDEST" floating behind
    bpy.ops.object.text_add(location=(0, 4.5, 3.1), rotation=(math.pi / 2, 0, 0))
    txt = bpy.context.active_object
    txt.data.body = "COLDEST"
    txt.data.align_x = "CENTER"
    txt.data.extrude = 0.18
    txt.data.bevel_depth = 0.03
    txt.scale = (1.15, 1.15, 1.15)
    txt.data.materials.append(m_gold)
    add_outline(txt, ink, 0.025)
    return txt


def animate(chars, txt, cam, frames, fps, bpm=140.0):
    beat_s = 60.0 / bpm
    for f in range(1, frames + 1):
        t = (f - 1) / fps
        ph = (t / beat_s) * 2 * math.pi  # 1 cycle per beat
        half_ph = ph * 0.5

        for idx, ch in enumerate(chars):
            p = ph + idx * 0.35
            bounce = abs(math.sin(p * 0.5))
            # Root hop/groove
            ch["root"].location.z = 0.05 * bounce
            ch["root"].scale = (1.0 + 0.03 * (1 - bounce), 1.0 + 0.03 * (1 - bounce), 1.0 - 0.03 * (1 - bounce))
            ch["root"].keyframe_insert("location", frame=f)
            ch["root"].keyframe_insert("scale", frame=f)

            # Torso sway & lean
            ch["torso"].rotation_euler = (0.08 * math.sin(p), 0.12 * math.sin(half_ph), 0.10 * math.cos(half_ph))
            ch["torso"].keyframe_insert("rotation_euler", frame=f)

            # Head nod on every beat
            ch["head"].rotation_euler = (0.22 * math.sin(p), 0.08 * math.sin(half_ph), 0.15 * math.cos(half_ph))
            ch["head"].keyframe_insert("rotation_euler", frame=f)

            # Expressive cartoon arms (pointing / hyping)
            l_arm, l_fore = ch["arms"]["L"]
            r_arm, r_fore = ch["arms"]["R"]
            l_arm.rotation_euler = (0.7 + 0.55 * math.sin(p), 0.15, 0.25 + 0.15 * math.sin(half_ph))
            l_fore.rotation_euler = (-1.1 + 0.35 * math.cos(p), 0, 0)
            r_arm.rotation_euler = (0.9 + 0.65 * math.cos(p), -0.15, -0.25 - 0.15 * math.cos(half_ph))
            r_fore.rotation_euler = (-1.2 + 0.4 * math.sin(p), 0, 0)
            for ob in (l_arm, l_fore, r_arm, r_fore):
                ob.keyframe_insert("rotation_euler", frame=f)

        # Floating COLDEST text pulse
        txt.scale = tuple(1.15 + 0.08 * abs(math.sin(ph * 0.5)) for _ in range(3))
        txt.keyframe_insert("scale", frame=f)

        # Dynamic 3D camera orbit + push-in + subtle beat punch
        u = (f - 1) / max(1, frames - 1)
        ang = -0.38 + 0.76 * u  # sweep from left to right
        dist = 5.4 - 1.3 * u - 0.12 * abs(math.sin(ph * 0.5))
        cam.location = (dist * math.sin(ang), -dist * math.cos(ang), 1.35 + 0.35 * math.sin(u * math.pi))
        target = Vector((0.0, 0.2, 1.35))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.rotation_euler.rotate_axis("Z", 0.04 * math.sin(half_ph))
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)


def main():
    out_dir, frames, fps, w, h = sys.argv[sys.argv.index("--") + 1:]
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
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.03, 0.07, 1)
    sc.world = world

    # Lights
    for loc, energy, col in (((-3, -4, 4), 1200, (1.0, 0.88, 0.75)), ((4, -3, 3), 900, (0.2, 0.8, 1.0)), ((0, 3, 4), 1100, (1.0, 0.2, 0.6))):
        lt = bpy.data.lights.new("L", "AREA")
        lt.energy, lt.color, lt.size = energy, col, 3.0
        lo = bpy.data.objects.new("L", lt)
        lo.location = loc
        lo.rotation_euler = (-lo.location).to_track_quat("-Z", "Y").to_euler()
        sc.collection.objects.link(lo)

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 32
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    ink = outline_mat()
    txt = build_stage(sc, ink)
    donavan = build_character(sc, "Donavan", 0.68, (0.06, 0.06, 0.08), (0.90, 0.90, 0.92), (0.76, 0.73, 0.68), (0.52, 0.34, 0.22), True, ink)
    kalvin = build_character(sc, "Kalvin", -0.68, (0.62, 0.45, 0.24), (0.62, 0.45, 0.24), (0.48, 0.62, 0.78), (0.76, 0.56, 0.42), False, ink)

    animate([kalvin, donavan], txt, cam, frames, fps, bpm=140.0)

    sc.frame_start, sc.frame_end = 1, frames
    sc.render.filepath = os.path.join(out_dir, "frame_")
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
