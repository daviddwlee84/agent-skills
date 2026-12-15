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

!!! note "Terminology rule (zh-TW pages)"
    技術名詞首次出現以「中文 (English original)」格式呈現，例：依賴注入
    (dependency injection)。**不自創翻譯**——若無公認譯名直接保留英文
    （如 `embedding`、`tokenizer`）。代碼、API 名、CLI flag、套件名、檔名一律不翻。

## TL;DR

社群開發的 Blender addon，加上一個 stdio MCP server（`uvx mcp-for-blender`），讓 agent 檢視場景並在 Blender 內執行 Python。在居家裝修裡它是**選配的擬真渲染後端**：先由 YAML spec 生成房間，再用 Cycles 打光、上材質。Blender 沒有建築語意 (architectural semantics)，所以不適合用來決定格局。

## Tools / capabilities

README 說有 13 個工具。頁面上可確認的有：

| Tool | 用途 |
|---|---|
| `get_scene_info` | 檢視目前場景 |
| `execute_blender_code` | 在 Blender 執行任意 Python（由 spec 生成幾何） |
| `look` | 擷取 viewport 給 agent 看 |
| `generate_3d` / `generate_image` / `generate_video` | 素材與媒體生成整合 |

## Auth & install

需求：Blender 3.0+、Python 3.10+、`uv`。

```bash
uvx mcp-for-blender install-addon      # 或在 Blender → Add-ons 安裝 addon.py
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

- 每個房間做一兩張擬真主視角圖（真實材質、日照）。
- 比較檯面、門板、地板的材質組合。
- 參數化方塊表達不了的自由造型家具。

## When NOT to use it

- 決定尺寸或格局：用 spec 產生的 2D 圖加上 Sweet Home 3D。
- 不受信任的機器或網路：AI 可以執行任意 Python，addon socket 也沒有驗證和加密。可設 `BLENDER_MCP_SAFE_MODE=1`，在腳本執行前逐一審核。
- 當成第二份真實來源：每次都要從 spec 重建一個具名 collection。

## Related skills in this repo

- [`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec)：見 `references/3d-backends.md`。
- [Sweet Home 3D MCP plugin](sweethome3d-mcp-server.md)：預設 viewer。

## Upstream sources

- [ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)：README（現名 MCP for Blender）。
