# private-context-hub

把 private、長期、多人專案散落各處的 context 集中在 **agent 會先查、再問人的地方**：哪台機器是哪台、誰負責什麼、上週會議決定了什麼、某個事實現在還成立還是已經被取代。

適合 private、多人、持續數月以上的專案。個人或短期專案只用 `project-knowledge-harness` 就夠了。

| 介面 | 回答的問題 |
|---|---|
| `context/` catalog（entities、relations、observations、evidence＋`schema.json`） | 「我們對 X 知道什麼、從何時起、根據什麼？」 |
| `scripts/context_catalog.py` | `init`、`search`、`show --depth`、`validate`、`stats`、`intake`（離線、由 schema 決定詞彙） |
| `scripts/check_private.py` | 「這個 repo 是 private 嗎？」public 直接拒絕（exit 3） |
| `references/source-intake.md` | 「chat thread、會議、ticket 怎麼接進來？」pointer＋決策 |
| `references/meetings-plaud.md` | 「Plaud／Plaud-Companion 的摘要怎麼變成記錄？」 |
| `references/machines.md` | 「這台在我筆電上叫 `gpu`，在 CI 上叫 `acme-gpu`，到底是哪台？」 |
| `references/chat-retrieval.md` | 「怎麼在上面加 Discord／Slack bot 又不外洩？」 |

## 模型

- **Entity** 有 stable ID（`machine.gpu-box`）與 aliases；名稱比對不分大小寫與全半形，也包含 schema 指定的 property，例如各台機器上的 SSH alias、Tailscale 名稱、Longarm worker 名稱。
- **Relation** 是有型別的邊，合法端點由 schema 宣告。
- **Observation** 是有日期的陳述，狀態為 `confirmed`、`reported`（有人這麼說）或 `hypothesis`（推論）。衝突的證據都保留；`superseded_by` 只能用在同 topic、同 subjects 的明確替代。
- **Evidence** 是有範圍的快照或 pointer（`chat`、`meeting`、`tracker`、`transcript`、`file`、`command`、`user`、`web`）。逐字稿與 chat 匯出留在原系統。

```bash
python3 skills/local/private-context-hub/scripts/check_private.py
uv run --script skills/local/private-context-hub/scripts/context_catalog.py init
uv run --script skills/local/private-context-hub/scripts/context_catalog.py show gpu --depth 2
uv run --script skills/local/private-context-hub/scripts/context_catalog.py intake summary.md \
  --source meeting:plaud-companion/<id> --subject project.billing --topic billing-release
```

## 先知道的 gotchas

- 只用於 private repo；fork 成 public 就等於 public。
- 有日期的 observation 不是 live check：動手前用 `ssh -G`、`tailscale status`、正在跑的系統或 tracker 確認。
- 只存 credential reference，不存 secret；人以角色記錄，不記聯絡資料。
- 在 hub 上加 chat bot 需要分 tier，而且要在 server 端強制，不能只靠 prompt。

## 相關

companion skill 都是選配；hub 可以單獨運作，只會推薦它們。

- [`superproject-workspace`](superproject-workspace.md)、[`living-architecture`](living-architecture.md)：同一安裝群組（`07-workspace-architecture`）。
- [`project-knowledge-harness`](project-knowledge-harness.md) 管 TODO／backlog／pitfalls；[`agent-history-hygiene`](agent-history-hygiene.md) 管 transcript 與 plan；[`zensical-site-bootstrap`](zensical-site-bootstrap.md) 建文件站。
- Longarm／lazylongarm skill（由各自 CLI 安裝）用來在 catalog 描述的機器上跑工作。
