#!/usr/bin/env bash
# Offline regression tests for the GitLab code paths of forge-native-dev.
#
# A stub `glab` on PATH records every invocation and returns canned JSON, so
# no network access or GitLab account is needed. Run with macOS /bin/bash
# (3.2) as well as a modern bash.

set -u

TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
SCRIPTS="$(cd "$TESTS_DIR/../scripts" && pwd)"
PASS_COUNT=0
FAIL_COUNT=0

pass() { PASS_COUNT=$((PASS_COUNT + 1)); printf '  PASS %s\n' "$1"; }
fail() { FAIL_COUNT=$((FAIL_COUNT + 1)); printf '  FAIL %s\n' "$1"; [ -n "${2:-}" ] && printf '       %s\n' "$2"; }

command -v jq >/dev/null 2>&1 || { echo "SKIP: jq not installed"; exit 0; }

WORK="$(mktemp -d "${TMPDIR:-/tmp}/forge-gitlab-test.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

# --- stub glab ---------------------------------------------------------------
mkdir -p "$WORK/bin"
cat > "$WORK/bin/glab" <<'STUB'
#!/usr/bin/env bash
# One line per call: arguments shell-quoted.
{ printf '%q ' "$@"; printf '\n'; } >> "$GLAB_LOG"
args="$*"
case "$args" in
  "api user") echo '{"username":"tester"}' ;;
  "api projects/:id") echo '{"permissions":{"project_access":null,"group_access":{"access_level":40}}}' ;;
  "api --paginate projects/:id/labels?per_page=100") echo '[{"name":"priority/P1"},{"name":"priority/P10"}]' ;;
  "issue list"*"--output json"*)
    echo '[{"iid":7,"title":"中文標題：一二三四五六七八九十一二三四五六七八九十一二三四五六七八九十一二三四五","milestone":{"title":"M1"}}]' ;;
  "issue view "*"--output json") printf '{"iid":7,"title":"%s","milestone":{"title":"Milestone title"}}\n' "${STUB_ISSUE_TITLE:-Real title}" ;;
  "mr list --source-branch "*"--all --output json")
    case "$args" in
      *issue/7-*) printf '[{"iid":3,"state":"merged","sha":"%s","author":{"state":"active"}}]\n' "${STUB_MR_SHA:-}" ;;
      *) echo '[]' ;;
    esac ;;
  "mr view "*"--output json") echo '{"description":"Body text"}' ;;
  *) : ;;
esac
STUB
chmod +x "$WORK/bin/glab"
export PATH="$WORK/bin:$PATH"
export GLAB_LOG="$WORK/glab.log"

# --- fixture repo with a GitLab origin ----------------------------------------
REPO="$WORK/repo"
git init -q -b main "$REPO"
git -C "$REPO" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m init
git -C "$REPO" remote add origin git@gitlab.com:example/project.git
git -C "$REPO" update-ref refs/remotes/origin/main HEAD
cd "$REPO" || exit 1

last_call() { tail -1 "$GLAB_LOG"; }
reset_log() { : > "$GLAB_LOG"; }
lib() { "$BASH" -c "source '$SCRIPTS/forge.sh'; forge_detect 2>/dev/null; $1" 2>&1; }

expect_contains() {
  local label="$1" haystack="$2" needle="$3"
  case "$haystack" in
    *"$needle"*) pass "$label" ;;
    *) fail "$label" "expected to contain: $needle | got: $haystack" ;;
  esac
}
expect_not_contains() {
  local label="$1" haystack="$2" needle="$3"
  case "$haystack" in
    *"$needle"*) fail "$label" "must not contain: $needle | got: $haystack" ;;
    *) pass "$label" ;;
  esac
}
expect_eq() {
  if [ "$2" = "$3" ]; then pass "$1"; else fail "$1" "expected '$3', got '$2'"; fi
}

printf '== forge.sh GitLab paths (bash %s) ==\n' "$BASH_VERSION"

reset_log
out="$(lib 'forge_detect_role; echo "role=$FORGE_ROLE"')"
expect_contains "role uses group access level when project access is null" "$out" "role=maintainer"

reset_log
lib 'forge_label_ensure priority/P1 d73a4a "Critical"' >/dev/null
expect_not_contains "existing label is not re-created (exact match)" "$(cat "$GLAB_LOG")" "label create"
reset_log
lib 'forge_label_ensure priority/P2 fbca04 "Medium priority"' >/dev/null
expect_contains "label create passes --name" "$(last_call)" "label create --name priority/P2 --color \#fbca04 --description Medium\ priority"

reset_log
lib 'forge_issue_create --title "Fix \"quoted\" thing" --body "line1
line2" --label a --label b' >/dev/null
call="$(last_call)"
expect_contains "issue create is non-interactive" "$call" "--yes"
expect_contains "issue create keeps quotes in title" "$call" 'Fix\ \"quoted\"\ thing'
expect_contains "issue create joins labels" "$call" "--label a\\,b"

reset_log
lib 'forge_issue_list --json' >/dev/null
expect_not_contains "issue list never passes deprecated --opened" "$(last_call)" "--opened"
reset_log
lib 'forge_issue_list --state all' >/dev/null
expect_contains "issue list --state all maps to --all" "$(last_call)" "--all"

expect_eq "issue title ignores nested milestone title" "$(lib 'forge_issue_title 7')" "Real title"

reset_log
lib 'forge_issue_assign 7 @me' >/dev/null
expect_contains "assign @me resolves username and adds (+)" "$(last_call)" "issue update 7 --assignee +tester"

