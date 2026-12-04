# shellcheck shell=bash
# skill-lint: sourced-only
# Forge abstraction library — sourced by other scripts, not executed directly.
# Provides a unified interface over GitHub (gh) and GitLab (glab) CLIs.
# Compatibility: macOS system Bash 3.2+.
#
# Usage:
#   source "$(dirname "$0")/forge.sh"
#   forge_detect          # sets FORGE_TYPE and FORGE_CLI
#   forge_issue_create --title "Bug" --body "Details" --label "type/bug"

# Guard against double-sourcing.
[ -n "${_FORGE_LIB_LOADED:-}" ] && return 0
_FORGE_LIB_LOADED=1

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_forge_log()  { printf '%s\n' "$*" >&2; }
_forge_warn() { printf 'forge: warn: %s\n' "$*" >&2; }
_forge_die()  { printf 'forge: error: %s\n' "$1" >&2; exit "${2:-1}"; }

# _forge_jq FILTER — run a jq filter on stdin (raw output). glab has no
# built-in --jq (unlike gh), so every GitLab JSON read goes through here.
_forge_jq() {
  if ! command -v jq >/dev/null 2>&1; then
    _forge_warn "jq is required to parse $FORGE_TYPE JSON output — install: brew install jq"
    return 1
  fi
  jq -r "$1"
}

_forge_require_detected() {
  if [ -z "${FORGE_TYPE:-}" ]; then
    _forge_die "forge not detected yet — call forge_detect first" 1
  fi
}

# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

# FORGE_TYPE: "github" | "gitlab" | "unknown"
# FORGE_CLI:  "gh" | "glab" | ""
# FORGE_REMOTE_URL: the origin URL
FORGE_TYPE=""
FORGE_CLI=""
FORGE_REMOTE_URL=""

forge_detect() {
  git rev-parse --is-inside-work-tree >/dev/null 2>&1 \
    || _forge_die "not inside a git repository" 2

  FORGE_REMOTE_URL="$(git remote get-url origin 2>/dev/null || true)"
  if [ -z "$FORGE_REMOTE_URL" ]; then
    _forge_warn "no 'origin' remote found"
    FORGE_TYPE="unknown"
    FORGE_CLI=""
    return 0
  fi

  # Self-hosted forges whose hostname does not say github/gitlab can set
  # FORGE_TYPE_OVERRIDE=github|gitlab.
  local kind="${FORGE_TYPE_OVERRIDE:-}"
  if [ -z "$kind" ]; then
    case "$FORGE_REMOTE_URL" in
      *github.com*) kind="github" ;;
      *gitlab.*)    kind="gitlab" ;;
      *)            kind="unknown" ;;
    esac
  fi

  case "$kind" in
    github)
      FORGE_TYPE="github"
      if command -v gh >/dev/null 2>&1; then
        FORGE_CLI="gh"
      else
        _forge_warn "GitHub remote detected but 'gh' CLI not found — install: brew install gh"
        FORGE_CLI=""
      fi
      ;;
    gitlab)
      FORGE_TYPE="gitlab"
      if command -v glab >/dev/null 2>&1; then
        FORGE_CLI="glab"
      else
        _forge_warn "GitLab remote detected but 'glab' CLI not found — install: brew install glab"
        FORGE_CLI=""
      fi
      ;;
    *)
      FORGE_TYPE="unknown"
      FORGE_CLI=""
      _forge_warn "remote URL does not match GitHub or GitLab: $FORGE_REMOTE_URL"
      ;;
  esac

  if [ -n "$FORGE_CLI" ]; then
    _forge_log "forge: detected $FORGE_TYPE (CLI: $FORGE_CLI)"
  fi
  return 0
}

# Require the CLI to be available (call after forge_detect).
_forge_require_cli() {
  _forge_require_detected
  if [ -z "$FORGE_CLI" ]; then
    _forge_die "$FORGE_TYPE remote detected but no CLI available (need ${FORGE_TYPE} CLI)" 1
  fi
}

# ---------------------------------------------------------------------------
# Role detection
# ---------------------------------------------------------------------------

# FORGE_ROLE: "maintainer" | "contributor" | "unknown"
#   maintainer = has push/write access (owner, org member with write, collaborator)
#   contributor = read-only / fork-based
FORGE_ROLE=""

