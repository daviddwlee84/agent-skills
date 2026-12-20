# Changelog

This page summarizes notable changes. Day-to-day commit history lives in
[git log](https://github.com/daviddwlee84/agent-skills/commits/main); this
file curates the milestones.

## Unreleased

- New `catch-up` skill in `01-project-memory`: a read-only, four-line briefing
  on whether one paused task still needs work, checked against the live base
  (not cached refs) and protecting local-only commits. Inspired by tstack's
  `catch-up`, but saying "catch up" never authorises a rebase, push or closure.
  A sweep mode (`scripts/sweep.py`) inventories open and recent agent sessions
  (any agent CLI via Herdr, tmux, zellij or processes; Claude Code, Codex,
  OpenCode, Gemini CLI and Pi stores), worktrees,
  `dev`/td tasks and PRs into provisional hints before per-task checks.

- New `private-context-hub` skill: a schema-validated JSON catalog (entities,
  relations, dated observations, evidence) for private, long-running team
  repos, with `context_catalog.py` (`init`/`search`/`show`/`validate`/`stats`/
  `intake`), `check_private.py`, and references for chat/meeting/tracker
  intake (Plaud-Companion adapter), per-machine SSH/Tailscale/Longarm names
  and a tiered read-only chat bot. Joins `07-workspace-architecture`; all
  companion skills stay optional.

- New `living-architecture` skill: a LikeC4 architecture model kept next to
  the code (starter template, modeling/evidence conventions, multi-repo
  anchors, `diff` proposals) plus `arch_audit.py`, a stdlib audit of source
  anchors against git. This repo dogfoods it in `architecture/`; the viewer is
  published at `/architecture/` beside the docs site.
- New pinned group `07-workspace-architecture` installs `superproject-workspace`
  and `living-architecture` together; `superproject-workspace` moved out of
  `version-control` (whose install id is unchanged).

- `superproject-workspace` 0.3.0: `new`/`add` create a workspace and add
  children from zero; a pointer-only home repo mode (`[repo]` entries in
  `.superproject`, clone on demand) beside the recommended submodule mode;
  `task open|list|close` for one branch across several children under
  `_tasks/<task>/`; a configurable worktree root; a guard against opening child
  worktrees from a superproject linked worktree; `repair` (relink, prune,
  reattach, delete orphans) with new `audit` findings; and a generated repo map
  (`map-file` for long lists). Existing adopters will see `managed-block-stale`
  (and `repo-map-stale`) in `audit` until they rerun `adopt`; that is expected.

- Added canonical `agent-history-hygiene` post-session protocol v2 with strict
  unchanged v1 recovery: durable private sanitation beforeimages, exact finding/
  occurrence transformation receipts, whole frozen-index scanner coverage, and
  source-bound per-finding review for noncredential fixtures versus credential
  rotation or unresolved evidence. Review never restores raw bytes, adds blanket
  allows, skips hooks, or retries uncertain commits; partial publication remains
  explicitly unproven.
- New v2 wrappers default to native no-cloud flags, pin explicit resume UUIDs and
  typed queued-request acknowledgements, and prove the selected alias against a
  bounded read-only native exact export plus unchanged native source generation.
  Stale aliases/unsupported export block without retargeting. Side-effect-free
  capabilities/inspection and revision-guarded prepare/reconcile APIs support a
  thin native adapter while the canonical helper retains all commit authority.
  macOS helper subprocesses use stock Bash 3.2, avoiding unstable PATH-shell
  substitution behavior without weakening exact selector checks.

- Released `agent-history-hygiene` hook v2.0.1: scoped the upstream
  `sourcegraph-access-token` bare-40-hex false positive to agent artifacts while
  preserving real `sgp_...` detection, and advanced fresh bootstrap to gitleaks
  v8.30.1 so global `[[allowlists]]` / `targetRules` are actually applied.
- Bootstrapped a [MkDocs Material](https://squidfunk.github.io/mkdocs-material/)
  documentation site with `mkdocs-llmstxt` and `mkdocs-copy-to-llm`,
  deployable to GitHub Pages.
- Fixed `mkdocs-static-i18n` + `mkdocs-llmstxt` builds that could silently
  overwrite root llms files with an empty or wrong-locale final pass. New
  scaffolds use a strict two-pass `scripts/build-docs-site.py`; existing sites
  get an audit-first, idempotent migration tool. Updating the skill alone does
  not modify downstream projects.
- Added `scripts/add-todo.sh` for structured TODO inserts and
  `scripts/sweep-inbox.sh` for triaging loose captures from
  `backlog/inbox.md`. See [Project memory workflow](workflows/project-memory.md).
- Added [Downstream docs stack recipe](reference/docs-stack-recipe.md) so
  projects consuming our skills can mirror the same docs setup.

## 2026-04 — `project-knowledge-harness` restructure

- Loosened `scripts/todo-kanban.sh` validator to ignore prose,
  blockquotes, HTML comments, `---` rules, and indented sub-bullets.
  Added `--validate-only` and `--json` flags. Allowed extra `## ...`
  headings after `## Done`.
- Added `scripts/init.sh` for one-shot setup of `TODO.md` + `backlog/` +
  `pitfalls/` + agent-guidance + README snippet in any target repo.
- Added `scripts/promote-todo.sh` for atomic active-→-Done moves with
  re-validation and dry-run support.
- Slimmed `SKILL.md` (~350 → ~170 lines) and pushed detail into
  `references/{tag-schema,when-to-add-docs,anti-patterns,deployment-exclusion}.md`
  for [progressive disclosure](https://agentskills.io/specification#progressive-disclosure).

## 2026-03 and earlier

- Initial vendor system (`vendor.yaml`, `scripts/add-vendor.sh`,
  `scripts/sync-vendor.sh`, `make sync` / `make sync-check`).
- Initial `project-knowledge-harness` skill (formerly `backlog-harness`).
- `quantatitive-factor-researcher` persona skill.
