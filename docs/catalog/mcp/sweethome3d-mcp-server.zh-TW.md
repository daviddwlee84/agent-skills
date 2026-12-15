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

!!! note "Terminology rule (zh-TW pages)"
    技術名詞首次出現以「中文 (English original)」格式呈現，例：依賴注入
    (dependency injection)。**不自創翻譯**——若無公認譯名直接保留英文
    （如 `embedding`、`tokenizer`）。代碼、API 名、CLI flag、套件名、檔名一律不翻。

## TL;DR

在開源室內設計軟體 Sweet Home 3D 內嵌一個 Streamable-HTTP MCP server（`http://127.0.0.1:9877/mcp`），讓 agent 可以建立牆、房間、門窗、家具，渲染照片 (render) 並匯出 SVG 平面圖。[`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec) 工作流把它當作由 YAML spec 生成的預設**唯讀 3D 檢視器 (viewer)**。

## Tools / capabilities

README v1.2.0：14 類共 46 個指令。

| 類別 | 範例 |
|---|---|
| Scene | `get_state`、清空／檢視場景 |
| Walls / Rooms | `create_wall`、`create_walls`、房間多邊形 |
| Furniture | `place_furniture`、修改、型錄搜尋 |
| Doors & Windows | 在牆上放型錄門窗 |
| 3D Shapes | `generate_shape`：精確的參數化方塊（由 YAML 生成櫃體） |
| Textures & Appearance | 牆、地板、物件的顏色與材質 |
| Annotations | 尺寸線、標籤 |
| Camera / Rendering & Export | 相機、`render_photo`、`export_svg` |
| Multi-level | 樓層 |
| Save / Load、Checkpoints、Batch | `save_home`、`load_home`、`checkpoint`、`batch_commands` |

## Auth & install

使用 **Homebrew／官網版** Sweet Home 3D 7.x（Mac App Store 版有沙盒 (sandbox) 限制，無法開 port）。到 upstream Releases 下載 `sh3d-mcp-plugin-<version>.sh3p`，macOS 雙擊安裝，或複製到 plugins 資料夾（macOS：`~/Library/Application Support/eTeks/Sweet Home 3D/plugins/`；Linux：`~/.eteks/sweethome3d/plugins/`）。

### Claude Code

```bash
claude mcp add --transport http sweethome3d http://127.0.0.1:9877/mcp
```

### Claude Desktop

Claude Desktop 會忽略 `"type": "http"`，需依 upstream README 用 `mcp-remote` 橋接（`npx -y mcp-remote@<pinned> http://127.0.0.1:9877/mcp`）。

### Codex

```toml
[mcp_servers.sweethome3d]
url = "http://127.0.0.1:9877/mcp"
```

## When to use it

- 對已寫進 spec 的格局做空間感檢視與巡覽 (walkthrough)。
- 為裝修溝通包產生渲染圖與視角。
- 快速試擺放，但結果要寫回 spec。

## When NOT to use it

- 當作唯一真實來源：從 spec sync 會重建場景、覆蓋手動修改。
- 判斷開門方向：沒有門扇開向參數，以 2D 立面圖為準。
- 擬真材質研究：改用 Blender（見 [MCP for Blender](blender-mcp.md)）。
- token 驗證保持關閉時，不要在共用電腦上使用：本機任何程式都能操控並寫檔。

## Related skills in this repo

- [`interior-renovation-spec`](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/interior-renovation-spec)：方法論，包含 `references/3d-backends.md` 的設定與 gotchas。

## Upstream sources

- [grimashevich/sweethome3d-mcp-server](https://github.com/grimashevich/sweethome3d-mcp-server)：README、releases。
- [Sweet Home 3D](https://www.sweethome3d.com/)：主程式。
