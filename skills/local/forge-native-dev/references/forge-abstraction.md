# Forge Abstraction: gh vs glab

The `forge.sh` library provides a unified interface over two forge CLIs.
This reference documents the mapping, gaps, and escape hatches.

## Detection

`forge_detect` parses `git remote get-url origin`:

| URL pattern | Detected as | CLI used |
|---|---|---|
| `*github.com*` | `github` | `gh` |
| `*gitlab.com*` or `*gitlab.*` | `gitlab` | `glab` |
| anything else | `unknown` | (error) |

Self-hosted GitLab instances are detected by the `gitlab.` pattern in the
URL (e.g., `gitlab.mycompany.com`). For a host whose name does not say
`github`/`gitlab`, set `FORGE_TYPE_OVERRIDE=github` or `FORGE_TYPE_OVERRIDE=gitlab`.

## glab rules the library relies on

Verified against glab 1.92.1 and 1.135.0; `tests/test_forge_gitlab.sh` pins
the exact arguments.

- **No `--jq` on `glab api`.** Pipe into `jq` instead (`_forge_jq`). `jq` is
  therefore required for GitLab; `gh` has a built-in `--jq`/`-q`.
- **Never pass `--opened` to `glab issue list`.** Open is the default; the flag
  is deprecated. glab 1.92 printed the deprecation notice on **stdout**, which
  corrupts `--output json` (1.135 moved it to stderr and hides the flag).
- **`glab mr list` has no `--state`.** Use `--merged`, `--closed`, `--all`.
- **`glab label create` takes the name only via `--name`.** A positional name
  fails. `glab label list` paginates at 30, so existence checks use
  `glab api --paginate 'projects/:id/labels?per_page=100'`.
- **Always pass `--yes`** to `glab issue create`, `glab mr create` and
  `glab mr merge`; otherwise they prompt and a non-interactive agent hangs.
  `glab mr update` gained the same prompt and `--yes` in newer releases, so
  `forge_pr_link_issue` passes it only when `--help` lists it.
  `--no-editor` does not prevent the prompt.
- **`--assignee` on `glab issue update` replaces** existing assignees unless the
  name is prefixed with `+`. It needs a real username; the library resolves
  `@me` via `glab api user`.
- **Parse JSON with jq, not sed.** GitLab objects nest keys with the same name
  (`author.state`, `milestone.title`), so a greedy regex returns the wrong one.
- **`glab mr merge` defaults to `--auto-merge`**: with a running pipeline it
  schedules the merge instead of merging immediately.

## Command mapping

### Issues

| Operation | `forge.sh` function | `gh` command | `glab` command |
|---|---|---|---|
| Create | `forge_issue_create` | `gh issue create --title --body --label --assignee` | `glab issue create --title --description --label --assignee --yes` |
| List | `forge_issue_list` | `gh issue list --state --label --assignee --limit --json` | `glab issue list [--closed\|--all] --label --assignee --per-page --output json` |
| View | `forge_issue_view` | `gh issue view N --json` | `glab issue view N --output json` |
| Close | `forge_issue_close` | `gh issue close N [--comment]` | `glab issue close N` (comment via separate `note`) |
| Comment | `forge_issue_comment` | `gh issue comment N --body` | `glab issue note N --message` |
| Assign | `forge_issue_assign` | `gh issue edit N --add-assignee` | `glab issue update N --assignee +USER` |
| Label | `forge_issue_label` | `gh issue edit N --add-label` | `glab issue update N --label` |

### Pull Requests / Merge Requests

| Operation | `forge.sh` function | `gh` command | `glab` command |
|---|---|---|---|
| Create | `forge_pr_create` | `gh pr create --title --body --base [--draft]` | `glab mr create --title --description --target-branch --source-branch [--draft] --yes` |
| List | `forge_pr_list` | `gh pr list --state --head --json` | `glab mr list [--merged\|--closed\|--all] --source-branch --output json` |
| View | `forge_pr_view` | `gh pr view N --json` | `glab mr view N --output json` |
| Status | `forge_pr_status` | `gh pr list --head BRANCH --state all --json` | `glab mr list --source-branch BRANCH --all --output json` |
| PR number | `forge_pr_number` | `gh pr list --head BRANCH --json number -q` | `glab mr list ... --output json \| jq '.[0].iid'` |
| Merge | `forge_pr_merge` | `gh pr merge N --squash/--rebase [--delete-branch]` | `glab mr merge N --yes [--squash\|--rebase] [--remove-source-branch]` |
| Link issue | `forge_pr_link_issue` | Appends `Closes #N` to PR body | `glab mr update N --description` (appends `Closes #N`) |

### Labels

| Operation | `forge.sh` function | `gh` command | `glab` command |
|---|---|---|---|
| Create (idempotent) | `forge_label_ensure` | `gh label create NAME --color --description` | `glab label create --name NAME --color --description` |
| List | (via CLI directly) | `gh label list --json name` | `glab api --paginate 'projects/:id/labels?per_page=100'` |

### Discussions

| Operation | `forge.sh` function | `gh` command | `glab` command |
|---|---|---|---|
| Create | `forge_discussion_create` | Falls back to labeled issue (GraphQL required for real Discussions) | Creates labeled issue (no native equivalent) |

### Projects / Boards

| Operation | `forge.sh` function | `gh` command | `glab` command |
|---|---|---|---|
| List | `forge_project_view` | `gh project list` | `glab api projects/:id/boards` (glab has no `board` command) |

## Key differences to be aware of

### Body vs Description

- GitHub uses `--body` for issue/PR body text
- GitLab uses `--description` for issue/MR description text

The `forge.sh` functions accept `--body` and translate internally.

### State names

| Concept | GitHub | GitLab |
|---|---|---|
| Open PR/MR | `OPEN` | `opened` |
| Merged PR/MR | `MERGED` | `merged` |
| Closed PR/MR | `CLOSED` | `closed` |

The `forge_pr_status` function normalizes to: `open`, `merged`, `closed`, `none`.

### Assignee

- GitHub: `@me` works as a shortcut for the authenticated user
- GitLab: `glab issue list --assignee @me` works; write commands need the
  real username (the library resolves `@me` itself)

### JSON output

- GitHub: `--json field1,field2` with `-q` for jq-like queries
- GitLab: `--output json` (returns full object, no field selection) — filter
  with `jq`

## Escape hatches

When the abstraction doesn't cover a case, call the CLI directly:

```bash
# Source the library to get FORGE_TYPE
source scripts/forge.sh
forge_detect

case "$FORGE_TYPE" in
  github)
    gh api repos/{owner}/{repo}/discussions ...
    ;;
  gitlab)
    glab api projects/:id/issues ...
    ;;
esac
```

The library sets `FORGE_TYPE` and `FORGE_CLI` so downstream scripts can
branch without re-detecting.

## Adding support for other forges

The detection in `forge_detect` can be extended for:

- **Gitea / Forgejo**: match `gitea.` or check for Gitea API
- **Bitbucket**: match `bitbucket.org`
- **Azure DevOps**: match `dev.azure.com`

Each would need a CLI mapping (e.g., `tea` for Gitea). The library
architecture supports this via the `case "$FORGE_TYPE"` pattern.
