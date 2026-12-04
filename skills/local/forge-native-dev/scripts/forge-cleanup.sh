#!/usr/bin/env bash
set -euo pipefail

# Auto-cleanup branches and worktrees whose PRs have been merged.
# Scans issue/* and agent/issue/* branches, checks PR status, and removes
# merged branches + their worktrees with confirmation.
#
# Safety rules (nothing unrecoverable is discarded):
#   - a worktree with uncommitted or untracked changes is never removed;
#   - a branch with commits beyond the merged PR head is never deleted;
#   - branches without a merged PR (closed PR, upstream gone) are only
#     deleted when explicitly requested;
#   - every deleted branch tip is kept under refs/forge-cleanup/<branch> and
#     printed, so `git branch <branch> <sha>` restores it.
#
# Compatibility: macOS system Bash 3.2+.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# shellcheck source=forge.sh
source "$SCRIPT_DIR/forge.sh"

FORGE_WORKTREE_ROOT="${FORGE_WORKTREE_ROOT:-.worktrees}"

usage() {
  cat <<'EOF'
Usage: forge-cleanup.sh [OPTIONS]

Scan issue branches for merged PRs and clean up branches + worktrees.

Options:
  --dry-run       Show what would be cleaned without doing it.
  --yes, --force  Skip the confirmation prompt. Does not relax any safety rule.
  --all           Also clean branches whose PR was closed without merging.
  --include-gone  Also clean branches with no PR whose upstream was deleted.
  -h, --help      Show this help and exit.

Deleted branch tips are kept under refs/forge-cleanup/. Restore with
  git branch <branch> refs/forge-cleanup/<branch>
and drop the backups with
  git for-each-ref --format='%(refname)' refs/forge-cleanup/ | xargs -n1 git update-ref -d
EOF
}

dry_run=0
force=0
include_closed=0
include_gone=0

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --dry-run) dry_run=1; shift ;;
    --yes|--force) force=1; shift ;;
    --include-gone) include_gone=1; shift ;;
    --all) include_closed=1; shift ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

forge_detect
_forge_require_cli

repo_root="$(git rev-parse --show-toplevel)"

# Fetch + prune to get accurate upstream state
_forge_log "Fetching and pruning remote refs..."
git fetch --prune 2>/dev/null || true

# Collect candidates
branches="$(git branch --list "issue/*" "agent/issue/*" 2>/dev/null | sed 's/^[*+ ]*//' || true)"

if [ -z "$branches" ]; then
  _forge_log "No issue branches found. Nothing to clean."
  exit 0
fi

# Track what we'll clean
to_clean=""
clean_count=0

_forge_log ""
_forge_log "Scanning branches for merged PRs..."
_forge_log ""

while IFS= read -r branch; do
  [ -z "$branch" ] && continue

  local_issue="$(_forge_issue_from_branch "$branch" 2>/dev/null || true)"
  pr_st="$(forge_pr_status "$branch" 2>/dev/null || true)"
  pr_n="$(forge_pr_number "$branch" 2>/dev/null || true)"

  should_clean=0
  reason=""

  case "$pr_st" in
    merged)
      # Only if the local tip is the commit that was merged: commits added
      # after the merge would otherwise be lost.
      pr_sha="$(forge_pr_head_sha "$branch" 2>/dev/null || true)"
      tip_sha="$(git rev-parse "refs/heads/$branch")"
      if [ -n "$pr_sha" ] && [ "$pr_sha" != "$tip_sha" ] \
         && ! git merge-base --is-ancestor "$tip_sha" "$pr_sha" 2>/dev/null; then
        _forge_warn "$branch has commits not in merged PR #${pr_n} — keeping it"
      else
        should_clean=1
        reason="PR #${pr_n} merged"
      fi
      ;;
    closed)
      if [ "$include_closed" -eq 1 ]; then
        should_clean=1
        reason="PR #${pr_n} closed (not merged)"
      fi
      ;;
    none)
      # Check if upstream branch is gone (squash-merged without forge tracking)
      upstream="$(git for-each-ref --format='%(upstream:short)' "refs/heads/$branch" 2>/dev/null || true)"
      # A deleted upstream does not prove a merge, so this needs opt-in.
      if [ -n "$upstream" ] && ! git show-ref --verify --quiet "refs/remotes/$upstream" 2>/dev/null; then
        if [ "$include_gone" -eq 1 ]; then
          should_clean=1
          reason="no PR, upstream gone"
        else
          _forge_log "  $branch: no PR and upstream gone — verify, then rerun with --include-gone"
        fi
      fi
      ;;
  esac

  if [ "$should_clean" -eq 1 ]; then
    clean_count=$(( clean_count + 1 ))

    # Associated worktree, wherever it lives (absolute path)
    wt_path="$(forge_worktree_for_branch "$branch")"
    if [ "$wt_path" = "$repo_root" ]; then
      _forge_warn "$branch is checked out in the main worktree; switch branches first. Skipping."
      clean_count=$(( clean_count - 1 ))
      continue
    fi

    printf '  %-40s  %s' "$branch" "$reason" >&2
    [ -n "$wt_path" ] && printf '  (worktree: %s)' "$wt_path" >&2
    printf '\n' >&2

    to_clean="${to_clean}${branch}|${local_issue}|${wt_path}
"
  fi
done <<EOF
$branches
EOF

if [ "$clean_count" -eq 0 ]; then
  _forge_log "No branches ready for cleanup."
  exit 0
fi

_forge_log ""
_forge_log "Found $clean_count branch(es) ready to clean."

if [ "$dry_run" -eq 1 ]; then
  _forge_log "(dry-run mode — no changes made)"
  exit 0
fi

# Confirm
if [ "$force" -eq 0 ]; then
  printf '\nProceed with cleanup? [y/N] ' >&2
  read -r confirm
  case "$confirm" in
    y|Y|yes|YES) ;;
    *) _forge_log "Aborted."; exit 0 ;;
  esac
fi

# Execute cleanup
_forge_log ""
_forge_log "Cleaning up..."

cleaned=0
while IFS='|' read -r branch _issue_n wt_path; do
  [ -z "$branch" ] && continue

  # Remove worktree first (if exists)
  if [ -n "$wt_path" ]; then
    if [ -d "$wt_path" ]; then
      # Never discard uncommitted work, even with --force.
      if [ -n "$(git -C "$wt_path" status --porcelain 2>/dev/null)" ]; then
        _forge_warn "worktree $wt_path has uncommitted changes — keeping it and branch $branch"
        continue
      fi
      _forge_log "  Removing worktree: $wt_path"
      # No --force: git itself refuses if anything changed since the check.
      if ! git worktree remove "$wt_path" 2>/dev/null; then
        _forge_warn "Failed to remove worktree $wt_path — keeping it and branch $branch"
        continue
      fi
    fi
  fi

  # Back up the tip, then delete. -D is needed because squash merges leave
  # the branch unmerged in git's eyes; the backup ref makes it recoverable.
  tip_sha="$(git rev-parse "refs/heads/$branch")"
  git update-ref "refs/forge-cleanup/$branch" "$tip_sha"
  _forge_log "  Deleting branch: $branch (was $tip_sha; restore: git branch $branch refs/forge-cleanup/$branch)"
  git branch -D "$branch" >/dev/null 2>&1 || {
    _forge_warn "Failed to delete branch $branch"
  }

  cleaned=$(( cleaned + 1 ))
done <<EOF
$to_clean
EOF

_forge_log ""
_forge_log "Cleaned $cleaned branch(es)."

# Prune worktree metadata
git worktree prune 2>/dev/null || true
