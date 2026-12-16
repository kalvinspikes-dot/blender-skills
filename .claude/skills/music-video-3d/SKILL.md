---
name: music-video-3d
description: Beat-synced headless Blender 5.3.1 (BLENDER_EEVEE) workflow for music videos: neon stages, 3D typography, animated bodies with imported .glb heads, multi-angle camera paths (3/4, low-angle hero, 90-deg whip, 360 spin), and 2.5D foreground/background photo parallax.
license: MIT
metadata:
  author: kalvinspikes-dot / Vibe Maker
  version: "1.0.0"
  domain: blender
  role: specialist
  triggers: music video, beat sync, BLENDER_EEVEE, headless blender, 3D stage, camera orbit
  related-skills: blender-director, triposr-3d, camera-cinematography, vfx-fx
---

# Music Video 3D (Headless Blender 5.3.1)

Drive Blender 5.3.1 headlessly via `blender -b --factory-startup --python <script.py> -- <args>` with `BLENDER_EEVEE` (~0.7–1.0s/frame on Apple Silicon).

## Core Patterns
1. **Beat-Synced Animation (`bpm`):** Drive root bounce, torso sway, head nod, and 3D text scale from `ph = (t / (60.0 / bpm)) * 2 * math.pi`.
2. **Multi-Angle Camera Showcase:** Cut between `3/4 left`, `3/4 right`, `low-angle hero tilt-up`, `90° side-to-front whip`, and `360° spin push-in` (`examples/coldest_3d/head_3d_angles.py`).
3. **Full 3D Stage + Imported `.glb` Heads:** Attach `TripoSR` `.glb` heads onto articulated character pivots inside a glossy neon stage with `COLDEST`-style 3D extruded text (`examples/coldest_3d/cartoon_game_scene.py`).
4. **2.5D Photo Parallax:** Separate foreground person mask (`subject.refine` + `doodle.segment`) from an inpainted background plane in 3D space with DOF and camera arc (`examples/coldest_3d/photo_3d_angles.py`).

## Render & Mux
```bash
blender -b --factory-startup --python examples/coldest_3d/head_3d_angles.py -- \
  examples/coldest_3d/models /tmp/out_frames 150 25 1280 720
ffmpeg -y -framerate 25 -i /tmp/out_frames/frame_%04d.png -i song.mp3 \
  -c:v libx264 -preset fast -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest out.mp4
```
