# forge-native-dev

!!! note "Terminology rule (zh-TW pages)"
    技術名詞首次出現以「中文 (English original)」格式呈現。**不自創翻譯**——若無
    公認譯名直接保留英文（如 `worktree`、`backlog`）。代碼、API 名、CLI flag、
    套件名、檔名一律不翻。

一套大小適中的 GitHub/GitLab 工作流：用 Issues 當共用 backlog、用 PR 當 review
關卡、每個被追蹤的 issue 一個 worktree。它從 scope gate 開始，所以小修正或同一個
session 內做完的實驗不需要開 ticket；一旦確定要開，它也規定 issue body 該寫什麼。

| Surface | 回答的問題 |
|---|---|
| `SKILL.md` 的 scope gate | 「這件事到底需不需要 Issue 或 Discussion？」 |
| `references/issue-content.md` | 「issue body 該寫什麼、不該寫什麼？」 |
| `references/issue-driven-workflow.md` | 「為什麼用 Issues 而不是 local 的 `TODO.md`？」 |
| `references/coexistence.md` | 「同時裝了 `git-workflow`／`project-knowledge-harness`／superproject，聽誰的？」 |
| `references/agent-patterns.md` | 「怎麼讓 agent 從 issue 開始工作？」 |
| `references/forge-abstraction.md` | 「`gh` 指令對應哪個 `glab` 指令？」 |
| `scripts/forge-worktree.sh` | Issue → worktree → PR 的生命週期。 |
| `scripts/forge-cleanup.sh` | 清掉 PR 已 merge 的 branch 與 worktree。 |
| `scripts/forge-status.sh` | 一眼看完 issue、branch、PR 的狀態。 |

## 何時觸發

- 「開 issue」／"open an issue"／「先追蹤起來之後做」（先過 scope gate）。
- 「幫我開 PR」／"open a PR"。
- 「清理 branch」／「哪些 branch 做完了？」。
- 幫專案建立 issue-driven 的開發流程，或設定 agent 從 issue 接工作。

範圍明確的實驗、小修正、在對話裡就做完的研究不會觸發，這些留在 local。

## 為什麼用 Issues 而不是 repo 內的 backlog

repo 內的 `TODO.md` + `backlog/` 讓單一 clone 離線就有全部 context。這對個人專案
是優點，其他情境則是缺點：

- **多台機器或多人。** issue 不用 pull 就到處看得到，也不會在兩個 clone 之間分歧。
- **Review。** 連結到 issue 的 PR 就是現成的 review 關卡。
- **可丟棄的 worktree。** branch push 上去、PR 開好之後，local 的 branch 與
  worktree 可以放心刪掉。這在 [superproject](superproject-workspace.md) 裡最有感，
  因為工作分散在很多子 repo。

`pitfalls/` 與 `backlog/` 的調查筆記在這套流程下仍留在 repo 裡：它們跟著 git 走，
也能 grep。

## issue body 只記錄事實

issue 之後會被當成工作的輸入來讀，讀的常常是 agent。開 issue 當下寫進去、還沒有
人驗證過的做法，讀起來就像需求，到實作時只會干擾。

- 寫觀察到的事：verbatim 的錯誤訊息、重現方式、誰受影響、證據連結。沒確認的事
  標成 "not confirmed"。
- 不寫 proposed solution、implementation plan、要改哪些檔案、未驗證的 root
  cause。只有做法已經被決定時才寫，並寫成 constraint 且註明是誰定的。
- 用可觀察的結果描述「做完」長什麼樣子，不寫步驟。
- 控制在一個畫面內，長篇研究用連結。
- 值得保留的未驗證想法，另發一則以 `Unverified:` 開頭的 comment。
- 新發現寫 comment；triage 時不重寫 body。
- 關閉時附一行理由。

內附的 issue template 也照這個原則：feature template 是 **Problem / Evidence /
Done when**，沒有 "Proposed Solution" 區塊。完整規則與範例見
[`references/issue-content.md`](https://github.com/daviddwlee84/agent-skills/blob/main/skills/local/forge-native-dev/references/issue-content.md)。

## 生命週期

```bash
# 一次性設定：label、issue template、git config、agent guidance 區塊
bash scripts/forge-init.sh --target /path/to/project

# 被追蹤的工作
bash scripts/forge-worktree.sh start 42      # branch + .worktrees/issue-42
bash scripts/forge-worktree.sh finish 42     # push + 開 PR（"Closes #42"）
bash scripts/forge-cleanup.sh                # merge 之後
```

預設合併策略是 squash and merge：一個邏輯變更對應 `main` 上的一個 commit。

## 在 superproject 裡

issue 與 PR 屬於各子 repo 自己的 forge。跨 repo 的 issue 開在「主要變更落地、
owner 要做決定」的那個子 repo，其他子 repo 的相關 issue 用連結指過去。開在
superproject 的 issue 只用於外層內容，或不屬於任何單一子 repo 的協調。

## Gotchas（陷阱）

- `forge-init.sh` 會跳過已存在的 issue template。較早 init 的專案會保留舊
  template，要用 `--force` 重跑才會更新。
- `forge-issue.sh create` 不會套用 template；`--body` 給什麼就用什麼。
- squash-merge 會讓來源 branch 變成孤兒，`git branch --merged` 找不到它。
  `forge-cleanup.sh` 改看 PR 狀態。

## 另見

- [`git-workflow`](git-workflow.md) —— commit、branch、release 的慣例。
- [`superproject-workspace`](superproject-workspace.md) —— 多 repo 工作區。
- [`project-knowledge-harness`](project-knowledge-harness.md) —— backlog 的
  local-first 替代方案，也是 `backlog/` 與 `pitfalls/` 的來源。
- [`SKILL.md`](https://github.com/daviddwlee84/agent-skills/blob/main/skills/local/forge-native-dev/SKILL.md)
