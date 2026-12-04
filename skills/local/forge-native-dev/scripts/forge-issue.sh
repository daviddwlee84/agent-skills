#!/usr/bin/env bash
set -euo pipefail

# Standalone issue lifecycle command wrapping forge.sh.
# Provides a unified CLI for issue operations across GitHub and GitLab.
#
# Compatibility: macOS system Bash 3.2+.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# shellcheck source=forge.sh
source "$SCRIPT_DIR/forge.sh"

usage() {
  cat <<'EOF'
Usage: forge-issue.sh <subcommand> [args]

Subcommands:
  create    Create a new issue.
  list      List open issues.
  view      View an issue.
  close     Close an issue.
  comment   Add a comment to an issue.
  assign    Assign an issue.
  label     Add labels to an issue.
  backlog   Create a backlog issue (labeled priority/P? + backlog).

Options vary by subcommand. Use forge-issue.sh <subcommand> --help for details.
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
        --body|--label|--assignee) args+=("$1" "$2"); shift 2 ;;
        -h|--help)
          echo "Usage: forge-issue.sh create --title TITLE [--body BODY] [--label LABEL]... [--assignee USER]"
          exit 0 ;;
        *) _forge_die "create: unknown arg: $1" 1 ;;
      esac
    done
    [ -z "$title" ] && _forge_die "create: --title is required" 1
    args[1]="$title"
    forge_issue_create "${args[@]}"
    ;;

  list)
    args=(--state open --limit 30)
    while [ $# -gt 0 ]; do
      case "$1" in
        --state) args[1]="$2"; shift 2 ;;
        --limit) args[3]="$2"; shift 2 ;;
        --label|--assignee) args+=("$1" "$2"); shift 2 ;;
        --json) args+=(--json); shift ;;
        -h|--help)
          echo "Usage: forge-issue.sh list [--state open|closed|all] [--label LABEL] [--assignee USER] [--limit N] [--json]"
          exit 0 ;;
        *) _forge_die "list: unknown arg: $1" 1 ;;
      esac
    done
    forge_issue_list "${args[@]}"
    ;;

  view)
    [ $# -eq 0 ] && _forge_die "view: issue number required" 1
    number="$1"; shift
    json_flag=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --json) json_flag="--json"; shift ;;
        -h|--help) echo "Usage: forge-issue.sh view <number> [--json]"; exit 0 ;;
        *) _forge_die "view: unknown arg: $1" 1 ;;
      esac
    done
    if [ -n "$json_flag" ]; then forge_issue_view "$number" --json; else forge_issue_view "$number"; fi
    ;;

  close)
    [ $# -eq 0 ] && _forge_die "close: issue number required" 1
    number="$1"; shift
    comment=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --comment) comment="$2"; shift 2 ;;
        -h|--help) echo "Usage: forge-issue.sh close <number> [--comment TEXT]"; exit 0 ;;
        *) _forge_die "close: unknown arg: $1" 1 ;;
      esac
    done
    if [ -n "$comment" ]; then
      forge_issue_close "$number" --comment "$comment"
    else
      forge_issue_close "$number"
    fi
    ;;

  comment)
    [ $# -eq 0 ] && _forge_die "comment: issue number required" 1
    number="$1"; shift
    body=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --body) body="$2"; shift 2 ;;
        -h|--help) echo "Usage: forge-issue.sh comment <number> --body TEXT"; exit 0 ;;
        *) _forge_die "comment: unknown arg: $1" 1 ;;
      esac
    done
    [ -z "$body" ] && _forge_die "comment: --body is required" 1
    forge_issue_comment "$number" --body "$body"
    ;;

  assign)
    [ $# -eq 0 ] && _forge_die "assign: issue number required" 1
    number="$1"; shift
    assignee="${1:-@me}"
    forge_issue_assign "$number" "$assignee"
    ;;

  label)
    [ $# -eq 0 ] && _forge_die "label: issue number required" 1
    number="$1"; shift
    args=()
    while [ $# -gt 0 ]; do
      case "$1" in
        --add) args+=(--add "$2"); shift 2 ;;
        -h|--help) echo "Usage: forge-issue.sh label <number> --add LABEL [--add LABEL]..."; exit 0 ;;
        *) _forge_die "label: unknown arg: $1" 1 ;;
      esac
    done
    [ "${#args[@]}" -eq 0 ] && _forge_die "label: --add is required" 1
    forge_issue_label "$number" "${args[@]}"
    ;;

  backlog)
    title="" body="" priority="P?" effort=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --title) title="$2"; shift 2 ;;
        --body) body="$2"; shift 2 ;;
        --priority) priority="$2"; shift 2 ;;
        --effort) effort="$2"; shift 2 ;;
        -h|--help)
          echo "Usage: forge-issue.sh backlog --title TITLE [--body BODY] [--priority P1|P2|P3|P?] [--effort S|M|L|XL]"
          exit 0 ;;
        *) _forge_die "backlog: unknown arg: $1" 1 ;;
      esac
    done
    [ -z "$title" ] && _forge_die "backlog: --title is required" 1

    # Detect role if not already done
    if [ -z "$FORGE_ROLE" ]; then
      forge_detect_role 2>/dev/null || true
    fi

    args=(--title "$title")

    if forge_is_maintainer; then
      # Maintainers: apply backlog + priority labels directly.
      # P? (unprioritized) gets only the backlog label.
      args+=(--label backlog)
      case "$priority" in
        P1|P2|P3) args+=(--label "priority/$priority") ;;
      esac
    else
      # Contributors: describe priority in body, don't apply labels
      # (the maintainer will triage and label)
      _forge_log "Contributor role: priority/effort noted in body, not as labels (maintainer will triage)."
      body="${body:+$body

}Suggested priority: $priority"
    fi

    [ -n "$effort" ] && body="${body:+$body

}Effort: $effort"

    [ -n "$body" ] && args+=(--body "$body")
    forge_issue_create "${args[@]}"
    ;;

  -h|--help) usage; exit 0 ;;
  *) echo "Unknown subcommand: $subcmd" >&2; usage >&2; exit 1 ;;
esac
