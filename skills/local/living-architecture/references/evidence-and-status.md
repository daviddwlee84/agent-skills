# Evidence and status

A drawn edge looks equally true whether someone read it in the code, saw it in
production logs, or guessed it. Make the difference visible.

## Two independent axes

**Implementation status** (is it built?):

| Tag | Meaning |
|---|---|
| `#proposed` | Designed, not started (or lives only in a `diff`) |
| `#in-progress` | Being built on a branch |
| *(no tag)* | Implemented: default for anything in `model { }` |
| `#verified` | Behaviour confirmed by tests / review against this element |
| `#deployed` | Running in an environment (also shown by a deployment view) |

**Evidence status** (how do we know?):

| Tag | Meaning |
|---|---|
| *(no tag)* + `source` | Read in code at `checked_rev` |
| `#declared` | Stated in config/docs/IaC, not traced in code |
| `#static` | Found by a static scan (imports, manifests, schemas) |
| `#runtime` | Observed at runtime (logs, traces, lineage) |
| `#inferred` | Agent/human inference: plausible, unconfirmed |
| `#unknown` | We know something is there, not how |

Missing runtime evidence is not proof an edge is absent; tag `#unknown`, do
not delete.

## Anchors

```likec4
metadata {
  source 'services/api'      // where the truth lives
  checked_rev '1a2b3c4d'     // commit at which someone confirmed it
}
```

- `source`: narrowest path (file or dir) that defines the element. Multi-repo: `'name:path'`.
- `checked_rev`: set only after actually reading the code at that revision;
  use the `latest_rev` that `arch_audit.py` prints for the path.
- Actors and externals usually have no anchor (`--anchorless-kinds`).
- Add extra keys freely (`owner`, `runbook`, `schema`); LikeC4 shows metadata in
  the element details panel.

## Make weak evidence look weak

```likec4
views {
  style element.tag = #inferred { border dashed  opacity 60% }
  style element.tag = #unknown  { border dotted  opacity 40% }
  style element.tag = #proposed { color amber    border dashed }

  view index {
    include *
    include * -> * where tag is #inferred or tag is #unknown with {
      line dotted
      color muted
    }
  }
}
```

## What each check proves

| Check | Proves | Does not prove |
|---|---|---|
| `likec4 validate` | DSL parses, references resolve, layouts current | anything about the code |
| `arch_audit.py` | anchors exist; whether code moved since review | that the model matches behaviour |
| Model-level rules (e.g. "every service has an anchor") | the model obeys the rule | production code obeys it |
| Tests / runtime traces linked from an element | that behaviour, at that revision | other paths |

When reporting, name the check that ran.
