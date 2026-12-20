# private-context-hub

Keep a private, long-running team's scattered context in **one place agents
recall before asking**: which machine is which, who owns what, what was decided
in last week's meeting, whether a fact is still true or was superseded.

It is meant for private, multi-person projects that run for months. A solo or
short project is better served by `project-knowledge-harness` alone.

| Surface | Question it answers |
|---|---|
| `context/` catalog (entities, relations, observations, evidence + `schema.json`) | "What do we know about X, since when, and based on what?" |
| `scripts/context_catalog.py` | `init`, `search`, `show --depth`, `validate`, `stats`, `intake` (offline, schema-driven) |
| `scripts/check_private.py` | "Is this repository private?" Refuses public ones (exit 3) |
| `references/source-intake.md` | "How does a chat thread, meeting or ticket get in?" Pointer plus decision |
| `references/meetings-plaud.md` | "How do Plaud / Plaud-Companion summaries become records?" |
| `references/machines.md` | "The box is `gpu` on my laptop and `acme-gpu` on CI. Which is it?" |
| `references/chat-retrieval.md` | "How do we put a Discord/Slack bot on top without leaking?" |

## Model

- **Entities** have a stable ID (`machine.gpu-box`) and aliases; names resolve
  case- and width-insensitively, plus schema-listed properties such as
  per-machine SSH aliases, Tailscale names and Longarm worker names.
- **Relations** are typed edges whose legal endpoints the schema declares.
- **Observations** are dated statements with a status: `confirmed`, `reported`
  (someone said so) or `hypothesis` (an inference). Conflicts are kept;
  `superseded_by` is allowed only for the same topic and subjects.
- **Evidence** is a bounded snapshot or a pointer (`chat`, `meeting`,
  `tracker`, `transcript`, `file`, `command`, `user`, `web`). Raw transcripts and
  chat exports stay in their own systems.

```bash
python3 skills/local/private-context-hub/scripts/check_private.py
uv run --script skills/local/private-context-hub/scripts/context_catalog.py init
uv run --script skills/local/private-context-hub/scripts/context_catalog.py show gpu --depth 2
uv run --script skills/local/private-context-hub/scripts/context_catalog.py intake summary.md \
  --source meeting:plaud-companion/<id> --subject project.billing --topic billing-release
```

## Gotchas worth knowing up front

- Private repositories only; a public fork makes it public.
- A dated observation is not a live check: confirm with `ssh -G`, `tailscale
  status`, the running system or the tracker before acting.
- Credential references only, never secrets. People by role, not contact details.
- A chat bot over the hub needs tiers enforced on the server, not in the prompt.

## Related

All companions are optional; the hub runs on its own and only recommends them.

- [`superproject-workspace`](superproject-workspace.md) and
  [`living-architecture`](living-architecture.md): same install group
  (`07-workspace-architecture`).
- [`project-knowledge-harness`](project-knowledge-harness.md) for TODO, backlog
  and pitfalls; [`agent-history-hygiene`](agent-history-hygiene.md) for
  transcripts and plans; [`zensical-site-bootstrap`](zensical-site-bootstrap.md)
  for a docs site.
- Longarm / lazylongarm skills (installed by their own CLIs) for running work on
  the machines the catalog describes.
