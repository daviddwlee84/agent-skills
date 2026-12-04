# Modeling conventions

## Granularity

Model what a newcomer needs to navigate, not every module:

- **Actors**: people and other systems that start things.
- **Systems**: things with an owner and a boundary (your product, a partner API).
- **Deployable / runnable units**: services, jobs, UIs, CLIs, scheduled workflows.
- **State**: datastores, queues/topics, buckets, important files (manifests, schemas).
- **Libraries** only when several units share them and changes ripple.
- **External**: third-party services, SaaS, upstream repos, registries.

Rule of thumb: if two people would draw the same box at a whiteboard, model it.
If only the author of a module would, link to code docs instead.

## IDs

- IDs are camelCase, short and **stable**: views, links, diffs and audits all
  refer to them. Rename the title, not the ID.
- Nest children under their parent (`shop.api`), so the FQN shows ownership.
- Do not encode status, version or owner into an ID; use tags/metadata.

## Element body

```likec4
api = service 'Orders API' {
  technology 'Python, FastAPI'
  description 'Accepts orders and publishes order events'
  link https://github.com/org/shop/tree/main/services/api 'code'
  link ../docs/adr/0007-orders.md 'ADR-7'
  metadata {
    source 'services/api'        // repo-relative; `repo:path` in a multi-repo model
    checked_rev '1a2b3c4d5e6f'   // commit last confirmed against code
  }
}
```

- `link` is for humans (clickable in the viewer); `metadata source` is for the audit.
  For a public static site use absolute URLs; relative links resolve against
  the model file and only work locally.
- Keep `description` to one line. Long reasoning belongs in an ADR or doc you link to.

## Relationships

- Title with a verb from the source's point of view: `api -> db 'reads/writes'`.
- Put protocol/format in `technology` (`'HTTPS/JSON'`, `'Kafka'`, `'S3 parquet'`).
- One relationship per meaningful interaction; do not draw "uses" for every import.
- Tag evidence on relationships too (`#static`, `#inferred`); see `evidence-and-status.md`.

## Views

| View | Purpose | Notes |
|---|---|---|
| `index` | Overview: actors, systems, externals | Keep under ~15 boxes |
| `view x of system` | Drill-down per system/container | `include *` scopes to children + neighbours |
| `dynamic view` | One flow: request, job run, deploy, failure path | Numbered steps; has a sequence variant |
| `deployment view` | Where units run | Needs a `deployment { }` model |
| Focused views | "Everything around the queue" | `include -> queue ->` |

Prefer several scoped views over one big one. Use `exclude` to keep a view on
topic (e.g. the consumer side lives in its own view). Add a `description` to
every view; it shows in the viewer's index.

## Specification

Start from `assets/starter/specification.c4` and rename kinds to the team's
words (`service`, `job`, `datastore`, `queue`, `ui`, `library`, `external`).
Shapes worth knowing: `person`, `storage`, `queue`, `browser`, `mobile`,
`document`, `cylinder`, `rectangle`.

## Splitting large models

- One file per system under `architecture/`, plus shared `specification.c4`.
- `extend <fqn> { … }` adds children/relations to an element defined in another file.
- For very large estates, separate LikeC4 projects per repo can be composed, but
  start with one model per workspace until a concrete pain shows up.