forge_detect_role() {
  _forge_require_cli

  # Allow explicit override
  if [ -n "${FORGE_ROLE_OVERRIDE:-}" ]; then
    FORGE_ROLE="$FORGE_ROLE_OVERRIDE"
    _forge_log "forge: role override: $FORGE_ROLE"
    return 0
  fi

  case "$FORGE_TYPE" in
    github)
      local perms
      perms="$(gh api 'repos/{owner}/{repo}' --jq '.permissions.push' 2>/dev/null || true)"
      case "$perms" in
        true)  FORGE_ROLE="maintainer" ;;
        false) FORGE_ROLE="contributor" ;;
        *)     FORGE_ROLE="unknown"; _forge_warn "could not detect role (API query failed)" ;;
      esac
      ;;
    gitlab)
      local access
      # glab api has no --jq flag; pipe through jq. Take the higher of the
      # project-level and inherited group-level access.
      access="$(glab api projects/:id 2>/dev/null \
        | _forge_jq '[.permissions.project_access.access_level // 0, .permissions.group_access.access_level // 0] | max' 2>/dev/null || true)"
      # GitLab access levels: 10=Guest, 20=Reporter, 30=Developer, 40=Maintainer, 50=Owner
      if [ -n "$access" ] && [ "$access" -ge 30 ] 2>/dev/null; then
        FORGE_ROLE="maintainer"
      elif [ -n "$access" ] && [ "$access" -gt 0 ] 2>/dev/null; then
        FORGE_ROLE="contributor"
      else
        FORGE_ROLE="unknown"
        _forge_warn "could not detect role (API query failed)"
      fi
      ;;
    *)
      FORGE_ROLE="unknown"
      ;;
  esac

  _forge_log "forge: role detected: $FORGE_ROLE"
  return 0
}

# Check if the current user can perform maintainer actions (labels, assign, etc.)
forge_is_maintainer() {
  [ "$FORGE_ROLE" = "maintainer" ]
}

# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

# Existing label names, loaded once per process. forge_label_ensure must not be
# called from a command substitution if the cache is to persist.
_FORGE_LABELS=""
_FORGE_LABELS_LOADED=0

_forge_labels_load() {
  [ "$_FORGE_LABELS_LOADED" -eq 1 ] && return 0
  case "$FORGE_TYPE" in
    github)
      # gh label list defaults to 30 results.
      _FORGE_LABELS="$(gh label list --limit 1000 --json name -q '.[].name' 2>/dev/null || true)"
      ;;
    gitlab)
      # glab label list paginates at 30 and its text output is not exact-matchable.
      _FORGE_LABELS="$(glab api --paginate 'projects/:id/labels?per_page=100' 2>/dev/null \
        | _forge_jq '.[].name' 2>/dev/null || true)"
      ;;
  esac
  _FORGE_LABELS_LOADED=1
}

# forge_label_ensure NAME [COLOR] [DESCRIPTION] — create the label unless it
# already exists (exact, case-sensitive match). Returns 1 if creation failed.
forge_label_ensure() {
  _forge_require_cli
  local name="$1"
  local color="${2:-}"
  local description="${3:-}"

  _forge_labels_load
  if printf '%s\n' "$_FORGE_LABELS" | grep -qxF -- "$name"; then
    return 0
  fi

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      cmd=(gh label create "$name")
      [ -n "$color" ] && cmd+=(--color "${color#\#}")
      [ -n "$description" ] && cmd+=(--description "$description")
      ;;
    gitlab)
      # glab label create takes the name only via --name.
      cmd=(glab label create --name "$name")
      [ -n "$color" ] && cmd+=(--color "#${color#\#}")
      [ -n "$description" ] && cmd+=(--description "$description")
      ;;
  esac

  local err
  if err="$("${cmd[@]}" 2>&1 >/dev/null)"; then
    _FORGE_LABELS="${_FORGE_LABELS:+$_FORGE_LABELS
}$name"
    _forge_log "  created label: $name"
    return 0
  fi
  _forge_warn "failed to create label $name: ${err:-unknown error}"
  return 1
}

# ---------------------------------------------------------------------------
# Issues
# ---------------------------------------------------------------------------
#
# Commands are built as arrays (never eval) so titles and bodies with quotes,
# newlines or non-ASCII text pass through unchanged. GitLab commands always
# get --yes: glab otherwise prompts, which hangs a non-interactive agent.

