# living-architecture

在 repo 裡維護**一份架構模型**，從同一份模型產生多個 view，讓人和 agent 不必在每次
code 改動後重新從頭畫一次系統圖。適用任何單一 repo 或多 repo 系統：Web 服務、CLI、
資料管線 (data pipeline)、ML 系統、基礎設施 (infrastructure)。

模型用 [LikeC4](https://likec4.dev/) DSL 撰寫（固定 `likec4@1.61.1`）。對應到 code 的
element 帶有**來源錨點 (source anchor)** 與最後確認時的 commit，讓確定性的 audit
能指出改動後哪些地方需要重看；它無法判斷設計本身是否正確。

| 介面 | 回答的問題 |
|---|---|
| `assets/starter/` | 「最小的模型長怎樣？」（spec、model、overview、drill-down、dynamic flow、deployment） |
| `likec4 start` / `build` | 「能不能點進去看？」本機即時預覽或靜態網站 |
| `likec4 export markdown` | 「reviewer 不裝工具能在 GitHub 上看嗎？」產生 Mermaid README |
| `likec4 export json` / `mcp` | 「agent 能不能不重讀整個 codebase 就查到？」 |
| `likec4 diff` | 「這個提案新增/移除了什麼、影響哪些 view？」As-is / changes / to-be |
| `scripts/arch_audit.py` | 「哪些 element 指向已移動、消失或從未錨定的路徑？」 |

## 生命週期

1. **Bootstrap**（使用者要求時才做）：把 `assets/starter/` 複製到 `architecture/`，
   先建邊界與介面，替有 code 的 element 加錨點，未確認的加 tag（`#inferred`、`#unknown`）。
2. **Explore**：先讀模型，再只打開錨定的路徑。
3. **隨 code 一起改**：模型修改放在同一個 PR；規劃中的工作用 `#proposed` 或 `diff` block。
4. **Validate / publish**：`likec4 validate`、audit、build。
5. **Audit / reconcile**：重看 stale 的 element，只更新有變的部分，再把
   `checked_rev` 設成 audit 輸出的 `latest_rev`。

```bash
npx -y likec4@1.61.1 validate architecture
python3 skills/local/living-architecture/scripts/arch_audit.py --model architecture --expect 'services/*'
npx -y likec4@1.61.1 build architecture -o dist/architecture --use-hash-history --base /<repo>/architecture/
```

## 先知道的 gotchas

- 圖畫得出來不代表圖是對的：`validate` 檢查 DSL，audit 檢查錨點；兩者都不能證明 code 行為與圖一致。
- 在子路徑做靜態部署需要 `--use-hash-history` 與 `--base`，否則 GitHub Pages 上的深層連結會 404。
- 錨點要窄；錨在 repo 根目錄的 element 每個 commit 都會 stale。
- 預設私有：不要把私有系統的模型發佈到公開網站。

## Dogfood

本 repo 在 [`architecture/`](https://github.com/daviddwlee84/agent-skills/tree/main/architecture)
為自己建模；見 [架構模型](../reference/architecture.md) 與
[線上 viewer](https://daviddwlee84.github.io/agent-skills/architecture/)。

## 延伸閱讀

- [Source](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/living-architecture)
- [`superproject-workspace`](superproject-workspace.md)：同一安裝群組（`07-workspace-architecture`）；它的 repo map 與 pinned gitlink 是多 repo 模型的輸入。
- [`project-knowledge-harness`](project-knowledge-harness.md)：模型連結到的 ADR、backlog、pitfalls。
