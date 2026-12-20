# catch-up

**Does this task still need work?** Ask “catch me up on PR #42” or say
“catch up” in the thread where you left off. The skill compares the original
requirement with the code and tests on the PR's current target branch.
If several tasks fit, it asks which one you mean.

## Example

A teammate closed the PR while you were away. Was the bug fixed?

```text
Continue | Retrying an offline order can create a duplicate.
Evidence: #42 closed; main@71ab234 prevents double-clicks only. CI unknown.
Blocker: No test covers a replay after reconnecting.
Next: Add one regression test that resends the same order after reconnecting.
```

**Ready to close** means the target already covers the entire requirement.
The briefing still flags work to preserve, including local-only commits.
**Unverified** means a decisive check is missing. The next step tells you
what to verify. A closed PR or a similar title alone cannot settle the question.

## Scope and cost

- One task per request by default; say “catch me up on everything” for a sweep
  (below). Use a Git history review for “what changed since Monday?” and a
  separate Git workflow to update your branch.
- Expect local Git reads and a few remote queries for the target SHA, PRs,
  checks and relevant files. Offline, cached refs cannot prove the live state.
- No fetch, edits, test runs, comments, closures or cleanup. The skill recommends
  an action but never takes it. No companion skill or background service is required.

## Sweep: many sessions at once

Left a dozen agent panes open, or forgot overnight where things stood? Ask
“what was I doing?”. `scripts/sweep.py` (stdlib, read-only) lists every
checkout with what points at it:

- **open now**: Herdr agents, tmux panes running an agent, zellij session
  names, agent CLI processes in any terminal;
- **recently worked**: sessions from the agents' own local stores (Claude
  Code, Codex, OpenCode, Gemini CLI, Pi: cwd, branch, title; prompt text only
  with `--prompts`). Other agents (Copilot, Cursor, Amp, Goose, …) are found
  while they run, through Herdr, tmux or the process list; `--agent-name` adds
  any CLI name;
- **intent and forge**: `dev` tasks, td issues, your GitHub PRs and CI.

Each row gets a provisional hint (`local-work`, `pr-open`, `agent-busy`,
`likely-done`, `stale`). The agent then runs the one-task check only on rows
you are likely to resume and reports one line each, plus the idle sessions you
could close. Every source is optional; it reports which ones it found.

```text
[local-work] ~/code/app-feature (feat/x) ahead 1; claude:working@herdr; 0.5d
[pr-open] ~/code/api (fix/retry) PR #42 open ci=failing; 2 recent session(s), last codex 1d
[likely-done] ~/code/app-done (chore/done) PR #40 merged ci=passing; branch deleted after merge; claude:idle@tmux
```

The sweep is safe to schedule (cron, launchd, Herdr automations); see
`references/sweep.md`.

## How this differs from Theo's version

This independent skill in `01-project-memory` was inspired by
[Theo's walkthrough](https://www.youtube.com/watch?v=oOSVfJ3PUIs&t=574).
Like [the original in tstack](https://github.com/t3dotgg/tstack/blob/main/skills/catch-up/SKILL.md),
it checks whether API or design changes have invalidated the old approach,
even when the diff would apply cleanly. Unlike the original, saying “catch up”
never authorizes a rebase, push or closure. You decide what happens next.

Install one or the other, not both: they share the name `catch-up` and the
same trigger phrases, so an agent with both cannot tell which one you meant.