forge_issue_create() {
  _forge_require_cli
  local title="" body="" labels="" assignee=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --title) title="$2"; shift 2 ;;
      --body) body="$2"; shift 2 ;;
      --label) labels="${labels:+$labels,}$2"; shift 2 ;;
      --assignee) assignee="$2"; shift 2 ;;
      *) _forge_die "forge_issue_create: unknown arg: $1" 1 ;;
    esac
  done
  [ -z "$title" ] && _forge_die "forge_issue_create: --title is required" 1

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      # gh requires --body in non-interactive mode, even when empty.
      cmd=(gh issue create --title "$title" --body "$body")
      [ -n "$labels" ] && cmd+=(--label "$labels")
      [ -n "$assignee" ] && cmd+=(--assignee "$assignee")
      ;;
    gitlab)
      cmd=(glab issue create --title "$title" --yes)
      [ -n "$body" ] && cmd+=(--description "$body")
      [ -n "$labels" ] && cmd+=(--label "$labels")
      [ -n "$assignee" ] && cmd+=(--assignee "$(_forge_resolve_user "$assignee")")
      ;;
  esac
  "${cmd[@]}"
}

forge_issue_list() {
  _forge_require_cli
  local state="open" labels="" assignee="" limit="30" json_out=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --state) state="$2"; shift 2 ;;
      --label) labels="${labels:+$labels,}$2"; shift 2 ;;
      --assignee) assignee="$2"; shift 2 ;;
      --limit) limit="$2"; shift 2 ;;
      --json) json_out=1; shift ;;
      *) _forge_die "forge_issue_list: unknown arg: $1" 1 ;;
    esac
  done

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      cmd=(gh issue list --state "$state" --limit "$limit")
      [ -n "$labels" ] && cmd+=(--label "$labels")
      [ -n "$assignee" ] && cmd+=(--assignee "$assignee")
      [ "$json_out" -eq 1 ] && cmd+=(--json 'number,title,state,labels,assignees,url')
      ;;
    gitlab)
      # Open is glab's default. Do not pass --opened: it is deprecated and
      # glab prints the deprecation notice on stdout, corrupting --output json.
      cmd=(glab issue list --per-page "$limit")
      case "$state" in
        open) ;;
        closed) cmd+=(--closed) ;;
        all) cmd+=(--all) ;;
        *) _forge_die "forge_issue_list: --state must be open|closed|all" 1 ;;
      esac
      [ -n "$labels" ] && cmd+=(--label "$labels")
      [ -n "$assignee" ] && cmd+=(--assignee "$assignee")
      [ "$json_out" -eq 1 ] && cmd+=(--output json)
      ;;
  esac
  "${cmd[@]}"
}

forge_issue_view() {
  _forge_require_cli
  local number="$1"; shift
  local json_out=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --json) json_out=1; shift ;;
      *) _forge_die "forge_issue_view: unknown arg: $1" 1 ;;
    esac
  done

  case "$FORGE_TYPE" in
    github)
      if [ "$json_out" -eq 1 ]; then
        gh issue view "$number" --json number,title,body,state,labels,assignees,url
      else
        gh issue view "$number"
      fi
      ;;
    gitlab)
      if [ "$json_out" -eq 1 ]; then
        glab issue view "$number" --output json
      else
        glab issue view "$number"
      fi
      ;;
  esac
}

# forge_issue_title NUMBER — print the issue title (empty on failure).
# Parses JSON with jq; a sed regex would pick up nested "title" keys such as
# the GitLab milestone title.
forge_issue_title() {
  _forge_require_cli
  case "$FORGE_TYPE" in
    github) gh issue view "$1" --json title -q '.title' 2>/dev/null || true ;;
    gitlab) glab issue view "$1" --output json 2>/dev/null | _forge_jq '.title // empty' 2>/dev/null || true ;;
  esac
}

forge_issue_close() {
  _forge_require_cli
  local number="$1"; shift
  local comment=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --comment) comment="$2"; shift 2 ;;
      *) _forge_die "forge_issue_close: unknown arg: $1" 1 ;;
    esac
  done

  case "$FORGE_TYPE" in
    github)
      if [ -n "$comment" ]; then
        gh issue close "$number" --comment "$comment"
      else
        gh issue close "$number"
      fi
      ;;
    gitlab)
      if [ -n "$comment" ]; then
        glab issue note "$number" --message "$comment"
      fi
      glab issue close "$number"
      ;;
  esac
}

