# living-architecture

Keep **one architecture model in the repo** and render many views from it,
so people and agents stop redrawing the system from scratch every time the
code moves. Works for any single repo or multi-repo system: web services,
CLIs, data pipelines, ML systems, infrastructure.

The model is written in the [LikeC4](https://likec4.dev/) DSL (pinned
`likec4@1.61.1`). Elements that map to code carry a **source anchor** and the
commit at which someone last confirmed them, so a deterministic audit can say
what to re-check after a change. It cannot say whether the design is right.

| Surface | Question it answers |
|---|---|
| `assets/starter/` | "What does a minimal model look like?" (spec, model, overview, drill-down, dynamic flow, deployment) |
| `likec4 start` / `build` | "Can I click through it?" Local live preview or static site |
| `likec4 export markdown` | "Can reviewers see it on GitHub with no tooling?" Mermaid README |
| `likec4 export json` / `mcp` | "Can an agent query it without re-reading the codebase?" |
| `likec4 diff` | "What does this proposal add, remove, and which views change?" As-is / changes / to-be |
| `scripts/arch_audit.py` | "Which elements point at paths that moved, vanished, or were never anchored?" |

## Lifecycle

1. **Bootstrap** (only when asked): copy `assets/starter/` to `architecture/`,
   model boundaries and interfaces first, anchor code-backed elements, tag what
   is unconfirmed (`#inferred`, `#unknown`).
2. **Explore**: read the model, then open only the anchored paths.
3. **Change alongside code**: model edits ride in the same PR; planned work
   is `#proposed` or a `diff` block.
4. **Validate / publish**: `likec4 validate`, audit, build.
5. **Audit / reconcile**: re-read stale elements, update only what changed,
   stamp `checked_rev` with the audit's `latest_rev`.

```bash
npx -y likec4@1.61.1 validate architecture
python3 skills/local/living-architecture/scripts/arch_audit.py --model architecture --expect 'services/*'
npx -y likec4@1.61.1 build architecture -o dist/architecture --use-hash-history --base /<repo>/architecture/
```

## Gotchas worth knowing up front

- A diagram that renders is not a correct diagram: `validate` checks the DSL,
  the audit checks anchors; neither proves code behaves as drawn.
- Static hosting under a subpath needs `--use-hash-history` and `--base`;
  otherwise deep links 404 on GitHub Pages.
- Anchor narrowly; a repo-root anchor is stale on every commit.
- Private by default: never publish a private system's model to a public site.

## Dogfood

This repository models itself in [`architecture/`](https://github.com/daviddwlee84/agent-skills/tree/main/architecture);
see [Architecture model](../reference/architecture.md) and the
[live viewer](https://daviddwlee84.github.io/agent-skills/architecture/).

## See also

- [Source](https://github.com/daviddwlee84/agent-skills/tree/main/skills/local/living-architecture)
- [`superproject-workspace`](superproject-workspace.md): same install group (`07-workspace-architecture`); its repo map and pinned gitlinks feed a multi-repo model.
- [`project-knowledge-harness`](project-knowledge-harness.md): ADRs, backlog and pitfalls the model links to.
