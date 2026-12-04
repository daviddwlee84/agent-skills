# forge-native-dev

A right-sized GitHub/GitLab workflow: Issues as the shared backlog, PRs as the
review gate, and a worktree per tracked issue. It starts from a scope gate, so
a small fix or a same-session experiment never needs a ticket, and it says what
an issue body should contain once one is warranted.

| Surface | Question it answers |
|---|---|
| `SKILL.md` scope gate | "Does this need an Issue or Discussion at all?" |
| `references/issue-content.md` | "What goes in the issue body, and what stays out?" |
| `references/issue-driven-workflow.md` | "Why Issues over a local `TODO.md`?" |
| `references/coexistence.md` | "I also have `git-workflow` / `project-knowledge-harness` / a superproject — which wins?" |
| `references/agent-patterns.md` | "How do I wire agents to work from issues?" |
| `references/forge-abstraction.md` | "What `gh` command maps to what `glab` command?" |
| `scripts/forge-worktree.sh` | Issue → worktree → PR lifecycle. |
| `scripts/forge-cleanup.sh` | Remove branches and worktrees whose PR merged. |
| `scripts/forge-status.sh` | Issues, branches, and PRs at a glance. |

## When the skill triggers

- "Open an issue" / "開 issue" / "track this for later" (after the scope gate).
- "Open a PR" / "幫我開 PR" for work on a branch.
- "Clean up branches" / "清理 branch" / "which branches are done?".
- Setting a project up for issue-driven development, or wiring agents to work
  from issues.

It does not trigger for bounded experiments, quick fixes, or research that
finishes in the conversation. Those stay local.

## Why Issues instead of an in-repo backlog

An in-repo `TODO.md` + `backlog/` keeps all context offline in one clone. That
is its strength for a solo project and its weakness everywhere else:

- **Several machines or contributors.** An issue is visible from anywhere
  without a pull, and it cannot diverge between two clones.
- **Review.** A PR linked to the issue is a natural review gate.
- **Disposable worktrees.** Once the branch is pushed and the PR is open, the
  local branch and worktree can be removed without worry. This matters most in
  a [superproject](superproject-workspace.md), where work is spread over many
  child repos.

`pitfalls/` and `backlog/` investigation notes still live in the repo under
this workflow: they travel with git and stay grep-able.

## Issue bodies record facts

An issue is later read as the input for the work, often by an agent. A solution
written into it at filing time, before anyone checked it, reads like a
requirement and gets in the implementer's way.

- Write what was observed: verbatim errors, how to reproduce, who is affected,
  links to evidence. Mark anything unconfirmed as "not confirmed".
- Do not write a proposed solution, an implementation plan, files to change, or
  an unverified root cause. State an approach only when it is already decided,
  as a constraint with its source.
- Say what done looks like as an observable result, not as steps.
- Keep it to one screen and link long research.
- An unverified idea worth keeping goes in a separate comment starting with
  `Unverified:`.
- New findings are comments; the body is not rewritten during triage.
- Close with a one-line reason.

The bundled issue templates follow this: the feature template has **Problem /
Evidence / Done when** and no "Proposed Solution" section. Full rules and a
worked example:
[`references/issue-content.md`](https://github.com/daviddwlee84/agent-skills/blob/main/skills/local/forge-native-dev/references/issue-content.md).

## Lifecycle

```bash
# One-time setup: labels, issue templates, git config, agent guidance block
bash scripts/forge-init.sh --target /path/to/project

# Tracked work
bash scripts/forge-worktree.sh start 42      # branch + .worktrees/issue-42
bash scripts/forge-worktree.sh finish 42     # push + PR with "Closes #42"
bash scripts/forge-cleanup.sh                # after merge
```

Default merge strategy is squash and merge: one logical change, one commit on
`main`.

## In a superproject

Issues and PRs belong to each child repo's own forge. File a cross-repo issue
in the child where most of the change lands and whose owner has to decide, and
link related child issues to it. An issue in the superproject is for outer
content or for coordination that belongs to no single child.

## Gotchas

- `forge-init.sh` skips issue templates that already exist. A project
  initialised earlier keeps its old templates until you re-run with `--force`.
- `forge-issue.sh create` does not apply a template; a `--body` is used as
  written.
- Squash-merge orphans the source branch, so `git branch --merged` misses it.
  `forge-cleanup.sh` checks PR state instead.

## See also

- [`git-workflow`](git-workflow.md) — commit, branch, and release conventions.
- [`superproject-workspace`](superproject-workspace.md) — multi-repo workspaces.
- [`project-knowledge-harness`](project-knowledge-harness.md) — the local-first
  alternative for the backlog, and the source of `backlog/` and `pitfalls/`.
- [`SKILL.md`](https://github.com/daviddwlee84/agent-skills/blob/main/skills/local/forge-native-dev/SKILL.md)