forge_issue_comment() {
  _forge_require_cli
  local number="$1"; shift
  local body=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --body) body="$2"; shift 2 ;;
      *) _forge_die "forge_issue_comment: unknown arg: $1" 1 ;;
    esac
  done
  [ -z "$body" ] && _forge_die "forge_issue_comment: --body is required" 1

  case "$FORGE_TYPE" in
    github) gh issue comment "$number" --body "$body" ;;
    gitlab) glab issue note "$number" --message "$body" ;;
  esac
}

# _forge_resolve_user USER — GitLab write commands need a real username; map
# @me to the authenticated user.
_forge_resolve_user() {
  if [ "$1" = "@me" ] && [ "$FORGE_TYPE" = "gitlab" ]; then
    forge_whoami
  else
    printf '%s' "$1"
  fi
}

forge_issue_assign() {
  _forge_require_cli
  local number="$1"; shift
  local assignee="${1:-@me}"

  case "$FORGE_TYPE" in
    github) gh issue edit "$number" --add-assignee "$assignee" ;;
    gitlab)
      local user
      user="$(_forge_resolve_user "$assignee")"
      [ -z "$user" ] && _forge_die "forge_issue_assign: could not resolve GitLab user for $assignee" 1
      # '+user' adds an assignee; a bare name would replace existing ones.
      glab issue update "$number" --assignee "+${user#+}"
      ;;
  esac
}

forge_issue_label() {
  _forge_require_cli
  local number="$1"; shift
  local labels=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --add) labels="${labels:+$labels,}$2"; shift 2 ;;
      *) _forge_die "forge_issue_label: unknown arg: $1" 1 ;;
    esac
  done
  [ -z "$labels" ] && _forge_die "forge_issue_label: --add is required" 1

  case "$FORGE_TYPE" in
    github) gh issue edit "$number" --add-label "$labels" ;;
    gitlab) glab issue update "$number" --label "$labels" ;;
  esac
}

# Extract issue number from a branch name matching issue/<num>-* or agent/issue/<num>-*
_forge_issue_from_branch() {
  local branch="$1"
  case "$branch" in
    issue/[0-9]*)
      printf '%s' "$branch" | sed 's#^issue/\([0-9]*\).*#\1#'
      ;;
    agent/issue/[0-9]*)
      printf '%s' "$branch" | sed 's#^agent/issue/\([0-9]*\).*#\1#'
      ;;
    *)
      return 1
      ;;
  esac
}

# ---------------------------------------------------------------------------
# Pull Requests / Merge Requests
# ---------------------------------------------------------------------------

# forge_pr_create --title T [--body B] [--base BRANCH] [--head BRANCH] [--draft]
#   --head defaults to the current branch; pass it explicitly when running
#   from a different checkout than the one holding the branch.
forge_pr_create() {
  _forge_require_cli
  local title="" body="" base="" head="" draft=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --title) title="$2"; shift 2 ;;
      --body) body="$2"; shift 2 ;;
      --base) base="$2"; shift 2 ;;
      --head) head="$2"; shift 2 ;;
      --draft) draft=1; shift ;;
      --issue) body="${body:+$body

}Closes #$2"; shift 2 ;;
      *) _forge_die "forge_pr_create: unknown arg: $1" 1 ;;
    esac
  done
  [ -z "$title" ] && _forge_die "forge_pr_create: --title is required" 1

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      cmd=(gh pr create --title "$title" --body "$body")
      [ -n "$base" ] && cmd+=(--base "$base")
      [ -n "$head" ] && cmd+=(--head "$head")
      [ "$draft" -eq 1 ] && cmd+=(--draft)
      ;;
    gitlab)
      cmd=(glab mr create --title "$title" --yes)
      [ -n "$body" ] && cmd+=(--description "$body")
      [ -n "$base" ] && cmd+=(--target-branch "$base")
      [ -n "$head" ] && cmd+=(--source-branch "$head")
      [ "$draft" -eq 1 ] && cmd+=(--draft)
      ;;
  esac
  "${cmd[@]}"
}

