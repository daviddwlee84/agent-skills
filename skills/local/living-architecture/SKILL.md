---
name: living-architecture
description: 'Keep a navigable, evidence-anchored architecture model next to the code with LikeC4 (architecture-as-code): one model, many views (overview, drill-down, dynamic flows, deployment), a static viewer for humans, JSON/Markdown/MCP for agents, and a deterministic audit that flags missing, stale or unanchored elements after code changes. Works for any single repo or multi-repo system. Use when the user wants an architecture diagram that stays current, asks "what talks to what / who consumes X / where does this flow go", wants to onboard to an unfamiliar codebase or superproject, wants to review an architecture change alongside a PR, or asks to publish/view a LikeC4 model; incl. "畫架構圖 / 架構會不會過時 / 跨 repo 關係".'
---

# living-architecture

Code changes faster than anyone's mental model of it, especially when agents
write much of it. Ad-hoc diagrams (a Mermaid block here, an Excalidraw there)
are redrawn from scratch each time and go stale the day they are drawn.

This skill keeps **one architecture model in the repo**, written in the
[LikeC4](https://likec4.dev/) DSL, and renders many views from it. People
browse it as an interactive site; agents read it instead of re-scanning the
whole codebase. Elements that map to code carry a **source anchor** and the
**commit at which someone last confirmed them**, so a script can say what to
re-check after a change. It cannot say whether the design is right.

## When to use

- The user wants a system diagram that will still be correct next month, or a shared map of a repo or a set of repos.
- Questions like "what consumes this API / dataset / queue?", "what happens on a request / job run / deploy?", "where does this run?"
- Onboarding to an unfamiliar codebase or superproject: read the model first, then the code it points to.
- Reviewing a change: does this PR add, remove or rewire a component? Update the model in the same PR.
- Publishing or viewing an existing LikeC4 model (local, static site, PR artifact, docs embed).

## When NOT to use

- A one-off diagram in a chat answer, issue or PR comment: write a Mermaid block.
- Class/sequence detail inside one module: that belongs in code docs, not the system model.
- Managing the repos themselves (clone, pin, bump, worktrees): `superproject-workspace`.
- Backlog, decisions, pitfalls: `project-knowledge-harness`; link to those from the model, do not copy them.

## Setup needs an explicit ask

Creating `architecture/` and wiring CI changes the repo. Do it only when the
user asks for an architecture model (or LikeC4) in this repo. Reading,
validating, auditing or viewing an existing model needs no ask.

## Lifecycle

`L` below means `npx -y likec4@1.61.1` (pin it; see `references/likec4-setup.md`).
`audit` means `uv run --script <skill-dir>/scripts/arch_audit.py` (stdlib only, so
`python3 <skill-dir>/scripts/arch_audit.py` works too).

### 1. Discover / bootstrap (on request)

1. Read what already describes the system: README, AGENTS.md/CLAUDE.md, manifests
   (`package.json`, `pyproject.toml`, `go.mod`, compose files, CI workflows,
   IaC), entry points, existing diagrams. In a superproject, start from its repo
   map and `superproject.py status --json` (children, roles, pinned SHAs).
2. Copy `assets/starter/` to `architecture/` and replace the example. Rename
   element kinds to the vocabulary the team already uses.
3. Model **boundaries and interfaces** first: actors, systems, deployable units
   (services, jobs, UIs, libraries that matter), datastores, queues, external
   systems. Stop at the level a newcomer needs; do not model every module.
4. Anchor every code-backed element (`metadata { source 'path' }`); tag what
   you could not confirm (`#inferred`, `#unknown`). Conventions:
   `references/modeling-conventions.md`, `references/evidence-and-status.md`.
5. Add views: `index` overview, one scoped view per system/container, a
   `dynamic view` per important flow, one `deployment view` if deployment matters.
6. `L validate architecture`, then `audit --model architecture`, then let the
   user look at it (`L start architecture`).

### 2. Explore (before reading lots of code)

Read the model to locate components and their neighbours, then open only the
anchored paths. Cheapest first:

- `.c4` files directly (small, greppable: `grep -n "source\|->" architecture/*.c4`);
- `architecture/README.md` from `L export markdown` (Mermaid per view, renders on GitHub);
- `L export json --skip-layout --pretty -o /tmp/model.json architecture` for programmatic queries;
- `L mcp --stdio architecture` when the agent host supports MCP. Optional, never required.

The model says what someone believed at `checked_rev`. Confirm in code before
acting on a relationship tagged `#inferred` / `#unknown` or flagged stale.

### 3. Change alongside code

When a change adds, removes or rewires a component, edit the model **in the
same branch/PR** and say so in the PR body. A planned change that is not built
yet gets `#proposed`; never redraw approved design to match code that is
wrong; flag the conflict instead.

For a design review before code, write a `diff` block (e.g.
`architecture/proposals/<id>.c4`): the viewer's compare panel then shows
**As-is / Changes / To-be**, and `L diff list architecture` prints what it adds
and removes and which views change, a ready impact summary for the PR. Once
built and confirmed: `L diff apply <id> --dry-run`, then `L diff apply <id>`.
Syntax: `references/likec4-setup.md`.

### 4. Validate / publish

```bash
L validate architecture                       # syntax, references, layout drift
audit --model architecture --expect 'services/*'   # anchors vs git
L build architecture -o dist/architecture --use-hash-history --base /<repo>/architecture/
L export markdown architecture                # regenerate the Mermaid README
```

Publishing options (local only, private CI artifact, single-file HTML for a PR,
GitHub Pages under a docs site, embed as a web component) and their trade-offs:
`references/likec4-setup.md`. **Private by default**: never publish a model of a
private system to a public site.

### 5. Audit / reconcile

`audit` reports `missing-path`, `unknown-rev` (errors), `stale`, `missing-anchor`,
`unmapped` (warnings) and `unchecked` (info). For each stale element: read the
diff since `checked_rev` (`git diff <rev>..HEAD -- <path>`), update the
element/relations if the architecture changed, then set `checked_rev` to the
`latest_rev` the audit printed. Only the affected area changes. Details,
CI wiring and noise control: `references/drift-audit.md`.

## Gotchas

- **A diagram that renders is not a correct diagram.** `validate` checks the
  DSL; `audit` checks anchors exist and whether code moved since review. Neither
  proves the code behaves as drawn. Say which check you ran.
- **Static hosting under a subpath needs `--use-hash-history` and `--base`.**
  Without hash history, deep links like `/architecture/view/x/` 404 on GitHub
  Pages, which serves only the site-root `404.html`. Without `--base`, assets load from `/`.
- **Pin the LikeC4 version** everywhere (CLI, CI, devDependency). The DSL and
  viewer evolve quickly; an unpinned `npx likec4` can change rendering or reject
  a model between two CI runs.
- **`checked_rev` cannot point at the commit that adds it.** Stamp the
  `latest_rev` the audit reports (the last commit that touched the path), not a
  commit you are about to make.
- **Anchor granularity drives noise.** Anchoring a container to `.` or `src`
  makes it stale on every commit; anchor to the narrowest path that defines it.
- **Multi-repo: anchor to the pinned snapshot, not the child's latest main.**
  `source 'api:src/server'` with `--repo api=services/api` is checked against
  the checkout that is actually there (the gitlink), which is what the outer
  commit claims.
- **One model, many views.** Do not create one giant view or a second model for
  "the agent version". Scoped views over a shared model keep IDs stable and
  links working.
- **Generated `README.md` is output.** `export markdown` refuses to overwrite a
  hand-written README unless `--force`; keep it in `architecture/` and gate its
  freshness in CI rather than editing it. Exclude it from whitespace/EOF
  formatters (pre-commit `trailing-whitespace`, `end-of-file-fixer`), or they
  rewrite it and the freshness gate fails.
- **`likec4@1.61.1` needs Node ≥ 22.23.3.** CI runners default to older Node;
  add `actions/setup-node` with `node-version: '22'` before any `likec4` step.
- **A `diff` that removes something matches it exactly** (source, target,
  kind, title). Rename a relation in the model and the proposal stops
  validating. That tells you the baseline moved, so revisit the proposal.

## Available scripts

- **`scripts/arch_audit.py`**: deterministic anchor audit of a LikeC4 model.
  - `--model DIR` (relative to `--root`), `--root DIR`, `--repo NAME=DIR` (multi-repo prefixes),
    `--expect [NAME:]GLOB` (paths that must be anchored), `--anchorless-kinds`,
    `--fail-on info|warn|error` (default `error`), `--json`.
  - Exit codes: 0 clean below `--fail-on`, 1 findings at/above it, 2 usage/input error.

## References

- `references/likec4-setup.md`: pinned install, layout, commands, viewing and publishing options.
- `references/modeling-conventions.md`: IDs, kinds, which views to draw, linking to code and docs.
- `references/evidence-and-status.md`: implementation vs evidence status, tags, styling weak evidence.
- `references/multi-repo.md`: one model across repos, with `superproject-workspace`.
- `references/drift-audit.md`: audit checks, reconcile loop, CI wiring, keeping it quiet.

## Related skills

- `superproject-workspace`: repo map and pinned gitlinks feed the multi-repo model.
- `project-knowledge-harness`: ADRs, backlog, pitfalls the model links to.
- `forge-native-dev` / `git-workflow`: model changes ride in the same PR as code.
- `verifiable-surfaces` / `demo-evidence`: viewer screenshots are review evidence, not production verification.
- `mkdocs-site-bootstrap` / `zensical-site-bootstrap`: host the static viewer next to the docs.
