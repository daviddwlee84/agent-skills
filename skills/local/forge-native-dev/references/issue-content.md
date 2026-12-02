# Writing the issue body

This file is the single source for what goes *into* an issue. Whether to open
one at all is the scope gate in `SKILL.md`.

An issue is read later, often by an agent that takes it as the input for the
work. Whatever the body says, that reader will act on. A solution that was
written down when the issue was filed, before anyone checked it, reads exactly
like a requirement, and at implementation time it is a distraction at best and a
wrong turn at worst. So the body records what is known and what done looks
like, and leaves the design to whoever does the work.

## Rules

1. **The body holds facts.** What was observed, error messages and log lines
   verbatim, how to reproduce it, who or what is affected, and links to the
   evidence.
2. **No unverified solution.** Do not write a proposed solution, an
   implementation plan, a list of files to change, or a library to use. The one
   exception is when the approach *is* the requirement: someone with the
   authority to decide has fixed it. Then state it as a constraint and say who
   set it ("Constraint from the maintainer: must keep the v1 config format").
3. **Every claim is either backed or marked.** Back it with command output, a
   link, or a commit. If you could not confirm something, say "not confirmed".
   Do not state a guess as a conclusion, and do not name a root cause you did
   not verify.
4. **"Done when" describes an observable result, not steps.** "Search returns
   the first page in under one second on the 10k-item fixture", not "add a
   LIMIT clause and an index".
5. **Keep it short.** The body should fit on one screen. Long research stays in
   an in-repo note (for example `backlog/`) or a Discussion, and the issue links
   to it.
6. **Unverified ideas stay out of the body.** Usually leave them out
   altogether. If one is worth keeping, post it as a separate comment that
   starts with `Unverified:`, so the reader can tell it apart from the facts.
7. **Do not rewrite the body as the discussion moves.** Triage changes the
   classification, labels, relationships, and state. New findings go in a
   comment. Edit the body only to correct a fact that turned out wrong, or when
   the author asks.
8. **Put dependencies in the forge's relationship, not only in prose.** Use
   "blocked by" (GitHub) or "blocked by / blocks" linked items (GitLab) where
   the forge offers it, so a closed blocker drops out by itself.
9. **Close with a one-line reason.** Completed: name the PR. Not planned: say
   what made it unnecessary. Duplicate: point at the surviving issue and move
   anything it lacks into a comment there.

## Body shapes

Bug:

```markdown
## What happens
<observed behaviour, error text verbatim>

## Reproduce
<steps or command>

## Expected
<what should happen instead>

## Environment
<versions that matter>

## Done when
<observable result>
```

Anything else (feature, chore, refactor):

```markdown
## Problem
<the current situation and who it affects>

## Evidence
<verbatim output, measurements, links>

## Done when
<observable result>
```

A section with nothing to say is deleted, not filled in.

## Example

Filed with a design baked in:

```markdown
Add dark mode toggle

User preference, persist in localStorage. Add a ThemeContext and a toggle in
the navbar, use CSS variables for colors.
```

Nobody checked that `localStorage` is the right store (the app may already sync
preferences to the server), that a context is needed, or that the navbar is
where users look. The implementer now has to either follow those choices or
work out which of them were real requirements.

The same issue as facts:

```markdown
Add dark mode toggle

## Problem
The app has only a light theme. Three users asked for a dark one (#31, #37,
support thread linked below). The OS-level dark setting is ignored: with
macOS set to dark, the app still renders light (Safari 18, Chrome 131).

## Evidence
- #31, #37
- https://example.com/support/thread/812

## Done when
- A user can switch between light and dark and the choice is still there after
  reloading the page.
- With no choice made, the app follows the OS setting.
```

## Carrying over an existing backlog

When an item moves from `TODO.md` or a `backlog/` document into an issue, bring
across the facts and the done-when. Leave the options table and any "decision"
that was never tested in the document, and link to it. An option that was
actually investigated can be mentioned as evidence ("tried X, failed with
`<error>`"); an option that was only imagined is not evidence.

## Templates already installed in a project

`forge-init.sh` copies the issue templates once and skips files that already
exist. A project initialised before these rules keeps its old templates,
including a "Proposed Solution" section. Re-run `forge-init.sh --force`, or edit
`.github/ISSUE_TEMPLATE/` / `.gitlab/issue_templates/` by hand.
