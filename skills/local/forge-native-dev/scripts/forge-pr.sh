#!/usr/bin/env bash
set -euo pipefail

# Standalone PR/MR lifecycle command wrapping forge.sh.
# Provides a unified CLI for PR operations across GitHub and GitLab.
#
# Compatibility: macOS system Bash 3.2+.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# shellcheck source=forge.sh
source "$SCRIPT_DIR/forge.sh"

usage() {
  cat <<'EOF'
Usage: forge-pr.sh <subcommand> [args]

Subcommands:
  create    Create a new PR/MR.
  list      List PRs/MRs.
  view      View a PR/MR.
  status    Show PR/MR status for a branch.
  merge     Merge a PR/MR.
  link      Link a PR to an issue (add "Closes #N").

Options vary by subcommand. Use forge-pr.sh <subcommand> --help for details.
EOF
}

[ $# -eq 0 ] && { usage; exit 1; }

subcmd="$1"; shift

forge_detect
_forge_require_cli

case "$subcmd" in
  create)
    args=(--title "")
    title=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --title) title="$2"; shift 2 ;;
        --body|--base|--head|--issue) args+=("$1" "$2"); shift 2 ;;
        --draft) args+=(--draft); shift ;;
        -h|--help)
          echo "Usage: forge-pr.sh create --title TITLE [--body BODY] [--base BRANCH] [--head BRANCH] [--draft] [--issue N]"
          exit 0 ;;
        *) _forge_die "create: unknown arg: $1" 1 ;;
      esac
    done
    [ -z "$title" ] && _forge_die "create: --title is required" 1
    args[1]="$title"
    # --issue N appends "Closes #N" to the body.
    forge_pr_create "${args[@]}"
    ;;

  list)
    args=(--state open)
    while [ $# -gt 0 ]; do
      case "$1" in
        --state) args[1]="$2"; shift 2 ;;
        --head) args+=(--head "$2"); shift 2 ;;
        --json) args+=(--json); shift ;;
        -h|--help)
          echo "Usage: forge-pr.sh list [--state open|closed|merged|all] [--head BRANCH] [--json]"
          exit 0 ;;
        *) _forge_die "list: unknown arg: $1" 1 ;;
      esac
    done
    forge_pr_list "${args[@]}"
    ;;

  view)
    [ $# -eq 0 ] && _forge_die "view: PR number or branch required" 1
    ref="$1"; shift
    json_flag=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --json) json_flag="--json"; shift ;;
        -h|--help) echo "Usage: forge-pr.sh view <number|branch> [--json]"; exit 0 ;;
        *) _forge_die "view: unknown arg: $1" 1 ;;
      esac
    done
    if [ -n "$json_flag" ]; then forge_pr_view "$ref" --json; else forge_pr_view "$ref"; fi
    ;;

  status)
    branch="${1:-$(git branch --show-current 2>/dev/null || true)}"
    [ -z "$branch" ] && _forge_die "status: no branch specified and not on a branch" 1
    st="$(forge_pr_status "$branch")"
    num="$(forge_pr_number "$branch" 2>/dev/null || true)"
    if [ "$st" = "none" ]; then
      _forge_log "No PR found for branch: $branch"
    else
      _forge_log "Branch: $branch"
      _forge_log "PR:     #${num:-?} ($st)"
    fi
    ;;

  merge)
    [ $# -eq 0 ] && _forge_die "merge: PR number required" 1
    ref="$1"; shift
    strategy="squash" no_delete=0
    while [ $# -gt 0 ]; do
      case "$1" in
        --squash) strategy="squash"; shift ;;
        --rebase) strategy="rebase"; shift ;;
        --merge) strategy="merge"; shift ;;
        --no-delete-branch) no_delete=1; shift ;;
        -h|--help)
          echo "Usage: forge-pr.sh merge <number> [--squash|--rebase|--merge] [--no-delete-branch]"
          exit 0 ;;
        *) _forge_die "merge: unknown arg: $1" 1 ;;
      esac
    done
    if [ "$no_delete" -eq 1 ]; then
      forge_pr_merge "$ref" "--$strategy" --no-delete-branch
    else
      forge_pr_merge "$ref" "--$strategy"
    fi
    ;;

  link)
    [ $# -lt 2 ] && _forge_die "link: PR ref and issue number required" 1
    pr_ref="$1"
    issue_num="$2"
    forge_pr_link_issue "$pr_ref" "$issue_num"
    ;;

  -h|--help) usage; exit 0 ;;
  *) echo "Unknown subcommand: $subcmd" >&2; usage >&2; exit 1 ;;
esac