expect_eq "pr status reads top-level state, not author.state" "$(lib 'forge_pr_status issue/7-real-title')" "merged"
expect_eq "pr number reads iid" "$(lib 'forge_pr_number issue/7-real-title')" "3"
expect_eq "pr status none when no MR" "$(lib 'forge_pr_status other')" "none"

reset_log
lib 'forge_pr_list --state merged' >/dev/null
expect_contains "mr list --state merged maps to --merged" "$(last_call)" "mr list --merged"
expect_not_contains "mr list never passes --state" "$(last_call)" "--state"

reset_log
lib 'forge_pr_merge 3' >/dev/null
expect_contains "mr merge is non-interactive squash" "$(last_call)" "mr merge 3 --yes --squash --remove-source-branch"

reset_log
lib 'forge_pr_create --title T --body B --base main --head issue/7-x' >/dev/null
expect_contains "mr create passes --yes and --source-branch" "$(last_call)" "--yes --description B --target-branch main --source-branch issue/7-x"

reset_log
lib 'forge_pr_link_issue 3 7' >/dev/null
expect_contains "link issue updates MR description" "$(last_call)" "mr update 3 --description"

expect_eq "slugify of a non-Latin title is empty" "$(lib 'forge_slugify "中文標題"')" ""

printf '== scripts ==\n'

reset_log
out="$("$BASH" "$SCRIPTS/forge-issue.sh" backlog --title "Later" --priority P2 2>&1)"; rc=$?
expect_eq "forge-issue.sh backlog exits 0 (no top-level local)" "$rc" "0"
expect_contains "backlog applies backlog + priority labels" "$(last_call)" "--label backlog\\,priority/P2"

out="$("$BASH" "$SCRIPTS/forge-status.sh" --all 2>&1)"; rc=$?
expect_eq "forge-status.sh --all exits 0" "$rc" "0"
expect_contains "forge-status.sh lists GitLab issues by iid" "$out" "#7"
json="$("$BASH" "$SCRIPTS/forge-status.sh" --all --json 2>/dev/null)"
expect_eq "forge-status.sh --json emits issue numbers" "$(printf '%s' "$json" | jq -c '[.[].number]')" "[7]"

STUB_ISSUE_TITLE="中文標題" "$BASH" "$SCRIPTS/forge-worktree.sh" start 7 >/dev/null 2>&1; rc=$?
expect_eq "worktree start with non-Latin title exits 0" "$rc" "0"
expect_eq "non-Latin title falls back to a valid slug" \
  "$(git branch --list 'issue/7-*' | sed 's/^[*+ ]*//')" "issue/7-work"

# cleanup: merged MR, but the worktree has uncommitted work -> keep it
git branch -m issue/7-work issue/7-real-title
touch .worktrees/issue-7/dirty.txt
"$BASH" "$SCRIPTS/forge-cleanup.sh" --force >/dev/null 2>&1; rc=$?
expect_eq "forge-cleanup.sh exits 0" "$rc" "0"
if [ -d .worktrees/issue-7 ] && git show-ref --quiet refs/heads/issue/7-real-title; then
  pass "cleanup keeps a dirty worktree and its branch even with --force"
else
  fail "cleanup keeps a dirty worktree and its branch even with --force"
fi
rm .worktrees/issue-7/dirty.txt
"$BASH" "$SCRIPTS/forge-cleanup.sh" --force >/dev/null 2>&1
if [ ! -d .worktrees/issue-7 ] && ! git show-ref --quiet refs/heads/issue/7-real-title; then
  pass "cleanup removes a clean merged worktree and branch"
else
  fail "cleanup removes a clean merged worktree and branch"
fi

if git show-ref --quiet refs/forge-cleanup/issue/7-real-title; then
  pass "cleanup keeps a backup ref of the deleted branch tip"
else
  fail "cleanup keeps a backup ref of the deleted branch tip"
fi

# merged MR, but the local branch has commits beyond the merged head -> keep
base_sha="$(git rev-parse HEAD)"
git branch issue/7-extra "$base_sha"
git -C "$REPO" -c user.name=t -c user.email=t@example.com commit -q --allow-empty -m extra
git branch -f issue/7-extra HEAD
git reset -q --hard "$base_sha"
STUB_MR_SHA="$base_sha" "$BASH" "$SCRIPTS/forge-cleanup.sh" --yes >/dev/null 2>&1
if git show-ref --quiet refs/heads/issue/7-extra; then
  pass "cleanup keeps a merged branch with commits beyond the PR head"
else
  fail "cleanup keeps a merged branch with commits beyond the PR head"
fi
git branch -D issue/7-extra >/dev/null

# no PR, upstream deleted -> only with --include-gone
git branch issue/8-gone
git config branch.issue/8-gone.remote origin
git config branch.issue/8-gone.merge refs/heads/issue/8-gone
"$BASH" "$SCRIPTS/forge-cleanup.sh" --yes >/dev/null 2>&1
if git show-ref --quiet refs/heads/issue/8-gone; then
  pass "cleanup keeps a no-PR branch with a gone upstream by default"
else
  fail "cleanup keeps a no-PR branch with a gone upstream by default"
fi
"$BASH" "$SCRIPTS/forge-cleanup.sh" --yes --include-gone >/dev/null 2>&1
if ! git show-ref --quiet refs/heads/issue/8-gone; then
  pass "--include-gone deletes it"
else
  fail "--include-gone deletes it"
fi

reset_log
lib 'forge_pr_link_issue 3 7' >/dev/null
case "$(last_call)" in
  *"mr update"*) pass "link issue still calls mr update" ;;
  *) fail "link issue still calls mr update" "$(last_call)" ;;
esac

printf '\n%d passed, %d failed\n' "$PASS_COUNT" "$FAIL_COUNT"
[ "$FAIL_COUNT" -eq 0 ]
