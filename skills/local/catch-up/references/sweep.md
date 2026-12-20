# Sweep reference

`scripts/sweep.py` is standard-library Python. It reads and never writes:
Git runs with `--no-optional-locks` and `GIT_NO_LAZY_FETCH=1`, and no command
fetches, switches, closes or sends anything.

## Where open work is found

Two layers answer different questions. Use both when available.

| Layer | Source | Answers | Command it reads |
|---|---|---|---|
| Open now | Herdr | agent panes, their status and cwd | `herdr agent list` |
| Open now | tmux | panes whose foreground command is an agent CLI | `tmux list-panes -a -F …` |
| Open now | zellij | session names only (pane cwd needs an attached client) | `zellij list-sessions --no-formatting` |
| Open now | processes | agent CLIs in any terminal, multiplexer or not | `ps`, then `/proc/<pid>/cwd` or `lsof -d cwd` |
| Recently worked | Claude Code | sessions with cwd, branch, title | `~/.claude/projects/*/*.jsonl` (or `$CLAUDE_CONFIG_DIR`) |
| Recently worked | Codex | sessions with cwd and branch | `~/.codex/sessions/YYYY/MM/DD/*.jsonl` (or `$CODEX_HOME`) |
| Recently worked | OpenCode | sessions with directory and title | `$XDG_DATA_HOME/opencode/opencode.db`, opened read-only |
| Recently worked | Gemini CLI | chats per project, keyed by `sha256(cwd)` | `~/.gemini/tmp/<hash>/chats/*.json` |
| Recently worked | Pi | sessions per project, keyed by the encoded path | `~/.pi/agent/sessions/--<path-with-dashes>--/*.jsonl` (or `$PI_CODING_AGENT_DIR`) |
| Intent | `dev` | tasks, state (hot/warm), next action | `dev ls --json` |
| Intent | td | in-progress and in-review issues per repo with `.todos/` | `td list --json` |
| Forge | GitHub | the user's PRs per branch, state and CI | `gh pr list --author @me` |
| Code | Git | checkouts and worktrees under `--root` | `git worktree list`, `git status --porcelain=v2` |

Agent session stores are read for metadata (cwd, branch, title, time). Prompt
text is read only with `--prompts`, truncated to 120 characters, and only for
the user's own report; never paste it elsewhere.

Stores keyed by a hash or encoding of the path cannot be reversed; the sweep
computes the key for every checkout it already found (and two parents) and
matches. Sessions whose cwd is not inside a repository (often `$HOME`) are
counted under `sessions_outside_git`.

**Every other agent** is found while it runs: through Herdr (which detects
agents itself), tmux panes and the process list. Names recognised in a command
line, also behind a `node`/`bun`/`python` launcher: claude, codex, opencode,
gemini, copilot, cursor-agent, pi, omp, grok, aider, amp, crush, qwen, kimi,
goose, droid, kiro-cli, auggie, cline, cn, antigravity. Add others with
`--agent-name <name>`. Add a history adapter (`HISTORY_DIRECT` for stores that
record cwd, `HISTORY_KEYED` for path-keyed ones) only from a store format you
have verified, with a test fixture.

Everything joins on the checkout's Git top level, so a Herdr pane in a
subdirectory, a Codex session and a `dev` task on the same worktree land on one
row. Agents whose cwd is outside any repository appear under
`agents_outside_git`; `dev` tasks whose checkout is gone under
`tasks_without_checkout`.

## Hints

| Hint | Rule | What to do |
|---|---|---|
| `local-work` | dirty, ahead of upstream, or upstream deleted with commits not in the default branch and no merged PR | protect it before anything else; name what is unique |
| `pr-open` | an open PR on the branch | one-task check if the user will resume it; report CI |
| `agent-busy` | a session reports a non-idle status | leave it; say it is still running |
| `likely-done` | merged/closed PR, or no commits beyond the default branch, and nothing local | confirm the PR state; suggest closing the pane and removing the worktree |
| `stale` | last commit older than `--stale-days` (14) and no open PR | ask whether it still matters |
| `idle` | none of the above | hidden unless `--all` or a session/task points at it |

Squash merges leave the branch's commits outside the default branch; with a
merged PR and a deleted upstream that is expected, not unique work. Without a
PR record, treat it as possibly unique.

## Limits

- Remote-tracking refs are as of the last fetch. A sweep is a map, not proof;
  the one-task check verifies against the live base.
- `gh pr list` runs once per GitHub repository with a non-default branch
  checked out (`--pr-limit`, default 50). `--skip gh` for an offline sweep.
- Zellij and plain terminal tabs without an agent process are invisible except
  by name. Sessions on other machines need a sweep run there (for example over
  SSH, or a Longarm job) and a merged report.

## Scheduling a morning sweep

The sweep is safe to run unattended. Run it before you sit down and read the
report, instead of keeping an agent waiting:

```bash
# cron (Linux) / launchd StartCalendarInterval (macOS), weekdays 07:40
40 7 * * 1-5  python3 ~/.agents/skills/catch-up/scripts/sweep.py --root ~/code > ~/.cache/catch-up/today.txt 2>&1
```

In Herdr, the `herdr-automations` skill can schedule the same command and
notify; an agent can then read the file and run step 3 when you ask.
