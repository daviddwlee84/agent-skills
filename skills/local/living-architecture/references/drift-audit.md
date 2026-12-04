# Drift audit and reconcile

`scripts/arch_audit.py` answers one question cheaply: **which model elements
should a person or agent re-read because the code moved?** It does not read
code semantics and never edits the model.

## Checks

| Check | Severity | Trigger | Usual fix |
|---|---|---|---|
| `missing-path` | error | `source` path does not exist (renamed/deleted, or an unknown `repo:` prefix) | Update `source`, or remove/rewire the element |
| `unknown-rev` | error | `checked_rev` not a commit in that repo (typo, unfetched, rewritten history) | Re-check and stamp a real commit |
| `stale` | warn | Commits touched `source` after `checked_rev` | Read `git diff <rev>..HEAD -- <path>`; update model if needed; stamp `latest_rev` |
| `missing-anchor` | warn | Code-backed kind without `source` | Add an anchor, or add the kind to `--anchorless-kinds` |
| `unmapped` | warn | A path matching `--expect` is not covered by any anchor | Model it, or narrow `--expect` |
| `unchecked` | info | Anchor without `checked_rev` | Stamp after review |

`--fail-on` (default `error`) decides which severities fail the exit code.

## Reconcile loop (agent)

1. `arch_audit.py --model architecture --json`; take findings with severity ≥ warn.
2. For each `stale` element: `git diff <checked_rev>..HEAD -- <source>`. Ask:
   did a boundary, interface, dependency or deployment change? Ignore refactors
   inside the box.
3. If the architecture changed: edit only the affected elements/relations, and
   say what changed in the PR body. If code contradicts an approved design,
   **do not redraw the design to match**: tag the edge, raise it with the user.
4. Stamp `checked_rev` with the finding's `latest_rev`.
5. `likec4 validate` + audit again.

## CI wiring

```yaml
- run: npx -y likec4@1.61.1 validate architecture
- run: python3 path/to/arch_audit.py --model architecture --fail-on error
# optional: fail when the generated Mermaid README is out of date
- run: |
    npx -y likec4@1.61.1 export markdown architecture
    git diff --exit-code -- architecture/README.md
```

Keep `stale` as a report (warn), not a gate: every feature PR would otherwise
need a model touch. Run `--fail-on warn` locally or on a schedule.

## Keeping it quiet

- Anchor narrowly (a service dir, not `src/`). Repo-root anchors (`'.'`) are
  stale on every commit; omit `checked_rev` on such umbrella elements.
- Use `--expect` for the handful of directories where a new entry really is
  new architecture (`services/*`, `apps/*`, `.github/workflows/*`).
- Stamp in a follow-up commit after review, never "pre-stamp" with a commit
  you are about to make (a commit cannot contain its own hash).