forge_pr_list() {
  _forge_require_cli
  local state="open" head="" json_out=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --state) state="$2"; shift 2 ;;
      --head) head="$2"; shift 2 ;;
      --json) json_out=1; shift ;;
      *) _forge_die "forge_pr_list: unknown arg: $1" 1 ;;
    esac
  done

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      cmd=(gh pr list --state "$state")
      [ -n "$head" ] && cmd+=(--head "$head")
      [ "$json_out" -eq 1 ] && cmd+=(--json 'number,title,state,headRefName,url,mergedAt')
      ;;
    gitlab)
      # glab mr list has no --state flag; each state is its own switch.
      cmd=(glab mr list)
      case "$state" in
        open) ;;
        merged) cmd+=(--merged) ;;
        closed) cmd+=(--closed) ;;
        all) cmd+=(--all) ;;
        *) _forge_die "forge_pr_list: --state must be open|merged|closed|all" 1 ;;
      esac
      [ -n "$head" ] && cmd+=(--source-branch "$head")
      [ "$json_out" -eq 1 ] && cmd+=(--output json)
      ;;
  esac
  "${cmd[@]}"
}

forge_pr_view() {
  _forge_require_cli
  local ref="$1"; shift
  local json_out=0
  while [ $# -gt 0 ]; do
    case "$1" in
      --json) json_out=1; shift ;;
      *) _forge_die "forge_pr_view: unknown arg: $1" 1 ;;
    esac
  done

  case "$FORGE_TYPE" in
    github)
      if [ "$json_out" -eq 1 ]; then
        gh pr view "$ref" --json number,title,state,headRefName,url,mergedAt,body
      else
        gh pr view "$ref"
      fi
      ;;
    gitlab)
      if [ "$json_out" -eq 1 ]; then
        glab mr view "$ref" --output json
      else
        glab mr view "$ref"
      fi
      ;;
  esac
}

# _forge_pr_field BRANCH FIELD — "state", "number" or "sha" (head commit) of
# the newest PR/MR whose head is BRANCH, in any state. Prints nothing when
# there is none.
_forge_pr_field() {
  local branch="$1" field="$2"
  case "$FORGE_TYPE" in
    github)
      [ "$field" = "sha" ] && field="headRefOid"
      gh pr list --head "$branch" --state all --json number,state,headRefOid --limit 1 \
        -q ".[0].$field // empty" 2>/dev/null || true
      ;;
    gitlab)
      [ "$field" = "number" ] && field="iid"
      glab mr list --source-branch "$branch" --all --output json 2>/dev/null \
        | _forge_jq ".[0].$field // empty" 2>/dev/null || true
      ;;
  esac
}

# forge_pr_status BRANCH_NAME
#   Returns the PR/MR state for a branch: "merged" | "open" | "closed" | "none"
forge_pr_status() {
  _forge_require_cli
  local state
  state="$(_forge_pr_field "$1" state)"
  case "$state" in
    "")              printf 'none' ;;
    MERGED|merged)   printf 'merged' ;;
    OPEN|opened)     printf 'open' ;;
    CLOSED|closed)   printf 'closed' ;;
    *)               printf '%s' "$state" ;;
  esac
}

# forge_pr_head_sha BRANCH_NAME — head commit the PR/MR was opened/merged at, or ""
forge_pr_head_sha() {
  _forge_require_cli
  _forge_pr_field "$1" sha
}

# forge_pr_number BRANCH_NAME — prints the PR/MR number for a branch, or ""
forge_pr_number() {
  _forge_require_cli
  _forge_pr_field "$1" number
}

forge_pr_merge() {
  _forge_require_cli
  local ref="$1"; shift
  local strategy="squash" delete_branch=1
  while [ $# -gt 0 ]; do
    case "$1" in
      --squash) strategy="squash"; shift ;;
      --rebase) strategy="rebase"; shift ;;
      --merge) strategy="merge"; shift ;;
      --no-delete-branch) delete_branch=0; shift ;;
      *) _forge_die "forge_pr_merge: unknown arg: $1" 1 ;;
    esac
  done

  local -a cmd
  case "$FORGE_TYPE" in
    github)
      cmd=(gh pr merge "$ref" "--$strategy")
      [ "$delete_branch" -eq 1 ] && cmd+=(--delete-branch)
      ;;
    gitlab)
      # With a running pipeline glab sets auto-merge instead of merging now.
      cmd=(glab mr merge "$ref" --yes)
      case "$strategy" in
        squash) cmd+=(--squash) ;;
        rebase) cmd+=(--rebase) ;;
      esac
      [ "$delete_branch" -eq 1 ] && cmd+=(--remove-source-branch)
      ;;
  esac
  "${cmd[@]}"
}

