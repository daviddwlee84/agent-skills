# Agent Skills

A personal collection of [agent skills](https://agentskills.io/home) — both custom-authored and cherry-picked from upstream repos — installable as a single package.

📚 **[Read the docs](https://daviddwlee84.github.io/agent-skills/)** for the full guide, conventions, and skill index.

## Install

<!-- snippet:install (keep in sync with docs/_snippets/install.md) -->
```bash
# Install all skills bundled in this repo into your project's
# .agents/skills/ directory.
npx skills@latest add daviddwlee84/agent-skills/skills
```

> **Note**
> The trailing `/skills` matters. Without it, `npx skills` will look in
> `.agents/skills/` of the upstream repo, which contains a different
> layout. The `skills/` suffix points the installer at the
> `skills/local/`, `skills/owned/`, and `skills/vendor/` trees.

This is the recommended cross-agent install path. Project installs place the
canonical skill content under `.agents/skills/`, which Codex reads directly;
Claude Code receives its corresponding `.claude/skills/` links.

> **Heads-up — upstream picker bug.**
> `npx skills`' interactive multiselect glitches once the skill list is long
> enough to scroll: options render duplicated and the selection state gets
> corrupted ([vercel-labs/skills#969](https://github.com/vercel-labs/skills/issues/969)).
> This repo ships enough skills to trigger it. Until it's fixed upstream, skip
> the picker:
>
> ```bash
> # Install everything, non-interactively (no picker)
> npx skills@latest add daviddwlee84/agent-skills/skills --yes
>
> # List names from a disposable directory. In an existing agent-managed
> # project, skills@1.5.23 may reconcile .agents/skills even with --list.
> scratch="$(mktemp -d)"
> (cd "$scratch" && npx skills@latest add daviddwlee84/agent-skills/skills --list)
> rm -rf "$scratch"
>
> # Install one skill by name.
> npx skills@latest add daviddwlee84/agent-skills/skills --skill clash-proxy-api
> ```

### Optional: native Claude Code and Codex marketplaces

A local checkout can expose the same category catalog through either native
plugin CLI:

```bash
git clone https://github.com/daviddwlee84/agent-skills.git

# Claude Code
claude plugin marketplace add ./agent-skills/skills
claude plugin install version-control@daviddwlee84-skills

# Codex (verified with 0.147.0)
codex plugin marketplace add ./agent-skills/skills
codex plugin add version-control@daviddwlee84-skills
```

Both native routes install a whole category plugin (`version-control` in this
example), not an arbitrary single skill. Some groups are meant as combos, e.g.
`07-workspace-architecture` installs `superproject-workspace`,
`living-architecture` and `private-context-hub` together. Codex reads the existing Claude-format
marketplace and generates its `.codex-plugin/plugin.json` adapter inside the
plugin cache; this repository does not need to maintain that second manifest.
Keep using `npx skills` when you want one skill or a cross-agent installation.

Pass the checkout's `skills/` directory, not the repository root: the catalog
intentionally lives under `skills/.claude-plugin/` for the `npx` subpath above,
and both native CLIs require a supported manifest at the marketplace source
root.
<!-- /snippet:install -->

## What's in here

The `quantitative-finance` marketplace group contains `quantatitive-factor-researcher`,
`vectorbt`, and `nautilus-trader`; MLflow, DVC, and batch notebooks remain in `04-ml-workflow`.

- **`skills/local/`** — custom-authored skills.
  - [`catch-up`](skills/local/catch-up/) — Check whether a paused task still needs work against the current base. Get a read-only, four-line briefing with one next step, or sweep every open agent session (any agent CLI via Herdr, tmux, zellij or processes; Claude Code, Codex, OpenCode, Gemini CLI, Pi history), worktree and PR with `sweep.py`. ([docs](https://daviddwlee84.github.io/agent-skills/skills/catch-up/))
  - [`project-knowledge-harness`](skills/local/project-knowledge-harness/) — TODO + backlog + pitfalls structure with init / kanban / promote / add-todo / sweep-inbox toolkit. ([docs](https://daviddwlee84.github.io/agent-skills/skills/project-knowledge-harness/))
  - [`quantatitive-factor-researcher`](skills/local/quantatitive-factor-researcher/) — Python quant-research persona. ([docs](https://daviddwlee84.github.io/agent-skills/skills/quantatitive-factor-researcher/))
  - [`vectorbt`](skills/local/vectorbt/) — OSS/PRO library development, XDG documentation sync, migration guidance, and optional official MCP setup. ([docs](https://daviddwlee84.github.io/agent-skills/skills/vectorbt/))
  - [`nautilus-trader`](skills/local/nautilus-trader/) — NautilusTrader development: detects the v1 Cython vs v2 Rust/PyO3 generation, syncs version-matched docs/examples from git tags into an XDG cache, and gates sandbox/live trading. ([docs](https://daviddwlee84.github.io/agent-skills/skills/nautilus-trader/))
  - [`skill-author`](skills/local/skill-author/) — Author new skills following [agentskills.io](https://agentskills.io/skill-creation/best-practices) best practices; ships `new-skill.sh` scaffolder and `lint-skill.sh` linter. ([docs](https://daviddwlee84.github.io/agent-skills/skills/skill-author/))
  - [`verifiable-surfaces`](skills/local/verifiable-surfaces/) — Design CLIs/tools/services with `--help`/`--dry-run`/`--print-config`/isolated-state smoke, and verify config/CLI/dotfile/IaC changes via app-native loaders before claiming done. ([docs](https://daviddwlee84.github.io/agent-skills/skills/verifiable-surfaces/))
  - [`12-factor-agent-design-review`](skills/local/12-factor-agent-design-review/) — Design or evidence-review production LLM applications using HumanLayer's 12-Factor Agents principles; covers LLM/code boundaries, prompts, context, typed tools, durable state, pause/resume, humans, retries, and replay. ([docs](https://daviddwlee84.github.io/agent-skills/skills/12-factor-agent-design-review/))
  - [`openui-direct-provider`](skills/local/openui-direct-provider/) — Build [OpenUI](https://www.openui.com/) generative UI while keeping inference on your own provider (OpenAI/Anthropic/Google/OpenAI-compatible/local). It never pushes the paid Gateway unless you ask, and it repairs invalid output with your own model. Provider-neutral companion to vendored `openui`. ([docs](https://daviddwlee84.github.io/agent-skills/skills/openui-direct-provider/))
  - [`demo-evidence`](skills/local/demo-evidence/) — Capture acceptance evidence (screenshots, terminal/screen recordings, HTTP logs) for a just-built feature into a gitignored `.evidence/` bundle keyed to git branch/commit + coding-agent session, for async "Demos over diffs" review. Lifecycle: `new-bundle.sh` → `capture.sh <web|term|http|screen>` → `finalize.sh`. ([docs](https://daviddwlee84.github.io/agent-skills/skills/demo-evidence/))
  - [`mkdocs-site-bootstrap`](skills/local/mkdocs-site-bootstrap/) — Bootstrap a MkDocs Material site + GitHub Pages deploy; consent-gated via `.skills/preferences.yaml`; ongoing `add-docs-page.sh` helper. ([docs](https://daviddwlee84.github.io/agent-skills/skills/mkdocs-site-bootstrap/))
  - [`zensical-site-bootstrap`](skills/local/zensical-site-bootstrap/) — English Zensical pilot with safe initialization, locked docs-only tooling, native LLM exports, and build-only CI; not a MkDocs/i18n migration. ([docs](https://daviddwlee84.github.io/agent-skills/skills/zensical-site-bootstrap/))
  - [`marimo-batch-mlflow`](skills/local/marimo-batch-mlflow/) — Opinionated fork of upstream `marimo-batch`: Tyro CLI (dataclass or Pydantic) + MLflow tracking + live `mlflow-widgets` chart, dual-mode (`mo.app_meta().mode == "script"`) UI/CLI from one notebook. ([docs](https://daviddwlee84.github.io/agent-skills/skills/marimo-batch-mlflow/))
  - [`dvc-ml-workflow`](skills/local/dvc-ml-workflow/) — DVC ([treeverse/dvc](https://github.com/treeverse/dvc)) pipelines + queued experiments with metrics auto-bound to ephemeral commits; ships `init-dvc-project.sh`, `queue-helper.sh` (with `grid` cartesian-product enqueue), `lint-dvcyaml.sh`. ([docs](https://daviddwlee84.github.io/agent-skills/skills/dvc-ml-workflow/))
  - [`mlflow-tracking`](skills/local/mlflow-tracking/) — Generic [MLflow](https://mlflow.org/docs/latest) skill: SQLite + `mlflow ui` for solo, vendored PostgreSQL + MinIO docker-compose stack for teams; covers LLM tracing, model registry (aliases), and autologging across all officially-supported frameworks. ([docs](https://daviddwlee84.github.io/agent-skills/skills/mlflow-tracking/))
  - [`agent-history-hygiene`](skills/local/agent-history-hygiene/) — Commit SpecStory chat transcripts + `.claude/plans/*.md` alongside feature diffs; bootstrap pre-commit + gitleaks + secret-redactor into new repos; enforce rotate-first, rewrite-last leak remediation (never reflexive `git push --force`). ([docs](https://daviddwlee84.github.io/agent-skills/skills/agent-history-hygiene/))
  - [`living-architecture`](skills/local/living-architecture/) — Keep one LikeC4 architecture model in the repo and render many views from it (overview, drill-down, dynamic flows, deployment): a static viewer for people, Mermaid README / JSON / MCP for agents, `diff` proposals with as-is / changes / to-be, and a stdlib anchor audit (`arch_audit.py`) that flags missing, stale or unanchored elements after code changes. Any single repo or multi-repo system; this repo dogfoods it in [`architecture/`](architecture/). ([docs](https://daviddwlee84.github.io/agent-skills/skills/living-architecture/))
  - [`private-context-hub`](skills/local/private-context-hub/) — Gather a private, long-running team's scattered context (chat threads, meeting notes, tracker items, agent sessions, machines) into one schema-validated JSON catalog of entities, relations, dated observations and evidence that agents recall before asking. Ships `context_catalog.py` (`init`/`search`/`show`/`validate`/`stats`/`intake`, schema-driven, offline) and `check_private.py` (refuses public repos); references for Plaud meeting intake, per-machine SSH/Tailscale/Longarm names and a tiered read-only chat bot. ([docs](https://daviddwlee84.github.io/agent-skills/skills/private-context-hub/))
  - [`superproject-workspace`](skills/local/superproject-workspace/) — Set up and keep a multi-repo agent workspace on track: a git-submodule superproject (recommended; per-child track/pin/lazy policy in `.gitmodules`, preflighted one-commit bumps, scheduled bump PRs) or a pointer-only home repo of on-demand clones. Ships a single-file stdlib CLI: `new`/`add`, `status`/`pull`/`bump`/`preflight`, child and cross-repo `task` worktrees, `repair` for orphaned worktrees, and `audit`/`adopt` with a generated repo map. ([docs](https://daviddwlee84.github.io/agent-skills/skills/superproject-workspace/))
  - [`git-workflow`](skills/local/git-workflow/) — One opinionated, scale-aware git workflow (solo → team): Conventional Commits (English-only), linear history via `pull --rebase` + fast-forward, tiered main-vs-dev-vs-PR (GitHub Flow), worktrees for parallel agents, SemVer release tags, and pre-merge secret hygiene (defers to `agent-history-hygiene`). Ships `branch-status.sh` (classify branches) + `check-commit-msg.sh` (Conventional Commits validator). ([docs](https://daviddwlee84.github.io/agent-skills/skills/git-workflow/))
  - [`fastapi-ai-patterns`](skills/local/fastapi-ai-patterns/) — Production FastAPI patterns + gotchas for AI/ML/LLM serving: the `def`/`async def` decision table, event-loop/`lifespan`/`response_model`/BOLA traps up front, and 8 references covering all 10 chapters. Inspired by *FastAPI for AI Engineers* (original wording). ([docs](https://daviddwlee84.github.io/agent-skills/skills/fastapi-ai-patterns/))
  - [`fastapi-ai-scaffold`](skills/local/fastapi-ai-scaffold/) — Generate a runnable, production-shaped FastAPI AI service via `new-fastapi-ai-service.sh` (bash 3.2, `--dry-run`/JSON): a 44-file clean-architecture skeleton with `lifespan`-loaded model, JWT, SSE LLM gateway, guardrails, `/health`+`/ready`, tests, Docker. Verified green out of the box. ([docs](https://daviddwlee84.github.io/agent-skills/skills/fastapi-ai-scaffold/))
  - [`fastapi-ai-interview-prep`](skills/local/fastapi-ai-interview-prep/) — 100 self-written FastAPI/AI-engineering interview Q&A across 10 topics, each with a senior-signal rubric, plus a stdlib `quiz.py` mock-interview CLI (`--random`/`--topic`/`--answer`/`--json`). ([docs](https://daviddwlee84.github.io/agent-skills/skills/fastapi-ai-interview-prep/))
  - [`raycast-extension-dev`](skills/local/raycast-extension-dev/) — Build, verify, and ship [Raycast](https://developers.raycast.com/) extensions: the four-stage gate (`tsc --noEmit` -> `dev-check` -> `ray lint` -> `ray build`, because `ray build` bundles with esbuild and never typechecks), the launchd PATH trap that a dev terminal structurally hides, transport-seam design for CLI-wrapping extensions, ack-before-apply reconcile timing, `MenuBarExtra` constraints, and `check-store-readiness.sh` for the store requirements `ray lint` passes over (verified: it exits 0 with an empty `metadata/`). ([docs](https://daviddwlee84.github.io/agent-skills/skills/raycast-extension-dev/))
  - [`clash-proxy-api`](skills/local/clash-proxy-api/) — Discover and drive a running Clash/mihomo proxy via its external-controller API: `clash_api.py` (stdlib-only) for status/node/mode/TUN/reload/connections/latency with robust controller discovery (not just `9090` — handles Verge Rev `9097`), plus `clash_sysproxy.sh` to toggle the OS system proxy (macOS `networksetup` / GNOME `gsettings`) and references for enabling the API per client (mihomo CLI, Clash Verge Rev, ClashX). ([docs](https://daviddwlee84.github.io/agent-skills/skills/clash-proxy-api/))
  - [`python-project-best-practice`](skills/local/python-project-best-practice/) — Modern Python project conventions for the agentic era: `uv` + `src/` layout, PEP 735 `[dependency-groups]`, Tyro CLIs (completion is built in — no shtab), loguru at entry points only, and `ruff`/type/`pytest` gates behind a `Justfile`. Ships `new-python-project.py` (six additive profiles: minimal/cli/lib/api/ml/rust, `--dry-run`, JSON out) and `audit-python-project.py` (26 read-only checks + an ordered migration plan, no `--fix`), plus an AGENTS.md CLI block regenerated from `--help` and gated in CI. All six profiles verified green end-to-end. ([docs](https://daviddwlee84.github.io/agent-skills/skills/python-project-best-practice/))
- **`skills/owned/`** — first-party skills maintained in another project, synced through `vendor.yaml` with `collection: owned`. Edit the canonical source there; this repo distributes the copy. See the [owned workflow](docs/workflows/adding-owned-skills.md).
  - [`go-cli-tui`](skills/owned/go-cli-tui/) — From [awesome-lazy-tools](https://github.com/daviddwlee84/awesome-lazy-tools); build Go CLIs, Lazygit-inspired dashboards, and guided wizards with Charm, arrow/Vim navigation, XDG preferences, and real terminal verification. ([docs](https://daviddwlee84.github.io/agent-skills/skills/go-cli-tui/))
  - [`userscript-development`](skills/owned/userscript-development/) — Maintained in [Tampermonkey-Scripts](https://github.com/daviddwlee84/Tampermonkey-Scripts): SPA/GM/runtime gotchas, Markdown extraction, Chromium/Firefox fixtures, real-manager installation and native-extension comparison. ([docs](docs/skills/userscript-development.md))
- **`skills/vendor/`** — third-party skills synced from upstream via [`vendor.yaml`](vendor.yaml). Do not edit these locally; `make sync` will clobber changes. Skills can be flat (`skills/vendor/<name>/`) or grouped into a **series** (`skills/vendor/<series>/<name>/`).
  - Flat:
    - [`marimo-notebook`](skills/vendor/marimo-notebook/) — from [marimo-team/skills](https://github.com/marimo-team/skills); general marimo authoring conventions. ([docs](https://daviddwlee84.github.io/agent-skills/skills/marimo-notebook/))
    - [`streamlit-to-marimo`](skills/vendor/streamlit-to-marimo/) — from [marimo-team/skills](https://github.com/marimo-team/skills); convert Streamlit apps to marimo notebooks. ([docs](https://daviddwlee84.github.io/agent-skills/skills/streamlit-to-marimo/))
    - [`anywidget`](skills/vendor/anywidget/) (frontmatter name: `anywidget-generator`) — from [marimo-team/skills](https://github.com/marimo-team/skills); generate anywidget components for marimo notebooks. ([docs](https://daviddwlee84.github.io/agent-skills/skills/anywidget/))
    - [`skill-creator`](skills/vendor/skill-creator/) — from [anthropics/skills](https://github.com/anthropics/skills); evaluate, benchmark, and optimize skill trigger descriptions. Complements local [`skill-author`](skills/local/skill-author/). ([docs](https://daviddwlee84.github.io/agent-skills/skills/skill-creator/))
    - [`herdr`](skills/vendor/herdr/) — official [Herdr](https://github.com/herdrdev/herdr) terminal/agent-control skill. For machines with the binary installed, prefer `herdr --skill` so guidance matches that exact release. ([docs](https://daviddwlee84.github.io/agent-skills/skills/herdr/))
    - [`security-audit`](skills/vendor/security-audit/) — from [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill); defensive, source-first security review. Guidance mode by default; the full six-phase audit (sandboxed validation, independent verification, schema-checked `findings.json`) runs only on explicit request. ([docs](https://daviddwlee84.github.io/agent-skills/skills/security-audit/))
    - [`openui`](skills/vendor/openui/) — official [OpenUI](https://www.openui.com/) skill from [thesysdev/skills](https://github.com/thesysdev/skills); generative UI with OpenUI Lang, component libraries, and Agent Interface. Gateway-first: it recommends the paid OpenUI Gateway unless you ask to call your provider directly. ([docs](https://daviddwlee84.github.io/agent-skills/skills/openui/))
  - Series **`fullstack-nextjs`** — Next.js (App Router) + Supabase (Postgres) + shadcn/ui + Tailwind CSS + design/testing skills, all from official orgs. See the [series overview](https://daviddwlee84.github.io/agent-skills/skills/#fullstack-nextjs-series).
    - [`nextjs`](skills/vendor/fullstack-nextjs/nextjs/) — Next.js App Router expert from [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin)
    - [`shadcn`](skills/vendor/fullstack-nextjs/shadcn/) — shadcn/ui CLI + components from [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin)
    - [`react-best-practices`](skills/vendor/fullstack-nextjs/react-best-practices/) — TSX reviewer (70+ rules) from [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin)
    - [`vercel-storage`](skills/vendor/fullstack-nextjs/vercel-storage/) — Blob/Edge Config + Supabase/Prisma integration from [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin)
    - [`supabase`](skills/vendor/fullstack-nextjs/supabase/) — full Supabase product surface from [supabase/agent-skills](https://github.com/supabase/agent-skills)
    - [`supabase-postgres-best-practices`](skills/vendor/fullstack-nextjs/supabase-postgres-best-practices/) — Postgres perf rules from [supabase/agent-skills](https://github.com/supabase/agent-skills)
    - [`web-design-guidelines`](skills/vendor/fullstack-nextjs/web-design-guidelines/) — UI audit reviewer from [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills)
    - [`frontend-design`](skills/vendor/fullstack-nextjs/frontend-design/) — anti-AI-slop aesthetics from [anthropics/skills](https://github.com/anthropics/skills)
    - [`webapp-testing`](skills/vendor/fullstack-nextjs/webapp-testing/) — Playwright toolkit from [anthropics/skills](https://github.com/anthropics/skills)

## Categories in the install UI

The grouped picker UI of `npx skills@latest add daviddwlee84/agent-skills/skills`
is driven by [`skills/.claude-plugin/marketplace.json`](skills/.claude-plugin/marketplace.json).
Each plugin entry defines one category and explicitly lists its member skills;
anything not listed there falls under **Other** automatically. The manifest is
the source of truth for the current category set rather than a duplicated list
in this README.

```bash
# Validate the manifest (paths exist, no duplicates, name not reserved,
# on-disk skills covered).
make marketplace

# Exercise Claude Code + Codex native add/list/install in isolated state.
make native-marketplace-smoke
```

The manifest lives under `skills/`, **not** at the repo root, because the
install command's `/skills` subpath makes the CLI read
`<repo>/skills/.claude-plugin/marketplace.json`. See
[npx skills metadata model](https://daviddwlee84.github.io/agent-skills/reference/npx-skills-metadata/)
for the full mechanism, the `kebabToTitle` group naming rule, reserved
marketplace names, and the `marketplace.json` vs `plugin.json` distinction.

## Repo memory

The shared backlog lives in
[GitHub Issues](https://github.com/daviddwlee84/agent-skills/issues), following
the `forge-native-dev` skill. Small fixes and same-session experiments go
straight to a diff or PR without a ticket. In the repo:

- [`backlog/`](backlog/) — investigation notes linked from issues.
- [`pitfalls/`](pitfalls/) — symptom-grep-able knowledge base of past traps.
- [`TODO.md`](TODO.md) — historical `## Done` record only; it has no active
  lanes since the backlog moved to Issues.

```bash
# Issues assigned to you, and the issue/branch/PR dashboard
bash skills/local/forge-native-dev/scripts/forge-issue.sh list --assignee @me
bash skills/local/forge-native-dev/scripts/forge-status.sh

# Validate TODO.md's format (still a publish gate)
make kanban
```

The `project-knowledge-harness` scripts (`add-todo.sh`, `promote-todo.sh`,
`sweep-inbox.sh`) remain in `scripts/` as the skill's own tooling. Its
local-first workflow is described in
[Project memory](https://daviddwlee84.github.io/agent-skills/workflows/project-memory/).

## Vendor system

```bash
# Add a vendored skill (auto-syncs)
./scripts/add-vendor.sh owner/repo/path/to/skill
# or via Makefile
make add-vendor SOURCE=owner/repo/path/to/skill

# Group into a series subdir (skills/vendor/<series>/<name>/)
./scripts/add-vendor.sh --series fullstack-nextjs vercel/vercel-plugin/skills/nextjs

# Sync all vendored skills from upstream
make sync

# Check for upstream updates (dry-run)
make sync-check
```

Full workflow: [Adding vendor skills](https://daviddwlee84.github.io/agent-skills/workflows/adding-vendor-skills/).

**Dependencies:** `gh` (GitHub CLI, authenticated) and `yq` (YAML processor).

## Docs site

The docs site is built with MkDocs Material + `mkdocs-llmstxt` + `mkdocs-copy-to-llm`.

```bash
uv sync --extra docs
make docs-serve         # http://127.0.0.1:8000/
make docs-build         # produces ./site/
```

Deployed automatically to GitHub Pages on push to `main` via [`.github/workflows/docs.yml`](.github/workflows/docs.yml).

If you want to apply the same docs stack to your own project, see [Downstream docs stack recipe](https://daviddwlee84.github.io/agent-skills/reference/docs-stack-recipe/).

## Adding a new local skill

Use the bundled scaffolder (recommended — seeds the agentskills.io best-practice
template **and** fans out discovery symlinks for non-universal agents):

```bash
# Auto-detects scope: LOCAL (this repo) / PROJECT (another git repo) / GLOBAL (~/).
bash skills/local/skill-author/scripts/new-skill.sh <skill-name>

# Override scope explicitly when intent isn't obvious:
bash skills/local/skill-author/scripts/new-skill.sh --project <skill-name>
bash skills/local/skill-author/scripts/new-skill.sh --global  <skill-name>

bash skills/local/skill-author/scripts/lint-skill.sh skills/local/<skill-name>
```

The scaffolder mirrors `npx skills add`'s placement contract — canonical
content goes under `.agents/skills/<name>/` (read directly by Cursor /
Codex / OpenCode / Warp / Gemini-CLI / Copilot), with relative symlinks
fanned out to `.claude/skills/` and any other already-present
non-universal agent dir. In this repo (LOCAL mode) the canonical lives
in `skills/local/<name>/` and the symlinks point back at it. See
[Creating local skills](https://daviddwlee84.github.io/agent-skills/workflows/creating-local-skills/)
for the full scope table.

Or, just the SKILL.md skeleton via the upstream init (no symlinks, no
`references/` / `scripts/` / `assets/`):

```bash
cd skills/local
npx skills@latest init [skill-name]
```

## Resources

The full curated index of upstream skill collections, MCP servers, and
domain-specific hubs lives in the docs site:

📚 **[Catalog](https://daviddwlee84.github.io/agent-skills/catalog/)** —
external skill collections, per-domain hubs (Finance, Quant Research, AI/ML
Research, Web & Fullstack, Knowledge Work, Agent Harness), a docs-only
curiosity shelf, and an MCP wiki.

Highlights:

- [Skill collections index](https://daviddwlee84.github.io/agent-skills/catalog/skill-collections/) — every upstream we track, with `vendored / deferred / skipped / evaluated / wishlist` status per entry.
- [Skill curiosity shelf](https://daviddwlee84.github.io/agent-skills/catalog/curiosities/) — unusual or playful skills worth remembering without adding them to normal discovery or workflows.
- [Finance hub](https://daviddwlee84.github.io/agent-skills/catalog/domains/finance/) — covers `anthropics/financial-services`, `RKiding/Awesome-finance-skills`, the [Financial Datasets MCP](https://daviddwlee84.github.io/agent-skills/catalog/mcp/financialdatasets-ai/), and more.
- [Adding catalog entries workflow](https://daviddwlee84.github.io/agent-skills/workflows/adding-catalog-entries/) — how to record an external skill / MCP / domain decision.
