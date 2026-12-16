---
name: triposr-3d
description: Local Apple-Silicon image-to-3D pipeline using stylized character portraits, Apple Vision segmentation, TripoSR (.glb without xatlas seam cracks), and Blender SMOOTH + BLENDER_EEVEE rendering. Use instead of paid cloud 3D APIs when generating 3D heads, busts, or characters from shoot photos.
license: MIT
metadata:
  author: kalvinspikes-dot / Vibe Maker
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: TripoSR, image to 3D, 3D head, 3D character, glb, cartoon 3D
  related-skills: blender-director, character-artist, cartoon-style, music-video-3d
---

# TripoSR Local Image-to-3D Pipeline

Generate clean, crack-free `.glb` 3D heads and character busts from photos on Apple Silicon without paid cloud APIs.

## Why This Pipeline
1. **Stylize raw flash photos first** into clean, studio-lit 3D game/cartoon renders on a solid `#808080` gray background—raw camera flash and skin pores cause bumpy marching-cubes artifacts.
2. **Pre-cut with Apple Vision** (`--no-remove-bg` in `TripoSR`) instead of running `bria-rmbg` in RAM alongside `TripoSR` (prevents 16 GB OOM `SIGKILL 137`).
3. **Export seamless `.glb` vertex colors** (`--mc-resolution 256 --model-save-format glb`) and **skip `--bake-texture`** (`xatlas` UV unwrapping on marching-cubes meshes creates speckled seam cracks).
4. **Smooth in Blender** (`SMOOTH` modifier `factor=0.5, iterations=4` + `shade_smooth`).

## Orientation Fix in Blender
`TripoSR` `.glb` files import rotated relative to Blender's `-Y` camera forward / `+Z` up. Normalize every imported head/bust with:

```python
wrap.rotation_mode = "QUATERNION"
wrap.rotation_quaternion = (
    Matrix.Rotation(math.pi, 3, "Y")
    @ Euler((math.pi / 2.0, -math.pi / 2.0, 0.0), "YXZ").to_matrix()
).to_quaternion()
```

## Working Example
See `examples/coldest_3d/models/` (`kalvin_game.glb`, `donavan_game.glb`, `kalvin_cartoon.glb`, `donavan_cartoon.glb`) and `examples/coldest_3d/head_3d_angles.py`.
