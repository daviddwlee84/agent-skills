---
name: Sweet Home 3D MCP plugin
slug: sweethome3d-mcp-server
upstream_url: https://github.com/grimashevich/sweethome3d-mcp-server
transport: HTTP
auth: None by default (optional token mode)
hosting: Local (plugin inside Sweet Home 3D, 127.0.0.1:9877)
domain: home-renovation (no hub yet)
status: evaluated
license: GPL-2.0
last_verified: 2026-12-15
---

# Sweet Home 3D MCP plugin

## TL;DR

This plugin runs a Streamable-HTTP MCP server inside the open-source
interior design app Sweet Home 3D, at `http://127.0.0.1:9877/mcp`, so an
agent can build walls, rooms, openings and furniture, render photos, and
export SVG plans. The
[`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec)
workflow uses it as the default **read-only 3D viewer** generated from the
YAML spec.

## Tools / capabilities

README v1.2.0: 46 commands in 14 categories.

| Category | Examples |
|---|---|
| Scene | `get_state`, clear or inspect the scene |
| Walls / Rooms | `create_wall`, `create_walls`, room polygons |
| Furniture | `place_furniture`, modify, catalog search |
| Doors & Windows | place catalog doors and windows in walls |
| 3D Shapes | `generate_shape`: exact parametric boxes (cabinets from YAML) |
| Textures & Appearance | colours and textures for walls, floors, and objects |
| Annotations | dimension lines, labels |
| Camera / Rendering & Export | camera placement, `render_photo`, `export_svg` |
| Multi-level | levels / floors |
| Save / Load, Checkpoints, Batch | `save_home`, `load_home`, `checkpoint`, `batch_commands` |

## Auth & install

Install the Sweet Home 3D 7.x **Homebrew / official build**. The Mac App
Store build is sandboxed and cannot open the port. Then install the plugin:
download `sh3d-mcp-plugin-<version>.sh3p` from the upstream Releases, and
either double-click it on macOS or copy it to the plugins folder
(`~/Library/Application Support/eTeks/Sweet Home 3D/plugins/` on macOS,
`~/.eteks/sweethome3d/plugins/` on Linux).

### Claude Code

```bash
claude mcp add --transport http sweethome3d http://127.0.0.1:9877/mcp
```

### Claude Desktop

Claude Desktop ignores `"type": "http"` entries, so bridge with `mcp-remote`
as the upstream README describes (`npx -y mcp-remote@<pinned> http://127.0.0.1:9877/mcp`).

### Codex

```toml
[mcp_servers.sweethome3d]
url = "http://127.0.0.1:9877/mcp"
```

## When to use it

- Spatial feel and walkthroughs of a layout already defined in a spec.
- Generating renders and camera views for a contractor package.
- Quick exploratory placement, as long as the result is written back to the spec.

## When NOT to use it

- As the source of truth: a sync from the spec rebuilds the scene and overwrites manual edits.
- For opening directions: there is no door-swing parameter, so the 2D elevations are authoritative.
- For photoreal material studies: use Blender (see [MCP for Blender](blender-mcp.md)).
- On shared machines with token auth left off: any local process can drive the app and write files.

## Related skills in this repo

- [`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec): methodology, including the `references/3d-backends.md` setup and gotchas.

## Upstream sources

- [grimashevich/sweethome3d-mcp-server](https://github.com/grimashevich/sweethome3d-mcp-server): README, releases.
- [Sweet Home 3D](https://www.sweethome3d.com/): the host app.
