---
name: private-context-hub
description: 'Gather a team''s scattered working context into one private repository that agents recall before asking: a schema-validated JSON catalog of entities, relations, dated observations and evidence (machines, repos, deployments, roles, channels, decisions), intake contracts that turn chat threads, meeting notes (Plaud and similar recorders), tracker items and agent sessions into pointer-plus-decision records, multi-machine identity (SSH aliases per machine, Tailscale, Longarm workers), a privacy gate, and the security pattern for a read-only chat bot (Discord, Slack, Teams) over the hub. Use when a project is private, multi-person or long-running (months to a year) and context lives in chat, meetings, trackers and heads; when the user asks to record what was decided, who owns what, which machine is which, or to recall "what did we decide about X"; when setting up or extending a context/ catalog; incl. "context 散落各處 / 會議記錄整合 / 機器關係 / 歷史決策".'
---

# private-context-hub

A long project leaks context into places agents cannot read: chat threads,
meeting recordings, tracker comments, someone's SSH config, someone's memory.
Each new session re-asks the same questions, and old answers are mistaken for
current ones.

This skill keeps **one private hub** for that context:

1. **Catalog** — a typed graph in `context/` (JSON, one record per file, the
   repo's own `schema.json`): *entities* with stable IDs and aliases,
   *relations* between them, dated *observations* (`confirmed`, `reported`,
   `hypothesis`) and the *evidence* each rests on.
2. **Intake** — a contract for every outside source: keep the original where it
   lives, bring in a pointer plus the extracted decision or fact.
3. **Recall** — agents search the catalog first, then confirm changing facts
   against their authority (the running system, `ssh -G`, the tracker).
4. **Surfaces** — TODOs, transcripts, architecture, docs sites and multi-repo
   layout are handled by companion skills when installed (see Routing).

It works on its own: everything it needs is in `scripts/` and `assets/`.

## When to use

- Private repository, several people or machines, expected life of months or more.
- Decisions and facts arrive through chat, meetings and trackers, not only commits.
- Questions like "what did we decide about X", "who owns Y", "which box is `gpu`
  on my laptop vs on the CI host", "is this still true or was it superseded".
- Adding a chat bot that answers from team knowledge without leaking private context.

## When NOT to use

- A solo or short project: `project-knowledge-harness` (TODO/backlog/pitfalls) is enough.
- A multi-repo workspace of tools or libraries whose facts live in each repo
  (no machines, deployments, meetings or decisions to track): `superproject-workspace` alone.
- A **public** repository. The hub records people's roles, machines and
  decisions; it belongs in a private repo. `scripts/check_private.py` refuses public ones.
- Live inventory or monitoring. The catalog records what was seen and when; it is
  not a health check and does not replace SSH config, Tailscale or a CMDB.

## Gate: private, and an explicit ask

Before creating or extending `context/` run:

```bash
python3 <skill-dir>/scripts/check_private.py            # 0 ok, 3 public, 4 unknown
```

Exit 3: stop and tell the user. Exit 4 (self-hosted forge, no remote): ask the
user to confirm the hosting is private, then rerun with `--assume-private`.
Creating the catalog changes the repo, so do it only when asked. Reading,
searching and validating an existing catalog need no ask.

## Commands

`cat` below means `uv run --script <skill-dir>/scripts/context_catalog.py`
(PEP 723, pins `jsonschema`; no network, never runs recorded commands). It finds
the nearest ancestor with `context/schema.json`; pass `--root` otherwise.

| Command | Purpose |
|---|---|
| `cat init [--dry-run]` | create `context/{entities,relations,observations,evidence}/` and copy `assets/schema.starter.json` |
| `cat search <text> [--type observation]` | substring search over every record, with status and date |
| `cat show <id-or-alias> [--depth 2] [--since YYYY-MM-DD]` | entity, neighbours, their observations (oldest first) and evidence |
| `cat validate [--json]` | schema + graph checks; exit 1 when invalid, warnings for ambiguous aliases |
| `cat stats [--stale-days 90] [--hypothesis-days 30]` | growth by month, open old hypotheses, stale reviews, uncited evidence |
| `cat intake <summary.md> --source <kind>:<ref> --subject <id> --topic <t>` | draft an evidence + observation pair from a Markdown summary; prints unless `--write` |

Exit codes: 0 ok, 1 invalid / no match / error, 2 ambiguous name (candidates listed).

## Workflow

### 1. Bootstrap (on request)

1. Run the gate. Read README, AGENTS.md/CLAUDE.md and any existing notes.
2. `cat init`, then rename kinds and predicates in `context/schema.json` to the
   team's own words. Keep envelopes closed (`additionalProperties: false`) and add
   each property together with its validation. See `references/catalog-model.md`.
3. Seed the few entities people ask about most: the organisation and teams, the
   repositories, the machines (`references/machines.md`), the chat channels, and
   standing decisions. Every record cites evidence; a user statement is evidence
   of kind `user` and makes the observation `reported`.
4. Copy `assets/context-README.md` to `context/README.md` and merge
   `assets/AGENTS-snippet.md` into the repo's AGENTS.md/CLAUDE.md.
5. Recommend companion skills that fit the scale (Routing). Name them and their
   install command; do not install them yourself.

### 2. Capture (in the same task that learned it)

- New durable context from the user → `reported` observation with `user` evidence.
- An inference you made → `hypothesis`. Never promote it to `confirmed` without
  evidence from the authority.
- Chat thread, meeting, tracker item → `references/source-intake.md`. For meeting
  recorders see `references/meetings-plaud.md`.
- Reuse stable IDs; add new names to `aliases`, not new entities.
- A change of fact is a new observation. Set `superseded_by` on the old one only
  when the new one replaces it for the **same topic and subjects**.

### 3. Recall (before asking the user)

`cat search <term>`, then `cat show <id> --depth 2`. Read old and new
observations together. Then confirm anything that can change against its
authority (`ssh -G <alias>` on the machine you are on, the deployed version, the
tracker). A dated observation is not a live check.

### 4. Validate and hand off

`cat validate` before every commit that touches `context/`; `cat stats` now and
then to find hypotheses to resolve and entities to re-review.

## Routing to companion skills (all optional)

Check your own skill list; never scan the disk for skills. If the companion is
missing, apply the one-line fallback and mention the skill to the user once.

| Need | Companion skill | Fallback without it |
|---|---|---|
| TODO / backlog / pitfalls | `project-knowledge-harness` | `TODO.md` lines link to observations; traps go in `pitfalls/<symptom>.md` |
| Experiments and findings | `experiment-knowledge-harness` | one observation per finding, evidence = report path |
| Agent transcripts and plans in commits | `agent-history-hygiene` | commit plans with the change; never commit secrets in transcripts |
| Several repositories | `superproject-workspace` | record each repo as a `repository` entity with `repo_url` |
| Architecture diagram | `living-architecture` (LikeC4) | `depends_on` / `deploys` relations; draw Mermaid on demand |
| Docs site over the hub | `zensical-site-bootstrap` | keep Markdown in `docs/`; link from records |
| Running work on other machines | `longarm`, `lazylongarm` | record machines and routes only (`references/machines.md`) |

Install lines to suggest (one skill at a time, not the whole collection):
`npx skills@latest add daviddwlee84/agent-skills/skills --skill <name>`;
Longarm's skills come from their CLIs: `longarm skill` and `lazylongarm skill sync`.
More in `references/routing.md`.

## Gotchas

- **Raw content stays at the source.** Transcripts, audio, full chat exports and
  logs do not go into the catalog. Store a pointer (`ref`, permalink) and the
  extracted decision. `intake` keeps no body text unless `--excerpt N` is given.
- **Names differ per machine.** `gpu` on one laptop is `acme-gpu` on another.
  Record aliases per viewpoint in `ssh_aliases`; resolve with `ssh -G` on the
  machine you are actually on. See `references/machines.md`.
- **Ambiguous aliases are warnings, not errors.** A word that names both a
  customer and a machine is fine; use the stable ID once `show` lists candidates.
- **No secrets, ever.** Credential *references* (an env var name, a secret
  manager path) only. No passwords, tokens, private keys, raw env dumps or
  unfiltered config. A private repo still gets cloned to laptops and CI.
- **People by role.** Record roles and chat handles, not emails, phone numbers or
  performance notes; the hub is read by agents and bots.
- **A bot over the hub needs tiers.** Its output is read by whoever is in the
  channel. Read `references/chat-retrieval.md` before wiring one up.
- **Growth.** A busy team adds dozens of observations a month. Use `topic` well,
  supersede deliberately and review `stats`; do not delete history to shrink it.

## References

- `references/catalog-model.md` — record types, IDs, status, supersession, schema evolution
- `references/source-intake.md` — chat, meeting, tracker, transcript and doc intake rules
- `references/meetings-plaud.md` — Plaud / Plaud-Companion adapter (and other recorders)
- `references/machines.md` — multi-machine identity: SSH config, Tailscale, Longarm
- `references/chat-retrieval.md` — read-only bot pattern (Discord, Slack, Teams, Work IQ)
- `references/privacy-gate.md` — why private, denylists, team-tier redaction
- `references/routing.md` — scale ladder and companion skill details
