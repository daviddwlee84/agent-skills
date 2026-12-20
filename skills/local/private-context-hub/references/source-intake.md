# Source intake

Rule: **the original stays where it lives; the hub gets a pointer and the
extracted fact or decision.** The source system keeps permissions, history and
search over the raw content; the hub keeps what an agent needs to act.

## Where each source goes

| Source | Original stays in | Into the hub | Status |
|---|---|---|---|
| Chat thread (Discord, Slack, Teams) | the chat platform | evidence `chat` with permalink as `ref`; observation with the decision/fact | `reported` |
| Meeting (Plaud, Otter, Teams recap, notes) | the recorder's library | evidence `meeting` with entry ID; decisions and action items in `data` | `reported` |
| Tracker (Linear, GitHub Issues, Jira) | the tracker | evidence `tracker` with issue key; only facts that outlive the ticket | `reported` / `confirmed` |
| Agent session (SpecStory, Claude/Codex plans) | the repo (via `agent-history-hygiene`) or local history | evidence `transcript` pointing at the file; the conclusion as observation | as appropriate |
| User statement in an agent session | — | evidence `user` describing what was said | `reported` |
| Command output, metrics query | the system | evidence `command` (recorded, not executed) with the bounded result in `data` | `confirmed` |
| Design doc, runbook | `docs/` | evidence `file`; link instead of copying | — |

Action items go to the tracker or TODO index, not into observations; the
observation may name the issue key.

## Capture checklist

1. Is this durable? Would someone ask about it in a month? If not, skip it.
2. Find the subjects: `cat search` for existing stable IDs. Create an entity
   only if nothing matches; otherwise add an alias.
3. Write the pointer (`ref` / `url`) precisely enough to reopen the original.
4. Summarise the decision or fact in one or two sentences, in the language the
   team uses. Do not paste the thread.
5. Status: `reported` unless you checked it. Date: when it was said/decided.
6. Does it replace an older observation on the same topic and subjects? Then
   set `superseded_by` on the old one; otherwise leave both.
7. `cat validate`.

## Drafting from Markdown

`cat intake` turns a Markdown summary into an evidence + observation pair:

```bash
cat intake notes.md --source chat:slack/C024BE91L/p1700000000000200 \
  --subject project.billing --topic billing-release            # prints drafts
cat intake notes.md ... --write                                 # writes after review
```

- Optional front matter: `title`, `date` (or `recorded_at`).
- Bullets under a heading named Decisions / 決策 / 結論 become
  `data.decisions`; under Action items / Next steps / 待辦 become
  `data.action_items`. The summary defaults to the decisions.
- No body text is kept unless `--excerpt N`.
- Unknown subjects, existing IDs and schema errors are reported and nothing is written.

Review the draft before `--write`: rename the slug if it is unclear and adjust
the summary so it stands on its own.

## From a chat bot

A bot that answers in chat can also *propose* captures ("record this decision?"),
but it should write a draft into a review queue (a branch, a PR, an inbox file),
not commit to the hub directly. See `chat-retrieval.md`.
