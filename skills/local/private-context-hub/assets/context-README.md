# Context catalog

Versioned records of what this team knows about its organisation, repositories,
machines, deployments, channels and decisions. It is not a live inventory: every
observation is dated and must be confirmed against its authority before acting.

## Recall

```sh
cat search <term>                 # every record, with status and date
cat show <id-or-alias> --depth 2  # entity, neighbours, observations, evidence
cat validate                      # before every commit touching context/
cat stats                         # growth, open hypotheses, stale reviews
```

`cat` = `uv run --script <path-to-private-context-hub>/scripts/context_catalog.py`
(or a `just context` / `make context` wrapper of this repo).

## Records

| Directory | Record |
|---|---|
| `entities/` | one thing per stable ID: kind, name, aliases, properties |
| `relations/` | one directed, typed edge between entities |
| `observations/` | one dated statement: `confirmed`, `reported` or `hypothesis` |
| `evidence/` | one bounded source snapshot or pointer (file, command, user, chat, meeting, tracker, transcript) |
| `schema.json` | the vocabulary and validation rules |

Filename = record ID + `.json`. IDs never change; renames go to `name`/`aliases`.

## Rules

- Raw chat, meeting transcripts and logs stay in their systems; record a pointer
  and the decision.
- User statements are `reported`; inferences are `hypothesis`; only checked facts
  are `confirmed`.
- Keep conflicting observations. `superseded_by` only for an explicit replacement
  on the same topic and subjects.
- No passwords, tokens, keys or raw configs; references only.
