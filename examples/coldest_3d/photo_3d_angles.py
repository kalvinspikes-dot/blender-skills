"""Blender 5.3.1 headless script: 3D parallax camera angles built from real shoot photos
(Apple Vision person cutout on foreground plane + inpainted background plane + 3D camera moves).

Run:
  blender -b --factory-startup --python photo_3d_angles.py -- /tmp/photo3d /tmp/photo3d_frames 25 1280 720
"""
import math
import os
import sys

import bpy
from mathutils import Vector


def make_image_plane(sc, name, img_path, y_depth, dist=5.0, alpha=False, scale_boost=1.0):
    img = bpy.data.images.load(img_path)
    # Frustum height at distance (dist + y_depth) for 35mm lens on 36mm sensor -> fov_h = 2*atan(18/35)
    # Easier: use exact 16:9 ratio matching camera sensor_width=36, lens=36 -> half_w = (dist + y_depth) * 0.5
    d = dist + y_depth
    half_w = d * 0.5 * scale_boost
    half_h = half_w * (9.0 / 16.0)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, y_depth, 0), rotation=(math.pi / 2, 0, 0))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (2 * half_w, 2 * half_h, 1.0)

    mat = bpy.data.materials.new(f"{name}_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "EXTEND"

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])

    if alpha:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(em.outputs["Emission"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs["Emission"], out.inputs["Surface"])

    obj.data.materials.append(mat)
    return obj


def ease(u):
    return u * u * (3 - 2 * u)


def render_clip(src_dir, name, mode, out_dir, start_idx, n_frames, fps, w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.fps = fps
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "Standard"

    dist = 5.0
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 36.0
    cam_d.sensor_width = 36.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = dist
    cam_d.dof.aperture_fstop = 4.0
    cam = bpy.data.objects.new("Cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam

    make_image_plane(sc, f"{name}_BG", os.path.join(src_dir, f"{name}_bg.png"), y_depth=2.8, dist=dist, alpha=False, scale_boost=1.28)
    make_image_plane(sc, f"{name}_FG", os.path.join(src_dir, f"{name}_fg.png"), y_depth=0.0, dist=dist, alpha=True, scale_boost=1.06)

    for i in range(n_frames):
        u = ease(i / max(1, n_frames - 1))
        t = i / fps
        beat_pulse = 0.04 * abs(math.sin(t * math.pi * (140.0 / 60.0)))

        if mode == "orbit":
            ang = -0.14 + 0.28 * u
            r = dist - 0.55 * u - beat_pulse
            cam.location = (r * math.sin(ang), -r * math.cos(ang), 0.12 - 0.18 * u)
            target = Vector((0.0, 0.2, 0.02))
            roll = -0.04 + 0.08 * u
        elif mode == "low_push":
            ang = 0.10 - 0.16 * u
            r = dist - 0.75 * u - beat_pulse
            cam.location = (r * math.sin(ang), -r * math.cos(ang), -0.45 + 0.55 * u)
            target = Vector((0.0, 0.2, 0.05))
            roll = 0.06 * (1 - u)
        else:  # whip_arc
            ang = 0.16 * math.cos(u * math.pi)
            r = dist - 0.45 * math.sin(u * math.pi) - beat_pulse
            cam.location = (r * math.sin(ang), -r * math.cos(ang), 0.18 * math.sin(u * math.pi))
            target = Vector((0.0, 0.2, 0.0))
            roll = 0.05 * math.sin(u * math.pi)

        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.rotation_euler.rotate_axis("Z", roll)
        sc.render.filepath = os.path.join(out_dir, f"frame_{start_idx + i:04d}.png")
        bpy.ops.render.render(write_still=True)


def main():
    src_dir, out_dir, fps, w, h = sys.argv[sys.argv.index("--") + 1:]
    fps, w, h = int(fps), int(w), int(h)
    os.makedirs(out_dir, exist_ok=True)
    clips = [("IMG_9401", "orbit"), ("IMG_9375", "low_push"), ("IMG_9371", "whip_arc")]
    idx = 1
    for name, mode in clips:
        render_clip(src_dir, name, mode, out_dir, idx, 50, fps, w, h)
        idx += 50


if __name__ == "__main__":
    main()