forge_pr_link_issue() {
  _forge_require_cli
  local pr_ref="$1" issue_number="$2"
  local body

  case "$FORGE_TYPE" in
    github)
      body="$(gh pr view "$pr_ref" --json body -q '.body')"
      ;;
    gitlab)
      body="$(glab mr view "$pr_ref" --output json | _forge_jq '.description // ""')"
      ;;
  esac

  if printf '%s' "$body" | grep -qiE "(close[sd]?|fix(e[sd])?|resolve[sd]?) #${issue_number}([^0-9]|$)"; then
    _forge_log "PR $pr_ref already references #${issue_number}"
    return 0
  fi
  body="${body:+$body

}Closes #${issue_number}"

  case "$FORGE_TYPE" in
    github) gh pr edit "$pr_ref" --body "$body" ;;
    gitlab)
      # Newer glab prompts for confirmation on mr update; older ones lack --yes.
      if glab mr update --help 2>&1 | grep -q -- '--yes'; then
        glab mr update "$pr_ref" --description "$body" --yes
      else
        glab mr update "$pr_ref" --description "$body"
      fi
      ;;
  esac
}

# ---------------------------------------------------------------------------
# Discussions (GitHub) / Issue threads (GitLab fallback)
# ---------------------------------------------------------------------------

forge_discussion_create() {
  _forge_require_cli
  local title="" body="" category=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --title) title="$2"; shift 2 ;;
      --body) body="$2"; shift 2 ;;
      --category) category="$2"; shift 2 ;;
      *) _forge_die "forge_discussion_create: unknown arg: $1" 1 ;;
    esac
  done
  [ -z "$title" ] && _forge_die "forge_discussion_create: --title is required" 1

  case "$FORGE_TYPE" in
    github)
      if [ -z "$category" ]; then
        category="General"
      fi
      _forge_log "Creating GitHub Discussion (category: $category)..."
      _forge_warn "GitHub Discussions creation via CLI requires 'gh api' with GraphQL."
      _forge_warn "Use the web UI or: gh api graphql -f query='mutation { ... }'"
      _forge_warn "Falling back to creating an issue labeled 'discussion'."
      forge_issue_create --title "[Discussion] $title" --body "$body" --label "discussion"
      ;;
    gitlab)
      _forge_log "GitLab does not have Discussions like GitHub. Creating an issue thread."
      forge_issue_create --title "[Discussion] $title" --body "$body" --label "discussion"
      ;;
  esac
}

# ---------------------------------------------------------------------------
# Project / Board
# ---------------------------------------------------------------------------

forge_project_view() {
  _forge_require_cli

  case "$FORGE_TYPE" in
    github)
      _forge_log "GitHub Projects:"
      gh project list 2>/dev/null || _forge_warn "no projects found or 'gh project' extension not available"
      ;;
    gitlab)
      # glab has no board subcommand; list boards through the REST API.
      _forge_log "GitLab Boards:"
      glab api 'projects/:id/boards' 2>/dev/null \
        | _forge_jq '.[] | "#\(.id)  \(.name)"' 2>/dev/null \
        || _forge_warn "could not list boards"
      ;;
  esac
}

