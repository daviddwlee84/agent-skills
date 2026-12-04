#!/usr/bin/env bash
set -euo pipefail

# Alignment dashboard: shows issue/branch/worktree/PR state at a glance.
#
# Compatibility: macOS system Bash 3.2+.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# shellcheck source=forge.sh
source "$SCRIPT_DIR/forge.sh"

FORGE_WORKTREE_ROOT="${FORGE_WORKTREE_ROOT:-.worktrees}"

usage() {
  cat <<'EOF'
Usage: forge-status.sh [OPTIONS]

Show the alignment of issues, branches, worktrees, and PRs.

Options:
  --json       Output as JSON array.
  --assigned   Only show issues assigned to you (default).
  --all        Show all open issues.
  -h, --help   Show this help and exit.
EOF
}

json_out=0
scope="assigned"

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --json) json_out=1; shift ;;
    --assigned) scope="assigned"; shift ;;
    --all) scope="all"; shift ;;
    *) echo "Unknown argument: $1" >&2; usage >&2; exit 2 ;;
  esac
done

forge_detect
_forge_require_cli

repo_root="$(git rev-parse --show-toplevel)"
worktree_root="$repo_root/$FORGE_WORKTREE_ROOT"

# ---------------------------------------------------------------------------
# Section 1: Open issues and their branch/PR state
# ---------------------------------------------------------------------------

_forge_log "=== Forge Status Dashboard ==="
_forge_log "Forge: $FORGE_TYPE | CLI: $FORGE_CLI"
_forge_log ""

# Get open issues
_forge_log "--- Open Issues ---"
_forge_log ""

# One "<number>\t<title>" line per open issue. Parsed with jq: GitLab says
# "iid" where GitHub says "number", and glab has no built-in --jq.
case "$FORGE_TYPE" in
  github)
    if [ "$scope" = "assigned" ]; then
      issue_rows="$(gh issue list --state open --assignee @me --limit 100 \
        --json number,title -q '.[] | "\(.number)\t\(.title)"' 2>/dev/null || true)"
    else
      issue_rows="$(gh issue list --state open --limit 100 \
        --json number,title -q '.[] | "\(.number)\t\(.title)"' 2>/dev/null || true)"
    fi
    ;;
  gitlab)
    # Open is the default; --opened is deprecated and prints its notice on
    # stdout, which corrupts the JSON.
    if [ "$scope" = "assigned" ]; then
      issues_json="$(glab issue list --assignee @me --output json --per-page 100 2>/dev/null || true)"
    else
      issues_json="$(glab issue list --output json --per-page 100 2>/dev/null || true)"
    fi
    issue_rows="$(printf '%s' "${issues_json:-[]}" | _forge_jq '.[] | "\(.iid)\t\(.title)"' || true)"
    ;;
esac

issue_nums="$(printf '%s\n' "$issue_rows" | cut -f1 | grep -E '^[0-9]+$' || true)"

if [ "$json_out" -eq 1 ]; then
  # Machine-readable: issues with their branch and PR, nothing else.
  printf '%s\n' "$issue_rows" | while IFS="$(printf '\t')" read -r inum ititle; do
    [ -z "$inum" ] && continue
    ibranch="$(git branch --list "issue/${inum}-*" "agent/issue/${inum}-*" 2>/dev/null | sed 's/^[*+ ]*//' | head -1)"
    ipr=""
    [ -n "$ibranch" ] && ipr="$(forge_pr_number "$ibranch" 2>/dev/null || true)"
    jq -cn --arg n "$inum" --arg t "$ititle" --arg b "$ibranch" --arg p "$ipr" \
      '{number: ($n|tonumber), title: $t, branch: (if $b == "" then null else $b end), pr: (if $p == "" then null else ($p|tonumber) end)}'
  done | jq -s .
  exit 0
fi

# Collect all issue branches
# '+' marks a branch checked out in another worktree.
all_issue_branches="$(git branch --list "issue/*" "agent/issue/*" 2>/dev/null | sed 's/^[*+ ]*//' || true)"

