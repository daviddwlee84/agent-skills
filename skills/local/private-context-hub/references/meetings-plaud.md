# Meetings: Plaud and other recorders

Meeting recorders produce three layers: audio, transcript, summary. Only the
**decisions and facts from the summary** enter the hub; the rest stays in the
recorder's own library, which already handles storage, sync and access.

| Layer | Where it stays | Why |
|---|---|---|
| Audio | recorder library / cloud | large, personal voices, consent scope |
| Transcript | recorder library | verbatim speech of people who agreed to a meeting, not to a repo |
| Summary | recorder library (canonical) | source of the extracted decisions |
| Decisions, facts, action items | hub (`evidence.data`, observation) | what agents need |

## Plaud-Companion adapter

[Plaud-Companion](https://github.com/daviddwlee84/Plaud-Companion) keeps a
portable library (default `~/.local/share/plaud-companion/library`):

```text
library/recordings/.../runs/<stage-run-id>/summary.md        # Companion-generated summary
library/recordings/external/plaud/<revision-uuid>/summary.md # imported Plaud summary (verbatim)
```

Find the paths with `plaud-companion paths --json` and an entry with
`plaud-companion inspect <recording-id> --json`. Then:

```bash
cat intake "<library>/recordings/.../summary.md" \
  --source meeting:plaud-companion/<recording-id> \
  --subject project.billing --topic billing-release \
  --title "Billing weekly 2026-02-03" --observed-on 2026-02-03
```

- Prefer a summary with an explicit Decisions section; ask the summary template
  for one ("## Decisions", "## Action items") so intake can pick them up.
- `--observed-on` is the meeting date, not the import date. Plaud-Companion keeps
  unknown recording times empty; then ask the user.
- Do not copy the summary file into the repo. The `ref` is enough to reopen it on
  any machine that has the library.
- Verify the summary against the user before `--write` when it carries a
  decision others will act on: speech-to-text and summarisers mishear names and numbers.

## Other recorders

Same contract: `--source meeting:<tool>/<stable-entry-id>`, decisions only.
Teams/Zoom recaps: use the meeting or recap URL as `url`. Hand-written notes:
`meeting:notes/<file-or-page-id>`.

## People and consent

Record participants by role (`role.*` entities) when that matters, not by full
name or contact details. Do not record who said what about a person. If a
meeting was confidential beyond the repo's readers, capture nothing.
