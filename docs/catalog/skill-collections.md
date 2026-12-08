# External skill collections

Curated index of upstream skill collections, marketplaces, and adjacent
projects we track. Most are *not* vendored into this repo — listing them
here gives the manual-install path and a recorded vendoring decision.

This page replaces the historical [`Collections.md`](https://github.com/daviddwlee84/agent-skills/blob/main/Collections.md)
at repo root (kept as a stub for backlink stability) and absorbs the
"Resources" section that used to live in [`README.md`](https://github.com/daviddwlee84/agent-skills/blob/main/README.md).

--8<-- "_snippets/external-install.md"

## Skills managers

The CLIs / runtimes that install and discover agent skills. The install
snippet at the top of this site uses the first one.

| Tool | Upstream | Status | Notes |
|---|---|---|---|
| `npx skills` | [`vercel-labs/skills`](https://github.com/vercel-labs/skills) | `vendored`-as-tool | The CLI this repo standardizes on. See [npx skills metadata model](../reference/npx-skills-metadata.md) for how `marketplace.json` drives the grouped picker. |
| The Agent Skills Directory | [`skills.sh`](https://skills.sh/) | `evaluated` | Hosted directory of `npx skills`-compatible skills. Useful for discovery. |
| Skill.Fish | [`knoxgraeme/skillfish`](https://github.com/knoxgraeme/skillfish) ([site](https://www.skill.fish/)) | `evaluated` | Alternative skill manager. Not used here; tracked for awareness. |

## General-purpose collections

Multi-skill repos covering broad engineering / authoring topics. Several
are partially vendored (specific skills cherry-picked into
[`vendor.yaml`](https://github.com/daviddwlee84/agent-skills/blob/main/vendor.yaml)).

| Collection | Upstream | Status | Notes |
|---|---|---|---|
| Anthropic's first-party skills | [`anthropics/skills`](https://github.com/anthropics/skills) | `vendored` (partial) | We vendor `skill-creator`, `frontend-design`, `webapp-testing`, `mcp-builder`. |
| Vercel Labs agent skills | [`vercel-labs/agent-skills`](https://github.com/vercel-labs/agent-skills) | `vendored` (partial) | We vendor `web-design-guidelines` into `fullstack-nextjs` series. |
| Vercel plugin skills | [`vercel/vercel-plugin`](https://github.com/vercel/vercel-plugin) | `vendored` (partial) | We vendor `nextjs`, `shadcn`, `react-best-practices`, `vercel-storage` into `fullstack-nextjs` series. |
| Supabase agent skills | [`supabase/agent-skills`](https://github.com/supabase/agent-skills) | `vendored` (partial) | We vendor `supabase` and `supabase-postgres-best-practices` into `fullstack-nextjs` series. |
| marimo team skills | [`marimo-team/skills`](https://github.com/marimo-team/skills) | `vendored` (partial) | We vendor `marimo-notebook`, `streamlit-to-marimo`, `anywidget`. |
| Streamlit agent skills | [`streamlit/agent-skills`](https://github.com/streamlit/agent-skills) | `wishlist` | Not yet evaluated; mirrors the marimo-team pattern. |
| Matt Pocock's skills | [`mattpocock/skills`](https://github.com/mattpocock/skills) | `vendored` (partial) | We vendor the 15-skill end-to-end flow (grill → spec → tickets → implement → review) into the `engineering-fundamentals` series — see [`reference/mattpocock-skills.md`](../reference/mattpocock-skills.md) for the flow, the full list, and what we skip. |
| GarryTan / OpenClaw skills | [`garrytan/gstack`](https://github.com/garrytan/gstack) | `vendored` (partial) | We vendor 4 skills into `product-planning` series. |
| poteto's pstack | [`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack) | `evaluated` | Lauren Tan's 56-skill Cursor plugin (`poteto-mode` router with 23 playbooks, 24 `principle-*` skills, 2 agents). Not vendored: skills read siblings and `../../docs/harness/` (which our per-skill sync doesn't copy), and upstream ships several commits a day. Claude Code has an official generated [harness tree](https://github.com/cursor/plugins/tree/main/harness/pstack/claude-code); install with `/plugin marketplace add cursor/plugins` then `/plugin install pstack@cursor-plugins`. No official Codex/OpenCode build. Use a community port: [`Go7hic/ystack`](https://github.com/Go7hic/ystack), [`TheOnlyFusionCube/potetos-for-everyone`](https://github.com/TheOnlyFusionCube/potetos-for-everyone), or [`kashyab12/uni-pstack`](https://github.com/kashyab12/uni-pstack). If we revisit, `unslop`, `benchmark-checklist`, and `blast-radius` are the only standalone skills. |
| Warp Oz skills | [`warpdotdev/oz-skills`](https://github.com/warpdotdev/oz-skills) | `vendored` (partial) | 6 of 15 vendored — see [`reference/warp-oz-skills.md`](../reference/warp-oz-skills.md) for what was skipped and why. |
| 199-biotechnologies deep-research | [`199-biotechnologies/deep-research`](https://github.com/199-biotechnologies/deep-research) | `vendored` | Single-skill series. See [`reference/deep-research-landscape.md`](../reference/deep-research-landscape.md). |
| Cloudflare security-audit | [`cloudflare/security-audit-skill`](https://github.com/cloudflare/security-audit-skill) | `vendored` | Single-skill repo; flat `security-audit` in its own `security` picker group. See [`skills/security-audit.md`](../skills/security-audit.md). |
| thesysdev OpenUI skill | [`thesysdev/skills`](https://github.com/thesysdev/skills) | `vendored` | Single-skill repo; flat `openui` in the `generative-ui` picker group. Gateway-first by default. See [`skills/openui.md`](../skills/openui.md). |
| The Minimalist Entrepreneur skills | [`slavingia/skills`](https://github.com/slavingia/skills) | `evaluated` | Skills based on Sahil Lavingia's [The Minimalist Entrepreneur](https://www.amazon.com/Minimalist-Entrepreneur-Great-Founders-More/dp/0593192397). Persona-style; useful as a model for opinionated single-author skill packs. |
| `last30days` topic synthesizer | [`mvanhorn/last30days-skill`](https://github.com/mvanhorn/last30days-skill) | `evaluated` | Researches a topic across Reddit, X, YouTube, HN, Polymarket, web → grounded summary. |

## Domain-specific collections

Domain-focused skill packs and plugin marketplaces — see the
corresponding [domain hub](domains/index.md) for cross-references.

| Collection | Upstream | Status | Domain | Notes |
|---|---|---|---|---|
| Claude for Financial Services | [`anthropics/financial-services`](https://github.com/anthropics/financial-services) | `wishlist` | [Finance](domains/finance.md) | Massive marketplace: 11 named agents, 7 vertical plugins, partner plugins (LSEG, S&P Global). 21.5k ⭐. |
| Awesome Finance Skills | [`RKiding/Awesome-finance-skills`](https://github.com/RKiding/Awesome-finance-skills) | `wishlist` | [Finance](domains/finance.md) | 8 plug-and-play finance skills (news, stock data, sentiment, forecasting, signal tracking, viz, reporting, web search). |
| AI Research Skills library | [`Orchestra-Research/AI-research-SKILLs`](https://github.com/Orchestra-Research/AI-research-SKILLs) | `wishlist` | [AI/ML Research](domains/ai-ml-research.md) | 98 skills across 23 categories — full research lifecycle. Has its own npm wrapper: `npx @orchestra-research/ai-research-skills`. |
| Knowledge Work Plugins | [`anthropics/knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins) | `wishlist` | [Knowledge Work](domains/knowledge-work.md) | 11 job-function plugins (sales, legal, finance, data, bio-research, etc.). 12.1k ⭐. |
| [BAMA — Build Any Mac App](#bama) | [`daveebbelaar/bama`](https://github.com/daveebbelaar/bama) | `evaluated` | Native macOS apps | Swift and SwiftUI development for standalone Mac apps. Not vendored. |

### BAMA

Start with the guide that matches what you're building:

- [Swift and SwiftUI](https://github.com/daveebbelaar/bama/tree/main/skills/code/swift-swiftui) — concurrency, state, SwiftData, and AppKit bridges.
- [Native Mac design](https://github.com/daveebbelaar/bama/tree/main/skills/design/mac-design) — windows, sidebars, toolbars, menus, and Settings.
- [macOS integrations](https://github.com/daveebbelaar/bama/tree/main/skills/code/os-integrations) — menu bar apps, global hotkeys, and floating windows.

The full upstream workflow targets macOS 26+ and Xcode 26+. See the
[upstream installation instructions](https://github.com/daveebbelaar/bama#install)
for use in a Mac app project. For a Raycast extension, see
[`raycast-extension-dev`](../skills/raycast-extension-dev.md) instead.

## Articles & adjacent reading

| Title | Source | Notes |
|---|---|---|
| [Building Agent Skills with skill-creator](https://medium.com/google-cloud/building-agent-skills-with-skill-creator-855f18e785cf) | Google Cloud / Medium | Walkthrough of the [`skill-creator`](../skills/skill-creator.md) workflow (vendored). |
| [Introducing: React Best Practices](https://vercel.com/blog/introducing-react-best-practices) | Vercel blog | Pairs with the vendored [`react-best-practices`](../skills/react-best-practices.md) skill. |
| [Six skills for financial service professionals](https://claude.com/resources/tutorials/claude-for-financial-services-skills) | Claude resources | Cross-listed in [Finance](domains/finance.md). |

## Skill candidates (under evaluation)

Reference projects that *could* become a vendored skill or inform a local
one — not formally evaluated yet.

| Candidate | Upstream | Status | Notes |
|---|---|---|---|
| Wookstar Tampermonkey plugin | [henkisdabro/wookstar-claude-plugins](https://github.com/henkisdabro/wookstar-claude-plugins/tree/main/plugins/tampermonkey) | `skipped` | Prefer the owned [userscript-development](../skills/userscript-development.md) workflow for cross-manager lifecycle, fixtures and actual extension comparison; reviewed API reference remains an alternative. |
| xixu-me userscript skill | [skills.sh listing](https://skills.sh/xixu-me/skills/develop-userscripts) | `evaluated` | Listing reviewed; canonical repo API returned 404 on 2026-09-09. Installation unverified. |
| andradeatdev userscript creator | [skills.sh listing](https://skills.sh/andradeatdev/skills/userscript-creator) | `wishlist` | Content not reviewed; canonical repo API returned 404 on 2026-09-09. |
| 12-factor agents | [`humanlayer/12-factor-agents`](https://github.com/humanlayer/12-factor-agents) | `skipped` | Canonical methodology, not an installable skill. Not vendored; it is the attributed CC BY-SA source for the local [`12-factor-agent-design-review`](../skills/12-factor-agent-design-review.md) skill. |
| `agent-architecture-analysis` | [`existential-birds/beagle`](https://github.com/existential-birds/beagle/tree/main/plugins/beagle-analysis/skills/agent-architecture-analysis) | `skipped` | Useful evidence gates, but its rubric hard-codes Python/Pydantic/Jinja/REST implementation choices. The framework-neutral evidence pattern is cited as an extension in the local skill. |
| 12-factor agent skill pack | [`tika/12-factor-agent-skills`](https://github.com/tika/12-factor-agent-skills) | `skipped` | Useful design/review/debug decomposition, but single-skill installs risk missing cross-skill references and the heuristic scanner can report its own source as evidence. Cited as an extension, not vendored. |
| The Twelve-Factor App | [12factor.net](https://12factor.net/) | `evaluated` | Original 12-factor manifesto. Inspiration source, not a skill. |
| `agent-skill-creator` | [`FrancyJGLisboa/agent-skill-creator`](https://github.com/FrancyJGLisboa/agent-skill-creator) | `wishlist` | Alternative authoring tool; compare with our [`skill-author`](../skills/skill-author.md) + vendored `skill-creator`. |
| `find-skills` | [`vercel-labs/skills/find-skills`](https://skills.sh/vercel-labs/skills/find-skills) | `evaluated` | Discovery skill from `vercel-labs/skills`. Useful pattern. |

## Go CLI/TUI candidates

Reviewed **2026-09-20** using the skills.sh directory, `npx skills@1.7.0 find`,
upstream skill contents, and GitHub repository metadata. Counts below are a
dated discovery snapshot, not evidence that a skill produces correct code.
We chose the standalone owned [go-cli-tui](../skills/go-cli-tui.md) integration;
its canonical source now lives in [awesome-lazy-tools](https://github.com/daviddwlee84/awesome-lazy-tools/tree/main/skills/go-cli-tui).
These candidates are optional alternatives, not installed dependencies.

| Candidate | Status | Snapshot and decision | Manual install |
|---|---|---|---|
| [samber/golang-cli](https://github.com/samber/cc-skills-golang/tree/19a0626ae8565d27a7b7bdf59d8d99d94d7e284c/skills/golang-cli) | `skipped` | ~38K installs; repo 3,284 stars; MIT. Useful CLI foundation, but lacks the combined dashboard/wizard UX; first-party integration also checks terminal detection and Cobra hook ordering explicitly. | `npx skills@1.7.0 add samber/cc-skills-golang --skill golang-cli` |
| [hyperb1iss/tui-design](https://github.com/hyperb1iss/hyperskills/tree/5c2f96185a7ea1f9a3e9e397b1687f674c4c8c36/skills/tui-design) | `skipped` | ~1.2K installs; repo 33 stars; MIT. Closest UX overlap, but framework-neutral; choose first-party Go/wizard integration instead of a required second skill. | `npx skills@1.7.0 add hyperb1iss/hyperskills --skill tui-design` |
| [ggprompts/bubbletea](https://github.com/ggprompts/tfe/tree/b71818c5c92d8b45980eda352969817e6284cd91/.claude/skills/bubbletea) | `skipped` | 464 installs; repo 21 stars; MIT. Layout ideas are useful, but older APIs and byte-slicing truncation do not meet the chosen version/Unicode contract. | `npx skills@1.7.0 add ggprompts/tfe --skill bubbletea` |

[Charm](https://charm.land/) and its [official repositories](https://github.com/charmbracelet)
are `evaluated` library/tool sources, not installable agent skills. The owned skill includes
a need-to-tool map and version checks; it does not vendor these libraries.

## Vendoring policy

We vendor a skill when:

1. The upstream has stable canonical authority (Vercel for Next.js, Supabase for Supabase, etc.).
2. The skill fills a gap not already covered by another vendored or local skill.
3. The license is compatible with the [agentskills.io specification](https://agentskills.io/specification).

We **do not** vendor when:

- The upstream is itself a marketplace / collection (we cherry-pick instead).
- Plugin-format collections (e.g., `anthropics/knowledge-work-plugins`) require `claude plugin install` rather than `npx skills add` — we record them here for manual install.
- The skill duplicates an already-vendored one from a more authoritative source.
- The skill is too narrow for general use (host-specific, BigQuery-specific, etc.).

For the full workflow — including how to move an entry from `wishlist` →
`deferred` → `vendored` — see
[Adding catalog entries](../workflows/adding-catalog-entries.md).