# For each open issue, show its branch/worktree/PR
if [ -n "$issue_nums" ]; then
  _forge_log "  $(printf '%-6s  %-35s  %-35s  %-15s' "ISSUE" "TITLE" "BRANCH" "PR")"

  while IFS="$(printf '\t')" read -r inum ititle; do
    [ -z "$inum" ] && continue
    # Truncate by character, not byte (printf %.Ns splits multibyte titles).
    ititle="$(printf '%s' "${ititle:-?}" | jq -Rr '.[0:33]' 2>/dev/null || printf '%s' "$ititle")"

    ibranch="$(printf '%s\n' "$all_issue_branches" | grep -E "^(agent/)?issue/${inum}-" | head -1 || true)"
    [ -z "$ibranch" ] && ibranch="-"

    ipr="none"
    if [ "$ibranch" != "-" ]; then
      pr_n="$(forge_pr_number "$ibranch" 2>/dev/null || true)"
      if [ -n "$pr_n" ]; then
        ipr="#${pr_n} ($(forge_pr_status "$ibranch" 2>/dev/null || true))"
      fi
    fi

    printf '  #%-5s  %-35s  %-35s  %-15s\n' "$inum" "$ititle" "$ibranch" "$ipr"
  done <<EOF
$issue_rows
EOF
else
  _forge_log "  No open issues found (scope: $scope)."
fi

# ---------------------------------------------------------------------------
# Section 2: Orphaned branches (no open issue)
# ---------------------------------------------------------------------------

_forge_log ""
_forge_log "--- Orphaned Branches (no matching open issue) ---"
_forge_log ""

orphan_count=0
if [ -n "$all_issue_branches" ]; then
  while IFS= read -r branch; do
    [ -z "$branch" ] && continue
    bnum="$(_forge_issue_from_branch "$branch" 2>/dev/null || true)"
    [ -z "$bnum" ] && continue

    # Check if this issue number is in the open issues list
    is_open=0
    if printf '%s' "$issue_nums" | grep -qxF "$bnum" 2>/dev/null; then
      is_open=1
    fi

    if [ "$is_open" -eq 0 ]; then
      orphan_count=$(( orphan_count + 1 ))
      pr_info="none"
      pr_n="$(forge_pr_number "$branch" 2>/dev/null || true)"
      if [ -n "$pr_n" ]; then
        pr_info="#${pr_n} ($(forge_pr_status "$branch" 2>/dev/null || true))"
      fi
      printf '  %-40s  issue #%-6s  PR: %s\n' "$branch" "$bnum" "$pr_info"
    fi
  done <<EOF
$all_issue_branches
EOF
fi

if [ "$orphan_count" -eq 0 ]; then
  _forge_log "  No orphaned branches."
fi

# ---------------------------------------------------------------------------
# Section 3: Worktrees
# ---------------------------------------------------------------------------

_forge_log ""
_forge_log "--- Worktrees ---"
_forge_log ""

if [ -d "$worktree_root" ]; then
  wt_count=0
  for wt_dir in "$worktree_root"/issue-*/; do
    [ -d "$wt_dir" ] || continue
    wt_count=$(( wt_count + 1 ))
    wt_name="$(basename "$wt_dir")"
    wt_issue="$(printf '%s' "$wt_name" | sed 's/^issue-//')"

    # Find branch in this worktree
    wt_branch="$(git -C "$wt_dir" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"

    printf '  %-30s  -> %-35s  (issue #%s)\n' "$FORGE_WORKTREE_ROOT/$wt_name/" "$wt_branch" "$wt_issue"
  done

  if [ "$wt_count" -eq 0 ]; then
    _forge_log "  No active worktrees."
  fi
else
  _forge_log "  No worktree directory ($FORGE_WORKTREE_ROOT/)."
fi

_forge_log ""
_forge_log "Tip: run forge-cleanup.sh to remove merged branches + worktrees."
