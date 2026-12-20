# catch-up

**這件事還需要做嗎？** 回到原本的對話說「catch up」，或直接問「PR #42 還需要做嗎？」。技能會把最初的需求，跟 PR 目標 branch 最新的程式碼和測試比對。如果有多件任務符合描述，會先問你指的是哪一件。

## 範例

你不在時，隊友關閉了 PR。這代表問題已經解決了嗎？

```text
繼續｜原始問題：離線重試會重複建立訂單。
現況：PR #42 已關閉；main@71ab234 只修了連點送出。CI 未知。
阻礙：缺少重新連線後重送訂單的測試。
下一步：補一個斷線後重送同筆訂單的回歸測試。
```

**可結案**表示目標 branch 已滿足全部需求。摘要仍會提醒你保留本機獨有的工作，例如尚未 push 的 commit。**待確認**表示缺少關鍵證據，下一步會指出該查什麼。光憑 PR 已關閉或標題相似，無法判定問題已解決。

## 範圍與成本

- 預設一次只看一件任務；說「全部 catch up 一下」則改用下方的 sweep。「週一以來大家改了什麼？」適合查 Git 歷史；更新 branch 則另走 Git 工作流程。
- 會讀取本機 Git 狀態，並透過少量遠端查詢核對目標 SHA、相關 PR、CI 和必要檔案。離線時，快取的 refs 無法證明遠端現況。
- 不執行 fetch、不改檔、不跑測試、不留言、不關單，也不清理工作區。只建議下一步，不代為執行。無須搭配其他技能或背景服務。

## Sweep：一次掃過所有 session

開了一堆 agent pane 沒關，或一覺醒來忘了做到哪？問「我剛剛在做什麼？」。`scripts/sweep.py`（只用標準函式庫、唯讀）列出每個 checkout 以及指向它的東西：

- **正開著的**：Herdr agent、正在跑 agent 的 tmux pane、zellij session 名稱、任何 terminal 裡的 agent CLI process；
- **最近做過的**：各 agent 自己本機存的 session（Claude Code、Codex、OpenCode、Gemini CLI、Pi：cwd、branch、標題；prompt 內容只在加 `--prompts` 時讀）。其他 agent（Copilot、Cursor、Amp、Goose 等）在執行中時經由 Herdr、tmux 或 process 清單找到；`--agent-name` 可加任何 CLI 名稱；
- **意圖與 forge**：`dev` 任務、td issue、你的 GitHub PR 與 CI。

每列有暫定提示（`local-work`、`pr-open`、`agent-busy`、`likely-done`、`stale`）。agent 只對你可能要接著做的列跑單一任務檢查，每列回一行，再列出可以關掉的閒置 session。每個來源都是選配，輸出會說明找到哪些。

sweep 可以排程執行（cron、launchd、Herdr automations），見 `references/sweep.md`。

## 和 Theo 原版的差異

`01-project-memory` 群組中的 `catch-up` 是受 [Theo 的示範](https://www.youtube.com/watch?v=oOSVfJ3PUIs&t=574)啟發的獨立實作。和 [tstack 原版](https://github.com/t3dotgg/tstack/blob/main/skills/catch-up/SKILL.md)一樣，即使套用 diff 不會衝突，也會檢查 API 或設計變更是否已讓舊做法失效。不同的是，說「catch up」並不授權這個版本執行 rebase、push 或關單，下一步由你決定。

兩者擇一安裝：它們同名 `catch-up`、觸發詞也相同，同時安裝時 agent 無法判斷你要用哪一個。
