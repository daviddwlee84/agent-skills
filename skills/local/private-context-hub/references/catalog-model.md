# Catalog model

The catalog is a directory of JSON files, one record per file, named
`<id>.json`. The repository's own `context/schema.json` (JSON Schema 2020-12)
decides kinds, properties and legal relationships; `context_catalog.py` reads it
and never hard-codes a vocabulary.

## Record types

| Directory | Record | Answers | Required fields (starter) |
|---|---|---|---|
| `entities/` | a thing with identity | what is it, what is it called | `id`, `kind`, `name`, `aliases`, `description`, `properties`, `evidence`, `reviewed_on` |
| `relations/` | a directed, typed edge | how do two things relate | `from`, `predicate`, `to`, `description`, `evidence`, `reviewed_on` |
| `observations/` | a dated statement | what was seen, reported or suspected, when | `topic`, `subject_ids`, `status`, `observed_on`, `summary`, `values`, `evidence` |
| `evidence/` | a bounded source snapshot | where does that come from | `title`, `collected_on`, `source`, `data` |

Every record also carries `"$schema": "../schema.json"` (editor validation) and
`"schema_version": 1`.

## IDs and names

- ID = `<kind-or-type>.<slug>`: `machine.gpu-box`, `observation.billing-freeze-20260110`.
  ASCII, lowercase, stable. Renames change `name` and `aliases`, never the ID.
- Lookups normalise with Unicode NFKC + casefold, so full-width and case
  variants resolve. A stable ID always wins over an identical alias.
- Extra name sources come from properties listed in the schema's
  `x-alias-properties` (starter: `handles`, `ssh_aliases`, `tailscale_name`,
  `longarm_worker`). Object values (viewpoint → alias maps) contribute their values.
- An alias shared by two entities is a warning. `show` exits 2 with candidates;
  answer with the stable ID.

## Relationships

`predicate.enum` lists the verbs; `predicate.x-endpoints` says which entity
kinds may appear on each side. The validator rejects an illegal endpoint, a
missing entity, a duplicate edge and a self edge. Prefer narrow verbs with
distinct meanings over a generic `related_to`: "depends on at build time" and
"runs on" lead to different actions.

## Observation status

| Status | Meaning | Who sets it |
|---|---|---|
| `reported` | someone said so (user in chat, a meeting summary, a ticket) | intake, the default |
| `hypothesis` | an inference not yet checked | an agent's reasoning |
| `confirmed` | checked against the authority, evidence attached | after the check |

Do not promote silently. A confirmation is a new observation (or an edit that
adds the confirming evidence and says how it was checked).

## Time

`observed_on` (date) is required; add `observed_at` (date-time with zone) or
`time_range` when it matters. `collected_on` on evidence is when the snapshot
was taken, which may differ from when the event happened. Write absolute dates,
never "yesterday".

## Conflicts and supersession

Keep conflicting observations; recall shows them side by side, oldest first.
`superseded_by` means "this is replaced by that" and is allowed only when the
successor has the **same topic and the same subjects**; the validator enforces
this and rejects cycles. A newer date alone is not proof of correctness.

## Evidence sources (starter)

| `source.kind` | Fields | Notes |
|---|---|---|
| `file` | `path`, `revision?` | repository-relative; must exist |
| `command` | `command`, `host` | recorded, never executed by the CLI |
| `user` | `description` | what the person said and where |
| `web` | `urls` | public pages |
| `chat`, `meeting`, `tracker`, `transcript` | `ref`, `url?` | opaque pointer into the system that keeps the original |

Add source kinds the team uses (a metrics query, a dashboard) as new `oneOf`
branches with their own required fields.

## Evolving the schema

- Add a property and its validation in the same change; run `validate`.
- Adding kinds, predicates or optional fields is compatible. Removing or
  renaming them is not: bump `schema_version`, migrate every record in one
  commit, and say so in the commit message.
- Keep `$ref` local (`#/...`); the CLI refuses remote references so validation
  never fetches anything.
- Repo-specific checks (e.g. "every `repository` entity matches `.gitmodules`")
  belong in a small script of the repo's own, run beside `validate`.
