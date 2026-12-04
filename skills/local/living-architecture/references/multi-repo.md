# Multi-repo models

One model for the whole workspace, living in the outer repo (a
`superproject-workspace` superproject or home repo), with anchors prefixed by
repo name.

```likec4
model {
  shop = system 'Shop' {
    api = service 'API' {
      metadata {
        source 'api:src/server'
      }
    }
    web = ui 'Web' {
      metadata {
        source 'web:app'
      }
    }
  }
}
```

```bash
python3 <skill-dir>/scripts/arch_audit.py --model architecture \
  --repo api=services/api --repo web=apps/web \
  --expect 'api:src/*' --json
```

## Rules

- **Audit the pinned snapshot.** `--repo NAME=DIR` points at the checkout that
  is there. In a submodule superproject that is the gitlink commit, which is
  what the outer commit claims. Do not `git pull` children just to audit;
  `superproject.py status` shows lag separately.
- `checked_rev` is a commit **of the child repo**, not of the outer repo.
- Lazy / unpointered children that are not cloned: the audit reports
  `missing-path`. Either clone them (`superproject.py init <name>`) or mark the
  elements `#declared` and leave `source` off until someone checks.
- Model changes go in the outer repo; code changes go in the child repo. Under
  the superproject workflow, push the child first, then one outer commit bumps
  the gitlink **and** updates the model + `checked_rev`.
- Respect each child's AGENTS.md: the model lives outside the child; do not add
  architecture files to a child unless that repo wants its own model.

## One model or many?

Start with one workspace model. Split into per-repo LikeC4 projects only when
a child is large, has its own team, and its internal views are noise for the
workspace. Then keep the workspace model at the system level and link to the
child's published views.

## Parallel worktrees

The model is plain text in the outer repo, so a task worktree gets its own copy.
Preview a branch's model with `likec4 start architecture` from that worktree,
or build a single-file HTML in CI for the PR. Do not share a dev server across
worktrees.
