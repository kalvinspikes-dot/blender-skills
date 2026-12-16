# Blender Skills Project

Blender Skills Pack for Cursor and Claude Code with Blender MCP integration.

## Project Structure

```
.claude-plugin/          # plugin.json + marketplace.json
.claude/skills/          # 95 specialist skills + shared references
.cursor/mcp.json         # Blender MCP (Cursor)
.mcp.json                # Blender MCP (Claude Code)
docs/BLENDER_MCP_SETUP.md
```

## Agent Instructions

1. For Blender asset tasks, read **blender-director** first for complex work
2. **If user attaches a reference image:** read `references/reference-image-match.md` and complete Reference Analysis before execution
3. **Execution mode (MCP or Headless CLI):** If Blender MCP is connected, execute via MCP; if Blender MCP is not running, execute headlessly with `blender -b --factory-startup --python <script.py> -- <args>` (`BLENDER_EEVEE` on Blender 5.3+)
4. **Local Image-to-3D:** Use **triposr-3d** (stylized studio portrait -> Apple Vision cut -> `TripoSR --no-remove-bg --mc-resolution 256` `.glb` -> Blender `SMOOTH`) instead of paid cloud APIs
5. **Music Video 3D:** Use **music-video-3d** for beat-synced stages, multi-angle head/character showcases, and `examples/coldest_3d/` templates
6. Follow universal pipeline in `references/asset-pipeline.md`
7. Validate before export using `references/validation-checklist.md`
8. Use naming conventions from `references/naming-conventions.md`

## MCP Setup

Blender must be running with the BlenderMCP addon connected. See `docs/BLENDER_MCP_SETUP.md`.

## Key Files

- `QUICKSTART.md` — Installation
- `SKILLS_GUIDE.md` — Decision trees and workflows
- `README.md` — Overview
