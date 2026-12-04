# 架構模型 (dogfood)

本 repo 用 [`living-architecture`](../skills/living-architecture.md) skill 描述自己：
LikeC4 模型放在 [`architecture/`](https://github.com/daviddwlee84/agent-skills/tree/main/architecture)。

- **[打開互動式 viewer](https://daviddwlee84.github.io/agent-skills/architecture/)**
  （由 `docs.yml` 與本站一起建置）：搜尋、drill-down、逐步播放流程。
- **[GitHub 上的 Mermaid 版本](https://github.com/daviddwlee84/agent-skills/blob/main/architecture/README.md)**：
  由 `likec4 export markdown` 產生，不需任何工具即可渲染。

## 建模內容

| View | 顯示 |
|---|---|
| Overview | 維護者、skill 使用者、本 repo、GitHub、上游 skill repo、`npx skills`、原生 marketplace |
| Inside the repo | Skills collection、upstream sync、publish gates、docs site、project memory |
| Skills collection | `local` / `owned` / `vendor` 與 `marketplace.json` 群組 |
| Upstream sync / Publish gates / Docs site | 各區塊的 script、manifest 與 workflow |
| Weekly vendor sync | 排程 `make sync` → gates → `chore/vendor-sync` PR 的流程 |
| Consumer installs skills | `npx skills add` 與 `claude plugin install <group>@…` 兩種安裝路徑 |
| Where things run | GitHub Actions job 與 GitHub Pages 提供的內容 |

每個 repo element 都帶 `metadata { source '<path>' }`，部分帶 `checked_rev`。
local skills 到 project memory 的關係標為 `#inferred`，以點線呈現。

## 本機指令

```bash
make architecture-serve      # 即時預覽 http://localhost:5173
make architecture-validate   # likec4 validate + 錨點 audit + README 是否最新
make architecture-build      # 靜態網站輸出到 site/architecture（Pages base path）
make architecture-readme     # 重新產生 architecture/README.md
```