# forge_project_create TITLE
#   Creates a GitHub Project or documents manual GitLab Board setup.
#   Requires 'project' scope on the gh token.
#   Idempotent: skips if a project with the same title already exists.
#   Returns the project number on stdout.
forge_project_create() {
  _forge_require_cli
  local title="${1:-Backlog}"

  case "$FORGE_TYPE" in
    github)
      # Check if project already exists
      local existing
      existing="$(gh project list --owner @me --format json 2>/dev/null \
        | sed -n "s/.*\"number\":\([0-9]*\),\"title\":\"$(printf '%s' "$title" | sed 's/[\"\\]/\\&/g')\".*/\1/p" \
        | head -1 || true)"

      if [ -n "$existing" ]; then
        _forge_log "Project '$title' already exists (#$existing)"
        printf '%s' "$existing"
        return 0
      fi

      _forge_log "Creating GitHub Project: $title"
      gh project create --title "$title" --owner @me 2>/dev/null || {
        _forge_warn "Failed to create project. Ensure gh token has 'project' scope."
        _forge_warn "Run: gh auth refresh -s project"
        return 1
      }

      # Get the new project number
      local proj_num
      proj_num="$(gh project list --owner @me --format json 2>/dev/null \
        | sed -n "s/.*\"number\":\([0-9]*\),\"title\":\"$(printf '%s' "$title" | sed 's/[\"\\]/\\&/g')\".*/\1/p" \
        | head -1 || true)"

      if [ -n "$proj_num" ]; then
        _forge_log "Project created: #$proj_num"

        # Create custom fields
        gh project field-create "$proj_num" --owner @me \
          --name "Priority" --data-type "SINGLE_SELECT" \
          --single-select-options "P1,P2,P3,P?" 2>/dev/null || true
        gh project field-create "$proj_num" --owner @me \
          --name "Effort" --data-type "SINGLE_SELECT" \
          --single-select-options "S,M,L,XL" 2>/dev/null || true
        gh project field-create "$proj_num" --owner @me \
          --name "Target Date" --data-type "DATE" 2>/dev/null || true

        _forge_log "Custom fields created (Priority, Effort, Target Date)"

        # Link project to current repo
        local repo_slug
        repo_slug="$(git remote get-url origin 2>/dev/null \
          | sed 's#.*github.com[:/]##; s#\.git$##')"
        if [ -n "$repo_slug" ]; then
          gh project link "$proj_num" --owner "$(printf '%s' "$repo_slug" | cut -d/ -f1)" \
            --repo "$repo_slug" 2>/dev/null || true
        fi

        printf '%s' "$proj_num"
      fi
      ;;
    gitlab)
      _forge_warn "GitLab Board creation is not supported via glab CLI."
      _forge_warn "Create boards manually in the GitLab web UI:"
      _forge_warn "  Project > Plan > Boards > New board"
      _forge_warn "Recommended lists: Backlog, Todo, In Progress, In Review, Done"
      return 1
      ;;
  esac
}

# forge_project_add_item PROJECT_NUMBER ISSUE_URL
forge_project_add_item() {
  _forge_require_cli
  local proj_num="$1" issue_url="$2"

  case "$FORGE_TYPE" in
    github)
      gh project item-add "$proj_num" --owner @me --url "$issue_url" 2>/dev/null || {
        _forge_warn "Failed to add item to project #$proj_num"
        return 1
      }
      ;;
    gitlab)
      _forge_warn "GitLab: add items to boards via the web UI or API"
      ;;
  esac
}

# ---------------------------------------------------------------------------
# Utility: find the worktree that has BRANCH checked out
# ---------------------------------------------------------------------------

# forge_worktree_for_branch BRANCH — print the absolute worktree path, or
# nothing. Works for worktrees created by any tool, not only .worktrees/.
forge_worktree_for_branch() {
  git worktree list --porcelain 2>/dev/null | awk -v want="refs/heads/$1" '
    /^worktree / { path = substr($0, 10) }
    /^branch /   { if (substr($0, 8) == want) { print path; exit } }
  '
}

# ---------------------------------------------------------------------------
# Utility: slugify a title for branch names
# ---------------------------------------------------------------------------

forge_slugify() {
  printf '%s' "$1" \
    | tr '[:upper:]' '[:lower:]' \
    | sed 's/[^a-z0-9]/-/g; s/--*/-/g; s/^-//; s/-$//' \
    | cut -c1-50 \
    | sed 's/-$//'
}

# ---------------------------------------------------------------------------
# Utility: get current user login
# ---------------------------------------------------------------------------

forge_whoami() {
  _forge_require_cli
  case "$FORGE_TYPE" in
    github) gh api user -q '.login' 2>/dev/null || true ;;
    gitlab) glab api user 2>/dev/null | _forge_jq '.username // empty' 2>/dev/null || true ;;
  esac
}

# ---------------------------------------------------------------------------
# Utility: get the default branch name
# ---------------------------------------------------------------------------

forge_default_branch() {
  local branch
  branch="$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's#^origin/##' || true)"
  if [ -z "$branch" ]; then
    branch="$(git remote show origin 2>/dev/null | sed -n 's/.*HEAD branch: //p' || true)"
  fi
  if [ -z "$branch" ]; then
    branch="main"
  fi
  printf '%s' "$branch"
}
