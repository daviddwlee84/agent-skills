# 3D backends

**Principle for every backend:** the YAML spec is the single source of
truth. A 3D tool is a downstream **viewer / renderer**. A sync clears the
scene and rebuilds it from the spec. Do not edit the design inside the 3D
tool. If you experiment there, write the result back into YAML before the
next sync.

Precise dimensions, front splits, hinge sides, and MEP heights live in
the **2D drawings** generated from the spec. 3D is for spatial feel,
sight lines, and materials.

## Which one?

| Need | Sweet Home 3D | Blender | FreeCAD / BIM |
|---|---|---|---|
| Walls, rooms, doors and windows as real objects | ✅ native | ❌ build yourself | ✅ native |
| Furniture catalog, walkthrough, plan export | ✅ | ⚠ assets, no plan semantics | ⚠ |
| Exact parametric cabinets from YAML | ✅ via `generate_shape` boxes | ✅ via Python | ✅ |
| Free-form custom pieces (curves, details) | ❌ | ✅ | ✅ (heavy) |
| Photoreal materials and lighting | ⚠ basic renderer | ✅ Cycles | ❌ |
| Effort for day-to-day home design | low | high | high |

**Recommendation:** decide layout and dimensions with 2D + Sweet Home 3D.
Use Blender optionally, for a few hero renders or a material and light study
of a finished room, built from the same YAML. FreeCAD/BIM is for
engineering-grade drawings, which is rarely worth it for a self-run renovation.

## Sweet Home 3D + MCP plugin (default)

Plugin: [`grimashevich/sweethome3d-mcp-server`](https://github.com/grimashevich/sweethome3d-mcp-server).
It embeds a Streamable-HTTP MCP server inside Sweet Home 3D at
`http://127.0.0.1:9877/mcp`, bound to localhost only. The 1.2.0 README lists
46 commands in 14 categories: scene, walls, rooms, furniture, doors and
windows, textures, 3D shapes, annotations and dimension lines, camera,
multi-level, rendering and SVG export, save and load, checkpoints, and batch.
The plugin is licensed GPL-2.0.

Setup (macOS):

```bash
brew install --cask sweet-home3d   # NOT the Mac App Store build — its sandbox blocks the port
# download sh3d-mcp-plugin-<version>.sh3p from the plugin's Releases, then double-click it
# or copy it to ~/Library/Application Support/eTeks/Sweet Home 3D/plugins/
```

On Linux the plugin folder is `~/.eteks/sweethome3d/plugins/`. Requirements
from the README: Sweet Home 3D 7.x and Java 8+ (bundled).

Client config:

```bash
claude mcp add --transport http sweethome3d http://127.0.0.1:9877/mcp
```

```json
{ "mcpServers": { "sweethome3d": { "type": "http", "url": "http://127.0.0.1:9877/mcp" } } }
```

```toml
# Codex config.toml
[mcp_servers.sweethome3d]
url = "http://127.0.0.1:9877/mcp"
```

Claude Desktop ignores `"type": "http"` entries. Bridge them with
`npx -y mcp-remote@<pinned> http://127.0.0.1:9877/mcp`, as described in the
plugin README.

Sync pattern used by the reference tooling:

1. Call `checkpoint`, then clear the scene.
2. Create walls, then doors and windows from catalog ids.
3. Build every cabinet part from `generate_shape` boxes: carcass, toe kick, each front, and worktop.
4. Place the cameras, then `render_photo` and `save_home`.

Gotchas:

- **Units and axes differ.** SH3D uses **cm** with **y pointing down**, while the spec uses mm with y up. Convert in exactly one place.
- **A sync wipes manual edits.** Take a checkpoint before each sync.
- **Door swing has no parameter.** Approximate it with `mirrored`, and treat the 2D elevation as authoritative for door and front opening direction. Hinge sides of cabinet fronts are not visible in 3D at all.
- **Catalog furniture has fixed sizes** (often 600 mm), so build cabinets as parametric boxes instead.
- **Simple box geometry assumes orthogonal walls.** Splayed walls need extra work.
- **Auth is off by default.** Any local process can drive SH3D and write files through the endpoint, so enable the token mode on shared machines.
- **Old files may not load.** Files saved by plugin ≤ 1.1.0, or by SH3D < 5.3, must be re-saved before `load_home` can read them.

Other projects exist that claim to edit `.sh3d` files without the app running
(for example `consultantstanleymn/sweethome3d-mcp`). They are unverified, so
evaluate one before relying on it.

## Blender + MCP (optional, for renders)

Plugin: [`ahujasid/blender-mcp`](https://github.com/ahujasid/blender-mcp),
now published as **MCP for Blender** (`mcp-for-blender`). It is a Blender addon
plus a stdio MCP server run via `uv`. The addon listens on a local TCP socket
(default `localhost:9876`). It requires Blender 3.0+, Python 3.10+, and `uv`.
Since 2.4.0 it is licensed GPL-3.0-or-later; earlier versions were MIT.

```bash
uvx mcp-for-blender install-addon          # or install addon.py via Blender → Add-ons
claude mcp add blender uvx mcp-for-blender
```

Fit for this workflow:

- Blender has **no architectural semantics**. Walls, openings, and cabinets must be generated from the spec with Python, which is easy for boxes and fine for custom pieces.
- Its strength is Cycles rendering: real materials (wood grain, stone, matte lacquer), daylight from the actual window orientation, and under-cabinet lighting.
- Use it for one or two hero shots per room, or to compare two worktop and front material combinations. It is not the place to decide dimensions.

Gotchas:

- **The AI can run arbitrary Python inside Blender**, through `execute_blender_code`. Save your work first. Set `BLENDER_MCP_SAFE_MODE=1` to review each script before it runs.
- **The addon socket has no authentication or encryption.** Keep it bound to localhost.
- **Keep the generator idempotent.** Delete and rebuild a named collection, just like the SH3D sync, so Blender never becomes a second source of truth.

## A higher-level wrapper (later)

Do not hand every raw SH3D or Blender tool to a chat assistant. In the long
run, a small project-specific MCP or CLI with verbs such as `get_room`,
`update_module`, `validate`, `render`, and `compare_variants` makes every
change go through YAML, then checks, then sync. That keeps the 3D scene and
the spec from drifting apart. It is optional; a Justfile plus a Python CLI is
enough to start.
