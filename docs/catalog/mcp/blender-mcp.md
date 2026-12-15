---
name: MCP for Blender (blender-mcp)
slug: blender-mcp
upstream_url: https://github.com/ahujasid/blender-mcp
transport: stdio
auth: None (addon socket on localhost:9876, unauthenticated)
hosting: Local (Blender addon + uvx server)
domain: home-renovation (no hub yet)
status: wishlist
license: GPL-3.0-or-later (≤ 2.3.4 MIT)
last_verified: 2026-12-15
---

# MCP for Blender (blender-mcp)

## TL;DR

MCP for Blender is a community Blender addon plus a stdio MCP server
(`uvx mcp-for-blender`) that lets an agent inspect the scene and run Python
inside Blender. For home renovation it is an **optional photoreal render
backend**: generate the room from the YAML spec, then light and texture it
in Cycles. It is not suited to deciding layout, because Blender has no
architectural semantics.

## Tools / capabilities

The README describes thirteen tools. The ones confirmed from the page:

| Tool | Purpose |
|---|---|
| `get_scene_info` | inspect the current scene |
| `execute_blender_code` | run arbitrary Python in Blender (geometry generation from a spec) |
| `look` | viewport capture for the agent |
| `generate_3d` / `generate_image` / `generate_video` | asset and media generation integrations |

## Auth & install

Requirements: Blender 3.0+, Python 3.10+, `uv`.

```bash
uvx mcp-for-blender install-addon      # or install addon.py via Blender → Add-ons
```

### Claude Code

```bash
claude mcp add blender uvx mcp-for-blender
```

### Claude Desktop / Cursor

```json
{"mcpServers": {"blender": {"command": "uvx", "args": ["mcp-for-blender"]}}}
```

## When to use it

- One or two hero renders per room, using real materials and daylight.
- Comparing worktop / front / floor material combinations.
- Free-form custom pieces that a parametric box model cannot express.

## When NOT to use it

- Deciding dimensions or layout: use the 2D drawings from the spec and Sweet Home 3D instead.
- Untrusted machines or networks: the AI can run any Python, and the addon socket has no auth or encryption. Set `BLENDER_MCP_SAFE_MODE=1` to review scripts before they run.
- As a second source of truth: regenerate a named collection from the spec on every run.

## Related skills in this repo

- [`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec): see `references/3d-backends.md`.
- [Sweet Home 3D MCP plugin](sweethome3d-mcp-server.md): the default viewer.

## Upstream sources

- [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp): README (now titled MCP for Blender).
